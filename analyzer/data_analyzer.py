from typing import Any, Dict, List
from db import get_connection


class DataAnalyzer:

    def get_basic_stats(self) -> Dict[str, Any]:
        conn = get_connection()
        cur = conn.cursor()
        
        cur.execute('SELECT COUNT(*) FROM books')
        total_books = cur.fetchone()[0]
        
        cur.execute('SELECT COUNT(*) FROM chapters')
        total_chapters = cur.fetchone()[0]
        
        cur.execute('SELECT COUNT(DISTINCT book_id) FROM chapters')
        books_with_chapters = cur.fetchone()[0]
        
        cur.execute('SELECT SUM(char_count) FROM chapter_contents WHERE char_count > 0')
        total_chars = cur.fetchone()[0] or 0
        
        avg_chapters = total_chapters / books_with_chapters if books_with_chapters > 0 else 0
        avg_chars_per_chapter = total_chars / total_chapters if total_chapters > 0 else 0
        
        conn.close()
        
        return {
            "total_books": total_books,
            "total_chapters": total_chapters,
            "books_with_chapters": books_with_chapters,
            "books_without_chapters": total_books - books_with_chapters,
            "total_chars": total_chars,
            "avg_chapters_per_book": round(avg_chapters, 2),
            "avg_chars_per_chapter": round(avg_chars_per_chapter, 2)
        }

    def get_books_ranking(self, limit: int = 20) -> List[Dict[str, Any]]:
        conn = get_connection()
        cur = conn.cursor()
        
        cur.execute('''
            SELECT 
                b.id,
                b.title,
                b.author,
                COUNT(c.id) as chapter_count,
                SUM(cc.char_count) as total_chars,
                AVG(cc.char_count) as avg_chars
            FROM books b
            INNER JOIN chapters c ON b.id = c.book_id
            LEFT JOIN chapter_contents cc ON c.id = cc.chapter_id
            GROUP BY b.id
            ORDER BY chapter_count DESC, total_chars DESC
            LIMIT ?
        ''', (limit,))
        
        results = []
        for row in cur.fetchall():
            results.append({
                "book_id": row[0],
                "title": row[1],
                "author": row[2],
                "chapter_count": row[3],
                "total_chars": row[4] or 0,
                "avg_chars": round(row[5] or 0, 2)
            })
        
        conn.close()
        return results

    def get_category_analysis(self) -> Dict[str, Any]:
        """按分类统计分析"""
        conn = get_connection()
        cur = conn.cursor()
        
        # 统计每个分类的书籍数量、章节数、总字数等
        cur.execute('''
            SELECT 
                COALESCE(b.category, '未分类') as category,
                COUNT(DISTINCT b.id) as book_count,
                COUNT(c.id) as chapter_count,
                SUM(cc.char_count) as total_chars,
                AVG(cc.char_count) as avg_chars_per_chapter,
                COUNT(DISTINCT CASE WHEN c.id IS NOT NULL THEN b.id END) as books_with_chapters
            FROM books b
            LEFT JOIN chapters c ON b.id = c.book_id
            LEFT JOIN chapter_contents cc ON c.id = cc.chapter_id
            GROUP BY b.category
            ORDER BY book_count DESC, chapter_count DESC
        ''')
        
        categories = []
        total_books = 0
        total_chapters = 0
        total_chars = 0
        
        for row in cur.fetchall():
            category = row[0] or '未分类'
            book_count = row[1] or 0
            chapter_count = row[2] or 0
            chars = row[3] or 0
            avg_chars = round(row[4] or 0, 2)
            books_with_chapters = row[5] or 0
            
            total_books += book_count
            total_chapters += chapter_count
            total_chars += chars
            
            categories.append({
                "category": category,
                "book_count": book_count,
                "chapter_count": chapter_count,
                "total_chars": chars,
                "avg_chars_per_chapter": avg_chars,
                "books_with_chapters": books_with_chapters,
                "books_without_chapters": book_count - books_with_chapters
            })
        
        conn.close()
        
        return {
            "categories": categories,
            "summary": {
                "total_categories": len(categories),
                "total_books": total_books,
                "total_chapters": total_chapters,
                "total_chars": total_chars
            }
        }