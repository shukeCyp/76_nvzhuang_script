#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
NVZhuang 启动脚本
"""

import sys
import os

# 确保项目根目录在Python路径中
project_root = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, project_root)
sys.path.insert(0, os.path.join(project_root, "src"))

# 导入并运行主程序
if __name__ == "__main__":
    # 切换到src目录并导入main
    os.chdir(os.path.join(project_root, "src"))
    from main import main
    main() 