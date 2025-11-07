#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
辅助工具函数
"""

import os
import re
from pathlib import Path
from typing import List, Optional


def create_safe_filename(filename: str, max_length: int = 50) -> str:
    """
    创建安全的文件名
    
    Args:
        filename: 原始文件名
        max_length: 最大长度
        
    Returns:
        安全的文件名
    """
    # 移除或替换不安全的字符
    safe_chars = re.sub(r'[<>:"/\\|?*]', '_', filename)
    safe_chars = re.sub(r'\s+', '_', safe_chars)  # 替换空格
    safe_chars = safe_chars.strip('._')  # 移除首尾的点和下划线
    
    # 限制长度
    if len(safe_chars) > max_length:
        safe_chars = safe_chars[:max_length]
    
    # 确保不为空
    if not safe_chars:
        safe_chars = 'unnamed'
    
    return safe_chars


def get_file_extension(url_or_path: str) -> str:
    """
    从URL或路径获取文件扩展名
    
    Args:
        url_or_path: URL或文件路径
        
    Returns:
        文件扩展名（包含点）
    """
    path = Path(url_or_path)
    extension = path.suffix.lower()
    
    # 如果没有扩展名或扩展名不常见，返回默认值
    common_image_exts = {'.jpg', '.jpeg', '.png', '.gif', '.bmp', '.webp', '.tiff'}
    common_video_exts = {'.mp4', '.avi', '.mov', '.mkv', '.flv', '.wmv', '.m4v', '.webm'}
    
    if extension in common_image_exts or extension in common_video_exts:
        return extension
    
    # 根据URL特征猜测
    if any(ext in url_or_path.lower() for ext in common_image_exts):
        return '.jpg'  # 默认图片格式
    elif any(ext in url_or_path.lower() for ext in common_video_exts):
        return '.mp4'  # 默认视频格式
    
    return '.jpg'  # 最终默认


def ensure_directory(path: str) -> bool:
    """
    确保目录存在
    
    Args:
        path: 目录路径
        
    Returns:
        是否成功创建或目录已存在
    """
    try:
        Path(path).mkdir(parents=True, exist_ok=True)
        return True
    except Exception as e:
        print(f"创建目录失败 {path}: {e}")
        return False


def scan_image_files(directory: str) -> List[str]:
    """
    扫描目录中的图片文件
    
    Args:
        directory: 目录路径
        
    Returns:
        图片文件路径列表
    """
    image_extensions = {'.jpg', '.jpeg', '.png', '.bmp', '.gif', '.webp', '.tiff'}
    image_files = []
    
    try:
        directory_path = Path(directory)
        if directory_path.exists() and directory_path.is_dir():
            for file_path in directory_path.iterdir():
                if file_path.is_file() and file_path.suffix.lower() in image_extensions:
                    image_files.append(str(file_path))
            
            # 按文件名排序
            image_files.sort()
    except Exception as e:
        print(f"扫描图片文件失败 {directory}: {e}")
    
    return image_files


def format_file_size(size_bytes: int) -> str:
    """
    格式化文件大小
    
    Args:
        size_bytes: 字节大小
        
    Returns:
        格式化的文件大小字符串
    """
    if size_bytes < 1024:
        return f"{size_bytes} B"
    elif size_bytes < 1024 ** 2:
        return f"{size_bytes / 1024:.1f} KB"
    elif size_bytes < 1024 ** 3:
        return f"{size_bytes / (1024 ** 2):.1f} MB"
    else:
        return f"{size_bytes / (1024 ** 3):.1f} GB"


def truncate_text(text: str, max_length: int = 50, suffix: str = "...") -> str:
    """
    截断文本
    
    Args:
        text: 原始文本
        max_length: 最大长度
        suffix: 后缀
        
    Returns:
        截断后的文本
    """
    if len(text) <= max_length:
        return text
    
    return text[:max_length - len(suffix)] + suffix 