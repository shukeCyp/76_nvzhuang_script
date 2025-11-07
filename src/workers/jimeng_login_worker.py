#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
即梦登录工作线程
"""

from PyQt5.QtCore import QThread, pyqtSignal

from services.jimeng_auth import JimengAuthService


class JimengLoginWorker(QThread):
    """即梦登录工作线程"""
    progress_update = pyqtSignal(str)
    login_completed = pyqtSignal(dict)  # 登录完成，返回结果
    error = pyqtSignal(str)

    def __init__(self):
        super().__init__()
        self.login = JimengAuthService()

    def run(self):
        try:
            self.progress_update.emit("正在打开即梦登录页面...")

            # 调用jimeng_login.py的登录功能
            result = self.login.wait_for_login_and_get_cookies(timeout=300, headless=False)

            if result and result.get('success'):
                self.login_completed.emit(result)
            else:
                error_msg = result.get('message', '登录失败') if result else '登录失败'
                self.error.emit(error_msg)

        except Exception as e:
            self.error.emit(f"登录过程出错: {str(e)}")