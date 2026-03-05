from flask import Blueprint, request, jsonify, session, Response
from db import get_connection, list_favorites, is_favorite, add_favorite, remove_favorite, get_book
import re
import io
import csv
from typing import Dict, Any, List

user_api_bp = Blueprint('user_api', __name__)

@user_api_bp.route("/api/me", methods=["GET"])
def api_me():
    user_id = session.get("user_id")
    username = session.get("username")
    role = session.get("role", "user")
    if not user_id:
        return jsonify({"logged_in": False}), 200
    return jsonify({
        "logged_in": True, 
        "user_id": user_id, 
        "username": username, 
        "role": role,
        "is_admin": role == "admin"
    }), 200

@user_api_bp.route("/api/books", methods=["GET"])
def api_books():
    try:
        user_id = session.get("user_id", 0)  # 0表示匿名用户
        page = int(request.args.get("page", "1"))
        per_page = int(request.args.get("per_page", "20"))
        keyword = request.args.get("keyword", "").strip()
    except Exception:
        return jsonify({"error": "参数错误"}), 400
    
    conn = get_connection()
    cur = conn.cursor()
    
    # 检查是否为管理员
    is_admin = False
    if user_id:
        cur.execute("SELECT role FROM users WHERE id = %s", (user_id,))
        user = cur.fetchone()
        is_admin = user and user.get("role") == "admin"
    
    # 管理员显示所有书籍，普通用户只显示自己的书
    base_query = """
        SELECT id, source_url, title, author, category, status,
               word_count, last_update, latest_chapter, created_at, updated_at
        FROM books
    """
    
    params = []
    conditions = []
    
    if not (user_id == 0 or is_admin):
        conditions.append("user_id = %s")
        params.append(user_id)
        
    if keyword:
        conditions.append("(title LIKE %s OR author LIKE %s)")
        search_param = f"%{keyword}%"
        params.extend([search_param, search_param])
        
    where_clause = "WHERE " + " AND ".join(conditions) if conditions else ""
    
    # 获取总数
    count_sql = f"SELECT COUNT(*) as total FROM books {where_clause}"
    cur.execute(count_sql, tuple(params))
    total = cur.fetchone()["total"]
    
    # 获取数据
    offset = (page - 1) * per_page
    data_sql = f"{base_query} {where_clause} ORDER BY updated_at DESC LIMIT %s OFFSET %s"
    cur.execute(data_sql, tuple(params + [per_page, offset]))
    
    rows = cur.fetchall()
    books = [dict(row) for row in rows]

    for book in books:
        cur.execute("SELECT COUNT(*) as total FROM chapters WHERE book_id = %s", (book["id"],))
        book["chapter_count"] = cur.fetchone()["total"]

    conn.close()

    total_pages = (total + per_page - 1) // per_page

    return jsonify({
        "items": books,
        "total": total,
        "page": page,
        "per_page": per_page,
        "total_pages": total_pages
    })

@user_api_bp.route("/api/favorites", methods=["GET"])
def api_get_favorites():
    """获取收藏列表"""
    user_id = session.get("user_id")
    
    if not user_id:
        return jsonify({"error": "未登录", "need_login": True}), 401
    
    try:
        user_id_int = int(user_id)
        favorites = list_favorites(user_id_int)
        return jsonify({"favorites": favorites, "total": len(favorites)})
    except Exception as e:
        import traceback
        return jsonify({"error": f"获取收藏失败: {str(e)}", "traceback": traceback.format_exc()}), 500

