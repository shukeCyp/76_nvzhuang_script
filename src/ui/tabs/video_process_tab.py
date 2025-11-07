#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
视频处理标签页
"""

import os
import json
import datetime
import subprocess
import platform
import random
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel,
                             QPushButton, QTextEdit, QFileDialog,
                             QMessageBox, QScrollArea, QFrame, QDialog, QGridLayout, QComboBox, QSpinBox, QRadioButton)
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtGui import QFont, QPixmap

from models.task import Task
from models.database import config_manager
from workers.image_generation_worker import ImageGenerationWorker, MultiThreadImageWorker
from workers.video_generation_worker import MultiThreadVideoWorker


class VideoProcessTab(QWidget):
    """视频处理标签页"""

    def __init__(self):
        super().__init__()
        self.tasks = []  # 存储任务集合
        self.generation_worker = None  # 生图工作线程（共享线程池）
        self.video_worker = None  # 视频生成工作线程（共享线程池）
        
        # 分页相关
        self.current_page = 0
        self.items_per_page = 20  # 每页显示20个任务
        self.total_pages = 0
        
        self.init_ui()

    def init_ui(self):
        main_layout = QVBoxLayout()
        main_layout.setSpacing(8)
        main_layout.setContentsMargins(15, 10, 15, 10)

        # 紧凑控制面板
        control_panel = QWidget()
        control_panel.setStyleSheet("""
            QWidget {
                background-color: white;
                border-radius: 8px;
                border: 1px solid #e9ecef;
            }
        """)
        control_layout = QHBoxLayout(control_panel)
        control_layout.setContentsMargins(15, 10, 15, 10)
        control_layout.setSpacing(12)

        # 导入按钮（紧凑）
        self.import_btn = QPushButton("📁 导入文件夹")
        self.import_btn.setStyleSheet("""
            QPushButton {
                background-color: #4285f4;
                color: white;
                border: none;
                padding: 8px 16px;
                border-radius: 6px;
                font-weight: bold;
                font-size: 12px;
                min-width: 120px;
            }
            QPushButton:hover {
                background-color: #3367d6;
            }
        """)
        self.import_btn.clicked.connect(self.import_images_folder)

        # 操作按钮组（紧凑）
        self.refresh_btn = QPushButton("🔄")
        self.refresh_btn.setStyleSheet("""
            QPushButton {
                background-color: #6c757d;
                color: white;
                border: none;
                padding: 8px 12px;
                border-radius: 4px;
                font-weight: bold;
                font-size: 12px;
                min-width: 35px;
            }
            QPushButton:hover {
                background-color: #5a6268;
            }
        """)
        self.refresh_btn.clicked.connect(self.refresh_video_files)

        self.generate_photos_btn = QPushButton("📷 生图")
        self.generate_photos_btn.setStyleSheet("""
            QPushButton {
                background-color: #28a745;
                color: white;
                border: none;
                padding: 8px 12px;
                border-radius: 4px;
                font-weight: bold;
                font-size: 12px;
                min-width: 60px;
            }
            QPushButton:hover {
                background-color: #218838;
            }
        """)
        self.generate_photos_btn.clicked.connect(self.start_photo_generation)

        self.generate_video_btn = QPushButton("🎬 视频")
        self.generate_video_btn.setStyleSheet("""
            QPushButton {
                background-color: #007bff;
                color: white;
                border: none;
                padding: 8px 12px;
                border-radius: 4px;
                font-weight: bold;
                font-size: 12px;
                min-width: 60px;
            }
            QPushButton:hover {
                background-color: #0056b3;
            }
        """)
        self.generate_video_btn.clicked.connect(self.start_video_generation)

        # 图片提示词（紧凑）
        img_prompt_label = QLabel("图片:")
        img_prompt_label.setStyleSheet("font-weight: bold; font-size: 12px; color: #495057;")

        self.img_prompt_input = QTextEdit()
        self.img_prompt_input.setPlaceholderText("输入图片生成提示词...")
        self.img_prompt_input.setMaximumHeight(60)
        self.img_prompt_input.setStyleSheet("""
            QTextEdit {
                padding: 6px;
                border: 1px solid #ddd;
                border-radius: 4px;
                font-size: 12px;
                background-color: white;
            }
            QTextEdit:focus {
                border-color: #4285f4;
            }
        """)

        # 视频提示词（紧凑）
        video_prompt_label = QLabel("视频:")
        video_prompt_label.setStyleSheet("font-weight: bold; font-size: 12px; color: #495057;")

        self.video_prompt_input = QTextEdit()
        self.video_prompt_input.setPlaceholderText("输入视频生成提示词...")
        self.video_prompt_input.setMaximumHeight(60)
        self.video_prompt_input.setStyleSheet("""
            QTextEdit {
                padding: 6px;
                border: 1px solid #ddd;
                border-radius: 4px;
                font-size: 12px;
                background-color: white;
            }
            QTextEdit:focus {
                border-color: #4285f4;
            }
        """)

        # 添加到布局
        control_layout.addWidget(self.import_btn)
        control_layout.addWidget(self.refresh_btn)
        control_layout.addWidget(self.generate_photos_btn)
        control_layout.addWidget(self.generate_video_btn)
        control_layout.addWidget(img_prompt_label)
        control_layout.addWidget(self.img_prompt_input, 1)
        control_layout.addWidget(video_prompt_label)
        control_layout.addWidget(self.video_prompt_input, 1)

        # 文件展示区域
        self.create_file_display_area()

        # 组装主布局
        main_layout.addWidget(control_panel)
        main_layout.addWidget(self.scroll_area, 1)
        
        # 添加分页控件
        self.create_pagination_controls(main_layout)

        self.setLayout(main_layout)

    def create_file_display_area(self):
        """创建文件展示区域"""
        # 创建滚动区域
        self.scroll_area = QScrollArea()
        self.scroll_area.setWidgetResizable(True)
        self.scroll_area.setStyleSheet("""
            QScrollArea {
                border: 1px solid #e9ecef;
                border-radius: 12px;
                background-color: white;
            }
            QScrollBar:vertical {
                background-color: #f8f9fa;
                width: 8px;
                border-radius: 4px;
                margin: 2px;
            }
            QScrollBar::handle:vertical {
                background-color: #dee2e6;
                border-radius: 4px;
                min-height: 20px;
            }
            QScrollBar::handle:vertical:hover {
                background-color: #adb5bd;
            }
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
                height: 0px;
            }
        """)

        # 创建内容窗口部件
        self.content_widget = QWidget()
        self.content_layout = QVBoxLayout(self.content_widget)

        # 表头
        header_widget = QWidget()
        header_widget.setStyleSheet("""
            QWidget {
                background: qlineargradient(x1: 0, y1: 0, x2: 0, y2: 1,
                    stop: 0 #f8f9fa, stop: 1 #e9ecef);
                border-bottom: 2px solid #dee2e6;
                border-top-left-radius: 12px;
                border-top-right-radius: 12px;
            }
        """)
        header_layout = QHBoxLayout(header_widget)
        header_layout.setContentsMargins(15, 15, 15, 15)

        headers = ["序号", "产品图", "模特图", "视频", "操作"]

        # 设置权重分配：序号:1, 产品图:8, 模特图:18, 视频:4, 操作: 2
        stretches = [1, 8, 18, 4, 2]

        for i, (header, stretch) in enumerate(zip(headers, stretches)):
            label = QLabel(header)
            label.setStyleSheet("""
                QLabel {
                    font-weight: bold;
                    color: #495057;
                    font-size: 14px;
                    padding: 5px 10px;
                    background-color: transparent;
                }
            """)
            label.setAlignment(Qt.AlignCenter)
            header_layout.addWidget(label, stretch)

        self.content_layout.addWidget(header_widget)

        # 添加空状态提示
        self.add_empty_state()

        self.scroll_area.setWidget(self.content_widget)

    def add_empty_state(self):
        """添加空状态提示"""
        empty_widget = QWidget()
        empty_widget.setMinimumHeight(400)
        empty_widget.setStyleSheet("""
            QWidget {
                background-color: white;
                border-radius: 12px;
            }
        """)
        empty_layout = QVBoxLayout(empty_widget)
        empty_layout.setAlignment(Qt.AlignCenter)
        empty_layout.setSpacing(20)

        # 空状态图标
        empty_icon = QLabel("🎬")
        empty_icon.setAlignment(Qt.AlignCenter)
        empty_icon.setStyleSheet("""
            QLabel {
                font-size: 64px;
                color: #6c757d;
                background-color: #f8f9fa;
                border-radius: 50px;
                padding: 30px;
                margin-bottom: 20px;
            }
        """)

        # 空状态文字
        empty_text = QLabel("还没有导入任何数据")
        empty_text.setAlignment(Qt.AlignCenter)
        empty_text.setStyleSheet("""
            QLabel {
                font-size: 20px;
                font-weight: bold;
                color: #495057;
                margin-bottom: 10px;
            }
        """)

        # 提示文字
        hint_text = QLabel("点击上方「选择图片文件夹」按钮开始导入数据抓取的结果文件夹")
        hint_text.setAlignment(Qt.AlignCenter)
        hint_text.setStyleSheet("""
            QLabel {
                font-size: 14px;
                color: #6c757d;
                line-height: 1.5;
            }
        """)

        # 添加提示步骤
        steps_text = QLabel("💡 使用步骤：数据抓取 → 导入文件夹 → 配置提示词 → 开始生图/视频")
        steps_text.setAlignment(Qt.AlignCenter)
        steps_text.setStyleSheet("""
            QLabel {
                font-size: 13px;
                color: #28a745;
                background-color: #f8fff9;
                padding: 15px 25px;
                border-radius: 8px;
                border: 1px solid #d4edda;
                margin-top: 20px;
            }
        """)

        empty_layout.addWidget(empty_icon)
        empty_layout.addWidget(empty_text)
        empty_layout.addWidget(hint_text)
        empty_layout.addWidget(steps_text)

        self.content_layout.addWidget(empty_widget)

    def create_pagination_controls(self, main_layout):
        """创建分页控件"""
        pagination_widget = QWidget()
        pagination_widget.setStyleSheet("""
            QWidget {
                background-color: #f8f9fa;
                border-top: 1px solid #dee2e6;
                padding: 10px;
            }
        """)
        pagination_layout = QHBoxLayout(pagination_widget)
        pagination_layout.setContentsMargins(15, 10, 15, 10)
        
        # 任务统计标签
        self.task_count_label = QLabel("共 0 个任务")
        self.task_count_label.setStyleSheet("""
            QLabel {
                font-size: 13px;
                color: #495057;
                font-weight: bold;
            }
        """)
        pagination_layout.addWidget(self.task_count_label)
        
        pagination_layout.addStretch()
        
        # 上一页按钮
        self.prev_page_btn = QPushButton("◀ 上一页")
        self.prev_page_btn.setStyleSheet("""
            QPushButton {
                background-color: #6c757d;
                color: white;
                border: none;
                padding: 6px 15px;
                border-radius: 4px;
                font-size: 12px;
                min-width: 80px;
            }
            QPushButton:hover {
                background-color: #5a6268;
            }
            QPushButton:disabled {
                background-color: #dee2e6;
                color: #6c757d;
            }
        """)
        self.prev_page_btn.clicked.connect(self.go_to_prev_page)
        self.prev_page_btn.setEnabled(False)
        pagination_layout.addWidget(self.prev_page_btn)
        
        # 页码显示
        self.page_label = QLabel("第 1/1 页")
        self.page_label.setStyleSheet("""
            QLabel {
                font-size: 13px;
                color: #495057;
                margin: 0 15px;
                font-weight: bold;
            }
        """)
        pagination_layout.addWidget(self.page_label)
        
        # 下一页按钮
        self.next_page_btn = QPushButton("下一页 ▶")
        self.next_page_btn.setStyleSheet("""
            QPushButton {
                background-color: #6c757d;
                color: white;
                border: none;
                padding: 6px 15px;
                border-radius: 4px;
                font-size: 12px;
                min-width: 80px;
            }
            QPushButton:hover {
                background-color: #5a6268;
            }
            QPushButton:disabled {
                background-color: #dee2e6;
                color: #6c757d;
            }
        """)
        self.next_page_btn.clicked.connect(self.go_to_next_page)
        self.next_page_btn.setEnabled(False)
        pagination_layout.addWidget(self.next_page_btn)
        
        # 添加到传入的主布局
        main_layout.addWidget(pagination_widget)
    
    def update_pagination_controls(self):
        """更新分页控件状态"""
        total_tasks = len(self.tasks)
        self.total_pages = (total_tasks + self.items_per_page - 1) // self.items_per_page if total_tasks > 0 else 1
        
        # 更新任务统计
        self.task_count_label.setText(f"共 {total_tasks} 个任务")
        
        # 更新页码显示
        current_display_page = self.current_page + 1
        self.page_label.setText(f"第 {current_display_page}/{self.total_pages} 页")
        
        # 更新按钮状态
        self.prev_page_btn.setEnabled(self.current_page > 0)
        self.next_page_btn.setEnabled(self.current_page < self.total_pages - 1)
    
    def go_to_prev_page(self):
        """上一页"""
        if self.current_page > 0:
            self.current_page -= 1
            self.refresh_current_page()
    
    def go_to_next_page(self):
        """下一页"""
        if self.current_page < self.total_pages - 1:
            self.current_page += 1
            self.refresh_current_page()
    
    def refresh_current_page(self):
        """刷新当前页显示"""
        self.clear_file_list()
        
        if not self.tasks:
            self.add_empty_state()
            self.update_pagination_controls()
            return
        
        # 计算当前页的任务范围
        start_idx = self.current_page * self.items_per_page
        end_idx = min(start_idx + self.items_per_page, len(self.tasks))
        
        # 只显示当前页的任务
        current_page_tasks = self.tasks[start_idx:end_idx]
        
        for task in current_page_tasks:
            self.add_task_item(task)
        
        self.update_pagination_controls()
        
        print(f"显示第 {self.current_page + 1}/{self.total_pages} 页，任务 {start_idx + 1}-{end_idx}/{len(self.tasks)}")
    
    def clear_file_list(self):
        """清除文件列表"""
        # 移除除表头外的所有组件
        for i in reversed(range(1, self.content_layout.count())):
            child = self.content_layout.takeAt(i)
            if child.widget():
                child.widget().deleteLater()

    def scan_images_in_folder(self, folder_path):
        """扫描文件夹中的图片（从images子目录）"""
        images = []
        image_extensions = {'.jpg', '.jpeg', '.png', '.bmp', '.gif', '.webp'}

        try:
            # 扫描images子目录
            images_folder = os.path.join(folder_path, "images")
            if os.path.exists(images_folder):
                for file in os.listdir(images_folder):
                    file_path = os.path.join(images_folder, file)
                    if os.path.isfile(file_path):
                        file_ext = os.path.splitext(file)[1].lower()
                        if file_ext in image_extensions:
                            images.append(file_path)

            # 按文件名排序
            images.sort()

        except Exception as e:
            print(f"扫描图片失败: {e}")

        return images

    def create_tasks_from_folder(self, folder_path):
        """从文件夹创建任务集合（基于JSON数据）"""
        try:
            # 清除现有内容
            self.clear_file_list()

            # 读取items目录中的JSON文件
            items_folder = os.path.join(folder_path, "items")
            images_folder = os.path.join(folder_path, "images")

            json_files = [f for f in os.listdir(items_folder) if f.endswith('.json')]

            if not json_files:
                QMessageBox.information(self, "提示", "该文件夹中未找到商品数据文件")
                self.add_empty_state()
                return

            # 创建任务集合
            self.tasks = []
            successful_tasks = 0
            failed_tasks = 0

            for i, json_file in enumerate(json_files):
                try:
                    # 读取JSON数据
                    json_path = os.path.join(items_folder, json_file)
                    with open(json_path, 'r', encoding='utf-8') as f:
                        item_data = json.load(f)

                    product_id = item_data.get('product_id')
                    if not product_id:
                        print(f"JSON文件 {json_file} 缺少product_id，跳过")
                        failed_tasks += 1
                        continue

                    # 查找对应的图片文件
                    image_path = self.find_product_image(images_folder, product_id)
                    if not image_path:
                        print(f"未找到产品 {product_id} 对应的图片文件，跳过")
                        failed_tasks += 1
                        continue

                    # 创建任务
                    task = Task(
                        task_id=successful_tasks + 1,
                        product_image=image_path,
                        img2img_prompt=""  # 默认为空
                    )
                    # 添加额外的商品信息
                    task.product_id = product_id
                    task.product_title = item_data.get('title', '')
                    task.product_price = item_data.get('price', '')

                    self.tasks.append(task)
                    successful_tasks += 1

                except Exception as e:
                    print(f"处理JSON文件 {json_file} 时出错: {e}")
                    failed_tasks += 1

            if not self.tasks:
                QMessageBox.information(self, "提示", "未找到有效的商品数据")
                self.add_empty_state()
                return

            # 重置到第一页
            self.current_page = 0
            
            # 更新界面显示（分页）
            self.refresh_tasks_display()

            # 更新选中状态显示
            self.update_selection_status()

            # 显示导入结果对话框（包含主图选择功能）
            dialog = ImportCompleteDialog(successful_tasks, failed_tasks, self.items_per_page, self.tasks, self)
            if dialog.exec_() == QDialog.Accepted:
                # 应用用户选择的默认主图
                default_image_index = dialog.get_selected_default_image()
                overflow_handling = dialog.get_overflow_handling()
                if default_image_index > 0:
                    self.apply_default_image_selection(default_image_index, overflow_handling)

        except Exception as e:
            QMessageBox.critical(self, "错误", f"导入失败: {str(e)}")

    def find_product_image(self, images_folder, product_id):
        """查找商品对应的图片文件（支持新的文件夹结构）
        
        新结构：images/商品ID/1.webp
        旧结构：images/商品ID.webp (兼容)
        """
        # 优先尝试新的文件夹结构：images/商品ID/1.webp
        product_folder = os.path.join(images_folder, product_id)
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
        image_extensions = ['.webp', '.png', '.jpg', '.jpeg', '.bmp', '.gif']
        for ext in image_extensions:
            image_path = os.path.join(images_folder, f"{product_id}{ext}")
            if os.path.exists(image_path):
                return image_path

        return None

    def refresh_tasks_display(self):
        """刷新任务显示（使用分页）"""
        # 使用分页刷新
        self.refresh_current_page()

    def add_task_item(self, task):
        """添加任务项目（简洁版）"""
        # 主容器
        item_widget = QWidget()
        
        # 根据是否有选中的模特图来设置边框样式
        if task.get_selected_model_image():
            item_widget.setStyleSheet("""
                QWidget {
                    background-color: white;
                    border-radius: 10px;
                    border: 2px solid #28a745;
                    margin: 6px 2px;
                }
                QWidget:hover {
                    border-color: #20c997;
                    background-color: #f0fff4;
                }
            """)
        else:
            item_widget.setStyleSheet("""
                QWidget {
                    background-color: white;
                    border-radius: 10px;
                    border: 1px solid #e8e8e8;
                    margin: 6px 2px;
                }
                QWidget:hover {
                    border-color: #4285f4;
                    background-color: #f8f9ff;
                }
            """)
        
        main_layout = QHBoxLayout(item_widget)
        main_layout.setContentsMargins(6, 14, 16, 14)  # 减少左边距
        main_layout.setSpacing(12)

        # 使用与表头相同的权重分配：序号:1, 产品图:8, 模特图:18, 视频:4, 操作:2
        stretches = [1, 8, 18, 4, 2]

        # 序号容器
        id_container = QWidget()
        id_container_layout = QVBoxLayout(id_container)
        id_container_layout.setContentsMargins(0, 0, 0, 0)
        id_container_layout.setSpacing(2)

        # 主图数量标签
        product_images_count = len(self.get_all_product_images(task))
        count_label = QLabel(f"{product_images_count}张")
        count_label.setAlignment(Qt.AlignCenter)
        count_label.setStyleSheet("""
            QLabel {
                background-color: #28a745;
                color: white;
                border: 1px solid #1e7e34;
                border-radius: 4px;
                padding: 8px 10px;
                font-weight: bold;
                font-size: 12px;
                min-width: 35px;
                max-width: 45px;
            }
        """)
        count_label.setFixedHeight(64)
        id_container_layout.addWidget(count_label)

        # 序号（进一步增加高度，确保文字完全显示）
        id_label = QLabel(f"#{task.id}")
        id_label.setAlignment(Qt.AlignCenter)
        id_label.setStyleSheet("""
            QLabel {
                background-color: #e9ecef;
                color: #212529;
                border: 1px solid #adb5bd;
                border-radius: 4px;
                padding: 8px 8px;
                font-weight: bold;
                font-size: 12px;
                min-width: 45px;
                max-width: 55px;
            }
        """)
        id_label.setFixedHeight(40)
        id_container_layout.addWidget(id_label)

        main_layout.addWidget(id_container, stretches[0])

        # 商品图（窄而高）
        product_widget = self.create_clickable_product_image(task, 110, 180)
        main_layout.addWidget(product_widget, stretches[1])

        # 模特图区域
        model_container = QWidget()
        model_layout = QHBoxLayout(model_container)
        model_layout.setContentsMargins(0, 0, 0, 0)
        model_layout.setSpacing(6)

        pre_images = [task.pre_image1, task.pre_image2, task.pre_image3, task.pre_image4]
        for i in range(4):
            if pre_images[i] and os.path.exists(pre_images[i]):
                img_widget = self.create_clickable_model_image(pre_images[i], f"模特{i+1}", 85, 150, task, i)
            else:
                img_widget = self.create_clickable_placeholder("", 85, 150, task, i)

            # 在选中的模特图上添加高亮边框
            if task.selected_model_index == i:
                img_widget.setStyleSheet("""
                    QWidget {
                        border: 3px solid #28a745;
                        border-radius: 8px;
                        background-color: #f0fff4;
                    }
                    QWidget:hover {
                        border-color: #20c997;
                        background-color: #e8f5e9;
                    }
                """)

            model_layout.addWidget(img_widget)

        main_layout.addWidget(model_container, stretches[2])

        # 视频
        if task.video_path and os.path.exists(task.video_path):
            video_widget = self.create_video_widget(task.video_path, 120, 160)
        else:
            video_widget = self.create_video_widget(None, 120, 160)
        main_layout.addWidget(video_widget, stretches[3])

        # 操作按钮
        action_widget = self.create_action_buttons(task)
        main_layout.addWidget(action_widget, stretches[4])
        
        self.content_layout.addWidget(item_widget)

    def create_image_widget(self, image_path, placeholder_text, width, height):
        """创建图片显示组件（优化版：自适应竖屏图片）"""
        widget = QWidget()
        widget.setMinimumSize(width, height)
        widget.setStyleSheet("""
            QWidget {
                border: none;
                border-radius: 8px;
                background-color: #f8f9fa;
            }
        """)

        layout = QVBoxLayout(widget)
        layout.setAlignment(Qt.AlignCenter)
        layout.setContentsMargins(5, 5, 5, 5)

        if image_path and os.path.exists(image_path):
            label = QLabel()
            pixmap = QPixmap(image_path)
            # 使用 KeepAspectRatio 保持原始比例，完整显示
            scaled_pixmap = pixmap.scaled(width-10, height-10, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            label.setPixmap(scaled_pixmap)
            label.setAlignment(Qt.AlignCenter)
            label.setStyleSheet("background-color: transparent;")
            layout.addWidget(label)
        else:
            icon_label = QLabel("🖼️")
            icon_label.setAlignment(Qt.AlignCenter)
            icon_label.setStyleSheet("font-size: 24px; color: #6c757d; margin-bottom: 5px;")

            text_label = QLabel(placeholder_text)
            text_label.setAlignment(Qt.AlignCenter)
            text_label.setStyleSheet("color: #6c757d; font-size: 12px;")

            layout.addWidget(icon_label)
            layout.addWidget(text_label)

        return widget

    def create_action_buttons(self, task):
        """创建操作按钮区域（简洁版）"""
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(8)

        # 生图按钮
        image_gen_btn = QPushButton("📷 生图")
        image_gen_btn.setStyleSheet("""
            QPushButton {
                background-color: #28a745;
                color: white;
                border: none;
                padding: 8px 14px;
                border-radius: 6px;
                font-weight: bold;
                font-size: 12px;
                min-height: 32px;
                min-width: 90px;
            }
            QPushButton:hover {
                background-color: #218838;
            }
            QPushButton:pressed {
                background-color: #1e7e34;
            }
            QPushButton:disabled {
                background-color: #dee2e6;
                color: #6c757d;
            }
        """)
        image_gen_btn.clicked.connect(lambda: self.generate_single_image(task))
        layout.addWidget(image_gen_btn)

        # 视频按钮
        video_gen_btn = QPushButton("🎬 视频")
        video_gen_btn.setStyleSheet("""
            QPushButton {
                background-color: #007bff;
                color: white;
                border: none;
                padding: 8px 14px;
                border-radius: 6px;
                font-weight: bold;
                font-size: 12px;
                min-height: 32px;
                min-width: 90px;
            }
            QPushButton:hover {
                background-color: #0056b3;
            }
            QPushButton:pressed {
                background-color: #004085;
            }
            QPushButton:disabled {
                background-color: #dee2e6;
                color: #6c757d;
            }
        """)
        video_gen_btn.clicked.connect(lambda: self.generate_single_video(task))

        if not task.get_selected_model_image():
            video_gen_btn.setEnabled(False)

        layout.addWidget(video_gen_btn)

        # 删除按钮
        delete_btn = QPushButton("🗑️ 删除")
        delete_btn.setStyleSheet("""
            QPushButton {
                background-color: #dc3545;
                color: white;
                border: none;
                padding: 8px 14px;
                border-radius: 6px;
                font-weight: bold;
                font-size: 12px;
                min-height: 32px;
                min-width: 90px;
            }
            QPushButton:hover {
                background-color: #c82333;
            }
            QPushButton:pressed {
                background-color: #bd2130;
            }
        """)
        delete_btn.clicked.connect(lambda: self.delete_task(task))
        layout.addWidget(delete_btn)

        layout.addStretch()

        return widget

    def create_clickable_model_image(self, image_path, placeholder_text, width, height, task, image_index):
        """创建可点击的模特图片组件（优化版）"""
        widget = QWidget()
        widget.setMinimumSize(width, height)
        widget.setStyleSheet("""
            QWidget {
                border: 2px solid transparent;
                border-radius: 8px;
                background-color: #f8f9fa;
            }
            QWidget:hover {
                border-color: #007bff;
            }
        """)
        widget.setCursor(Qt.PointingHandCursor)
        widget.mousePressEvent = lambda event: self.on_model_image_clicked(task, image_index)

        layout = QVBoxLayout(widget)
        layout.setAlignment(Qt.AlignCenter)
        layout.setContentsMargins(3, 3, 3, 3)

        if image_path and os.path.exists(image_path):
            label = QLabel()
            pixmap = QPixmap(image_path)
            scaled_pixmap = pixmap.scaled(width-6, height-20, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            label.setPixmap(scaled_pixmap)
            label.setAlignment(Qt.AlignCenter)
            label.setStyleSheet("background-color: transparent;")
            layout.addWidget(label)

            text_label = QLabel(f"模特图{image_index+1}")
            text_label.setAlignment(Qt.AlignCenter)
            text_label.setStyleSheet("color: #6c757d; font-size: 10px; font-weight: bold; padding: 2px;")
            text_label.setMaximumHeight(15)
            layout.addWidget(text_label)
        else:
            icon_label = QLabel("🖼️")
            icon_label.setAlignment(Qt.AlignCenter)
            icon_label.setStyleSheet("font-size: 20px; color: #6c757d;")
            layout.addWidget(icon_label)

        return widget

    def create_clickable_placeholder(self, text, width, height, task, image_index):
        """创建可点击的占位符组件（简洁版：无文字）"""
        widget = QWidget()
        widget.setMinimumSize(width, height)
        widget.setStyleSheet("""
            QWidget {
                border: 2px solid transparent;
                border-radius: 8px;
                background-color: #f8f9fa;
            }
            QWidget:hover {
                border-color: #007bff;
            }
        """)
        widget.setCursor(Qt.PointingHandCursor)
        widget.mousePressEvent = lambda event: self.on_model_image_clicked(task, image_index)

        layout = QVBoxLayout(widget)
        layout.setAlignment(Qt.AlignCenter)
        layout.setContentsMargins(5, 5, 5, 5)
        layout.setSpacing(0)

        # 尝试加载paidui.png图片
        placeholder_image_path = "paidui.png"
        if os.path.exists(placeholder_image_path):
            image_label = QLabel()
            pixmap = QPixmap(placeholder_image_path)
            # 使用完整高度显示图片
            scaled_pixmap = pixmap.scaled(width-10, height-10, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            image_label.setPixmap(scaled_pixmap)
            image_label.setAlignment(Qt.AlignCenter)
            layout.addWidget(image_label)
        else:
            # 缩小图标尺寸
            icon_label = QLabel("📷")
            icon_label.setAlignment(Qt.AlignCenter)
            icon_label.setStyleSheet("font-size: 12px; color: #6c757d;")
            layout.addWidget(icon_label)

        return widget

    def on_model_image_clicked(self, task, image_index):
        """模特图片点击事件处理"""
        # 设置任务的选中模特图索引
        task.set_selected_model_index(image_index)

        # 只刷新当前页（避免全部刷新）
        self.refresh_current_page()

        # 更新选中状态标签
        self.update_selection_status()

        print(f"任务 {task.id} 选中了模特图 {image_index + 1}")

    def update_selection_status(self):
        """更新选中状态（仅用于控制台输出）"""
        if self.tasks:
            status_texts = []
            for task in self.tasks:
                status_texts.append(f"任务{task.id}:模特图{task.selected_model_index + 1}")
            status_text = " | ".join(status_texts)
            print(f"[选中状态] {status_text}")

    def create_video_widget(self, video_path, width, height):
        """创建视频显示组件（优化版）"""
        widget = QWidget()
        widget.setMinimumSize(width, height)

        # 如果有视频文件，设置可点击样式
        if video_path and os.path.exists(video_path):
            widget.setStyleSheet("""
                QWidget {
                    border: 2px solid #28a745;
                    border-radius: 8px;
                    background-color: #212529;
                }
                QWidget:hover {
                    border-color: #20c997;
                    background-color: #2c3e50;
                    transform: scale(1.02);
                }
            """)
            widget.setCursor(Qt.PointingHandCursor)
            # 添加点击事件
            widget.mousePressEvent = lambda event: self.play_video(video_path)
        else:
            widget.setStyleSheet("""
                QWidget {
                    border: none;
                    border-radius: 8px;
                    background-color: #212529;
                }
            """)

        layout = QVBoxLayout(widget)
        layout.setAlignment(Qt.AlignCenter)
        layout.setContentsMargins(5, 5, 5, 5)
        layout.setSpacing(5)

        if video_path and os.path.exists(video_path):
            # 显示视频缩略图或播放器占位符
            play_icon = QLabel("▶️")
            play_icon.setAlignment(Qt.AlignCenter)
            play_icon.setStyleSheet("font-size: 32px; color: white;")

            # 显示文件名（不含扩展名）
            video_name = os.path.splitext(os.path.basename(video_path))[0]
            name_label = QLabel(video_name[:15] + "..." if len(video_name) > 15 else video_name)
            name_label.setAlignment(Qt.AlignCenter)
            name_label.setStyleSheet("color: white; font-size: 10px; font-weight: bold;")
            name_label.setMinimumHeight(20)

            # 添加点击提示
            hint_label = QLabel("点击播放")
            hint_label.setAlignment(Qt.AlignCenter)
            hint_label.setStyleSheet("color: #28a745; font-size: 9px;")
            hint_label.setMinimumHeight(15)

            layout.addWidget(play_icon)
            layout.addWidget(name_label)
            layout.addWidget(hint_label)
        else:
            # 显示视频占位符，使用paidui.png（无文字）
            placeholder_image_path = "paidui.png"
            if os.path.exists(placeholder_image_path):
                image_label = QLabel()
                pixmap = QPixmap(placeholder_image_path)
                # 使用完整高度显示图片
                scaled_pixmap = pixmap.scaled(width-10, height-10, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                image_label.setPixmap(scaled_pixmap)
                image_label.setAlignment(Qt.AlignCenter)
                layout.addWidget(image_label)
            else:
                # 如果图片不存在，显示播放图标（缩小）
                play_icon = QLabel("▶️")
                play_icon.setAlignment(Qt.AlignCenter)
                play_icon.setStyleSheet("font-size: 16px; color: white;")
                layout.addWidget(play_icon)

        return widget

    def validate_folder_structure(self, folder_path):
        """验证文件夹结构是否符合数据抓取格式
        
        支持两种结构：
        1. 新结构：images/商品ID/1.webp, 2.webp, ...
        2. 旧结构：images/商品ID.webp (兼容)
        """
        try:
            items_folder = os.path.join(folder_path, "items")
            images_folder = os.path.join(folder_path, "images")

            # 检查items和images目录是否存在
            if not os.path.exists(items_folder):
                print(f"缺少items目录: {items_folder}")
                print(f"❌ 您可能选择了错误的文件夹！")
                print(f"✅ 正确做法：选择数据抓取生成的根目录（包含items和images两个子文件夹的那个目录）")
                print(f"❌ 错误做法：不要选择items或images子文件夹本身")
                return False

            if not os.path.exists(images_folder):
                print(f"缺少images目录: {images_folder}")
                print(f"❌ 您可能选择了错误的文件夹！")
                print(f"✅ 正确做法：选择数据抓取生成的根目录（包含items和images两个子文件夹的那个目录）")
                print(f"❌ 错误做法：不要选择items或images子文件夹本身")
                return False

            # 检查items目录是否包含JSON文件
            json_files = [f for f in os.listdir(items_folder) if f.endswith('.json')]
            if not json_files:
                print("items目录中没有JSON文件")
                return False

            # 检查images目录是否包含图片文件或商品文件夹
            image_extensions = {'.jpg', '.jpeg', '.png', '.bmp', '.gif', '.webp'}
            image_count = 0
            
            # 检查是否有商品文件夹（新结构）
            for item in os.listdir(images_folder):
                item_path = os.path.join(images_folder, item)
                if os.path.isdir(item_path):
                    # 检查文件夹中的图片
                    for file in os.listdir(item_path):
                        if os.path.splitext(file)[1].lower() in image_extensions:
                            image_count += 1
                            break  # 每个文件夹只需要有一张图片即可
                elif os.path.splitext(item)[1].lower() in image_extensions:
                    # 旧结构：直接在images下的图片文件
                    image_count += 1

            if image_count == 0:
                print("images目录中没有图片文件或商品文件夹")
                return False

            print(f"文件夹验证成功: {len(json_files)} 个JSON文件, {image_count} 个商品图片")
            return True

        except Exception as e:
            print(f"验证文件夹结构时出错: {e}")
            return False

    def import_images_folder(self):
        """导入图片文件夹并创建任务集合"""
        folder = QFileDialog.getExistingDirectory(self, "选择图片文件夹")
        if folder:
            # 验证文件夹格式是否与数据抓取一致
            if self.validate_folder_structure(folder):
                self.create_tasks_from_folder(folder)
            else:
                QMessageBox.warning(
                    self,
                    "文件夹格式错误",
                    "请选择数据抓取生成的【根文件夹】！\n\n❌ 错误示例：\n• /路径/2025-10-17-114033-女装/images  ← 这是错的\n• /路径/2025-10-17-114033-女装/items   ← 这也是错的\n\n✅ 正确示例：\n• /路径/2025-10-17-114033-女装  ← 选这个根目录\n\n正确的文件夹结构应包含：\n• items/ 目录（包含商品JSON文件）\n• images/ 目录（包含商品图片文件夹）\n\n提示：选择带有日期时间戳的那个文件夹"
                )

    def refresh_video_files(self):
        """刷新任务列表"""
        if not self.tasks:
            return

        # 刷新任务显示
        self.refresh_tasks_display()

    def start_photo_generation(self):
        """开始生图"""
        prompt = self.img_prompt_input.toPlainText().strip()
        if not prompt:
            QMessageBox.warning(self, "警告", "请输入图片提示词")
            return

        if not self.tasks:
            QMessageBox.warning(self, "警告", "请先导入图片文件夹")
            return

        # 检查即梦cookies
        cookies = config_manager.get_value('jimeng.cookies', '')
        if not cookies:
            QMessageBox.warning(self, "警告", "请先在设置页面完成即梦登录")
            return

        # 如果有正在运行的任务，先停止
        if self.generation_worker and self.generation_worker.isRunning():
            QMessageBox.information(self, "提示", "有生图任务正在运行，请等待完成")
            return

        if self.video_worker and self.video_worker.isRunning():
            QMessageBox.information(self, "提示", "有视频生成任务正在运行，请等待完成")
            return

        # 获取线程数配置
        max_threads = config_manager.get_value('processing.max_threads', 3)

        # 获取浏览器设置
        headless_mode = config_manager.get_value('browser.headless', True)
        headless_status = "隐藏浏览器" if headless_mode else "显示浏览器"

        print(f"🔧 生图设置: 线程数={max_threads}, 浏览器={headless_status}")

        # 创建多线程生图工作线程
        self.generation_worker = MultiThreadImageWorker(self.tasks, prompt, cookies, max_threads=max_threads)
        self.generation_worker.progress_update.connect(self.on_generation_progress)
        self.generation_worker.task_completed.connect(self.on_task_completed)
        self.generation_worker.error.connect(self.on_generation_error)
        self.generation_worker.finished.connect(self.on_generation_finished)

        # 禁用按钮
        self.generate_photos_btn.setEnabled(False)
        self.generate_photos_btn.setText("生图中...")

        # 启动线程
        self.generation_worker.start()

        QMessageBox.information(self, "开始生图", f"开始多线程AI生图处理\n提示词: {prompt}\n任务数量: {len(self.tasks)}\n并发线程: 3\n\n自动添加随机背景场景 (共100个场景)")

    def on_generation_progress(self, message):
        """生图进度更新"""
        print(f"[生图进度] {message}")

    def on_task_completed(self, task_id, image_paths):
        """单个任务完成回调（优化版：仅更新数据，不刷新UI）"""
        # 更新任务的模特图片路径
        task_updated = False
        for task in self.tasks:
            if task.id == task_id:
                # 更新模特图片路径
                for i, path in enumerate(image_paths[:4]):  # 最多4张图片
                    if i == 0:
                        task.pre_image1 = path
                    elif i == 1:
                        task.pre_image2 = path
                    elif i == 2:
                        task.pre_image3 = path
                    elif i == 3:
                        task.pre_image4 = path

                # 更新选中模特图的image_path
                task.set_selected_model_index(task.selected_model_index)
                task_updated = True
                break

        # 不即时刷新UI，等待所有任务完成后由 on_generation_finished 统一刷新
        if task_updated:
            print(f"[任务完成] 任务ID {task_id} 完成，生成了 {len(image_paths)} 张模特图（数据已更新，等待批量刷新UI）")
        else:
            print(f"[任务完成] 任务ID {task_id} 未找到")

    def on_generation_error(self, error_message):
        """生图错误回调"""
        print(f"[生图错误] {error_message}")
        QMessageBox.warning(self, "生图错误", error_message)

    def on_generation_finished(self):
        """所有生图任务完成（批量刷新UI）"""
        # 恢复按钮状态
        self.generate_photos_btn.setEnabled(True)
        self.generate_photos_btn.setText("📷 生图")

        # 一次性刷新当前页UI
        self.refresh_current_page()
        
        QMessageBox.information(self, "生图完成", "所有图片生成任务已完成！")

    def start_video_generation(self):
        """开始生成视频"""
        video_prompt = self.video_prompt_input.toPlainText().strip()

        if not video_prompt:
            QMessageBox.warning(self, "警告", "请输入视频提示词")
            return

        if not self.tasks:
            QMessageBox.warning(self, "警告", "请先导入图片文件夹")
            return

        # 检查是否有选中的模特图
        valid_tasks = [task for task in self.tasks if task.get_selected_model_image()]
        if not valid_tasks:
            QMessageBox.warning(self, "警告", "请确保至少有一个任务已生成模特图并选中")
            return

        # 检查即梦cookies
        cookies = config_manager.get_value('jimeng.cookies', '')
        if not cookies:
            QMessageBox.warning(self, "警告", "请先在设置页面完成即梦登录")
            return

        # 检查是否有正在运行的任务
        if self.video_worker and self.video_worker.isRunning():
            QMessageBox.information(self, "提示", "有视频生成任务正在运行，请等待完成")
            return

        if self.generation_worker and self.generation_worker.isRunning():
            QMessageBox.information(self, "提示", "有生图任务正在运行，请等待完成")
            return

        # 获取线程数配置
        max_threads = config_manager.get_value('processing.max_threads', 3)

        # 获取浏览器设置
        headless_mode = config_manager.get_value('browser.headless', True)
        headless_status = "隐藏浏览器" if headless_mode else "显示浏览器"

        print(f"🎬 视频生成设置: 线程数={max_threads}, 浏览器={headless_status}")

        # 创建多线程视频生成工作线程
        self.video_worker = MultiThreadVideoWorker(valid_tasks, video_prompt, cookies, max_threads=max_threads)
        self.video_worker.progress_update.connect(self.on_video_progress)
        self.video_worker.task_completed.connect(self.on_video_task_completed)
        self.video_worker.error.connect(self.on_video_error)
        self.video_worker.finished.connect(self.on_video_finished)

        # 禁用按钮
        self.generate_video_btn.setEnabled(False)
        self.generate_video_btn.setText("视频生成中...")

        # 启动线程
        self.video_worker.start()

        # 获取提示词信息
        prompt_lines = [line.strip() for line in video_prompt.strip().split('\n') if line.strip()]
        prompt_info = f"提示词数量: {len(prompt_lines)} 个"
        if len(prompt_lines) > 1:
            prompt_info += f"\n随机选择模式: 每个任务随机使用一个提示词"
        else:
            prompt_info += f"\n单一提示词: {prompt_lines[0][:50]}{'...' if len(prompt_lines[0]) > 50 else ''}"

        QMessageBox.information(self, "开始生成视频", f"开始多线程视频生成\n{prompt_info}\n有效任务数量: {len(valid_tasks)}\n并发线程: 3")


    def on_video_progress(self, message):
        """视频生成进度更新"""
        print(f"[视频生成进度] {message}")

    def on_video_task_completed(self, task_id, video_paths):
        """单个视频任务完成回调（优化版：仅更新数据，不刷新UI）"""
        # 更新任务的视频路径
        task_updated = False
        for task in self.tasks:
            if task.id == task_id:
                # 更新视频路径（假设只有一个视频）
                if video_paths:
                    task.video_path = video_paths[0]
                task_updated = True
                break

        # 不即时刷新UI，等待所有任务完成后由 on_video_finished 统一刷新
        if task_updated:
            print(f"[视频任务完成] 任务ID {task_id} 完成，生成了 {len(video_paths)} 个视频（数据已更新，等待批量刷新UI）")
        else:
            print(f"[视频任务完成] 任务ID {task_id} 未找到")

    def on_video_error(self, error_message):
        """视频生成错误回调"""
        print(f"[视频生成错误] {error_message}")
        QMessageBox.warning(self, "视频生成错误", error_message)

    def on_video_finished(self):
        """所有视频生成任务完成（批量刷新UI）"""
        # 恢复按钮状态
        self.generate_video_btn.setEnabled(True)
        self.generate_video_btn.setText("🎬 视频")

        # 一次性刷新当前页UI
        self.refresh_current_page()
        
        QMessageBox.information(self, "视频生成完成", "所有视频生成任务已完成！")

    def play_video(self, video_path):
        """播放视频"""
        try:
            if not os.path.exists(video_path):
                QMessageBox.warning(self, "视频不存在", f"视频文件不存在：{video_path}")
                return

            # 根据操作系统选择合适的播放器
            system = platform.system()
            if system == "Windows":
                # Windows使用默认程序打开
                os.startfile(video_path)
            elif system == "Darwin":  # macOS
                # macOS使用QuickTime Player或默认程序
                subprocess.run(["open", video_path])
            elif system == "Linux":
                # Linux使用默认程序
                subprocess.run(["xdg-open", video_path])
            else:
                QMessageBox.information(self, "提示", f"请手动打开视频文件：\n{video_path}")

        except Exception as e:
            QMessageBox.critical(self, "播放失败", f"无法播放视频：{str(e)}\n\n视频路径：{video_path}")
            print(f"[视频播放错误] {str(e)}")

    def generate_single_image(self, task):
        """为单个任务生成图片"""
        prompt = self.img_prompt_input.toPlainText().strip()
        if not prompt:
            QMessageBox.warning(self, "警告", "请输入图片提示词")
            return

        # 检查即梦cookies
        cookies = config_manager.get_value('jimeng.cookies', '')
        if not cookies:
            QMessageBox.warning(self, "警告", "请先在设置页面完成即梦登录")
            return

        # 允许并发执行，创建独立的单任务线程
        if self.generation_worker and self.generation_worker.isRunning():
            print(f"📷 批量生图正在运行，创建独立线程处理单个任务: 任务{task.id}")
            # 创建独立的单任务线程，线程数设为1避免资源竞争
            single_worker = MultiThreadImageWorker([task], prompt, cookies, max_threads=1)
            single_worker.progress_update.connect(lambda msg: print(f"[单任务生图] {msg}"))
            single_worker.task_completed.connect(self.on_task_completed)
            single_worker.error.connect(self.on_generation_error)
            single_worker.start()
            QMessageBox.information(self, "任务已启动", f"任务 {task.id} 已在独立线程中开始生图")
            return

        # 获取浏览器设置并打印单任务配置
        headless_mode = config_manager.get_value('browser.headless', True)
        headless_status = "隐藏浏览器" if headless_mode else "显示浏览器"
        print(f"📷 单任务生图设置: 线程数=1, 浏览器={headless_status}")

        # 创建单任务生图工作线程
        self.generation_worker = MultiThreadImageWorker([task], prompt, cookies, max_threads=1)
        self.generation_worker.progress_update.connect(self.on_generation_progress)
        self.generation_worker.task_completed.connect(self.on_task_completed)
        self.generation_worker.error.connect(self.on_generation_error)
        self.generation_worker.finished.connect(self.on_generation_finished)

        # 启动线程
        self.generation_worker.start()

        QMessageBox.information(self, "开始生图", f"开始为任务 {task.id} 生成图片\n提示词: {prompt}")

    def generate_single_video(self, task):
        """为单个任务生成视频"""
        video_prompt = self.video_prompt_input.toPlainText().strip()

        if not video_prompt:
            QMessageBox.warning(self, "警告", "请输入视频提示词")
            return

        # 检查是否有选中的模特图
        if not task.get_selected_model_image():
            QMessageBox.warning(self, "警告", "请确保该任务已生成模特图并选中")
            return

        # 检查即梦cookies
        cookies = config_manager.get_value('jimeng.cookies', '')
        if not cookies:
            QMessageBox.warning(self, "警告", "请先在设置页面完成即梦登录")
            return

        # 允许并发执行，创建独立的单任务线程
        if self.video_worker and self.video_worker.isRunning():
            print(f"🎬 批量视频生成正在运行，创建独立线程处理单个任务: 任务{task.id}")
            # 创建独立的单任务线程，线程数设为1避免资源竞争
            single_worker = MultiThreadVideoWorker([task], video_prompt, cookies, max_threads=1)
            single_worker.progress_update.connect(lambda msg: print(f"[单任务视频] {msg}"))
            single_worker.task_completed.connect(self.on_video_task_completed)
            single_worker.error.connect(self.on_video_error)
            single_worker.start()
            QMessageBox.information(self, "任务已启动", f"任务 {task.id} 已在独立线程中开始视频生成")
            return

        # 获取浏览器设置并打印单任务配置
        headless_mode = config_manager.get_value('browser.headless', True)
        headless_status = "隐藏浏览器" if headless_mode else "显示浏览器"
        print(f"🎬 单任务视频设置: 线程数=1, 浏览器={headless_status}")

        # 创建单任务视频生成工作线程
        self.video_worker = MultiThreadVideoWorker([task], video_prompt, cookies, max_threads=1)
        self.video_worker.progress_update.connect(self.on_video_progress)
        self.video_worker.task_completed.connect(self.on_video_task_completed)
        self.video_worker.error.connect(self.on_video_error)
        self.video_worker.finished.connect(self.on_video_finished)

        # 启动线程
        self.video_worker.start()

        QMessageBox.information(self, "开始生成视频", f"开始为任务 {task.id} 生成视频\n提示词: {video_prompt}")

    def create_clickable_product_image(self, task, width, height):
        """创建可点击的商品图片组件（简洁版：无提示文字）"""
        widget = QWidget()
        widget.setMinimumSize(width, height)
        widget.setStyleSheet("""
            QWidget {
                border: 2px solid #dee2e6;
                border-radius: 8px;
                background-color: #f8f9fa;
            }
            QWidget:hover {
                border-color: #4285f4;
                background-color: #f0f8ff;
            }
        """)
        widget.setCursor(Qt.PointingHandCursor)

        # 添加点击事件
        widget.mousePressEvent = lambda event: self.show_product_images_dialog(task)

        layout = QVBoxLayout(widget)
        layout.setAlignment(Qt.AlignCenter)
        layout.setContentsMargins(5, 5, 5, 5)

        if task.product_image and os.path.exists(task.product_image):
            # 显示实际图片（完整高度，无提示文字）
            label = QLabel()
            pixmap = QPixmap(task.product_image)
            scaled_pixmap = pixmap.scaled(width-10, height-10, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            label.setPixmap(scaled_pixmap)
            label.setAlignment(Qt.AlignCenter)
            layout.addWidget(label)
        else:
            # 显示占位符
            icon_label = QLabel("🖼️")
            icon_label.setAlignment(Qt.AlignCenter)
            icon_label.setStyleSheet("font-size: 24px; color: #6c757d;")
            layout.addWidget(icon_label)
            
            text_label = QLabel("无图片")
            text_label.setAlignment(Qt.AlignCenter)
            text_label.setStyleSheet("color: #6c757d; font-size: 12px;")
            layout.addWidget(text_label)

        return widget

    def show_product_images_dialog(self, task):
        """显示商品所有图片的对话框"""
        # 获取商品所有图片
        product_images = self.get_all_product_images(task)
        
        if not product_images:
            QMessageBox.information(self, "提示", "未找到该商品的图片")
            return
        
        # 创建并显示对话框
        dialog = ProductImagesDialog(task, product_images, self)
        dialog.image_selected.connect(lambda image_path: self.on_product_image_selected(task, image_path))
        dialog.exec_()
    
    def on_product_image_selected(self, task, image_path):
        """当用户选择新的商品主图时"""
        task.product_image = image_path
        print(f"商品 {task.id} 的主图已更新为: {image_path}")
        # 刷新当前页显示
        self.refresh_current_page()

    def delete_task(self, task):
        """删除任务"""
        try:
            # 删除相关文件
            self.delete_task_files(task)

            # 从任务列表中移除
            self.tasks.remove(task)

            # 重新分配任务ID
            for i, t in enumerate(self.tasks):
                t.id = i + 1

            # 刷新显示
            self.refresh_current_page()

        except Exception as e:
            print(f"删除任务时出错：{str(e)}")

    def delete_task_files(self, task):
        """删除任务相关的文件"""
        files_to_delete = []

        # 添加商品图片（如果是生成的）
        if task.product_image:
            files_to_delete.append(task.product_image)

        # 添加模特图片
        for i in range(1, 5):
            img_path = getattr(task, f'pre_image{i}', None)
            if img_path and os.path.exists(img_path):
                files_to_delete.append(img_path)

        # 添加视频文件
        if task.video_path and os.path.exists(task.video_path):
            files_to_delete.append(task.video_path)

        # 删除文件
        deleted_count = 0
        for file_path in files_to_delete:
            try:
                if os.path.exists(file_path):
                    os.remove(file_path)
                    deleted_count += 1
                    print(f"已删除文件: {file_path}")
            except Exception as e:
                print(f"删除文件失败 {file_path}: {e}")

        print(f"任务 {task.id} 共删除了 {deleted_count} 个文件")
    
    def get_all_product_images(self, task):
        """获取商品的所有图片"""
        product_images = []

        if not task.product_image or not os.path.exists(task.product_image):
            return product_images

        # 获取商品图片所在的文件夹
        product_dir = os.path.dirname(task.product_image)

        # 检查是否是新的文件夹结构（images/商品ID/）
        if os.path.basename(product_dir).isdigit():  # 商品ID文件夹
            # 新结构：遍历该文件夹中的所有图片
            try:
                image_extensions = ['.webp', '.png', '.jpg', '.jpeg', '.bmp', '.gif']
                files = os.listdir(product_dir)

                # 按文件名排序（假设为 1.webp, 2.webp, 3.webp...）
                for filename in sorted(files):
                    if any(filename.lower().endswith(ext) for ext in image_extensions):
                        full_path = os.path.join(product_dir, filename)
                        if os.path.exists(full_path):
                            product_images.append(full_path)
            except Exception as e:
                print(f"读取商品图片失败: {e}")
        else:
            # 旧结构：只有一张图片
            product_images.append(task.product_image)

        return product_images

    def apply_default_image_selection(self, default_image_index, overflow_handling="random"):
        """应用默认主图选择到所有任务"""
        updated_count = 0
        overflow_count = 0

        for task in self.tasks:
            product_images = self.get_all_product_images(task)
            if len(product_images) >= default_image_index:
                # 选择用户指定的默认主图
                task.product_image = product_images[default_image_index - 1]
                updated_count += 1
            elif len(product_images) > 0:
                # 图片数量不足，根据处理方式处理
                if overflow_handling == "random":
                    # 随机选择一张
                    selected_image = random.choice(product_images)
                else:  # "last"
                    # 选择最后一张
                    selected_image = product_images[-1]

                task.product_image = selected_image
                overflow_count += 1

        # 输出处理结果
        if updated_count > 0:
            print(f"✅ 已为 {updated_count} 个任务设置第 {default_image_index} 张图片为主图")

        if overflow_count > 0:
            if overflow_handling == "random":
                print(f"🎲 已为 {overflow_count} 个图片不足的任务随机选择主图")
            else:
                print(f"📌 已为 {overflow_count} 个图片不足的任务选择最后一张作为主图")

        if updated_count > 0 or overflow_count > 0:
            # 刷新显示
            self.refresh_current_page()
            total_processed = updated_count + overflow_count
            print(f"📊 总共处理了 {total_processed} 个任务")


class ProductImagesDialog(QDialog):
    """商品图片选择对话框（优化版：点击即选）"""
    
    # 定义信号：当用户选择图片时发出
    image_selected = pyqtSignal(str)  # 发送选中的图片路径
    
    def __init__(self, task, product_images, parent=None):
        super().__init__(parent)
        self.task = task
        self.product_images = product_images
        self.selected_image = task.product_image  # 默认选中当前主图
        self.init_ui()
    
    def init_ui(self):
        self.setWindowTitle(f"商品图片 - 任务 {self.task.id}")
        self.setMinimumSize(900, 600)
        
        layout = QVBoxLayout(self)
        layout.setSpacing(15)
        layout.setContentsMargins(20, 20, 20, 20)
        
        # 标题
        title_label = QLabel(f"🖼️ 商品图片列表（共 {len(self.product_images)} 张）")
        title_label.setStyleSheet("""
            font-size: 16px;
            font-weight: bold;
            color: #333;
            padding: 10px;
            background-color: #f8f9fa;
            border-radius: 6px;
        """)
        layout.addWidget(title_label)
        
        # 提示文字
        hint_label = QLabel("👆 点击图片立即切换为主图，当前主图有蓝色边框")
        hint_label.setStyleSheet("""
            font-size: 13px;
            color: #007bff;
            padding: 8px;
            background-color: #e3f2fd;
            border-left: 3px solid #007bff;
            border-radius: 4px;
        """)
        layout.addWidget(hint_label)
        
        # 创建滚动区域
        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_area.setStyleSheet("""
            QScrollArea {
                border: 1px solid #dee2e6;
                border-radius: 8px;
                background-color: white;
            }
        """)
        
        # 创建图片网格容器
        images_widget = QWidget()
        images_layout = QGridLayout(images_widget)
        images_layout.setSpacing(15)
        images_layout.setContentsMargins(15, 15, 15, 15)
        
        # 显示所有图片（每行4张）
        for i, image_path in enumerate(self.product_images):
            row = i // 4
            col = i % 4
            
            image_item = self.create_image_item(image_path, i + 1)
            images_layout.addWidget(image_item, row, col)
        
        scroll_area.setWidget(images_widget)
        layout.addWidget(scroll_area)
        
        # 添加关闭按钮
        button_layout = QHBoxLayout()
        button_layout.setSpacing(10)
        
        close_btn = QPushButton("关闭")
        close_btn.setStyleSheet("""
            QPushButton {
                background-color: #6c757d;
                color: white;
                border: none;
                padding: 10px 30px;
                border-radius: 5px;
                font-size: 14px;
                font-weight: bold;
                min-width: 100px;
            }
            QPushButton:hover {
                background-color: #5a6268;
            }
        """)
        close_btn.clicked.connect(self.close)
        
        button_layout.addStretch()
        button_layout.addWidget(close_btn)
        
        layout.addLayout(button_layout)
    
    def create_image_item(self, image_path, index):
        """创建单个图片项（优化版）"""
        widget = QWidget()
        widget.setMinimumSize(200, 240)
        
        # 判断是否为当前选中的主图
        is_selected = (image_path == self.selected_image)
        
        if is_selected:
            widget.setStyleSheet("""
                QWidget {
                    border: 3px solid #007bff;
                    border-radius: 8px;
                    background-color: #e3f2fd;
                    padding: 5px;
                }
                QWidget:hover {
                    border-color: #0056b3;
                    background-color: #d0e9ff;
                }
            """)
        else:
            widget.setStyleSheet("""
                QWidget {
                    border: 2px solid #dee2e6;
                    border-radius: 8px;
                    background-color: white;
                    padding: 5px;
                }
                QWidget:hover {
                    border-color: #007bff;
                    background-color: #f8f9fa;
                }
            """)
        
        widget.setCursor(Qt.PointingHandCursor)
        widget.mousePressEvent = lambda event: self.select_image(image_path)
        
        layout = QVBoxLayout(widget)
        layout.setSpacing(8)
        layout.setContentsMargins(8, 8, 8, 8)
        
        # 图片显示
        image_label = QLabel()
        pixmap = QPixmap(image_path)
        scaled_pixmap = pixmap.scaled(180, 160, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        image_label.setPixmap(scaled_pixmap)
        image_label.setAlignment(Qt.AlignCenter)
        image_label.setStyleSheet("""
            QLabel {
                background-color: #f8f9fa;
                border-radius: 4px;
                padding: 3px;
            }
        """)
        layout.addWidget(image_label)
        
        # 图片信息
        info_layout = QHBoxLayout()
        
        # 序号
        index_label = QLabel(f"图片 {index}")
        index_label.setStyleSheet("""
            font-size: 12px;
            font-weight: bold;
            color: #495057;
        """)
        info_layout.addWidget(index_label)
        
        info_layout.addStretch()
        
        # 如果是当前主图，显示标签
        if is_selected:
            status_label = QLabel("✅ 当前主图")
            status_label.setStyleSheet("""
                font-size: 11px;
                font-weight: bold;
                color: #007bff;
                background-color: white;
                padding: 2px 6px;
                border-radius: 3px;
            """)
            info_layout.addWidget(status_label)
        
        layout.addLayout(info_layout)
        
        return widget
    
    def select_image(self, image_path):
        """选择图片为主图（点击即选，立即生效）"""
        self.selected_image = image_path
        print(f"选择主图: {image_path}")
        
        # 发出信号通知父窗口
        self.image_selected.emit(image_path)
        
        # 立即关闭对话框
        self.accept()
    
    def get_selected_image(self):
        """获取选中的图片"""
        return self.selected_image


class ImportCompleteDialog(QDialog):
    """导入完成对话框，包含默认主图选择功能"""

    def __init__(self, successful_tasks, failed_tasks, items_per_page, tasks, parent=None):
        super().__init__(parent)
        self.successful_tasks = successful_tasks
        self.failed_tasks = failed_tasks
        self.items_per_page = items_per_page
        self.tasks = tasks
        self.selected_default_image = 1  # 默认选择第1张主图
        self.overflow_handling = "random"  # 默认随机选择
        self.init_ui()

    def init_ui(self):
        self.setWindowTitle("导入完成")
        self.setMinimumSize(500, 450)
        self.setModal(True)

        layout = QVBoxLayout(self)
        layout.setSpacing(20)
        layout.setContentsMargins(30, 30, 30, 30)

        # 简单标题
        title_label = QLabel("🎉 导入完成")
        title_label.setStyleSheet("""
            font-size: 20px;
            font-weight: bold;
            color: #28a745;
            margin-bottom: 10px;
        """)
        title_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(title_label)

        # 简单统计
        stats_label = QLabel(f"成功导入 {self.successful_tasks} 个任务")
        stats_label.setStyleSheet("""
            font-size: 14px;
            color: #6c757d;
            margin-bottom: 20px;
        """)
        stats_label.setAlignment(Qt.AlignCenter)
        layout.addWidget(stats_label)

        # 计算最大主图数量
        max_images = self.calculate_max_images()

        # 默认主图选择区域
        if max_images > 1:
            selection_widget = QWidget()
            selection_widget.setStyleSheet("""
                QWidget {
                    background-color: #e3f2fd;
                    border-radius: 8px;
                    padding: 15px;
                    border: 1px solid #2196f3;
                }
            """)
            selection_layout = QVBoxLayout(selection_widget)

            selection_title = QLabel("🖼️ 设置默认主图")
            selection_title.setStyleSheet("""
                font-size: 16px;
                font-weight: bold;
                color: #1976d2;
                margin-bottom: 10px;
            """)
            selection_layout.addWidget(selection_title)

            # 主图选择单选框
            max_selection = min(9, max_images)
            self.image_radio_group = []

            for i in range(1, max_selection + 1):
                radio_layout = QHBoxLayout()

                radio = QRadioButton(f"第 {i} 张")
                radio.setStyleSheet("""
                    QRadioButton {
                        font-size: 14px;
                        color: #424242;
                        padding: 5px;
                        spacing: 8px;
                    }
                    QRadioButton::indicator {
                        width: 18px;
                        height: 18px;
                        border-radius: 9px;
                        border: 2px solid #2196f3;
                        background-color: white;
                    }
                    QRadioButton::indicator:checked {
                        background-color: #2196f3;
                        border: 2px solid #2196f3;
                    }
                """)
                radio.toggled.connect(lambda checked, idx=i: self.on_radio_toggled(idx, checked))

                # 默认选中第1张
                if i == 1:
                    radio.setChecked(True)

                self.image_radio_group.append(radio)
                radio_layout.addWidget(radio)
                radio_layout.addStretch()
                selection_layout.addLayout(radio_layout)

            # 处理方式选择区域
            overflow_widget = QWidget()
            overflow_widget.setStyleSheet("""
                QWidget {
                    background-color: #fff3e0;
                    border-radius: 8px;
                    padding: 15px;
                    border: 1px solid #ff9800;
                    margin-top: 10px;
                }
            """)
            overflow_layout = QVBoxLayout(overflow_widget)

            overflow_title = QLabel("⚙️ 超出处理方式")
            overflow_title.setStyleSheet("""
                font-size: 14px;
                font-weight: bold;
                color: #f57c00;
                margin-bottom: 8px;
            """)
            overflow_layout.addWidget(overflow_title)

            overflow_hint = QLabel("当选择的图片数超过任务实际图片数量时：")
            overflow_hint.setStyleSheet("""
                font-size: 12px;
                color: #424242;
                margin-bottom: 10px;
            """)
            overflow_layout.addWidget(overflow_hint)

            # 处理方式选择
            handling_layout = QHBoxLayout()

            # 随机选择单选按钮
            self.random_radio = QRadioButton("随机选择")
            self.random_radio.setChecked(True)
            self.random_radio.setStyleSheet("""
                QRadioButton {
                    font-size: 13px;
                    color: #424242;
                    padding: 5px;
                }
                QRadioButton::indicator {
                    width: 16px;
                    height: 16px;
                    border-radius: 8px;
                    border: 2px solid #ff9800;
                    background-color: white;
                }
                QRadioButton::indicator:checked {
                    background-color: #ff9800;
                    border: 2px solid #ff9800;
                }
            """)
            self.random_radio.toggled.connect(lambda checked: self.update_handling("random") if checked else None)
            handling_layout.addWidget(self.random_radio)

            # 选择最后一张单选按钮
            self.last_radio = QRadioButton("选择最后一张")
            self.last_radio.setStyleSheet("""
                QRadioButton {
                    font-size: 13px;
                    color: #424242;
                    padding: 5px;
                }
                QRadioButton::indicator {
                    width: 16px;
                    height: 16px;
                    border-radius: 8px;
                    border: 2px solid #ff9800;
                    background-color: white;
                }
                QRadioButton::indicator:checked {
                    background-color: #ff9800;
                    border: 2px solid #ff9800;
                }
            """)
            self.last_radio.toggled.connect(lambda checked: self.update_handling("last") if checked else None)
            handling_layout.addWidget(self.last_radio)

            handling_layout.addStretch()
            overflow_layout.addLayout(handling_layout)

            selection_layout.addWidget(overflow_widget)
            layout.addWidget(selection_widget)

        # 按钮区域
        button_layout = QHBoxLayout()
        button_layout.setSpacing(15)

        # 跳过按钮
        skip_btn = QPushButton("跳过设置")
        skip_btn.setStyleSheet("""
            QPushButton {
                background-color: #6c757d;
                color: white;
                border: none;
                padding: 12px 30px;
                border-radius: 6px;
                font-size: 14px;
                font-weight: bold;
                min-width: 100px;
            }
            QPushButton:hover {
                background-color: #5a6268;
            }
        """)
        skip_btn.clicked.connect(self.reject)
        button_layout.addWidget(skip_btn)

        button_layout.addStretch()

        # 确认按钮
        confirm_btn = QPushButton("确认设置")
        confirm_btn.setStyleSheet("""
            QPushButton {
                background-color: #007bff;
                color: white;
                border: none;
                padding: 12px 30px;
                border-radius: 6px;
                font-size: 14px;
                font-weight: bold;
                min-width: 100px;
            }
            QPushButton:hover {
                background-color: #0056b3;
            }
        """)
        confirm_btn.clicked.connect(self.accept)
        button_layout.addWidget(confirm_btn)

        layout.addLayout(button_layout)

    def calculate_max_images(self):
        """计算所有任务中的最大图片数量"""
        max_images = 1
        for task in self.tasks:
            product_images = []
            if task.product_image and os.path.exists(task.product_image):
                product_dir = os.path.dirname(task.product_image)
                if os.path.basename(product_dir).isdigit():  # 商品ID文件夹
                    try:
                        image_extensions = ['.webp', '.png', '.jpg', '.jpeg', '.bmp', '.gif']
                        files = os.listdir(product_dir)
                        for filename in sorted(files):
                            if any(filename.lower().endswith(ext) for ext in image_extensions):
                                full_path = os.path.join(product_dir, filename)
                                if os.path.exists(full_path):
                                    product_images.append(full_path)
                    except Exception:
                        pass
                else:
                    product_images = [task.product_image]

            max_images = max(max_images, len(product_images))

        return max_images

    def on_radio_toggled(self, index, checked):
        """当单选框选择改变时更新显示"""
        if checked:
            self.selected_default_image = index

    def update_handling(self, handling_type):
        """更新处理方式选择"""
        self.overflow_handling = handling_type

    def get_selected_default_image(self):
        """获取用户选择的默认主图索引"""
        return self.selected_default_image

    def get_overflow_handling(self):
        """获取超出处理方式"""
        return self.overflow_handling