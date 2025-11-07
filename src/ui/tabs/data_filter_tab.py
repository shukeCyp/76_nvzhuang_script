#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据筛选标签页
"""

import os
import json
import shutil
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel,
                             QLineEdit, QPushButton, QTextEdit, QFileDialog,
                             QMessageBox, QProgressBar, QGroupBox, QFormLayout)
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtGui import QFont

from models.database import config_manager
from services.openai_client import openai_client


class DataFilterWorker(QThread):
    """数据筛选工作线程"""
    progress_update = pyqtSignal(str)
    progress_bar_update = pyqtSignal(int)
    finished_signal = pyqtSignal(str)
    error_signal = pyqtSignal(str)

    def __init__(self, source_folder, filter_category):
        super().__init__()
        self.source_folder = source_folder
        self.filter_category = filter_category
        self.is_cancelled = False

    def run(self):
        try:
            self.progress_update.emit("开始数据筛选...")

            # 检查源文件夹结构
            if not self.validate_source_folder():
                return

            # 创建目标文件夹
            target_folder = self.create_target_folder()
            if not target_folder:
                return

            # 获取所有商品数据
            items_data = self.get_items_data()
            if not items_data:
                return

            # 使用大模型筛选数据
            filtered_items = self.filter_items_with_ai(items_data)

            # 复制符合条件的数据
            self.copy_filtered_data(filtered_items, target_folder)

            self.finished_signal.emit(f"筛选完成！共筛选出 {len(filtered_items)} 个符合'{self.filter_category}'类目的商品")

        except Exception as e:
            self.error_signal.emit(f"筛选过程中发生错误: {str(e)}")

    def validate_source_folder(self):
        """验证源文件夹结构"""
        if not os.path.exists(self.source_folder):
            self.error_signal.emit("源文件夹不存在")
            return False

        items_folder = os.path.join(self.source_folder, "items")
        images_folder = os.path.join(self.source_folder, "images")

        if not os.path.exists(items_folder):
            self.error_signal.emit("源文件夹缺少items目录")
            return False

        if not os.path.exists(images_folder):
            self.error_signal.emit("源文件夹缺少images目录")
            return False

        self.progress_update.emit("✅ 源文件夹结构验证通过")
        return True

    def create_target_folder(self):
        """创建目标文件夹"""
        try:
            # 从源文件夹名称提取信息并添加后缀
            folder_name = os.path.basename(self.source_folder)
            target_folder_name = f"{folder_name}_{self.filter_category}"

            # 创建在源文件夹的同级目录
            parent_dir = os.path.dirname(self.source_folder)
            target_folder = os.path.join(parent_dir, target_folder_name)

            # 创建目标文件夹及其子目录
            os.makedirs(target_folder, exist_ok=True)
            os.makedirs(os.path.join(target_folder, "items"), exist_ok=True)
            os.makedirs(os.path.join(target_folder, "images"), exist_ok=True)

            self.progress_update.emit(f"✅ 创建目标文件夹: {target_folder_name}")
            return target_folder

        except Exception as e:
            self.error_signal.emit(f"创建目标文件夹失败: {str(e)}")
            return None

    def get_items_data(self):
        """获取所有商品数据"""
        try:
            items_folder = os.path.join(self.source_folder, "items")
            json_files = [f for f in os.listdir(items_folder) if f.endswith('.json')]

            if not json_files:
                self.error_signal.emit("未找到商品数据文件")
                return None

            items_data = []
            for json_file in json_files:
                file_path = os.path.join(items_folder, json_file)
                try:
                    with open(file_path, 'r', encoding='utf-8') as f:
                        item_data = json.load(f)
                        items_data.append(item_data)
                except Exception as e:
                    self.progress_update.emit(f"⚠️ 读取文件失败 {json_file}: {str(e)}")

            self.progress_update.emit(f"✅ 加载商品数据: {len(items_data)} 个商品")
            return items_data

        except Exception as e:
            self.error_signal.emit(f"读取商品数据失败: {str(e)}")
            return None

    def filter_items_with_ai(self, items_data):
        """使用AI筛选商品数据"""
        try:
            filtered_items = []
            total_items = len(items_data)

            self.progress_update.emit(f"🤖 开始AI筛选，总计 {total_items} 个商品...")
            self.progress_update.emit(f"🎯 筛选类目: {self.filter_category}")

            for i, item in enumerate(items_data):
                if self.is_cancelled:
                    self.progress_update.emit("⏹️ 用户取消筛选")
                    break

                # 更新进度
                progress = int((i + 1) / total_items * 100)
                self.progress_bar_update.emit(progress)

                product_id = item.get('product_id')
                if not product_id:
                    self.progress_update.emit(f"⚠️ 商品缺少ID，跳过")
                    continue

                # 检查对应的图片文件夹是否存在
                image_path = self.find_product_image(product_id)

                self.progress_update.emit(f"📄 处理商品 [{i+1}/{total_items}]: {item.get('title', 'Unknown')[:40]}...")
                if image_path:
                    product_folder = os.path.join(self.source_folder, "images", product_id)
                    if os.path.exists(product_folder) and os.path.isdir(product_folder):
                        self.progress_update.emit(f"🖼️ 找到图片文件夹: {product_id}/")
                    else:
                        self.progress_update.emit(f"🖼️ 找到图片文件: {os.path.basename(image_path)}")
                else:
                    self.progress_update.emit(f"🚫 未找到对应图片文件夹")

                # 使用AI判断是否符合类目
                classification_result = self.classify_with_ai(item, image_path)

                if classification_result:
                    filtered_items.append(item)
                    self.progress_update.emit(f"✅ 符合类目: {item.get('title', 'Unknown')[:30]}...")
                else:
                    self.progress_update.emit(f"❌ 不符合类目: {item.get('title', 'Unknown')[:30]}...")

            self.progress_update.emit(f"🎉 AI筛选完成，共筛选出 {len(filtered_items)} 个符合条件的商品")
            return filtered_items

        except Exception as e:
            self.progress_update.emit(f"💥 AI筛选异常: {str(e)}")
            self.error_signal.emit(f"AI筛选失败: {str(e)}")
            return []

    def find_product_image(self, product_id):
        """查找商品对应的图片文件夹"""
        images_folder = os.path.join(self.source_folder, "images")
        product_folder = os.path.join(images_folder, product_id)

        # 优先查找新的文件夹结构：images/商品ID/
        if os.path.exists(product_folder) and os.path.isdir(product_folder):
            # 查找第一张图片 (1.webp)
            first_image_path = os.path.join(product_folder, "1.webp")
            if os.path.exists(first_image_path):
                return first_image_path

            # 如果1.webp不存在，尝试查找文件夹中的第一张图片
            image_extensions = ['.webp', '.png', '.jpg', '.jpeg', '.bmp', '.gif']
            for ext in image_extensions:
                for filename in os.listdir(product_folder):
                    if filename.endswith(ext):
                        return os.path.join(product_folder, filename)

        # 兼容旧的文件结构：images/商品ID.webp
        for ext in ['.webp', '.png', '.jpg', '.jpeg']:
            image_path = os.path.join(images_folder, f"{product_id}{ext}")
            if os.path.exists(image_path):
                return image_path

        return None

    def classify_with_ai(self, item_data, image_path):
        """使用AI分类判断商品是否符合类目"""
        try:
            # 构造提示词
            product_info = {
                'title': item_data.get('title', ''),
                'category': item_data.get('category', ''),
                'price': item_data.get('price', ''),
                'seller_name': item_data.get('seller_name', '')
            }

            self.progress_update.emit(f"🔍 分析商品: {product_info['title'][:30]}...")

            prompt = f"""
