import requests
import json
import os
from typing import Dict, List, Optional
from urllib.parse import urlparse
from datetime import datetime, timedelta
from concurrent.futures import ThreadPoolExecutor, as_completed
import threading


def create_download_directory(region: str = "US", category_name: str = "女装与女士内衣") -> str:
    """
    创建下载目录，格式：downloads/2025-09-26-类目-国家

    Args:
        region: 国家/地区代码
        category_name: 类目名称

    Returns:
        创建的目录路径
    """
    # 获取当前日期
    current_date = datetime.now().strftime('%Y-%m-%d')

    # 清理类目名称，去除特殊字符
    clean_category = category_name.replace("/", "-").replace("\\", "-").replace(":", "-").replace("*", "-").replace("?", "-").replace('"', "-").replace("<", "-").replace(">", "-").replace("|", "-")

    # 构造目录名
    folder_name = f"{current_date}-{clean_category}-{region}"
    download_path = os.path.join("downloads", folder_name)

    # 创建目录（包括子目录）
    os.makedirs(download_path, exist_ok=True)
    os.makedirs(os.path.join(download_path, "images"), exist_ok=True)
    os.makedirs(os.path.join(download_path, "items"), exist_ok=True)

    print(f"创建下载目录: {download_path}")
    return download_path


def fetch_ranking_data(
    page_no: int = 1,
    page_size: int = 24,
    rank_type: int = 1,
    biz_date: str = "20250924",
    region: str = "US",
    category_id: str = "28",
    order_type: str = "1",
    seller_type: str = "full_managed",
    cookies: str = None
) -> Optional[Dict]:
    """
    请求TabCut排名数据API

    Args:
        page_no: 页码
        page_size: 每页大小
        rank_type: 排名类型
        biz_date: 业务日期
        region: 地区
        category_id: 分类ID
        order_type: 排序类型
        seller_type: 卖家类型

    Returns:
        解析后的JSON数据，如果请求失败返回None
    """
    print(f"开始请求数据 - 页码: {page_no}, 页面大小: {page_size}, 业务日期: {biz_date}, 地区: {region}")

    # 直接构造JSON字符串
    input_param = f'{{"pageNo":{page_no},"pageSize":{page_size},"rankType":{rank_type},"bizDate":"{biz_date}","region":"{region}","categoryId":"{category_id}","orderType":"{order_type}","sellerType":"{seller_type}"}}'
    print(f"请求参数: {input_param}")

    url = "https://www.tabcut.com/api/trpc/ranking.goods.rankingData?input=" + input_param
    print(f"请求URL: {url}")
    try:
        print("发送HTTP请求...")

        # 设置请求头和Cookie
        default_cookies = 'Hm_lvt_b5ba559878818924302c54d9fc70edfa=1758767944; HMACCOUNT=A65F25E07543FC64; _gcl_au=1.1.1168162146.1758767947; _ga=GA1.1.1717052706.1758767948; __Host-next-auth.csrf-token=a99516d82b140c36b5bd3f1888efbc0803e38a79bcbcf186c4d899938c8a3bd9%7Cdd9da9ab9f50f0b502cdb2c5354f0349023a4d94d3cda3df87848bc281e408dc; uid=3517211668197563; session-id=2ce56d541e25; __Secure-next-auth.callback-url=https%3A%2F%2Fwww.tabcut.com%2Fworkbench; __Secure-next-auth.session-token=eyJhbGciOiJIUzI1NiIsInR5cCI6Imp3dCJ9.eyJuYW1lIjpudWxsLCJlbWFpbCI6IjdzYm03cHJ3c25AdGd2aXMuY29tIiwicGljdHVyZSI6bnVsbCwic3ViIjoiMzUxNzIxMTY2ODE5NzU2MyIsImxvZ2luRmxhZyI6ImRiNWMwODA3OTNjMCIsImlhdCI6MTc1ODc2Nzk4OH0.uaESyuqzqH-dwFd2gKTqE8LApuKkZapsPS6NCt541EU; i18nextLng=zh-CN; Hm_lpvt_b5ba559878818924302c54d9fc70edfa=1758770789; _ga_YDX355WVSD=GS2.1.s1758770331$o2$g1$t1758770789$j59$l0$h0'

        # 使用用户提供的cookies或默认cookies
        cookie_value = cookies if cookies else default_cookies

        headers = {
            'Cookie': cookie_value
        }

        response = requests.get(
            url,
            headers=headers
        )

        print(f"HTTP响应状态码: {response.status_code}")
        response.raise_for_status()
        print(f"HTTP响应内容长度: {len(response.content)}")

        json_data = response.json()
        print(f"成功获取并解析JSON数据")
        return json_data

    except requests.exceptions.RequestException as e:
        print(f"请求失败: {e}")
        return None
    except json.JSONDecodeError as e:
        print(f"JSON解析失败: {e}")
        return None


def clean_image_url(image_url: str) -> str:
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


