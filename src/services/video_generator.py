#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
视频生成服务
重构自原 jimeng_img2video.py
"""

import asyncio
import time
import os
import requests
import datetime
from typing import Optional, List, Dict, Any
from enum import Enum
from playwright.async_api import async_playwright


def log_with_timestamp(message: str, **kwargs) -> None:
    """带时间戳的日志输出函数"""
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    extra_info = " ".join([f"{k}={v}" for k, v in kwargs.items()]) if kwargs else ""
    full_message = f"[{timestamp}] {message}"
    if extra_info:
        full_message += f" ({extra_info})"
    print(full_message)


class ErrorCode(Enum):
    """错误代码枚举"""
    SUCCESS = 200
    WEB_INTERACTION_FAILED = 400
    TASK_ID_NOT_OBTAINED = 401
    GENERATION_FAILED = 402
    OTHER_ERROR = 500


class TaskLogger:
    """任务日志记录器"""
    def info(self, message: str, **kwargs):
        log_with_timestamp(f"{message}", **kwargs)
    
    def warning(self, message: str, **kwargs):
        log_with_timestamp(f"{message}", **kwargs)
    
    def error(self, message: str, **kwargs):
        log_with_timestamp(f"{message}", **kwargs)
    
    def debug(self, message: str, **kwargs):
        log_with_timestamp(f"{message}", **kwargs)


class TaskResult:
    """任务结果类"""
    
    def __init__(self, code: int, data: Any = None, message: str = "", 
                 cookies: str = "", execution_time: float = 0, error_details: Dict = None):
        self.code = code
        self.data = data
        self.message = message
        self.cookies = cookies
        self.execution_time = execution_time
        self.error_details = error_details or {}


class BaseTaskExecutor:
    """基础任务执行器"""
    
    def __init__(self, headless: bool = False):
        self.headless = headless
        self.playwright = None
        self.browser = None
        self.context = None
        self.page = None
        self.logger = TaskLogger()
    
    async def init_browser(self, cookies: str = None) -> TaskResult:
        """初始化浏览器"""
        try:
            self.logger.info("启动浏览器")
            self.playwright = await async_playwright().start()
            
            browser_args = [
                    '--no-sandbox',
                    '--disable-blink-features=AutomationControlled',
                    '--disable-web-security',
                    '--disable-features=VizDisplayCompositor'
                ]
            
            self.browser = await self.playwright.chromium.launch(
                headless=self.headless,
                args=browser_args
            )
            
            user_agent = 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
            self.context = await self.browser.new_context(user_agent=user_agent)
            self.page = await self.context.new_page()
            
            self.logger.info("浏览器启动成功")
            return TaskResult(code=ErrorCode.SUCCESS.value, message="浏览器初始化成功")
            
        except Exception as e:
            self.logger.error("浏览器启动失败", error=str(e))
            return TaskResult(
                code=ErrorCode.OTHER_ERROR.value,
                message="浏览器启动失败",
                error_details={"error": str(e)}
            )
    
    async def get_cookies(self) -> str:
        """获取当前页面的cookies"""
        try:
            if self.context:
                cookies = await self.context.cookies()
                cookie_strings = []
                for cookie in cookies:
                    cookie_strings.append(f"{cookie['name']}={cookie['value']}")
                return "; ".join(cookie_strings)
            return ""
        except Exception as e:
            self.logger.warning("获取cookies失败", error=str(e))
            return ""
    
    async def close_browser(self):
        """关闭浏览器"""
        try:
            if self.browser:
                await self.browser.close()
            if self.playwright:
                await self.playwright.stop()
            self.logger.info("浏览器已关闭")
        except Exception as e:
            self.logger.error("关闭浏览器时出错", error=str(e))


class JimengImg2VideoExecutor(BaseTaskExecutor):
    """即梦图片转视频生成执行器"""
    
    def __init__(self, headless: bool = False):
        super().__init__(headless)
        self.task_id = None
        self.video_urls = []
        self.generation_completed = False
        self.current_task_completed = False
        self.pending_task_ids = set()
        self.completed_tasks_count = 0
        self.failed_tasks_count = 0
    
    async def handle_cookies(self, cookies: str):
        """处理cookies字符串格式"""
        try:
            if isinstance(cookies, dict):
                cookie_list = []
                for name, value in cookies.items():
                    cookie_list.append({
                        'name': name,
                        'value': str(value),
                        'domain': '.jianying.com',
                        'path': '/'
                    })
                cookies_to_add = cookie_list
            elif isinstance(cookies, list):
                cookies_to_add = cookies
            else:
                # 字符串格式的cookies
                cookie_pairs = cookies.split('; ')
                cookie_list = []
                for pair in cookie_pairs:
                    if '=' in pair:
                        name, value = pair.split('=', 1)
                        cookie_list.append({
                            'name': name.strip(),
                            'value': value.strip(),
                            'domain': '.jianying.com',
                            'path': '/'
                        })
                cookies_to_add = cookie_list
            
            await self.context.add_cookies(cookies_to_add)
            self.logger.info("即梦平台cookies设置成功", count=len(cookies_to_add))

        except Exception as e:
            self.logger.error("设置即梦平台cookies时出错", error=str(e))
            raise

    async def navigate_to_generation_page(self) -> TaskResult:
        """跳转到即梦AI工具图片转视频生成页面"""
        try:
            self.logger.info("正在跳转到即梦AI工具图片转视频生成页面")
            await self.page.goto('https://jimeng.jianying.com/ai-tool/generate?type=video', 
                                wait_until='domcontentloaded', timeout=60000)
            await asyncio.sleep(2)
            
            # 检查并点击"立即体验"按钮
            try:
                button_selector = "button.lv-btn-primary span"
                button_span = await self.page.query_selector(button_selector)
                if button_span:
                    button_text = await button_span.text_content()
                    if button_text and "立即体验" in button_text.strip():
                        self.logger.info("检测到'立即体验'弹窗，正在点击按钮")
                        button_handle = await button_span.evaluate_handle("node => node.closest('button')")
                        if button_handle:
                            await button_handle.click()
                            self.logger.info("'立即体验'按钮已点击")
                            await asyncio.sleep(2)
            except Exception as e:
                self.logger.debug("没有发现立即体验按钮", error=str(e))
            
            # 检查是否需要选择图片转视频模式
            try:
                # 查找图片转视频模式的选择器
                img2video_selector = 'div[class*="mode-card"]:has-text("图片转视频")'
                img2video_element = await self.page.query_selector(img2video_selector)
                if img2video_element:
                    self.logger.info("选择图片转视频模式")
                    await img2video_element.click()
                    await asyncio.sleep(2)
            except Exception as e:
                self.logger.debug("图片转视频模式选择失败", error=str(e))
            
            self.logger.info("已跳转到即梦AI工具图片转视频页面")
            return TaskResult(code=ErrorCode.SUCCESS.value, data=None, message="页面跳转成功")
            
        except Exception as e:
            self.logger.error("页面跳转失败", error=str(e))
            return TaskResult(
                code=ErrorCode.WEB_INTERACTION_FAILED.value,
                data=None,
                message="页面跳转失败",
                error_details={"error": str(e)}
            )
    
    async def upload_image(self, image_path: str) -> TaskResult:
        """上传一张图片"""
        try:
            self.logger.info("开始上传图片")
            
            # 查找文件输入框
            file_inputs = await self.page.query_selector_all('input[type="file"][class*="file-input-"]')
            if len(file_inputs) == 0:
                self.logger.error("未找到文件输入框")
                return TaskResult(
                    code=ErrorCode.WEB_INTERACTION_FAILED.value,
                    data=None,
                    message="未找到文件输入框"
                )
            
            # 上传图片
            self.logger.info("正在上传图片")
            await file_inputs[0].set_input_files(image_path)
            await asyncio.sleep(2)
            
            self.logger.info("图片上传完成")
            return TaskResult(code=ErrorCode.SUCCESS.value, data=None, message="图片上传成功")
            
        except Exception as e:
            self.logger.error("上传图片失败", error=str(e))
            return TaskResult(
                code=ErrorCode.WEB_INTERACTION_FAILED.value,
                data=None,
                message="上传图片失败",
                error_details={"error": str(e)}
            )
    
    async def select_video_model(self, model: str = "Video 3.0 Pro") -> TaskResult:
        """选择视频模型"""
        try:
            self.logger.info("选择视频模型", model=model)
            
            # 点击视频模型选择下拉框（第一个非类型选择的下拉框）
            video_model_selectors = await self.page.query_selector_all('div.lv-select[role="combobox"]:not([class*="type-select-"])')
            if len(video_model_selectors) >= 1:
                await video_model_selectors[0].click()
                await asyncio.sleep(1)
                
                # 等待下拉菜单出现
                await self.page.wait_for_selector('div.lv-select-popup-inner[role="listbox"]', timeout=5000)
                await asyncio.sleep(1)
                
                # 根据模型参数按照位置选择对应的视频模型
                try:
                    if "Video 3.0 Pro" in model or model == "Video 3.0 Pro":
                        # Video 3.0 Pro 在第一个位置（index 0）
                        await self.page.click('li[role="option"]:nth-child(1)')
                        self.logger.info("已选择视频模型: Video 3.0 Pro")
                    elif "Video 3.0" in model or model == "Video 3.0":
                        # Video 3.0 在第二个位置（index 1）
                        await self.page.click('li[role="option"]:nth-child(2)')
                        self.logger.info("已选择视频模型: Video 3.0")
                    elif "Video S2.0 Pro" in model or model == "Video S2.0 Pro":
                        # Video S2.0 Pro 在第三个位置（index 2）
                        await self.page.click('li[role="option"]:nth-child(3)')
                        self.logger.info("已选择视频模型: Video S2.0 Pro")
                    else:
                        # 默认选择第一个可用模型（Video 3.0 Pro）
                        await self.page.click('li[role="option"]:nth-child(1)')
                        self.logger.info("使用默认视频模型: Video 3.0 Pro")
                except Exception as e:
                    self.logger.warning("选择视频模型时出错，使用默认选项", error=str(e))
                    await self.page.click('li[role="option"]:nth-child(1)')
                await asyncio.sleep(2)
                return TaskResult(code=ErrorCode.SUCCESS.value, data=None, message="视频模型选择成功")
            else:
                self.logger.warning("未找到视频模型选择器")
                return TaskResult(code=ErrorCode.SUCCESS.value, data=None, message="未找到视频模型选择器，跳过")
                
        except Exception as e:
            self.logger.error("选择视频模型失败", error=str(e))
            return TaskResult(
                code=ErrorCode.WEB_INTERACTION_FAILED.value,
                data=None,
                message="选择视频模型失败",
                error_details={"error": str(e)}
            )
    
    async def input_prompt(self, prompt: str) -> TaskResult:
        """输入提示词"""
        try:
            self.logger.info("输入提示词", prompt=prompt)
            
            # 查找提示词输入框
            textarea = await self.page.query_selector('textarea[class*="prompt-textarea-"]')
            if textarea:
                await textarea.fill(prompt)
                self.logger.info("提示词输入成功")
                return TaskResult(code=ErrorCode.SUCCESS.value, data=None, message="提示词输入成功")
            else:
                self.logger.warning("未找到提示词输入框")
                return TaskResult(code=ErrorCode.SUCCESS.value, data=None, message="未找到提示词输入框，跳过")
                
        except Exception as e:
            self.logger.error("提示词输入失败", error=str(e))
            return TaskResult(
                code=ErrorCode.WEB_INTERACTION_FAILED.value,
                data=None,
                message="提示词输入失败",
                error_details={"error": str(e)}
            )
    
    async def setup_response_listener(self):
        """设置响应监听器"""
        async def handle_response(response):
            try:
                # 监听生成请求响应，获取task_id
                if "aigc_draft/generate" in response.url and response.status == 200:
                    try:
                        data = await response.json()
                        if data.get("ret") == "0" and "data" in data and "aigc_data" in data["data"]:
                            task_id = data["data"]["aigc_data"]["task"]["task_id"]
                            self.pending_task_ids.add(task_id)
                            self.task_id = task_id
                            self.logger.info("获取到任务ID", task_id=task_id)
                    except Exception as e:
                        self.logger.warning("解析生成请求响应失败", error=str(e))

                # 监听任务完成状态
                if "/v1/get_asset_list" in response.url and self.task_id:
                    try:
                        data = await response.json()
                        if "data" in data and "asset_list" in data["data"]:
                            asset_list = data["data"]["asset_list"]
                            for asset in asset_list:
                                if "id" in asset and asset.get("id") == self.task_id:
                                    # 检查视频生成是否完成
                                    if "video" in asset and asset["video"].get("finish_time", 0) != 0:
                                        self.logger.info("任务已完成", task_id=self.task_id)
                                        
                                        try:
                                            video_urls = []
                                            # 获取视频URL
                                            if "item_list" in asset["video"] and len(asset["video"]["item_list"]) > 0:
                                                video_item = asset["video"]["item_list"][0]
                                                if "video" in video_item and "transcoded_video" in video_item["video"]:
                                                    transcoded = video_item["video"]["transcoded_video"]
                                                    if "origin" in transcoded and "video_url" in transcoded["origin"]:
                                                        video_url = transcoded["origin"]["video_url"]
                                                        video_urls.append(video_url)
                                            
                                            if video_urls:
                                                self.video_urls = video_urls
                                                self.generation_completed = True
                                                self.current_task_completed = True
                                                self.completed_tasks_count += 1
                                                self.logger.info("获取到视频URL", count=len(video_urls))
                                                for i, url in enumerate(video_urls):
                                                    self.logger.info(f"视频{i+1} URL", url=url)
                                            else:
                                                self.logger.warning("视频已完成但无法获取URL")
                                                self.generation_completed = True  # 标记为完成，即使没有URL
                                                self.current_task_completed = True
                                                self.failed_tasks_count += 1
                                                
                                        except (KeyError, IndexError) as e:
                                            self.logger.warning("视频已完成但无法获取URL", error=str(e))
                                            self.generation_completed = True  # 标记为完成，即使没有URL
                                            self.current_task_completed = True
                                            self.failed_tasks_count += 1
                                        except Exception as e:
                                            self.logger.error("处理任务时出错", error=str(e))
                                            self.failed_tasks_count += 1
                                            self.current_task_completed = True
                                        break
                                    else:
                                        self.logger.debug("视频生成尚未完成，继续等待")
                    except Exception as e:
                        self.logger.error("处理资源列表响应时出错", error=str(e))
                    
            except Exception as e:
                # 静默处理异常，避免影响正常流程
                pass

        # 注册响应监听器
        self.page.on("response", handle_response)
    
    async def start_generation(self) -> TaskResult:
        """点击生成按钮开始生成"""
        try:
            self.logger.info("查找并点击生成按钮")
            
            # 多种选择器尝试查找生成按钮
            button_selectors = [
                'button.lv-btn-primary[class*="submit-button-"]',
                'button.lv-btn-primary',
                'button[class*="submit"]',
                'button[class*="generate"]',
                'button:has-text("生成")',
                'button:has-text("开始生成")'
            ]
            
            submit_btn = None
            for selector in button_selectors:
                try:
                    submit_btn = await self.page.query_selector(selector)
                    if submit_btn:
                        button_text = await submit_btn.text_content()
                        self.logger.info(f"找到按钮", selector=selector, text=button_text)
                        break
                except:
                    continue
            
            if not submit_btn:
                self.logger.error("未找到生成按钮")
                return TaskResult(
                    code=ErrorCode.WEB_INTERACTION_FAILED.value,
                    data=None,
                    message="未找到生成按钮"
                )
            
            # 使用JavaScript强制点击按钮
            try:
                # 先滚动到按钮位置
                await submit_btn.scroll_into_view_if_needed()
                await asyncio.sleep(0.5)
                
                # 使用JavaScript强制点击
                await self.page.evaluate("""
                    (button) => {
                        // 移除disabled属性
                        button.disabled = false;
                        button.removeAttribute('disabled');
                        
                        // 强制触发点击事件
                        button.click();
                        
                        // 手动触发各种事件
                        const events = ['mousedown', 'mouseup', 'click'];
                        events.forEach(eventType => {
                            const event = new MouseEvent(eventType, {
                                view: window,
                                bubbles: true,
                                cancelable: true
                            });
                            button.dispatchEvent(event);
                        });
                    }
                """, submit_btn)
                
                self.logger.info("生成按钮已通过JavaScript强制点击")
                await asyncio.sleep(1)
                
                return TaskResult(code=ErrorCode.SUCCESS.value, data=None, message="开始生成")
                
            except Exception as js_error:
                self.logger.warning("JavaScript点击失败，尝试常规点击", error=str(js_error))
                
                # 如果JavaScript点击失败，尝试常规点击
                try:
                    await submit_btn.click(force=True)
                    self.logger.info("生成按钮已通过强制点击")
                    return TaskResult(code=ErrorCode.SUCCESS.value, data=None, message="开始生成")
                except Exception as click_error:
                    self.logger.error("所有点击方式都失败", js_error=str(js_error), click_error=str(click_error))
                    return TaskResult(
                        code=ErrorCode.WEB_INTERACTION_FAILED.value,
                        data=None,
                        message="点击生成按钮失败",
                        error_details={"js_error": str(js_error), "click_error": str(click_error)}
                    )

        except Exception as e:
            self.logger.error("点击生成按钮失败", error=str(e))
            return TaskResult(
                code=ErrorCode.WEB_INTERACTION_FAILED.value,
                data=None,
                message="点击生成按钮失败",
                error_details={"error": str(e)}
            )
    
    async def wait_for_task_id(self, timeout: int = 60) -> bool:
        """等待task_id获取到"""
        start_time = time.time()
        
        while (time.time() - start_time) < timeout:
            if self.task_id:
                return True
            await asyncio.sleep(0.5)
            
        return False
    
    async def wait_for_generation_complete(self, max_wait_time: int = 600) -> TaskResult:
        """等待生成完成（视频生成需要更长时间）"""
        try:
            # 等待获取到任务ID
            self.logger.info("等待获取任务ID")
            
            if not await self.wait_for_task_id(timeout=60):
                self.logger.error("未能获取到任务ID")
                return TaskResult(
                    code=ErrorCode.TASK_ID_NOT_OBTAINED.value,
                    data=None,
                    message="任务ID等待超时"
                )
                
            # 等待视频生成完成
            self.logger.info("已获取任务ID，开始循环刷新检查任务状态", task_id=self.task_id)
            start_time = time.time()
            last_check_time = time.time()
            refresh_count = 0
            
            while not self.current_task_completed and time.time() - start_time < max_wait_time:
                current_time = time.time()
                
                # 等待一段时间后开始刷新页面检查任务状态
                if current_time - start_time > 10:  # 10秒后开始刷新
                    refresh_count += 1
                    
                    try:
                        self.logger.info(f"第{refresh_count}次刷新页面检查任务状态", task_id=self.task_id)
                        
                        # 刷新页面以触发任务状态检查
                        await self.page.reload(wait_until='domcontentloaded', timeout=30000)
                        await asyncio.sleep(3)
                        
                        # 刷新后重新设置监听器
                        await self.setup_response_listener()
                        await asyncio.sleep(2)
                        
                        # 检查是否已经完成
                        if self.current_task_completed:
                            break
                            
                    except Exception as refresh_error:
                        self.logger.warning(f"第{refresh_count}次刷新失败", error=str(refresh_error))
                        await asyncio.sleep(5)
                        continue
                
                # 每30秒记录一次状态
                if current_time - last_check_time >= 30:
                    elapsed = time.time() - start_time
                    self.logger.info(f"视频生成中，已等待 {elapsed:.1f}秒，已刷新{refresh_count}次")
                    last_check_time = current_time
                    
                await asyncio.sleep(15)  # 视频生成较慢，增加检查间隔
            
            if self.current_task_completed and self.video_urls:
                self.logger.info("视频生成成功", 
                               total_time=f"{time.time() - start_time:.1f}秒", 
                               refresh_count=refresh_count,
                               count=len(self.video_urls))
                return TaskResult(
                    code=ErrorCode.SUCCESS.value,
                    data=self.video_urls,
                    message="视频生成成功"
                )
            elif self.current_task_completed and not self.video_urls:
                self.logger.error("任务已完成但未获取到视频URL", 
                                task_id=self.task_id, 
                                wait_time=f"{time.time() - start_time:.1f}秒",
                                refresh_count=refresh_count)
                return TaskResult(
                    code=ErrorCode.GENERATION_FAILED.value,
                    data=None,
                    message="任务生成失败，未获取到视频"
                )
            else:
                self.logger.warning("等待超时，任务未完成", 
                                  wait_time=f"{time.time() - start_time:.1f}秒", 
                                  refresh_count=refresh_count,
                                  task_id=self.task_id)
                return TaskResult(
                    code=ErrorCode.GENERATION_FAILED.value,
                    data=None,
                    message="任务生成超时"
                )

        except Exception as e:
            self.logger.error("等待生成完成时出错", error=str(e))
            return TaskResult(
                code=ErrorCode.OTHER_ERROR.value,
                data=None,
                message="等待生成完成时出错",
                error_details={"error": str(e)}
            )
    
    async def process_single_task(self, image_path: str, prompt: str) -> TaskResult:
        """处理单个任务：上传图片、选择模型、设置参数、生成视频"""
        try:
            # 重置任务状态
            self.task_id = None
            self.video_urls = []
            self.current_task_completed = False
            
            # 上传图片
            upload_result = await self.upload_image(image_path)
            if upload_result.code != ErrorCode.SUCCESS.value:
                return upload_result
            
            # 选择视频模型（上传图片后选择）
            model_result = await self.select_video_model("Video 3.0 Pro")
            if model_result.code != ErrorCode.SUCCESS.value:
                return model_result
            
            # 输入提示词
            prompt_result = await self.input_prompt(prompt)
            if prompt_result.code != ErrorCode.SUCCESS.value:
                return prompt_result
            
            # 开始生成
            gen_result = await self.start_generation()
            if gen_result.code != ErrorCode.SUCCESS.value:
                return gen_result
            
            # 等待生成完成
            complete_result = await self.wait_for_generation_complete()
            return complete_result

        except Exception as e:
            self.logger.error("处理单个任务失败", error=str(e))
            return TaskResult(
                code=ErrorCode.OTHER_ERROR.value,
                data=None,
                message="处理单个任务失败",
                error_details={"error": str(e)}
            )
    
    async def execute(self, **kwargs) -> TaskResult:
        """执行单次图片转视频生成任务"""
        start_time = time.time()
        
        # 提取参数
        image_path = kwargs.get('image_path')
        prompt = kwargs.get('prompt', '生成视频')
        cookies = kwargs.get('cookies')
        
        # 参数验证
        if not image_path:
            return TaskResult(
                code=ErrorCode.OTHER_ERROR.value,
                data=None,
                message="缺少必要的图片路径参数",
                execution_time=time.time() - start_time
            )
        
        self.logger.info("开始执行单次图片转视频生成任务", 
                        prompt=prompt)
        
        try:
            # 初始化浏览器
            init_result = await self.init_browser(cookies)
            if init_result.code != ErrorCode.SUCCESS.value:
                return init_result
            
            # 设置cookies
            if cookies:
                await self.handle_cookies(cookies)
            
            # 跳转到生成页面
            nav_result = await self.navigate_to_generation_page()
            if nav_result.code != ErrorCode.SUCCESS.value:
                return nav_result
            # 等待并检查是否出现“即梦无限画布上线啦！”弹窗
            try:
                self.logger.info("等待检查是否出现‘即梦无限画布上线啦！’弹窗")
                modal_selector = 'div.lv-modal-content:has(div.view-title-EgaAN0:has-text("即梦无限画布上线啦！"))'
                close_icon_selector = 'span.lv-modal-close-icon svg'
                # 最多等待10秒
                modal = await self.page.wait_for_selector(modal_selector, timeout=10000)
                if modal:
                    self.logger.info("检测到弹窗，尝试点击关闭图标")
                    close_icon = await self.page.query_selector(close_icon_selector)
                    if close_icon:
                        await close_icon.click()
                        self.logger.info("弹窗已关闭")
                        await asyncio.sleep(0.5)
                    else:
                        self.logger.warning("未找到关闭图标，继续执行")
                else:
                    self.logger.info("未检测到弹窗，继续执行")
            except asyncio.TimeoutError:
                self.logger.info("10秒内未出现弹窗，继续执行")
            except Exception as e:
                self.logger.warning("检查或关闭弹窗时出错", error=str(e))
            # 设置响应监听器
            await self.setup_response_listener()
            
            # 处理单个任务
            task_result = await self.process_single_task(image_path, prompt)
            
            # 获取最新的cookies
            final_cookies = await self.get_cookies()
            
            # 返回结果
            if task_result.code == ErrorCode.SUCCESS.value:
                self.logger.info("单次任务完成", urls=task_result.data)
                return TaskResult(
                    code=ErrorCode.SUCCESS.value,
                    data=task_result.data,
                    message=f"生成完成，共生成{len(task_result.data or [])}个视频",
                    cookies=final_cookies,
                    execution_time=time.time() - start_time
                )
            else:
                self.logger.error("任务失败", message=task_result.message)
                return TaskResult(
                    code=task_result.code,
                    data=None,
                    message=task_result.message,
                    cookies=final_cookies,
                    execution_time=time.time() - start_time,
                    error_details=task_result.error_details
                )
                
        except asyncio.TimeoutError as e:
            self.logger.error("Playwright等待超时", error=str(e))
            return TaskResult(
                code=ErrorCode.WEB_INTERACTION_FAILED.value,
                data=None,
                message=f"Playwright等待超时: {str(e)}",
                execution_time=time.time() - start_time
            )
        except Exception as e:
            error_msg = str(e)
            self.logger.error("生成视频时出错", error=error_msg)
            
            # 根据错误信息判断错误类型
            if "selector" in error_msg.lower() or "element" in error_msg.lower() or "not found" in error_msg.lower():
                error_code = ErrorCode.WEB_INTERACTION_FAILED.value
            elif "timeout" in error_msg.lower():
                error_code = ErrorCode.WEB_INTERACTION_FAILED.value
            else:
                error_code = ErrorCode.OTHER_ERROR.value
                
            return TaskResult(
                code=error_code,
                data=None,
                message=f"生成视频时出错: {error_msg}",
                execution_time=time.time() - start_time,
                error_details={"error": error_msg}
            )
        
        finally:
            await self.close_browser()

    async def run(self, **kwargs) -> TaskResult:
        """运行任务的入口方法"""
        return await self.execute(**kwargs)


# 兼容性函数，保持向后兼容
def img2video(image_path: str, prompt: str, cookies: str, headless: bool = False):
    """
    单次任务函数，处理一张图片转视频
    
    Args:
        image_path: 图片路径
        prompt: 提示词
        cookies: cookies字符串
        headless: 是否无头模式
    
    Returns:
        包含视频URL列表的字典
    """
    async def run_async():
        executor = JimengImg2VideoExecutor(headless=headless)
        result = await executor.run(
            image_path=image_path,
            prompt=prompt,
            cookies=cookies
        )
        
        # 转换为旧格式的返回值
        return {
            "code": result.code,
            "data": result.data,
            "message": result.message,
            "cookies": result.cookies
        }
    
    return asyncio.run(run_async())


# 下载函数
def download_video(url: str, save_dir: str, filename: str, max_retries: int = 3) -> bool:
    """
    下载视频到指定目录
    
    Args:
        url: 视频URL
        save_dir: 保存目录
        filename: 文件名
        max_retries: 最大重试次数，默认3次
    
    Returns:
        bool: 下载是否成功
    """
    if not os.path.exists(save_dir):
        os.makedirs(save_dir)
    
    filepath = os.path.join(save_dir, filename)
    
    for attempt in range(max_retries):
        try:
            log_with_timestamp(f"开始下载视频: {filename} (第{attempt+1}次尝试)")
            response = requests.get(url, stream=True, timeout=30)
            response.raise_for_status()
            
            with open(filepath, 'wb') as f:
                for chunk in response.iter_content(chunk_size=8192):
                    f.write(chunk)
            
            log_with_timestamp(f"视频下载成功: {filepath}")
            return True
            
        except Exception as e:
            log_with_timestamp(f"视频下载失败 (第{attempt+1}次): {str(e)}")
            if attempt < max_retries - 1:
                time.sleep(5)  # 重试前等待5秒
            
    log_with_timestamp(f"视频下载最终失败，已重试{max_retries}次: {filename}")
    return False


# 使用示例
if __name__ == "__main__":
    # 从 jimeng_cookies.json 读取 cookies
    import json

    cookies_file = "config/jimeng_cookies.json"
    if not os.path.exists(cookies_file):
        raise FileNotFoundError("未找到 jimeng_cookies.json，请先完成登录并获取cookies。")

    with open(cookies_file, "r", encoding="utf-8") as f:
        cookies_data = json.load(f)
        if isinstance(cookies_data, dict) and "cookies" in cookies_data:
            sample_cookies = cookies_data["cookies"]
        else:
            sample_cookies = cookies_data

    # 示例图片路径
    image_path = "/Users/chaiyapeng/Downloads/image/1729387696935768412.png"

    # 示例提示词
    sample_prompt = "一个美丽的女模特在展示服装，镜头缓慢推进，背景是居家环境，光线柔和"

    # 下载目录
    download_dir = f"jimeng_video_generated_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}"

    def test_single():
        """测试单个任务执行"""
        log_with_timestamp("开始执行图片转视频生成任务")
        
        try:
            result = img2video(
                image_path=image_path,
                prompt=sample_prompt,
                cookies=sample_cookies,
                headless=False
            )
            
            if result["code"] == 200 and result["data"]:
                log_with_timestamp(f"任务成功，开始下载 {len(result['data'])} 个视频")
                
                # 下载视频
                total_downloaded = 0
                for video_idx, url in enumerate(result["data"]):
                    filename = f"img2video_{video_idx+1}.mp4"
                    if download_video(url, download_dir, filename):
                        total_downloaded += 1
                
                log_with_timestamp(f"任务完成，共成功下载 {total_downloaded} 个视频到目录: {download_dir}")
            else:
                log_with_timestamp(f"任务失败: {result['message']}")
                
        except Exception as e:
            log_with_timestamp(f"任务出错: {str(e)}")
    
    # 运行测试
    log_with_timestamp("开始单个任务执行")
    test_single()