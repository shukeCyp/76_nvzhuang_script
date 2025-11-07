#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
NVZhuang - AI视频生成工具
主程序入口
"""

import sys
import os

# 添加src目录到Python路径
src_dir = os.path.dirname(os.path.abspath(__file__))
project_root = os.path.dirname(src_dir)
sys.path.insert(0, src_dir)
sys.path.insert(0, project_root)

# 导入核心模块
from core.config import app_config
from models.database import init_database
from ui.main_window import MainApplication

def main():
    """主函数"""
    print("启动 NVZhuang - AI视频生成工具 v{}".format(app_config.to_dict().get('version', '2.0.0')))
    print("项目根目录: {}".format(project_root))
    
    # 初始化数据库
    print("初始化数据库...")
    if not init_database():
        print("数据库初始化失败，程序退出")
        sys.exit(1)

    # 启动GUI应用
    print("启动图形界面...")
    app = MainApplication(sys.argv)
    
    # 运行应用
    sys.exit(app.exec_())


if __name__ == "__main__":
    main() 