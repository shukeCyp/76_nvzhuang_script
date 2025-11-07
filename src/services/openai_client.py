#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
LLM API 调用工具类
支持文本和图片发送，使用设置中的API Key和中转API配置
支持OpenAI格式的中转API调用Claude等模型
"""

import os
import base64
import requests
import json
from typing import List, Dict, Any, Optional, Union
from models.database import config_manager


class OpenAIClient:
    """LLM API客户端（兼容OpenAI格式的中转API）"""

    def __init__(self):
        """初始化LLM客户端"""
        self.api_key = None
        self.base_url = "https://api.openai.com/v1"
        self.session = None
        self._load_config()

    def _load_config(self):
        """从设置中加载配置"""
        try:
            # 从数据库配置中获取LLM API Key（支持中转API）
            self.api_key = config_manager.get_value('api.llm_key', '')
            print(f"从数据库读取API Key: {'已配置' if self.api_key else '未配置'}")

            # 获取LLM API代理地址（用作base_url）
            llm_proxy = config_manager.get_value('api.llm_proxy', '')
            print(f"从数据库读取代理地址: {llm_proxy if llm_proxy else '未配置'}")

            if llm_proxy:
                # 确保URL有正确的协议
                if not llm_proxy.startswith(('http://', 'https://')):
                    llm_proxy = 'https://' + llm_proxy
                self.base_url = llm_proxy.rstrip('/') + '/v1'
                print(f"使用中转API地址: {self.base_url}")
            else:
                # 重置为默认URL
                self.base_url = "https://api.openai.com/v1"
                print(f"使用默认API地址: {self.base_url}")

            # 从环境变量获取（作为备选）
            if not self.api_key:
                self.api_key = os.getenv('OPENAI_API_KEY', '') or os.getenv('LLM_API_KEY', '')
                if self.api_key:
                    print("使用环境变量中的API Key")

            # 创建会话
            self._create_session()

        except Exception as e:
            print(f"加载LLM配置时发生错误: {e}")

    def _create_session(self):
        """创建HTTP会话"""
        self.session = requests.Session()

        # 设置默认headers
        self.session.headers.update({
            'Authorization': f'Bearer {self.api_key}',
            'Content-Type': 'application/json'
        })

    def _encode_image_to_base64(self, image_path: str) -> str:
        """将图片文件编码为base64格式"""
        try:
            with open(image_path, 'rb') as image_file:
                image_data = image_file.read()
                base64_image = base64.b64encode(image_data).decode('utf-8')

                # 确定图片类型
                ext = os.path.splitext(image_path)[1].lower()
                if ext in ['.jpg', '.jpeg']:
                    mime_type = 'image/jpeg'
                elif ext == '.png':
                    mime_type = 'image/png'
                elif ext == '.gif':
                    mime_type = 'image/gif'
                elif ext == '.webp':
                    mime_type = 'image/webp'
                else:
                    mime_type = 'image/jpeg'  # 默认类型

                return f"data:{mime_type};base64,{base64_image}"

        except Exception as e:
            print(f"编码图片失败 {image_path}: {e}")
            return None

    def _prepare_message_content(self, text: str = None, image_paths: List[str] = None) -> List[Dict]:
        """准备消息内容，支持文本和图片"""
        content = []

        # 添加文本内容
        if text:
            content.append({
                "type": "text",
                "text": text
            })

        # 添加图片内容
        if image_paths:
            for image_path in image_paths:
                if os.path.exists(image_path):
                    base64_image = self._encode_image_to_base64(image_path)
                    if base64_image:
                        content.append({
                            "type": "image_url",
                            "image_url": {
                                "url": base64_image,
                                "detail": "auto"
                            }
                        })
                        print(f"添加图片: {os.path.basename(image_path)}")
                    else:
                        print(f"跳过无效图片: {image_path}")
                else:
                    print(f"图片文件不存在: {image_path}")

        return content

    def chat_completion(self,
                       messages: List[Dict[str, Any]] = None,
                       text: str = None,
                       image_paths: List[str] = None,
                       model: str = "qwen3-14b",
                       max_tokens: int = 1000,
                       temperature: float = 0.7,
                       system_prompt: str = None) -> Dict[str, Any]:
        """
        发送聊天完成请求

        Args:
            messages: 完整的消息列表（如果提供，会忽略text和image_paths）
            text: 文本内容
            image_paths: 图片文件路径列表
            model: 使用的模型
            max_tokens: 最大token数
            temperature: 随机性控制
            system_prompt: 系统提示词

        Returns:
            API响应结果
        """
        # 每次请求前重新加载配置，确保使用最新的设置
        self._load_config()

        if not self.api_key:
            return {
                "error": "未配置LLM API Key，请在设置中配置大模型API密钥",
                "success": False
            }

        try:
            # 准备消息
            if messages is None:
                messages = []

                # 添加系统提示词
                if system_prompt:
                    messages.append({
                        "role": "system",
                        "content": system_prompt
                    })

                # 准备用户消息内容
                content = self._prepare_message_content(text, image_paths)
                if content:
                    messages.append({
                        "role": "user",
                        "content": content
                    })

            if not messages:
                return {
                    "error": "没有提供有效的消息内容",
                    "success": False
                }

            # 构造请求数据
            request_data = {
                "model": model,
                "messages": messages,
                "max_tokens": max_tokens,
                "temperature": temperature
            }

            print(f"发送LLM请求...")
            print(f"模型: {model}")
            print(f"消息数量: {len(messages)}")
            print(f"API地址: {self.base_url}")

            # 发送请求
            response = self.session.post(
                f"{self.base_url}/chat/completions",
                json=request_data,
                timeout=60
            )

            print(f"响应状态码: {response.status_code}")

            if response.status_code == 200:
                result = response.json()
                print("LLM请求成功")
                return {
                    "success": True,
                    "data": result,
                    "content": result.get("choices", [{}])[0].get("message", {}).get("content", ""),
                    "usage": result.get("usage", {})
                }
            else:
                error_msg = f"LLM API请求失败: {response.status_code}"
                try:
                    error_detail = response.json()
                    error_msg += f" - {error_detail.get('error', {}).get('message', 'Unknown error')}"
                except:
                    error_msg += f" - {response.text[:200]}"

                print(error_msg)
                return {
                    "error": error_msg,
                    "success": False,
                    "status_code": response.status_code
                }

        except requests.exceptions.RequestException as e:
            error_msg = f"网络请求失败: {str(e)}"
            print(error_msg)
            return {
                "error": error_msg,
                "success": False
            }
        except Exception as e:
            error_msg = f"LLM请求发生未知错误: {str(e)}"
            print(error_msg)
            return {
                "error": error_msg,
                "success": False
            }

    def analyze_image(self,
                     image_path: str,
                     question: str = "请描述这张图片的内容",
                     model: str = "qwen3-14b",
                     max_tokens: int = 1000) -> Dict[str, Any]:
        """
        分析单张图片

        Args:
            image_path: 图片路径
            question: 要问的问题
            model: 使用的模型
            max_tokens: 最大token数

        Returns:
            分析结果
        """
        return self.chat_completion(
            text=question,
            image_paths=[image_path],
            model=model,
            max_tokens=max_tokens
        )

    def analyze_images(self,
                      image_paths: List[str],
                      question: str = "请分析这些图片并描述它们的内容和关系",
                      model: str = "qwen3-14b",
                      max_tokens: int = 1500) -> Dict[str, Any]:
        """
        分析多张图片

        Args:
            image_paths: 图片路径列表
            question: 要问的问题
            model: 使用的模型
            max_tokens: 最大token数

        Returns:
            分析结果
        """
        return self.chat_completion(
            text=question,
            image_paths=image_paths,
            model=model,
            max_tokens=max_tokens
        )

    def generate_text(self,
                     prompt: str,
                     model: str = "qwen3-14b",
                     max_tokens: int = 1000,
                     temperature: float = 0.7,
                     system_prompt: str = None) -> Dict[str, Any]:
        """
        生成文本内容

        Args:
            prompt: 提示词
            model: 使用的模型
            max_tokens: 最大token数
            temperature: 随机性控制
            system_prompt: 系统提示词

        Returns:
            生成结果
        """
        return self.chat_completion(
            text=prompt,
            model=model,
            max_tokens=max_tokens,
            temperature=temperature,
            system_prompt=system_prompt
        )

    def get_available_models(self) -> List[str]:
        """获取可用的模型列表"""
        try:
            response = self.session.get(f"{self.base_url}/models", timeout=30)
            if response.status_code == 200:
                models_data = response.json()
                models = [model["id"] for model in models_data.get("data", [])]
                # 过滤出支持vision的模型
                vision_models = [m for m in models if any(keyword in m for keyword in ["qwen", "vision"])]
                return sorted(vision_models)
            else:
                print(f"获取模型列表失败: {response.status_code}")
                return ["qwen3-14b", "qwen3-7b", "qwen2.5-7b", "qwen2.5-14b"]
        except Exception as e:
            print(f"获取模型列表时发生错误: {e}")
            return ["qwen3-14b", "qwen3-7b", "qwen2.5-7b", "qwen2.5-14b"]

    def generate_scene_prompt(self,
                             image_path: str,
                             product_info: Dict[str, Any],
                             user_prompt: str = "",
                             model: str = "qwen3-14b") -> Dict[str, Any]:
        """
        生成适合商品的场景提示词

        Args:
            image_path: 商品图片路径
            product_info: 商品信息字典，包含title, category, price等
            user_prompt: 用户输入的提示词
            model: 使用的模型

        Returns:
            包含场景描述和最终提示词的字典
        """
        try:
            # 构建系统提示词
            system_prompt = """"""

            # 构建用户消息
            product_description = f"""