def parse_ranking_data(data: Dict) -> List[Dict]:
    """
    解析排名数据，提取商品信息

    Args:
        data: API返回的原始数据

    Returns:
        解析后的商品列表
    """
    print("开始解析排名数据...")

    if not data:
        print("数据为空，返回空列表")
        return []

    try:
        result = data.get('result', {})
        data_section = result.get('data', {})
        result_section = data_section.get('result', {})
        goods_list = result_section.get('data', [])  # 修改数据路径为 result.data.result.data

        print(f"找到 {len(goods_list)} 个商品")

        parsed_goods = []
        for i, item in enumerate(goods_list):
            # 获取原始图片URL并清理
            raw_image_url = item.get('itemPicUrl')
            cleaned_image_url = clean_image_url(raw_image_url)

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


def save_item_json(item_data: Dict, save_dir: str) -> bool:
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


def download_product_images(image_url: str, item_id: str, save_dir: str, max_images: int = 10) -> int:
    """
    下载商品的所有图片（主图+附图）

    Args:
        image_url: 基础图片URL（主图URL，末尾数字为0）
        item_id: 商品ID
        save_dir: 保存目录
        max_images: 最大尝试下载的图片数量

    Returns:
        成功下载的图片数量
    """
    if not image_url or not item_id:
        print(f"图片URL或商品ID为空，跳过下载")
        return 0

    try:
        # 创建商品图片文件夹：images/商品ID/
        product_image_dir = os.path.join(save_dir, "images", str(item_id))
        os.makedirs(product_image_dir, exist_ok=True)

        # 从base_url提取URL模式（去除末尾的0和扩展名）
        url_base = image_url.rsplit('0.webp', 1)[0] if '0.webp' in image_url else image_url.rsplit('.webp', 1)[0]

        success_count = 0

        # 尝试下载多张图片（0, 1, 2, 3...）
        for i in range(max_images):
            try:
                # 构造图片URL
                img_url = f"{url_base}{i}.webp"
                # 保留URL参数
                if '?' in image_url:
                    params = image_url.split('?')[1]
                    img_url = f"{img_url}?{params}"

                # 文件保存路径：images/商品ID/序号.webp
                filepath = os.path.join(product_image_dir, f"{i+1}.webp")

                # 检查文件是否已存在
                if os.path.exists(filepath):
                    print(f"图片已存在：{item_id}/{i+1}.webp")
                    print(f"  URL: {img_url}")
                    success_count += 1
                    continue

                print(f"下载图片: {item_id}/{i+1}.webp")
                print(f"  URL: {img_url}")

                # 下载图片
                response = requests.get(
                    img_url,
                    headers={
                        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
                    },
                    timeout=30
                )

                # 404表示没有更多图片
                if response.status_code == 404:
                    print(f"商品 {item_id} 共有 {success_count} 张图片")
                    break

                response.raise_for_status()

                # 保存图片
                with open(filepath, 'wb') as f:
                    f.write(response.content)

                print(f"✅ 下载成功: {item_id}/{i+1}.webp")
                print(f"  文件大小: {len(response.content)} bytes")
                success_count += 1

            except requests.exceptions.HTTPError as e:
                if e.response.status_code == 404:
                    print(f"商品 {item_id} 共有 {success_count} 张图片")
                    print(f"  404 URL: {img_url}")
                    break
                else:
                    print(f"下载图片 {i+1} 失败: {e}")
                    print(f"  失败 URL: {img_url}")
                    break
            except Exception as e:
                print(f"下载图片 {i+1} 异常: {e}")
                print(f"  异常 URL: {img_url}")
                continue

        return success_count

    except Exception as e:
        print(f"下载商品图片失败 {item_id}: {e}")
        return 0


def download_all_images_and_save_data(goods_list: List[Dict], save_dir: str) -> None:
    """
    下载所有商品图片并保存JSON数据（支持多图片，多线程）

    Args:
        goods_list: 商品列表
        save_dir: 保存目录
    """
    max_workers = 20  # 固定使用20个线程
    
    print("=" * 50)
    print(f"开始下载所有商品图片和保存数据（支持多图片，多线程）")
    print(f"总共需要处理 {len(goods_list)} 个商品")
    print(f"保存目录: {save_dir}")
    print(f"并发线程: {max_workers}")
    print("=" * 50)

    # 线程安全的计数器
    lock = threading.Lock()
    success_products = 0
    failed_products = 0
    total_images = 0

    def process_product(goods):
        """处理单个商品（线程函数）"""
        nonlocal success_products, failed_products, total_images
        
        item_id = goods.get('product_id')
        image_url = goods.get('image_url')

        # 保存JSON数据
        save_success = save_item_json(goods, save_dir)

        # 下载多张图片
        images_count = download_product_images(image_url, item_id, save_dir, max_images=10)

        with lock:
            if save_success and images_count > 0:
                success_products += 1
                total_images += images_count
            else:
                failed_products += 1
        
        return (item_id, save_success, images_count)

    # 使用线程池并发处理
    with ThreadPoolExecutor(max_workers=max_workers) as executor:
        futures = {executor.submit(process_product, goods): goods for goods in goods_list}
        
        completed = 0
        total = len(goods_list)
        
        for future in as_completed(futures):
            completed += 1
            goods = futures[future]
            try:
                item_id, save_success, images_count = future.result()
                status = "✅" if (save_success and images_count > 0) else "❌"
                print(f"[{completed}/{total}] {status} 处理商品: {item_id} (下载 {images_count} 张图片)")
            except Exception as e:
                print(f"[{completed}/{total}] ❌ 处理商品 {goods.get('product_id')} 异常: {e}")
                with lock:
                    failed_products += 1

    print("=" * 50)
    print(f"数据处理完成！")
    print(f"成功商品: {success_products}")
    print(f"失败商品: {failed_products}")
    print(f"总下载图片: {total_images}")
    print("=" * 50)


