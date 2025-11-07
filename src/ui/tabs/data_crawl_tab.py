#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据爬取标签页
"""

import os
from datetime import datetime
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel,
                             QLineEdit, QPushButton, QTextEdit, QSpinBox,
                             QFileDialog, QMessageBox, QProgressBar, QFrame,
                             QComboBox, QButtonGroup, QRadioButton, QGridLayout,
                             QScrollArea)
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtGui import QFont

from services.data_crawler import DataCrawlerService
from models.database import config_manager


class DataCrawlWorker(QThread):
    """数据爬取工作线程"""
    progress_update = pyqtSignal(str)
    finished = pyqtSignal(list)
    error = pyqtSignal(str)

    def __init__(self, cookies, count, download_folder, category_id=0, region="US"):
        super().__init__()
        self.cookies = cookies
        self.count = count
        self.download_folder = download_folder
        self.category_id = category_id
        self.region = region

    def run(self):
        try:
            print("\n" + "=" * 60)
            print("DataCrawlWorker.run() 开始执行")
            print("线程参数:")
            print("- cookies: {}".format("已提供" if self.cookies else "未提供"))
            print("- count: {}".format(self.count))
            print("- download_folder: {}".format(self.download_folder))
            print("- category_id: {}".format(self.category_id))
            print("- region: {}".format(self.region))

            self.progress_update.emit(f"开始获取排名数据... (分类ID: {self.category_id}, 地区: {self.region})")

            print("\n创建DataCrawlerService实例...")
            # 调用数据爬取服务获取数据
            crawler = DataCrawlerService()
            print("DataCrawlerService实例创建成功")

            print("\n调用get_all_ranking_data方法...")
            data = crawler.get_all_ranking_data(
                cookies=self.cookies,
                max_count=self.count,
                category_id=self.category_id,
                region=self.region
            )

            print("\nget_all_ranking_data调用完成")
            print("返回数据类型: {}".format(type(data)))
            print("返回数据长度: {}".format(len(data) if data else 0))

            if data and len(data) > 0:
                print("数据不为空，开始处理...")
                self.progress_update.emit(f"成功获取到 {len(data)} 个商品数据")

                # 获取分类名称（从第一个商品）
                category_name = "未知类目"
                if data and len(data) > 0:
                    category_name = data[0].get('category', '未知类目')

                # 创建按日期-分类-地区格式的文件夹
                self.progress_update.emit("创建下载目录...")
                actual_download_dir = crawler.create_download_directory(
                    region=self.region,
                    category_name=category_name,
                    base_path=self.download_folder
                )
                self.progress_update.emit(f"创建目录: {actual_download_dir}")

                # 保存JSON文件
                self.progress_update.emit("保存商品数据...")
                success_count = 0
                for item in data:
                    if crawler.save_item_json(item, actual_download_dir):
                        success_count += 1

                self.progress_update.emit(f"保存了 {success_count} 个商品的JSON数据")

                # 下载图片（多线程，20个线程）
                self.progress_update.emit("开始下载商品图片（20个线程）...")
                crawler.download_all_images(data, actual_download_dir)

                # 创建汇总信息
                summary_data = {
                    'total_count': len(data),
                    'region': self.region,
                    'category_id': self.category_id,
                    'category_name': category_name,
                    'crawl_date': datetime.now().isoformat(),
                    'download_path': actual_download_dir
                }

                summary_file = os.path.join(actual_download_dir, "summary.json")
                with open(summary_file, 'w', encoding='utf-8') as f:
                    import json
                    json.dump(summary_data, f, ensure_ascii=False, indent=2)

                print("所有任务完成")
                self.progress_update.emit("所有任务完成！")
                self.progress_update.emit(f"数据已保存到: {actual_download_dir}")
                self.finished.emit(data)
            else:
                print("数据为空或长度为0")
                self.progress_update.emit("数据爬取失败：未获取到任何数据")
                self.progress_update.emit("请检查网络连接、cookies配置或API访问权限")
                self.finished.emit([])

            print("DataCrawlWorker.run() 执行完成")
            print("=" * 60)

        except Exception as e:
            print("\nERROR: DataCrawlWorker.run() 发生异常")
            print("异常类型: {}".format(type(e).__name__))
            print("异常信息: {}".format(str(e)))
            import traceback
            print("异常堆栈:")
            traceback.print_exc()
            print("=" * 60)
            self.error.emit(f"获取数据时发生错误: {str(e)}")


class DataCrawlTab(QWidget):
    """数据爬取标签页"""

    # 商品分类映射
    CATEGORIES = [
        ("全部", 0),
        ("母婴用品", 1),
        ("美妆个护", 2),
        ("图书&杂志&音频", 3),
        ("电脑办公", 5),
        ("时尚配件", 6),
        ("食品饮料", 7),
        ("家具", 8),
        ("保健", 9),
        ("收藏品", 10),
        ("家装建材", 11),
        ("居家日用", 12),
        ("家电", 13),
        ("珠宝与衍生品", 14),
        ("儿童时尚", 15),
        ("厨房用品", 16),
        ("箱包", 17),
        ("男装与男士内衣", 18),
        ("穆斯林时尚", 19),
        ("宠物用品", 20),
        ("手机与数码", 21),
        ("鞋靴", 22),
        ("运动与户外", 23),
        ("家纺布艺", 24),
        ("五金工具", 25),
        ("玩具和爱好", 26),
        ("汽车与摩托车", 27),
        ("女装与女士内衣", 28),
        ("虚拟商品", 29),
        ("二手", 31)
    ]

    # 国家地区映射
    REGIONS = [
        ("美国", "US"),
        ("印度尼西亚", "ID"),
        ("泰国", "TH"),
        ("马来西亚", "MY"),
        ("越南", "VN"),
        ("英国", "GB"),
        ("菲律宾", "PH"),
        ("新加坡", "SG"),
        ("西班牙", "ES"),
        ("墨西哥", "MX"),
        ("意大利", "IT"),
        ("日本", "JP"),
        ("巴西", "BR"),
        ("德国", "DE"),
        ("法国", "FR")
    ]

    def __init__(self):
        super().__init__()
        self.worker = None
        # 从数据库加载上次的选择，如果没有则使用默认值
        self.selected_category_id = config_manager.get_setting('crawl.last_category_id', 0)
        self.selected_region = config_manager.get_setting('crawl.last_region', "US")
        self.init_ui()

    def init_ui(self):
        layout = QVBoxLayout()

        # 状态信息区域
        status_frame = QFrame()
        status_frame.setFrameStyle(QFrame.Box)
        status_frame.setStyleSheet("""
            QFrame {
                background-color: #f8f9fa;
                border: 1px solid #dee2e6;
                border-radius: 8px;
                padding: 15px;
                margin: 10px 0;
            }
        """)
        # 使用水平布局创建两列
        status_layout = QHBoxLayout(status_frame)

        # 左列：Cookie状态
        cookie_container = QWidget()
        cookie_layout = QVBoxLayout(cookie_container)
        cookie_layout.setContentsMargins(0, 0, 10, 0)

        # Cookie状态行
        cookie_status_layout = QHBoxLayout()
        cookie_label = QLabel("Cookie:")
        cookie_label.setFont(QFont("Arial", 11, QFont.Bold))
        cookie_label.setStyleSheet("color: #495057;")

        self.cookie_status_label = QLabel()
        self.update_cookie_status()

        cookie_status_layout.addWidget(cookie_label)
        cookie_status_layout.addWidget(self.cookie_status_label)
        cookie_status_layout.addStretch()

        cookie_layout.addLayout(cookie_status_layout)

        # Cookie管理按钮
        self.manage_cookie_btn = QPushButton("管理")
        self.manage_cookie_btn.setStyleSheet("""
            QPushButton {
                background-color: #6c757d;
                color: white;
                border: none;
                padding: 4px 8px;
                border-radius: 3px;
                font-size: 10px;
                max-width: 60px;
            }
            QPushButton:hover {
                background-color: #5a6268;
            }
        """)
        self.manage_cookie_btn.clicked.connect(self.manage_cookies)
        cookie_layout.addWidget(self.manage_cookie_btn)

        # 右列：下载路径状态
        path_container = QWidget()
        path_layout = QVBoxLayout(path_container)
        path_layout.setContentsMargins(10, 0, 0, 0)

        # 路径状态行
        path_status_layout = QHBoxLayout()
        path_label = QLabel("路径:")
        path_label.setFont(QFont("Arial", 11, QFont.Bold))
        path_label.setStyleSheet("color: #495057;")

        self.path_status_label = QLabel()
        self.update_path_status()

        path_status_layout.addWidget(path_label)
        path_status_layout.addWidget(self.path_status_label)
        path_status_layout.addStretch()

        path_layout.addLayout(path_status_layout)

        # 路径修改按钮
        self.change_path_btn = QPushButton("修改")
        self.change_path_btn.setStyleSheet("""
            QPushButton {
                background-color: #6c757d;
                color: white;
                border: none;
                padding: 4px 8px;
                border-radius: 3px;
                font-size: 10px;
                max-width: 60px;
            }
            QPushButton:hover {
                background-color: #5a6268;
            }
        """)
        self.change_path_btn.clicked.connect(self.change_download_path)
        path_layout.addWidget(self.change_path_btn)

        # 将两个容器添加到主状态布局
        status_layout.addWidget(cookie_container)
        status_layout.addWidget(path_container)

        layout.addWidget(status_frame)

        # 商品分类和国家地区选择区域（两列布局）
        self.create_selection_areas(layout)

        # 控制区域（数量选择和开始按钮在同一行）
        control_frame = QFrame()
        control_frame.setFrameStyle(QFrame.Box)
        control_frame.setStyleSheet("""
            QFrame {
                background-color: #f8f9fa;
                border: 1px solid #dee2e6;
                border-radius: 6px;
                padding: 6px;
                margin: 3px 0;
            }
        """)
        control_layout = QHBoxLayout(control_frame)
        control_layout.setContentsMargins(8, 4, 8, 4)

        # 爬取数量（紧凑显示）
        count_label = QLabel("数量:")
        count_label.setFont(QFont("Arial", 10, QFont.Bold))
        count_label.setStyleSheet("color: #495057;")

        self.count_input = QSpinBox()
        self.count_input.setMinimum(1)
        self.count_input.setMaximum(1000)
        self.count_input.setValue(100)
        self.count_input.setSuffix(" 个")
        self.count_input.setStyleSheet("""
            QSpinBox {
                padding: 4px;
                border: 1px solid #ddd;
                border-radius: 3px;
                font-size: 12px;
                min-width: 70px;
            }
        """)

        # 开始爬取按钮（紧凑设计）
        self.crawl_btn = QPushButton("开始爬取")
        self.crawl_btn.setMinimumHeight(32)
        self.crawl_btn.setStyleSheet("""
            QPushButton {
                background-color: #4285f4;
                color: white;
                border: none;
                border-radius: 4px;
                font-size: 13px;
                font-weight: bold;
                padding: 4px 16px;
            }
            QPushButton:hover {
                background-color: #3367d6;
            }
            QPushButton:pressed {
                background-color: #2a56c6;
            }
            QPushButton:disabled {
                background-color: #cccccc;
                color: #666666;
            }
        """)
        self.crawl_btn.clicked.connect(self.start_crawling)

        # 添加控件到水平布局
        control_layout.addWidget(count_label)
        control_layout.addWidget(self.count_input)
        control_layout.addStretch()
        control_layout.addWidget(self.crawl_btn)

        layout.addWidget(control_frame)

        # 进度条
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        layout.addWidget(self.progress_bar)

        # 结果显示区域
        result_label = QLabel("爬取结果")
        result_label.setFont(QFont("Arial", 12, QFont.Bold))
        layout.addWidget(result_label)

        self.result_text = QTextEdit()
        self.result_text.setReadOnly(True)
        self.result_text.setMaximumHeight(200)
        layout.addWidget(self.result_text)

        # 清除按钮
        clear_btn = QPushButton("清除结果")
        clear_btn.clicked.connect(self.clear_results)
        layout.addWidget(clear_btn)

        self.setLayout(layout)

        # 从配置加载默认路径
        self.load_default_settings()


    def create_selection_areas(self, parent_layout):
        """创建商品分类和国家地区选择区域（紧凑单选框布局）"""
        selection_frame = QFrame()
        selection_frame.setFrameStyle(QFrame.Box)
        selection_frame.setStyleSheet("""
            QFrame {
                background-color: #f8f9fa;
                border: 1px solid #dee2e6;
                border-radius: 6px;
                padding: 8px;
                margin: 3px 0;
            }
        """)

        # 主布局：垂直排列以进一步压缩
        main_layout = QVBoxLayout(selection_frame)
        main_layout.setContentsMargins(8, 6, 8, 6)
        main_layout.setSpacing(8)

        # 分类选择区域（紧凑单选框）
        self.create_category_radio_section(main_layout)

        # 地区选择区域（紧凑单选框）
        self.create_region_radio_section(main_layout)

        parent_layout.addWidget(selection_frame)

    def create_category_radio_section(self, parent_layout):
        """创建商品分类单选框区域"""
        # 标题和当前选择在同一行
        title_layout = QHBoxLayout()
        title_layout.setContentsMargins(0, 0, 0, 0)

        category_title = QLabel("分类:")
        category_title.setFont(QFont("Arial", 12, QFont.Bold))
        category_title.setStyleSheet("color: #495057;")

        # 当前选中的显示
        current_category_name = "全部"
        for cat_name, cat_id in self.CATEGORIES:
            if cat_id == self.selected_category_id:
                current_category_name = cat_name
                break

        self.selected_category_label = QLabel("{}".format(current_category_name))
        self.selected_category_label.setStyleSheet("""
            QLabel {
                color: #007bff;
                font-size: 12px;
                font-weight: bold;
                background-color: #e7f3ff;
                border-radius: 3px;
                padding: 3px 8px;
            }
        """)

        title_layout.addWidget(category_title)
        title_layout.addWidget(self.selected_category_label)
        title_layout.addStretch()

        parent_layout.addLayout(title_layout)

        # 单选框网格布局（每行6个）
        category_grid = QGridLayout()
        category_grid.setContentsMargins(0, 5, 0, 5)
        category_grid.setSpacing(5)

        self.category_button_group = QButtonGroup()

        # 显示所有分类，使用更多行
        for i, (category_name, category_id) in enumerate(self.CATEGORIES):
            radio_btn = QRadioButton(category_name)
            radio_btn.setStyleSheet("""
                QRadioButton {
                    font-size: 12px;
                    padding: 3px;
                }
                QRadioButton::indicator {
                    width: 14px;
                    height: 14px;
                }
            """)

            if category_id == self.selected_category_id:
                radio_btn.setChecked(True)

            radio_btn.toggled.connect(lambda checked, cid=category_id, cname=category_name:
                                    self.on_category_radio_changed(checked, cid, cname))

            self.category_button_group.addButton(radio_btn, category_id)
            category_grid.addWidget(radio_btn, i // 6, i % 6)

        parent_layout.addLayout(category_grid)

    def create_region_radio_section(self, parent_layout):
        """创建国家地区单选框区域"""
        # 标题和当前选择在同一行
        title_layout = QHBoxLayout()
        title_layout.setContentsMargins(0, 0, 0, 0)

        region_title = QLabel("地区:")
        region_title.setFont(QFont("Arial", 12, QFont.Bold))
        region_title.setStyleSheet("color: #495057;")

        # 当前选中的显示
        current_region_name = "美国"
        for reg_name, reg_code in self.REGIONS:
            if reg_code == self.selected_region:
                current_region_name = reg_name
                break

        self.selected_region_label = QLabel("{}".format(current_region_name))
        self.selected_region_label.setStyleSheet("""
            QLabel {
                color: #28a745;
                font-size: 12px;
                font-weight: bold;
                background-color: #e8f5e8;
                border-radius: 3px;
                padding: 3px 8px;
            }
        """)

        title_layout.addWidget(region_title)
        title_layout.addWidget(self.selected_region_label)
        title_layout.addStretch()

        parent_layout.addLayout(title_layout)

        # 单选框网格布局（每行5个）
        region_grid = QGridLayout()
        region_grid.setContentsMargins(0, 5, 0, 5)
        region_grid.setSpacing(5)

        self.region_button_group = QButtonGroup()

        # 显示所有地区
        for i, (region_name, region_code) in enumerate(self.REGIONS):
            radio_btn = QRadioButton(region_name)
            radio_btn.setStyleSheet("""
                QRadioButton {
                    font-size: 12px;
                    padding: 3px;
                }
                QRadioButton::indicator {
                    width: 14px;
                    height: 14px;
                }
            """)

            if region_code == self.selected_region:
                radio_btn.setChecked(True)

            radio_btn.toggled.connect(lambda checked, rcode=region_code, rname=region_name:
                                    self.on_region_radio_changed(checked, rcode, rname))

            self.region_button_group.addButton(radio_btn)
            region_grid.addWidget(radio_btn, i // 5, i % 5)

        parent_layout.addLayout(region_grid)

    def on_category_radio_changed(self, checked, category_id, category_name):
        """分类单选框变化事件"""
        if checked:
            self.selected_category_id = category_id

            # 更新显示标签
            self.selected_category_label.setText("{}".format(category_name))

            # 保存到数据库
            config_manager.set_setting('crawl.last_category_id', category_id)

            # 在结果区域显示选择信息
            self.add_result("已选择分类: {} (ID: {})".format(category_name, category_id))


    def on_region_radio_changed(self, checked, region_code, region_name):
        """地区单选框变化事件"""
        if checked:
            self.selected_region = region_code

            # 更新显示标签
            self.selected_region_label.setText("{}".format(region_name))

            # 保存到数据库
            config_manager.set_setting('crawl.last_region', region_code)

            # 在结果区域显示选择信息
            self.add_result("已选择地区: {} ({})".format(region_name, region_code))

    def load_default_settings(self):
        """加载默认设置"""
        # 初始化状态显示
        self.update_cookie_status()
        self.update_path_status()

    def update_cookie_status(self):
        """更新Cookie状态显示"""
        # 这里可以检查实际的Cookie状态
        # 暂时使用简单的逻辑
        try:
            # 检查是否有默认Cookie或配置的Cookie
            if hasattr(self, 'default_cookies') or config_manager.get_setting('cookies'):
                self.cookie_status_label.setText("✅ 已配置")
                self.cookie_status_label.setStyleSheet("""
                    QLabel {
                        color: #28a745;
                        font-weight: bold;
                        background-color: #d4edda;
                        border: 1px solid #c3e6cb;
                        border-radius: 4px;
                        padding: 4px 8px;
                    }
                """)
            else:
                self.cookie_status_label.setText("❌ 未配置")
                self.cookie_status_label.setStyleSheet("""
                    QLabel {
                        color: #dc3545;
                        font-weight: bold;
                        background-color: #f8d7da;
                        border: 1px solid #f5c6cb;
                        border-radius: 4px;
                        padding: 4px 8px;
                    }
                """)
        except:
            self.cookie_status_label.setText("⚠️ 检查失败")
            self.cookie_status_label.setStyleSheet("""
                QLabel {
                    color: #ffc107;
                    font-weight: bold;
                    background-color: #fff3cd;
                    border: 1px solid #ffeaa7;
                    border-radius: 4px;
                    padding: 4px 8px;
                }
            """)

    def update_path_status(self):
        """更新路径状态显示"""
        try:
            download_folder = config_manager.get_setting('paths.download_folder')
            if not download_folder:
                download_folder = os.path.expanduser("~/Downloads")  # 默认路径

            if os.path.exists(download_folder):
                # 显示路径，如果太长则截断
                if len(download_folder) > 50:
                    display_path = "..." + download_folder[-47:]
                else:
                    display_path = download_folder

                self.path_status_label.setText(f"✅ {display_path}")
                self.path_status_label.setStyleSheet("""
                    QLabel {
                        color: #28a745;
                        font-weight: bold;
                        background-color: #d4edda;
                        border: 1px solid #c3e6cb;
                        border-radius: 4px;
                        padding: 4px 8px;
                    }
                """)
                self.current_download_path = download_folder
            else:
                self.path_status_label.setText("❌ 路径不存在")
                self.path_status_label.setStyleSheet("""
                    QLabel {
                        color: #dc3545;
                        font-weight: bold;
                        background-color: #f8d7da;
                        border: 1px solid #f5c6cb;
                        border-radius: 4px;
                        padding: 4px 8px;
                    }
                """)
                self.current_download_path = None
        except:
            self.path_status_label.setText("⚠️ 检查失败")
            self.path_status_label.setStyleSheet("""
                QLabel {
                    color: #ffc107;
                    font-weight: bold;
                    background-color: #fff3cd;
                    border: 1px solid #ffeaa7;
                    border-radius: 4px;
                    padding: 4px 8px;
                }
            """)
            self.current_download_path = None

    def manage_cookies(self):
        """管理Cookie"""
        from PyQt5.QtWidgets import QDialog, QVBoxLayout, QTextEdit, QPushButton, QHBoxLayout

        dialog = QDialog(self)
        dialog.setWindowTitle("管理 Cookie")
        dialog.setFixedSize(600, 400)

        layout = QVBoxLayout(dialog)

        # 说明文字
        info_label = QLabel("请输入网站的 Cookie 信息：")
        info_label.setStyleSheet("font-weight: bold; margin-bottom: 10px;")
        layout.addWidget(info_label)

        # Cookie输入框
        cookie_edit = QTextEdit()
        cookie_edit.setPlaceholderText("请粘贴完整的 Cookie 字符串...")
        cookie_edit.setText(config_manager.get_setting('cookies', ''))
        layout.addWidget(cookie_edit)

        # 按钮区域
        button_layout = QHBoxLayout()

        save_btn = QPushButton("保存")
        save_btn.clicked.connect(lambda: self.save_cookies(cookie_edit.toPlainText(), dialog))

        cancel_btn = QPushButton("取消")
        cancel_btn.clicked.connect(dialog.reject)

        button_layout.addStretch()
        button_layout.addWidget(save_btn)
        button_layout.addWidget(cancel_btn)

        layout.addLayout(button_layout)

        dialog.exec_()

    def save_cookies(self, cookies, dialog):
        """保存Cookie"""
        try:
            config_manager.set_setting('cookies', cookies)
            self.update_cookie_status()
            dialog.accept()
            QMessageBox.information(self, "成功", "Cookie 已保存！")
        except Exception as e:
            QMessageBox.critical(self, "错误", f"保存Cookie失败：{str(e)}")

    def change_download_path(self):
        """修改下载路径"""
        current_path = getattr(self, 'current_download_path', os.path.expanduser("~/Downloads"))

        folder = QFileDialog.getExistingDirectory(
            self,
            "选择下载文件夹",
            current_path
        )

        if folder:
            try:
                config_manager.set_path('download_folder', folder)
                self.update_path_status()
                self.add_result(f"已修改下载路径: {folder}")
                QMessageBox.information(self, "成功", f"下载路径已修改为：\n{folder}")
            except Exception as e:
                QMessageBox.critical(self, "错误", f"修改路径失败：{str(e)}")

    def start_crawling(self):
        """开始爬取"""
        print("\n" + "=" * 60)
        print("DataCrawlTab.start_crawling() 开始执行")

        if not hasattr(self, 'current_download_path') or not self.current_download_path:
            print("ERROR: 下载路径未配置")
            QMessageBox.warning(self, "警告", "请先配置下载文件夹！")
            return

        if self.worker and self.worker.isRunning():
            print("WARNING: 爬取任务已在运行中")
            QMessageBox.information(self, "提示", "爬取正在进行中，请稍候...")
            return

        print("开始收集爬取参数...")

        # 获取参数
        cookies = config_manager.get_setting('cookies', '')
        count = self.count_input.value()
        download_folder = self.current_download_path
        category_id = self.selected_category_id
        region = self.selected_region

        print("参数收集完成:")
        print("- cookies: {}".format("已配置" if cookies else "未配置"))
        print("- count: {}".format(count))
        print("- download_folder: {}".format(download_folder))
        print("- category_id: {}".format(category_id))
        print("- region: {}".format(region))

        # 获取当前选中的分类名称
        current_category_name = "全部"
        for cat_name, cat_id in self.CATEGORIES:
            if cat_id == category_id:
                current_category_name = cat_name
                break

        # 获取当前选中的地区名称
        current_region_name = "美国"
        for region_name, region_code in self.REGIONS:
            if region_code == region:
                current_region_name = region_name
                break

        print("- 分类名称: {}".format(current_category_name))
        print("- 地区名称: {}".format(current_region_name))

        print("\n更新UI状态...")
        # 禁用按钮，显示进度条
        self.crawl_btn.setEnabled(False)
        self.progress_bar.setVisible(True)
        self.progress_bar.setRange(0, 0)  # 不确定进度

        print("添加结果信息到UI...")
        self.add_result("开始数据爬取...")
        self.add_result(f"使用cookies: {'是' if cookies else '否（使用默认cookies）'}")
        self.add_result(f"商品分类: {current_category_name} (ID: {category_id})")
        self.add_result(f"国家地区: {current_region_name} (Code: {region})")
        self.add_result(f"目标数量: {count} 个商品")
        self.add_result(f"下载路径: {download_folder}")

        print("\n创建DataCrawlWorker线程...")
        # 创建工作线程
        self.worker = DataCrawlWorker(cookies, count, download_folder, category_id, region)
        print("DataCrawlWorker创建成功（固定20个下载线程），开始连接信号...")

        self.worker.progress_update.connect(self.add_result)
        self.worker.finished.connect(self.on_crawl_finished)
        self.worker.error.connect(self.on_crawl_error)
        print("信号连接完成")

        print("启动DataCrawlWorker线程...")
        self.worker.start()
        print("DataCrawlWorker线程已启动")
        print("DataCrawlTab.start_crawling() 执行完成")
        print("=" * 60)

    def on_crawl_finished(self, data):
        """爬取完成"""
        print("\n" + "=" * 60)
        print("DataCrawlTab.on_crawl_finished() 被调用")
        print("数据类型: {}".format(type(data)))
        print("数据长度: {}".format(len(data) if data else 0))
        print("数据内容: {}".format(data))

        self.crawl_btn.setEnabled(True)
        self.progress_bar.setVisible(False)

        result_msg = f"数据爬取完成！共获取 {len(data)} 个商品信息"
        self.add_result(result_msg)
        print("UI更新完成: {}".format(result_msg))

        QMessageBox.information(self, "完成", f"数据爬取完成！\n共获取 {len(data)} 个商品信息")
        print("DataCrawlTab.on_crawl_finished() 执行完成")
        print("=" * 60)

    def on_crawl_error(self, error_msg):
        """爬取错误"""
        print("\n" + "=" * 60)
        print("DataCrawlTab.on_crawl_error() 被调用")
        print("错误信息: {}".format(error_msg))

        self.crawl_btn.setEnabled(True)
        self.progress_bar.setVisible(False)

        error_result = f"错误: {error_msg}"
        self.add_result(error_result)
        print("UI更新完成: {}".format(error_result))

        QMessageBox.critical(self, "错误", f"数据爬取失败：\n{error_msg}")
        print("DataCrawlTab.on_crawl_error() 执行完成")
        print("=" * 60)

    def add_result(self, message):
        """添加结果信息"""
        timestamp = datetime.now().strftime("%H:%M:%S")
        self.result_text.append(f"[{timestamp}] {message}")

    def clear_results(self):
        """清除结果"""
        self.result_text.clear()