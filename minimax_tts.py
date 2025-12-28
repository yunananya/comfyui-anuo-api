"""
MiniMax语音合成节点 - Anuo
支持调用 MiniMax 语音合成 API
"""

import json
import base64
import io
import requests
import os
from datetime import datetime
from typing import Dict, Any, Tuple, Optional

try:
    import numpy as np
    import torch
    from PIL import Image
    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False


class MiniMaxTTSNode:
    """
    MiniMax 语音合成节点 - Anuo

    功能：
    - 调用 MiniMax 语音合成 API
    - 支持多种语音模型
    - 支持自定义语音设置
    - 支持流式和非流式输出
    """

    @classmethod
    def INPUT_TYPES(cls) -> Dict[str, Any]:
        """定义节点输入类型"""
        return {
            "required": {
                "🔑API密钥": ("STRING", {
                    "default": "",
                    "multiline": False,
                    "tooltip": "MiniMax API密钥，从 https://platform.minimaxi.com/ 获取"
                }),
                "🌐API地址": ("STRING", {
                    "default": "https://api.minimaxi.com/v1/t2a_v2",
                    "multiline": False,
                    "tooltip": "API地址：t2a_v2(同步）、t2a_async_v2(异步）"
                }),
                "🤖模型": (["speech-2.6-hd", "speech-2.6-turbo", "speech-02-hd", "speech-02-turbo", "speech-01-hd", "speech-01-turbo"], {
                    "default": "speech-2.6-hd",
                    "tooltip": "选择要使用的语音合成模型"
                }),
                "📝文本": ("STRING", {
                    "default": "今天是不是很开心呀，当然了！",
                    "multiline": True,
                    "tooltip": "要合成语音的文本内容"
                }),
                "🎤声音ID": ("STRING", {
                    "default": "male-qn-qingse",
                    "multiline": False,
                    "tooltip": "声音ID，如 male-qn-qingse, female-shaonv 等"
                }),
                "🎤语速": ("FLOAT", {
                    "default": 1.0,
                    "min": 0.5,
                    "max": 2.0,
                    "step": 0.1,
                    "tooltip": "语音播放速度，1.0为正常速度"
                }),
                "🔊音量": ("FLOAT", {
                    "default": 1.0,
                    "min": 0.1,
                    "max": 10.0,
                    "step": 0.1,
                    "tooltip": "语音音量，1.0为正常音量，范围(0,10]"
                }),
                "🎵音调": ("INT", {
                    "default": 0,
                    "min": -12,
                    "max": 12,
                    "step": 1,
                    "tooltip": "音调调整，0为正常，负值降低，正值升高"
                }),
                "😊情感": (["", "happy", "sad", "angry", "fearful", "disgusted", "surprised", "calm"], {
                    "default": "",
                    "tooltip": "语音情感（可选），留空为默认"
                }),
            },
            "optional": {
                "🎵采样率": (["8000", "16000", "22050", "24000", "32000", "44100"], {
                    "default": "32000",
                    "tooltip": "音频采样率"
                }),
                "🎵比特率": (["32000", "64000", "128000", "256000"], {
                    "default": "128000",
                    "tooltip": "音频比特率（仅mp3格式生效）"
                }),
                "🎵格式": (["mp3", "pcm", "flac"], {
                    "default": "mp3",
                    "tooltip": "音频输出格式"
                }),
                "🎵声道数": ("INT", {
                    "default": 2,
                    "min": 1,
                    "max": 2,
                    "step": 1,
                    "tooltip": "音频声道数，1=单声道，2=双声道"
                }),
                "🎛️音色调整-音高": ("INT", {
                    "default": 0,
                    "min": -100,
                    "max": 100,
                    "step": 1,
                    "tooltip": "音色调整-音高，范围[-100,100]"
                }),
                "🎛️音色调整-强度": ("INT", {
                    "default": 0,
                    "min": -100,
                    "max": 100,
                    "step": 1,
                    "tooltip": "音色调整-强度，范围[-100,100]"
                }),
                "🎛️音色调整-音色": ("INT", {
                    "default": 0,
                    "min": -100,
                    "max": 100,
                    "step": 1,
                    "tooltip": "音色调整-音色（磁性/清脆），范围[-100,100]"
                }),
                "🎛️音效": (["", "spacious_echo", "auditorium_echo", "lofi_telephone", "robotic"], {
                    "default": "",
                    "tooltip": "音效设置（可选）"
                }),
                "📄输出格式": (["", "url"], {
                    "default": "url",
                    "tooltip": "异步API输出格式：url=下载链接"
                }),
                "📁文件名前缀": ("STRING", {
                    "default": "minimax_tts",
                    "multiline": False,
                    "tooltip": "输出音频文件的前缀，文件将保存到 output 目录"
                }),
            },
        }

    RETURN_TYPES = ("STRING", "STRING")
    RETURN_NAMES = ("音频URL", "处理信息")
    FUNCTION = "tts"
    CATEGORY = "Anuo-API/MiniMax"
    OUTPUT_NODE = True

    def tts(self, **kwargs) -> Tuple[str, str]:
        """
        调用 MiniMax 语音合成 API

        返回: (音频URL, 处理信息)
        """
        # 从 kwargs 中提取参数（中文键名）
        api_key = kwargs.get("🔑API密钥", "")
        api_url = kwargs.get("🌐API地址", "https://api.minimaxi.com/v1/t2a_v2")
        model = kwargs.get("🤖模型", "speech-2.6-hd")
        text = kwargs.get("📝文本", "")
        voice_id = kwargs.get("🎤声音ID", "male-qn-qingse")
        speed = kwargs.get("🎤语速", 1.0)
        vol = kwargs.get("🔊音量", 1.0)
        pitch = kwargs.get("🎵音调", 0)
        emotion = kwargs.get("😊情感", "")
        sample_rate_str = kwargs.get("🎵采样率", "32000")
        bitrate_str = kwargs.get("🎵比特率", "128000")
        audio_format = kwargs.get("🎵格式", "mp3")
        channel = kwargs.get("🎵声道数", 2)
        voice_modify_pitch = kwargs.get("🎛️音色调整-音高", 0)
        voice_modify_intensity = kwargs.get("🎛️音色调整-强度", 0)
        voice_modify_timbre = kwargs.get("🎛️音色调整-音色", 0)
        sound_effects = kwargs.get("🎛️音效", "")
        output_format = kwargs.get("📄输出格式", "url")
        filename_prefix = kwargs.get("📁文件名前缀", "minimax_tts")

        # 转换字符串参数为整数
        sample_rate = int(sample_rate_str)
        bitrate = int(bitrate_str)

        # 验证API密钥
        if not api_key or api_key.strip() == "":
            error_msg = "❌ 错误：请输入有效的 API Key！\n\n获取方式：\n访问 https://platform.minimaxi.com/ 注册并获取 API Key"
            return "", error_msg

        # 验证文本
        if not text or text.strip() == "":
            error_msg = "❌ 错误：请输入要合成的文本！"
            return "", error_msg

        # 构建 voice_setting
        voice_setting = {
            "voice_id": voice_id,
            "speed": speed,
            "vol": vol,
            "pitch": pitch,
        }
        # 如果指定了情感，添加到 voice_setting
        if emotion:
            voice_setting["emotion"] = emotion

        # 构建 voice_modify（如果有非默认值）
        voice_modify = {}
        if voice_modify_pitch != 0:
            voice_modify["pitch"] = voice_modify_pitch
        if voice_modify_intensity != 0:
            voice_modify["intensity"] = voice_modify_intensity
        if voice_modify_timbre != 0:
            voice_modify["timbre"] = voice_modify_timbre
        if sound_effects:
            voice_modify["sound_effects"] = sound_effects

        # 构建请求体 - 使用官方文档的格式
        request_data = {
            "model": model,
            "text": text,
            "stream": False,
            "voice_setting": voice_setting,
            "audio_setting": {
                "audio_sample_rate": sample_rate,
                "bitrate": bitrate,
                "format": audio_format,
                "channel": channel
            },
            "subtitle_enable": False,
            "output_format": "url"
        }

        # 如果有 voice_modify 设置，添加到请求
        if voice_modify:
            request_data["voice_modify"] = voice_modify

        # 设置请求头
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }

        # 调用API
        try:
            print(f"[MiniMax-TTS] 开始语音合成")
            print(f"[MiniMax-TTS] 模型: {model}, 文本长度: {len(text)} 字符")
            
            response = requests.post(
                api_url,
                headers=headers,
                json=request_data,
                timeout=60
            )
            
            print(f"[MiniMax-TTS] 响应状态码: {response.status_code}")
            print(f"[MiniMax-TTS] 响应头 Content-Type: {response.headers.get('Content-Type', 'unknown')}")
            print(f"[MiniMax-TTS] 响应内容长度: {len(response.content)} 字节")
            
            # 打印原始响应内容（前500字符）用于调试
            response_text = response.text
            print(f"[MiniMax-TTS] 原始响应内容（前500字符）:\n{response_text[:500]}")
            
            # 检查响应是否为空
            if not response_text.strip():
                error_msg = "❌ API返回空响应\n\n可能原因：\n1. API Key 无效\n2. API 地址错误\n3. 网络连接问题"
                error_info = f"状态: 失败\n错误: 空响应"
                print(f"[MiniMax-TTS] API返回空响应")
                return "", error_msg
            
            response.raise_for_status()

            # 尝试解析 JSON
            try:
                result = response.json()
            except Exception as e:
                error_msg = f"❌ JSON解析失败：{str(e)}\n\n原始响应内容：\n{response_text[:1000]}"
                error_info = f"状态: 失败\n错误: JSON解析失败"
                print(f"[MiniMax-TTS] JSON解析错误: {e}")
                print(f"[MiniMax-TTS] 原始响应: {response_text}")
                return "", error_msg

            # 打印完整响应用于调试
            print(f"[MiniMax-TTS] 完整响应: {json.dumps(result, ensure_ascii=False)}")

            # 检查响应状态 - MiniMax API 使用 base_resp 格式
            base_resp = result.get("base_resp", {})
            if base_resp.get("status_code") != 0:
                error_detail = base_resp.get("status_msg", "未知错误")
                error_msg = f"API返回错误: {error_detail}"
                error_info = f"状态: 失败\n错误: {error_detail}"
                print(f"[MiniMax-TTS] {error_msg}")
                return "", error_info

            # 获取音频 URL
            # MiniMax API 返回格式: { "base_resp": {...}, "data": { "audio": "URL" } }
            audio_url = ""
            extra_info = {}

            if "data" in result:
                data = result.get("data", {})
                # 获取音频 URL
                audio_url = data.get("audio", "")

            # 如果没有找到音频 URL
            if not audio_url:
                error_msg = f"❌ 响应中未找到音频URL\n\n响应内容：\n{json.dumps(result, ensure_ascii=False)[:500]}"
                error_info = f"状态: 失败\n错误: 未找到音频URL"
                print(f"[MiniMax-TTS] {error_msg}")
                return "", error_info

            # 获取额外信息
            if "extra_info" in result:
                extra_info = result.get("extra_info", {})

            process_info = f"状态: 成功\n模型: {model}\n音频URL: {audio_url}\nURL有效期: 24小时\n音频长度: {extra_info.get('audio_length', 0)} ms\n采样率: {extra_info.get('audio_sample_rate', 0)} Hz\n字数: {extra_info.get('word_count', 0)}"

            print(f"[MiniMax-TTS] 语音合成成功，音频URL: {audio_url}")
            return audio_url, process_info

        except requests.exceptions.Timeout:
            error_msg = "❌ 请求超时！\n\n可能原因：\n1. 网络连接不稳定\n2. API 服务器响应缓慢\n3. 文本内容过长"
            return "", error_msg
        except requests.exceptions.HTTPError as e:
            error_msg = f"❌ HTTP错误：{e.response.status_code}\n\n请检查：\n1. API Key 是否正确\n2. API 地址是否正确\n3. 账户余额是否充足"
            return "", error_msg
        except Exception as e:
            error_msg = f"❌ API调用失败：\n\n{str(e)}"
            print(f"[MiniMax-TTS] 错误: {e}")
            import traceback
            traceback.print_exc()
            return "", error_msg


# 节点注册信息
__all__ = ['MiniMaxTTSNode']
