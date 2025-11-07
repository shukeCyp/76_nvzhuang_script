#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
即梦认证服务
重构自原 jimeng_login.py
"""

import time
from playwright.sync_api import sync_playwright
from typing import Dict, Optional


class JimengAuthService:
    def __init__(self):
        self.url = "https://jimeng.jianying.com/ai-tool/home"
        self.login_selector = "div.dreamina-component-avatar-container img.dreamina-component-avatar"
        
    def wait_for_login_and_get_cookies(self, timeout: int = 300, headless: bool = None) -> Optional[Dict]:
        """
        打开即梦网站，等待用户登录，并获取cookies（不保存到文件，只返回）

        Args:
            timeout: 超时时间（秒），默认5分钟
            headless: 是否使用无头模式，None时从配置读取

        Returns:
            Dict: 包含cookies的字典，失败时返回None
        """

        # 强制登录时显示浏览器，不受设置影响
        # 登录必须可见以便用户操作
        headless = False
        print("🔧 登录模式：强制显示浏览器窗口（登录必须可见）")

        # 从配置中读取超时时间
        try:
            from models.database import config_manager
            timeout = config_manager.get_value('browser.timeout', timeout)
        except:
            pass
        with sync_playwright() as p:
            # 启动浏览器，根据headless参数决定是否显示浏览器窗口
            browser = p.chromium.launch(headless=headless, args=['--no-sandbox'])
            
            try:
                # 创建新页面
                page = browser.new_page()
                
                # 设置用户代理
                page.set_extra_http_headers({
                    'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
                })
                
                print("正在打开即梦网站...")
                page.goto(self.url)
                
                if not headless:
                    print("等待用户登录...")
                    print("请在打开的浏览器窗口中完成登录")
                else:
                    print("无头模式启动，等待登录状态检测...")
                    print("注意：无头模式下无法手动登录，请确保已有有效的登录状态")
                
                # 循环检测登录状态
                start_time = time.time()
                while time.time() - start_time < timeout:
                    try:
                        # 检查登录状态节点是否存在
                        avatar_element = page.query_selector(self.login_selector)
                        
                        if avatar_element:
                            print("检测到登录成功！")
                            print("等待10秒以确保登录状态稳定...")
                            time.sleep(10)
                            
                            # 获取cookies
                            cookies = page.context.cookies()
                            
                            # 将cookies转换为更易用的格式
                            cookie_dict = {}
                            for cookie in cookies:
                                cookie_dict[cookie['name']] = cookie['value']
                            
                            print(f"成功获取到 {len(cookies)} 个cookies")
                            
                            # 不再保存到文件，直接返回
                            return {
                                'cookies': cookies,
                                'cookie_dict': cookie_dict,
                                'success': True,
                                'message': '登录成功并获取cookies'
                            }
                            
                    except Exception as e:
                        # 继续等待，不输出错误（避免干扰）
                        pass
                    
                    # 每2秒检查一次
                    time.sleep(2)
                    
                print("登录超时，请重试")
                return {
                    'success': False,
                    'message': f'登录超时（{timeout}秒）'
                }
                
            except Exception as e:
                print(f"发生错误: {str(e)}")
                return {
                    'success': False,
                    'message': f'发生错误: {str(e)}'
                }
                
            finally:
                # 关闭浏览器
                browser.close()
    
    # 不再需要保存/加载cookies的方法，可以删除或保留但不使用
    def save_cookies_to_file(self, cookies, filename: str = "jimeng_cookies.json"):
        pass
    
    def load_cookies_from_file(self, filename: str = "jimeng_cookies.json") -> Optional[list]:
        return None
    
    def verify_cookies(self, cookies) -> bool:
        """
        验证cookies是否有效
        
        Args:
            cookies: cookies列表
            
        Returns:
            bool: cookies是否有效
        """
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=True)
            
            try:
                page = browser.new_page()
                
                # 设置cookies
                page.context.add_cookies(cookies)
                
                # 访问网站
                page.goto(self.url)
                
                # 检查是否已登录
                avatar_element = page.query_selector(self.login_selector)
                
                if avatar_element:
                    print("Cookies验证成功，用户已登录")
                    return True
                else:
                    print("Cookies验证失败，需要重新登录")
                    return False
                    
            except Exception as e:
                print(f"验证cookies时发生错误: {str(e)}")
                return False
                
            finally:
                browser.close()


def main():
    """测试函数"""
    login = JimengAuthService()
    
    print("开始即梦登录流程...")
    result = login.wait_for_login_and_get_cookies()
    
    if result and result['success']:
        print("登录流程完成！")
        print(f"获取到的cookies数量: {len(result['cookies'])}")
    else:
        print("登录失败")
        if result:
            print(f"失败原因: {result['message']}")


if __name__ == "__main__":
    main()