def get_all_ranking_data(cookies: str = None, max_count: int = None, region: str = "US", category_id: str = "28") -> List[Dict]:
    """
    获取所有排名数据（自动分页）

    Args:
        cookies: 用户提供的cookies，如果为None则使用默认cookies
        max_count: 最大获取数量，如果为None则获取所有数据
        region: 地区代码
        category_id: 分类ID

    Returns:
        商品数据列表
    """
    # 获取所有商品数据
    from datetime import datetime, timedelta

    # 获取前一天的日期
    yesterday = datetime.now() - timedelta(days=1)
    biz_date = yesterday.strftime('%Y%m%d')

    seller_type: str = "full_managed"

    print("=" * 50)
    print("开始获取排名数据")
    print(f"参数 - 业务日期: {biz_date}, 地区: {region}, 分类ID: {category_id}, 卖家类型: {seller_type}")
    if max_count:
        print(f"数量限制: 最多获取 {max_count} 个商品")
    else:
        print("数量限制: 获取所有可用数据")
    print("=" * 50)

    all_goods = []
    page_no = 1
    page_size = 24
    category_name = None  # 用于保存类目名称

    while True:
        print(f"\n正在获取第 {page_no} 页数据...")

        raw_data = fetch_ranking_data(
            page_no=page_no,
            page_size=page_size,
            biz_date=biz_date,
            region=region,
            category_id=category_id,
            seller_type=seller_type,
            cookies=cookies
        )

        if not raw_data:
            print("获取数据失败，停止分页")
            break

        goods_list = parse_ranking_data(raw_data)

        if not goods_list:
            print("没有更多数据，停止分页")
            break

        # 获取类目名称（从第一个商品）
        if not category_name and goods_list:
            category_name = goods_list[0].get('category', '未知类目')

        all_goods.extend(goods_list)
        print(f"当前累计获取 {len(all_goods)} 个商品")

        # 检查是否达到数量限制
        if max_count and len(all_goods) >= max_count:
            print(f"已达到数量限制 ({max_count} 个)，停止获取")
            all_goods = all_goods[:max_count]  # 截取到指定数量
            break

        # 检查是否还有更多页面 - 根据新的数据结构修改
        result = raw_data.get('result', {})
        data_section = result.get('data', {})
        result_section = data_section.get('result', {})
        total_count = result_section.get('total', 0)  # 获取总数
        current_page = result_section.get('pageNo', 1)  # 获取当前页码
        page_size_from_response = result_section.get('pageSize', 24)  # 获取页面大小

        print(f"总商品数: {total_count}, 当前页: {current_page}, 页面大小: {page_size_from_response}, 已获取: {len(all_goods)}")

        # 计算总页数
        total_pages = (total_count + page_size_from_response - 1) // page_size_from_response

        if page_no >= total_pages or len(all_goods) >= total_count:
            print("已获取所有可用数据，停止分页")
            break

        page_no += 1

    print("=" * 50)
    print(f"数据获取完成！总共获取到 {len(all_goods)} 个商品数据")
    print("=" * 50)

    # 创建下载目录并保存数据
    if all_goods:
        if not category_name:
            category_name = "未知类目"
        download_dir = create_download_directory(region, category_name)

        # 下载图片和保存数据
        download_all_images_and_save_data(all_goods, download_dir)

        # 保存汇总数据
        summary_file = os.path.join(download_dir, "summary.json")
        with open(summary_file, 'w', encoding='utf-8') as f:
            json.dump({
                'total_count': len(all_goods),
                'region': region,
                'category_id': category_id,
                'category_name': category_name,
                'crawl_date': datetime.now().isoformat(),
                'biz_date': biz_date
            }, f, ensure_ascii=False, indent=2)
        print(f"保存汇总信息: {summary_file}")

    return all_goods


if __name__ == "__main__":
    print("开始测试函数...")

    # 测试参数
    test_region = "US"
    test_category_id = "28"  # 女装与女士内衣
    test_max_count = 50  # 限制获取50个商品进行测试

    data = get_all_ranking_data(
        region=test_region,
        category_id=test_category_id,
        max_count=test_max_count
    )

    if data:
        print(f"\n测试结果: 获取到 {len(data)} 个商品")
        print("前3个商品详情:")
        for i, item in enumerate(data[:3]):  # 显示前3个商品
            print(f"{i+1}. {item['title']} - 价格: {item['price']}")

        print(f"\n所有数据已保存到对应的目录中")
    else:
        print("测试失败: 未获取到任何数据")