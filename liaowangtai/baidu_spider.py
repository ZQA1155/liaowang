import requests
from bs4 import BeautifulSoup
import urllib.parse
import gzip
import zlib
from io import BytesIO

def baidu_search(keyword):
    # 构建请求URL
    url = f"https://www.baidu.com/s?wd={urllib.parse.quote(keyword)}"
    
    # 设置请求头
    headers = {
        'accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
        'accept-encoding': 'gzip, deflate, br, zstd',
        'accept-language': 'zh-CN,zh;q=0.9,en;q=0.8,en-GB;q=0.7,en-US;q=0.6',
        'cache-control': 'max-age=0',
        'connection': 'keep-alive',
        'host': 'www.baidu.com',
        'sec-ch-ua': '"Chromium";v="142", "Microsoft Edge";v="142", "Not_A Brand";v="99"',
        'sec-ch-ua-mobile': '?0',
        'sec-ch-ua-platform': '"Windows"',
        'sec-fetch-dest': 'document',
        'sec-fetch-mode': 'navigate',
        'sec-fetch-site': 'none',
        'sec-fetch-user': '?1',
        'upgrade-insecure-requests': '1',
        'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/142.0.0.0 Safari/537.36 Edg/142.0.0.0'
    }
    
    try:
        # 发送GET请求，禁用自动解压，手动处理
        response = requests.get(url, headers=headers, stream=True)
        
        # 检查响应状态
        if response.status_code == 200:
            # 手动处理压缩内容
            content = response.raw.read()
            encoding = response.headers.get('Content-Encoding', '')
            
            if encoding == 'gzip':
                content = gzip.decompress(content)
            elif encoding == 'deflate':
                try:
                    content = zlib.decompress(content)
                except zlib.error:
                    content = zlib.decompress(content, -zlib.MAX_WBITS)
            elif encoding == 'br':
                import brotli
                content = brotli.decompress(content)
            elif encoding == 'zstd':
                import zstandard as zstd
                dctx = zstd.ZstdDecompressor()
                content = dctx.decompress(content)
            
            # 解码内容
            html_text = content.decode('utf-8', errors='ignore')
            
            # 使用BeautifulSoup解析HTML
            soup = BeautifulSoup(html_text, 'html.parser')
            
            # 提取搜索结果
            results = []
            
            # 尝试找到结果容器
            result_containers = soup.select('#content_left .c-container')
            
            if not result_containers:
                # 尝试其他可能的容器选择器
                container_selectors = [
                    '#content_left .result',
                    '.content_left .c-container',
                    '.content_left .result',
                    '.result-op'
                ]
                
                for selector in container_selectors:
                    result_containers = soup.select(selector)
                    if result_containers:
                        break
            
            if result_containers:
                for container in result_containers[:10]:  # 只返回前10个结果
                    # 提取标题
                    title_selectors = ['h3.t a', 'h3 a', '.t a']
                    title = ""
                    title_link = ""
                    
                    for selector in title_selectors:
                        title_elem = container.select_one(selector)
                        if title_elem:
                            title = title_elem.text.strip()
                            title_link = title_elem.get('href', '')
                            break
                    
                    # 提取概要
                    summary_selectors = [
                        '.c-abstract',
                        '.abstract',
                        '.content-right_8Zs40',
                        '.c-span18.c-span-last'
                    ]
                    summary = ""
                    
                    for selector in summary_selectors:
                        summary_elem = container.select_one(selector)
                        if summary_elem:
                            summary = summary_elem.text.strip()
                            break
                    
                    if not summary:
                        # 尝试从整个容器中提取文本作为备用
                        container_text = container.text.strip()
                        if container_text and len(container_text) > len(title):
                            # 去除标题部分
                            summary = container_text.replace(title, "", 1).strip()
                    
                    # 提取封面URL
                    image_selectors = [
                        '.c-img img',
                        '.img-container img',
                        '.general_image_pic img',
                        'img'
                    ]
                    cover_url = ""
                    
                    for selector in image_selectors:
                        img_elem = container.select_one(selector)
                        if img_elem:
                            cover_url = img_elem.get('src', '')
                            if not cover_url:
                                cover_url = img_elem.get('data-src', '')
                            if cover_url:
                                # 处理相对URL
                                if not cover_url.startswith('http'):
                                    if cover_url.startswith('//'):
                                        cover_url = 'http:' + cover_url
                                    else:
                                        cover_url = 'http://www.baidu.com' + cover_url
                                break
                    
                    if title:
                        results.append({
                            'title': title,
                            'url': title_link,
                            'summary': summary,
                            'cover_url': cover_url
                        })
            
            return results
        else:
            return []
            
    except Exception as e:
        print(f"发生错误: {str(e)}")
        return []

if __name__ == "__main__":
    # 测试动态参数功能
    while True:
        keyword = input("请输入搜索关键词（输入'退出'结束程序）: ")
        if keyword == '退出':
            break
        print(f"\n正在搜索: {keyword}")
        print("=" * 50)
        baidu_search(keyword)
        print("=" * 50)
        print()