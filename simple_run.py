#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
简化的 NVZhuang 启动脚本
绕过兼容性问题
"""

import sys
import os

# 添加路径
project_root = os.path.dirname(os.path.abspath(__file__))
src_dir = os.path.join(project_root, "src")
sys.path.insert(0, src_dir)
sys.path.insert(0, project_root)

# 切换到 src 目录
os.chdir(src_dir)

if __name__ == "__main__":
    try:
        # 导入PyQt5
        from PyQt5.QtWidgets import QApplication, QMessageBox
        from PyQt5.QtCore import Qt

        # 创建应用
        app = QApplication(sys.argv)

        # 导入主窗口
        from ui.main_window import MainWindow

        # 创建主窗口
        main_window = MainWindow()
        main_window.show()

        # 运行应用
        sys.exit(app.exec_())

    except ImportError as e:
        print("Import Error: {}".format(str(e)))
        print("请确保安装了 PyQt5：pip install PyQt5")
        sys.exit(1)
    except Exception as e:
        print("Error: {}".format(str(e)))
        sys.exit(1)