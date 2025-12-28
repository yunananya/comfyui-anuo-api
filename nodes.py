"""
智谱AI助手节点 - Anuo
支持调用智谱清言 GLM 系列大模型
"""

import json
import os
import base64
import threading
import io
from typing import Dict, Any, Tuple, List, Optional
import numpy as np

try:
    from zhipuai import ZhipuAI
    ZHIPUAI_AVAILABLE = True
except ImportError:
    ZHIPUAI_AVAILABLE = False

try:
    import torch
    from PIL import Image
    TORCH_AVAILABLE = True
except ImportError:
    TORCH_AVAILABLE = False


class ZhipuAIAssistantAnuo:
    """
    智谱AI助手节点 - Anuo

    功能：
    - 调用智谱清言 GLM 系列大模型
    - 支持自定义 API Key 和 API 地址
    - 支持流式输出
    - 支持多轮对话上下文
    """

    @classmethod
    def INPUT_TYPES(cls) -> Dict[str, Any]:
        """定义节点输入类型"""
        return {
            "required": {
                "🔑API密钥": ("STRING", {
                    "default": "",
                    "multiline": False,
                    "tooltip": "智谱AI API密钥，从 https://open.bigmodel.cn/ 获取"
                }),
                "🌐API地址": ("STRING", {
                    "default": "https://open.bigmodel.cn/api/paas/v4/",
                    "multiline": False,
                    "tooltip": "API基础地址，可使用默认或自建地址"
                }),
                "🤖模型": (["glm-4-plus", "glm-4", "glm-4-flash", "glm-4-flashx", "glm-4-air", "glm-4-airx", "glm-4-long", "glm-3-turbo", "glm-4.5-all", "glm-4.5", "glm-4.5-flash", "glm-4.5-flashx", "glm-4.5-air"], {
                    "default": "glm-4",
                    "tooltip": "选择要使用的模型"
                }),
                "💬用户消息": ("STRING", {
                    "default": "你好，请介绍一下你自己。",
                    "multiline": True,
                    "tooltip": "发送给AI的用户消息"
                }),
                "🎯系统提示词": ("STRING", {
                    "default": "你是一个智能助手，擅长回答各种问题。",
                    "multiline": True,
                    "tooltip": "系统提示词，定义AI的角色和行为"
                }),
                "🌡️温度": ("FLOAT", {
                    "default": 0.7,
                    "min": 0.0,
                    "max": 2.0,
                    "step": 0.1,
                    "tooltip": "温度参数，控制输出的随机性，值越高越随机"
                }),
                "🎲核采样": ("FLOAT", {
                    "default": 0.9,
                    "min": 0.0,
                    "max": 1.0,
                    "step": 0.05,
                    "tooltip": "核采样参数，控制输出多样性"
                }),
                "📏最大Token数": ("INT", {
                    "default": 2000,
                    "min": 1,
                    "max": 128000,
                    "step": 100,
                    "tooltip": "最大生成token数"
                }),
                "♾️启用流式输出": ("BOOLEAN", {
                    "default": False,
                    "tooltip": "是否启用流式输出"
                }),
            },
            "optional": {
                "📜对话上下文": ("STRING", {
                    "default": "[]",
                    "multiline": True,
                    "tooltip": "对话上下文历史（JSON格式），用于多轮对话"
                }),
            },
        }

    RETURN_TYPES = ("STRING", "STRING")
    RETURN_NAMES = ("回复信息", "处理信息")
    FUNCTION = "chat"
    CATEGORY = "Anuo-API/智谱API"
    OUTPUT_NODE = True

    def __init__(self):
        """初始化客户端"""
        self._client = None
        self._lock = threading.Lock()

    def _get_client(self, api_key: str, base_url: str):
        """获取或创建API客户端（线程安全）"""
        with self._lock:
            if not ZHIPUAI_AVAILABLE:
                raise ImportError(
                    "zhipuai 库未安装！请在 ComfyUI 目录执行：pip install zhipuai\n"
                    "或者手动安装：pip install zhipuai -i https://pypi.tuna.tsinghua.edu.cn/simple"
                )

            client_key = f"{api_key}:{base_url}"
            if self._client is None:
                self._client = ZhipuAI(api_key=api_key, base_url=base_url)
            return self._client

    def _parse_context(self, context_str: str) -> list:
        """解析上下文字符串为消息列表"""
        try:
            if isinstance(context_str, str):
                if context_str.strip() == "[]" or context_str.strip() == "":
                    return []
                return json.loads(context_str)
            return context_str if isinstance(context_str, list) else []
        except json.JSONDecodeError:
            return []

    def _build_messages(self, system_prompt: str, user_message: str, context_history: list = None) -> list:
        """构建消息列表"""
        messages = []

        # 添加系统提示词
        if system_prompt and system_prompt.strip():
            messages.append({
                "role": "system",
                "content": system_prompt.strip()
            })

        # 添加历史上下文
        if context_history:
            messages.extend(context_history)

        # 添加当前用户消息
        messages.append({
            "role": "user",
            "content": user_message
        })

        return messages

    def chat(self, **kwargs) -> Tuple[str, str]:
        """
        调用智谱AI API 进行对话

        使用 **kwargs 接收中文参数名
        """
        # 从 kwargs 中提取参数（中文键名）
        api_key = kwargs.get("🔑API密钥", "")
        base_url = kwargs.get("🌐API地址", "https://open.bigmodel.cn/api/paas/v4/")
        model = kwargs.get("🤖模型", "glm-4")
        user_message = kwargs.get("💬用户消息", "")
        system_prompt = kwargs.get("🎯系统提示词", "你是一个智能助手，擅长回答各种问题。")
        temperature = kwargs.get("🌡️温度", 0.7)
        top_p = kwargs.get("🎲核采样", 0.9)
        max_tokens = kwargs.get("📏最大Token数", 2000)
        enable_stream = kwargs.get("♾️启用流式输出", False)
        context_history = kwargs.get("📜对话上下文", "[]")

        # 验证API密钥
        if not api_key or api_key.strip() == "":
            error_msg = "❌ 错误：请输入有效的 API Key！\n\n获取方式：\n访问 https://open.bigmodel.cn/ 注册并获取 API Key"
            return error_msg, f"状态: 失败\n错误: API Key 为空"

        # 验证用户消息
        if not user_message or user_message.strip() == "":
            return "❌ 错误：请输入要发送的消息！", "状态: 失败\n错误: 用户消息为空"

        # 解析上下文历史
        history = self._parse_context(context_history)

        # 构建消息列表
        messages = self._build_messages(system_prompt, user_message, history)

        # 获取客户端
        try:
            client = self._get_client(api_key, base_url)
        except Exception as e:
            return f"❌ 初始化客户端失败：{str(e)}", f"状态: 失败\n错误: {str(e)}"

        # 调用API
        try:
            if enable_stream:
                # 流式输出
                response_text = ""
                response = client.chat.completions.create(
                    model=model,
                    messages=messages,
                    temperature=temperature,
                    top_p=top_p,
                    max_tokens=max_tokens,
                    stream=True,
                )

                for chunk in response:
                    if chunk.choices[0].delta.content:
                        response_text += chunk.choices[0].delta.content

                reply = response_text
                process_info = f"状态: 成功\n模型: {model}\n流式输出: 是\n温度: {temperature}\nTop-P: {top_p}\n最大Token: {max_tokens}"
            else:
                # 非流式输出
                response = client.chat.completions.create(
                    model=model,
                    messages=messages,
                    temperature=temperature,
                    top_p=top_p,
                    max_tokens=max_tokens,
                    stream=False,
                )

                reply = response.choices[0].message.content
                process_info = f"状态: 成功\n模型: {model}\n流式输出: 否\n温度: {temperature}\nTop-P: {top_p}\n最大Token: {max_tokens}\n完成原因: {response.choices[0].finish_reason}"

                # 添加token使用信息
                if hasattr(response, 'usage') and response.usage:
                    process_info += f"\n\nToken使用:\n- 提示Token: {response.usage.prompt_tokens}\n- 完成Token: {response.usage.completion_tokens}\n- 总Token: {response.usage.total_tokens}"

            return reply, process_info

        except Exception as e:
            error_msg = str(e)
            # 友好的错误提示
            if "401" in error_msg or "Unauthorized" in error_msg:
                friendly_error = "❌ API Key 无效或已过期！\n\n请检查：\n1. API Key 是否正确复制\n2. API Key 是否已过期\n3. 访问 https://open.bigmodel.cn/ 获取新的 Key"
            elif "timeout" in error_msg.lower():
                friendly_error = "❌ 请求超时！\n\n可能原因：\n1. 网络连接不稳定\n2. API 服务器响应缓慢\n3. 消息内容过长"
            elif "rate" in error_msg.lower():
                friendly_error = "❌ 请求过于频繁！\n\n请稍后再试，或升级您的 API 套餐。"
            else:
                friendly_error = f"❌ API 调用失败：\n\n{error_msg}"

            return friendly_error, f"状态: 失败\n模型: {model}\n错误: {error_msg}"


