"""
MiniMax音乐生成节点 - Anuo
支持调用 MiniMax 音乐生成 API
"""

import json
import os
import requests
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


class MiniMaxMusicGenerationNode:
    """
    MiniMax 音乐生成节点 - Anuo

    功能：
    - 调用 MiniMax 音乐生成 API
    - 支持自定义歌词和音乐描述
    - 自动下载并保存音频文件
    - 支持 hex 和 url 两种输出格式
    """

    @classmethod
    def INPUT_TYPES(cls) -> Dict[str, Any]:
        """定义节点输入类型"""
        return {
            "required": {
                "API密钥": ("STRING", {
                    "default": "",
                    "multiline": False,
                    "tooltip": "MiniMax API密钥，从 https://platform.minimaxi.com/user-center/basic-information/interface-key 获取"
                }),
                "歌曲名": ("STRING", {
                    "default": "",
                    "multiline": False,
                    "tooltip": "自定义歌曲名称。如果为空，则使用music"
                }),
                "音乐描述": ("STRING", {
                    "default": "流行音乐, 快乐, 适合在跳舞的派对",
                    "multiline": True,
                    "tooltip": "音乐的描述，用于指定风格、情绪和场景。长度限制：10-2000字符"
                }),
            },
            "optional": {
                "歌词": ("STRING", {
                    "default": "",
                    "multiline": True,
                    "tooltip": "歌曲的歌词。使用\\n分隔每行。支持结构标签：[Intro], [Verse], [Chorus], [Bridge], [Outro]。长度限制：10-3000字符"
                }),
                "流式输出": ("BOOLEAN", {
                    "default": True,
                    "tooltip": "是否启用流式传输。启用后仅支持hex格式"
                }),
                "输出格式": (["hex", "url"], {
                    "default": "hex",
                    "tooltip": "音频返回格式。hex为hex编码，url为下载链接（24小时有效）"
                }),
                "添加水印": ("BOOLEAN", {
                    "default": False,
                    "tooltip": "是否在音频末尾添加水印（仅非流式输出时生效）"
                }),
                "采样率": ([16000, 24000, 32000, 44100], {
                    "default": 44100,
                    "tooltip": "音频采样率"
                }),
                "比特率": ([32000, 64000, 128000, 256000], {
                    "default": 256000,
                    "tooltip": "音频比特率"
                }),
                "音频格式": (["mp3", "wav", "pcm"], {
                    "default": "mp3",
                    "tooltip": "音频编码格式"
                }),
                "文件名前缀": ("STRING", {
                    "default": "minimax_music",
                    "multiline": False,
                    "tooltip": "输出音频文件的前缀，文件将保存到 output 目录"
                }),
            },
        }

    RETURN_TYPES = ("AUDIO", "STRING", "STRING")
    RETURN_NAMES = ("音频", "处理信息", "文件名")
    FUNCTION = "generate_music"
    CATEGORY = "Anuo-API/MiniMax"
    OUTPUT_NODE = True

    def generate_music(self, **kwargs) -> Tuple[Dict, str, str]:
        """
        调用 MiniMax 音乐生成 API

        返回: ({"waveform": audio_tensor, "sample_rate": sample_rate}, 处理信息, 文件名)
        """
        api_key = kwargs.get("API密钥", "")
        prompt = kwargs.get("音乐描述", "")
        song_name = kwargs.get("歌曲名", "")
        lyrics = kwargs.get("歌词", "")
        enable_stream = kwargs.get("流式输出", False)
        output_format = kwargs.get("输出格式", "hex")
        add_watermark = kwargs.get("添加水印", False)
        audio_sample_rate = kwargs.get("采样率", 44100)
        audio_bitrate = kwargs.get("比特率", 256000)
        audio_format = kwargs.get("音频格式", "mp3")
        filename_prefix = kwargs.get("文件名前缀", "minimax_music")

        def create_empty_audio():
            """创建空的音频张量"""
            if TORCH_AVAILABLE:
                return torch.zeros((1, 1, 1), dtype=torch.float32)
            else:
                return None

        if not api_key or api_key.strip() == "":
            error_msg = "错误：请输入有效的 API Key！\n\n获取方式：\n访问 https://platform.minimaxi.com/user-center/basic-information/interface-key 获取 API Key"
            return {"waveform": create_empty_audio(), "sample_rate": audio_sample_rate}, error_msg, ""

        if not prompt or prompt.strip() == "":
            error_msg = "错误：请输入音乐描述！\n\n音乐描述用于指定风格、情绪和场景，长度限制：10-2000字符"
            return {"waveform": create_empty_audio(), "sample_rate": audio_sample_rate}, error_msg, ""

        if len(prompt) < 10 or len(prompt) > 2000:
            error_msg = f"错误：音乐描述长度无效！\n\n当前长度：{len(prompt)} 字符\n有效范围：10-2000 字符"
            return {"waveform": create_empty_audio(), "sample_rate": audio_sample_rate}, error_msg, ""

        if lyrics and len(lyrics) > 3000:
            error_msg = f"错误：歌词长度超出限制！\n\n当前长度：{len(lyrics)} 字符\n最大长度：3000 字符"
            return {"waveform": create_empty_audio(), "sample_rate": audio_sample_rate}, error_msg, ""

        if enable_stream:
            output_format = "hex"

        audio_setting = {
            "sample_rate": audio_sample_rate,
            "bitrate": audio_bitrate,
            "format": audio_format
        }

        request_data = {
            "model": "music-2.0",
            "prompt": prompt.strip(),
            "lyrics": lyrics.strip() if lyrics else "",
            "stream": enable_stream,
            "output_format": output_format,
            "audio_setting": audio_setting,
            "aigc_watermark": add_watermark
        }

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }

        try:
            print(f"[MiniMax-Music] 开始音乐生成")
            print(f"[MiniMax-Music] 模型: music-2.0, 描述长度: {len(prompt)} 字符, 歌词: {'有' if lyrics else '无'}")
            print(f"[MiniMax-Music] 流式输出: {enable_stream}, 输出格式: {output_format}, 添加水印: {add_watermark}")
            print(f"[MiniMax-Music] 音频设置: 采样率={audio_sample_rate}, 比特率={audio_bitrate}, 格式={audio_format}")

            response = requests.post(
                "https://api.minimaxi.com/v1/music_generation",
                headers=headers,
                json=request_data,
                timeout=120
            )

            print(f"[MiniMax-Music] 响应状态码: {response.status_code}")
            print(f"[MiniMax-Music] 响应头 Content-Type: {response.headers.get('Content-Type', 'unknown')}")

            response_text = response.text
            if not response_text.strip():
                error_msg = "错误：API返回空响应\n\n可能原因：\n1. API Key 无效\n2. API 地址错误\n3. 网络连接问题"
                error_info = f"状态: 失败\n错误: 空响应"
                print(f"[MiniMax-Music] API返回空响应")
                return {"waveform": create_empty_audio(), "sample_rate": audio_sample_rate}, error_msg, ""

            response.raise_for_status()

            print(f"[MiniMax-Music] 原始响应内容（前500字符）:\n{response_text[:500]}")

            try:
                result = response.json()
            except Exception as e:
                print(f"[MiniMax-Music] JSON解析错误: {e}")
                print(f"[MiniMax-Music] 尝试解析 SSE 格式响应")
                
                result = self._parse_sse_response(response_text)
                if result is None:
                    error_msg = f"错误：响应解析失败（JSON和SSE都失败）\n\n原始响应内容：\n{response_text[:1000]}"
                    error_info = f"状态: 失败\n错误: 响应解析失败"
                    print(f"[MiniMax-Music] SSE解析也失败")
                    return {"waveform": create_empty_audio(), "sample_rate": audio_sample_rate}, error_msg, ""
                
                print(f"[MiniMax-Music] SSE 响应解析成功")

            print(f"[MiniMax-Music] 完整响应: {json.dumps(result, ensure_ascii=False)}")

            base_resp = result.get("base_resp", {})
            status_code = base_resp.get("status_code", -1)
            if status_code != 0:
                error_msg = f"错误：API返回失败\n\n状态码: {status_code}\n状态信息: {base_resp.get('status_msg', 'unknown')}"
                error_info = f"状态: 失败\n错误: API返回失败"
                print(f"[MiniMax-Music] API返回失败: {base_resp}")
                return {"waveform": create_empty_audio(), "sample_rate": audio_sample_rate}, error_msg, ""

            data = result.get("data", {})
            audio_hex = data.get("audio", "")
            extra_info = result.get("extra_info", {})

            if not audio_hex:
                error_msg = "错误：API返回的音频数据为空\n\n请检查API响应格式"
                error_info = f"状态: 失败\n错误: 音频数据为空"
                print(f"[MiniMax-Music] 音频数据为空")
                return {"waveform": create_empty_audio(), "sample_rate": audio_sample_rate}, error_msg, ""

            audio_result = self._process_hex_audio(
                audio_hex,
                audio_sample_rate,
                audio_format,
                song_name,
                filename_prefix,
                save_file=not enable_stream
            )

            if audio_result is None:
                error_msg = "错误：音频数据处理失败\n\n请检查日志获取详细信息"
                error_info = f"状态: 失败\n错误: 音频数据处理失败"
                return {"waveform": create_empty_audio(), "sample_rate": audio_sample_rate}, error_msg, ""

            audio_tensor, sample_rate, saved_path = audio_result

            music_duration = extra_info.get("music_duration", 0)
            music_channel = extra_info.get("music_channel", 2)
            bitrate = extra_info.get("bitrate", 256000)
            music_size = extra_info.get("music_size", 0)

            timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")

            import re
            if song_name:
                clean_name = re.sub(r'[^\w\u4e00-\u9fff]', '', song_name)
                clean_name = clean_name[:50] if len(clean_name) > 50 else clean_name
            else:
                clean_name = "music"

            output_filename = f"{filename_prefix}_{clean_name}_{timestamp}"

            if enable_stream:
                process_info = f"状态: 成功\n模型: music-2.0\n采样率: {sample_rate} Hz\n声道数: {music_channel}\n比特率: {bitrate}\n时长: {music_duration/1000:.2f} 秒\n文件大小: {music_size/1024:.2f} KB\n描述长度: {len(prompt)} 字符\n歌词: {'有' if lyrics else '无'}\n流式输出: 已启用（未保存文件）"
            else:
                process_info = f"状态: 成功\n模型: music-2.0\n采样率: {sample_rate} Hz\n声道数: {music_channel}\n比特率: {bitrate}\n时长: {music_duration/1000:.2f} 秒\n文件大小: {music_size/1024:.2f} KB\n描述长度: {len(prompt)} 字符\n歌词: {'有' if lyrics else '无'}\n保存路径: {saved_path}"

            return {"waveform": audio_tensor, "sample_rate": sample_rate}, process_info, output_filename

        except requests.exceptions.Timeout:
            error_msg = "错误：请求超时！\n\n可能原因：\n1. 网络连接不稳定\n2. API 服务器响应缓慢\n3. 音乐生成时间过长"
            error_info = f"状态: 失败\n错误: 请求超时"
            print(f"[MiniMax-Music] 请求超时")
            return {"waveform": create_empty_audio(), "sample_rate": audio_sample_rate}, error_msg, ""

        except requests.exceptions.RequestException as e:
            error_msg = f"错误：API调用失败！\n\n{str(e)}"
            error_info = f"状态: 失败\n错误: {str(e)}"
            print(f"[MiniMax-Music] 请求异常: {e}")
            return {"waveform": create_empty_audio(), "sample_rate": audio_sample_rate}, error_msg, ""

        except Exception as e:
            error_msg = f"错误：音乐生成失败！\n\n{str(e)}"
            error_info = f"状态: 失败\n错误: {str(e)}"
            print(f"[MiniMax-Music] 未知错误: {e}")
            import traceback
            traceback.print_exc()
            return {"waveform": create_empty_audio(), "sample_rate": audio_sample_rate}, error_msg, ""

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
            print(f"[MiniMax-Music] 开始解析 SSE 响应")
            
            lines = response_text.strip().split('\n')
            
            data_lines = []
            for line in lines:
                line = line.strip()
                if line.startswith('data: '):
                    data_content = line[6:]
                    if data_content.strip() == '[DONE]':
                        print(f"[MiniMax-Music] 检测到 SSE 结束标记 [DONE]")
                        continue
                    data_lines.append(data_content)
            
            if not data_lines:
                print(f"[MiniMax-Music] 错误：未找到有效的 data 行")
                return None
            
            print(f"[MiniMax-Music] 找到 {len(data_lines)} 个 data 块")
            
            all_audio_chunks = []
            extra_info = {}
            final_audio_hex = ""
            
            for i, data_content in enumerate(data_lines):
                try:
                    data_obj = json.loads(data_content)
                    print(f"[MiniMax-Music] 成功解析第 {i+1} 个 data 块")
                    
                    data = data_obj.get("data", {})
                    audio_hex = data.get("audio", "")
                    status = data.get("status", 0)
                    
                    print(f"[MiniMax-Music] 第 {i+1} 个音频块，status: {status}, hex 长度: {len(audio_hex)}")
                    
                    if status == 2:
                        final_audio_hex = audio_hex
                        print(f"[MiniMax-Music] 检测到最终音频块（status=2）")
                    
                    if "extra_info" in data_obj:
                        extra_info = data_obj.get("extra_info", {})
                        
                except json.JSONDecodeError as e:
                    print(f"[MiniMax-Music] 解析第 {i+1} 个 data 块失败: {e}")
                    print(f"[MiniMax-Music] 数据内容: {data_content[:200]}")
                    return None
            
            if not final_audio_hex:
                print(f"[MiniMax-Music] 错误：没有找到最终音频块（status=2）")
                return None
            
            print(f"[MiniMax-Music] 使用最终音频块，hex 长度: {len(final_audio_hex)}")
            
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
            
            print(f"[MiniMax-Music] SSE 响应解析成功")
            return result
            
        except Exception as e:
            print(f"[MiniMax-Music] SSE 响应解析异常: {e}")
            import traceback
            traceback.print_exc()
            return None

    def _process_hex_audio(self, audio_hex: str, target_sample_rate: int, audio_format: str, song_name: str = "", filename_prefix: str = "minimax_music", save_file: bool = True) -> Optional[Tuple]:
        """
        处理 hex 编码的音频数据

        Args:
            audio_hex: hex 编码的音频数据
            target_sample_rate: 目标采样率
            audio_format: 音频格式
            song_name: 歌曲名称（用于生成文件名）
            filename_prefix: 文件名前缀
            save_file: 是否保存文件到本地

        Returns:
            (audio_tensor, sample_rate, saved_path) 元组，失败返回 None
        """
        print(f"[MiniMax-Music] _process_hex_audio 开始，hex 长度: {len(audio_hex) if audio_hex else 0}")

        try:
            if not TORCH_AVAILABLE:
                print("[MiniMax-Music] 错误: PyTorch 未安装，无法创建音频张量")
                return None

            if not SOUNDFILE_AVAILABLE:
                print("[MiniMax-Music] 错误: soundfile 未安装，无法处理音频文件")
                return None

            if not audio_hex:
                print("[MiniMax-Music] 错误: audio_hex 为空")
                return None

            try:
                audio_bytes = binascii.unhexlify(audio_hex)
                print(f"[MiniMax-Music] Hex 解码成功，音频数据大小: {len(audio_bytes)} 字节")
            except binascii.Error as e:
                print(f"[MiniMax-Music] Hex 解码失败: {e}")
                return None

            audio_buffer = io.BytesIO(audio_bytes)

            try:
                audio_data, sample_rate = sf.read(audio_buffer)
                print(f"[MiniMax-Music] 音频读取成功，采样率: {sample_rate} Hz，形状: {audio_data.shape}")
            except Exception as e:
                print(f"[MiniMax-Music] soundfile 读取失败: {e}")
                import traceback
                traceback.print_exc()
                try:
                    audio_buffer.seek(0)
                    audio_data, sample_rate = sf.read(audio_buffer, format='WAV')
                    print(f"[MiniMax-Music] WAV 格式读取成功，采样率: {sample_rate} Hz，形状: {audio_data.shape}")
                except Exception as e2:
                    print(f"[MiniMax-Music] WAV 格式读取也失败: {e2}")
                    import traceback
                    traceback.print_exc()
                    return None

            if sample_rate != target_sample_rate:
                print(f"[MiniMax-Music] 需要重采样: {sample_rate} Hz -> {target_sample_rate} Hz")
                try:
                    import resampy
                    num_samples = int(len(audio_data) * target_sample_rate / sample_rate)
                    if len(audio_data.shape) == 1:
                        audio_data = resampy.resample(audio_data, sample_rate, target_sample_rate)
                    else:
                        audio_data = resampy.resample(audio_data, sample_rate, target_sample_rate, axis=0)
                    print(f"[MiniMax-Music] 使用 resampy 重采样完成，新形状: {audio_data.shape}")
                except ImportError:
                    from scipy import signal
                    num_samples = int(len(audio_data) * target_sample_rate / sample_rate)
                    audio_data = signal.resample(audio_data, num_samples)
                    print(f"[MiniMax-Music] 使用 scipy 重采样完成，新形状: {audio_data.shape}")
            else:
                print(f"[MiniMax-Music] 采样率匹配，无需重采样")

            if audio_data.dtype != np.float32:
                audio_data = audio_data.astype(np.float32)

            max_val = np.max(np.abs(audio_data))
            print(f"[MiniMax-Music] 音频最大值: {max_val:.6f}")
            
            if max_val > 10.0:
                print(f"[MiniMax-Music] 音频值异常，进行归一化，原始最大值: {max_val}")
                audio_data = audio_data / max_val
            elif max_val > 1.0 and max_val <= 10.0:
                print(f"[MiniMax-Music] 音频值轻微超出范围，进行适度归一化，原始最大值: {max_val}")
                audio_data = audio_data / max_val
            else:
                print(f"[MiniMax-Music] 音频范围正常，无需归一化")

            if len(audio_data.shape) == 1:
                audio_data = audio_data.reshape(-1, 1)

            audio_data = audio_data.T
            audio_tensor = torch.from_numpy(audio_data).unsqueeze(0)

            print(f"[MiniMax-Music] 添加 batch 维度，最终形状: {audio_tensor.shape}")

            if save_file:
                if audio_format.lower() == "mp3":
                    saved_path = self._save_audio_bytes_to_file(audio_bytes, song_name, audio_format, filename_prefix)
                    if saved_path is None:
                        print("[MiniMax-Music] 保存文件失败")
                        return None
                else:
                    saved_path = self._save_audio_to_file(audio_tensor, target_sample_rate, audio_format, song_name, filename_prefix, save_file=True)
                    if saved_path is None:
                        print("[MiniMax-Music] 保存文件失败")
                        return None
            else:
                saved_path = ""

            print(f"[MiniMax-Music] _process_hex_audio 成功返回")
            return audio_tensor, target_sample_rate, saved_path

        except Exception as e:
            print(f"[MiniMax-Music] _process_hex_audio 未知错误: {e}")
            import traceback
            traceback.print_exc()
            return None

    def _save_audio_to_file(self, audio_tensor: torch.Tensor, sample_rate: int, audio_format: str, song_name: str = "", filename_prefix: str = "minimax_music", save_file: bool = True) -> Optional[str]:
        """
        保存音频文件到本地

        Args:
            audio_tensor: 音频张量
            sample_rate: 采样率
            audio_format: 音频格式
            song_name: 歌曲名称（用于生成文件名）
            filename_prefix: 文件名前缀（默认为 "minimax_music"）
            save_file: 是否保存文件到本地

        Returns:
            保存的文件绝对路径，失败返回 None
        """
        try:
            if not save_file:
                print(f"[MiniMax-Music] 跳过文件保存")
                return ""

            print(f"[MiniMax-Music] 开始保存音频文件")
            print(f"[MiniMax-Music] 音频张量形状: {audio_tensor.shape}, 数据类型: {audio_tensor.dtype}")

            output_dir = os.environ.get('COMFYUI_OUTPUT_DIR', None)
            print(f"[MiniMax-Music] 环境变量 COMFYUI_OUTPUT_DIR: {output_dir}")

            if output_dir is None:
                current_dir = os.path.dirname(os.path.abspath(__file__))
                print(f"[MiniMax-Music] 当前目录: {current_dir}")
                if 'custom_nodes' in current_dir:
                    comfyui_root = os.path.dirname(os.path.dirname(current_dir))
                    output_dir = os.path.join(comfyui_root, 'output')
                    print(f"[MiniMax-Music] 检测到 custom_nodes 目录，ComfyUI 根目录: {comfyui_root}")
                else:
                    output_dir = os.path.join(current_dir, 'output')
                    print(f"[MiniMax-Music] 使用默认 output 目录: {output_dir}")

            os.makedirs(output_dir, exist_ok=True)
            print(f"[MiniMax-Music] Output 目录: {output_dir}")

            timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")

            import re
            if song_name:
                clean_name = re.sub(r'[^\w\u4e00-\u9fff]', '', song_name)
                clean_name = clean_name[:50] if len(clean_name) > 50 else clean_name
            else:
                clean_name = "music"

            filename = f"{filename_prefix}_{clean_name}_{timestamp}.{audio_format}"
            file_path = os.path.join(output_dir, filename)

            audio_np = audio_tensor.squeeze(0).numpy()
            if len(audio_np.shape) == 1:
                audio_np = audio_np.reshape(-1, 1)

            sf.write(file_path, audio_np, sample_rate, format=audio_format.upper())

            print(f"[MiniMax-Music] 音频文件已成功保存: {file_path}")

            return os.path.abspath(file_path)

        except Exception as e:
            print(f"[MiniMax-Music] 保存音频文件失败: {e}")
            print(f"[MiniMax-Music] 错误类型: {type(e).__name__}")
            import traceback
            traceback.print_exc()
            return None

    def _save_audio_bytes_to_file(self, audio_bytes: bytes, song_name: str, audio_format: str, filename_prefix: str = "minimax_music") -> str:
        """
        直接保存音频字节数据到本地文件（用于MP3等格式）

        Args:
            audio_bytes: 音频字节数据
            song_name: 歌曲名称（用于生成文件名）
            audio_format: 音频格式
            filename_prefix: 文件名前缀（默认为 "minimax_music"）

        Returns:
            保存的文件绝对路径
        """
        try:
            print(f"[MiniMax-Music] 开始保存音频文件（字节数据）")
            print(f"[MiniMax-Music] 音频数据大小: {len(audio_bytes)} 字节")
            
            output_dir = os.environ.get('COMFYUI_OUTPUT_DIR', None)
            print(f"[MiniMax-Music] 环境变量 COMFYUI_OUTPUT_DIR: {output_dir}")
            
            if output_dir is None:
                current_dir = os.path.dirname(os.path.abspath(__file__))
                print(f"[MiniMax-Music] 当前目录: {current_dir}")
                if 'custom_nodes' in current_dir:
                    comfyui_root = os.path.dirname(os.path.dirname(current_dir))
                    output_dir = os.path.join(comfyui_root, 'output')
                    print(f"[MiniMax-Music] 检测到 custom_nodes 目录，ComfyUI 根目录: {comfyui_root}")
                else:
                    output_dir = os.path.join(current_dir, 'output')
                    print(f"[MiniMax-Music] 使用默认 output 目录: {output_dir}")
            
            os.makedirs(output_dir, exist_ok=True)
            print(f"[MiniMax-Music] Output 目录: {output_dir}")
            
            timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
            
            import re
            if song_name:
                clean_name = re.sub(r'[^\w\u4e00-\u9fff]', '', song_name)
                clean_name = clean_name[:50] if len(clean_name) > 50 else clean_name
            else:
                clean_name = "music"

            filename = f"{filename_prefix}_{clean_name}_{timestamp}.{audio_format}"
            file_path = os.path.join(output_dir, filename)
            
            with open(file_path, 'wb') as f:
                f.write(audio_bytes)
            
            print(f"[MiniMax-Music] 音频文件已成功保存: {file_path}")
            
            return os.path.abspath(file_path)

        except Exception as e:
            print(f"[MiniMax-Music] 保存音频文件失败: {e}")
            print(f"[MiniMax-Music] 错误类型: {type(e).__name__}")
            import traceback
            traceback.print_exc()
            return None


NODE_CLASS_MAPPINGS = {
    "MiniMaxMusicGenerationNode": MiniMaxMusicGenerationNode,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "MiniMaxMusicGenerationNode": "MiniMax音乐生成-Anuo",
}
