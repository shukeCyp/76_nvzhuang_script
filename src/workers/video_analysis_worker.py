#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
视频分析工作线程
"""

from PyQt5.QtCore import QThread, pyqtSignal

from services.video_analyzer import analyze_video


class VideoAnalysisWorker(QThread):
    """视频分析工作线程"""
    progress_update = pyqtSignal(str)
    analysis_completed = pyqtSignal(str)  # 分析完成，返回结果
    error = pyqtSignal(str)

    def __init__(self, video_path, api_key):
        super().__init__()
        self.video_path = video_path
        self.api_key = api_key

    def run(self):
        try:
            self.progress_update.emit("正在初始化AI分析...")

            # 调用视频分析服务
            result = analyze_video(self.video_path, self.api_key)

            self.analysis_completed.emit(result)

        except Exception as e:
            self.error.emit(f"视频分析失败: {str(e)}")