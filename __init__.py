"""
ComfyUI 智谱AI助手插件 - Anuo
Author: Anuo
"""

from .nodes import ZhipuAIAssistantAnuo, ZhipuVisionAIAssistantAnuo

NODE_CLASS_MAPPINGS = {
    "ZhipuAIAssistantAnuo": ZhipuAIAssistantAnuo,
    "ZhipuVisionAIAssistantAnuo": ZhipuVisionAIAssistantAnuo,
}

NODE_DISPLAY_NAME_MAPPINGS = {
    "ZhipuAIAssistantAnuo": "智谱AI助手-Anuo",
    "ZhipuVisionAIAssistantAnuo": "智谱视觉AI助手-Anuo",
}

__all__ = ['NODE_CLASS_MAPPINGS', 'NODE_DISPLAY_NAME_MAPPINGS']