@user_api_bp.route("/api/favorites/add", methods=["POST"])
def api_add_favorite():
    """添加收藏"""
    user_id = session.get("user_id")
    data = request.get_json(silent=True) or {}
    book_id = data.get("book_id")

    if not user_id:
        return jsonify({"error": "未登录", "need_login": True}), 401

    if not book_id:
        return jsonify({"error": "缺少 book_id"}), 400

    try:
        book_id_int = int(book_id)
        user_id_int = int(user_id)
    except Exception:
        return jsonify({"error": "参数格式错误"}), 400

    # 检查书籍是否存在
    book = get_book(book_id_int)
    if not book:
        return jsonify({"error": "书籍不存在"}), 404

    try:
        if is_favorite(user_id_int, book_id_int):
            return jsonify({"success": True, "added": False, "book_id": book_id_int, "message": "已在收藏列表中"})

        success = add_favorite(user_id_int, book_id_int)
        return jsonify({"success": True, "added": bool(success), "book_id": book_id_int})
    except Exception as e:
        import traceback
        return jsonify({"error": f"操作失败: {str(e)}", "traceback": traceback.format_exc()}), 500

@user_api_bp.route("/api/favorites/remove", methods=["POST"])
def api_remove_favorite():
    """移除收藏"""
    user_id = session.get("user_id")
    data = request.get_json(silent=True) or {}
    book_id = data.get("book_id")

    if not user_id:
        return jsonify({"error": "未登录", "need_login": True}), 401

    if not book_id:
        return jsonify({"error": "缺少 book_id"}), 400

    try:
        book_id_int = int(book_id)
        user_id_int = int(user_id)
    except Exception:
        return jsonify({"error": "参数格式错误"}), 400

    try:
        success = remove_favorite(user_id_int, book_id_int)
        return jsonify({"success": True, "removed": bool(success), "book_id": book_id_int})
    except Exception as e:
        import traceback
        return jsonify({"error": f"操作失败: {str(e)}", "traceback": traceback.format_exc()}), 500

@user_api_bp.route("/api/favorites/check", methods=["GET"])
def api_check_favorite():
    """检查收藏状态"""
    user_id = session.get("user_id")
    book_id = request.args.get("book_id")
    
    if not user_id:
        return jsonify({"error": "未登录", "need_login": True}), 401
        
    if not book_id:
        return jsonify({"error": "缺少 book_id"}), 400

    try:
        book_id_int = int(book_id)
        user_id_int = int(user_id)
    except Exception:
        return jsonify({"error": "参数格式错误"}), 400

    try:
        fav = is_favorite(user_id_int, book_id_int)
        return jsonify({"is_favorite": bool(fav), "book_id": book_id_int})
    except Exception as e:
        import traceback
        return jsonify({"error": f"操作失败: {str(e)}", "traceback": traceback.format_exc()}), 500

@user_api_bp.route("/analyze/categories", methods=["GET"])
def analyze_categories():
    try:
        user_id = session.get("user_id")
        conn = get_connection()
        try:
            cur = conn.cursor()
            cur.execute("""
                SELECT category, COUNT(*) as count
                FROM books
                WHERE user_id = %s AND category IS NOT NULL AND category != ''''
                GROUP BY category
                ORDER BY count DESC, category ASC
            """, (user_id,))
            categories = []
            for row in cur.fetchall():
                categories.append({"name": row["category"], "count": row["count"]})
            return jsonify({"categories": categories})
        finally:
            conn.close()
    except Exception as e:
        import traceback
        return jsonify({"error": str(e), "traceback": traceback.format_exc()}), 500

