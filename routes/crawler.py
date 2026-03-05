from flask import Blueprint, request, jsonify, send_file, session
import os
import time
import requests
import json
import re
from datetime import datetime
from db import get_book, list_chapters, get_chapter_content, upsert_chapter, upsert_book, add_download_log
from crawler.generic_spider import GenericSpider

crawler_bp = Blueprint('crawler', __name__)
spider = GenericSpider()

# --- Helper Functions (Ported from FlaskProject(2)/app.py) ---

def _decode_html_bytes(raw: bytes) -> str:
    if not raw:
        return ""
    for enc in ["utf-8", "gb18030", "gbk"]:
        try:
            return raw.decode(enc)
        except Exception:
            continue
    return raw.decode("utf-8", errors="ignore")

def _parse_html_detail(soup):
    """解析HTML格式的详情页"""
    info = {
        "title": None,
        "author": None,
        "category": None,
        "status": None,
        "word_count": None,
        "last_update": None,
        "latest_chapter": None,
        "intro": None,
    }
    
    # 尝试提取书名
    title_tag = soup.find("h1")
    if title_tag:
        info["title"] = title_tag.get_text(strip=True)
    
    # 获取整个页面文本用于正则匹配
    page_text = soup.get_text()
    
    # 尝试从 info/meta 区域提取信息
    info_div = soup.find("div", class_="info") or soup.find("div", id="info")
    if not info_div:
        info_div = soup.find("div", class_=re.compile(r"info|detail|book", re.I))
    
    # 用于匹配的文本
    text_to_search = info_div.get_text() if info_div else page_text
    
    # 作者
    if not info["author"]:
        for pattern in [
            r"作者[：:]\s*(\S+)",
            r"作\s*者[：:]\s*([^\s\n<]+)",
        ]:
            match = re.search(pattern, text_to_search)
            if match:
                info["author"] = match.group(1).strip()
                break
    
    # 状态
    if not info["status"]:
        for pattern in [
            r"状态[：:]\s*(\S+)",
        ]:
            match = re.search(pattern, text_to_search)
            if match:
                info["status"] = match.group(1).strip()
                break
    
    # 更新时间
    if not info["last_update"]:
        for pattern in [
            r"更新[：:]\s*(\d{4}[-/]\d{1,2}[-/]\d{1,2}[\s\d:]*)",
        ]:
            match = re.search(pattern, text_to_search)
            if match:
                info["last_update"] = match.group(1).strip()
                break
    
    # 从面包屑导航提取分类
    if not info["category"]:
        pathname = soup.find("span", id="pathname")
        if pathname:
            text = pathname.get_text()
            parts = [p.strip() for p in text.split(">") if p.strip()]
            if len(parts) >= 2:
                category = parts[1].strip()
                if category and category not in ["首页", "笔趣阁", "小说", "目录"]:
                    info["category"] = category
        
        if not info["category"]:
            breadcrumb = soup.find("div", class_="con_top")
            if breadcrumb:
                links = breadcrumb.find_all("a")
                for link in links:
                    text = link.get_text(strip=True)
                    if text and text not in ["首页", "笔趣阁", "小说", "目录"]:
                        if info["title"] and info["title"] in text:
                            continue
                        info["category"] = text
                        break
    
    # 简介
    intro_div = soup.find("div", class_="intro")
    if intro_div:
        info["intro"] = intro_div.get_text(strip=True)[:500]
    
    return info

