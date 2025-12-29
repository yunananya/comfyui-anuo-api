"""
MiniMax音色设计节点 - Anuo
支持调用 MiniMax 音色设计 API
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


class MiniMaxVoiceDesignNode:
    """
    MiniMax 音色设计节点 - Anuo

    功能：
    - 调用 MiniMax 音色设计 API
    - 根据文本描述生成自定义音色
    - 生成试听音频
    - 保存音频文件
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
                    "default": "https://api.minimaxi.com/v1/voice_design",
                    "multiline": False,
                    "tooltip": "音色设计 API 地址"
                }),
                "音色描述": ("STRING", {
                    "default": "讲述悬疑故事的播音员，声音低沉富有磁性，语速时快时慢，营造紧张神秘的氛围。",
                    "multiline": True,
                    "tooltip": "描述想要的音色特点"
                }),
                "试听文本": ("STRING", {
                    "default": "夜深了，古屋里只有他一人。窗外传来若有若无的脚步声，他屏住呼吸，慢慢地，慢慢地，走向那扇吱呀作响的门……",
                    "multiline": True,
                    "tooltip": "用于生成试听音频的文本（注：试听音频的合成将收取 2 元/万字符的费用）"
                }),
            },
            "optional": {
                "自定义VoiceID": ("STRING", {
                    "default": "",
                    "multiline": False,
                    "tooltip": "自定义生成音色的 voice_id，留空则自动生成"
                }),
                "添加音频节奏标识": ("BOOLEAN", {
                    "default": False,
                    "tooltip": "是否在合成试听音频的末尾添加音频节奏标识"
                }),
                "文件名前缀": ("STRING", {
                    "default": "minimax_voice_design",
                    "multiline": False,
                    "tooltip": "输出音频文件的前缀，文件将保存到 output 目录"
                }),
            },
        }

    RETURN_TYPES = ("AUDIO", "STRING", "STRING")
    RETURN_NAMES = ("音频", "VoiceID", "处理信息")
    FUNCTION = "voice_design"
    CATEGORY = "Anuo-API/MiniMax"
    OUTPUT_NODE = True

    def voice_design(self, **kwargs) -> Tuple[Tuple, str, str]:
        """
        调用 MiniMax 音色设计 API

        返回: ((audio_tensor, sample_rate), voice_id, 处理信息)
        """
        # 从 kwargs 中提取参数
        api_key = kwargs.get("API密钥", "")
        api_url = kwargs.get("API地址", "https://api.minimaxi.com/v1/voice_design")
        prompt = kwargs.get("音色描述", "")
        preview_text = kwargs.get("试听文本", "")
        voice_id = kwargs.get("自定义VoiceID", "")
        aigc_watermark = kwargs.get("添加音频节奏标识", False)
        filename_prefix = kwargs.get("文件名前缀", "minimax_voice_design")

        # 验证API密钥
        if not api_key or api_key.strip() == "":
            error_msg = "错误：请输入有效的 API Key！\n\n获取方式：\n访问 https://platform.minimaxi.com/ 注册并获取 API Key"
            return {"waveform": None, "sample_rate": 32000}, "", error_msg

        # 验证音色描述
        if not prompt or prompt.strip() == "":
            error_msg = "错误：请输入音色描述！"
            return {"waveform": None, "sample_rate": 32000}, "", error_msg

        # 验证试听文本
        if not preview_text or preview_text.strip() == "":
            error_msg = "错误：请输入试听文本！"
            return {"waveform": None, "sample_rate": 32000}, "", error_msg

        # 构建请求体
        request_data = {
            "prompt": prompt,
            "preview_text": preview_text,
        }

        # 添加可选参数
        if voice_id and voice_id.strip():
            request_data["voice_id"] = voice_id.strip()

        if aigc_watermark:
            request_data["aigc_watermark"] = True

        # 设置请求头
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }

        # 调用API
        try:
            print(f"[MiniMax-VoiceDesign] 开始音色设计")
            print(f"[MiniMax-VoiceDesign] 音色描述: {prompt[:50]}...")
            print(f"[MiniMax-VoiceDesign] 试听文本: {preview_text[:50]}...")
            
            response = requests.post(
                api_url,
                headers=headers,
                json=request_data,
                timeout=120
            )
            
            print(f"[MiniMax-VoiceDesign] 响应状态码: {response.status_code}")
            print(f"[MiniMax-VoiceDesign] 响应内容长度: {len(response.content)} 字节")
            
            # 打印原始响应内容（前500字符）用于调试
            response_text = response.text
            print(f"[MiniMax-VoiceDesign] 原始响应内容（前500字符）:\n{response_text[:500]}")
            
            # 检查响应是否为空
            if not response_text.strip():
                error_msg = "错误：API返回空响应\n\n可能原因：\n1. API Key 无效\n2. API 地址错误\n3. 网络连接问题"
                error_info = f"状态: 失败\n错误: 空响应"
                print(f"[MiniMax-VoiceDesign] API返回空响应")
                return {"waveform": None, "sample_rate": 32000}, "", error_msg
            
            response.raise_for_status()

            # 尝试解析 JSON
            try:
                result = response.json()
            except Exception as e:
                error_msg = f"错误：JSON解析失败：{str(e)}\n\n原始响应内容：\n{response_text[:1000]}"
                error_info = f"状态: 失败\n错误: JSON解析失败"
                print(f"[MiniMax-VoiceDesign] JSON解析错误: {e}")
                print(f"[MiniMax-VoiceDesign] 原始响应: {response_text}")
                return {"waveform": None, "sample_rate": 32000}, "", error_msg

            # 打印完整响应用于调试
            print(f"[MiniMax-VoiceDesign] 完整响应: {json.dumps(result, ensure_ascii=False)}")

            # 检查响应状态 - MiniMax API 使用 base_resp 格式
            base_resp = result.get("base_resp", {})
            if base_resp.get("status_code") != 0:
                error_detail = base_resp.get("status_msg", "未知错误")
                error_msg = f"API返回错误: {error_detail}"
                error_info = f"状态: 失败\n错误: {error_detail}"
                print(f"[MiniMax-VoiceDesign] {error_msg}")
                return {"waveform": None, "sample_rate": 32000}, "", error_info

            # 获取 voice_id 和 trial_audio
            voice_id_result = result.get("voice_id", "")
            trial_audio_hex = result.get("trial_audio", "")

            # 验证返回数据
            if not voice_id_result:
                error_msg = "错误：响应中未找到 voice_id"
                error_info = f"状态: 失败\n错误: 未找到 voice_id"
                print(f"[MiniMax-VoiceDesign] {error_msg}")
                return {"waveform": None, "sample_rate": 32000}, "", error_info

            if not trial_audio_hex:
                error_msg = "错误：响应中未找到 trial_audio"
                error_info = f"状态: 失败\n错误: 未找到 trial_audio"
                print(f"[MiniMax-VoiceDesign] {error_msg}")
                return {"waveform": None, "sample_rate": 32000}, voice_id_result, error_info

            # 处理 hex 编码的音频数据
            print(f"[MiniMax-VoiceDesign] 开始处理音频数据")
            print(f"[MiniMax-VoiceDesign] 音频数据长度: {len(trial_audio_hex)} 字符")
            
            audio_result = self._process_hex_audio(trial_audio_hex, prompt, filename_prefix)
            
            # 检查是否失败
            if audio_result is None:
                error_msg = "错误：音频数据处理失败"
                error_info = f"状态: 失败\n错误: 音频数据处理失败\n\n请检查控制台日志获取详细信息"
                print(f"[MiniMax-VoiceDesign] {error_msg}")
                return {"waveform": None, "sample_rate": 32000}, voice_id_result, error_msg

            audio_tensor, audio_sample_rate, saved_path = audio_result
            process_info = f"状态: 成功\nVoiceID: {voice_id_result}\n采样率: {audio_sample_rate} Hz\n音色描述: {prompt[:100]}...\n试听文本: {preview_text[:100]}...\n保存路径: {saved_path}"

            print(f"[MiniMax-VoiceDesign] 音色设计成功，音频张量形状: {audio_tensor.shape}")
            
            audio_dict = {
                "waveform": audio_tensor,
                "sample_rate": audio_sample_rate
            }
            
            return audio_dict, voice_id_result, process_info

        except requests.exceptions.Timeout:
            error_msg = "错误：请求超时！\n\n可能原因：\n1. 网络连接不稳定\n2. API 服务器响应缓慢\n3. 音色设计请求处理时间较长"
            return {"waveform": None, "sample_rate": 32000}, "", error_msg
        except requests.exceptions.HTTPError as e:
            error_msg = f"错误：HTTP错误：{e.response.status_code}\n\n请检查：\n1. API Key 是否正确\n2. API 地址是否正确\n3. 账户余额是否充足"
            return {"waveform": None, "sample_rate": 32000}, "", error_msg
        except Exception as e:
            error_msg = f"错误：API调用失败：\n\n{str(e)}"
            print(f"[MiniMax-VoiceDesign] 错误: {e}")
            import traceback
            traceback.print_exc()
            return {"waveform": None, "sample_rate": 32000}, "", error_msg

    def _process_hex_audio(self, hex_audio: str, prompt: str, filename_prefix: str) -> Optional[Tuple]:
        """
        处理 hex 编码的音频数据

        Args:
            hex_audio: hex 编码的音频字符串
            prompt: 音色描述（用于生成文件名）
            filename_prefix: 文件名前缀

        Returns:
            (audio_tensor, sample_rate, saved_path) 元组，失败返回 None
        """
        try:
            if not TORCH_AVAILABLE:
                print("[MiniMax-VoiceDesign] 错误: PyTorch 未安装，无法创建音频张量")
                return None
            
            if not SOUNDFILE_AVAILABLE:
                print("[MiniMax-VoiceDesign] 错误: soundfile 未安装，无法处理音频文件")
                return None

            # 将 hex 字符串转换为字节
            try:
                audio_bytes = binascii.unhexlify(hex_audio)
                print(f"[MiniMax-VoiceDesign] Hex 解码成功，音频数据大小: {len(audio_bytes)} 字节")
            except binascii.Error as e:
                print(f"[MiniMax-VoiceDesign] Hex 解码失败: {e}")
                return None

            # 使用 BytesIO 读取音频数据
            audio_buffer = io.BytesIO(audio_bytes)
            
            # 尝试使用 soundfile 读取音频
            try:
                audio_data, sample_rate = sf.read(audio_buffer)
                print(f"[MiniMax-VoiceDesign] 音频读取成功，采样率: {sample_rate} Hz，形状: {audio_data.shape}")
            except Exception as e:
                print(f"[MiniMax-VoiceDesign] soundfile 读取失败: {e}")
                # 尝试其他格式
                try:
                    audio_buffer.seek(0)
                    audio_data, sample_rate = sf.read(audio_buffer, format='WAV')
                    print(f"[MiniMax-VoiceDesign] WAV 格式读取成功，采样率: {sample_rate} Hz")
                except Exception as e2:
                    print(f"[MiniMax-VoiceDesign] WAV 格式读取也失败: {e2}")
                    return None

            # 转换为 float32
            if audio_data.dtype != np.float32:
                audio_data = audio_data.astype(np.float32)

            # 确保音频数据在 [-1.0, 1.0] 范围内
            max_val = np.max(np.abs(audio_data))
            if max_val > 1.0:
                audio_data = audio_data / max_val
                print(f"[MiniMax-VoiceDesign] 音频数据已归一化，原最大值: {max_val}")

            # 处理音频维度
            # soundfile.read 返回 (samples,) 或 (samples, channels)
            if len(audio_data.shape) == 1:
                # 单声道，添加通道维度
                audio_data = audio_data.reshape(-1, 1)
            
            # 转换为 ComfyUI 音频张量格式: (batch_size, samples, channels)
            # 先转置为 (channels, samples)
            audio_data = audio_data.T
            
            # 添加 batch 维度
            audio_tensor = torch.from_numpy(audio_data).unsqueeze(0)
            
            print(f"[MiniMax-VoiceDesign] 音频张量创建成功，形状: {audio_tensor.shape}")

            # 保存音频文件
            saved_path = self._save_audio_to_file(audio_tensor, sample_rate, prompt, filename_prefix)
            
            return audio_tensor, sample_rate, saved_path

        except Exception as e:
            print(f"[MiniMax-VoiceDesign] 处理音频时出错: {e}")
            import traceback
            traceback.print_exc()
            return None

    def _save_audio_to_file(self, audio_tensor: torch.Tensor, sample_rate: int, prompt: str, filename_prefix: str = "minimax_voice_design") -> str:
        """
        保存音频张量到本地文件

        Args:
            audio_tensor: 音频张量
            sample_rate: 采样率
            prompt: 音色描述（用于生成文件名）
            filename_prefix: 文件名前缀

        Returns:
            保存的文件绝对路径
        """
        try:
            if not SOUNDFILE_AVAILABLE:
                print("[MiniMax-VoiceDesign] 警告: soundfile 未安装，无法保存音频文件")
                return ""

            # 获取输出目录
            output_dir = os.path.join(os.path.dirname(__file__), "..", "output")
            os.makedirs(output_dir, exist_ok=True)

            # 生成文件名：filename_prefix + 音色描述前20字 + 日期
            timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
            
            # 清理音色描述：移除特殊字符，只保留中英文、数字
            import re
            clean_prompt = re.sub(r'[^\w\u4e00-\u9fff]', '', prompt)
            clean_prompt = clean_prompt[:20] if len(clean_prompt) > 20 else clean_prompt
            
            # 如果清理后的文本为空，使用默认名称
            if not clean_prompt:
                clean_prompt = "voice_design"
            
            filename = f"{filename_prefix}_{clean_prompt}_{timestamp}.wav"
            filepath = os.path.join(output_dir, filename)

            # 转换音频张量格式: (batch_size, samples, channels) -> (samples, channels)
            audio_data = audio_tensor.squeeze(0).T.numpy()

            # 保存音频文件
            sf.write(filepath, audio_data, sample_rate)
            print(f"[MiniMax-VoiceDesign] 音频已保存到: {filepath}")

            return filepath

        except Exception as e:
            print(f"[MiniMax-VoiceDesign] 保存音频文件时出错: {e}")
            return ""
