"""
ComfyUI 智谱AI助手插件 - Anuo
Author: Anuo
"""

from .nodes import ZhipuAIAssistantAnuo, ZhipuVisionAIAssistantAnuo
from .minimax_tts import MiniMaxTTSNode
from .minimax_voice_design import MiniMaxVoiceDesignNode

NODE_CLASS_MAPPINGS = {
    "ZhipuAIAssistantAnuo": ZhipuAIAssistantAnuo,
    "ZhipuVisionAIAssistantAnuo": ZhipuVisionAIAssistantAnuo,
    "MiniMaxTTSNode": MiniMaxTTSNode,
    "MiniMaxVoiceDesignNode": MiniMaxVoiceDesignNode,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "ZhipuAIAssistantAnuo": "智谱AI助手-Anuo",
    "ZhipuVisionAIAssistantAnuo": "智谱视觉AI助手-Anuo",
    "MiniMaxTTSNode": "MiniMax语音合成-Anuo",
    "MiniMaxVoiceDesignNode": "MiniMax音色设计-Anuo",
}

__all__ = ['NODE_CLASS_MAPPINGS', 'NODE_DISPLAY_NAME_MAPPINGS']
