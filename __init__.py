"""
ComfyUI 智谱AI助手插件 - Anuo
Author: Anuo
"""

from .nodes import ZhipuAIAssistantAnuo, ZhipuVisionAIAssistantAnuo
from .minimax_tts import MiniMaxTTSNode

NODE_CLASS_MAPPINGS = {
    "ZhipuAIAssistantAnuo": ZhipuAIAssistantAnuo,
    "ZhipuVisionAIAssistantAnuo": ZhipuVisionAIAssistantAnuo,
    "MiniMaxTTSNode": MiniMaxTTSNode,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "ZhipuAIAssistantAnuo": "智谱AI助手-Anuo",
    "ZhipuVisionAIAssistantAnuo": "智谱视觉AI助手-Anuo",
    "MiniMaxTTSNode": "MiniMax语音合成-Anuo",
}

__all__ = ['NODE_CLASS_MAPPINGS', 'NODE_DISPLAY_NAME_MAPPINGS']
