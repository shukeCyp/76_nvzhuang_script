#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
视频分析服务
重构自原 video.py
"""

import os
import json
import logging
import re
from pathlib import Path
from typing import Dict, Any
from datetime import datetime
from google import genai
from google.genai import types
import time
from core.constants import VIDEO_ANALYSIS_SYSTEM_PROMPT, GEMINI_MODEL

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def extract_first_code_block(text):
    """
    从文本中提取第一个被三个反引号包裹的代码块
    如果没有找到代码块，则返回整个文本内容

    参数:
    text (str): 包含代码块或纯文本的内容

    返回:
    str: 提取到的代码块内容或整个文本
    """
    # 匹配任何被```包裹的代码块，可能包含language标识
    pattern = r"```(?:\w*\s*)?\n?([\s\S]*?)\n?```"

    match = re.search(pattern, text)
    if match:
        return match.group(1).strip()
    else:
        # 如果没有找到代码块，返回整个文本
        return text.strip()


def analyze_video(video_path: str, api_key: str, model: str = GEMINI_MODEL) -> str:
    """
    分析视频中的动作并生成详细提示词
    
    Args:
        video_path: 视频文件路径
        api_key: Gemini API 密钥
        model: 使用的模型名称
        
    Returns:
        动作分析结果
    """
    print(f"🔍 开始分析视频动作: {video_path}")
    
    if not os.path.exists(video_path):
        raise FileNotFoundError(f"❌ 视频文件不存在: {video_path}")
    
    # 使用常量文件中的系统提示词
    system_prompt = VIDEO_ANALYSIS_SYSTEM_PROMPT
    try:
        # 初始化客户端
        client = genai.Client(api_key=api_key)
        print(f"✅ 成功初始化 Gemini 客户端: {model}")
        
        # 读取视频文件
        video_bytes = open(video_path, 'rb').read()
        
        # 调用API分析视频
        response = client.models.generate_content(
            model=model,
            contents=types.Content(
                parts=[
                    types.Part(
                        inline_data=types.Blob(data=video_bytes, mime_type='video/mp4')
                    ),
                    types.Part(text=system_prompt)
                ]
            )
        )
        
        print("✅ 视频分析完成")
        content = response.text
        print("LLM 分析结果:", content)
        
        # 提取结果
        if "<data>" in content and "</data>" in content:
            analysis = re.search(r'<data>(.*?)</data>', content, re.DOTALL).group(1).strip()
            return analysis
        else:
            analysis = extract_first_code_block(content)
            return analysis
            
    except Exception as e:
        print(f"❌ 视频分析失败: {e}")
        return f"分析失败: {str(e)}"


def main():
    """主函数 - 直接视频分析版本"""
    print("🎬 视频动作分析器 - 直接视频分析版本")
    print("=" * 50)
    
    # ⚠️ 在这里直接配置你的API密钥和视频路径
    API_KEY = "AIzaSyCxfB6FX0immlfSiTTC438ukVjxzVcBU9Y"  # 替换为你的实际API密钥
    VIDEO_PATH = "/Users/chaiyapeng/Downloads/aaaa.mp4"    # 替换为你的视频文件路径
    OUTPUT_DIR = "video_analysis_output"      # 输出目录
    
    # 检查配置
    if API_KEY == "你的_GEMINI_API_KEY_在这里":
        print("❌ 错误: 请在main函数中设置你的Gemini API密钥")
        print("   在第XXX行修改 API_KEY 变量")
        return
    
    if not os.path.exists(VIDEO_PATH):
        print(f"❌ 错误: 视频文件不存在: {VIDEO_PATH}")
        print("   请在main函数中设置正确的视频文件路径")
        return
    
    try:
        print(f"🔑 API密钥: {API_KEY[:10]}...{API_KEY[-10:]}")
        print(f"🎬 视频路径: {VIDEO_PATH}")
        print(f"📁 输出目录: {OUTPUT_DIR}")
        print("-" * 50)
        
        # 创建输出目录
        Path(OUTPUT_DIR).mkdir(exist_ok=True)
        
        # 分析视频
        result = analyze_video(VIDEO_PATH, API_KEY)
        
        # 保存结果
        output_file = os.path.join(OUTPUT_DIR, f"video_analysis_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt")
        with open(output_file, 'w', encoding='utf-8') as f:
            f.write(result)
        
        # 输出结果
        print("\n" + "="*60)
        print("🎉 视频动作分析完成!")
        print("="*60)
        print(f"📁 结果已保存到: {output_file}")
        print("\n分析结果预览:")
        print("-" * 40)
        print(result)
        print("="*60)
        
    except Exception as e:
        print(f"❌ 分析失败: {e}")


if __name__ == "__main__":
    main()
