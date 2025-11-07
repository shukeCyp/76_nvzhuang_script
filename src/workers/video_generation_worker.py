#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
视频生成工作线程
"""

import os
import random
import concurrent.futures
from PyQt5.QtCore import QThread, pyqtSignal

from services.video_generator import img2video, download_video
from models.database import config_manager


class MultiThreadVideoWorker(QThread):
    """多线程生成视频工作线程"""
    progress_update = pyqtSignal(str)
    task_completed = pyqtSignal(int, list)  # task_id, video_urls
    error = pyqtSignal(str)
    finished = pyqtSignal()

    def __init__(self, tasks, prompt, cookies, max_threads=3):
        super().__init__()
        self.tasks = tasks
        self.prompt = prompt
        self.cookies = cookies
        self.max_threads = max_threads
        self.completed_tasks = 0
        self.total_tasks = len(tasks)
        # 解析多行提示词
        self.prompt_list = self._parse_prompts(prompt)

    def run(self):
        try:
            self.progress_update.emit(f"开始多线程视频生成，使用 {self.max_threads} 个线程处理 {self.total_tasks} 个任务...")

            # 使用线程池执行任务
            with concurrent.futures.ThreadPoolExecutor(max_workers=self.max_threads) as executor:
                # 提交所有任务
                future_to_task = {
                    executor.submit(self._process_single_task, task): task
                    for task in self.tasks
                }

                # 处理完成的任务
                for future in concurrent.futures.as_completed(future_to_task):
                    task = future_to_task[future]
                    try:
                        result = future.result()
                        if result["code"] == 200 and result["data"]:
                            self.completed_tasks += 1
                            used_prompt = result.get("used_prompt", "未知提示词")
                            self.progress_update.emit(f"任务 {task.id} 视频生成完成 ({self.completed_tasks}/{self.total_tasks}) - 提示词: {used_prompt[:30]}{'...' if len(used_prompt) > 30 else ''}")

                            # 下载视频并更新任务
                            downloaded_urls = self._download_videos(task, result["data"])
                            self.task_completed.emit(task.id, downloaded_urls)
                        else:
                            self.error.emit(f"任务 {task.id} 视频生成失败: {result.get('message', '未知错误')}")

                    except Exception as e:
                        self.error.emit(f"任务 {task.id} 视频生成出错: {str(e)}")

            self.progress_update.emit(f"所有视频生成任务完成！成功: {self.completed_tasks}/{self.total_tasks}")
            self.finished.emit()

        except Exception as e:
            self.error.emit(f"多线程视频生成过程出错: {str(e)}")

    def _parse_prompts(self, prompt_text):
        """解析多行提示词"""
        try:
            # 按行分割提示词
            lines = prompt_text.strip().split('\n')
            # 过滤空行和只包含空白字符的行
            prompts = [line.strip() for line in lines if line.strip()]

            if not prompts:
                return ["生成视频"]  # 默认提示词

            return prompts
        except Exception as e:
            print(f"解析提示词时出错: {e}")
            return [prompt_text]  # 如果解析失败，返回原始文本

    def _get_random_prompt(self):
        """随机获取一个提示词"""
        if len(self.prompt_list) == 1:
            return self.prompt_list[0]
        else:
            return random.choice(self.prompt_list)

    def _process_single_task(self, task):
        """处理单个视频生成任务"""
        try:
            # 获取任务的选中模特图
            selected_image = task.get_selected_model_image()
            if not selected_image or not os.path.exists(selected_image):
                return {"code": 400, "message": "未找到选中的模特图"}

            # 随机选择一个提示词
            selected_prompt = self._get_random_prompt()

            # 从数据库获取浏览器设置
            headless_mode = config_manager.get_value('browser.headless', True)

            result = img2video(
                image_path=selected_image,
                prompt=selected_prompt,
                cookies=self.cookies,
                headless=headless_mode
            )

            # 在结果中记录使用的提示词
            if result.get("code") == 200:
                result["used_prompt"] = selected_prompt

            return result
        except Exception as e:
            return {"code": 500, "message": str(e)}

    def _download_videos(self, task, video_urls):
        """下载生成的视频"""
        try:
            # 从配置获取视频保存目录
            save_dir = config_manager.get_value("paths.video_download", "success_video")
            if not os.path.exists(save_dir):
                os.makedirs(save_dir)

            downloaded_urls = []
            for video_idx, url in enumerate(video_urls):
                # 优先使用product_id命名，如果不存在则使用产品图的文件名
                if hasattr(task, 'product_id') and task.product_id:
                    filename_base = task.product_id
                else:
                    filename_base = os.path.splitext(os.path.basename(task.product_image))[0]

                if len(video_urls) > 1:
                    filename = f"{filename_base}_{video_idx+1}.mp4"
                else:
                    filename = f"{filename_base}.mp4"

                if download_video(url, save_dir, filename):
                    downloaded_urls.append(os.path.join(save_dir, filename))

            return downloaded_urls
        except Exception as e:
            self.error.emit(f"下载任务 {task.id} 视频时出错: {str(e)}")
            return []