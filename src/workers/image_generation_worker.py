#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
图片生成工作线程
"""

import os
import datetime
import concurrent.futures
import random
from PyQt5.QtCore import QThread, pyqtSignal

from services.image_generator import img2img, download_image
from models.database import config_manager


class ImageGenerationWorker(QThread):
    """图片生成工作线程"""
    progress_update = pyqtSignal(str)
    task_completed = pyqtSignal(int, list)  # task_id, image_urls
    error = pyqtSignal(str)
    finished = pyqtSignal()

    def __init__(self, tasks, prompt, cookies):
        super().__init__()
        self.tasks = tasks
        self.prompt = prompt
        self.cookies = cookies

    def run(self):
        try:
            self.progress_update.emit(f"开始生成 {len(self.tasks)} 个任务的图片...")

            for i, task in enumerate(self.tasks):
                try:
                    self.progress_update.emit(f"正在处理第 {i+1}/{len(self.tasks)} 个任务...")

                    # 从数据库获取浏览器设置
                    headless_mode = config_manager.get_value('browser.headless', True)

                    # 调用即梦生图接口
                    result = img2img(
                        image_path=task.product_image,
                        prompt=self.prompt,
                        cookies=self.cookies,
                        aspect_ratio="9:16",
                        headless=headless_mode
                    )

                    if result["code"] == 200 and result["data"]:
                        # 生成成功，下载图片
                        self.progress_update.emit(f"任务 {i+1} 生成成功，开始下载图片...")

                        # 从数据库获取图片下载路径并创建保存目录
                        base_path = config_manager.get_value("paths.image_download", "image_downloads")
                        save_dir = os.path.join(
                            base_path,
                            f"task_{task.id}_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}"
                        )

                        downloaded_urls = []
                        for img_idx, url in enumerate(result["data"]):
                            filename = f"model_{img_idx+1}.png"
                            if download_image(url, save_dir, filename):
                                downloaded_urls.append(os.path.join(save_dir, filename))

                        self.task_completed.emit(task.id, downloaded_urls)
                        self.progress_update.emit(f"任务 {i+1} 完成，下载了 {len(downloaded_urls)} 张图片")

                    else:
                        self.error.emit(f"任务 {i+1} 生成失败: {result.get('message', '未知错误')}")

                except Exception as e:
                    self.error.emit(f"任务 {i+1} 处理出错: {str(e)}")
                    continue

            self.progress_update.emit("所有任务处理完成！")
            self.finished.emit()

        except Exception as e:
            self.error.emit(f"生图过程出错: {str(e)}")


class MultiThreadImageWorker(QThread):
    """多线程生图工作线程"""
    progress_update = pyqtSignal(str)
    task_completed = pyqtSignal(int, list)  # task_id, image_urls
    error = pyqtSignal(str)
    finished = pyqtSignal()

    # 背景场景列表
    BACKGROUND_SCENES = [
        "纽约中央公园雪中小径", "洛杉矶公寓暖光客厅", "芝加哥河滨步道雪夜", "西雅图复古书店内景", "阿拉斯加木屋雪地庭院",
        "迈阿密公寓顶楼玻璃房", "波士顿面包店暖光内厅", "科罗拉多滑雪度假村平台", "新奥尔良法式公寓客厅", "夏威夷檀香山室内花房",
        "纽约布鲁克林咖啡馆外", "洛杉矶近郊阳光房", "芝加哥地铁出口雨棚下", "西雅图民宿卧室", "阿拉斯加安克雷奇针叶林外",
        "迈阿密公寓休闲区", "波士顿老城区面包店", "科罗拉多雪山下休息区", "新奥尔良公寓圣诞树旁", "夏威夷室内吊椅区",
        "新罕布什尔州冰雕迷宫", "犹他州大峡谷雪后观景台", "怀俄明州大提顿峰远眺点", "俄勒冈州胡德山小屋内", "科罗拉多阿斯彭滑雪屋",
        "华盛顿莱文沃思巴伐利亚风格街道", "蒙大拿怀特菲什雪山度假村", "佛蒙特伍德斯托克老桥旁", "怀俄明州杰克逊小镇广场", "加利福尼亚优胜美地冰瀑观景处",
        "塔霍湖冰钓区", "黄石国家公园间歇泉冰雾旁", "阿拉斯加冰川洞穴入口", "纽约公寓飘窗区", "洛杉矶网红咖啡馆内厅",
        "芝加哥商场暖光橱窗旁", "西雅图书店沙发区", "阿拉斯加木屋壁炉旁", "迈阿密公寓射灯墙面区", "波士顿面包店柜台前",
        "科罗拉多滑雪者休息区", "新奥尔良公寓油画墙前", "夏威夷花房绿植区", "纽约街头路灯雪夜下", "洛杉矶公寓餐桌区",
        "芝加哥河畔酒吧内", "西雅图书房书桌旁", "阿拉斯加木屋门口小径", "迈阿密公寓茶几旁", "波士顿书店书架通道",
        "科罗拉多平台休闲椅区", "新奥尔良公寓地毯区", "夏威夷花房小桌旁", "新罕布什尔州酒厂炉火旁", "犹他州布莱斯峡谷雪后石林",
        "怀俄明州国家公园木屋区", "俄勒冈州瀑布冰柱旁", "科罗拉多阿斯彭精品店", "华盛顿莱文沃思雪橇旁", "蒙大拿怀特菲什雪摩托停靠点",
        "佛蒙特伍德斯托克酒馆内", "怀俄明州杰克逊滑雪装备店", "加利福尼亚优胜美地山谷雪径", "塔霍湖滑雪小屋内", "黄石国家公园雪地巴士旁",
        "阿拉斯加极光观测木屋", "纽约客厅壁炉前", "洛杉矶公寓阳光阳台", "芝加哥地铁入口防滑垫上", "西雅图书店橱窗旁",
        "阿拉斯加木屋烟囱下", "迈阿密公寓展示柜前", "波士顿面包店热面包区", "科罗拉多休息区串灯下", "新奥尔良公寓沙发区",
        "夏威夷花房穹顶下", "新罕布什尔州街头长椅", "犹他州大峡谷游客休息区", "怀俄明州大提顿国家公园木屋客厅", "俄勒冈州胡德山滑雪装备室",
        "科罗拉多阿斯彭餐厅内", "华盛顿莱文沃思餐厅", "蒙大拿怀特菲什小镇咖啡馆", "佛蒙特伍德斯托克公寓", "怀俄明州杰克逊公寓",
        "加利福尼亚优胜美地民宿", "塔霍湖度假村客厅", "黄石国家公园游客中心", "阿拉斯加冰川徒步休息区", "纽约公寓餐桌旁",
        "洛杉矶公寓书架区", "芝加哥商场休息区", "西雅图民宿客厅", "阿拉斯加木屋休闲区", "迈阿密公寓沙发区",
        "波士顿老城区街道旁", "科罗拉多滑雪度假村内厅", "新奥尔良公寓卧室", "夏威夷公寓观景台", "纽约中央公园长椅旁"
    ]

    def __init__(self, tasks, prompt, cookies, max_threads=3):
        super().__init__()
        self.tasks = list(tasks)  # 使用列表副本，支持动态添加
        self.prompt = prompt
        self.cookies = cookies
        self.max_threads = max_threads
        self.completed_tasks = 0
        self.total_tasks = len(tasks)
        self.task_queue = []  # 动态任务队列
        self.is_running = False

    def add_task(self, task, prompt=None):
        """添加新任务到队列"""
        if prompt is None:
            prompt = self.prompt
        self.task_queue.append((task, prompt))
        self.total_tasks += 1
        print(f"📷 添加任务到生图队列: 任务{task.id}, 队列中还有 {len(self.task_queue)} 个任务")

    def run(self):
        try:
            self.progress_update.emit(f"开始多线程生图，使用 {self.max_threads} 个线程处理 {self.total_tasks} 个任务...")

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
                            scene_desc = result.get("scene_description", "默认场景")
                            scene_success = "✅ AI场景" if result.get("scene_generation_success") else "🔄 默认场景"
                            self.progress_update.emit(f"任务 {task.id} 完成 ({self.completed_tasks}/{self.total_tasks}) - {scene_success}: {scene_desc[:25]}...")

                            # 下载图片并更新任务
                            downloaded_urls = self._download_images(task, result["data"])
                            self.task_completed.emit(task.id, downloaded_urls)
                        else:
                            self.error.emit(f"任务 {task.id} 生成失败: {result.get('message', '未知错误')}")

                    except Exception as e:
                        self.error.emit(f"任务 {task.id} 处理出错: {str(e)}")

            self.progress_update.emit(f"所有生图任务完成！成功: {self.completed_tasks}/{self.total_tasks}")
            self.finished.emit()

        except Exception as e:
            self.error.emit(f"多线程生图过程出错: {str(e)}")

    def _get_random_background(self):
        """随机获取一个背景场景"""
        # return random.choice(self.BACKGROUND_SCENES)
        return ""

    def _process_single_task(self, task):
        """处理单个生图任务"""
        try:
            # 首先使用大模型生成场景提示词
            self.progress_update.emit(f"任务 {task.id}: 🎨 正在生成场景提示词...")

            # 准备商品信息
            product_info = {
                'title': getattr(task, 'product_title', ''),
                'category': '服装', # 默认分类
                'price': getattr(task, 'product_price', ''),
                'product_id': getattr(task, 'product_id', '')
            }

            # 调用场景生成API
            from services.openai_client import openai_client
            scene_result = openai_client.generate_scene_prompt(
                image_path=task.product_image,
                product_info=product_info,
                user_prompt=self.prompt
            )

            if scene_result.get('success'):
                # 使用AI生成的提示词
                final_prompt = scene_result.get('final_prompt', self.prompt)
                scene_description = scene_result.get('scene_description', '默认场景')
                self.progress_update.emit(f"任务 {task.id}: ✅ 场景生成成功 - {scene_description[:30]}...")
                self.progress_update.emit(f"任务 {task.id}: 📝 使用AI提示词: {final_prompt[:50]}...")
            else:
                # 如果AI生成失败，使用原有的随机背景方式
                self.progress_update.emit(f"任务 {task.id}: ⚠️ 场景生成失败，使用默认方式")
                random_background = self._get_random_background()
                final_prompt = f"{self.prompt}, 在{random_background}行走"
                scene_description = f"随机场景: {random_background}"

            self.progress_update.emit(f"任务 {task.id}: 🚀 开始生成图片...")

            # 从数据库获取浏览器设置
            headless_mode = config_manager.get_value('browser.headless', True)

            result = img2img(
                image_path=task.product_image,
                prompt=final_prompt,
                cookies=self.cookies,
                aspect_ratio="9:16",
                headless=headless_mode
            )

            # 在结果中记录使用的场景和提示词
            if result.get("code") == 200:
                result["scene_description"] = scene_description
                result["final_prompt"] = final_prompt
                result["scene_generation_success"] = scene_result.get('success', False)

            return result
        except Exception as e:
            self.progress_update.emit(f"任务 {getattr(task, 'id', 'Unknown')}: ❌ 处理异常: {str(e)}")
            return {"code": 500, "message": str(e)}

    def _download_images(self, task, image_urls):
        """下载生成的图片"""
        try:
            # 从数据库获取图片下载路径
            base_path = config_manager.get_value("paths.image_download", "image_downloads")

            # 创建保存目录
            save_dir = os.path.join(
                base_path,
                f"task_{task.id}_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}"
            )

            downloaded_urls = []
            for img_idx, url in enumerate(image_urls[:4]):  # 最多4张图片
                filename = f"model_{img_idx+1}.png"
                if download_image(url, save_dir, filename):
                    downloaded_urls.append(os.path.join(save_dir, filename))

            return downloaded_urls
        except Exception as e:
            self.error.emit(f"下载任务 {task.id} 图片时出错: {str(e)}")
            return []