def _fetch_book_detail(book_url: str) -> dict:
    """从书籍详情页抓取完整信息"""
    
    # 如果是 bqg128.cc，尝试 bqg2193.cc
    if "bqg128.cc" in book_url:
        book_url = book_url.replace("bqg128.cc", "bqg2193.cc")
        print(f"[DEBUG] 替换域名，尝试URL: {book_url}")
    
    print(f"[DEBUG] 正在请求URL: {book_url}")
    
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
        "Accept": "application/json, text/javascript, */*; q=0.01",
        "X-Requested-With": "XMLHttpRequest",
    }
    
    # 重试机制
    for attempt in range(3):
        try:
            print(f"[DEBUG] 尝试第 {attempt + 1} 次请求...")
            resp = requests.get(book_url, headers=headers, timeout=10, verify=False)
            resp.encoding = resp.apparent_encoding or "utf-8"
            
            # 尝试解析JSON
            try:
                data = resp.json()
                print(f"[DEBUG] 成功解析JSON")
                
                info = {
                    "title": data.get("title"),
                    "author": data.get("author"),
                    "category": data.get("sortname"),  # sortname 对应分类
                    "status": data.get("full"),  # full 对应状态
                    "word_count": None,  # JSON中没有字数
                    "last_update": data.get("lastupdate"),
                    "latest_chapter": data.get("lastchapter"),
                    "intro": data.get("intro"),
                }
                
                # 如果JSON中没有分类，尝试从网页面包屑获取
                if not info["category"]:
                    # 从API URL提取book_id，构造网页URL
                    book_id_match = re.search(r'id=(\d+)', book_url)
                    if book_id_match:
                        web_book_id = book_id_match.group(1)
                        web_url = f"https://www.bqg2193.cc/book/{web_book_id}/"
                        try:
                            web_resp = requests.get(web_url, headers=headers, timeout=10, verify=False)
                            web_resp.encoding = web_resp.apparent_encoding or "utf-8"
                            from bs4 import BeautifulSoup
                            soup = BeautifulSoup(web_resp.text, "html.parser")
                            
                            pathname = soup.find("span", id="pathname")
                            if pathname:
                                text = pathname.get_text()
                                parts = [p.strip() for p in text.split(">") if p.strip()]
                                if len(parts) >= 2:
                                    category = parts[1].strip()
                                    if category and category not in ["首页", "笔趣阁", "小说", "目录"]:
                                        info["category"] = category
                        except Exception as e:
                            print(f"[DEBUG] 从网页获取分类失败: {e}")
                
                return info
                
            except json.JSONDecodeError:
                print("[DEBUG] 不是JSON格式，尝试HTML解析")
                # 如果不是JSON，回退到HTML解析
                from bs4 import BeautifulSoup
                soup = BeautifulSoup(resp.text, "html.parser")
                return _parse_html_detail(soup)
                
        except requests.exceptions.Timeout:
            print(f"[DEBUG] 请求超时，第 {attempt + 1} 次")
            if attempt < 2:
                time.sleep(1)
                continue
            return None
        except Exception as e:
            print(f"[DEBUG] 请求失败: {e}")
            return None
    
    return None


def _fetch_apibi_book_raw(book_id: str):
    """请求 apibi 书籍接口原始 JSON，用于获取总章数（postid）等。"""
    try:
        url = f"https://apibi.cc/api/book?id={book_id}"
        resp = requests.get(
            url,
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"},
            timeout=10,
        )
        data = resp.json() if resp.ok else None
        return data if isinstance(data, dict) else None
    except Exception as e:
        print(f"[DEBUG] 获取 apibi 书籍原始数据失败: {e}")
        return None


# --- Routes ---

@crawler_bp.route("/debug/book/<int:book_id>", methods=["GET"])
def debug_book_route(book_id):
    """
    Frontend expects /debug/book/<id> to verify book details.
    Accepts either database book id or source (apibi) book id:
    - If book exists in DB: use its source_url to fetch live data.
    - If not in DB: treat book_id as source id and fetch from apibi API.
    """
    try:
        book = get_book(book_id)
        if book:
            source_url = book.get("source_url")
            if not source_url:
                return jsonify({"error": "该书籍没有来源URL"}), 400
            book_url = source_url
        else:
            # 书籍未入库：将 book_id 视为来源站书籍ID，直接请求 apibi 接口
            book_url = f"https://apibi.cc/api/book?id={book_id}"
        
        fetched_info = _fetch_book_detail(book_url)
        return jsonify({
            "db_data": book if book else None,
            "parsed_data": fetched_info if fetched_info else {}
        })
    except Exception as e:
        import traceback
        return jsonify({"error": str(e), "traceback": traceback.format_exc()}), 500


