#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据提取服务
从tabcut API提取商品数据
"""

import os
import json
import requests
import urllib.parse
import time
from datetime import datetime, timedelta
from typing import Dict, Any


class DataExtractor:
    """数据提取器"""

    def __init__(self, cookies=None):
        self.base_url = "https://www.tabcut.com/api/trpc/ranking.goods.trend_v2"
        self.image_base_url = "https://cdn.tabcut.com/dataservice/media/item/{itemid}/{itemid}0.webp?x-oss-process=image/format,webp"
        self.session = requests.Session()

        # 设置请求头
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'application/json, text/plain, */*',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'Referer': 'https://www.tabcut.com/',
        })

        # 设置cookies
        if cookies:
            self.set_cookies(cookies)

    def set_cookies(self, cookies_string):
        """设置cookies到session"""
        try:
            if cookies_string:
                # 解析cookies字符串 (格式: "name1=value1; name2=value2")
                cookie_dict = {}
                for cookie in cookies_string.split(';'):
                    cookie = cookie.strip()
                    if '=' in cookie:
                        name, value = cookie.split('=', 1)
                        cookie_dict[name.strip()] = value.strip()

                # 设置cookies到session
                for name, value in cookie_dict.items():
                    self.session.cookies.set(name, value, domain='.tabcut.com')

                print(f"✅ 设置cookies成功: {len(cookie_dict)} 个")
            else:
                print("⚠️ 未提供cookies")

        except Exception as e:
            print(f"❌ 设置cookies失败: {str(e)}")

    def calculate_date_range(self):
        """计算30天的日期范围"""
        end_date = datetime.now()
        start_date = end_date - timedelta(days=30)

        start_ds = start_date.strftime("%Y%m%d")
        end_ds = end_date.strftime("%Y%m%d")

        return start_ds, end_ds

    def fetch_product_data(self, item_id: str) -> Dict[str, Any]:
        """从API获取商品数据"""
        try:
            start_ds, end_ds = self.calculate_date_range()

            # 构建请求参数
            params = {
                "itemId": item_id,
                "startDs": start_ds,
                "endDs": end_ds
            }

            # URL编码参数
            input_param = json.dumps(params, separators=(',', ':'))
            encoded_input = urllib.parse.quote(input_param)

            # 构建完整URL
            url = f"{self.base_url}?input={encoded_input}"

            print(f"📡 请求API: {item_id}")
            print(f"🔗 URL: {url}")

            # 发送请求
            response = self.session.get(url, timeout=30)

            if response.status_code == 200:
                data = response.json()
                print(f"✅ API响应成功: {item_id}")
                return {
                    'success': True,
                    'data': data
                }
            else:
                print(f"❌ API响应失败: {response.status_code}")
                return {
                    'success': False,
                    'error': f"HTTP {response.status_code}: {response.text}"
                }

        except Exception as e:
            print(f"💥 API请求异常: {str(e)}")
            return {
                'success': False,
                'error': str(e)
            }

    def download_product_images(self, item_id: str, output_folder: str, max_images: int = 10) -> int:
        """下载商品的所有图片（主图+附图）
        
        Args:
            item_id: 商品ID
            output_folder: 输出文件夹
            max_images: 最大尝试下载的图片数量
            
        Returns:
            成功下载的图片数量
        """
        try:
            # 创建商品图片文件夹：images/商品ID/
            product_image_dir = os.path.join(output_folder, "images", item_id)
            os.makedirs(product_image_dir, exist_ok=True)
            
            success_count = 0
            
            # 尝试下载多张图片（0, 1, 2, 3...）
            for i in range(max_images):
                try:
                    # 构造图片URL
                    # 格式：https://cdn.tabcut.com/dataservice/media/item/{itemid}/{itemid}{i}.webp
                    image_url = f"https://cdn.tabcut.com/dataservice/media/item/{item_id}/{item_id}{i}.webp?x-oss-process=image/format,webp"
                    
                    # 文件保存路径：images/商品ID/序号.webp
                    filepath = os.path.join(product_image_dir, f"{i+1}.webp")
                    
                    # 检查文件是否已存在
                    if os.path.exists(filepath):
                        print(f"🖼️ 图片已存在: {item_id}/{i+1}.webp")
                        success_count += 1
                        continue
                    
                    print(f"🖼️ 下载图片 {i+1}: {item_id}")
                    
                    response = self.session.get(image_url, timeout=30, stream=True)
                    
                    # 如果返回404，说明没有更多图片了
                    if response.status_code == 404:
                        if success_count == 0:
                            print(f"⚠️ 未找到任何图片: {item_id}")
                        else:
                            print(f"✅ 商品 {item_id} 共有 {success_count} 张图片")
                        break
                    
                    response.raise_for_status()
                    
                    with open(filepath, 'wb') as f:
                        for chunk in response.iter_content(chunk_size=8192):
                            if chunk:
                                f.write(chunk)
                    
                    print(f"✅ 图片下载成功: {item_id}/{i+1}.webp")
                    success_count += 1
                    
                except requests.exceptions.HTTPError as e:
                    if e.response.status_code == 404:
                        if success_count > 0:
                            print(f"✅ 商品 {item_id} 共有 {success_count} 张图片")
                        break
                    else:
                        print(f"❌ 下载图片 {i+1} 失败: {e}")
                        break
                except Exception as e:
                    print(f"💥 下载图片 {i+1} 异常: {str(e)}")
                    continue
            
            return success_count
            
        except Exception as e:
            print(f"💥 下载商品图片失败: {str(e)}")
            return 0

    def extract_product_info(self, api_data: Dict[str, Any]) -> Dict[str, Any]:
        """从API数据中提取商品信息"""
        try:
            # 导航到数据结构
            result = api_data.get('result', {})
            data = result.get('data', {})
            product_result = data.get('result', {})

            # 提取基本信息
            item_id = product_result.get('itemId', '')
            item_name = product_result.get('itemName', '')

            # 提取期间统计数据
            sold_count_period = product_result.get('soldCountPeriod', 0)
            video_count_period = product_result.get('videoCountPeriod', 0)
            live_count_period = product_result.get('liveCountPeriod', 0)

            # 提取GMV信息
            gmv_info = product_result.get('gmvInfo', {})
            period_current = gmv_info.get('periodCurrent', {})
            local_gmv = period_current.get('local', 0)
            region_gmv = period_current.get('region', 0)

            # 提取货币符号
            currency_info = product_result.get('currencySymbolInfo', {})
            local_currency = currency_info.get('local', '$')
            region_currency = currency_info.get('region', '$')

            # 构建商品数据（按照数据抓取格式）
            product_data = {
                'product_id': item_id,
                'title': item_name,
                'category': '',  # API中没有分类信息，设为空
                'price': '',     # API中没有直接的价格信息，设为空
                'seller_name': '',  # API中没有卖家信息，设为空
                'description': '',  # API中没有描述信息，设为空
                'image_url': self.image_base_url.format(itemid=item_id),
                'product_url': '',  # API中没有商品链接，设为空

                # 额外的tabcut数据
                'sold_count_period': sold_count_period,
                'video_count_period': video_count_period,
                'live_count_period': live_count_period,
                'local_gmv': local_gmv,
                'region_gmv': region_gmv,
                'local_currency': local_currency,
                'region_currency': region_currency,
                'extraction_time': datetime.now().isoformat(),
                'data_source': 'tabcut_api'
            }

            return {
                'success': True,
                'product_data': product_data,
                'item_name': item_name
            }

        except Exception as e:
            return {
                'success': False,
                'error': f"数据解析失败: {str(e)}"
            }

    def save_product_json(self, product_data: Dict[str, Any], output_folder: str) -> bool:
        """保存商品JSON数据"""
        try:
            product_id = product_data['product_id']
            json_path = os.path.join(output_folder, "items", f"{product_id}.json")

            os.makedirs(os.path.dirname(json_path), exist_ok=True)

            with open(json_path, 'w', encoding='utf-8') as f:
                json.dump(product_data, f, ensure_ascii=False, indent=2)

            print(f"✅ JSON保存成功: {product_id}")
            return True

        except Exception as e:
            print(f"💥 JSON保存异常: {str(e)}")
            return False

    def extract_product_data(self, item_id: str, output_folder: str) -> Dict[str, Any]:
        """提取单个商品的完整数据"""
        try:
            # 添加请求延迟，避免频繁请求
            time.sleep(0.5)

            # 1. 从API获取数据
            api_result = self.fetch_product_data(item_id)
            if not api_result['success']:
                return {
                    'success': False,
                    'error': f"API请求失败: {api_result['error']}"
                }

            # 2. 解析商品信息
            extract_result = self.extract_product_info(api_result['data'])
            if not extract_result['success']:
                return {
                    'success': False,
                    'error': extract_result['error']
                }

            product_data = extract_result['product_data']
            item_name = extract_result['item_name']

            # 3. 保存JSON数据
            if not self.save_product_json(product_data, output_folder):
                return {
                    'success': False,
                    'error': "JSON数据保存失败"
                }

            # 4. 下载图片（支持多图片）
            images_count = self.download_product_images(item_id, output_folder, max_images=10)
            if images_count == 0:
                print(f"⚠️ 图片下载失败，但JSON数据已保存: {item_id}")

            return {
                'success': True,
                'item_name': item_name,
                'product_id': item_id,
                'images_downloaded': images_count
            }

        except Exception as e:
            return {
                'success': False,
                'error': f"数据提取异常: {str(e)}"
            }


def test_extractor():
    """测试函数"""
    extractor = DataExtractor()

    # 测试单个商品提取
    test_id = "1731261794789855623"
    output_folder = "test_extraction"

    print(f"测试提取商品: {test_id}")
    result = extractor.extract_product_data(test_id, output_folder)

    if result['success']:
        print("✅ 提取成功!")
        print(f"商品名称: {result['item_name']}")
        print(f"图片下载: {'成功' if result['image_downloaded'] else '失败'}")
    else:
        print(f"❌ 提取失败: {result['error']}")


if __name__ == "__main__":
    test_extractor()