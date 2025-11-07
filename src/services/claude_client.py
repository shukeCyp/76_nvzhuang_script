#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Claude API 调用工具类
支持文本和图片发送，使用设置中的API Key和代理配置
"""

import os
import base64
import requests
import json
from typing import List, Dict, Any, Optional, Union
from models.database import config_manager


class ClaudeClient:
    """Claude API客户端"""

    def __init__(self):
        """初始化Claude客户端"""
        self.api_key = None
        self.base_url = "https://api.anthropic.com/v1"
        self.session = None
        self._load_config()

    def _load_config(self):
        """从设置中加载配置"""
        try:
            # 从数据库配置中获取API Key
            self.api_key = config_manager.get_value('api.llm_key', '')

            # 获取代理配置
            proxy_url = config_manager.get_value('api.llm_proxy', '')

            # 从环境变量获取（作为备选）
            if not self.api_key:
                self.api_key = os.getenv('ANTHROPIC_API_KEY', '')

            # 创建会话
            self._create_session(proxy_url)

        except Exception as e:
            print(f"加载Claude配置时发生错误: {e}")

    def _create_session(self, proxy_url=None):
        """创建HTTP会话"""
        self.session = requests.Session()

        # 设置代理
        if proxy_url:
            self.session.proxies = {
                'http': proxy_url,
                'https': proxy_url
            }
            print(f"使用代理: {proxy_url}")

        # 设置默认headers
        self.session.headers.update({
            'x-api-key': self.api_key,
            'Content-Type': 'application/json',
            'anthropic-version': '2023-06-01'
        })

    def _encode_image_to_base64(self, image_path: str) -> str:
        """将图片文件编码为base64格式"""
        try:
            with open(image_path, 'rb') as image_file:
                image_data = image_file.read()
                base64_image = base64.b64encode(image_data).decode('utf-8')
                return base64_image

        except Exception as e:
            print(f"编码图片失败 {image_path}: {e}")
            return None

    def _get_image_media_type(self, image_path: str) -> str:
        """获取图片的媒体类型"""
        ext = os.path.splitext(image_path)[1].lower()
        if ext in ['.jpg', '.jpeg']:
            return 'image/jpeg'
        elif ext == '.png':
            return 'image/png'
        elif ext == '.gif':
            return 'image/gif'
        elif ext == '.webp':
            return 'image/webp'
        else:
            return 'image/jpeg'  # 默认类型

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
                        media_type = self._get_image_media_type(image_path)
                        content.append({
                            "type": "image",
                            "source": {
                                "type": "base64",
                                "media_type": media_type,
                                "data": base64_image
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
        if not self.api_key:
            return {
                "error": "未配置Claude API Key，请在设置中配置LLM API密钥",
                "success": False
            }

        try:
            # 准备消息
            if messages is None:
                messages = []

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

            # 添加系统提示词
            if system_prompt:
                request_data["system"] = system_prompt

            print(f"发送Claude请求...")
            print(f"模型: {model}")
            print(f"消息数量: {len(messages)}")

            # 发送请求
            response = self.session.post(
                f"{self.base_url}/messages",
                json=request_data,
                timeout=60
            )

            print(f"响应状态码: {response.status_code}")

            if response.status_code == 200:
                result = response.json()
                print("Claude请求成功")

                # 提取内容
                content = ""
                if "content" in result and len(result["content"]) > 0:
                    content = result["content"][0].get("text", "")

                return {
                    "success": True,
                    "data": result,
                    "content": content,
                    "usage": result.get("usage", {})
                }
            else:
                error_msg = f"Claude API请求失败: {response.status_code}"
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
            error_msg = f"Claude请求发生未知错误: {str(e)}"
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

    def test_connection(self) -> Dict[str, Any]:
        """测试连接"""
        return self.generate_text(
            "Hello, this is a test message. Please respond with 'Connection successful!'",
            max_tokens=50
        )


# 创建全局实例
claude_client = ClaudeClient()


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

    result = claude_client.analyze_image(image_path, question)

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
    result = claude_client.generate_text(prompt, system_prompt=system_prompt)

    if result.get("success"):
        return result.get("content", "生成失败")
    else:
        return f"错误: {result.get('error', '未知错误')}"


if __name__ == "__main__":
    # 测试代码
    print("Claude客户端测试")
    print("=" * 50)

    # 测试连接
    print("测试连接...")
    result = claude_client.test_connection()
    if result.get("success"):
        print("✅ 连接成功!")
        print(f"响应: {result.get('content', '')}")
    else:
        print("❌ 连接失败!")
        print(f"错误: {result.get('error', '')}")

    print("\n可用的功能:")
    print("1. claude_client.analyze_image() - 分析单张图片")
    print("2. claude_client.analyze_images() - 分析多张图片")
    print("3. claude_client.generate_text() - 生成文本")
    print("4. quick_image_analysis() - 快速图片分析")
    print("5. quick_text_generation() - 快速文本生成")