@user_api_bp.route("/analyze/category", methods=["GET"])
def analyze_category():
    """分析指定分类的书籍"""
    try:
        user_id = session.get("user_id") or 0
        category = request.args.get("category", "").strip()
        limit = int(request.args.get("limit", "50"))
        
        if not category:
            return jsonify({"error": "请指定分类名称"}), 400
        
        conn = get_connection()
        try:
            cur = conn.cursor()
            
            # 先测试查询：检查数据库中是否有章节数据
            cur.execute("""
                SELECT 
                    COUNT(DISTINCT c.id) as total_chapters,
                    COUNT(DISTINCT cc.chapter_id) as chapters_with_content,
                    COALESCE(SUM(cc.char_count), 0) as total_chars_in_db
                FROM chapters c
                INNER JOIN books b ON c.book_id = b.id
                LEFT JOIN chapter_contents cc ON c.id = cc.chapter_id
                WHERE b.user_id = %s
                LIMIT 1
            """, (user_id,))
            test_stats = cur.fetchone()
            
            # 获取该分类的书籍列表
            cur.execute("""
                SELECT 
                    b.*,
                    COUNT(c.id) as chapter_count,
                    COALESCE(SUM(cc.char_count), 0) as total_chars
                FROM books b
                LEFT JOIN chapters c ON b.id = c.book_id
                LEFT JOIN chapter_contents cc ON c.id = cc.chapter_id
                WHERE b.user_id = %s AND (b.category = %s OR (%s = ''未分类'' AND (b.category IS NULL OR b.category = '''')))
                GROUP BY b.id
                ORDER BY b.id DESC
                LIMIT %s
            """, (user_id, category, category, limit))
            
            books = []
            for row in cur.fetchall():
                book = dict(row)
                total_chars = book.get("total_chars") or 0
                chapter_count = book.get("chapter_count") or 0
                # 联表有数据时优先用联表字数
                if total_chars and int(total_chars) > 0:
                    book["word_count"] = int(total_chars)
                else:
                    book["word_count"] = int(book.get("word_count") or 0)
                # 联表无章节时用书籍元数据：从 latest_chapter 解析章节数
                if not chapter_count and book.get("latest_chapter"):
                    match = re.search(r"第\s*(\d+)\s*章", (book.get("latest_chapter") or "") or "")
                    if match:
                        book["chapter_count"] = int(match.group(1))
                books.append(book)
            
            book_ids = [b["id"] for b in books]
            
            # 统计信息仅基于上面取到的前 limit 本书（无书则全为0）
            if not book_ids:
                stats = {
                    "total_books": 0, "completed_books": 0, "ongoing_books": 0,
                    "total_chapters": 0, "total_chars": 0, "avg_chars_per_chapter": 0
                }
            else:
                placeholders = ",".join(["%s"] * len(book_ids))
                cur.execute("""
                    SELECT 
                        COUNT(DISTINCT b.id) as total_books,
                        COUNT(DISTINCT CASE WHEN b.status = ''完结'' THEN b.id END) as completed_books,
                        COUNT(DISTINCT CASE WHEN b.status = ''连载中'' THEN b.id END) as ongoing_books,
                        COUNT(DISTINCT c.id) as total_chapters,
                        COALESCE(SUM(cc.char_count), 0) as total_chars,
                        COALESCE(AVG(cc.char_count), 0) as avg_chars_per_chapter
                    FROM books b
                    LEFT JOIN chapters c ON b.id = c.book_id
                    LEFT JOIN chapter_contents cc ON c.id = cc.chapter_id
                    WHERE b.user_id = %s AND b.id IN (""" + placeholders + """)
                """, (user_id, *book_ids))
                stats = cur.fetchone()
            
            # 联表无章节/字数时，用书籍元数据回退：从上面 books 列表汇总
            total_chars_val = stats["total_chars"] or 0
            total_chapters_val = stats["total_chapters"] or 0
            if total_chars_val == 0 or total_chapters_val == 0:
                fallback_chars = sum(int(b.get("word_count") or 0) for b in books)
                fallback_chapters = sum(int(b.get("chapter_count") or 0) for b in books)
                if total_chars_val == 0:
                    total_chars_val = fallback_chars
                if total_chapters_val == 0:
                    total_chapters_val = fallback_chapters
            avg_chars_val = int(stats["avg_chars_per_chapter"]) if stats["avg_chars_per_chapter"] else 0
            if avg_chars_val == 0 and total_chapters_val > 0 and total_chars_val > 0:
                avg_chars_val = total_chars_val // total_chapters_val
            return jsonify({
                "category": category,
                "books": books,
                "stats": {
                    "total_books": stats["total_books"],
                    "completed_books": stats["completed_books"],
                    "ongoing_books": stats["ongoing_books"],
                    "total_chapters": total_chapters_val,
                    "total_chars": total_chars_val,
                    "total_words": total_chars_val,
                    "avg_chars_per_chapter": avg_chars_val,
                    "avg_words": avg_chars_val
                },
                "debug": {
                    "global_chapters": test_stats["total_chapters"],
                    "chapters_with_content": test_stats["chapters_with_content"],
                    "global_chars": test_stats["total_chars_in_db"],
                    "category_books_count": len(books)
                }
            })
        finally:
            conn.close()
    except Exception as e:
        import traceback
        return jsonify({"error": str(e), "traceback": traceback.format_exc()}), 500