请分析这个商品是否属于"{self.filter_category}"类目。

商品信息：
- 标题：{product_info['title']}
- 分类：{product_info['category']}
- 价格：{product_info['price']}
- 卖家：{product_info['seller_name']}

要求：
1. 仔细分析商品标题、分类和图片（如果有）
2. 判断是否符合"{self.filter_category}"类目
3. 只回答数字：1（符合）或 0（不符合）
4. 不要解释，只要数字结果

回答："""

            # 根据是否有图片选择不同的AI调用方式
            if image_path and os.path.exists(image_path):
                # 有图片，使用图片分析
                self.progress_update.emit(f"📡 调用AI图片分析接口...")
                result = openai_client.analyze_image(image_path, prompt, model="qwen3-14b")
            else:
                # 无图片，仅使用文本
                self.progress_update.emit(f"📡 调用AI文本分析接口...")
                result = openai_client.generate_text(prompt, model="qwen3-14b")

            if result.get('success'):
                response = result.get('content', '').strip()
                self.progress_update.emit(f"🤖 AI回复: {response}")

                # 提取数字结果
                if '1' in response:
                    self.progress_update.emit(f"✅ AI判断: 符合类目")
                    return True
                elif '0' in response:
                    self.progress_update.emit(f"❌ AI判断: 不符合类目")
                    return False
                else:
                    # 如果AI没有返回明确的0或1，默认不符合
                    self.progress_update.emit(f"⚠️ AI返回结果不明确: {response}")
                    return False
            else:
                error_msg = result.get('error', 'Unknown error')
                self.progress_update.emit(f"💔 AI调用失败: {error_msg}")
                return False

        except Exception as e:
            self.progress_update.emit(f"💥 AI分类异常: {str(e)}")
            return False

    def copy_filtered_data(self, filtered_items, target_folder):
        """复制符合条件的数据到目标文件夹"""
        try:
            self.progress_update.emit(f"📁 开始复制筛选后的数据，共 {len(filtered_items)} 个商品...")

            successful_copies = 0
            failed_copies = 0

            for i, item in enumerate(filtered_items):
                if self.is_cancelled:
                    self.progress_update.emit("⏹️ 复制操作被取消")
                    break

                product_id = item.get('product_id')
                if not product_id:
                    self.progress_update.emit(f"⚠️ 商品缺少ID，跳过复制")
                    failed_copies += 1
                    continue

                self.progress_update.emit(f"📄 复制商品 [{i+1}/{len(filtered_items)}]: {product_id}")

                # 复制JSON文件
                source_json = os.path.join(self.source_folder, "items", f"{product_id}.json")
                target_json = os.path.join(target_folder, "items", f"{product_id}.json")

                if os.path.exists(source_json):
                    shutil.copy2(source_json, target_json)
                    self.progress_update.emit(f"✅ JSON文件已复制: {product_id}.json")
                else:
                    self.progress_update.emit(f"❌ JSON文件不存在: {product_id}.json")
                    failed_copies += 1

                # 复制图片文件夹
                product_folder = os.path.join(self.source_folder, "images", product_id)
                target_product_folder = os.path.join(target_folder, "images", product_id)

                if os.path.exists(product_folder) and os.path.isdir(product_folder):
                    # 复制整个图片文件夹
                    shutil.copytree(product_folder, target_product_folder, dirs_exist_ok=True)
                    self.progress_update.emit(f"🖼️ 图片文件夹已复制: {product_id}/")
                    successful_copies += 1
                else:
                    # 兼容旧结构：查找单个图片文件
                    image_path = self.find_product_image(product_id)
                    if image_path:
                        image_filename = os.path.basename(image_path)
                        target_image = os.path.join(target_folder, "images", image_filename)
                        shutil.copy2(image_path, target_image)
                        self.progress_update.emit(f"🖼️ 图片文件已复制: {image_filename}")
                        successful_copies += 1
                    else:
                        self.progress_update.emit(f"🚫 未找到对应图片: {product_id}")

                # 更新进度
                progress = int((i + 1) / len(filtered_items) * 100)
                self.progress_bar_update.emit(progress)

            self.progress_update.emit(f"🎯 数据复制统计:")
            self.progress_update.emit(f"   ✅ 成功复制: {successful_copies} 个商品")
            self.progress_update.emit(f"   ❌ 复制失败: {failed_copies} 个商品")
            self.progress_update.emit("✅ 数据复制完成")

        except Exception as e:
            self.progress_update.emit(f"💥 复制数据异常: {str(e)}")
            self.error_signal.emit(f"复制数据失败: {str(e)}")

    def cancel(self):
        """取消操作"""
        self.is_cancelled = True


class DataFilterTab(QWidget):
    """数据筛选标签页"""

    def __init__(self):
        super().__init__()
        self.filter_worker = None
        self.init_ui()

    def init_ui(self):
        """初始化界面"""
        layout = QVBoxLayout(self)

        # 标题
        title_label = QLabel("数据筛选")
        title_label.setFont(QFont("Arial", 16, QFont.Bold))
        title_label.setAlignment(Qt.AlignCenter)
        title_label.setStyleSheet("color: #333; margin: 20px 0;")
        layout.addWidget(title_label)

        # 筛选配置组
        self.create_filter_config_group(layout)

        # 操作按钮组
        self.create_action_buttons_group(layout)

        # 进度显示组
        self.create_progress_group(layout)

        # 日志显示
        self.create_log_group(layout)

        layout.addStretch()

    def create_filter_config_group(self, parent_layout):
        """创建筛选配置组"""
        group = QGroupBox("筛选配置")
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

        # 选择源文件夹
        folder_layout = QHBoxLayout()
        self.source_folder_edit = QLineEdit()
        self.source_folder_edit.setPlaceholderText("请选择数据抓取生成的文件夹")
        self.source_folder_edit.setMinimumWidth(400)
        self.browse_folder_btn = QPushButton("选择文件夹")
        self.browse_folder_btn.setMaximumWidth(100)
        self.browse_folder_btn.clicked.connect(self.browse_source_folder)
        folder_layout.addWidget(self.source_folder_edit)
        folder_layout.addWidget(self.browse_folder_btn)
        layout.addRow("源文件夹:", folder_layout)

        # 筛选类目输入框
        self.filter_category_edit = QLineEdit()
        self.filter_category_edit.setPlaceholderText("输入要筛选的类目，如：女性服装、运动鞋、化妆品等")
        self.filter_category_edit.setMinimumWidth(400)
        layout.addRow("筛选类目:", self.filter_category_edit)

        parent_layout.addWidget(group)

    def create_action_buttons_group(self, parent_layout):
        """创建操作按钮组"""
        button_layout = QHBoxLayout()

        # 开始筛选按钮
        self.start_filter_btn = QPushButton("开始筛选")
        self.start_filter_btn.clicked.connect(self.start_filtering)
        self.start_filter_btn.setStyleSheet("""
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
        button_layout.addWidget(self.start_filter_btn)

        # 停止筛选按钮
        self.stop_filter_btn = QPushButton("停止筛选")
        self.stop_filter_btn.clicked.connect(self.stop_filtering)
        self.stop_filter_btn.setEnabled(False)
        self.stop_filter_btn.setStyleSheet("""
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
        button_layout.addWidget(self.stop_filter_btn)

        button_layout.addStretch()

        parent_layout.addLayout(button_layout)

    def create_progress_group(self, parent_layout):
        """创建进度显示组"""
        group = QGroupBox("筛选进度")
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
        group = QGroupBox("筛选日志")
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

    def browse_source_folder(self):
        """选择源文件夹"""
        folder = QFileDialog.getExistingDirectory(
            self,
            "选择数据抓取生成的文件夹",
            self.source_folder_edit.text() or os.path.expanduser("~")
        )
        if folder:
            self.source_folder_edit.setText(folder)

    def start_filtering(self):
        """开始筛选"""
        source_folder = self.source_folder_edit.text().strip()
        filter_category = self.filter_category_edit.text().strip()

        # 验证输入
        if not source_folder:
            QMessageBox.warning(self, "警告", "请选择源文件夹")
            return

        if not filter_category:
            QMessageBox.warning(self, "警告", "请输入筛选类目")
            return

        if not os.path.exists(source_folder):
            QMessageBox.warning(self, "警告", "源文件夹不存在")
            return

        # 检查LLM配置
        api_key = config_manager.get_value('api.llm_key', '')
        api_proxy = config_manager.get_value('api.llm_proxy', '')

        self.update_log("📋 检查API配置...")
        self.update_log(f"🔑 API密钥: {'已配置' if api_key else '未配置'}")
        self.update_log(f"🌐 API代理: {api_proxy if api_proxy else '未配置'}")

        if not api_key:
            self.update_log("❌ 未配置API密钥")
            QMessageBox.warning(self, "警告", "请先在设置页面配置大模型API密钥")
            return

        # 清空日志
        self.log_text.clear()
        self.progress_bar.setValue(0)

        # 创建并启动筛选工作线程
        self.filter_worker = DataFilterWorker(source_folder, filter_category)
        self.filter_worker.progress_update.connect(self.update_log)
        self.filter_worker.progress_bar_update.connect(self.update_progress)
        self.filter_worker.finished_signal.connect(self.on_filter_finished)
        self.filter_worker.error_signal.connect(self.on_filter_error)
        self.filter_worker.start()

        # 更新UI状态
        self.start_filter_btn.setEnabled(False)
        self.stop_filter_btn.setEnabled(True)
        self.status_label.setText("正在筛选...")

    def stop_filtering(self):
        """停止筛选"""
        if self.filter_worker and self.filter_worker.isRunning():
            self.filter_worker.cancel()
            self.filter_worker.quit()
            self.filter_worker.wait()

        # 更新UI状态
        self.start_filter_btn.setEnabled(True)
        self.stop_filter_btn.setEnabled(False)
        self.status_label.setText("筛选已停止")
        self.update_log("⚠️ 用户手动停止筛选")

    def update_log(self, message):
        """更新日志"""
        self.log_text.append(message)
        self.log_text.ensureCursorVisible()

    def update_progress(self, value):
        """更新进度条"""
        self.progress_bar.setValue(value)

    def on_filter_finished(self, message):
        """筛选完成回调"""
        self.start_filter_btn.setEnabled(True)
        self.stop_filter_btn.setEnabled(False)
        self.status_label.setText("筛选完成")
        self.update_log(f"🎉 {message}")
        QMessageBox.information(self, "完成", message)

    def on_filter_error(self, error_message):
        """筛选错误回调"""
        self.start_filter_btn.setEnabled(True)
        self.stop_filter_btn.setEnabled(False)
        self.status_label.setText("筛选失败")
        self.update_log(f"❌ {error_message}")
        QMessageBox.critical(self, "错误", error_message)