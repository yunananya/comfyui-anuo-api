"""
MiniMax删除音色节点 - Anuo
支持调用 MiniMax 删除音色 API
"""

import json
import requests
from typing import Dict, Any, Tuple


class MiniMaxDeleteVoiceNode:
    """
    MiniMax 删除音色节点 - Anuo

    功能：
    - 调用 MiniMax 删除音色 API
    - 删除通过 Voice Cloning API 和 Voice Generation API 生成的音色
    - 返回删除结果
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
                    "default": "https://api.minimaxi.com/v1/delete_voice",
                    "multiline": False,
                    "tooltip": "删除音色 API 地址"
                }),
                "音色类型": (["快速复刻音色", "音色设计生成的音色"], {
                    "default": "音色设计生成的音色",
                    "tooltip": "音色类型：快速复刻音色/音色设计生成的音色"
                }),
                "音色ID": ("STRING", {
                    "default": "",
                    "multiline": False,
                    "tooltip": "要删除的音色 ID"
                }),
            },
        }

    RETURN_TYPES = ("STRING",)
    RETURN_NAMES = ("处理信息",)
    FUNCTION = "delete_voice"
    CATEGORY = "Anuo-API/MiniMax"
    OUTPUT_NODE = True

    def delete_voice(self, **kwargs) -> Tuple[str]:
        """
        调用 MiniMax 删除音色 API

        返回: (处理信息)
        """
        # 从 kwargs 中提取参数
        api_key = kwargs.get("API密钥", "")
        api_url = kwargs.get("API地址", "https://api.minimaxi.com/v1/delete_voice")
        voice_type_cn = kwargs.get("音色类型", "音色设计生成的音色")
        voice_id = kwargs.get("音色ID", "")

        # 将中文音色类型映射为英文 API 参数
        voice_type_map = {
            "快速复刻音色": "voice_cloning",
            "音色设计生成的音色": "voice_generation"
        }
        voice_type = voice_type_map.get(voice_type_cn, "voice_generation")

        # 验证API密钥
        if not api_key or api_key.strip() == "":
            error_msg = "错误：请输入有效的 API Key！\n\n获取方式：\n访问 https://platform.minimaxi.com/user-center/basic-information/interface-key 获取 API Key"
            return error_msg

        # 验证音色ID
        if not voice_id or voice_id.strip() == "":
            error_msg = "错误：请输入要删除的音色 ID！"
            return error_msg

        # 构建请求体
        request_data = {
            "voice_type": voice_type,
            "voice_id": voice_id.strip(),
        }

        # 设置请求头
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }

        # 调用API
        try:
            print(f"[MiniMax-DeleteVoice] 开始删除音色")
            print(f"[MiniMax-DeleteVoice] 音色类型: {voice_type}")
            print(f"[MiniMax-DeleteVoice] 音色ID: {voice_id}")
            
            response = requests.post(
                api_url,
                headers=headers,
                json=request_data,
                timeout=30
            )
            
            print(f"[MiniMax-DeleteVoice] 响应状态码: {response.status_code}")
            print(f"[MiniMax-DeleteVoice] 响应内容长度: {len(response.content)} 字节")
            
            # 打印原始响应内容（前500字符）用于调试
            response_text = response.text
            print(f"[MiniMax-DeleteVoice] 原始响应内容（前500字符）:\n{response_text[:500]}")
            
            # 检查响应是否为空
            if not response_text.strip():
                error_msg = "错误：API返回空响应\n\n可能原因：\n1. API Key 无效\n2. API 地址错误\n3. 网络连接问题"
                print(f"[MiniMax-DeleteVoice] API返回空响应")
                return error_msg
            
            response.raise_for_status()

            # 尝试解析 JSON
            try:
                result = response.json()
            except Exception as e:
                error_msg = f"错误：JSON解析失败：{str(e)}\n\n原始响应内容：\n{response_text[:1000]}"
                print(f"[MiniMax-DeleteVoice] JSON解析错误: {e}")
                print(f"[MiniMax-DeleteVoice] 原始响应: {response_text}")
                return error_msg

            # 打印完整响应用于调试
            print(f"[MiniMax-DeleteVoice] 完整响应: {json.dumps(result, ensure_ascii=False)}")

            # 检查响应状态 - MiniMax API 使用 base_resp 格式
            base_resp = result.get("base_resp", {})
            if base_resp.get("status_code") != 0:
                error_detail = base_resp.get("status_msg", "未知错误")
                error_msg = f"API返回错误: {error_detail}"
                print(f"[MiniMax-DeleteVoice] {error_msg}")
                return error_msg

            # 获取删除结果
            deleted_voice_id = result.get("voice_id", "")
            created_time = result.get("created_time", "")

            # 格式化处理信息
            process_info = f"状态: 成功\n\n删除详情:\n- 音色ID: {deleted_voice_id}\n- 音色类型: {voice_type_cn}\n- 创建时间: {created_time}\n\n⚠️ 注意：删除后，该 voice_id 将无法再次使用。"

            print(f"[MiniMax-DeleteVoice] 删除成功，音色ID: {deleted_voice_id}")
            
            return process_info

        except requests.exceptions.Timeout:
            error_msg = "错误：请求超时！\n\n可能原因：\n1. 网络连接不稳定\n2. API 服务器响应缓慢"
            return error_msg
        except requests.exceptions.HTTPError as e:
            error_msg = f"错误：HTTP错误：{e.response.status_code}\n\n请检查：\n1. API Key 是否正确\n2. API 地址是否正确\n3. 账户余额是否充足"
            return error_msg
        except Exception as e:
            error_msg = f"错误：API调用失败：\n\n{str(e)}"
            print(f"[MiniMax-DeleteVoice] 错误: {e}")
            import traceback
            traceback.print_exc()
            return error_msg
