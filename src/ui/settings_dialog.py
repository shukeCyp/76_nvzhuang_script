#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
设置对话框
"""

import os
from PyQt5.QtWidgets import (QDialog, QVBoxLayout, QHBoxLayout, QLabel, 
                             QLineEdit, QPushButton, QSpinBox, QCheckBox,
                             QGroupBox, QFileDialog, QTabWidget, QWidget,
                             QFormLayout, QMessageBox, QTextEdit)
from PyQt5.QtCore import Qt
from PyQt5.QtGui import QFont

from models.database import config_manager


class SettingsDialog(QDialog):
    """设置对话框"""
    
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("应用设置")
        self.setFixedSize(600, 500)
        self.setModal(True)
        
        # 创建界面
        self.init_ui()
        
        # 加载当前设置
        self.load_settings()
    
    def init_ui(self):
        """初始化界面"""
        layout = QVBoxLayout(self)
        
        # 创建标签页
        self.tab_widget = QTabWidget()
        
        # API设置标签页
        self.create_api_tab()
        
        # 路径设置标签页
        self.create_paths_tab()
        
        # 行为设置标签页
        self.create_behavior_tab()
        
        layout.addWidget(self.tab_widget)
        
        # 底部按钮
        self.create_buttons(layout)
    
    def create_api_tab(self):
        """创建API设置标签页"""
        api_tab = QWidget()
        layout = QVBoxLayout(api_tab)
        
        # Google API设置组
        google_group = QGroupBox("Google API 设置")
        google_layout = QFormLayout(google_group)
        
        self.google_api_key_edit = QLineEdit()
        self.google_api_key_edit.setEchoMode(QLineEdit.Password)
        self.google_api_key_edit.setPlaceholderText("输入Google Gemini API密钥")
        google_layout.addRow("API密钥:", self.google_api_key_edit)
        
        # 显示/隐藏API密钥
        self.show_google_key_cb = QCheckBox("显示API密钥")
        self.show_google_key_cb.toggled.connect(self.toggle_google_key_visibility)
        google_layout.addRow("", self.show_google_key_cb)
        
        layout.addWidget(google_group)
        
        # 大模型API设置组
        llm_group = QGroupBox("大模型 API 设置")
        llm_layout = QFormLayout(llm_group)
        
        self.llm_api_key_edit = QLineEdit()
        self.llm_api_key_edit.setEchoMode(QLineEdit.Password)
        self.llm_api_key_edit.setPlaceholderText("输入大模型API密钥（可选）")
        llm_layout.addRow("API密钥:", self.llm_api_key_edit)
        
        self.llm_base_url_edit = QLineEdit()
        self.llm_base_url_edit.setPlaceholderText("输入API基础URL（可选）")
        llm_layout.addRow("基础URL:", self.llm_base_url_edit)

        self.llm_proxy_edit = QLineEdit()
        self.llm_proxy_edit.setPlaceholderText("输入LLM API代理地址（可选）")
        llm_layout.addRow("API代理:", self.llm_proxy_edit)

        # 显示/隐藏LLM API密钥
        self.show_llm_key_cb = QCheckBox("显示API密钥")
        self.show_llm_key_cb.toggled.connect(self.toggle_llm_key_visibility)
        llm_layout.addRow("", self.show_llm_key_cb)
        
        layout.addWidget(llm_group)
        
        layout.addStretch()
        self.tab_widget.addTab(api_tab, "API设置")
    
    def create_paths_tab(self):
        """创建路径设置标签页"""
        paths_tab = QWidget()
        layout = QVBoxLayout(paths_tab)
        
        # 路径设置组
        paths_group = QGroupBox("文件路径设置")
        paths_layout = QFormLayout(paths_group)
        
        # 数据爬取路径
        data_crawl_layout = QHBoxLayout()
        self.data_crawl_path_edit = QLineEdit()
        self.data_crawl_path_edit.setPlaceholderText("选择数据爬取路径")
        self.data_crawl_path_btn = QPushButton("浏览...")
        self.data_crawl_path_btn.clicked.connect(self.browse_data_crawl_path)
        data_crawl_layout.addWidget(self.data_crawl_path_edit)
        data_crawl_layout.addWidget(self.data_crawl_path_btn)
        paths_layout.addRow("数据爬取路径:", data_crawl_layout)

        # 图片下载路径
        image_layout = QHBoxLayout()
        self.image_path_edit = QLineEdit()
        self.image_path_edit.setPlaceholderText("选择图片下载路径")
        self.image_path_btn = QPushButton("浏览...")
        self.image_path_btn.clicked.connect(self.browse_image_path)
        image_layout.addWidget(self.image_path_edit)
        image_layout.addWidget(self.image_path_btn)
        paths_layout.addRow("图片下载路径:", image_layout)

        # 视频下载路径
        video_layout = QHBoxLayout()
        self.video_path_edit = QLineEdit()
        self.video_path_edit.setPlaceholderText("选择视频下载路径")
        self.video_path_btn = QPushButton("浏览...")
        self.video_path_btn.clicked.connect(self.browse_video_path)
        video_layout.addWidget(self.video_path_edit)
        video_layout.addWidget(self.video_path_btn)
        paths_layout.addRow("视频下载路径:", video_layout)
        
        layout.addWidget(paths_group)
        layout.addStretch()
        self.tab_widget.addTab(paths_tab, "路径设置")
    
    def create_behavior_tab(self):
        """创建行为设置标签页"""
        behavior_tab = QWidget()
        layout = QVBoxLayout(behavior_tab)
        
        # 处理设置组
        processing_group = QGroupBox("处理设置")
        processing_layout = QFormLayout(processing_group)
        
        # 线程数设置
        self.max_threads_spin = QSpinBox()
        self.max_threads_spin.setRange(1, 10)
        self.max_threads_spin.setValue(3)
        self.max_threads_spin.setSuffix(" 个线程")
        processing_layout.addRow("最大线程数:", self.max_threads_spin)
        
        layout.addWidget(processing_group)
        
        # 浏览器设置组
        browser_group = QGroupBox("浏览器设置")
        browser_layout = QFormLayout(browser_group)
        
        # 是否隐藏浏览器
        self.headless_browser_cb = QCheckBox("隐藏浏览器窗口")
        self.headless_browser_cb.setToolTip("启用后，浏览器操作将在后台进行，不显示窗口")
        browser_layout.addRow("", self.headless_browser_cb)
        
        # 浏览器超时设置
        self.browser_timeout_spin = QSpinBox()
        self.browser_timeout_spin.setRange(10, 300)
        self.browser_timeout_spin.setValue(30)
        self.browser_timeout_spin.setSuffix(" 秒")
        processing_layout.addRow("浏览器超时:", self.browser_timeout_spin)
        
        layout.addWidget(browser_group)
        
        # 网络设置组
        network_group = QGroupBox("网络设置")
        network_layout = QFormLayout(network_group)
        
        # 请求超时
        self.request_timeout_spin = QSpinBox()
        self.request_timeout_spin.setRange(5, 120)
        self.request_timeout_spin.setValue(30)
        self.request_timeout_spin.setSuffix(" 秒")
        network_layout.addRow("请求超时:", self.request_timeout_spin)
        
        # 重试次数
        self.max_retries_spin = QSpinBox()
        self.max_retries_spin.setRange(1, 10)
        self.max_retries_spin.setValue(3)
        self.max_retries_spin.setSuffix(" 次")
        network_layout.addRow("最大重试次数:", self.max_retries_spin)
        
        layout.addWidget(network_group)
        
        layout.addStretch()
        self.tab_widget.addTab(behavior_tab, "行为设置")
    
    def create_buttons(self, layout):
        """创建底部按钮"""
        button_layout = QHBoxLayout()
        
        # 重置按钮
        self.reset_btn = QPushButton("重置默认值")
        self.reset_btn.clicked.connect(self.reset_to_defaults)
        button_layout.addWidget(self.reset_btn)
        
        button_layout.addStretch()
        
        # 取消按钮
        self.cancel_btn = QPushButton("取消")
        self.cancel_btn.clicked.connect(self.reject)
        button_layout.addWidget(self.cancel_btn)
        
        # 保存按钮
        self.save_btn = QPushButton("保存")
        self.save_btn.setDefault(True)
        self.save_btn.clicked.connect(self.save_settings)
        self.save_btn.setStyleSheet("""
            QPushButton {
                background-color: #007bff;
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: 4px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #0056b3;
            }
            QPushButton:pressed {
                background-color: #004085;
            }
        """)
        button_layout.addWidget(self.save_btn)
        
        layout.addLayout(button_layout)
    
    def toggle_google_key_visibility(self, checked):
        """切换Google API密钥显示/隐藏"""
        if checked:
            self.google_api_key_edit.setEchoMode(QLineEdit.Normal)
        else:
            self.google_api_key_edit.setEchoMode(QLineEdit.Password)
    
    def toggle_llm_key_visibility(self, checked):
        """切换LLM API密钥显示/隐藏"""
        if checked:
            self.llm_api_key_edit.setEchoMode(QLineEdit.Normal)
        else:
            self.llm_api_key_edit.setEchoMode(QLineEdit.Password)
    
    def browse_image_path(self):
        """浏览图片下载路径"""
        path = QFileDialog.getExistingDirectory(
            self,
            "选择图片下载路径",
            self.image_path_edit.text() or os.path.expanduser("~")
        )
        if path:
            self.image_path_edit.setText(path)

    def browse_video_path(self):
        """浏览视频下载路径"""
        path = QFileDialog.getExistingDirectory(
            self,
            "选择视频下载路径",
            self.video_path_edit.text() or os.path.expanduser("~")
        )
        if path:
            self.video_path_edit.setText(path)
    
    def browse_data_crawl_path(self):
        """浏览数据爬取路径"""
        path = QFileDialog.getExistingDirectory(
            self,
            "选择数据爬取路径",
            self.data_crawl_path_edit.text() or os.path.expanduser("~")
        )
        if path:
            self.data_crawl_path_edit.setText(path)
    
    def load_settings(self):
        """加载当前设置"""
        try:
            # API设置
            self.google_api_key_edit.setText(
                config_manager.get_value('api.gemini_key', '')
            )
            self.llm_api_key_edit.setText(
                config_manager.get_value('api.llm_key', '')
            )
            self.llm_base_url_edit.setText(
                config_manager.get_value('api.llm_base_url', '')
            )
            self.llm_proxy_edit.setText(
                config_manager.get_value('api.llm_proxy', '')
            )
            
            # 路径设置
            self.data_crawl_path_edit.setText(
                config_manager.get_value('paths.data_crawl', '')
            )
            self.image_path_edit.setText(
                config_manager.get_value('paths.image_download', '')
            )
            self.video_path_edit.setText(
                config_manager.get_value('paths.video_download', '')
            )
            
            # 行为设置
            self.max_threads_spin.setValue(
                config_manager.get_value('processing.max_threads', 3)
            )
            self.headless_browser_cb.setChecked(
                config_manager.get_value('browser.headless', True)
            )
            self.browser_timeout_spin.setValue(
                config_manager.get_value('browser.timeout', 30)
            )
            self.request_timeout_spin.setValue(
                config_manager.get_value('network.timeout', 30)
            )
            self.max_retries_spin.setValue(
                config_manager.get_value('network.max_retries', 3)
            )
            
        except Exception as e:
            print(f"加载设置失败: {e}")
    
    def save_settings(self):
        """保存设置"""
        try:
            # 注意：允许所有字段为空，用户可以稍后配置
            
            # API设置
            config_manager.set_value('api.gemini_key', self.google_api_key_edit.text().strip(), 'api', 'Gemini API密钥')
            config_manager.set_value('api.llm_key', self.llm_api_key_edit.text().strip(), 'api', '大模型API密钥')
            config_manager.set_value('api.llm_base_url', self.llm_base_url_edit.text().strip(), 'api', '大模型API基础URL')
            config_manager.set_value('api.llm_proxy', self.llm_proxy_edit.text().strip(), 'api', 'LLM API代理')
            
            # 路径设置
            config_manager.set_value('paths.data_crawl', self.data_crawl_path_edit.text().strip(), 'paths', '数据爬取路径')
            config_manager.set_value('paths.image_download', self.image_path_edit.text().strip(), 'paths', '图片下载路径')
            config_manager.set_value('paths.video_download', self.video_path_edit.text().strip(), 'paths', '视频下载路径')
            
            # 行为设置
            config_manager.set_value('processing.max_threads', self.max_threads_spin.value(), 'processing', '最大线程数')
            config_manager.set_value('browser.headless', self.headless_browser_cb.isChecked(), 'browser', '是否隐藏浏览器')
            config_manager.set_value('browser.timeout', self.browser_timeout_spin.value(), 'browser', '浏览器超时时间')
            config_manager.set_value('network.timeout', self.request_timeout_spin.value(), 'network', '网络请求超时')
            config_manager.set_value('network.max_retries', self.max_retries_spin.value(), 'network', '最大重试次数')
            
            # 创建必要的目录
            self.create_directories()
            
            QMessageBox.information(self, "成功", "设置已保存！")
            self.accept()
            
        except Exception as e:
            QMessageBox.critical(self, "错误", f"保存设置失败：{str(e)}")
    
    def create_directories(self):
        """创建必要的目录"""
        try:
            paths = [
                self.data_crawl_path_edit.text().strip(),
                self.image_path_edit.text().strip(),
                self.video_path_edit.text().strip()
            ]
            
            for path in paths:
                if path:
                    os.makedirs(path, exist_ok=True)
                    
        except Exception as e:
            print(f"创建目录失败: {e}")
    
    def reset_to_defaults(self):
        """重置为默认值"""
        reply = QMessageBox.question(
            self, 
            "确认重置", 
            "确定要重置所有设置为默认值吗？",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )
        
        if reply == QMessageBox.Yes:
            # 重置为默认值（空值）
            self.google_api_key_edit.setText('')
            self.llm_api_key_edit.setText('')
            self.llm_base_url_edit.setText('')
            self.llm_proxy_edit.setText('')

            self.data_crawl_path_edit.setText('')
            self.image_path_edit.setText('')
            self.video_path_edit.setText('')
            
            self.max_threads_spin.setValue(3)
            self.headless_browser_cb.setChecked(True)
            self.browser_timeout_spin.setValue(30)
            self.request_timeout_spin.setValue(30)
            self.max_retries_spin.setValue(3) 