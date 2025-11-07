#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
主界面窗口
重构自原 main.py
"""

import sys
import os
from PyQt5.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout,
                             QTabWidget, QMessageBox, QMenuBar, QAction, QDialog)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont

# 导入标签页
from ui.tabs import DataCrawlTab, DataFilterTab, DataExtractionTab, VideoProcessTab, MotionExtractionTab, SettingsTab
from models.database import config_manager
from core.constants import APP_TITLE


class MainWindow(QMainWindow):
    """主窗口"""

    def __init__(self):
        super().__init__()
        self.init_ui()

    def init_ui(self):
        self.setWindowTitle(APP_TITLE)
        # 设置窗口为全屏显示
        self.showMaximized()

        # 创建菜单栏
        self.create_menu_bar()

        # 创建中央窗口部件
        central_widget = QWidget()
        self.setCentralWidget(central_widget)

        # 创建主布局
        layout = QVBoxLayout(central_widget)

        # 创建标签页
        self.tab_widget = QTabWidget()

        # 添加数据爬取标签页
        self.data_crawl_tab = DataCrawlTab()
        self.tab_widget.addTab(self.data_crawl_tab, "数据爬取")

        # 添加数据筛选标签页
        self.data_filter_tab = DataFilterTab()
        self.tab_widget.addTab(self.data_filter_tab, "数据筛选")

        # 添加数据提取标签页
        self.data_extraction_tab = DataExtractionTab()
        self.tab_widget.addTab(self.data_extraction_tab, "数据提取")

        # 添加视频处理标签页
        self.video_process_tab = VideoProcessTab()
        self.tab_widget.addTab(self.video_process_tab, "视频处理")

        # 添加动作提取标签页
        self.motion_extraction_tab = MotionExtractionTab()
        self.tab_widget.addTab(self.motion_extraction_tab, "动作提取")

        # 添加设置标签页
        self.settings_tab = SettingsTab()
        self.tab_widget.addTab(self.settings_tab, "设置")

        layout.addWidget(self.tab_widget)

        # 设置样式
        self.set_styles()

        # 确保配置目录存在
        config_manager.create_directories()

    def create_menu_bar(self):
        """创建菜单栏"""
        menubar = self.menuBar()

        # 文件菜单
        file_menu = menubar.addMenu('文件')

        # 设置菜单项
        settings_action = QAction('设置', self)
        settings_action.setShortcut('Ctrl+,')
        settings_action.triggered.connect(self.open_settings)
        file_menu.addAction(settings_action)

        file_menu.addSeparator()

        # 退出菜单项
        exit_action = QAction('退出', self)
        exit_action.setShortcut('Ctrl+Q')
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)

        # 帮助菜单
        help_menu = menubar.addMenu('帮助')

        # 关于菜单项
        about_action = QAction('关于', self)
        about_action.triggered.connect(self.show_about)
        help_menu.addAction(about_action)

    def open_settings(self):
        """打开设置对话框"""
        try:
            # 切换到设置标签页
            self.tab_widget.setCurrentWidget(self.settings_tab)
        except Exception as e:
            QMessageBox.critical(self, "错误", f"无法打开设置页面：{str(e)}")

    def refresh_settings(self):
        """刷新设置相关的界面"""
        try:
            # 重新加载配置后，可以更新相关的默认值
            print("设置已更新，界面已刷新")
        except Exception as e:
            print(f"刷新设置失败: {e}")

    def show_about(self):
        """显示关于对话框"""
        about_text = """
        <h3>NVZhuang - AI视频生成工具</h3>
        <p><b>版本:</b> 2.0.0</p>
        <p><b>功能:</b></p>
        <ul>
        <li>数据爬取：从TabCut平台获取商品排名数据</li>
        <li>AI生图：基于即梦平台的图片生成功能</li>
        <li>视频生成：将图片转换为视频内容</li>
        <li>动作分析：使用Gemini AI分析视频中的动作</li>
        </ul>
        <p><b>技术栈:</b> PyQt5, SQLite, Peewee ORM, Playwright</p>
        """

        QMessageBox.about(self, "关于 NVZhuang", about_text)

    def set_styles(self):
        """设置样式"""
        self.setStyleSheet("""
            QMainWindow {
                background-color: #f5f5f5;
            }
            QTabWidget::pane {
                border: 1px solid #cccccc;
                background-color: white;
            }
            QTabBar::tab {
                background-color: #e0e0e0;
                padding: 8px 20px;
                margin-right: 2px;
                border-top-left-radius: 4px;
                border-top-right-radius: 4px;
            }
            QTabBar::tab:selected {
                background-color: #4285f4;
                color: white;
            }
            QFrame {
                margin: 5px;
                padding: 10px;
                border-radius: 5px;
                background-color: #fafafa;
            }
            QLabel {
                color: #333333;
            }
            QLineEdit, QTextEdit, QSpinBox {
                border: 1px solid #ddd;
                border-radius: 4px;
                padding: 8px;
                font-size: 14px;
                background-color: white;
            }
            QLineEdit:focus, QTextEdit:focus, QSpinBox:focus {
                border-color: #4285f4;
            }
            QPushButton {
                background-color: #f0f0f0;
                border: 1px solid #ddd;
                border-radius: 4px;
                padding: 8px 16px;
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: #e0e0e0;
            }
            QPushButton:pressed {
                background-color: #d0d0d0;
            }
        """)

    def closeEvent(self, event):
        """关闭事件"""
        running_tasks = []

        # 检查数据爬取任务
        if hasattr(self.data_crawl_tab, 'worker') and self.data_crawl_tab.worker and self.data_crawl_tab.worker.isRunning():
            running_tasks.append('数据获取')

        # 检查数据筛选任务
        if hasattr(self.data_filter_tab, 'filter_worker') and self.data_filter_tab.filter_worker and self.data_filter_tab.filter_worker.isRunning():
            running_tasks.append('数据筛选')

        # 检查生图任务
        if hasattr(self.video_process_tab, 'generation_worker') and self.video_process_tab.generation_worker and self.video_process_tab.generation_worker.isRunning():
            running_tasks.append('图片生成')

        # 检查视频生成任务
        if hasattr(self.video_process_tab, 'video_worker') and self.video_process_tab.video_worker and self.video_process_tab.video_worker.isRunning():
            running_tasks.append('视频生成')

        # 检查登录任务
        if hasattr(self.video_process_tab, 'login_worker') and self.video_process_tab.login_worker and self.video_process_tab.login_worker.isRunning():
            running_tasks.append('即梦登录')

        if running_tasks:
            reply = QMessageBox.question(
                self,
                '确认退出',
                f'以下任务正在进行中：{", ".join(running_tasks)}\n确定要退出吗？',
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No
            )

            if reply == QMessageBox.Yes:
                # 终止所有运行中的线程
                if hasattr(self.data_crawl_tab, 'worker') and self.data_crawl_tab.worker and self.data_crawl_tab.worker.isRunning():
                    self.data_crawl_tab.worker.terminate()
                    self.data_crawl_tab.worker.wait()

                if hasattr(self.data_filter_tab, 'filter_worker') and self.data_filter_tab.filter_worker and self.data_filter_tab.filter_worker.isRunning():
                    self.data_filter_tab.filter_worker.cancel()
                    self.data_filter_tab.filter_worker.quit()
                    self.data_filter_tab.filter_worker.wait()

                if hasattr(self.video_process_tab, 'generation_worker') and self.video_process_tab.generation_worker and self.video_process_tab.generation_worker.isRunning():
                    self.video_process_tab.generation_worker.terminate()
                    self.video_process_tab.generation_worker.wait()

                if hasattr(self.video_process_tab, 'video_worker') and self.video_process_tab.video_worker and self.video_process_tab.video_worker.isRunning():
                    self.video_process_tab.video_worker.terminate()
                    self.video_process_tab.video_worker.wait()

                if hasattr(self.video_process_tab, 'login_worker') and self.video_process_tab.login_worker and self.video_process_tab.login_worker.isRunning():
                    self.video_process_tab.login_worker.terminate()
                    self.video_process_tab.login_worker.wait()

                event.accept()
            else:
                event.ignore()
        else:
            event.accept()


class MainApplication(QApplication):
    """主应用程序类"""

    def __init__(self, argv):
        super().__init__(argv)

        # 设置应用程序信息
        self.setApplicationName("NVZhuang - AI视频生成工具")
        self.setApplicationVersion("2.0.0")

        # 创建主窗口
        self.main_window = MainWindow()
        self.main_window.show()

    def exec(self):
        """执行应用程序"""
        return super().exec_()