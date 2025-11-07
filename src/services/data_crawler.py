#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
数据爬取服务
整合了修复后的解析逻辑和增强版功能
"""

import requests
import json
import os
from datetime import datetime, timedelta
from urllib.parse import urlparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading


class DataCrawlerService:
    """数据爬取服务类"""

    def __init__(self):
        self.default_cookies = 'Hm_lvt_b5ba559878818924302c54d9fc70edfa=1758767944; HMACCOUNT=A65F25E07543FC64; _gcl_au=1.1.1168162146.1758767947; _ga=GA1.1.1717052706.1758767948; __Host-next-auth.csrf-token=a99516d82b140c36b5bd3f1888efbc0803e38a79bcbcf186c4d899938c8a3bd9%7Cdd9da9ab9f50f0b502cdb2c5354f0349023a4d94d3cda3df87848bc281e408dc; uid=3517211668197563; session-id=2ce56d541e25; __Secure-next-auth.callback-url=https%3A%2F%2Fwww.tabcut.com%2Fworkbench; __Secure-next-auth.session-token=eyJhbGciOiJIUzI1NiIsInR5cCI6Imp3dCJ9.eyJuYW1lIjpudWxsLCJlbWFpbCI6IjdzYm03cHJ3c25AdGd2aXMuY29tIiwicGljdHVyZSI6bnVsbCwic3ViIjoiMzUxNzIxMTY2ODE5NzU2MyIsImxvZ2luRmxhZyI6ImRiNWMwODA3OTNjMCIsImlhdCI6MTc1ODc2Nzk4OH0.uaESyuqzqH-dwFd2gKTqE8LApuKkZapsPS6NCt541EU; i18nextLng=zh-CN; Hm_lpvt_b5ba559878818924302c54d9fc70edfa=1758770789; _ga_YDX355WVSD=GS2.1.s1758770331$o2$g1$t1758770789$j59$l0$h0'

    def create_download_directory(self, region="US", category_name="女装与女士内衣", base_path=None):
        """
        创建下载目录，格式：base_path/2025-09-26-时分秒-类目-国家

        Args:
            region: 国家/地区代码
            category_name: 类目名称
            base_path: 基础路径，如果为None则使用当前目录下的downloads

        Returns:
            创建的目录路径
        """
        # 获取当前日期和时间
        current_datetime = datetime.now().strftime('%Y-%m-%d-%H%M%S')

        # 清理类目名称，去除特殊字符
        clean_category = category_name.replace("/", "-").replace("\\", "-").replace(":", "-").replace("*", "-").replace("?", "-").replace('"', "-").replace("<", "-").replace(">", "-").replace("|", "-")

        # 构造目录名
        folder_name = f"{current_datetime}-{clean_category}-{region}"

        if base_path:
            download_path = os.path.join(base_path, folder_name)
        else:
            download_path = os.path.join("downloads", folder_name)

        # 创建目录（包括子目录）
        os.makedirs(download_path, exist_ok=True)
        os.makedirs(os.path.join(download_path, "images"), exist_ok=True)
        os.makedirs(os.path.join(download_path, "items"), exist_ok=True)

        print(f"创建下载目录: {download_path}")
        return download_path

    def fetch_ranking_data(self, page_no=1, page_size=24, region="US", category_id="0", cookies=None):
        """
        请求TabCut排名数据API
        """
        print("开始请求TabCut API数据...")
        print("- page_no: {}".format(page_no))
        print("- page_size: {}".format(page_size))
        print("- region: {}".format(region))
        print("- category_id: {}".format(category_id))

        try:
            # 根据当前时间决定使用哪天的日期
            current_time = datetime.now()
            if current_time.hour < 12:
                # 中午12点前，使用前两天的日期
                target_date = current_time - timedelta(days=2)
            else:
                # 中午12点后，使用前一天的日期
                target_date = current_time - timedelta(days=1)

            biz_date = target_date.strftime("%Y%m%d")
            print("- 当前时间: {}".format(current_time.strftime("%Y-%m-%d %H:%M:%S")))
            print("- 使用日期逻辑: {}".format("前两天" if current_time.hour < 12 else "前一天"))
            print("- biz_date: {}".format(biz_date))

            # 构造请求参数
            input_param = '{{"pageNo":{},"pageSize":{},"rankType":1,"bizDate":"{}","region":"{}","categoryId":"{}","orderType":"1","sellerType":"full_managed"}}'.format(
                page_no, page_size, biz_date, region, category_id
            )
            print("请求参数: {}".format(input_param))

            url = "https://www.tabcut.com/api/trpc/ranking.goods.rankingData?input=" + input_param
            print("请求URL: {}".format(url))

            # 使用用户提供的cookies或默认cookies
            if not cookies:
                print("WARNING: 没有提供cookies，使用默认cookies")
                cookies = self.default_cookies

            cookie_value = cookies
            print("使用cookies长度: {}".format(len(cookie_value)))
            headers = {
                'Cookie': cookie_value,
            }

            print("发送HTTP请求...")
            response = requests.get(url, headers=headers, timeout=30)
            print("HTTP状态码: {}".format(response.status_code))

            if response.status_code == 200:
                result = response.json()
                print("API请求成功")
                return result
            else:
                print("请求失败，状态码: {}".format(response.status_code))
                print("响应内容: {}".format(response.text[:500]))
                return None

        except requests.exceptions.RequestException as e:
            print("HTTP请求失败: {}".format(str(e)))
            return None
        except json.JSONDecodeError as e:
            print("JSON解析失败: {}".format(str(e)))
            return None
        except Exception as e:
            print("未知错误: {}".format(str(e)))
            return None

    def get_ranking_data(self, page=1, cookies=None):
        """获取排名数据（兼容旧接口）"""
        return self.fetch_ranking_data(page_no=page, cookies=cookies)

    def parse_api_response(self, api_result):
        """解析API响应数据，提取商品列表"""
        try:
            print("开始解析API响应数据...")
            print("API响应结构: {}".format(list(api_result.keys()) if isinstance(api_result, dict) else type(api_result)))

            if not api_result:
                print("API结果为空")
                return []

            # 根据实际TabCut API的数据结构解析
            # 实际结构为: result -> data -> result -> data -> [商品列表]
            if 'result' in api_result and api_result['result'] and 'data' in api_result['result']:
                data_section = api_result['result']['data']
                print("第一层data结构: {}".format(list(data_section.keys()) if isinstance(data_section, dict) else type(data_section)))

                # 检查是否有嵌套的result结构
                if 'result' in data_section and data_section['result'] and 'data' in data_section['result']:
                    products_data = data_section['result']['data']
                    if isinstance(products_data, list):
                        print("成功解析到{}个商品 (嵌套result结构)".format(len(products_data)))
                        return products_data
                    else:
                        print("嵌套result中的data不是列表类型: {}".format(type(products_data)))
                        return []

                # 兼容原有结构: result -> data -> data -> [商品列表]
                elif 'data' in data_section and isinstance(data_section['data'], list):
                    products = data_section['data']
                    print("成功解析到{}个商品 (原有结构)".format(len(products)))
                    return products
                else:
                    print("数据结构中没有找到商品列表")
                    print("data_section内容: {}".format(data_section))
                    return []
            else:
                print("API响应结构不符合预期")
                print("响应结构: {}".format(list(api_result.keys()) if isinstance(api_result, dict) else type(api_result)))
                return []

        except Exception as e:
            print("解析API响应时发生错误: {}".format(str(e)))
            import traceback
            traceback.print_exc()
            return []

    def clean_image_url(self, image_url):
        """
        清理图片URL，移除resize参数

        Args:
            image_url: 原始图片URL

        Returns:
            清理后的图片URL
        """
        if not image_url:
            return image_url

        # 移除 resize,w_246,h_246/ 参数
        if "resize,w_246,h_246/" in image_url:
            image_url = image_url.replace("resize,w_246,h_246/", "")

        return image_url

    def parse_ranking_data(self, data):
        """解析排名数据"""
        print("开始解析排名数据...")

        if not data:
            print("数据为空，返回空列表")
            return []

        try:
            # 使用新的解析逻辑
            goods_list = self.parse_api_response(data)
            print(f"找到 {len(goods_list)} 个商品")

            parsed_goods = []
            for i, item in enumerate(goods_list):
                # 获取原始图片URL并清理
                raw_image_url = item.get('itemPicUrl')
                cleaned_image_url = self.clean_image_url(raw_image_url)

                goods_info = {
                    'product_id': item.get('itemId'),
                    'title': item.get('itemName'),
                    'price': item.get('priceList', [{}])[0].get('local') if item.get('priceList') else None,
                    'original_price': None,  # 原始数据中没有原价字段
                    'discount_rate': None,  # 原始数据中没有折扣率字段
                    'sales_count': item.get('soldCountInfo', {}).get('periodCurrent'),
                    'rating': None,  # 原始数据中没有评分字段
                    'review_count': None,  # 原始数据中没有评论数字段
                    'image_url': cleaned_image_url,
                    'seller_name': item.get('sellerName'),
                    'category': item.get('categoryName'),
                    'rank': item.get('rank'),
                    'gmv': item.get('gmvInfo', {}).get('periodCurrent', {}).get('local'),
                    'total_sales': item.get('soldCountInfo', {}).get('total'),
                    'commission_rate': item.get('commissionRate'),
                    'seller_type': item.get('sellerType'),
                    'growth_rate': item.get('soldCountGrowthRate'),
                    'creator_count': item.get('relatedCreatorInfo', {}).get('period90d'),
                    'video_count': item.get('relatedVideoInfo', {}).get('period90d'),
                    'live_count': item.get('relatedLiveInfo', {}).get('period90d'),
                    'raw_data': item  # 保存原始数据
                }
                parsed_goods.append(goods_info)

                if i < 3:  # 只打印前3个商品的详细信息
                    print(f"商品 {i+1}: {goods_info['title']} - 价格: {goods_info['price']}")

            print(f"成功解析 {len(parsed_goods)} 个商品")
            return parsed_goods

        except (KeyError, TypeError) as e:
            print(f"数据解析错误: {e}")
            return []

    def save_item_json(self, item_data, save_dir):
        """
        保存单个商品的JSON数据

        Args:
            item_data: 商品数据
            save_dir: 保存目录

        Returns:
            保存是否成功
        """
        try:
            product_id = item_data.get('product_id')
            if not product_id:
                print("商品ID为空，跳过保存")
                return False

            # 确保items目录存在
            items_dir = os.path.join(save_dir, "items")
            os.makedirs(items_dir, exist_ok=True)

            # 构造文件路径
            filename = f"{product_id}.json"
            filepath = os.path.join(items_dir, filename)

            # 保存JSON文件
            with open(filepath, 'w', encoding='utf-8') as f:
                json.dump(item_data, f, ensure_ascii=False, indent=2)

            print(f"保存商品JSON: {filename}")
            return True

        except Exception as e:
            print(f"保存商品JSON失败 {item_data.get('product_id', 'Unknown')}: {e}")
            return False

    def download_product_images(self, base_url, product_id, save_dir, max_images=10):
        """下载商品的所有图片（主图+附图）
        
        Args:
            base_url: 基础URL（主图URL，末尾数字为0）
            product_id: 商品ID
            save_dir: 保存目录
            max_images: 最大尝试下载的图片数量
            
        Returns:
            成功下载的图片数量
        """
        if not base_url or not product_id:
            print(f"图片URL或商品ID为空，跳过下载")
            return 0

        try:
            # 创建商品图片文件夹：images/商品ID/
            product_image_dir = os.path.join(save_dir, "images", str(product_id))
            os.makedirs(product_image_dir, exist_ok=True)

            # 从base_url提取URL模式（去除末尾的数字）
            # 例如：https://...17297157288136258780.webp -> https://...1729715728813625878
            # 去除末尾的0和扩展名
            url_base = base_url.rsplit('0.webp', 1)[0] if '0.webp' in base_url else base_url.rsplit('.webp', 1)[0]
            
            success_count = 0
            
            # 尝试下载多张图片（0, 1, 2, 3...）
            for i in range(max_images):
                try:
                    # 构造图片URL：基础URL + 数字 + .webp
                    image_url = f"{url_base}{i}.webp"
                    # 保留URL参数（如果有）
                    if '?' in base_url:
                        params = base_url.split('?')[1]
                        image_url = f"{image_url}?{params}"
                    
                    # 文件保存路径：images/商品ID/序号.webp
                    filepath = os.path.join(product_image_dir, f"{i+1}.webp")
                    
                    # 检查文件是否已存在
                    if os.path.exists(filepath):
                        print(f"图片已存在，跳过: {product_id}/{i+1}.webp")
                        print(f"  URL: {image_url}")
                        success_count += 1
                        continue
                    
                    print(f"尝试下载: {product_id}/{i+1}.webp")
                    print(f"  URL: {image_url}")
                    
                    # 下载图片
                    response = requests.get(
                        image_url,
                        headers={
                            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
                        },
                        timeout=30
                    )
                    
                    # 如果返回404或其他错误，说明没有更多图片了
                    if response.status_code == 404:
                        print(f"商品 {product_id} 共有 {success_count} 张图片")
                        break
                    
                    response.raise_for_status()
                    
                    # 保存图片
                    with open(filepath, 'wb') as f:
                        f.write(response.content)
                    
                    print(f"✅ 下载成功: {product_id}/{i+1}.webp")
                    print(f"  文件大小: {len(response.content)} bytes")
                    success_count += 1
                    
                except requests.exceptions.HTTPError as e:
                    if e.response.status_code == 404:
                        # 404表示没有更多图片了
                        print(f"商品 {product_id} 共有 {success_count} 张图片")
                        print(f"  404 URL: {image_url}")
                        break
                    else:
                        print(f"下载图片 {i+1} 失败: {e}")
                        print(f"  失败 URL: {image_url}")
                        break
                except Exception as e:
                    print(f"下载图片 {i+1} 异常: {e}")
                    print(f"  异常 URL: {image_url}")
                    # 继续尝试下一张
                    continue
            
            return success_count

        except Exception as e:
            print(f"下载商品图片失败 {product_id}: {e}")
            return 0

    def download_all_images(self, data, base_dir):
        """下载所有商品的图片（支持多图片，多线程）
        
        Args:
            data: 商品数据列表
            base_dir: 保存目录
        """
        max_workers = 20  # 固定使用20个线程
        print(f"开始下载所有商品图片（主图+附图）...")
        print(f"多线程下载 - 并发数: {max_workers}")

        if not data:
            print("没有数据，跳过图片下载")
            return True

        # 线程安全的计数器
        lock = threading.Lock()
        total_products = 0
        total_images = 0
        failed_products = 0

        def download_product(item):
            """下载单个商品的图片（线程函数）"""
            nonlocal total_products, total_images, failed_products
            
            product_id = item.get('product_id')
            image_url = item.get('image_url')

            if not product_id or not image_url:
                print(f"商品ID或图片URL为空，跳过: {product_id}")
                with lock:
                    failed_products += 1
                return False

            # 下载该商品的所有图片
            images_count = self.download_product_images(
                base_url=image_url,
                product_id=product_id,
                save_dir=base_dir,
                max_images=10  # 最多尝试10张图片
            )
            
            with lock:
                if images_count > 0:
                    total_products += 1
                    total_images += images_count
                else:
                    failed_products += 1
            
            return images_count > 0

        # 使用线程池并发下载
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            # 提交所有任务
            futures = {executor.submit(download_product, item): item for item in data}
            
            # 显示进度
            completed = 0
            total = len(data)
            
            for future in as_completed(futures):
                completed += 1
                item = futures[future]
                try:
                    success = future.result()
                    status = "✅" if success else "❌"
                    print(f"[{completed}/{total}] {status} 商品 {item.get('product_id')}")
                except Exception as e:
                    print(f"[{completed}/{total}] ❌ 商品 {item.get('product_id')} 下载异常: {e}")
                    with lock:
                        failed_products += 1

        print(f"\n图片下载完成！")
        print(f"成功商品数: {total_products}")
        print(f"失败商品数: {failed_products}")
        print(f"总下载图片: {total_images}")
        return True

    def get_all_ranking_data(self, cookies=None, max_count=100, category_id=0, region="US"):
        """获取所有排名数据"""
        print("=" * 50)
        print("DataCrawlerService.get_all_ranking_data 调用开始")
        print("参数详情:")
        print("- max_count: {} (类型: {})".format(max_count, type(max_count)))
        print("- category_id: {} (类型: {})".format(category_id, type(category_id)))
        print("- region: {} (类型: {})".format(region, type(region)))
        print("- cookies提供: {}".format("是" if cookies else "否"))
        if cookies:
            print("- cookies长度: {}".format(len(str(cookies))))
            print("- cookies前50字符: {}".format(str(cookies)[:50]))

        try:
            print("\n开始真实数据获取过程...")

            # 计算需要请求的页数
            page_size = 24  # TabCut API每页固定24个商品
            total_pages = (max_count + page_size - 1) // page_size  # 向上取整
            print("计算分页: 每页{}个，最大{}个，需要{}页".format(page_size, max_count, total_pages))

            all_products = []
            category_name = None

            for page in range(1, total_pages + 1):
                print("\n--- 请求第{}页数据 ---".format(page))

                # 调用真实API
                api_result = self.fetch_ranking_data(
                    page_no=page,
                    page_size=page_size,
                    region=region,
                    category_id=str(category_id),
                    cookies=cookies
                )

                if api_result is None:
                    print("第{}页请求失败，停止继续请求".format(page))
                    break

                # 解析API返回的数据
                products = self.parse_ranking_data(api_result)
                print("第{}页解析到{}个商品".format(page, len(products)))

                # 获取类目名称（从第一个商品）
                if not category_name and products:
                    category_name = products[0].get('category', '未知类目')

                all_products.extend(products)

                # 检查是否已获取足够数据
                if len(all_products) >= max_count:
                    print("已获取到足够数据，停止请求")
                    break

                # 如果当前页没有数据，说明没有更多页面了
                if len(products) == 0:
                    print("当前页无数据，停止请求")
                    break

            # 截取到指定数量
            result_data = all_products[:max_count]

            print("\n数据获取完成")
            print("总共获取到: {}个商品".format(len(result_data)))
            print("DataCrawlerService.get_all_ranking_data 调用完成")
            print("=" * 50)
            return result_data

        except Exception as e:
            print("ERROR: DataCrawlerService.get_all_ranking_data 发生异常")
            print("异常类型: {}".format(type(e).__name__))
            print("异常信息: {}".format(str(e)))
            import traceback
            print("异常堆栈:")
            traceback.print_exc()
            print("=" * 50)
            raise e