请根据商品图片和信息,在我提供的提示词括号中填入适当的场景并返回。

直接返回提示词文本,不要其他任何说明。提示词需包含:
- 人物特征(性别、年龄、风格等)
- 服装描述(基于图片内容) 
- 场景环境(室内/室外,具体位置等)
- 氛围感受(时尚、休闲、优雅等)
- 光线效果(明暗、色温等)
- 构图要求(人物位置、画面比例等)

示例格式:
input:欧美女模特，穿着我们图片的服饰，在（）行走，画面呈现出日常时尚的感觉，光线暖色、质感真实。模特的身也有点光。模特处在画面中央。9:16尺寸。不要有任何其他的元素。全景镜头。9:16尺寸
output:欧美女模特，穿着我们图片的服饰，在美国纽约布鲁克林街头咖啡馆外中行走，画面呈现出日常时尚的感觉，光线暖色、质感真实。模特的身也有点光。模特处在画面中央。9:16尺寸。不要有任何其他的元素。全景镜头。9:16尺寸

商品信息：
- 标题：{product_info.get('title', '未知商品')}
- 分类：{product_info.get('category', '未知分类')} 
- 价格：{product_info.get('price', '未知价格')}
- 提示词：{user_prompt if user_prompt else ''}
"""

            print(f"🎨 调用场景生成API...")
            print(f"商品: {product_info.get('title', 'Unknown')[:30]}...")
            print(f"用户提示词: {user_prompt[:50] if user_prompt else '无'}...")

            # 调用AI分析
            result = self.analyze_image(
                image_path=image_path,
                question=product_description,
                model=model,
                max_tokens=1500
            )

            if result.get('success'):
                content = result.get('content', '').strip()
                print(f"🤖 场景生成AI响应长度: {len(content)} 字符")

                # 直接使用返回的内容作为最终提示词
                if content:
                    print(f"✅ 场景生成成功")
                    print(f"提示词: {content[:100]}...")

                    return {
                        'success': True,
                        'scene_description': '基于AI分析生成的场景',
                        'final_prompt': content,
                        'original_response': content
                    }
                else:
                    print(f"⚠️ AI返回内容为空")
                    return {
                        'success': False,
                        'error': "AI返回内容为空"
                    }
            else:
                error_msg = result.get('error', 'Unknown error')
                print(f"❌ 场景生成失败: {error_msg}")
                return {
                    'success': False,
                    'error': f"场景生成失败: {error_msg}"
                }

        except Exception as e:
            error_msg = str(e)
            print(f"💥 场景生成异常: {error_msg}")
            return {
                'success': False,
                'error': f"场景生成异常: {error_msg}"
            }

    def test_connection(self) -> Dict[str, Any]:
        """测试连接"""
        return self.generate_text(
            "Hello, this is a test message. Please respond with 'Connection successful!'",
            max_tokens=50
        )


# 创建全局实例
openai_client = OpenAIClient()


def quick_image_analysis(image_path: str, question: str = None) -> str:
    """
    快速图片分析函数

    Args:
        image_path: 图片路径
        question: 问题（可选）

    Returns:
        分析结果文本
    """
    if question is None:
        question = "请详细描述这张图片的内容，包括主要对象、颜色、风格等特征。"

    result = openai_client.analyze_image(image_path, question)

    if result.get("success"):
        return result.get("content", "分析失败")
    else:
        return f"错误: {result.get('error', '未知错误')}"


def quick_text_generation(prompt: str, system_prompt: str = None) -> str:
    """
    快速文本生成函数

    Args:
        prompt: 提示词
        system_prompt: 系统提示词（可选）

    Returns:
        生成的文本
    """
    result = openai_client.generate_text(prompt, system_prompt=system_prompt)

    if result.get("success"):
        return result.get("content", "生成失败")
    else:
        return f"错误: {result.get('error', '未知错误')}"


def quick_scene_generation(image_path: str, product_info: Dict[str, Any], user_prompt: str = "") -> str:
    """
    快速场景生成函数

    Args:
        image_path: 图片路径
        product_info: 商品信息
        user_prompt: 用户提示词

    Returns:
        场景生成结果
    """
    result = openai_client.generate_scene_prompt(image_path, product_info, user_prompt)

    if result.get("success"):
        scene_desc = result.get("scene_description", "")
        final_prompt = result.get("final_prompt", "")
        return f"场景: {scene_desc}\n\n提示词: {final_prompt}"
    else:
        return f"错误: {result.get('error', '未知错误')}"


if __name__ == "__main__":
    # 测试代码
    print("LLM客户端测试")
    print("=" * 50)

    # 测试连接
    print("测试连接...")
    result = openai_client.test_connection()
    if result.get("success"):
        print("✅ 连接成功!")
        print(f"响应: {result.get('content', '')}")
    else:
        print("❌ 连接失败!")
        print(f"错误: {result.get('error', '')}")

    print("\n可用的功能:")
    print("1. openai_client.analyze_image() - 分析单张图片")
    print("2. openai_client.analyze_images() - 分析多张图片")
    print("3. openai_client.generate_text() - 生成文本")
    print("4. quick_image_analysis() - 快速图片分析")
    print("5. quick_text_generation() - 快速文本生成")
    print("\n支持通过中转API调用Claude等模型")