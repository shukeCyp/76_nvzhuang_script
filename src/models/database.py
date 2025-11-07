#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据库模型定义
使用Peewee ORM管理SQLite数据库
"""

import os
import json
from datetime import datetime
from pathlib import Path
from peewee import *
try:
    from typing import Dict, Any, Optional
except ImportError:
    # 旧版本Python的兼容性
    Dict = dict
    Any = object
    Optional = object

# 数据库配置
DATABASE_PATH = Path("data/nvzhuang.db")
DATABASE_PATH.parent.mkdir(exist_ok=True)

# 创建数据库连接
db = SqliteDatabase(str(DATABASE_PATH))


class BaseModel(Model):
    """基础模型类"""
    created_at = DateTimeField(default=datetime.now)
    updated_at = DateTimeField(default=datetime.now)
    
    class Meta:
        database = db
    
    def save(self, *args, **kwargs):
        self.updated_at = datetime.now()
        return super().save(*args, **kwargs)


class ConfigModel(BaseModel):
    """配置数据表"""
    key = CharField(unique=True, max_length=255)
    value = TextField()
    category = CharField(max_length=100, default='general')
    description = CharField(max_length=500, null=True)
    
    class Meta:
        table_name = 'config'
    
    @classmethod
    def get_value(cls, key, default=None):
        """获取配置值"""
        try:
            config = cls.get(cls.key == key)
            return json.loads(config.value)
        except (cls.DoesNotExist, json.JSONDecodeError):
            return default

    @classmethod
    def set_value(cls, key, value, category='general', description=None):
        """设置配置值"""
        try:
            config, created = cls.get_or_create(
                key=key,
                defaults={
                    'value': json.dumps(value, ensure_ascii=False),
                    'category': category,
                    'description': description
                }
            )
            if not created:
                config.value = json.dumps(value, ensure_ascii=False)
                config.category = category
                if description:
                    config.description = description
                config.save()
            return True
        except Exception as e:
            print(f"设置配置失败: {e}")
            return False
    
    @classmethod
    def get_category_configs(cls, category: str) -> Dict[str, Any]:
        """获取分类下的所有配置"""
        configs = {}
        try:
            for config in cls.select().where(cls.category == category):
                configs[config.key] = json.loads(config.value)
        except Exception as e:
            print(f"获取分类配置失败: {e}")
        return configs




def init_database():
    """初始化数据库"""
    try:
        # 检查数据库文件是否存在
        database_exists = DATABASE_PATH.exists()

        # 如果数据库已连接，先关闭
        if not db.is_closed():
            db.close()

        # 连接数据库
        db.connect()

        # 创建表
        db.create_tables([ConfigModel], safe=True)

        # 检查配置表是否为空，如果为空说明是新数据库或配置表为空
        config_count = ConfigModel.select().count()
        if config_count == 0:
            print("检测到空配置表，初始化默认配置...")
            init_default_configs()
        else:
            print(f"数据库已有 {config_count} 个配置，跳过默认配置初始化")

        print(f"数据库初始化成功: {DATABASE_PATH}")
        return True
    except Exception as e:
        print(f"数据库初始化失败: {e}")
        return False
    finally:
        if not db.is_closed():
            db.close()


def init_default_configs():
    """初始化默认配置"""
    default_configs = [
        {
            'key': 'api.gemini_key',
            'value': '',
            'category': 'api',
            'description': 'Google API密钥'
        },
        {
            'key': 'api.llm_key',
            'value': '',
            'category': 'api',
            'description': '大模型API密钥'
        },
        {
            'key': 'api.llm_proxy',
            'value': '',
            'category': 'api',
            'description': 'LLM API代理'
        },
        {
            'key': 'paths.data_crawl',
            'value': '',
            'category': 'paths',
            'description': '数据爬取路径'
        },
        {
            'key': 'paths.image_download',
            'value': '',
            'category': 'paths',
            'description': '图片下载路径'
        },
        {
            'key': 'paths.video_download',
            'value': '',
            'category': 'paths',
            'description': '视频下载路径'
        },
        {
            'key': 'jimeng.cookies',
            'value': '',
            'category': 'jimeng',
            'description': '即梦Cookie字符串'
        },
        {
            'key': 'tabcut.cookies',
            'value': '',
            'category': 'tabcut',
            'description': 'Tabcut Cookie字符串'
        },
        {
            'key': 'processing.max_threads',
            'value': 3,
            'category': 'processing',
            'description': '最大线程数'
        },
        {
            'key': 'browser.headless',
            'value': True,
            'category': 'browser',
            'description': '是否隐藏浏览器'
        }
    ]
    
    for config in default_configs:
        # 只在配置不存在时才设置默认值
        try:
            existing_config = ConfigModel.get(ConfigModel.key == config['key'])
            print(f"配置 {config['key']} 已存在，跳过")
        except ConfigModel.DoesNotExist:
            # 配置不存在，创建默认配置
            ConfigModel.set_value(
                key=config['key'],
                value=config['value'],
                category=config['category'],
                description=config['description']
            )
            print(f"创建默认配置: {config['key']}")


class ConfigManager:
    """新的配置管理器，基于数据库"""
    
    def __init__(self):
        self.ensure_db_connection()
    
    def ensure_db_connection(self):
        """确保数据库连接"""
        if db.is_closed():
            db.connect()
    
    def get(self, key: str, default: Any = None) -> Any:
        """获取配置值"""
        self.ensure_db_connection()
        
        # 处理特殊键名
        if key == "jimeng_cookies":
            return self.get_jimeng_cookies_string()
        elif key == "model_image_save_path":
            return self.get_value("paths.model_images", "model_images")
        else:
            return self.get_value(key, default)
    
    def get_value(self, key: str, default: Any = None) -> Any:
        """获取配置值"""
        return ConfigModel.get_value(key, default)
    
    def set_value(self, key: str, value: Any, category: str = 'general', description: str = None) -> bool:
        """设置配置值"""
        self.ensure_db_connection()
        return ConfigModel.set_value(key, value, category, description)
    
    def get_setting(self, key: str, default: Any = None) -> Any:
        """获取设置值（兼容旧接口）"""
        return self.get_value(key, default)
    
    def set_setting(self, key: str, value: Any) -> bool:
        """设置值（兼容旧接口）"""
        return self.set_value(key, value)
    
    def get_all_paths(self):
        """获取所有路径配置"""
        return ConfigModel.get_category_configs('paths')

    def set_path(self, path_name, path_value):
        """设置路径配置"""
        return self.set_value(f'paths.{path_name}', path_value, 'paths')

    def create_directories(self):
        """创建所有配置的目录（只在需要时创建）"""
        try:
            # 移除自动创建默认目录，让用户自己选择下载路径
            # 文件夹将在实际使用时按需创建
            print("配置目录初始化完成（文件夹将在使用时自动创建）")
            return True
        except Exception as e:
            print(f"配置目录初始化失败: {e}")
            return False
    
    def save_jimeng_cookies(self, cookies_data):
        """保存即梦cookies到数据库"""
        try:
            self.ensure_db_connection()

            # 保存cookies字符串到配置表
            if "cookies" in cookies_data:
                cookies_list = cookies_data["cookies"]
                cookie_strings = []
                for cookie in cookies_list:
                    name = cookie.get('name', '')
                    value = cookie.get('value', '')
                    if name and value:
                        cookie_strings.append(f"{name}={value}")

                cookies_string = "; ".join(cookie_strings)
                self.set_value('jimeng.cookies', cookies_string, 'jimeng')

            # 更新登录时间
            self.set_value('jimeng.login_time', datetime.now().isoformat(), 'jimeng')

            return True
        except Exception as e:
            print(f"保存即梦cookies失败: {e}")
            return False
    
    def get_jimeng_cookies_string(self):
        """获取即梦cookies字符串"""
        try:
            self.ensure_db_connection()
            return self.get_value('jimeng.cookies', '')
        except Exception as e:
            print(f"获取即梦cookies失败: {e}")
            return ""
    
    def check_jimeng_login_status(self):
        """检查即梦登录状态"""
        try:
            self.ensure_db_connection()
            cookies_string = self.get_value('jimeng.cookies', '')
            if cookies_string:
                login_time = self.get_value('jimeng.login_time')
                if login_time:
                    return f"✅ 已登录即梦账号 (登录时间: {login_time[:19]})"
                else:
                    return "✅ 已登录即梦账号"
            else:
                return "❌ 未登录即梦账号"
        except Exception as e:
            print(f"检查登录状态失败: {e}")
            return "❌ 检查登录状态失败"


# 全局配置管理器实例
config_manager = ConfigManager() 