"""
ComfyUI 智谱AI助手插件 - Anuo
Author: Anuo
"""

from .nodes import ZhipuAIAssistantAnuo, ZhipuVisionAIAssistantAnuo
from .minimax_tts import MiniMaxTTSNode
from .minimax_voice_design import MiniMaxVoiceDesignNode
from .minimax_get_voice import MiniMaxGetVoiceNode
from .minimax_delete_voice import MiniMaxDeleteVoiceNode

NODE_CLASS_MAPPINGS = {
    "ZhipuAIAssistantAnuo": ZhipuAIAssistantAnuo,
    "ZhipuVisionAIAssistantAnuo": ZhipuVisionAIAssistantAnuo,
    "MiniMaxTTSNode": MiniMaxTTSNode,
    "MiniMaxVoiceDesignNode": MiniMaxVoiceDesignNode,
    "MiniMaxGetVoiceNode": MiniMaxGetVoiceNode,
    "MiniMaxDeleteVoiceNode": MiniMaxDeleteVoiceNode,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "ZhipuAIAssistantAnuo": "智谱AI助手-Anuo",
    "ZhipuVisionAIAssistantAnuo": "智谱视觉AI助手-Anuo",
    "MiniMaxTTSNode": "MiniMax语音合成-Anuo",
    "MiniMaxVoiceDesignNode": "MiniMax音色设计-Anuo",
    "MiniMaxGetVoiceNode": "MiniMax查询可用音色-Anuo",
    "MiniMaxDeleteVoiceNode": "MiniMax删除音色-Anuo",
}

__all__ = ['NODE_CLASS_MAPPINGS', 'NODE_DISPLAY_NAME_MAPPINGS']
