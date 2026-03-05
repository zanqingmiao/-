"""
MySQL数据库操作模块
"""
import os
import pymysql
from datetime import datetime
import json
from typing import Any, Dict, Iterable, List, Optional, Tuple
from config import MYSQL_CONFIG


def _utc_now_iso() -> str:
    return datetime.utcnow().isoformat(timespec="seconds")


def get_connection() -> pymysql.Connection:
    """获取MySQL数据库连接"""
    try:
        conn = pymysql.connect(
            host=MYSQL_CONFIG['host'],
            port=MYSQL_CONFIG['port'],
            user=MYSQL_CONFIG['user'],
            password=MYSQL_CONFIG['password'],
            database=MYSQL_CONFIG['database'],
            charset=MYSQL_CONFIG['charset'],
            autocommit=MYSQL_CONFIG['autocommit'],
            cursorclass=pymysql.cursors.DictCursor
        )
        return conn
    except Exception as e:
        print(f"MySQL连接失败: {e}")
        raise


def get_system_settings_dict() -> Dict[str, Any]:
    """获取所有系统设置，返回字典格式"""
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT setting_key, setting_value FROM system_settings")
        rows = cur.fetchall()
        
        # 默认设置
        settings = {
            "site_title": "小说管理系统",
            "site_description": "基于Flask的现代小说管理与分析平台",
            "contact_email": "admin@example.com",
            "items_per_page": 20,
            "allow_registration": True,
            "maintenance_mode": False
        }
        
        # 覆盖数据库设置
        for row in rows:
            key = row['setting_key']
            val = row['setting_value']
            
            # 类型转换
            if val == "true": val = True
            elif val == "false": val = False
            elif val.isdigit(): val = int(val)
            
            settings[key] = val
            
        return settings
    except Exception as e:
        print(f"获取系统设置失败: {e}")
        return {}
    finally:
        conn.close()


