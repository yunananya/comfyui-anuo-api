"""
MiniMax语音合成节点 - Anuo
支持调用 MiniMax 语音合成 API
"""

import json
import requests
import os
import io
import binascii
import numpy as np
from datetime import datetime
from typing import Dict, Any, Tuple, Optional

try:
    import torch
    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False

try:
    import soundfile as sf
    SOUNDFILE_AVAILABLE = True
except ImportError:
    SOUNDFILE_AVAILABLE = False


class MiniMaxTTSNode:
    """
    MiniMax 语音合成节点 - Anuo

    功能：
    - 调用 MiniMax 语音合成 API
    - 支持多种语音模型
    - 支持自定义语音设置
    - 自动下载并保存音频文件
    """

    @classmethod
    def INPUT_TYPES(cls) -> Dict[str, Any]:
        """定义节点输入类型"""
        return {
            "required": {
                "API密钥": ("STRING", {
                    "default": "",
                    "multiline": False,
                    "tooltip": "MiniMax API密钥，从 https://platform.minimaxi.com/ 获取"
                }),
                "API地址": ("STRING", {
                    "default": "https://api.minimaxi.com/v1/t2a_v2",
                    "multiline": False,
                    "tooltip": "API地址：t2a_v2(同步）、t2a_async_v2(异步）"
                }),
                "模型": (["speech-2.6-hd", "speech-2.6-turbo", "speech-02-hd", "speech-02-turbo", "speech-01-hd", "speech-01-turbo"], {
                    "default": "speech-2.6-hd",
                    "tooltip": "选择要使用的语音合成模型"
                }),
                "文本": ("STRING", {
                    "default": "今天是不是很开心呀，当然了！",
                    "multiline": True,
                    "tooltip": "要合成语音的文本内容"
                }),
                "声音ID": ("STRING", {
                    "default": "male-qn-qingse",
                    "multiline": False,
                    "tooltip": "声音ID，如 male-qn-qingse, female-shaonv 等"
                }),
                "语速": ("FLOAT", {
                    "default": 1.0,
                    "min": 0.5,
                    "max": 2.0,
                    "step": 0.1,
                    "tooltip": "语音播放速度，1.0为正常速度"
                }),
                "音量": ("FLOAT", {
                    "default": 1.0,
                    "min": 0.1,
                    "max": 10.0,
                    "step": 0.1,
                    "tooltip": "语音音量，1.0为正常音量，范围(0,10]"
                }),
                "音调": ("INT", {
                    "default": 0,
                    "min": -12,
                    "max": 12,
                    "step": 1,
                    "tooltip": "音调调整，0为正常，负值降低，正值升高"
                }),
                "情感": (["", "开心", "悲伤", "生气", "害怕", "厌恶", "惊讶", "平静"], {
                    "default": "",
                    "tooltip": "语音情感（可选），留空为默认"
                }),
            },
            "optional": {
                "采样率": (["8000", "16000", "22050", "24000", "32000", "44100"], {
                    "default": "32000",
                    "tooltip": "音频采样率"
                }),
                "比特率": (["32000", "64000", "128000", "256000"], {
                    "default": "128000",
                    "tooltip": "音频比特率（仅mp3格式生效）"
                }),
                "格式": (["mp3", "pcm", "flac"], {
                    "default": "mp3",
                    "tooltip": "音频输出格式"
                }),
                "声道数": ("INT", {
                    "default": 2,
                    "min": 1,
                    "max": 2,
                    "step": 1,
                    "tooltip": "音频声道数，1=单声道，2=双声道"
                }),
                "音色调整-音高": ("INT", {
                    "default": 0,
                    "min": -100,
                    "max": 100,
                    "step": 1,
                    "tooltip": "音色调整-音高，范围[-100,100]"
                }),
                "音色调整-强度": ("INT", {
                    "default": 0,
                    "min": -100,
                    "max": 100,
                    "step": 1,
                    "tooltip": "音色调整-强度，范围[-100,100]"
                }),
                "音色调整-音色": ("INT", {
                    "default": 0,
                    "min": -100,
                    "max": 100,
                    "step": 1,
                    "tooltip": "音色调整-音色（磁性/清脆），范围[-100,100]"
                }),
                "音效": (["", "空旷回声", "音乐厅回声", "低保真电话", "机器人"], {
                    "default": "",
                    "tooltip": "音效设置（可选）"
                }),
                "文件名前缀": ("STRING", {
                    "default": "minimax_tts",
                    "multiline": False,
                    "tooltip": "输出音频文件的前缀，文件将保存到 output 目录"
                }),
                "流式输出": ("BOOLEAN", {
                    "default": False,
                    "tooltip": "是否启用流式输出，启用后将停止自动保存音频文件"
                }),
            },
        }

    RETURN_TYPES = ("AUDIO", "STRING", "STRING")
    RETURN_NAMES = ("音频", "处理信息", "文件名")
    FUNCTION = "tts"
    CATEGORY = "Anuo-API/MiniMax"
    OUTPUT_NODE = True

    def tts(self, **kwargs) -> Tuple[Tuple, str, str]:
        """
        调用 MiniMax 语音合成 API

        返回: ((audio_tensor, sample_rate), 处理信息, 文件名)
        """
        # 从 kwargs 中提取参数
        api_key = kwargs.get("API密钥", "")
        api_url = kwargs.get("API地址", "https://api.minimaxi.com/v1/t2a_v2")
        model = kwargs.get("模型", "speech-2.6-hd")
        text = kwargs.get("文本", "")
        voice_id = kwargs.get("声音ID", "male-qn-qingse")
        speed = kwargs.get("语速", 1.0)
        vol = kwargs.get("音量", 1.0)
        pitch = kwargs.get("音调", 0)
        emotion = kwargs.get("情感", "")
        sample_rate_str = kwargs.get("采样率", "32000")
        bitrate_str = kwargs.get("比特率", "128000")
        audio_format = kwargs.get("格式", "mp3")
        channel = kwargs.get("声道数", 2)
        voice_modify_pitch = kwargs.get("音色调整-音高", 0)
        voice_modify_intensity = kwargs.get("音色调整-强度", 0)
        voice_modify_timbre = kwargs.get("音色调整-音色", 0)
        sound_effects = kwargs.get("音效", "")
        filename_prefix = kwargs.get("文件名前缀", "minimax_tts")
        enable_stream = kwargs.get("流式输出", False)

        # 转换字符串参数为整数
        sample_rate = int(sample_rate_str)
        bitrate = int(bitrate_str)

        # 解析文本开头的参数注释（格式：*参数名：参数值；*）
        # 提取参数并修改对应的节点参数
        text = text.strip()
        
        print(f"[MiniMax-TTS] 原始文本: {text}")
        
        # 检查文本是否以 * 开头和结尾
        if text.startswith('*') and '*' in text[1:]:
            # 找到第二个 * 的位置
            end_param_index = text.find('*', 1)
            
            # 提取参数部分（去掉前后的 *）
            param_part = text[1:end_param_index]
            print(f"[MiniMax-TTS] 检测到参数注释部分: {param_part}")
            
            # 提取实际文本（去掉参数部分）
            text = text[end_param_index + 1:].strip()
            
            # 分割多个参数 - 支持中文和英文分隔符的混合使用
            param_pairs = []
            
            # 统一分隔符：中文分号和英文分号都替换为英文分号
            normalized_param = param_part.replace('；', ';')
            
            # 按分号分割
            parts = normalized_param.split(';')
            
            # 对每个部分进行处理
            for part in parts:
                part = part.strip()
                if not part:
                    continue
                
                # 统一冒号：中文冒号和英文冒号都替换为英文冒号
                normalized_part = part.replace('：', ':')
                
                # 按冒号分割
                if ':' in normalized_part:
                    param_name, param_value = normalized_part.split(':', 1)
                    param_name = param_name.strip()
                    param_value = param_value.strip()
                    
                    if param_name and param_value:
                        param_pairs.append(f"{param_name}={param_value}")
            
            if param_pairs:
                print(f"[MiniMax-TTS] 参数解析结果，参数对: {param_pairs}")
            else:
                print(f"[MiniMax-TTS] 未检测到有效参数对")
            
            print(f"[MiniMax-TTS] 开始解析 {len(param_pairs)} 个参数对")
            
            for pair in param_pairs:
                # 使用等号分割
                if '=' in pair:
                    param_name, param_value = pair.split('=', 1)
                else:
                    print(f"[MiniMax-TTS] 跳过无效参数对: {pair}")
                    continue
                    
                param_name = param_name.strip()
                param_value = param_value.strip()
                
                print(f"[MiniMax-TTS] 解析参数: {param_name} = {param_value}")
                
                # 根据参数名修改对应的节点参数
                if param_name == "情感":
                    emotion = param_value
                    print(f"[MiniMax-TTS] 更新情感: {emotion}")
                elif param_name == "语速":
                    try:
                        speed = float(param_value)
                        print(f"[MiniMax-TTS] 更新语速: {speed}")
                    except ValueError:
                        print(f"[MiniMax-TTS] 语速值无效: {param_value}")
                elif param_name == "音量":
                    try:
                        vol = float(param_value)
                        print(f"[MiniMax-TTS] 更新音量: {vol}")
                    except ValueError:
                        print(f"[MiniMax-TTS] 音量值无效: {param_value}")
                elif param_name == "音调":
                    try:
                        pitch = int(param_value)
                        print(f"[MiniMax-TTS] 更新音调: {pitch}")
                    except ValueError:
                        print(f"[MiniMax-TTS] 音调值无效: {param_value}")
                elif param_name == "声音ID":
                    voice_id = param_value
                    print(f"[MiniMax-TTS] 更新声音ID: {voice_id}")
                elif param_name == "音色调整-音高":
                    try:
                        voice_modify_pitch = int(param_value)
                        print(f"[MiniMax-TTS] 更新音色调整-音高: {voice_modify_pitch}")
                    except ValueError:
                        print(f"[MiniMax-TTS] 音色调整-音高值无效: {param_value}")
                elif param_name == "音色调整-强度":
                    try:
                        voice_modify_intensity = int(param_value)
                        print(f"[MiniMax-TTS] 更新音色调整-强度: {voice_modify_intensity}")
                    except ValueError:
                        print(f"[MiniMax-TTS] 音色调整-强度值无效: {param_value}")
                elif param_name == "音色调整-音色":
                    try:
                        voice_modify_timbre = int(param_value)
                        print(f"[MiniMax-TTS] 更新音色调整-音色: {voice_modify_timbre}")
                    except ValueError:
                        print(f"[MiniMax-TTS] 音色调整-音色值无效: {param_value}")
                elif param_name == "音效":
                    sound_effects = param_value
                    print(f"[MiniMax-TTS] 更新音效: {sound_effects}")
                elif param_name == "采样率":
                    try:
                        sample_rate = int(param_value)
                        print(f"[MiniMax-TTS] 更新采样率: {sample_rate}")
                    except ValueError:
                        print(f"[MiniMax-TTS] 采样率值无效: {param_value}")
                elif param_name == "比特率":
                    try:
                        bitrate = int(param_value)
                        print(f"[MiniMax-TTS] 更新比特率: {bitrate}")
                    except ValueError:
                        print(f"[MiniMax-TTS] 比特率值无效: {param_value}")
                elif param_name == "格式":
                    audio_format = param_value
                    print(f"[MiniMax-TTS] 更新格式: {audio_format}")
                elif param_name == "声道数":
                    try:
                        channel = int(param_value)
                        print(f"[MiniMax-TTS] 更新声道数: {channel}")
                    except ValueError:
                        print(f"[MiniMax-TTS] 声道数值无效: {param_value}")
                elif param_name == "文件名前缀":
                    filename_prefix = param_value
                    print(f"[MiniMax-TTS] 更新文件名前缀: {filename_prefix}")
                else:
                    print(f"[MiniMax-TTS] 未知参数名: {param_name}")
            
            print(f"[MiniMax-TTS] 参数解析完成，提取后的文本: {text}")
        else:
            print(f"[MiniMax-TTS] 文本不包含参数注释（不以 * 开头）")

        
        # 验证API密钥
        if not api_key or api_key.strip() == "":
            error_msg = "错误：请输入有效的 API Key！\n\n获取方式：\n访问 https://platform.minimaxi.com/ 注册并获取 API Key"
            return {"waveform": None, "sample_rate": sample_rate}, error_msg, ""

        # 验证文本
        if not text or text.strip() == "":
            error_msg = "错误：请输入要合成的文本！"
            return {"waveform": None, "sample_rate": sample_rate}, error_msg, ""

        # 构建 voice_setting
        voice_setting = {
            "voice_id": voice_id,
            "speed": speed,
            "vol": vol,
            "pitch": pitch,
        }
        # 如果指定了情感，添加到 voice_setting
        if emotion:
            # 将中文情感映射到英文API参数
            emotion_map = {
                "开心": "happy",
                "悲伤": "sad",
                "生气": "angry",
                "害怕": "fearful",
                "厌恶": "disgusted",
                "惊讶": "surprised",
                "平静": "calm"
            }
            emotion_api = emotion_map.get(emotion, emotion)
            voice_setting["emotion"] = emotion_api

        # 构建 voice_modify（如果有非默认值）
        voice_modify = {}
        if voice_modify_pitch != 0:
            voice_modify["pitch"] = voice_modify_pitch
        if voice_modify_intensity != 0:
            voice_modify["intensity"] = voice_modify_intensity
        if voice_modify_timbre != 0:
            voice_modify["timbre"] = voice_modify_timbre
        if sound_effects:
            # 将中文音效映射到英文API参数
            sound_effects_map = {
                "空旷回声": "spacious_echo",
                "音乐厅回声": "auditorium_echo",
                "低保真电话": "lofi_telephone",
                "机器人": "robotic"
            }
            sound_effects_api = sound_effects_map.get(sound_effects, sound_effects)
            voice_modify["sound_effects"] = sound_effects_api

        # 构建请求体 - 使用官方文档的格式
        request_data = {
            "model": model,
            "text": text,
            "stream": enable_stream,
            "voice_setting": voice_setting,
            "audio_setting": {
                "sample_rate": sample_rate,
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
            print(f"[MiniMax-TTS] 模型: {model}, 文本长度: {len(text)} 字符, 流式输出: {enable_stream}")
            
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
                error_msg = "错误：API返回空响应\n\n可能原因：\n1. API Key 无效\n2. API 地址错误\n3. 网络连接问题"
                error_info = f"状态: 失败\n错误: 空响应"
                print(f"[MiniMax-TTS] API返回空响应")
                return {"waveform": None, "sample_rate": sample_rate}, error_msg, ""
            
            response.raise_for_status()

            # 检查是否为 SSE 格式（流式输出）
            if response_text.strip().startswith("data:"):
                print(f"[MiniMax-TTS] 检测到 SSE 格式响应（流式输出）")
                result = self._parse_sse_response(response_text)
                if result is None:
                    error_msg = f"错误：SSE响应解析失败\n\n原始响应内容：\n{response_text[:1000]}"
                    error_info = f"状态: 失败\n错误: SSE响应解析失败"
                    return {"waveform": None, "sample_rate": sample_rate}, error_msg, ""
            else:
                # 非流式输出：解析标准 JSON
                try:
                    result = response.json()
                except Exception as e:
                    error_msg = f"错误：JSON解析失败：{str(e)}\n\n原始响应内容：\n{response_text[:1000]}"
                    error_info = f"状态: 失败\n错误: JSON解析失败"
                    print(f"[MiniMax-TTS] JSON解析错误: {e}")
                    print(f"[MiniMax-TTS] 原始响应: {response_text}")
                    return {"waveform": None, "sample_rate": sample_rate}, error_msg, ""

            # 打印完整响应用于调试
            print(f"[MiniMax-TTS] 完整响应: {json.dumps(result, ensure_ascii=False)}")

            # 处理音频数据（流式和非流式输出格式不同）
            print(f"[MiniMax-TTS] 参数 - 采样率: {sample_rate}, 格式: {audio_format}, 文本: {text[:20]}, 文件名前缀: {filename_prefix}, 流式输出: {enable_stream}")
            
            # 获取音频数据或URL（流式和非流式输出格式不同）
            # MiniMax API的响应格式：
            # - 非流式输出：data.audio 包含URL（以http开头）
            # - 流式输出：data.audio 包含hex编码的音频数据
            audio_hex = ""
            audio_url = ""
            extra_info = {}
            
            # 打印响应结构用于调试
            print(f"[MiniMax-TTS] 响应结构 - keys: {list(result.keys())}")
            if "data" in result:
                data = result.get("data", {})
                print(f"[MiniMax-TTS] data字段 - keys: {list(data.keys())}")
                print(f"[MiniMax-TTS] data字段内容: {json.dumps(data, ensure_ascii=False)}")
            
            if "data" in result:
                data = result.get("data", {})
                audio_data = data.get("audio", "")
                
                # 判断audio字段的内容是URL还是hex编码
                # URL通常以http://或https://开头
                if audio_data.startswith("http://") or audio_data.startswith("https://"):
                    audio_url = audio_data
                    print(f"[MiniMax-TTS] 检测到URL格式: {audio_url}")
                else:
                    audio_hex = audio_data
                    print(f"[MiniMax-TTS] 检测到hex编码格式，长度: {len(audio_hex)}")
            
            print(f"[MiniMax-TTS] 提取结果 - audio_url: {audio_url}, audio_hex长度: {len(audio_hex) if audio_hex else 0}")

            # 获取额外信息
            if "extra_info" in result:
                extra_info = result.get("extra_info", {})

            # 根据输出格式处理音频
            audio_result = None
            
            if audio_url:
                # 检测到URL，使用下载方式（非流式输出）
                print(f"[MiniMax-TTS] 使用URL下载音频: {audio_url}")
                audio_result = self._download_and_convert_audio(audio_url, sample_rate, audio_format, text, filename_prefix, save_file=not enable_stream)
            elif audio_hex:
                # 检测到hex编码，使用hex处理方式（流式输出）
                print(f"[MiniMax-TTS] 使用hex编码的音频数据")
                audio_result = self._process_hex_audio(audio_hex, sample_rate, audio_format, text, filename_prefix, save_file=not enable_stream)
            else:
                # 既没有URL也没有hex
                error_msg = f"错误：响应中未找到音频数据（URL或hex）\n\n响应内容：\n{json.dumps(result, ensure_ascii=False)[:500]}"
                error_info = f"状态: 失败\n错误: 未找到音频数据"
                print(f"[MiniMax-TTS] {error_msg}")
                return {"waveform": None, "sample_rate": sample_rate}, error_info, ""
            
            # 检查是否失败
            if audio_result is None:
                error_msg = "错误：音频处理失败"
                error_info = f"状态: 失败\n错误: 音频处理失败\n\n请检查控制台日志获取详细信息"
                print(f"[MiniMax-TTS] {error_msg}")
                return {"waveform": None, "sample_rate": sample_rate}, error_msg, ""

            audio_tensor, audio_sample_rate, saved_path = audio_result
            
            print(f"[MiniMax-TTS] 音频处理结果 - 张量类型: {type(audio_tensor)}, 形状: {audio_tensor.shape if audio_tensor is not None else 'None'}")
            
            # 生成文件名（不包含扩展名）
            timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
            import re
            clean_text = re.sub(r'[^\w\u4e00-\u9fff]', '', text)
            clean_text = clean_text[:20] if len(clean_text) > 20 else clean_text
            if not clean_text:
                clean_text = "audio"
            
            # 处理文件名前缀，保留完整路径
            # 统一使用正斜杠作为分隔符
            normalized_prefix = filename_prefix.replace('\\', '/')
            # 去除首尾的空格和斜杠
            normalized_prefix = normalized_prefix.strip().strip('/')
            
            filename = f"{normalized_prefix}_{clean_text}_{timestamp}"
            
            # 根据是否保存文件生成不同的处理信息
            if enable_stream:
                process_info = f"状态: 成功\n模型: {model}\n采样率: {audio_sample_rate} Hz\n流式输出: 已启用（未保存文件）"
            else:
                process_info = f"状态: 成功\n模型: {model}\n音频长度: {extra_info.get('audio_length', 0)} ms\n采样率: {audio_sample_rate} Hz\n字数: {extra_info.get('word_count', 0)}\n保存路径: {saved_path}"

            print(f"[MiniMax-TTS] 语音合成成功，音频张量形状: {audio_tensor.shape}")
            print(f"[MiniMax-TTS] 生成文件名: {filename}")
            
            audio_dict = {
                "waveform": audio_tensor,
                "sample_rate": audio_sample_rate
            }
            
            print(f"[MiniMax-TTS] 返回 audio_dict - waveform 类型: {type(audio_dict['waveform'])}")
            return audio_dict, process_info, filename

        except requests.exceptions.Timeout:
            error_msg = "错误：请求超时！\n\n可能原因：\n1. 网络连接不稳定\n2. API 服务器响应缓慢\n3. 文本内容过长"
            return {"waveform": None, "sample_rate": sample_rate}, error_msg, ""
        except requests.exceptions.HTTPError as e:
            error_msg = f"错误：HTTP错误：{e.response.status_code}\n\n请检查：\n1. API Key 是否正确\n2. API 地址是否正确\n3. 账户余额是否充足"
            return {"waveform": None, "sample_rate": sample_rate}, error_msg, ""
        except Exception as e:
            error_msg = f"错误：API调用失败：\n\n{str(e)}"
            print(f"[MiniMax-TTS] 错误: {e}")
            import traceback
            traceback.print_exc()
            return {"waveform": None, "sample_rate": sample_rate}, error_msg, ""

    def _download_and_convert_audio(self, audio_url: str, target_sample_rate: int, audio_format: str, text: str = "", filename_prefix: str = "minimax_tts", save_file: bool = True) -> Optional[Tuple]:
        """
        下载并转换音频为 ComfyUI 音频张量格式，并保存到本地

        ComfyUI 音频张量格式:
        - 形状: (batch_size, samples, channels) 或 (batch_size, samples)
        - 数据类型: float32
        - 数值范围: [-1.0, 1.0]
        - batch_size: 通常为 1
        - samples: 音频样本数
        - channels: 声道数 (1=单声道, 2=双声道)

        Args:
            audio_url: 音频下载 URL
            target_sample_rate: 目标采样率
            audio_format: 音频格式
            text: 用户输入的文本（用于生成文件名）
            filename_prefix: 文件名前缀（默认为 "minimax_tts"）
            save_file: 是否保存文件到本地（默认为 True）

        Returns:
            (audio_tensor, sample_rate, saved_path) 元组，失败返回 None
        """
        try:
            if not TORCH_AVAILABLE:
                print("[MiniMax-TTS] 错误: PyTorch 未安装，无法创建音频张量")
                return None
            
            if not SOUNDFILE_AVAILABLE:
                print("[MiniMax-TTS] 错误: soundfile 未安装，无法读取音频文件")
                return None

            # 下载音频
            print(f"[MiniMax-TTS] 正在下载音频: {audio_url}")
            response = requests.get(audio_url, timeout=60)
            response.raise_for_status()
            audio_bytes = response.content
            print(f"[MiniMax-TTS] 音频下载完成，大小: {len(audio_bytes)} 字节")

            # 保存音频文件到本地（如果需要）
            if save_file:
                saved_path = self._save_audio_bytes_to_file(audio_bytes, text, audio_format, filename_prefix)
            else:
                saved_path = ""
                print(f"[MiniMax-TTS] 流式输出模式，跳过文件保存")

            # 使用 BytesIO 读取音频数据
            audio_buffer = io.BytesIO(audio_bytes)
            
            # 使用 soundfile 读取音频
            # soundfile.read 返回 (audio_data, sample_rate)
            # audio_data 形状: (samples, channels) 或 (samples,) 对于单声道
            audio_data, original_sample_rate = sf.read(audio_buffer)
            print(f"[MiniMax-TTS] 原始音频: 采样率={original_sample_rate} Hz, 形状={audio_data.shape}, 数据类型={audio_data.dtype}")

            # 如果需要重采样，使用高质量的重采样方法
            if original_sample_rate != target_sample_rate:
                print(f"[MiniMax-TTS] 需要重采样: {original_sample_rate} Hz -> {target_sample_rate} Hz")
                try:
                    # 尝试使用 resampy 进行高质量重采样
                    import resampy
                    num_samples = int(len(audio_data) * target_sample_rate / original_sample_rate)
                    if len(audio_data.shape) == 1:
                        audio_data = resampy.resample(audio_data, original_sample_rate, target_sample_rate)
                    else:
                        audio_data = resampy.resample(audio_data, original_sample_rate, target_sample_rate, axis=0)
                    print(f"[MiniMax-TTS] 使用 resampy 重采样完成，新形状: {audio_data.shape}")
                except ImportError:
                    # 如果没有 resampy，使用 scipy.signal.resample
                    print(f"[MiniMax-TTS] resampy 未安装，使用 scipy 重采样")
                    from scipy import signal
                    num_samples = int(len(audio_data) * target_sample_rate / original_sample_rate)
                    audio_data = signal.resample(audio_data, num_samples)
                    print(f"[MiniMax-TTS] 使用 scipy 重采样完成，新形状: {audio_data.shape}")
            else:
                print(f"[MiniMax-TTS] 采样率匹配，无需重采样")

            # 确保音频数据是 float32 类型
            if audio_data.dtype != np.float32:
                audio_data = audio_data.astype(np.float32)
                print(f"[MiniMax-TTS] 转换数据类型为 float32")

            # 检查音频范围，只在必要时进行归一化
            max_val = np.max(np.abs(audio_data))
            print(f"[MiniMax-TTS] 音频最大值: {max_val:.6f}")
            
            # 只有当音频明显超出正常范围时才归一化
            # 正常的 float32 音频数据通常在 [-1.0, 1.0] 范围内
            if max_val > 10.0:
                print(f"[MiniMax-TTS] 音频值异常，进行归一化，原始最大值: {max_val}")
                audio_data = audio_data / max_val
            elif max_val > 1.0 and max_val <= 10.0:
                # 轻微超出范围，可能是整数格式，进行适度归一化
                print(f"[MiniMax-TTS] 音频值轻微超出范围，进行适度归一化，原始最大值: {max_val}")
                audio_data = audio_data / max_val
            else:
                print(f"[MiniMax-TTS] 音频范围正常，无需归一化")

            # 处理维度
            # soundfile.read 返回 (samples,) 或 (samples, channels)
            if len(audio_data.shape) == 1:
                # 单声道，添加通道维度
                audio_data = audio_data.reshape(-1, 1)
            
            # 转换为 PyTorch 张量
            # 先转置为 (channels, samples)
            audio_data = audio_data.T
            
            # 添加 batch 维度
            audio_tensor = torch.from_numpy(audio_data).unsqueeze(0)
            
            print(f"[MiniMax-TTS] 添加 batch 维度，最终形状: {audio_tensor.shape}")

            print(f"[MiniMax-TTS] 音频张量转换完成: 形状={audio_tensor.shape}, 数据类型={audio_tensor.dtype}, 范围=[{audio_tensor.min():.3f}, {audio_tensor.max():.3f}]")
            
            return audio_tensor, target_sample_rate, saved_path

        except ImportError as e:
            print(f"[MiniMax-TTS] 导入错误: {e}")
            print(f"[MiniMax-TTS] 请安装必要的依赖: pip install scipy soundfile")
            return None
        except Exception as e:
            print(f"[MiniMax-TTS] 下载或转换音频失败: {e}")
            import traceback
            traceback.print_exc()
            return None

    def _save_audio_bytes_to_file(self, audio_bytes: bytes, text: str, audio_format: str, filename_prefix: str = "minimax_tts") -> str:
        """
        直接保存音频字节数据到本地文件（用于URL下载的音频）

        Args:
            audio_bytes: 音频字节数据
            text: 用户输入的文本（用于生成文件名）
            audio_format: 音频格式
            filename_prefix: 文件名前缀（默认为 "minimax_tts"）

        Returns:
            保存的文件绝对路径
        """
        try:
            print(f"[MiniMax-TTS] 开始保存音频文件（字节数据）")
            print(f"[MiniMax-TTS] 音频数据大小: {len(audio_bytes)} 字节")
            
            # 获取 ComfyUI 的 output 目录
            output_dir = os.environ.get('COMFYUI_OUTPUT_DIR', None)
            print(f"[MiniMax-TTS] 环境变量 COMFYUI_OUTPUT_DIR: {output_dir}")
            
            # 如果环境变量不存在，尝试从当前目录推断
            if output_dir is None:
                # 检查是否在 custom_nodes 目录下
                current_dir = os.path.dirname(os.path.abspath(__file__))
                print(f"[MiniMax-TTS] 当前目录: {current_dir}")
                if 'custom_nodes' in current_dir:
                    # 从 custom_nodes 目录向上两级到 ComfyUI 根目录
                    comfyui_root = os.path.dirname(os.path.dirname(current_dir))
                    output_dir = os.path.join(comfyui_root, 'output')
                    print(f"[MiniMax-TTS] 检测到 custom_nodes 目录，ComfyUI 根目录: {comfyui_root}")
                else:
                    # 默认使用当前目录下的 output
                    output_dir = os.path.join(current_dir, 'output')
                    print(f"[MiniMax-TTS] 使用默认 output 目录: {output_dir}")
            
            # 确保 output 目录存在
            os.makedirs(output_dir, exist_ok=True)
            print(f"[MiniMax-TTS] Output 目录: {output_dir}")
            
            # 生成文件名：文件名前缀 + 文本前20字 + 日期
            timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
            
            # 清理文本：移除特殊字符，只保留中英文、数字
            import re
            clean_text = re.sub(r'[^\w\u4e00-\u9fff]', '', text)
            clean_text = clean_text[:20] if len(clean_text) > 20 else clean_text
            
            # 如果清理后的文本为空，使用默认名称
            if not clean_text:
                clean_text = "audio"
            
            # 检查文件名前缀是否包含路径分隔符，如果包含则创建子文件夹
            if '\\' in filename_prefix or '/' in filename_prefix:
                # 统一使用正斜杠作为分隔符
                normalized_prefix = filename_prefix.replace('\\', '/')
                parts = normalized_prefix.split('/')
                
                # 过滤空字符串
                parts = [p for p in parts if p.strip()]
                
                if parts:
                    # 最后一个部分是文件名前缀，前面的是文件夹路径
                    actual_prefix = parts[-1]
                    folder_path = os.path.join(output_dir, *parts[:-1])
                    os.makedirs(folder_path, exist_ok=True)
                    print(f"[MiniMax-TTS] 创建子文件夹: {folder_path}")
                else:
                    actual_prefix = filename_prefix
                    folder_path = output_dir
            else:
                actual_prefix = filename_prefix
                folder_path = output_dir
            
            filename = f"{actual_prefix}_{clean_text}_{timestamp}.{audio_format}"
            file_path = os.path.join(folder_path, filename)
            print(f"[MiniMax-TTS] 目标文件路径: {file_path}")
            
            # 直接写入字节数据
            with open(file_path, 'wb') as f:
                f.write(audio_bytes)
            
            print(f"[MiniMax-TTS] 音频文件已成功保存: {file_path}")
            
            # 返回绝对路径
            return os.path.abspath(file_path)
            
        except Exception as e:
            print(f"[MiniMax-TTS] 保存音频文件失败: {e}")
            print(f"[MiniMax-TTS] 错误类型: {type(e).__name__}")
            import traceback
            traceback.print_exc()
            return None

    def _save_audio_to_file(self, audio_tensor: torch.Tensor, sample_rate: int, text: str, audio_format: str, filename_prefix: str = "minimax_tts") -> str:
        """
        保存音频张量到本地文件

        Args:
            audio_tensor: 音频张量
            sample_rate: 采样率
            text: 用户输入的文本（用于生成文件名）
            audio_format: 音频格式
            filename_prefix: 文件名前缀（默认为 "minimax_tts"）

        Returns:
            保存的文件绝对路径
        """
        try:
            print(f"[MiniMax-TTS] 开始保存音频文件")
            print(f"[MiniMax-TTS] 音频张量形状: {audio_tensor.shape}, 数据类型: {audio_tensor.dtype}")
            
            # 获取 ComfyUI 的 output 目录
            output_dir = os.environ.get('COMFYUI_OUTPUT_DIR', None)
            print(f"[MiniMax-TTS] 环境变量 COMFYUI_OUTPUT_DIR: {output_dir}")
            
            # 如果环境变量不存在，尝试从当前目录推断
            if output_dir is None:
                # 检查是否在 custom_nodes 目录下
                current_dir = os.path.dirname(os.path.abspath(__file__))
                print(f"[MiniMax-TTS] 当前目录: {current_dir}")
                if 'custom_nodes' in current_dir:
                    # 从 custom_nodes 目录向上两级到 ComfyUI 根目录
                    comfyui_root = os.path.dirname(os.path.dirname(current_dir))
                    output_dir = os.path.join(comfyui_root, 'output')
                    print(f"[MiniMax-TTS] 检测到 custom_nodes 目录，ComfyUI 根目录: {comfyui_root}")
                else:
                    # 默认使用当前目录下的 output
                    output_dir = os.path.join(current_dir, 'output')
                    print(f"[MiniMax-TTS] 使用默认 output 目录: {output_dir}")
            
            # 确保 output 目录存在
            os.makedirs(output_dir, exist_ok=True)
            print(f"[MiniMax-TTS] Output 目录: {output_dir}")
            
            # 生成文件名：文件名前缀 + 文本前20字 + 日期
            timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
            
            # 清理文本：移除特殊字符，只保留中英文、数字
            import re
            clean_text = re.sub(r'[^\w\u4e00-\u9fff]', '', text)
            clean_text = clean_text[:20] if len(clean_text) > 20 else clean_text
            
            # 如果清理后的文本为空，使用默认名称
            if not clean_text:
                clean_text = "audio"
            
            # 检查文件名前缀是否包含路径分隔符，如果包含则创建子文件夹
            if '\\' in filename_prefix or '/' in filename_prefix:
                # 统一使用正斜杠作为分隔符
                normalized_prefix = filename_prefix.replace('\\', '/')
                parts = normalized_prefix.split('/')
                
                # 过滤空字符串
                parts = [p for p in parts if p.strip()]
                
                if parts:
                    # 最后一个部分是文件名前缀，前面的是文件夹路径
                    actual_prefix = parts[-1]
                    folder_path = os.path.join(output_dir, *parts[:-1])
                    os.makedirs(folder_path, exist_ok=True)
                    print(f"[MiniMax-TTS] 创建子文件夹: {folder_path}")
                else:
                    actual_prefix = filename_prefix
                    folder_path = output_dir
            else:
                actual_prefix = filename_prefix
                folder_path = output_dir
            
            filename = f"{actual_prefix}_{clean_text}_{timestamp}.{audio_format}"
            file_path = os.path.join(folder_path, filename)
            print(f"[MiniMax-TTS] 目标文件路径: {file_path}")
            
            # 将张量转换回 numpy 数组
            if len(audio_tensor.shape) == 3:
                # (1, samples, channels) -> (samples, channels)
                audio_np = audio_tensor.squeeze(0).numpy()
                print(f"[MiniMax-TTS] 张量形状 (1, samples, channels) -> (samples, channels)")
            elif len(audio_tensor.shape) == 2:
                # (1, samples) -> (samples,)
                audio_np = audio_tensor.squeeze(0).numpy()
                print(f"[MiniMax-TTS] 张量形状 (1, samples) -> (samples,)")
            else:
                # (samples,)
                audio_np = audio_tensor.numpy()
                print(f"[MiniMax-TTS] 张量形状 (samples,)")
            
            print(f"[MiniMax-TTS] NumPy 数组形状: {audio_np.shape}, 数据类型: {audio_np.dtype}")
            
            # 使用 soundfile 保存音频
            print(f"[MiniMax-TTS] 开始写入音频文件，格式: {audio_format}, 采样率: {sample_rate}")
            sf.write(file_path, audio_np, sample_rate)
            
            print(f"[MiniMax-TTS] 音频文件已成功保存: {file_path}")
            
            # 返回绝对路径
            return os.path.abspath(file_path)
            
        except Exception as e:
            print(f"[MiniMax-TTS] 保存音频文件失败: {e}")
            print(f"[MiniMax-TTS] 错误类型: {type(e).__name__}")
            import traceback
            traceback.print_exc()
            return None

    def _process_hex_audio(self, audio_hex: str, target_sample_rate: int, audio_format: str, text: str = "", filename_prefix: str = "minimax_tts", save_file: bool = True) -> Optional[Tuple]:
        """
        处理 hex 编码的音频数据

        Args:
            audio_hex: hex 编码的音频数据
            target_sample_rate: 目标采样率
            audio_format: 音频格式
            text: 用户输入的文本（用于生成文件名）
            filename_prefix: 文件名前缀
            save_file: 是否保存文件到本地

        Returns:
            (audio_tensor, sample_rate, saved_path) 元组，失败返回 None
        """
        print(f"[MiniMax-TTS] _process_hex_audio 开始，hex 长度: {len(audio_hex) if audio_hex else 0}")
        
        try:
            if not TORCH_AVAILABLE:
                print("[MiniMax-TTS] 错误: PyTorch 未安装，无法创建音频张量")
                return None
            
            if not SOUNDFILE_AVAILABLE:
                print("[MiniMax-TTS] 错误: soundfile 未安装，无法处理音频文件")
                return None

            if not audio_hex:
                print("[MiniMax-TTS] 错误: audio_hex 为空")
                return None

            # 将 hex 字符串转换为字节
            try:
                audio_bytes = binascii.unhexlify(audio_hex)
                print(f"[MiniMax-TTS] Hex 解码成功，音频数据大小: {len(audio_bytes)} 字节")
            except binascii.Error as e:
                print(f"[MiniMax-TTS] Hex 解码失败: {e}")
                return None

            # 使用 BytesIO 读取音频数据
            audio_buffer = io.BytesIO(audio_bytes)
            
            # 使用 soundfile 读取音频
            try:
                audio_data, sample_rate = sf.read(audio_buffer)
                print(f"[MiniMax-TTS] 音频读取成功，采样率: {sample_rate} Hz，形状: {audio_data.shape}")
            except Exception as e:
                print(f"[MiniMax-TTS] soundfile 读取失败: {e}")
                import traceback
                traceback.print_exc()
                # 尝试使用 WAV 格式读取
                try:
                    audio_buffer.seek(0)
                    audio_data, sample_rate = sf.read(audio_buffer, format='WAV')
                    print(f"[MiniMax-TTS] WAV 格式读取成功，采样率: {sample_rate} Hz，形状: {audio_data.shape}")
                except Exception as e2:
                    print(f"[MiniMax-TTS] WAV 格式读取也失败: {e2}")
                    import traceback
                    traceback.print_exc()
                    return None

            # 转换为 float32
            if audio_data.dtype != np.float32:
                audio_data = audio_data.astype(np.float32)

            # 确保音频数据在 [-1.0, 1.0] 范围内
            max_val = np.max(np.abs(audio_data))
            if max_val > 1.0:
                audio_data = audio_data / max_val
                print(f"[MiniMax-TTS] 音频数据已归一化，原最大值: {max_val}")

            # 处理维度
            # soundfile.read 返回 (samples,) 或 (samples, channels)
            if len(audio_data.shape) == 1:
                # 单声道，添加通道维度
                audio_data = audio_data.reshape(-1, 1)
            
            # 转换为 PyTorch 张量
            # 先转置为 (channels, samples)
            audio_data = audio_data.T
            
            # 添加 batch 维度
            audio_tensor = torch.from_numpy(audio_data).unsqueeze(0)
            
            print(f"[MiniMax-TTS] 添加 batch 维度，最终形状: {audio_tensor.shape}")

            # 保存音频文件到本地（如果需要）
            if save_file:
                saved_path = self._save_audio_to_file(audio_tensor, target_sample_rate, text, audio_format, filename_prefix)
                if saved_path is None:
                    print("[MiniMax-TTS] 保存文件失败")
                    return None
            else:
                saved_path = ""
                print(f"[MiniMax-TTS] 流式输出模式，跳过文件保存")
            
            print(f"[MiniMax-TTS] _process_hex_audio 成功返回")
            return audio_tensor, target_sample_rate, saved_path

        except Exception as e:
            print(f"[MiniMax-TTS] 处理音频失败: {e}")
            print(f"[MiniMax-TTS] 错误类型: {type(e).__name__}")
            import traceback
            traceback.print_exc()
            return None

    def _parse_sse_response(self, response_text: str) -> Optional[Dict]:
        """
        解析 SSE (Server-Sent Events) 格式的响应

        SSE 格式示例:
        data: {"data":{"audio":"..."}}
        data: {"data":{"audio":"..."}}
        data: [DONE]

        Args:
            response_text: SSE 格式的响应文本

        Returns:
            解析后的结果字典，失败返回 None
        """
        try:
            print(f"[MiniMax-TTS] 开始解析 SSE 响应")
            
            # 分割每一行
            lines = response_text.strip().split('\n')
            
            # 收集所有 data 行
            data_lines = []
            for line in lines:
                line = line.strip()
                if line.startswith('data: '):
                    data_content = line[6:]  # 去掉 "data: " 前缀
                    # 检查是否为结束标记
                    if data_content.strip() == '[DONE]':
                        print(f"[MiniMax-TTS] 检测到 SSE 结束标记 [DONE]")
                        continue
                    data_lines.append(data_content)
            
            if not data_lines:
                print(f"[MiniMax-TTS] 错误：未找到有效的 data 行")
                return None
            
            print(f"[MiniMax-TTS] 找到 {len(data_lines)} 个 data 块")
            
            # 解析每个 JSON 数据块
            all_audio_chunks = []
            extra_info = {}
            final_audio_hex = ""
            
            for i, data_content in enumerate(data_lines):
                try:
                    data_obj = json.loads(data_content)
                    print(f"[MiniMax-TTS] 成功解析第 {i+1} 个 data 块")
                    
                    # 提取音频数据
                    data = data_obj.get("data", {})
                    audio_hex = data.get("audio", "")
                    status = data.get("status", 0)
                    
                    print(f"[MiniMax-TTS] 第 {i+1} 个音频块，status: {status}, hex 长度: {len(audio_hex)}")
                    
                    # status = 2 表示最后一个块，包含完整音频
                    if status == 2:
                        final_audio_hex = audio_hex
                        print(f"[MiniMax-TTS] 检测到最终音频块（status=2）")
                    
                    # 获取额外信息（最后一个块）
                    if "extra_info" in data_obj:
                        extra_info = data_obj.get("extra_info", {})
                        
                except json.JSONDecodeError as e:
                    print(f"[MiniMax-TTS] 解析第 {i+1} 个 data 块失败: {e}")
                    print(f"[MiniMax-TTS] 数据内容: {data_content[:200]}")
                    return None
            
            # 使用最终音频块（status=2）
            if not final_audio_hex:
                print(f"[MiniMax-TTS] 错误：没有找到最终音频块（status=2）")
                return None
            
            print(f"[MiniMax-TTS] 使用最终音频块，hex 长度: {len(final_audio_hex)}")
            
            # 构建结果格式 - 与音色设计节点类似的格式
            result = {
                "data": {
                    "audio": final_audio_hex,
                    "status": 2
                },
                "extra_info": extra_info,
                "base_resp": {
                    "status_code": 0,
                    "status_msg": "success"
                }
            }
            
            print(f"[MiniMax-TTS] SSE 响应解析成功")
            return result
            
        except Exception as e:
            print(f"[MiniMax-TTS] SSE 响应解析异常: {e}")
            import traceback
            traceback.print_exc()
            return None


# 节点注册信息
__all__ = ['MiniMaxTTSNode']
