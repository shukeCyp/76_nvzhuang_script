#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据提取标签页
"""

import os
from datetime import datetime
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel,
                             QPushButton, QTextEdit, QFileDialog,
                             QMessageBox, QProgressBar, QGroupBox, QFormLayout,
                             QLineEdit)
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtGui import QFont

from models.database import config_manager


class DataExtractionWorker(QThread):
    """数据提取工作线程"""
    progress_update = pyqtSignal(str)
    progress_bar_update = pyqtSignal(int)
    finished_signal = pyqtSignal(str)
    error_signal = pyqtSignal(str)

    def __init__(self, txt_file_path):
        super().__init__()
        self.txt_file_path = txt_file_path
        self.is_cancelled = False

    def run(self):
        try:
            self.progress_update.emit("开始数据提取...")

            # 检查cookies
            cookies = config_manager.get_value('cookies', '')
            if not cookies:
                self.error_signal.emit("未找到即梦cookies，请先在设置页面配置")
                return

            # 从数据库获取数据抓取路径
            data_crawl_path = config_manager.get_value('paths.data_crawl', '')
            if not data_crawl_path:
                self.error_signal.emit("未配置数据抓取路径，请先在设置页面配置")
                return

            # 创建基于txt文件名和时间的文件夹
            txt_filename = os.path.splitext(os.path.basename(self.txt_file_path))[0]
            current_time = datetime.now().strftime("%Y%m%d-%H%M%S")
            folder_name = f"{txt_filename}-{current_time}-数据提取"
            self.output_folder = os.path.join(data_crawl_path, folder_name)

            self.progress_update.emit(f"📂 创建输出文件夹: {folder_name}")
            self.progress_update.emit(f"📂 完整路径: {self.output_folder}")

            # 读取商品ID列表
            product_ids = self.load_product_ids()
            if not product_ids:
                return

            # 创建输出目录
            if not self.create_output_directories():
                return

            # 提取数据
            self.extract_data(product_ids, cookies)

        except Exception as e:
            self.error_signal.emit(f"数据提取过程中发生错误: {str(e)}")

    def load_product_ids(self):
        """从txt文件加载商品ID"""
        try:
            if not os.path.exists(self.txt_file_path):
                self.error_signal.emit("txt文件不存在")
                return []

            with open(self.txt_file_path, 'r', encoding='utf-8') as f:
                lines = f.readlines()

            # 清理并过滤空行
            product_ids = []
            for line in lines:
                product_id = line.strip()
                if product_id:
                    product_ids.append(product_id)

            if not product_ids:
                self.error_signal.emit("txt文件中没有找到有效的商品ID")
                return []

            self.progress_update.emit(f"✅ 成功加载 {len(product_ids)} 个商品ID")
            return product_ids

        except Exception as e:
            self.error_signal.emit(f"读取txt文件失败: {str(e)}")
            return []

    def create_output_directories(self):
        """创建输出目录"""
        try:
            # 创建主输出目录
            os.makedirs(self.output_folder, exist_ok=True)

            # 创建items和images子目录
            items_dir = os.path.join(self.output_folder, "items")
            images_dir = os.path.join(self.output_folder, "images")

            os.makedirs(items_dir, exist_ok=True)
            os.makedirs(images_dir, exist_ok=True)

            self.progress_update.emit(f"✅ 创建输出目录: {self.output_folder}")
            return True

        except Exception as e:
            self.error_signal.emit(f"创建输出目录失败: {str(e)}")
            return False

    def extract_data(self, product_ids, cookies):
        """提取数据"""
        try:
            from services.data_extractor import DataExtractor

            extractor = DataExtractor(cookies=cookies)
            total_items = len(product_ids)
            successful_extractions = 0
            failed_extractions = 0

            self.progress_update.emit(f"🚀 开始处理 {total_items} 个商品...")

            for i, product_id in enumerate(product_ids):
                if self.is_cancelled:
                    self.progress_update.emit("⏹️ 用户取消提取")
                    break

                # 更新进度
                progress = int((i + 1) / total_items * 100)
                self.progress_bar_update.emit(progress)

                self.progress_update.emit(f"📄 处理商品 [{i+1}/{total_items}]: {product_id}")

                # 提取单个商品数据
                result = extractor.extract_product_data(product_id, self.output_folder)

                if result['success']:
                    successful_extractions += 1
                    self.progress_update.emit(f"✅ 成功: {result.get('item_name', 'Unknown')}")
                else:
                    failed_extractions += 1
                    self.progress_update.emit(f"❌ 失败: {result.get('error', 'Unknown error')}")

            # 显示统计结果
            self.progress_update.emit(f"🎯 提取统计:")
            self.progress_update.emit(f"   ✅ 成功提取: {successful_extractions} 个商品")
            self.progress_update.emit(f"   ❌ 提取失败: {failed_extractions} 个商品")

            self.finished_signal.emit(f"数据提取完成！成功提取 {successful_extractions} 个商品")

        except Exception as e:
            self.error_signal.emit(f"数据提取失败: {str(e)}")

    def cancel(self):
        """取消操作"""
        self.is_cancelled = True


class DataExtractionTab(QWidget):
    """数据提取标签页"""

    def __init__(self):
        super().__init__()
        self.extraction_worker = None
        self.init_ui()

    def init_ui(self):
        """初始化界面"""
        layout = QVBoxLayout(self)

        # 标题
        title_label = QLabel("数据提取")
        title_label.setFont(QFont("Arial", 16, QFont.Bold))
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setStyleSheet("color: #333; margin: 20px 0;")
        layout.addWidget(title_label)

        # 配置组
        self.create_config_group(layout)

        # 操作按钮组
        self.create_action_buttons_group(layout)

        # 进度显示组
        self.create_progress_group(layout)

        # 日志显示
        self.create_log_group(layout)

        layout.addStretch()

    def create_config_group(self, parent_layout):
        """创建配置组"""
        group = QGroupBox("提取配置")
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

        # 选择txt文件
        txt_file_layout = QHBoxLayout()
        self.txt_file_edit = QLineEdit()
        self.txt_file_edit.setPlaceholderText("请选择包含商品ID的txt文件（每行一个ID）")
        self.txt_file_edit.setMinimumWidth(500)
        self.browse_txt_btn = QPushButton("选择文件")
        self.browse_txt_btn.setMaximumWidth(100)
        self.browse_txt_btn.clicked.connect(self.browse_txt_file)
        txt_file_layout.addWidget(self.txt_file_edit)
        txt_file_layout.addWidget(self.browse_txt_btn)
        layout.addRow("商品ID文件:", txt_file_layout)

        # 显示输出路径信息
        info_label = QLabel()
        info_label.setText("📂 数据将保存到数据抓取路径（可在设置页面配置）")
        info_label.setStyleSheet("color: #666; font-size: 12px; padding: 5px;")
        layout.addRow("", info_label)

        parent_layout.addWidget(group)

    def create_action_buttons_group(self, parent_layout):
        """创建操作按钮组"""
        button_layout = QHBoxLayout()

        # 开始提取按钮
        self.start_extract_btn = QPushButton("开始提取")
        self.start_extract_btn.clicked.connect(self.start_extraction)
        self.start_extract_btn.setStyleSheet("""
            QPushButton {
                background-color: #28a745;
                color: white;
                border: none;
                padding: 10px 20px;
                border-radius: 5px;
                font-weight: bold;
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: #218838;
            }
            QPushButton:disabled {
                background-color: #6c757d;
            }
        """)
        button_layout.addWidget(self.start_extract_btn)

        # 停止提取按钮
        self.stop_extract_btn = QPushButton("停止提取")
        self.stop_extract_btn.clicked.connect(self.stop_extraction)
        self.stop_extract_btn.setEnabled(False)
        self.stop_extract_btn.setStyleSheet("""
            QPushButton {
                background-color: #dc3545;
                color: white;
                border: none;
                padding: 10px 20px;
                border-radius: 5px;
                font-weight: bold;
                font-size: 14px;
            }
            QPushButton:hover {
                background-color: #c82333;
            }
            QPushButton:disabled {
                background-color: #6c757d;
            }
        """)
        button_layout.addWidget(self.stop_extract_btn)

        button_layout.addStretch()

        parent_layout.addLayout(button_layout)

    def create_progress_group(self, parent_layout):
        """创建进度显示组"""
        group = QGroupBox("提取进度")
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

        # 进度条
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setStyleSheet("""
            QProgressBar {
                border: 2px solid #cccccc;
                border-radius: 5px;
                text-align: center;
                font-weight: bold;
            }
            QProgressBar::chunk {
                background-color: #28a745;
                border-radius: 3px;
            }
        """)
        layout.addWidget(self.progress_bar)

        # 状态标签
        self.status_label = QLabel("等待开始...")
        self.status_label.setAlignment(Qt.AlignCenter)
        self.status_label.setStyleSheet("font-weight: bold; color: #666;")
        layout.addWidget(self.status_label)

        parent_layout.addWidget(group)

    def create_log_group(self, parent_layout):
        """创建日志显示组"""
        group = QGroupBox("提取日志")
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

        self.log_text = QTextEdit()
        self.log_text.setMaximumHeight(200)
        self.log_text.setStyleSheet("""
            QTextEdit {
                font-family: Consolas, Monaco, monospace;
                font-size: 12px;
                background-color: #f8f9fa;
                border: 1px solid #ddd;
                border-radius: 4px;
                padding: 8px;
            }
        """)
        layout.addWidget(self.log_text)

        parent_layout.addWidget(group)

    def browse_txt_file(self):
        """选择txt文件"""
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "选择商品ID文件",
            "",
            "Text files (*.txt);;All files (*.*)"
        )
        if file_path:
            self.txt_file_edit.setText(file_path)

    def start_extraction(self):
        """开始提取"""
        txt_file_path = self.txt_file_edit.text().strip()

        # 验证输入
        if not txt_file_path:
            QMessageBox.warning(self, "警告", "请选择商品ID文件")
            return

        if not os.path.exists(txt_file_path):
            QMessageBox.warning(self, "警告", "商品ID文件不存在")
            return

        # 检查数据抓取路径配置
        data_crawl_path = config_manager.get_value('paths.data_crawl', '')
        if not data_crawl_path:
            QMessageBox.warning(self, "警告", "请先在设置页面配置数据抓取路径")
            return

        # 检查cookies配置
        jimeng_cookies = config_manager.get_value('cookies', '')
        if not jimeng_cookies:
            QMessageBox.warning(self, "警告", "请先在设置页面配置即梦cookies")
            return

        # 清空日志
        self.log_text.clear()
        self.progress_bar.setValue(0)

        # 创建并启动提取工作线程
        self.extraction_worker = DataExtractionWorker(txt_file_path)
        self.extraction_worker.progress_update.connect(self.update_log)
        self.extraction_worker.progress_bar_update.connect(self.update_progress)
        self.extraction_worker.finished_signal.connect(self.on_extraction_finished)
        self.extraction_worker.error_signal.connect(self.on_extraction_error)
        self.extraction_worker.start()

        # 更新UI状态
        self.start_extract_btn.setEnabled(False)
        self.stop_extract_btn.setEnabled(True)
        self.status_label.setText("正在提取...")

    def stop_extraction(self):
        """停止提取"""
        if self.extraction_worker and self.extraction_worker.isRunning():
            self.extraction_worker.cancel()
            self.extraction_worker.quit()
            self.extraction_worker.wait()

        # 更新UI状态
        self.start_extract_btn.setEnabled(True)
        self.stop_extract_btn.setEnabled(False)
        self.status_label.setText("提取已停止")
        self.update_log("⚠️ 用户手动停止提取")

    def update_log(self, message):
        """更新日志"""
        self.log_text.append(message)
        self.log_text.ensureCursorVisible()

    def update_progress(self, value):
        """更新进度条"""
        self.progress_bar.setValue(value)

    def on_extraction_finished(self, message):
        """提取完成回调"""
        self.start_extract_btn.setEnabled(True)
        self.stop_extract_btn.setEnabled(False)
        self.status_label.setText("提取完成")
        self.update_log(f"🎉 {message}")
        QMessageBox.information(self, "完成", message)

    def on_extraction_error(self, error_message):
        """提取错误回调"""
        self.start_extract_btn.setEnabled(True)
        self.stop_extract_btn.setEnabled(False)
        self.status_label.setText("提取失败")
        self.update_log(f"❌ {error_message}")
        QMessageBox.critical(self, "错误", error_message)