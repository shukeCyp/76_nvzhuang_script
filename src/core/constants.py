#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
应用程序常量配置
包含应用程序中使用的常量、默认值和配置信息
"""

# ==================== API 配置 ====================

# Gemini API 密钥（默认值，用户可以在界面中修改）
DEFAULT_GEMINI_API_KEY = "AIzaSyCxfB6FX0immlfSiTTC438ukVjxzVcBU9Y"

# Gemini 模型名称
GEMINI_MODEL = "models/gemini-2.0-flash"

# ==================== 视频分析提示词 ====================

# 视频动作分析的系统提示词
VIDEO_ANALYSIS_SYSTEM_PROMPT = """
请详细分析这个视频中的人物动作，生成一个适用于图生视频AI模型（如即梦）的动作提示词。

示例：Female model, super smooth motion, walks forward two steps, then stands and dramatically pulls and stretches shirt, blouse, and pants in exaggerated elastic movements, full body, continuous fluid motion, realistic fabric, plain studio background, cinematic camera

分析要求：
1. 按照时间顺序详细描述视频中人物的每个动作：
   - 精确标注每个动作的开始和结束时间（格式：0:00-0:01）
   - 详细描述每个时间段内的具体动作
   - 包含身体姿态、手部动作、转身等所有动作细节

2. 动作描述要求：
   - 身体姿态变化（站立、坐下、转身、弯腰等）
   - 手部动作（挥手、指向、抚摸、拍打、调整、抬起、放下等）
   - 头部动作（点头、摇头、转头、仰头、低头等）
   - 腿部动作（迈步、踏步、抬腿、交叉等）
   - 躯干动作（扭转、前倾、后仰、侧倾等）

3. 动作特征描述：
   - 动作速度（缓慢、适中、快速、急促）
   - 动作幅度（微小、适中、大幅度）
   - 动作力度（轻柔、适中、有力、强烈）
   - 动作连贯性（流畅、断续、停顿）
   - 动作风格（优雅、随意、正式、活泼、沉稳）

4. 不要描述画面内容、衣服、环境等，只专注于人物动作本身

最终输出格式：
{
    "action_analysis": {
        "main_actions": "总结整个视频的主要人物动作",
        "movement_style": "总结整体动作风格特征",
        "action_sequence": "按时间顺序描述动作序列",
        "movement_quality": "总结动作的质量特征"
    },
    "final_prompt": "按照时间轴格式生成完整的动作提示词，格式如：0:00-0:01，站立，双手垂放。0:01-0:02，双手抬起至胸前，放下，重复两次。0:03-0:04，身体向右侧缓慢转动，手臂自然摆动，右手置于腰间。依此类推描述整个视频的所有动作，专注于动作的精确复刻，不包含任何画面、服装、环境描述，适用于即梦等图生视频AI模型"
}

请确保按照时间轴格式详细描述每个动作，最终的提示词要能够精确指导AI按时间顺序生成完全相同的动作内容。
"""

# ==================== 路径配置 ====================

# 默认下载文件夹路径（空字符串表示用户需要手动选择）
DEFAULT_DOWNLOAD_FOLDER = ""

# 默认路径配置
DEFAULT_PATHS = {
    "product_images": "downloads/product_images",
    "model_images": "downloads/model_images", 
    "videos": "downloads/videos",
    "download_folder": DEFAULT_DOWNLOAD_FOLDER
}

# ==================== 文件格式配置 ====================

# 支持的视频文件格式
SUPPORTED_VIDEO_FORMATS = ['.mp4', '.avi', '.mov', '.mkv', '.flv', '.wmv', '.m4v', '.webm']

# 支持的图片文件格式
SUPPORTED_IMAGE_FORMATS = ['.jpg', '.jpeg', '.png', '.bmp', '.gif', '.tiff', '.webp']

# ==================== UI 配置 ====================

# 应用程序标题
APP_TITLE = "NVZhuang - AI视频生成工具"

# 应用程序版本
APP_VERSION = "2.0.0"

# 默认窗口大小
DEFAULT_WINDOW_SIZE = {
    "width": 1400,
    "height": 900,
    "maximized": True
}

# ==================== 网络配置 ====================

# 默认超时设置
DEFAULT_TIMEOUT = 10  # 秒

# 最大重试次数
MAX_RETRIES = 3

# 请求头配置
DEFAULT_HEADERS = {
    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
}

# ==================== 处理配置 ====================

# 默认爬取数量
DEFAULT_CRAWL_COUNT = 100

# 最大爬取数量
MAX_CRAWL_COUNT = 1000

# 默认即梦生图比例
DEFAULT_ASPECT_RATIO = "9:16"

# 默认并发线程数
DEFAULT_MAX_THREADS = 3

# 最大并发线程数
MAX_THREADS = 10

# ==================== 数据库配置 ====================

# 数据库文件名
DATABASE_NAME = "nvzhuang.db"

# 数据库路径
DATABASE_DIR = "data"

# ==================== 日志配置 ====================

# 日志级别
LOG_LEVEL = "INFO"

# 日志文件路径
LOG_DIR = "logs"

# 日志文件名格式
LOG_FILE_FORMAT = "nvzhuang_{date}.log"

# ==================== 导出所有常量 ====================

__all__ = [
    # API配置
    'DEFAULT_GEMINI_API_KEY',
    'GEMINI_MODEL',
    
    # 提示词
    'VIDEO_ANALYSIS_SYSTEM_PROMPT',
    
    # 路径配置
    'DEFAULT_DOWNLOAD_FOLDER',
    'DEFAULT_PATHS',
    
    # 文件格式
    'SUPPORTED_VIDEO_FORMATS',
    'SUPPORTED_IMAGE_FORMATS',
    
    # UI配置
    'APP_TITLE',
    'APP_VERSION',
    'DEFAULT_WINDOW_SIZE',
    
    # 网络配置
    'DEFAULT_TIMEOUT',
    'MAX_RETRIES',
    'DEFAULT_HEADERS',
    
    # 处理配置
    'DEFAULT_CRAWL_COUNT',
    'MAX_CRAWL_COUNT',
    'DEFAULT_ASPECT_RATIO',
    'DEFAULT_MAX_THREADS',
    'MAX_THREADS',
    
    # 数据库配置
    'DATABASE_NAME',
    'DATABASE_DIR',
    
    # 日志配置
    'LOG_LEVEL',
    'LOG_DIR',
    'LOG_FILE_FORMAT'
] 