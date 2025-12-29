"""
MiniMax查询可用音色节点 - Anuo
支持调用 MiniMax 查询可用音色 API
"""

import json
import requests
from typing import Dict, Any, Tuple, List


class MiniMaxGetVoiceNode:
    """
    MiniMax 查询可用音色节点 - Anuo

    功能：
    - 调用 MiniMax 查询可用音色 API
    - 查询不同分类下的音色信息
    - 返回格式化的音色列表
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
                "API地址": ("STRING", {
                    "default": "https://api.minimaxi.com/v1/get_voice",
                    "multiline": False,
                    "tooltip": "查询可用音色 API 地址"
                }),
            },
            "optional": {
                "查询系统音色": ("BOOLEAN", {
                    "default": True,
                    "tooltip": "是否查询系统预定义音色"
                }),
                "查询复刻音色": ("BOOLEAN", {
                    "default": True,
                    "tooltip": "是否查询快速复刻的音色"
                }),
                "查询音色设计音色": ("BOOLEAN", {
                    "default": True,
                    "tooltip": "是否查询音色设计接口生成的音色"
                }),
            },
        }

    RETURN_TYPES = ("STRING", "STRING")
    RETURN_NAMES = ("音色列表", "处理信息")
    FUNCTION = "get_voice"
    CATEGORY = "Anuo-API/MiniMax"
    OUTPUT_NODE = True

    def get_voice(self, **kwargs) -> Tuple[str, str]:
        """
        调用 MiniMax 查询可用音色 API

        返回: (音色列表JSON, 处理信息)
        """
        # 从 kwargs 中提取参数
        api_key = kwargs.get("API密钥", "")
        api_url = kwargs.get("API地址", "https://api.minimaxi.com/v1/get_voice")
        query_system = kwargs.get("查询系统音色", True)
        query_cloning = kwargs.get("查询复刻音色", True)
        query_generation = kwargs.get("查询音色设计音色", True)

        # 验证API密钥
        if not api_key or api_key.strip() == "":
            error_msg = "错误：请输入有效的 API Key！\n\n获取方式：\n访问 https://platform.minimaxi.com/user-center/basic-information/interface-key 获取 API Key"
            return "", error_msg

        # 根据用户选择确定查询类型
        selected_types = []
        if query_system:
            selected_types.append("system")
        if query_cloning:
            selected_types.append("voice_cloning")
        if query_generation:
            selected_types.append("voice_generation")

        # 如果没有选择任何类型，返回错误
        if not selected_types:
            error_msg = "错误：请至少选择一种音色类型进行查询！"
            return "", error_msg

        # 确定API请求的 voice_type 参数
        if len(selected_types) == 3:
            voice_type = "all"
        elif len(selected_types) == 1:
            voice_type = selected_types[0]
        else:
            # 如果选择了多种类型但不是全部，使用 all 然后过滤结果
            voice_type = "all"

        # 构建请求体
        request_data = {
            "voice_type": voice_type,
        }

        # 设置请求头
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }

        # 调用API
        try:
            print(f"[MiniMax-GetVoice] 开始查询可用音色")
            print(f"[MiniMax-GetVoice] 查询类型: {voice_type}")
            print(f"[MiniMax-GetVoice] 用户选择: 系统音色={query_system}, 复刻音色={query_cloning}, 音色设计={query_generation}")
            
            response = requests.post(
                api_url,
                headers=headers,
                json=request_data,
                timeout=30
            )
            
            print(f"[MiniMax-GetVoice] 响应状态码: {response.status_code}")
            print(f"[MiniMax-GetVoice] 响应内容长度: {len(response.content)} 字节")
            
            # 打印原始响应内容（前500字符）用于调试
            response_text = response.text
            print(f"[MiniMax-GetVoice] 原始响应内容（前500字符）:\n{response_text[:500]}")
            
            # 检查响应是否为空
            if not response_text.strip():
                error_msg = "错误：API返回空响应\n\n可能原因：\n1. API Key 无效\n2. API 地址错误\n3. 网络连接问题"
                error_info = f"状态: 失败\n错误: 空响应"
                print(f"[MiniMax-GetVoice] API返回空响应")
                return "", error_msg
            
            response.raise_for_status()

            # 尝试解析 JSON
            try:
                result = response.json()
            except Exception as e:
                error_msg = f"错误：JSON解析失败：{str(e)}\n\n原始响应内容：\n{response_text[:1000]}"
                error_info = f"状态: 失败\n错误: JSON解析失败"
                print(f"[MiniMax-GetVoice] JSON解析错误: {e}")
                print(f"[MiniMax-GetVoice] 原始响应: {response_text}")
                return "", error_msg

            # 打印完整响应用于调试
            print(f"[MiniMax-GetVoice] 完整响应: {json.dumps(result, ensure_ascii=False)}")

            # 检查响应状态 - MiniMax API 使用 base_resp 格式
            base_resp = result.get("base_resp", {})
            if base_resp.get("status_code") != 0:
                error_detail = base_resp.get("status_msg", "未知错误")
                error_msg = f"API返回错误: {error_detail}"
                error_info = f"状态: 失败\n错误: {error_detail}"
                print(f"[MiniMax-GetVoice] {error_msg}")
                return "", error_info

            # 获取音色列表
            system_voices = result.get("system_voice", []) if query_system else []
            voice_cloning = result.get("voice_cloning", []) if query_cloning else []
            voice_generation = result.get("voice_generation", []) if query_generation else []

            # 格式化音色列表
            formatted_list = self._format_voice_list(system_voices, voice_cloning, voice_generation)
            
            # 统计信息
            system_count = len(system_voices)
            cloning_count = len(voice_cloning)
            generation_count = len(voice_generation)
            total_count = system_count + cloning_count + generation_count
            
            process_info = f"状态: 成功\n查询类型: {', '.join(selected_types)}\n\n音色统计:\n- 系统音色: {system_count} 个\n- 快速复刻音色: {cloning_count} 个\n- 文生音色: {generation_count} 个\n- 总计: {total_count} 个"

            print(f"[MiniMax-GetVoice] 查询成功，共找到 {total_count} 个音色")
            
            return formatted_list, process_info

        except requests.exceptions.Timeout:
            error_msg = "错误：请求超时！\n\n可能原因：\n1. 网络连接不稳定\n2. API 服务器响应缓慢"
            return "", error_msg
        except requests.exceptions.HTTPError as e:
            error_msg = f"错误：HTTP错误：{e.response.status_code}\n\n请检查：\n1. API Key 是否正确\n2. API 地址是否正确\n3. 账户余额是否充足"
            return "", error_msg
        except Exception as e:
            error_msg = f"错误：API调用失败：\n\n{str(e)}"
            print(f"[MiniMax-GetVoice] 错误: {e}")
            import traceback
            traceback.print_exc()
            return "", error_msg

    def _format_voice_list(self, system_voices: List[Dict], voice_cloning: List[Dict], voice_generation: List[Dict]) -> str:
        """
        格式化音色列表为易读的文本

        Args:
            system_voices: 系统音色列表
            voice_cloning: 快速复刻音色列表
            voice_generation: 文生音色列表

        Returns:
            格式化的音色列表字符串
        """
        result = []
        
        # 显示系统音色
        if system_voices:
            result.append("=" * 80)
            result.append("【系统音色】")
            result.append("=" * 80)
            for voice in system_voices:
                voice_id = voice.get("voice_id", "")
                voice_name = voice.get("voice_name", "")
                descriptions = voice.get("description", [])
                desc_text = " | ".join(descriptions) if descriptions else "无描述"
                result.append(f"\n音色ID: {voice_id}")
                result.append(f"音色名称: {voice_name}")
                result.append(f"描述: {desc_text}")
                result.append("-" * 80)
        
        # 显示快速复刻音色
        if voice_cloning:
            result.append("\n" + "=" * 80)
            result.append("【快速复刻音色】")
            result.append("=" * 80)
            for voice in voice_cloning:
                voice_id = voice.get("voice_id", "")
                descriptions = voice.get("description", [])
                created_time = voice.get("created_time", "")
                desc_text = " | ".join(descriptions) if descriptions else "无描述"
                result.append(f"\n音色ID: {voice_id}")
                result.append(f"描述: {desc_text}")
                result.append(f"创建时间: {created_time}")
                result.append("-" * 80)
        
        # 显示文生音色
        if voice_generation:
            result.append("\n" + "=" * 80)
            result.append("【文生音色】")
            result.append("=" * 80)
            for voice in voice_generation:
                voice_id = voice.get("voice_id", "")
                descriptions = voice.get("description", [])
                created_time = voice.get("created_time", "")
                desc_text = " | ".join(descriptions) if descriptions else "无描述"
                result.append(f"\n音色ID: {voice_id}")
                result.append(f"描述: {desc_text}")
                result.append(f"创建时间: {created_time}")
                result.append("-" * 80)
        
        if not result:
            result.append("未找到任何音色")
        
        return "\n".join(result)
