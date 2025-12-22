"""
智谱AI助手节点 - Anuo
支持调用智谱清言 GLM 系列大模型
"""

import json
import threading
from typing import Dict, Any, Tuple

try:
    from zhipuai import ZhipuAI
    ZHIPUAI_AVAILABLE = True
except ImportError:
    ZHIPUAI_AVAILABLE = False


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
__all__ = ['ZhipuAIAssistantAnuo']