@user_api_bp.route("/analyze/basic", methods=["GET"])
def analyze_basic():
    try:
        user_id = session.get("user_id")
        limit = request.args.get("limit", "50")
        all_categories = (request.args.get("all_categories", "false").lower() == "true")
        try:
            limit_int = int(limit)
        except ValueError:
            limit_int = 50
        if limit_int <= 0:
            limit_int = 50
        per_category_limit = min(limit_int, 50)  # 全部分类时每个分类最多50本

        conn = get_connection()
        try:
            cur = conn.cursor()

            if not all_categories:
                # 单次分析：全局前 limit 本
                cur.execute("""
                    SELECT b.id, b.source_url, b.title, b.author, b.category, b.status,
                           b.word_count, b.last_update, b.latest_chapter, b.created_at, b.updated_at,
                           COUNT(c.id) as chapter_count,
                           SUM(cc.char_count) as total_chars
                    FROM books b
                    LEFT JOIN chapters c ON b.id = c.book_id
                    LEFT JOIN chapter_contents cc ON c.id = cc.chapter_id
                    WHERE b.user_id = %s
                    GROUP BY b.id
                    ORDER BY b.updated_at DESC
                    LIMIT %s
                """, (user_id, limit_int))
                books = []
                for row in cur.fetchall():
                    book_dict = dict(row)
                    actual_chars = book_dict.get("total_chars") or 0
                    if actual_chars > 0:
                        book_dict["word_count"] = actual_chars
                    books.append(book_dict)
                return jsonify({"books": books, "total": len(books), "limit": limit_int})

            # 全部分类：每个分类取前 per_category_limit 本
            cur.execute("""
                SELECT category FROM books
                WHERE user_id = %s AND COALESCE(category, '''') != ''''
                GROUP BY category
                ORDER BY COUNT(*) DESC
            """, (user_id,))
            category_names = [row["category"] for row in cur.fetchall()]
            category_names = [c or "未分类" for c in category_names]
            if not category_names:
                category_names = ["未分类"]

            categories: Dict[str, Dict[str, Any]] = {}
            total_books = 0
            for cat in category_names:
                cur.execute("""
                    SELECT b.id, b.source_url, b.title, b.author, b.category, b.status,
                           b.word_count, b.last_update, b.latest_chapter, b.created_at, b.updated_at,
                           COUNT(c.id) as chapter_count,
                           SUM(cc.char_count) as total_chars
                    FROM books b
                    LEFT JOIN chapters c ON b.id = c.book_id
                    LEFT JOIN chapter_contents cc ON c.id = cc.chapter_id
                    WHERE b.user_id = %s AND (b.category = %s OR (%s = ''未分类'' AND (b.category IS NULL OR b.category = '''')))
                    GROUP BY b.id
                    ORDER BY b.updated_at DESC
                    LIMIT %s
                """, (user_id, cat, cat, per_category_limit))
                cat_books = []
                for row in cur.fetchall():
                    book_dict = dict(row)
                    actual_chars = book_dict.get("total_chars") or 0
                    if actual_chars > 0:
                        book_dict["word_count"] = int(actual_chars)
                    else:
                        book_dict["word_count"] = int(book_dict.get("word_count") or 0)
                    if not (book_dict.get("chapter_count") or 0) and book_dict.get("latest_chapter"):
                        match = re.search(r"第\s*(\d+)\s*章", (book_dict.get("latest_chapter") or "") or "")
                        if match:
                            book_dict["chapter_count"] = int(match.group(1))
                    cat_books.append(book_dict)
                categories[cat] = {"books": cat_books, "total": len(cat_books)}
                total_books += len(cat_books)

            return jsonify({
                "all_categories": True,
                "categories": categories,
                "limit": per_category_limit,
                "total_books": total_books
            })
        finally:
            conn.close()
    except Exception as e:
        import traceback
        return jsonify({"error": str(e), "traceback": traceback.format_exc()}), 500