# 节点注册信息
__all__ = ['ZhipuAIAssistantAnuo', 'ZhipuVisionAIAssistantAnuo']


class ZhipuVisionAIAssistantAnuo:
    """
    智谱视觉AI助手节点 - Anuo

    功能：
    - 调用智谱清言 GLM-4V 视觉模型
    - 支持图像、视频、文本、文件多种输入
    - 支持自定义 API Key 和 API 地址
    - 支持流式输出
    """

    @classmethod
    def INPUT_TYPES(cls) -> Dict[str, Any]:
        """定义节点输入类型"""
        return {
            "required": {
                "🔑API密钥": ("STRING", {
                    "default": "",
                    "multiline": False,
                    "tooltip": "智谱AI API密钥，从 https://open.bigmodel.cn/ 获取"
                }),
                "🌐API地址": ("STRING", {
                    "default": "https://open.bigmodel.cn/api/paas/v4/",
                    "multiline": False,
                    "tooltip": "API基础地址，可使用默认或自建地址"
                }),
                "🤖模型": (["glm-4v", "glm-4v-plus", "glm-4v-flash", "glm-4.6v", "glm-4.6v-flash"], {
                    "default": "glm-4.6v",
                    "tooltip": "选择要使用的视觉模型"
                }),
                "📝文本提示": ("STRING", {
                    "default": "请描述这张图片的内容。",
                    "multiline": True,
                    "tooltip": "发送给AI的文本提示/问题"
                }),
                "🎯系统提示词": ("STRING", {
                    "default": "你是一个专业的视觉分析助手，擅长理解和分析图像内容。",
                    "multiline": True,
                    "tooltip": "系统提示词，定义AI的角色和行为"
                }),
                "🌡️温度": ("FLOAT", {
                    "default": 0.7,
                    "min": 0.0,
                    "max": 2.0,
                    "step": 0.1,
                    "tooltip": "温度参数，控制输出的随机性"
                }),
                "🎲核采样": ("FLOAT", {
                    "default": 0.9,
                    "min": 0.0,
                    "max": 1.0,
                    "step": 0.05,
                    "tooltip": "核采样参数，控制输出多样性"
                }),
                "📏最大Token数": ("INT", {
                    "default": 2000,
                    "min": 1,
                    "max": 128000,
                    "step": 100,
                    "tooltip": "最大生成token数"
                }),
                "♾️启用流式输出": ("BOOLEAN", {
                    "default": False,
                    "tooltip": "是否启用流式输出"
                }),
            },
            "optional": {
                "🖼️图像": ("IMAGE", {
                    "tooltip": "ComfyUI图像输入（可连接Load Image等节点）"
                }),
                "🎬视频": ("VIDEO", {
                    "tooltip": "ComfyUI视频输入（可连接Load Video等节点）"
                }),
                "📁文件路径": ("STRING", {
                    "default": "",
                    "tooltip": "自定义文件路径（支持图片、视频、文档等）"
                }),
                "📁文件目录": ("STRING", {
                    "default": "",
                    "tooltip": "自定义文件目录，节点会读取目录下的文件"
                }),
                "🔧传输方式": (["自动", "Base64编码", "URL链接"], {
                    "default": "自动",
                    "tooltip": "图像/视频的传输方式"
                }),
                "🎬抽取帧数": ("INT", {
                    "default": 8,
                    "min": 1,
                    "max": 100,
                    "step": 1,
                    "tooltip": "从视频中抽取的帧数（用于视频分析）"
				}),
            },
        }

    RETURN_TYPES = ("STRING", "STRING")
    RETURN_NAMES = ("回复信息", "处理信息")
    FUNCTION = "chat"
    CATEGORY = "Anuo-API/智谱API"
    OUTPUT_NODE = True

    def __init__(self):
        """初始化客户端"""
        self._client = None
        self._lock = threading.Lock()

    def _get_client(self, api_key: str, base_url: str):
        """获取或创建API客户端（线程安全）"""
        with self._lock:
            if not ZHIPUAI_AVAILABLE:
                raise ImportError(
                    "zhipuai 库未安装！请在 ComfyUI 目录执行：pip install zhipuai\n"
                    "或者手动安装：pip install zhipuai -i https://pypi.tuna.tsinghua.edu.cn/simple"
                )

            client_key = f"{api_key}:{base_url}"
            if self._client is None:
                self._client = ZhipuAI(api_key=api_key, base_url=base_url)
            return self._client

    def _encode_image_to_base64(self, image_path: str) -> Optional[str]:
        """将图像文件编码为 Base64"""
        try:
            if not image_path or not os.path.exists(image_path):
                return None

            with open(image_path, "rb") as img_file:
                encoded = base64.b64encode(img_file.read()).decode('utf-8')
                return f"data:image/{self._get_image_extension(image_path)};base64,{encoded}"
        except Exception:
            return None

    def _encode_video_to_base64(self, video_path: str) -> Optional[str]:
        """将视频文件编码为 Base64"""
        try:
            if not video_path or not os.path.exists(video_path):
                return None

            with open(video_path, "rb") as video_file:
                encoded = base64.b64encode(video_file.read()).decode('utf-8')
                return f"data:video/{self._get_video_extension(video_path)};base64,{encoded}"
        except Exception:
            return None

    def _tensor_to_base64(self, image_tensor: torch.Tensor) -> Optional[str]:
        """将ComfyUI图像张量转换为Base64编码"""
        try:
            if not TORCH_AVAILABLE:
                return None

            # 处理tensor维度 (batch, height, width, channels)
            if len(image_tensor.shape) == 3:
                image_tensor = image_tensor.unsqueeze(0)
            elif len(image_tensor.shape) != 4:
                return None

            # 只处理第一张图片
            img = image_tensor[0]

            # 转换为numpy数组
            img_np = img.cpu().numpy()

            # 确保数据类型正确
            if img_np.max() <= 1.0:
                img_np = (img_np * 255).astype(np.uint8)

            # 处理RGBA转RGB
            if img_np.shape[-1] == 4:
                img_np = img_np[:, :, :3]

            # 创建PIL图像
            pil_image = Image.fromarray(img_np.astype(np.uint8))

            # 转换为base64
            buffered = io.BytesIO()
            pil_image.save(buffered, format="PNG")
            encoded = base64.b64encode(buffered.getvalue()).decode('utf-8')
            return f"data:image/png;base64,{encoded}"
        except Exception:
            return None

    def _get_image_extension(self, filepath: str) -> str:
        """获取图像文件扩展名"""
        ext = os.path.splitext(filepath)[1].lower().lstrip('.')
        if ext in ['jpg', 'jpeg']:
            return 'jpeg'
        elif ext == 'png':
            return 'png'
        elif ext == 'gif':
            return 'gif'
        elif ext == 'webp':
            return 'webp'
        else:
            return 'jpeg'

    def _get_video_extension(self, filepath: str) -> str:
        """获取视频文件扩展名"""
        ext = os.path.splitext(filepath)[1].lower().lstrip('.')
        if ext == 'mp4':
            return 'mp4'
        elif ext == 'avi':
            return 'avi'
        elif ext == 'mov':
            return 'mov'
        elif ext == 'webm':
            return 'webm'
        else:
            return 'mp4'

    def _build_vision_content(
        self,
        text_prompt: str,
        image_input: Any = None,
        video_input: Any = None,
        file_path: str = "",
        file_dir: str = "",
        transfer_mode: str = "自动",
        extract_frames: int = 1
    ) -> Tuple[List[Dict], str]:
        """构建视觉消息内容"""
        content = []
        process_info = []

        # 添加文本
        if text_prompt:
            content.append({"type": "text", "text": text_prompt})
            process_info.append("✅ 文本提示: 已添加")

        # 收集所有图像和视频源
        image_sources = []
        video_sources = []

        # 处理图像输入（支持ComfyUI IMAGE类型和文件路径）
        if image_input is not None:
            # 检查是否是torch.Tensor（ComfyUI IMAGE类型）
            if TORCH_AVAILABLE and isinstance(image_input, torch.Tensor):
                base64_data = self._tensor_to_base64(image_input)
                if base64_data:
                    image_sources.append(base64_data)
                    process_info.append("✅ 图像: ComfyUI节点输入（已编码）")
                else:
                    process_info.append("❌ 图像: 编码失败")
            # 检查是否是文件路径字符串
            elif isinstance(image_input, str) and image_input:
                if os.path.exists(image_input):
                    if transfer_mode in ["自动", "Base64编码"]:
                        base64_data = self._encode_image_to_base64(image_input)
                        if base64_data:
                            image_sources.append(base64_data)
                            process_info.append(f"✅ 图像: Base64编码 ({os.path.basename(image_input)})")
                        else:
                            process_info.append(f"❌ 图像: 编码失败")
                    else:
                        image_sources.append(image_input)
                        process_info.append(f"✅ 图像: 文件路径 ({os.path.basename(image_input)})")
                else:
                    process_info.append(f"⚠️ 图像: 路径不存在")

        # 处理视频输入（支持ComfyUI VIDEO类型和IMAGE类型-视频帧序列）
        if video_input is not None:
            # ComfyUI VIDEO 类型通常是字典或元组格式
            video_frames = None
            video_source_info = ""

            if isinstance(video_input, dict):
                # VIDEO 类型可能是字典格式 {"video": tensor, ...} 或 {"frames": tensor, ...}
                if "video" in video_input:
                    video_frames = video_input["video"]
                    video_source_info = "dict[video]"
                elif "frames" in video_input:
                    video_frames = video_input["frames"]
                    video_source_info = "dict[frames]"
                else:
                    # 记录所有可用的键
                    available_keys = list(video_input.keys())
                    process_info.append(f"⚠️ 视频: 字典格式未识别 (可用键: {available_keys})")
            elif isinstance(video_input, (tuple, list)):
                # VIDEO 类型可能是元组格式 (frames, audio) 等
                if len(video_input) > 0:
                    video_frames = video_input[0]
                    video_source_info = f"tuple[0], shape={getattr(video_frames, 'shape', 'N/A')}"
                else:
                    process_info.append("⚠️ 视频: 空元组")
            elif TORCH_AVAILABLE and isinstance(video_input, torch.Tensor):
                # 直接是 tensor
                video_frames = video_input
                video_source_info = f"tensor, shape={video_input.shape}"
            else:
                process_info.append(f"⚠️ 视频: 未知格式 ({type(video_input)})")

            # 处理视频帧
            if video_frames is not None:
                if not TORCH_AVAILABLE:
                    process_info.append("❌ 视频: PyTorch未安装")
                elif not isinstance(video_frames, torch.Tensor):
                    process_info.append(f"❌ 视频: 帧数据不是Tensor ({type(video_frames)})")
                else:
                    # 视频作为图像批次: (batch, height, width, channels)
                    original_shape = video_frames.shape
                    if len(video_frames.shape) == 4:
                        batch_size = video_frames.shape[0]
                    elif len(video_frames.shape) == 3:
                        # 单帧或 (height, width, channels)
                        batch_size = 1
                        video_frames = video_frames.unsqueeze(0)
                    else:
                        batch_size = 1
                        process_info.append(f"⚠️ 视频: 意外的张量形状 {original_shape}")

                    frames_to_extract = min(extract_frames, batch_size)
                    encoded_count = 0

                    for i in range(frames_to_extract):
                        if len(video_frames.shape) == 4:
                            frame = video_frames[i:i+1]
                        else:
                            frame = video_frames.unsqueeze(0) if len(video_frames.shape) == 3 else video_frames
                        base64_data = self._tensor_to_base64(frame)
                        if base64_data:
                            image_sources.append(base64_data)
                            encoded_count += 1

                    if encoded_count > 0:
                        process_info.append(f"✅ 视频: {video_source_info} ({encoded_count}/{batch_size}帧已编码)")
                    else:
                        process_info.append(f"❌ 视频: 编码失败 (shape={original_shape})")
            # 检查是否是文件路径字符串
            elif isinstance(video_input, str) and video_input:
                if os.path.exists(video_input):
                    if transfer_mode in ["自动", "Base64编码"]:
                        base64_data = self._encode_video_to_base64(video_input)
                        if base64_data:
                            video_sources.append(base64_data)
                            process_info.append(f"✅ 视频: Base64编码 ({os.path.basename(video_input)})")
                        else:
                            process_info.append(f"❌ 视频: 编码失败")
                    else:
                        video_sources.append(video_input)
                        process_info.append(f"✅ 视频: 文件路径 ({os.path.basename(video_input)})")
                else:
                    process_info.append(f"⚠️ 视频: 路径不存在")

        # 处理文件路径
        if file_path:
            if os.path.exists(file_path):
                ext = os.path.splitext(file_path)[1].lower()
                if ext in ['.jpg', '.jpeg', '.png', '.gif', '.webp', '.bmp']:
                    if transfer_mode in ["自动", "Base64编码"]:
                        base64_data = self._encode_image_to_base64(file_path)
                        if base64_data:
                            image_sources.append(base64_data)
                            process_info.append(f"✅ 文件(图): Base64编码 ({os.path.basename(file_path)})")
                    else:
                        image_sources.append(file_path)
                        process_info.append(f"✅ 文件(图): {os.path.basename(file_path)}")
                elif ext in ['.mp4', '.avi', '.mov', '.webm', '.mkv']:
                    if transfer_mode in ["自动", "Base64编码"]:
                        base64_data = self._encode_video_to_base64(file_path)
                        if base64_data:
                            video_sources.append(base64_data)
                            process_info.append(f"✅ 文件(视): Base64编码 ({os.path.basename(file_path)})")
                    else:
                        video_sources.append(file_path)
                        process_info.append(f"✅ 文件(视): {os.path.basename(file_path)}")
                else:
                    # 文本文件
                    try:
                        with open(file_path, 'r', encoding='utf-8') as f:
                            file_content = f.read()
                            content.append({"type": "text", "text": f"\n[文件内容: {os.path.basename(file_path)}]\n{file_content}"})
                            process_info.append(f"✅ 文件: {os.path.basename(file_path)}")
                    except:
                        process_info.append(f"❌ 文件: 读取失败")
            else:
                process_info.append(f"⚠️ 文件: 路径不存在")

        # 处理文件目录
        if file_dir and os.path.isdir(file_dir):
            files = os.listdir(file_dir)
            image_files = [f for f in files if f.lower().endswith(('.jpg', '.jpeg', '.png', '.gif', '.webp', '.bmp'))]
            video_files = [f for f in files if f.lower().endswith(('.mp4', '.avi', '.mov', '.webm', '.mkv'))]

            for img_file in image_files[:5]:
                img_path = os.path.join(file_dir, img_file)
                if transfer_mode in ["自动", "Base64编码"]:
                    base64_data = self._encode_image_to_base64(img_path)
                    if base64_data:
                        image_sources.append(base64_data)
                else:
                    image_sources.append(img_path)

            for vid_file in video_files[:2]:
                vid_path = os.path.join(file_dir, vid_file)
                if transfer_mode in ["自动", "Base64编码"]:
                    base64_data = self._encode_video_to_base64(vid_path)
                    if base64_data:
                        video_sources.append(base64_data)
                else:
                    video_sources.append(vid_path)

            process_info.append(f"📁 目录: {len(image_files)}张图片, {len(video_files)}个视频")

        # 将图像和视频添加到content
        for img in image_sources:
            content.append({"type": "image_url", "image_url": {"url": img}})
        for vid in video_sources:
            content.append({"type": "video_url", "video_url": {"url": vid}})

        if not content:
            content.append({"type": "text", "text": text_prompt or "请分析输入的内容"})

        return content, "\n".join(process_info)

    def chat(self, **kwargs) -> Tuple[str, str]:
        """调用智谱视觉AI API 进行对话"""
        # 从 kwargs 中提取参数
        api_key = kwargs.get("🔑API密钥", "")
        base_url = kwargs.get("🌐API地址", "https://open.bigmodel.cn/api/paas/v4/")
        model = kwargs.get("🤖模型", "glm-4v")
        text_prompt = kwargs.get("📝文本提示", "请描述这张图片的内容。")
        system_prompt = kwargs.get("🎯系统提示词", "你是一个专业的视觉分析助手，擅长理解和分析图像内容。")
        temperature = kwargs.get("🌡️温度", 0.7)
        top_p = kwargs.get("🎲核采样", 0.9)
        max_tokens = kwargs.get("📏最大Token数", 2000)
        enable_stream = kwargs.get("♾️启用流式输出", False)
        image_input = kwargs.get("🖼️图像", None)
        video_input = kwargs.get("🎬视频", None)
        file_path = kwargs.get("📁文件路径", "")
        file_dir = kwargs.get("📁文件目录", "")
        transfer_mode = kwargs.get("🔧传输方式", "自动")
        extract_frames = kwargs.get("🎬抽取帧数", 8)

        # 验证API密钥
        if not api_key or api_key.strip() == "":
            error_msg = "❌ 错误：请输入有效的 API Key！\n\n获取方式：\n访问 https://open.bigmodel.cn/ 注册并获取 API Key"
            return error_msg, f"状态: 失败\n错误: API Key 为空"

        # 构建消息内容
        content, input_info = self._build_vision_content(
            text_prompt=text_prompt,
            image_input=image_input,
            video_input=video_input,
            file_path=file_path,
            file_dir=file_dir,
            transfer_mode=transfer_mode,
            extract_frames=extract_frames
        )

        # 构建消息列表
        messages = []
        if system_prompt and system_prompt.strip():
            messages.append({"role": "system", "content": system_prompt.strip()})

        messages.append({"role": "user", "content": content})

        # 获取客户端
        try:
            client = self._get_client(api_key, base_url)
        except Exception as e:
            return f"❌ 初始化客户端失败：{str(e)}", f"状态: 失败\n错误: {str(e)}"

        # 调用API
        try:
            if enable_stream:
                response_text = ""
                response = client.chat.completions.create(
                    model=model,
                    messages=messages,
                    temperature=temperature,
                    top_p=top_p,
                    max_tokens=max_tokens,
                    stream=True,
                )

                for chunk in response:
                    if chunk.choices[0].delta.content:
                        response_text += chunk.choices[0].delta.content

                reply = response_text
                process_info = f"状态: 成功\n模型: {model}\n流式输出: 是\n温度: {temperature}\nTop-P: {top_p}\n最大Token: {max_tokens}\n\n输入信息:\n{input_info}"
            else:
                response = client.chat.completions.create(
                    model=model,
                    messages=messages,
                    temperature=temperature,
                    top_p=top_p,
                    max_tokens=max_tokens,
                    stream=False,
                )

                reply = response.choices[0].message.content
                process_info = f"状态: 成功\n模型: {model}\n流式输出: 否\n温度: {temperature}\nTop-P: {top_p}\n最大Token: {max_tokens}\n完成原因: {response.choices[0].finish_reason}"

                if hasattr(response, 'usage') and response.usage:
                    process_info += f"\n\nToken使用:\n- 提示Token: {response.usage.prompt_tokens}\n- 完成Token: {response.usage.completion_tokens}\n- 总Token: {response.usage.total_tokens}"

                process_info += f"\n\n输入信息:\n{input_info}"

            return reply, process_info

        except Exception as e:
            error_msg = str(e)
            if "401" in error_msg or "Unauthorized" in error_msg:
                friendly_error = "❌ API Key 无效或已过期！\n\n请检查：\n1. API Key 是否正确复制\n2. API Key 是否已过期\n3. 访问 https://open.bigmodel.cn/ 获取新的 Key"
            elif "timeout" in error_msg.lower():
                friendly_error = "❌ 请求超时！\n\n可能原因：\n1. 网络连接不稳定\n2. API 服务器响应缓慢\n3. 文件内容过大"
            elif "rate" in error_msg.lower():
                friendly_error = "❌ 请求过于频繁！\n\n请稍后再试，或升级您的 API 套餐。"
            else:
                friendly_error = f"❌ API 调用失败：\n\n{error_msg}"

            return friendly_error, f"状态: 失败\n模型: {model}\n输入信息:\n{input_info}\n错误: {error_msg}"


# 节点注册信息
__all__ = ['ZhipuAIAssistantAnuo', 'ZhipuVisionAIAssistantAnuo']
