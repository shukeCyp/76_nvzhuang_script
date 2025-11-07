#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
动作提取标签页
"""

import os
import datetime
import json
import re
from PyQt5.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout, QLabel,
                             QTextEdit, QMessageBox)
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtGui import QDragEnterEvent, QDropEvent, QPainter, QPen

from models.database import config_manager
from workers.video_analysis_worker import VideoAnalysisWorker
from core.constants import SUPPORTED_VIDEO_FORMATS


class VideoDragDropWidget(QWidget):
    """视频拖拽控件"""
    fileDropped = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self.setAcceptDrops(True)
        self.setMinimumHeight(200)
        self.init_ui()

    def init_ui(self):
        self.setStyleSheet("""
            VideoDragDropWidget {
                border: 3px dashed #ccc;
                border-radius: 10px;
                background-color: #fafafa;
            }
            VideoDragDropWidget:hover {
                border-color: #007bff;
                background-color: #f0f8ff;
            }
        """)

    def dragEnterEvent(self, event: QDragEnterEvent):
        if event.mimeData().hasUrls():
            # 检查是否是视频文件
            urls = event.mimeData().urls()
            if urls and self.is_video_file(urls[0].toLocalFile()):
                event.acceptProposedAction()
                self.setStyleSheet("""
                    VideoDragDropWidget {
                        border: 3px dashed #28a745;
                        border-radius: 10px;
                        background-color: #f0fff0;
                    }
                """)
            else:
                event.ignore()
        else:
            event.ignore()

    def dragLeaveEvent(self, event):
        self.setStyleSheet("""
            VideoDragDropWidget {
                border: 3px dashed #ccc;
                border-radius: 10px;
                background-color: #fafafa;
            }
            VideoDragDropWidget:hover {
                border-color: #007bff;
                background-color: #f0f8ff;
            }
        """)

    def dropEvent(self, event: QDropEvent):
        urls = event.mimeData().urls()
        if urls:
            file_path = urls[0].toLocalFile()
            if self.is_video_file(file_path):
                self.fileDropped.emit(file_path)
                event.acceptProposedAction()

                # 显示成功状态
                self.setStyleSheet("""
                    VideoDragDropWidget {
                        border: 3px solid #28a745;
                        border-radius: 10px;
                        background-color: #d4edda;
                    }
                """)

                # 2秒后恢复原状
                from PyQt5.QtCore import QTimer
                QTimer.singleShot(2000, self.reset_style)
            else:
                event.ignore()

    def reset_style(self):
        self.setStyleSheet("""
            VideoDragDropWidget {
                border: 3px dashed #ccc;
                border-radius: 10px;
                background-color: #fafafa;
            }
            VideoDragDropWidget:hover {
                border-color: #007bff;
                background-color: #f0f8ff;
            }
        """)

    def is_video_file(self, file_path):
        """检查是否为视频文件"""
        return any(file_path.lower().endswith(ext) for ext in SUPPORTED_VIDEO_FORMATS)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        # 绘制提示文字
        rect = self.rect()
        painter.setPen(QPen(Qt.gray, 1))
        painter.drawText(rect, Qt.AlignCenter,
                        "🎬 拖拽视频文件到这里\n\n支持格式: MP4, AVI, MOV, MKV, FLV, WMV\n\n拖拽后将自动开始分析")


class MotionExtractionTab(QWidget):
    """动作提取标签页"""

    def __init__(self):
        super().__init__()
        self.analysis_worker = None  # 视频分析工作线程
        self.init_ui()

    def init_ui(self):
        main_layout = QVBoxLayout()

        # 顶部区域 - API状态信息
        top_layout = QHBoxLayout()
        top_layout.addStretch()  # 左侧留空

        # API状态提示区域（右上角）
        self.api_status_label = QLabel()
        self.update_api_status()

        top_layout.addWidget(self.api_status_label)

        # 拖拽区域
        self.drop_area = VideoDragDropWidget()
        self.drop_area.fileDropped.connect(self.on_video_dropped)

        # 结果显示区域
        result_layout = QVBoxLayout()

        # Final Prompt 显示区域
        prompt_label = QLabel("Final Prompt (可复制使用):")
        prompt_label.setStyleSheet("font-weight: bold; color: #007bff; margin-top: 10px;")

        self.final_prompt_text = QTextEdit()
        self.final_prompt_text.setPlaceholderText("提取的动作提示词将在这里显示，可直接复制使用...")
        self.final_prompt_text.setMaximumHeight(150)
        self.final_prompt_text.setStyleSheet("""
            QTextEdit {
                padding: 12px;
                border: 2px solid #007bff;
                border-radius: 6px;
                font-size: 14px;
                background-color: #f8f9ff;
                font-family: Arial, sans-serif;
                line-height: 1.4;
            }
            QTextEdit:focus {
                border-color: #0056b3;
                background-color: #ffffff;
            }
        """)

        # 完整分析结果显示区域
        analysis_label = QLabel("完整分析结果:")
        analysis_label.setStyleSheet("font-weight: bold; margin-top: 20px; color: #333;")

        self.result_text = QTextEdit()
        self.result_text.setPlaceholderText("完整的动作分析结果将在这里显示...")
        self.result_text.setStyleSheet("""
            QTextEdit {
                padding: 12px;
                border: 1px solid #ddd;
                border-radius: 4px;
                font-size: 13px;
                background-color: white;
                font-family: monospace;
            }
        """)

        result_layout.addWidget(prompt_label)
        result_layout.addWidget(self.final_prompt_text)
        result_layout.addWidget(analysis_label)
        result_layout.addWidget(self.result_text, 1)

        # 组装主布局
        main_layout.addLayout(top_layout)
        main_layout.addWidget(self.drop_area, 1)  # 拖拽区域占主要空间
        main_layout.addLayout(result_layout, 1)   # 结果区域占一半空间

        self.setLayout(main_layout)

    def update_api_status(self):
        """更新API状态显示"""
        api_key = config_manager.get_value('api.gemini_key', '')

        if api_key and api_key.strip():
            # 显示部分密钥信息
            masked_key = api_key[:8] + "*" * (len(api_key) - 12) + api_key[-4:] if len(api_key) > 12 else "密钥已配置"
            self.api_status_label.setText(f"🔑 API密钥: {masked_key}")
            self.api_status_label.setStyleSheet("""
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
            self.api_status_label.setText("⚠️ 未配置API密钥，请到设置页面配置")
            self.api_status_label.setStyleSheet("""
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

    def on_video_dropped(self, file_path):
        """视频拖拽处理"""
        # 从数据库获取API密钥
        api_key = config_manager.get_value('api.gemini_key', '')

        if not api_key or not api_key.strip():
            QMessageBox.warning(
                self,
                "API密钥未配置",
                "请先在设置标签页中配置Google API密钥，然后重新尝试。\n\n" +
                "配置步骤：\n" +
                "1. 点击上方的'设置'标签页\n" +
                "2. 在'API设置'区域填入Google API密钥\n" +
                "3. 点击'保存设置'按钮"
            )
            return

        if not os.path.exists(file_path):
            QMessageBox.warning(self, "警告", "视频文件不存在")
            return

        # 检查是否有正在运行的分析任务
        if self.analysis_worker and self.analysis_worker.isRunning():
            QMessageBox.information(self, "提示", "有分析任务正在进行，请等待完成")
            return

        # 显示分析开始
        self.result_text.setText(f"正在分析视频: {os.path.basename(file_path)}\n准备启动AI分析...")

        # 更新拖拽区域显示当前处理的文件
        self.drop_area.setStyleSheet("""
            VideoDragDropWidget {
                border: 3px solid #ffc107;
                border-radius: 10px;
                background-color: #fff3cd;
            }
        """)

        # 更新API状态显示
        self.update_api_status()

        # 启动工作线程进行分析
        self.start_analysis_thread(file_path, api_key)

    def start_analysis_thread(self, video_path, api_key):
        """启动分析工作线程"""
        # 创建工作线程
        self.analysis_worker = VideoAnalysisWorker(video_path, api_key)

        # 连接信号
        self.analysis_worker.progress_update.connect(self.on_analysis_progress)
        self.analysis_worker.analysis_completed.connect(self.on_analysis_completed)
        self.analysis_worker.error.connect(self.on_analysis_error)
        self.analysis_worker.finished.connect(self.on_analysis_finished)

        # 启动线程
        self.analysis_worker.start()

        self.result_text.append("\n🚀 后台分析线程已启动，界面保持响应...")

    def on_analysis_progress(self, message):
        """分析进度更新"""
        self.result_text.append(f"\n📈 {message}")

    def on_analysis_completed(self, result):
        """分析完成"""
        video_path = self.analysis_worker.video_path

        # 尝试解析JSON并提取final_prompt
        final_prompt = self.extract_final_prompt(result)

        if final_prompt:
            # 如果成功提取final_prompt，分别显示
            self.final_prompt_text.setText(final_prompt)
            self.result_text.setText(f"✅ 视频: {os.path.basename(video_path)}\n"
                                    f"📅 分析完成时间: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
                                    f"📝 完整分析结果:\n{result}")
        else:
            # 如果无法解析，显示原始结果
            self.final_prompt_text.setText("⚠️ 无法从分析结果中提取final_prompt，请查看完整结果")
            self.result_text.setText(f"✅ 视频: {os.path.basename(video_path)}\n"
                                    f"📅 分析完成时间: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
                                    f"📝 原始分析结果:\n{result}")

        QMessageBox.information(self, "分析完成", f"🎉 视频 {os.path.basename(video_path)} 动作分析已完成！")

    def extract_final_prompt(self, result):
        """从分析结果中提取final_prompt"""
        try:
            # 尝试多种方式解析final_prompt

            # 方法1: 直接JSON解析
            try:
                data = json.loads(result)
                if isinstance(data, dict) and "final_prompt" in data:
                    return data["final_prompt"]
                elif isinstance(data, dict) and "action_analysis" in data:
                    action_analysis = data["action_analysis"]
                    if isinstance(action_analysis, dict) and "final_prompt" in action_analysis:
                        return action_analysis["final_prompt"]
            except:
                pass

            # 方法2: 正则表达式提取final_prompt字段
            final_prompt_patterns = [
                r'"final_prompt":\s*"([^"]+)"',
                r'"final_prompt":\s*"(.*?)"(?=\s*[,}])',
                r'final_prompt["\']?\s*:\s*["\']([^"\']+)["\']',
                r'final_prompt.*?:\s*"(.*?)"(?:\s*[,}])',
            ]

            for pattern in final_prompt_patterns:
                match = re.search(pattern, result, re.DOTALL | re.IGNORECASE)
                if match:
                    return match.group(1).strip()

            # 方法3: 查找包含时间轴格式的内容
            time_axis_pattern = r'(\d+:\d+[-—]\d+:\d+[^"]*?)(?="|\n|$)'
            matches = re.findall(time_axis_pattern, result)
            if matches:
                # 找到最长的匹配项，通常是final_prompt
                longest_match = max(matches, key=len)
                if len(longest_match) > 50:  # 确保是有意义的内容
                    return longest_match.strip()

            # 方法4: 提取包含"动作"相关内容的段落
            action_content_pattern = r'(.*?(?:动作|姿态|转身|抬起|放下|前倾|后仰).*?)(?:\n\n|\"|$)'
            matches = re.findall(action_content_pattern, result, re.DOTALL)
            if matches:
                # 找到最完整的动作描述
                for match in matches:
                    if len(match.strip()) > 100 and ":" in match:
                        return match.strip()

            return None

        except Exception as e:
            print(f"解析final_prompt时出错: {e}")
            return None

    def on_analysis_error(self, error_message):
        """分析错误"""
        video_path = self.analysis_worker.video_path if self.analysis_worker else "未知"

        # 清空final_prompt显示
        self.final_prompt_text.setText("❌ 分析失败，无法提取动作提示词")

        self.result_text.setText(f"❌ 视频: {os.path.basename(video_path)}\n"
                                f"⏰ 失败时间: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n"
                                f"💥 错误信息:\n{error_message}")

        QMessageBox.critical(self, "分析失败", f"❌ {error_message}")

    def on_analysis_finished(self):
        """分析线程结束（无论成功还是失败）"""
        # 恢复界面状态
        self.update_api_status()
        self.drop_area.reset_style()

        # 清理工作线程引用
        if self.analysis_worker:
            self.analysis_worker.deleteLater()
            self.analysis_worker = None