def init_db() -> None:
    """初始化MySQL数据库表结构"""
    conn = get_connection()
    try:
        cur = conn.cursor()
        
        # 创建用户表
        cur.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INT AUTO_INCREMENT PRIMARY KEY,
                username VARCHAR(255) UNIQUE NOT NULL,
                password_hash TEXT NOT NULL,
                email VARCHAR(255) UNIQUE,
                role VARCHAR(50) NOT NULL DEFAULT 'user',
                status VARCHAR(50) NOT NULL DEFAULT 'active',
                avatar_url TEXT,
                bio TEXT,
                last_login_at DATETIME,
                login_count INT NOT NULL DEFAULT 0,
                created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                INDEX idx_username (username),
                INDEX idx_email (email),
                INDEX idx_role (role),
                INDEX idx_status (status)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
        """)
        
        # 创建书籍表
        cur.execute("""
            CREATE TABLE IF NOT EXISTS books (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT,
                source_url TEXT NOT NULL,
                title VARCHAR(500) NOT NULL,
                author VARCHAR(255),
                category VARCHAR(100),
                status VARCHAR(50),
                word_count BIGINT,
                last_update VARCHAR(100),
                latest_chapter TEXT,
                intro TEXT,
                created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                INDEX idx_user_id (user_id),
                INDEX idx_title (title(100)),
                INDEX idx_author (author),
                INDEX idx_category (category),
                INDEX idx_status (status),
                INDEX idx_word_count (word_count),
                INDEX idx_created_at (created_at),
                INDEX idx_updated_at (updated_at),
                FULLTEXT idx_search (title, author, intro)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
        """)
        
        # 为历史库/旧结构做兼容迁移：确保 books.user_id 存在并将旧数据归属到指定用户
        cur.execute("""
            SELECT COUNT(*) AS cnt
            FROM information_schema.COLUMNS
            WHERE TABLE_SCHEMA = DATABASE()
              AND TABLE_NAME = 'books'
              AND COLUMN_NAME = 'user_id'
        """)
        col_exists = (cur.fetchone() or {}).get('cnt', 0) > 0
        if not col_exists:
            cur.execute("ALTER TABLE books ADD COLUMN user_id INT NULL AFTER id")
            cur.execute("CREATE INDEX idx_user_id ON books (user_id)")

        # 将 user_id 为空的历史书籍归属到默认用户（你指定为 1，可通过环境变量覆盖）
        default_owner_id = int(os.getenv('DEFAULT_BOOK_OWNER_USER_ID', '1') or '1')
        cur.execute("UPDATE books SET user_id = %s WHERE user_id IS NULL", (default_owner_id,))
        
        # 创建章节基本信息表（如果不存在）
        cur.execute("""
            CREATE TABLE IF NOT EXISTS chapters (
                id INT AUTO_INCREMENT PRIMARY KEY,
                book_id INT NOT NULL,
                chapter_number INT NOT NULL,
                title VARCHAR(500) NOT NULL,
                created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                FOREIGN KEY (book_id) REFERENCES books(id) ON DELETE CASCADE,
                INDEX idx_book_id (book_id),
                INDEX idx_chapter_number (chapter_number),
                INDEX idx_title (title(100)),
                UNIQUE KEY uk_book_chapter (book_id, chapter_number)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
        """)
        
        # 创建章节内容表（如果不存在）
        cur.execute("""
            CREATE TABLE IF NOT EXISTS chapter_contents (
                chapter_id INT PRIMARY KEY,
                content LONGTEXT,
                char_count INT DEFAULT 0,
                word_count INT DEFAULT 0,
                FOREIGN KEY (chapter_id) REFERENCES chapters(id) ON DELETE CASCADE
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
        """)
        
        # 创建收藏表
        cur.execute("""
            CREATE TABLE IF NOT EXISTS favorites (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT NOT NULL DEFAULT 0,
                book_id INT NOT NULL,
                created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (book_id) REFERENCES books(id) ON DELETE CASCADE,
                UNIQUE KEY uk_user_book (user_id, book_id),
                INDEX idx_user_id (user_id),
                INDEX idx_book_id (book_id),
                INDEX idx_created_at (created_at)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
        """)
        
        # 创建用户事件表
        cur.execute("""
            CREATE TABLE IF NOT EXISTS user_events (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT,
                event_type VARCHAR(100) NOT NULL,
                meta JSON,
                ip VARCHAR(45),
                user_agent TEXT,
                created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL,
                INDEX idx_user_id (user_id),
                INDEX idx_event_type (event_type),
                INDEX idx_created_at (created_at)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
        """)
        
        # 创建下载日志表
        cur.execute("""
            CREATE TABLE IF NOT EXISTS download_logs (
                id INT AUTO_INCREMENT PRIMARY KEY,
                user_id INT,
                book_id INT,
                chapter_start INT NOT NULL,
                chapter_end INT NOT NULL,
                total_chapters INT NOT NULL,
                success_count INT NOT NULL DEFAULT 0,
                failed_count INT NOT NULL DEFAULT 0,
                file_format VARCHAR(20),
                file_size BIGINT,
                download_time DECIMAL(10,3),
                created_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE SET NULL,
                FOREIGN KEY (book_id) REFERENCES books(id) ON DELETE SET NULL,
                INDEX idx_user_id (user_id),
                INDEX idx_book_id (book_id),
                INDEX idx_created_at (created_at)
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
        """)
        
        # 创建系统设置表
        cur.execute("""
            CREATE TABLE IF NOT EXISTS system_settings (
                id INT AUTO_INCREMENT PRIMARY KEY,
                setting_key VARCHAR(100) UNIQUE NOT NULL,
                setting_value TEXT,
                description TEXT,
                updated_at DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
            ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci
        """)
        
        # 插入默认设置 (如果不存在)
        default_settings = [
            ('site_title', '小说阅读系统', '网站标题'),
            ('site_description', '提供优质小说在线阅读', '网站描述'),
            ('maintenance_mode', 'false', '维护模式 (true/false)'),
            ('allow_registration', 'true', '开放注册 (true/false)'),
            ('items_per_page', '20', '每页显示数量'),
            ('contact_email', 'admin@example.com', '联系邮箱')
        ]
        
        for key, value, desc in default_settings:
            cur.execute("""
                INSERT IGNORE INTO system_settings (setting_key, setting_value, description)
                VALUES (%s, %s, %s)
            """, (key, value, desc))
        
        conn.commit()
        print("MySQL数据库表结构初始化完成")
        
    except Exception as e:
        conn.rollback()
        print(f"初始化数据库失败: {e}")
        raise
    finally:
        conn.close()


def create_user(username: str, password_hash: str, email: Optional[str] = None, role: str = "user") -> int:
    """创建用户"""
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO users (username, password_hash, email, role, created_at)
            VALUES (%s, %s, %s, %s, %s)
        """, (username, password_hash, email, role, _utc_now_iso()))
        
        user_id = cur.lastrowid
        conn.commit()
        return user_id
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()


def get_user_by_username(username: str) -> Optional[Dict]:
    """根据用户名获取用户"""
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT * FROM users WHERE username = %s", (username,))
        return cur.fetchone()
    finally:
        conn.close()


def get_user_by_id(user_id: int) -> Optional[Dict]:
    """根据用户ID获取用户"""
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT * FROM users WHERE id = %s", (user_id,))
        return cur.fetchone()
    finally:
        conn.close()


def get_user_role(user_id: int) -> str:
    """获取用户角色"""
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT role FROM users WHERE id = %s", (user_id,))
        result = cur.fetchone()
        return result['role'] if result else 'user'
    finally:
        conn.close()


def update_user_login(user_id: int) -> None:
    """更新用户登录信息"""
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("""
            UPDATE users 
            SET last_login_at = %s, login_count = login_count + 1, updated_at = %s
            WHERE id = %s
        """, (_utc_now_iso(), _utc_now_iso(), user_id))
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()


def update_user_status(user_id: int, status: str) -> None:
    """更新用户状态"""
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("""
            UPDATE users 
            SET status = %s, updated_at = %s
            WHERE id = %s
        """, (status, _utc_now_iso(), user_id))
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()


def update_user_role(user_id: int, role: str) -> None:
    """更新用户角色"""
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("""
            UPDATE users 
            SET role = %s, updated_at = %s
            WHERE id = %s
        """, (role, _utc_now_iso(), user_id))
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()


def upsert_book(source_url: str, book_data: Dict[str, Any], book_id: Optional[int] = None) -> int:
    """插入或更新书籍信息"""
    conn = get_connection()
    try:
        cur = conn.cursor()
        
        # 如果指定了 book_id，优先使用该ID
        if book_id:
            # 检查该ID是否已存在
            cur.execute("SELECT id, user_id FROM books WHERE id = %s", (book_id,))
            if cur.fetchone():
                # 更新现有记录
                cur.execute("""
                    UPDATE books SET 
                        user_id = COALESCE(%s, user_id),
                        source_url = %s, title = %s, author = %s, category = %s, status = %s,
                        word_count = %s, last_update = %s, latest_chapter = %s,
                        intro = %s, updated_at = %s
                    WHERE id = %s
                """, (
                    book_data.get('user_id'),
                    source_url,
                    book_data.get('title'),
                    book_data.get('author'),
                    book_data.get('category'),
                    book_data.get('status'),
                    book_data.get('word_count'),
                    book_data.get('last_update'),
                    book_data.get('latest_chapter'),
                    book_data.get('intro'),
                    _utc_now_iso(),
                    book_id
                ))
                conn.commit()
                return book_id
            
            # ID不存在，检查URL是否已存在
            cur.execute("SELECT id FROM books WHERE source_url = %s", (source_url,))
            existing = cur.fetchone()
            if existing:
                # URL已存在但ID不同，删除旧记录
                old_id = existing['id']
                cur.execute("DELETE FROM books WHERE id = %s", (old_id,))
                print(f"[DEBUG] 删除旧书籍记录: ID={old_id}, 使用新ID={book_id}")
            
            # 使用指定ID创建新记录
            cur.execute("""
                INSERT INTO books (
                    id, user_id, source_url, title, author, category, status,
                    word_count, last_update, latest_chapter, intro, created_at, updated_at
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                book_id,
                book_data.get('user_id'),
                source_url,
                book_data.get('title'),
                book_data.get('author'),
                book_data.get('category'),
                book_data.get('status'),
                book_data.get('word_count'),
                book_data.get('last_update'),
                book_data.get('latest_chapter'),
                book_data.get('intro'),
                _utc_now_iso(),
                _utc_now_iso()
            ))
            conn.commit()
            return book_id
        
        # 未指定 book_id，按原有逻辑处理
        cur.execute("SELECT id FROM books WHERE source_url = %s", (source_url,))
        existing = cur.fetchone()
        
        if existing:
            existing_id = existing['id']
            cur.execute("""
                UPDATE books SET 
                    user_id = COALESCE(%s, user_id),
                    title = %s, author = %s, category = %s, status = %s,
                    word_count = %s, last_update = %s, latest_chapter = %s,
                    intro = %s, updated_at = %s
                WHERE id = %s
            """, (
                book_data.get('user_id'),
                book_data.get('title'),
                book_data.get('author'),
                book_data.get('category'),
                book_data.get('status'),
                book_data.get('word_count'),
                book_data.get('last_update'),
                book_data.get('latest_chapter'),
                book_data.get('intro'),
                _utc_now_iso(),
                existing_id
            ))
            conn.commit()
            return existing_id
        else:
            cur.execute("""
                INSERT INTO books (
                    user_id, source_url, title, author, category, status,
                    word_count, last_update, latest_chapter, intro, created_at, updated_at
                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """, (
                book_data.get('user_id'),
                source_url,
                book_data.get('title'),
                book_data.get('author'),
                book_data.get('category'),
                book_data.get('status'),
                book_data.get('word_count'),
                book_data.get('last_update'),
                book_data.get('latest_chapter'),
                book_data.get('intro'),
                _utc_now_iso(),
                _utc_now_iso()
            ))
            new_id = cur.lastrowid
            conn.commit()
            return new_id
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()


def get_book(book_id: int, user_id: Optional[int] = None) -> Optional[Dict]:
    """获取书籍信息"""
    conn = get_connection()
    try:
        cur = conn.cursor()
        if user_id is None:
            cur.execute("SELECT * FROM books WHERE id = %s", (book_id,))
        else:
            cur.execute("SELECT * FROM books WHERE id = %s AND user_id = %s", (book_id, user_id))
        return cur.fetchone()
    finally:
        conn.close()


def list_books(limit: int = 50, offset: int = 0, category: Optional[str] = None, user_id: Optional[int] = None) -> List[Dict]:
    """获取书籍列表"""
    conn = get_connection()
    try:
        cur = conn.cursor()

        if user_id is None:
            raise ValueError("user_id is required")

        if category:
            cur.execute("""
                SELECT * FROM books 
                WHERE category = %s AND user_id = %s
                ORDER BY updated_at DESC 
                LIMIT %s OFFSET %s
            """, (category, user_id, limit, offset))
        else:
            cur.execute("""
                SELECT * FROM books 
                WHERE user_id = %s
                ORDER BY updated_at DESC 
                LIMIT %s OFFSET %s
            """, (user_id, limit, offset))
        
        return cur.fetchall()
    finally:
        conn.close()


def upsert_chapter(book_id: int, chapter_number: int, title: str, content: str) -> int:
    """插入或更新章节（使用拆分表结构）"""
    conn = get_connection()
    try:
        cur = conn.cursor()
        
        char_count = len(content) if content else 0
        word_count = len(content.replace(' ', '').replace('\n', '')) if content else 0
        
        # 1. 先插入/更新 chapters 主表获取 chapter_id
        cur.execute("""
            INSERT INTO chapters (book_id, chapter_number, title, created_at)
            VALUES (%s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                title = VALUES(title),
                updated_at = %s
        """, (book_id, chapter_number, title, _utc_now_iso(), _utc_now_iso()))
        
        # 获取 chapter_id
        cur.execute("""
            SELECT id FROM chapters 
            WHERE book_id = %s AND chapter_number = %s
        """, (book_id, chapter_number))
        result = cur.fetchone()
        chapter_id = result['id'] if result else cur.lastrowid
        
        # 2. 插入/更新 chapter_contents 内容表
        cur.execute("""
            INSERT INTO chapter_contents (chapter_id, content, char_count, word_count)
            VALUES (%s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                content = VALUES(content),
                char_count = VALUES(char_count),
                word_count = VALUES(word_count)
        """, (chapter_id, content, char_count, word_count))
        
        conn.commit()
        return chapter_id
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()


def list_chapters(book_id: int, include_content: bool = False) -> List[Dict]:
    """获取章节列表
    
    Args:
        book_id: 书籍ID
        include_content: 是否包含章节内容，默认 False
    """
    conn = get_connection()
    try:
        cur = conn.cursor()
        
        if include_content:
            # 关联查询获取内容和字数统计
            cur.execute("""
                SELECT c.*, cc.content, cc.char_count, cc.word_count
                FROM chapters c
                LEFT JOIN chapter_contents cc ON c.id = cc.chapter_id
                WHERE c.book_id = %s 
                ORDER BY c.chapter_number ASC
            """, (book_id,))
        else:
            # 只查询基本信息（性能更好）
            cur.execute("""
                SELECT c.*, cc.char_count, cc.word_count
                FROM chapters c
                LEFT JOIN chapter_contents cc ON c.id = cc.chapter_id
                WHERE c.book_id = %s 
                ORDER BY c.chapter_number ASC
            """, (book_id,))
        
        return cur.fetchall()
    finally:
        conn.close()


def get_chapter_content(chapter_id: int) -> Optional[Dict]:
    """获取单个章节的完整内容"""
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("""
            SELECT c.*, cc.content, cc.char_count, cc.word_count
            FROM chapters c
            LEFT JOIN chapter_contents cc ON c.id = cc.chapter_id
            WHERE c.id = %s
        """, (chapter_id,))
        return cur.fetchone()
    finally:
        conn.close()


def add_favorite(user_id: int, book_id: int) -> bool:
    """添加收藏"""
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("""
            INSERT IGNORE INTO favorites (user_id, book_id, created_at)
            VALUES (%s, %s, %s)
        """, (user_id, book_id, _utc_now_iso()))
        
        success = cur.rowcount > 0
        conn.commit()
        return success
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()


def remove_favorite(user_id: int, book_id: int) -> bool:
    """移除收藏"""
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("""
            DELETE FROM favorites 
            WHERE user_id = %s AND book_id = %s
        """, (user_id, book_id))
        
        success = cur.rowcount > 0
        conn.commit()
        return success
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()


def is_favorite(user_id: int, book_id: int) -> bool:
    """检查是否已收藏"""
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("""
            SELECT 1 FROM favorites 
            WHERE user_id = %s AND book_id = %s
        """, (user_id, book_id))
        return cur.fetchone() is not None
    finally:
        conn.close()


def list_favorites(user_id: int) -> List[Dict]:
    """获取用户收藏列表（联表章节/字数，通过book_id统计实际爬取的章节）"""
    import re
    conn = get_connection()
    try:
        cur = conn.cursor()
        # 直接关联chapters和chapter_contents表，统计每本书的章节数和字数
        cur.execute("""
            SELECT 
                b.*, 
                f.created_at as favorited_at,
                COUNT(DISTINCT c.id) as calculated_chapter_count,
                COALESCE(SUM(cc.char_count), 0) as total_chars
            FROM favorites f
            JOIN books b ON f.book_id = b.id
            LEFT JOIN chapters c ON c.book_id = b.id
            LEFT JOIN chapter_contents cc ON cc.chapter_id = c.id
            WHERE f.user_id = %s
            GROUP BY b.id
            ORDER BY f.created_at DESC
        """, (user_id,))
        rows = cur.fetchall()
        out = []
        for row in rows:
            item = dict(row)
            # Use calculated count, fall back to books table count if needed (though calculated is preferred)
            chapter_count = item.get("calculated_chapter_count")
            if chapter_count is None:
                chapter_count = item.get("chapter_count")
            total_chars = item.get("total_chars")
            try:
                chapter_count = int(chapter_count) if chapter_count is not None else 0
            except (TypeError, ValueError):
                chapter_count = 0
            try:
                total_chars = int(total_chars) if total_chars is not None else 0
            except (TypeError, ValueError):
                total_chars = 0
            if total_chars > 0:
                item["word_count"] = total_chars
            else:
                item["word_count"] = int(item.get("word_count") or 0)
            # 只使用实际爬取的章节数，不从latest_chapter解析
            item["chapter_count"] = int(chapter_count)
            item["total_chars"] = total_chars
            item["latest_chapter"] = str(chapter_count)
            out.append(item)
        return out
    finally:
        conn.close()


def add_user_event(user_id: Optional[int], event_type: str, meta: Optional[Dict] = None, 
                   ip: Optional[str] = None, user_agent: Optional[str] = None) -> None:
    """添加用户事件"""
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("""
            INSERT INTO user_events (user_id, event_type, meta, ip, user_agent, created_at)
            VALUES (%s, %s, %s, %s, %s, %s)
        """, (user_id, event_type, json.dumps(meta) if meta else None, ip, user_agent, _utc_now_iso()))
        conn.commit()
    except Exception as e:
        conn.rollback()
        print(f"添加用户事件失败: {e}")
    finally:
        conn.close()


def add_download_log(user_id: Optional[int], book_id: Optional[int], chapter_start: int, 
                     chapter_end: int, total_chapters: int, success_count: int = 0, 
                     failed_count: int = 0, file_format: Optional[str] = None, 
                     file_size: Optional[int] = None, download_time: Optional[float] = None) -> None:
    """添加下载日志"""
    conn = get_connection()
    try:
        cur = conn.cursor()
        
        # 检查用户是否存在，如果不存在则设为NULL
        valid_user_id = None
        if user_id and user_id > 0:
            cur.execute("SELECT id FROM users WHERE id = %s", (user_id,))
            if cur.fetchone():
                valid_user_id = user_id
            else:
                print(f"[DEBUG] 用户ID {user_id} 不存在，使用NULL记录下载日志")
        
        cur.execute("""
            INSERT INTO download_logs (
                user_id, book_id, chapter_start, chapter_end, total_chapters,
                success_count, failed_count, file_format, file_size, download_time, created_at
            ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
        """, (valid_user_id, book_id, chapter_start, chapter_end, total_chapters, 
              success_count, failed_count, file_format, file_size, download_time, _utc_now_iso()))
        conn.commit()
        print(f"[DEBUG] 下载日志记录成功: user_id={valid_user_id}, book_id={book_id}")
    except Exception as e:
        conn.rollback()
        print(f"添加下载日志失败: {e}")
        import traceback
        traceback.print_exc()
    finally:
        conn.close()


# 管理员相关函数
def get_admin_dashboard_stats(days: int = 14) -> Dict[str, Any]:
    """获取管理员仪表板统计数据"""
    conn = get_connection()
    try:
        cur = conn.cursor()
        
        # 基础统计
        cur.execute("SELECT COUNT(*) as count FROM users")
        total_users = cur.fetchone()['count']
        
        cur.execute("SELECT COUNT(*) as count FROM books")
        total_books = cur.fetchone()['count']
        
        cur.execute("SELECT COUNT(*) as count FROM chapters")
        total_chapters = cur.fetchone()['count']
        
        cur.execute("SELECT COUNT(*) as count FROM favorites")
        total_favorites = cur.fetchone()['count']
        
        return {
            'total_users': total_users,
            'total_books': total_books,
            'total_chapters': total_chapters,
            'total_favorites': total_favorites
        }
    finally:
        conn.close()


def list_recent_events(limit: int = 50) -> List[Dict]:
    """获取最近事件"""
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("""
            SELECT e.*, u.username
            FROM user_events e
            LEFT JOIN users u ON e.user_id = u.id
            ORDER BY e.created_at DESC
            LIMIT %s
        """, (limit,))
        return cur.fetchall()
    finally:
        conn.close()


def list_recent_downloads(limit: int = 50) -> List[Dict]:
    """获取最近下载"""
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("""
            SELECT d.*, u.username, b.title as book_title
            FROM download_logs d
            LEFT JOIN users u ON d.user_id = u.id
            LEFT JOIN books b ON d.book_id = b.id
            ORDER BY d.created_at DESC
            LIMIT %s
        """, (limit,))
        return cur.fetchall()
    finally:
        conn.close()


def list_users(limit: int = 50, offset: int = 0, keyword: Optional[str] = None) -> Dict[str, Any]:
    """获取用户列表"""
    conn = get_connection()
    try:
        cur = conn.cursor()
        
        if keyword:
            where_clause = "WHERE username LIKE %s OR email LIKE %s"
            search_param = f"%{keyword}%"
            params = (search_param, search_param)
        else:
            where_clause = ""
            params = ()
        
        # 获取总数
        cur.execute(f"SELECT COUNT(*) as count FROM users {where_clause}", params)
        total = cur.fetchone()['count']
        
        # 获取用户列表
        cur.execute(f"""
            SELECT * FROM users {where_clause}
            ORDER BY created_at DESC
            LIMIT %s OFFSET %s
        """, params + (limit, offset))
        
        users = cur.fetchall()
        
        return {
            'items': users,
            'total': total,
            'limit': limit,
            'offset': offset
        }
    finally:
        conn.close()


# 兼容性函数
def is_admin(user_id: int) -> bool:
    """检查是否为管理员（兼容性函数）"""
    return get_user_role(user_id) == 'admin'


def set_user_admin(user_id: int, is_admin_flag: bool) -> None:
    """设置用户管理员状态"""
    role = 'admin' if is_admin_flag else 'user'
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("UPDATE users SET role = %s, updated_at = %s WHERE id = %s", 
                   (role, _utc_now_iso(), user_id))
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()


def set_user_banned(user_id: int, is_banned: bool) -> None:
    """设置用户封禁状态"""
    status = 'banned' if is_banned else 'active'
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("UPDATE users SET status = %s, updated_at = %s WHERE id = %s", 
                   (status, _utc_now_iso(), user_id))
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()


def update_user_password(user_id: int, password_hash: str) -> None:
    """更新用户密码"""
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("UPDATE users SET password_hash = %s, updated_at = %s WHERE id = %s", 
                   (password_hash, _utc_now_iso(), user_id))
        conn.commit()
    except Exception as e:
        conn.rollback()
        raise e
    finally:
        conn.close()


def admin_daily_report() -> Dict[str, Any]:
    """管理员日报"""
    return get_admin_dashboard_stats()


def admin_quality_report() -> Dict[str, Any]:
    """管理员质量报告"""
    return get_admin_dashboard_stats()


def encode_event_meta(meta: Dict[str, Any]) -> str:
    """编码事件元数据"""
    return json.dumps(meta) if meta else ""