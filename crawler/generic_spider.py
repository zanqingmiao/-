import requests
from bs4 import BeautifulSoup
import re
from typing import Optional, Dict

class GenericSpider:
    def __init__(self):
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
        }

    def get_soup(self, url: str) -> Optional[BeautifulSoup]:
        try:
            response = requests.get(url, headers=self.headers, timeout=10)
            response.encoding = response.apparent_encoding
            if response.status_code == 200:
                return BeautifulSoup(response.text, 'html.parser')
        except Exception as e:
            print(f"Error fetching {url}: {e}")
        return None

    def get_catalog(self, url: str) -> list:
        """
        尝试获取目录列表（占位，当前主要关注单章下载或已知章节链接）
        由于通用目录解析比较复杂，这里暂时返回空或简单尝试
        """
        # TODO: Implement generic catalog parsing if needed
        return []

    def get_chapter_content(self, url: str) -> Optional[str]:
        """
        通用章节内容提取
        尝试识别常见的正文容器ID或Class
        """
        soup = self.get_soup(url)
        if not soup:
            return None

        # 常见的正文容器选择器
        selectors = [
            "#content", ".content", "#chaptercontent", ".chaptercontent",
            "#article", ".article", ".read-content", "#txt",
            "div[id*='content']", "div[class*='content']"
        ]

        content_div = None
        for selector in selectors:
            content_div = soup.select_one(selector)
            if content_div:
                break
        
        if not content_div:
            # 尝试通过文本密度或标签特征查找（简单启发式）
            # 这里简化处理：如果没有找到明确的div，尝试找字数最多的div
            divs = soup.find_all('div')
            if divs:
                content_div = max(divs, key=lambda d: len(d.get_text()))

        if content_div:
            # 移除脚本和样式
            for script in content_div(["script", "style", "iframe", "ad", "div.div-ad"]):
                script.decompose()
            
            # 处理换行，将<br>替换为换行符
            text = content_div.get_text(separator="\n\n")
            
            # 清理多余空行和广告文本
            lines = [line.strip() for line in text.split('\n') if line.strip()]
            
            # 过滤常见广告词（简单示例）
            filtered_lines = []
            for line in lines:
                if "请记住本书首发域名" in line or "最新网址" in line:
                    continue
                filtered_lines.append(line)
            
            return "\n\n".join(filtered_lines)
        
        return None
