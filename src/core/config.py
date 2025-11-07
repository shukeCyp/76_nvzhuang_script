#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
应用程序配置管理
"""

import os

from .constants import *


class AppConfig:
    """应用程序配置类"""

    def __init__(self):
        # 初始化路径
        self.init_paths()

        # 初始化配置
        self.init_config()
    
    def init_paths(self):
        """初始化路径配置"""
        self.project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
        self.src_dir = os.path.join(self.project_root, "src")
        self.data_dir = os.path.join(self.project_root, DATABASE_DIR)
        self.logs_dir = os.path.join(self.project_root, LOG_DIR)
        self.assets_dir = os.path.join(self.project_root, "assets")

        # 只确保数据库目录存在（其他目录按需创建）
        if not os.path.exists(self.data_dir):
            os.makedirs(self.data_dir)
    
    def init_config(self):
        """初始化配置"""
        # 从环境变量获取配置
        self.gemini_api_key = os.getenv('GEMINI_API_KEY', DEFAULT_GEMINI_API_KEY)
        self.debug = os.getenv('DEBUG', 'False').lower() == 'true'
        self.log_level = os.getenv('LOG_LEVEL', LOG_LEVEL)
        
        # 数据库配置
        self.database_path = os.path.join(self.data_dir, DATABASE_NAME)
        
        # 网络配置
        self.timeout = int(os.getenv('TIMEOUT', DEFAULT_TIMEOUT))
        self.max_retries = int(os.getenv('MAX_RETRIES', MAX_RETRIES))
        
        # 处理配置
        self.max_threads = min(int(os.getenv('MAX_THREADS', DEFAULT_MAX_THREADS)), MAX_THREADS)
        
        # UI配置
        self.window_config = DEFAULT_WINDOW_SIZE.copy()
    
    def get_database_url(self):
        """获取数据库URL"""
        return "sqlite:///{}".format(self.database_path)

    def get_log_file_path(self, date_str=None):
        """获取日志文件路径"""
        if date_str is None:
            from datetime import datetime
            date_str = datetime.now().strftime('%Y%m%d')
        
        filename = LOG_FILE_FORMAT.format(date=date_str)
        return os.path.join(self.logs_dir, filename)
    
    def to_dict(self):
        """转换为字典"""
        return {
            'project_root': str(self.project_root),
            'database_path': str(self.database_path),
            'gemini_api_key': self.gemini_api_key,
            'debug': self.debug,
            'log_level': self.log_level,
            'timeout': self.timeout,
            'max_retries': self.max_retries,
            'max_threads': self.max_threads,
            'window_config': self.window_config
        }


# 全局配置实例
app_config = AppConfig() 