@crawler_bp.route("/download_chapters", methods=["GET"])
def download_chapters():
    """
    Enhanced download_chapters with crawling support.
    """
    start_time = time.time()
    book_id = request.args.get("book_id")
    start = request.args.get("start", "1")
    end = request.args.get("end", "10")
    merge = request.args.get("merge", "false").lower() == "true"
    book_title = request.args.get("book_title", f"书籍_{book_id}")
    
    if not book_id:
        return jsonify({"error": "缺少 book_id 参数"}), 400
    
    try:
        start_num = int(start)
        end_num = int(end)
        
        if start_num > end_num:
            return jsonify({"error": "起始章节不能大于结束章节"}), 400
        
        if end_num - start_num > 100:
            return jsonify({"error": "一次最多下载100章"}), 400
        
        # Use absolute path to match files.py
        chapters_dir = r"C:\NovelDownloads"
        if not os.path.exists(chapters_dir):
            os.makedirs(chapters_dir)
        
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        }
        
        book_url = f"https://apibi.cc/api/book?id={book_id}"
        
        # 先获取书籍详情（包括分类）
        print(f"正在获取书籍详情...")
        fetched_info = _fetch_book_detail(book_url)
        
        novel_dict = {
            "title": book_title,
            "author": None,
            "category": None,
            "status": None,
            "word_count": None,
            "last_update": None,
            "latest_chapter": None,
            "intro": None,
        }

        if fetched_info and any(fetched_info.get(k) for k in ["author", "category", "status"]):
            novel_dict.update({
                "title": fetched_info.get("title") or book_title,
                "author": fetched_info.get("author"),
                "category": fetched_info.get("category"),
                "status": fetched_info.get("status"),
                "word_count": fetched_info.get("word_count"),
                "last_update": fetched_info.get("last_update"),
                "latest_chapter": fetched_info.get("latest_chapter"),
                "intro": fetched_info.get("intro"),
            })
            print(f"获取到书籍信息: 分类={novel_dict['category']}, 作者={novel_dict['author']}")
        else:
            print("未能获取书籍详情，使用默认值")
        
        try:
            int_book_id = int(book_id)
            db_book_id = upsert_book(book_url, novel_dict, book_id=int_book_id)
        except ValueError:
            db_book_id = upsert_book(book_url, novel_dict)

        print(f"书籍已创建/更新，数据库ID: {db_book_id}")
        
        chapters_data = []
        failed_chapters = []
        saved_to_db = 0
        
        # apibi 的 chapterid：1=最后一章，2=倒数第二章… 要下载「第1~10章」需请求 chapterid = (total-9)~total
        raw_book = _fetch_apibi_book_raw(book_id)
        total_chapters = None
        if raw_book is not None:
            for key in ("postid", "total", "lastid"):
                val = raw_book.get(key)
                if val is not None:
                    try:
                        total_chapters = int(val)
                        if total_chapters > 0:
                            break
                    except (TypeError, ValueError):
                        pass
        if total_chapters and total_chapters >= end_num:
            api_start = total_chapters - end_num + 1
            api_end = total_chapters - start_num + 1
            chapter_id_range = range(api_start, api_end + 1)
            print(f"apibi 总章数 {total_chapters}，用户范围 {start_num}-{end_num} 映射为 API chapterid {api_start}-{api_end}")
        else:
            chapter_id_range = range(start_num, end_num + 1)
        
        for idx, chapter_id in enumerate(chapter_id_range):
            try:
                api_url = f"https://apibi.cc/api/chapter?id={book_id}&chapterid={chapter_id}"
                print(f"正在爬取第 {chapter_id} 章...")
                
                resp = requests.get(api_url, headers=headers, timeout=30)
                try:
                    data = resp.json()
                except Exception:
                    data = {}

                if data and data.get("txt"):
                    # 用户看到的章节序号（第1章、第2章…）
                    display_num = start_num + idx
                    chapter_info = {
                        "id": chapter_id,
                        "title": data.get("chaptername", f"第{display_num}章"),
                        "content": data.get("txt", "")
                    }
                    chapters_data.append(chapter_info)
                    
                    try:
                        upsert_chapter(
                            book_id=db_book_id,
                            chapter_number=display_num,
                            title=chapter_info["title"],
                            content=chapter_info["content"]
                        )
                        saved_to_db += 1
                        print(f"  第 {display_num} 章已存入数据库: {chapter_info['title']}")
                    except Exception as e:
                        print(f"  保存章节到数据库失败: {chapter_info['title']} - {e}")
                else:
                    failed_chapters.append(start_num + idx)
                    print(f"  第 {start_num + idx} 章无内容")
            except Exception as e:
                failed_chapters.append(start_num + idx)
                print(f"  第 {start_num + idx} 章爬取失败: {e}")
                continue
        
        if not chapters_data:
            return jsonify({"error": "没有成功下载任何章节"}), 400
        
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        def safe_filename(s):
            return s.replace("/", "_").replace("\\", "_").replace(":", "_").replace("*", "_").replace("?", "_").replace("\"", "_").replace("<", "_").replace(">", "_").replace("|", "_")

        if merge:
            safe_title = safe_filename(book_title)
            filename = f"{safe_title}_chapters_{start_num}-{end_num}_{timestamp}.txt"
            filepath = os.path.join(chapters_dir, filename)
            
            with open(filepath, 'w', encoding='utf-8') as f:
                f.write(f"{'='*60}\n")
                f.write(f"书籍: {book_title}\n")
                f.write(f"书籍ID: {book_id}\n")
                f.write(f"章节范围: {start_num} - {end_num}\n")
                f.write(f"{'='*60}\n\n")
                
                for chapter in chapters_data:
                    f.write(f"\n\n{'='*60}\n")
                    f.write(f"{chapter['title']}\n")
                    f.write(f"{'='*60}\n\n")
                    
                    paragraphs = chapter['content'].split('\n')
                    for para in paragraphs:
                        para = para.strip()
                        if para:
                            f.write(f"    {para}\n\n")
            
            # 记录下载日志
            try:
                file_size = os.path.getsize(filepath)
                download_duration = time.time() - start_time
                user_id = session.get("user_id")
                add_download_log(
                    user_id=user_id,
                    book_id=db_book_id,
                    chapter_start=start_num,
                    chapter_end=end_num,
                    total_chapters=len(chapters_data) + len(failed_chapters),
                    success_count=len(chapters_data),
                    failed_count=len(failed_chapters),
                    file_format="txt",
                    file_size=file_size,
                    download_time=download_duration
                )
            except Exception as e:
                print(f"[ERROR] 记录下载日志失败: {e}")

            return jsonify({
                "success": True,
                "filename": filename,
                "download_url": f"/download_file?filename={filename}&dir=chapters",
                "total": len(chapters_data),
                "failed": len(failed_chapters),
                "failed_chapters": failed_chapters,
                "merged": True,
                "saved_to_db": saved_to_db,
                "db_book_id": db_book_id
            })
        else:
            filenames = []
            for chapter in chapters_data:
                safe_title = safe_filename(chapter['title'])
                filename = f"{safe_title}.txt"
                filepath = os.path.join(chapters_dir, filename)
                
                with open(filepath, 'w', encoding='utf-8') as f:
                    f.write(f"{'='*60}\n")
                    f.write(f"{chapter['title']}\n")
                    f.write(f"{'='*60}\n\n")
                    
                    paragraphs = chapter['content'].split('\n')
                    for para in paragraphs:
                        para = para.strip()
                        if para:
                            f.write(f"    {para}\n\n")
                    
                    f.write(f"\n{'='*60}\n")
                    f.write(f"字数：{len(chapter['content'])} 字\n")
                    f.write(f"{'='*60}\n")
                
                filenames.append(filename)
            
            # 记录下载日志
            try:
                total_size = sum(os.path.getsize(os.path.join(chapters_dir, f)) for f in filenames)
                download_duration = time.time() - start_time
                user_id = session.get("user_id")
                add_download_log(
                    user_id=user_id,
                    book_id=db_book_id,
                    chapter_start=start_num,
                    chapter_end=end_num,
                    total_chapters=len(chapters_data) + len(failed_chapters),
                    success_count=len(chapters_data),
                    failed_count=len(failed_chapters),
                    file_format="txt",
                    file_size=total_size,
                    download_time=download_duration
                )
            except Exception as e:
                print(f"[ERROR] 记录下载日志失败: {e}")

            return jsonify({
                "success": True,
                "filenames": filenames,
                "download_url": f"/download_file?filename={filenames[0]}&dir=chapters" if filenames else "",
                "total": len(chapters_data),
                "failed": len(failed_chapters),
                "failed_chapters": failed_chapters,
                "merged": False,
                "saved_to_db": saved_to_db,
                "db_book_id": db_book_id
            })
    except Exception as e:
        import traceback
        return jsonify({"error": str(e), "traceback": traceback.format_exc()}), 500