# 导出字段白名单（与前端 export.html 一致）
EXPORT_FIELD_NAMES = [
    "title", "author", "category", "status", "word_count",
    "last_update", "latest_chapter", "source_url"
]

@user_api_bp.route("/export/books", methods=["GET"])
def export_books():
    """导出书籍列表为 CSV 或 Excel。GET: scope=all|latest20|latest50|latest100, format=csv|xlsx, fields=title,author,... , limit=0(不限制)
    字数和章节数通过联合 chapters 和 chapter_contents 表实时统计"""
    scope = request.args.get("scope", "all").strip().lower()
    fmt = request.args.get("format", "csv").strip().lower()
    fields_param = request.args.get("fields", "").strip()
    try:
        limit = int(request.args.get("limit", "0"))
    except ValueError:
        limit = 0

    if fmt not in ("csv", "xlsx"):
        return jsonify({"error": "format 仅支持 csv 或 xlsx"}), 400

    # 解析导出字段
    if fields_param:
        requested = [f.strip().lower() for f in fields_param.split(",") if f.strip()]
        fields = [f for f in requested if f in EXPORT_FIELD_NAMES]
    else:
        fields = list(EXPORT_FIELD_NAMES)
    if not fields:
        return jsonify({"error": "请至少选择一个有效导出字段"}), 400

    # 范围限制
    if scope == "latest20":
        row_limit = 20
    elif scope == "latest50":
        row_limit = 50
    elif scope == "latest100":
        row_limit = 100
    else:
        row_limit = limit if limit > 0 else 999999
    if limit > 0 and scope == "all":
        row_limit = min(row_limit, limit)

    conn = get_connection()
    try:
        cur = conn.cursor()
        
        # 联合 chapters 和 chapter_contents 表统计实际章节数和字数
        sql = """
            SELECT 
                b.id,
                b.title,
                b.author,
                b.category,
                b.status,
                COALESCE(SUM(cc.char_count), 0) as word_count,
                b.last_update,
                b.latest_chapter,
                b.source_url,
                COUNT(c.id) as chapter_count
            FROM books b
            LEFT JOIN chapters c ON b.id = c.book_id
            LEFT JOIN chapter_contents cc ON c.id = cc.chapter_id
            GROUP BY b.id
            ORDER BY b.updated_at DESC
            LIMIT %s
        """
        cur.execute(sql, (row_limit,))
        rows = cur.fetchall()
        books = []
        for row in rows:
            book = dict(row)
            # 如果联表统计的字数为0，回退使用books表中的word_count
            if not book.get('word_count') and 'word_count' in book:
                book['word_count'] = 0
            books.append(book)
    finally:
        conn.close()

    if not books:
        return jsonify({"error": "没有可导出的书籍数据"}), 404

    headers = fields

    if fmt == "csv":
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(headers)
        for b in books:
            row = [str(b.get(h, "")).replace("\n", " ").replace("\r", "") for h in headers]
            writer.writerow(row)
        body = buf.getvalue().encode("utf-8-sig")
        filename = "books_export.csv"
        return Response(
            body,
            mimetype="text/csv; charset=utf-8",
            headers={
                "Content-Disposition": f"attachment; filename={filename}",
                "Cache-Control": "no-cache",
            },
        )

    try:
        from openpyxl import Workbook
    except ImportError:
        return jsonify({"error": "未安装 openpyxl，无法导出 Excel"}), 500
    wb = Workbook()
    ws = wb.active
    ws.title = "books"
    ws.append(headers)
    for b in books:
        row = [b.get(h, "") for h in headers]
        ws.append(row)
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    filename = "books_export.xlsx"
    return Response(
        buf.getvalue(),
        mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": f"attachment; filename={filename}",
            "Cache-Control": "no-cache",
        },
    )
