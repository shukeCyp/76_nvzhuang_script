#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
设置标签页
"""

import os
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel,
                             QLineEdit, QPushButton, QSpinBox, QCheckBox,
                             QGroupBox, QFormLayout, QScrollArea, QFileDialog,
                             QMessageBox, QTextEdit, QDialog)
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtGui import QFont

from models.database import config_manager


class SettingsTab(QWidget):
    """设置标签页"""

    def __init__(self):
        super().__init__()
        self.init_ui()

    def init_ui(self):
        """初始化界面"""
        layout = QVBoxLayout(self)

        # 标题
        title_label = QLabel("应用设置")
        title_label.setFont(QFont("Arial", 16, QFont.Bold))
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setStyleSheet("color: #333; margin: 20px 0;")
        layout.addWidget(title_label)

        # 设置区域
        settings_area = QScrollArea()
        settings_area.setWidgetResizable(True)
        settings_area.setStyleSheet("""
            QScrollArea {
                border: 1px solid #ddd;
                border-radius: 8px;
                background-color: white;
            }
        """)

        # 设置内容
        settings_content = QWidget()
        content_layout = QVBoxLayout(settings_content)
        content_layout.setSpacing(20)
        content_layout.setContentsMargins(30, 20, 30, 20)  # 增加左右边距

        # API设置组
        self.create_api_settings_group(content_layout)

        # 路径设置组
        self.create_path_settings_group(content_layout)

        # Cookie管理组
        self.create_cookie_settings_group(content_layout)

        # 浏览器设置组
        self.create_behavior_settings_group(content_layout)

        content_layout.addStretch()

        settings_area.setWidget(settings_content)
        layout.addWidget(settings_area)

    def create_api_settings_group(self, parent_layout):
        """创建API设置组"""
        group = QGroupBox("API 设置")
        group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                border: 2px solid #cccccc;
                border-radius: 5px;
                margin-top: 10px;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
            }
        """)

        layout = QFormLayout(group)

        # Google API密钥
        self.google_api_edit = QLineEdit()
        self.google_api_edit.setPlaceholderText("输入Google API密钥")
        self.google_api_edit.setText(config_manager.get_value('api.gemini_key', ''))
        self.google_api_edit.setMinimumWidth(400)
        self.google_api_edit.textChanged.connect(self.auto_save_google_api)
        layout.addRow("Google API密钥:", self.google_api_edit)

        # 大模型API密钥
        self.llm_api_edit = QLineEdit()
        self.llm_api_edit.setPlaceholderText("输入大模型API密钥")
        self.llm_api_edit.setText(config_manager.get_value('api.llm_key', ''))
        self.llm_api_edit.setMinimumWidth(400)
        self.llm_api_edit.textChanged.connect(self.auto_save_llm_api)
        layout.addRow("LLM API密钥:", self.llm_api_edit)

        # LLM API代理
        self.llm_proxy_edit = QLineEdit()
        self.llm_proxy_edit.setPlaceholderText("输入LLM API代理地址（可选）")
        self.llm_proxy_edit.setText(config_manager.get_value('api.llm_proxy', ''))
        self.llm_proxy_edit.setMinimumWidth(400)
        self.llm_proxy_edit.textChanged.connect(self.auto_save_llm_proxy)
        layout.addRow("LLM API代理:", self.llm_proxy_edit)



        parent_layout.addWidget(group)

    def create_path_settings_group(self, parent_layout):
        """创建路径设置组"""
        group = QGroupBox("路径设置")
        group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                border: 2px solid #cccccc;
                border-radius: 5px;
                margin-top: 10px;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
            }
        """)

        layout = QFormLayout(group)

        # 数据爬取路径
        data_crawl_layout = QHBoxLayout()
        self.data_crawl_path_edit = QLineEdit()
        self.data_crawl_path_edit.setText(config_manager.get_value('paths.data_crawl', ''))
        self.data_crawl_path_edit.setMinimumWidth(350)
        self.data_crawl_path_edit.textChanged.connect(self.auto_save_data_crawl_path)
        self.data_crawl_path_btn = QPushButton("浏览...")
        self.data_crawl_path_btn.setMaximumWidth(80)
        self.data_crawl_path_btn.clicked.connect(self.browse_data_crawl_path)
        data_crawl_layout.addWidget(self.data_crawl_path_edit)
        data_crawl_layout.addWidget(self.data_crawl_path_btn)
        layout.addRow("数据爬取路径:", data_crawl_layout)

        # 图片下载路径
        image_download_layout = QHBoxLayout()
        self.image_download_path_edit = QLineEdit()
        self.image_download_path_edit.setText(config_manager.get_value('paths.image_download', ''))
        self.image_download_path_edit.setMinimumWidth(350)
        self.image_download_path_edit.textChanged.connect(self.auto_save_image_download_path)
        self.image_download_path_btn = QPushButton("浏览...")
        self.image_download_path_btn.setMaximumWidth(80)
        self.image_download_path_btn.clicked.connect(self.browse_image_download_path)
        image_download_layout.addWidget(self.image_download_path_edit)
        image_download_layout.addWidget(self.image_download_path_btn)
        layout.addRow("图片下载路径:", image_download_layout)

        # 视频下载路径
        video_download_layout = QHBoxLayout()
        self.video_download_path_edit = QLineEdit()
        self.video_download_path_edit.setText(config_manager.get_value('paths.video_download', ''))
        self.video_download_path_edit.setMinimumWidth(350)
        self.video_download_path_edit.textChanged.connect(self.auto_save_video_download_path)
        self.video_download_path_btn = QPushButton("浏览...")
        self.video_download_path_btn.setMaximumWidth(80)
        self.video_download_path_btn.clicked.connect(self.browse_video_download_path)
        video_download_layout.addWidget(self.video_download_path_edit)
        video_download_layout.addWidget(self.video_download_path_btn)
        layout.addRow("视频下载路径:", video_download_layout)

        parent_layout.addWidget(group)

    def create_behavior_settings_group(self, parent_layout):
        """创建行为设置组"""
        group = QGroupBox("行为设置")
        group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                border: 2px solid #cccccc;
                border-radius: 5px;
                margin-top: 10px;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
            }
        """)

        layout = QFormLayout(group)

        # 最大线程数
        self.max_threads_spin = QSpinBox()
        self.max_threads_spin.setRange(1, 10)
        self.max_threads_spin.setValue(config_manager.get_value('processing.max_threads', 3))
        self.max_threads_spin.setSuffix(" 个线程")
        self.max_threads_spin.valueChanged.connect(self.auto_save_max_threads)
        layout.addRow("最大线程数:", self.max_threads_spin)

        # 是否隐藏浏览器
        self.headless_browser_cb = QCheckBox("隐藏浏览器窗口（后台运行）")
        self.headless_browser_cb.setChecked(config_manager.get_value('browser.headless', True))
        self.headless_browser_cb.toggled.connect(self.auto_save_headless_browser)
        layout.addRow("", self.headless_browser_cb)

        parent_layout.addWidget(group)


    def create_cookie_settings_group(self, parent_layout):
        """创建Cookie管理组"""
        group = QGroupBox("Cookie 管理")
        group.setStyleSheet("""
            QGroupBox {
                font-weight: bold;
                border: 2px solid #cccccc;
                border-radius: 5px;
                margin-top: 10px;
                padding-top: 10px;
            }
            QGroupBox::title {
                subcontrol-origin: margin;
                left: 10px;
                padding: 0 5px 0 5px;
            }
        """)

        layout = QVBoxLayout(group)

        # Cookie状态显示
        self.cookie_status_label = QLabel()
        self.update_cookie_status()
        layout.addWidget(self.cookie_status_label)

        # Cookie管理按钮
        button_layout = QHBoxLayout()

        # 查看Cookie按钮
        self.view_cookies_btn = QPushButton("查看Cookie")
        self.view_cookies_btn.clicked.connect(self.view_cookies)
        self.view_cookies_btn.setStyleSheet("""
            QPushButton {
                background-color: #17a2b8;
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #138496;
            }
        """)
        button_layout.addWidget(self.view_cookies_btn)

        # 清空Cookie按钮
        self.clear_cookies_btn = QPushButton("清空Cookie")
        self.clear_cookies_btn.clicked.connect(self.clear_cookies)
        self.clear_cookies_btn.setStyleSheet("""
            QPushButton {
                background-color: #dc3545;
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #c82333;
            }
        """)
        button_layout.addWidget(self.clear_cookies_btn)

        # 重新登录按钮
        self.relogin_btn = QPushButton("重新登录获取")
        self.relogin_btn.clicked.connect(self.relogin_jimeng)
        self.relogin_btn.setStyleSheet("""
            QPushButton {
                background-color: #28a745;
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #218838;
            }
        """)
        button_layout.addWidget(self.relogin_btn)

        layout.addLayout(button_layout)

        parent_layout.addWidget(group)


    def browse_data_crawl_path(self):
        """浏览数据爬取路径"""
        path = QFileDialog.getExistingDirectory(
            self,
            "选择数据爬取路径",
            self.data_crawl_path_edit.text() or os.path.expanduser("~")
        )
        if path:
            self.data_crawl_path_edit.setText(path)
            self.auto_save_data_crawl_path()

    def browse_image_download_path(self):
        """浏览图片下载路径"""
        path = QFileDialog.getExistingDirectory(
            self,
            "选择图片下载路径",
            self.image_download_path_edit.text() or os.path.expanduser("~")
        )
        if path:
            self.image_download_path_edit.setText(path)
            self.auto_save_image_download_path()

    def browse_video_download_path(self):
        """浏览视频下载路径"""
        path = QFileDialog.getExistingDirectory(
            self,
            "选择视频下载路径",
            self.video_download_path_edit.text() or os.path.expanduser("~")
        )
        if path:
            self.video_download_path_edit.setText(path)
            self.auto_save_video_download_path()

    # 自动保存方法
    def auto_save_google_api(self):
        """自动保存Google API密钥"""
        config_manager.set_value('api.gemini_key', self.google_api_edit.text().strip(), 'api', 'Google API密钥')

    def auto_save_llm_api(self):
        """自动保存大模型API密钥"""
        config_manager.set_value('api.llm_key', self.llm_api_edit.text().strip(), 'api', '大模型API密钥')

    def auto_save_llm_proxy(self):
        """自动保存LLM API代理"""
        config_manager.set_value('api.llm_proxy', self.llm_proxy_edit.text().strip(), 'api', 'LLM API代理')

    def auto_save_data_crawl_path(self):
        """自动保存数据爬取路径"""
        path = self.data_crawl_path_edit.text().strip()
        config_manager.set_value('paths.data_crawl', path, 'paths', '数据爬取路径')
        self.create_directory_if_needed(path)

    def auto_save_image_download_path(self):
        """自动保存图片下载路径"""
        path = self.image_download_path_edit.text().strip()
        config_manager.set_value('paths.image_download', path, 'paths', '图片下载路径')
        self.create_directory_if_needed(path)

    def auto_save_video_download_path(self):
        """自动保存视频下载路径"""
        path = self.video_download_path_edit.text().strip()
        config_manager.set_value('paths.video_download', path, 'paths', '视频下载路径')
        self.create_directory_if_needed(path)

    def auto_save_max_threads(self):
        """自动保存最大线程数"""
        config_manager.set_value('processing.max_threads', self.max_threads_spin.value(), 'processing', '最大线程数')

    def auto_save_headless_browser(self):
        """自动保存是否隐藏浏览器"""
        config_manager.set_value('browser.headless', self.headless_browser_cb.isChecked(), 'browser', '是否隐藏浏览器')

    def create_directory_if_needed(self, path):
        """如果需要则创建目录"""
        try:
            if path:
                os.makedirs(path, exist_ok=True)
        except Exception as e:
            print(f"创建目录失败 {path}: {e}")

    def update_cookie_status(self):
        """更新Cookie状态显示"""
        try:
            # 检查配置表中的cookie数据
            cookies_string = config_manager.get_value('jimeng.cookies', '')

            if cookies_string:
                cookie_count = len([c for c in cookies_string.split(';') if c.strip()])
                self.cookie_status_label.setText(f"🍪 当前有 {cookie_count} 个活跃Cookie")
                self.cookie_status_label.setStyleSheet("""
                    QLabel {
                        background-color: #d4edda;
                        color: #155724;
                        border: 1px solid #c3e6cb;
                        border-radius: 6px;
                        padding: 8px 12px;
                        font-weight: bold;
                        font-size: 13px;
                    }
                """)
            else:
                self.cookie_status_label.setText("⚠️ 暂无Cookie数据，请先登录获取")
                self.cookie_status_label.setStyleSheet("""
                    QLabel {
                        background-color: #f8d7da;
                        color: #721c24;
                        border: 1px solid #f5c6cb;
                        border-radius: 6px;
                        padding: 8px 12px;
                        font-weight: bold;
                        font-size: 13px;
                    }
                """)
        except Exception as e:
            self.cookie_status_label.setText(f"❌ Cookie状态检查失败: {str(e)}")
            self.cookie_status_label.setStyleSheet("""
                QLabel {
                    background-color: #f8d7da;
                    color: #721c24;
                    border: 1px solid #f5c6cb;
                    border-radius: 6px;
                    padding: 8px 12px;
                    font-weight: bold;
                    font-size: 13px;
                }
            """)

    def view_cookies(self):
        """查看Cookie详情"""
        try:
            cookies_string = config_manager.get_value('jimeng.cookies', '')

            if not cookies_string:
                QMessageBox.information(self, "Cookie信息", "暂无Cookie数据")
                return

            # 创建Cookie详情对话框
            dialog = QDialog(self)
            dialog.setWindowTitle("Cookie详情")
            dialog.setFixedSize(600, 400)

            layout = QVBoxLayout(dialog)

            # 创建文本编辑器显示Cookie信息
            text_edit = QTextEdit()
            text_edit.setReadOnly(True)
            text_edit.setStyleSheet("""
                QTextEdit {
                    font-family: monospace;
                    font-size: 12px;
                    background-color: #f8f9fa;
                    border: 1px solid #ddd;
                    border-radius: 4px;
                    padding: 10px;
                }
            """)

            # 解析并显示cookie信息
            cookie_info = []
            cookies_list = [c.strip() for c in cookies_string.split(';') if c.strip()]
            for i, cookie in enumerate(cookies_list, 1):
                if '=' in cookie:
                    name, value = cookie.split('=', 1)
                    info = f"Cookie {i}:\n"
                    info += f"名称: {name}\n"
                    info += f"值: {value[:50]}{'...' if len(value) > 50 else ''}\n"
                    info += "-" * 50 + "\n"
                    cookie_info.append(info)

            if cookie_info:
                text_edit.setPlainText("\n".join(cookie_info))
            else:
                text_edit.setPlainText("Cookie格式解析失败")

            layout.addWidget(text_edit)

            # 关闭按钮
            close_btn = QPushButton("关闭")
            close_btn.clicked.connect(dialog.accept)
            layout.addWidget(close_btn)

            dialog.exec_()

        except Exception as e:
            QMessageBox.critical(self, "错误", f"查看Cookie失败: {str(e)}")

    def clear_cookies(self):
        """清空Cookie"""
        try:
            reply = QMessageBox.question(
                self,
                "确认清空",
                "确定要清空所有Cookie吗？此操作不可撤销。",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No
            )

            if reply == QMessageBox.Yes:
                # 清空配置表中的cookie数据
                config_manager.set_value('jimeng.cookies', '', 'jimeng')

                # 更新状态
                self.update_cookie_status()

                QMessageBox.information(self, "成功", "已清空所有Cookie")

        except Exception as e:
            QMessageBox.critical(self, "错误", f"清空Cookie失败: {str(e)}")

    def relogin_jimeng(self):
        """重新登录即梦获取Cookie"""
        try:
            reply = QMessageBox.question(
                self,
                "重新登录",
                "将打开浏览器进行即梦登录，获取新的Cookie。\n确定继续吗？",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No
            )

            if reply == QMessageBox.Yes:
                # 创建登录工作线程
                class LoginWorker(QThread):
                    login_success = pyqtSignal(str)
                    login_error = pyqtSignal(str)

                    def run(self):
                        try:
                            from services.jimeng_auth import JimengAuthService

                            auth_service = JimengAuthService()
                            result = auth_service.wait_for_login_and_get_cookies()

                            if result and result.get('success'):
                                # 保存cookies到数据库
                                success = config_manager.save_jimeng_cookies(result)
                                if success:
                                    self.login_success.emit("登录成功，Cookie已保存到数据库")
                                else:
                                    self.login_error.emit("登录成功但保存Cookie到数据库失败")
                            else:
                                error_msg = result.get('message', '登录失败或用户取消') if result else '登录失败或用户取消'
                                self.login_error.emit(error_msg)

                        except Exception as e:
                            self.login_error.emit(str(e))

                # 创建并启动工作线程
                self.login_worker = LoginWorker()
                self.login_worker.login_success.connect(self.on_login_success)
                self.login_worker.login_error.connect(self.on_login_error)
                self.login_worker.start()

                # 显示进度提示
                QMessageBox.information(self, "提示", "浏览器已打开，请完成登录操作")

        except Exception as e:
            QMessageBox.critical(self, "错误", f"启动重新登录失败: {str(e)}")

    def on_login_success(self, message):
        """登录成功回调"""
        self.update_cookie_status()
        QMessageBox.information(self, "成功", message)

    def on_login_error(self, error_msg):
        """登录失败回调"""
        QMessageBox.warning(self, "登录失败", f"登录过程中出现错误:\n{error_msg}")