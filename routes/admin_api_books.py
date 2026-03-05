from flask import Blueprint, request, jsonify
from db import get_connection
from .decorators import admin_required
import json
import jieba
import jieba.analyse
from collections import Counter

admin_api_books_bp = Blueprint('admin_api_books', __name__)

@admin_api_books_bp.route("/api/admin/books/<int:book_id>/analysis", methods=["GET"])
@admin_required
def api_admin_book_analysis(book_id):
    """管理端 - 书籍文本基础分析"""
    conn = get_connection()
    cur = conn.cursor()
    
    try:
        # 1. 获取书籍信息
        cur.execute("SELECT title, author, intro FROM books WHERE id = %s", (book_id,))
        book = cur.fetchone()
        if not book:
            conn.close()
            return jsonify({"error": "书籍不存在"}), 404
            
        # 2. 获取章节内容（用于文本分析，取前20章）
        cur.execute("""
            SELECT c.title, cc.content 
            FROM chapters c
            LEFT JOIN chapter_contents cc ON c.id = cc.chapter_id
            WHERE c.book_id = %s
            ORDER BY c.chapter_number
            LIMIT 20
        """, (book_id,))
        chapters_content = cur.fetchall()

        # 3. 获取所有章节的字数统计（用于分布图表）
        cur.execute("""
            SELECT c.chapter_number, c.title, cc.char_count
            FROM chapters c
            LEFT JOIN chapter_contents cc ON c.id = cc.chapter_id
            WHERE c.book_id = %s
            ORDER BY c.chapter_number
        """, (book_id,))
        all_chapters_stats = cur.fetchall()
        
        # 处理章节分布数据
        chapter_distribution = []
        total_chars_all = 0
        valid_chapter_count = 0
        
        for row in all_chapters_stats:
            char_count = row["char_count"] or 0
            chapter_distribution.append({
                "chapter": row["chapter_number"],
                "title": row["title"],
                "chars": char_count
            })
            if char_count > 0:
                total_chars_all += char_count
                valid_chapter_count += 1
        
        avg_chars_all = round(total_chars_all / valid_chapter_count) if valid_chapter_count > 0 else 0

        # 拼接文本用于分析 (简介 + 章节标题 + 章节内容)
        full_text = (book["intro"] or "") + "\n"
        analyzed_chars = 0
        analyzed_chapters_count = len(chapters_content)
        
        for chap in chapters_content:
            full_text += (chap["title"] or "") + "\n"
            content = chap["content"] if chap["content"] else ""
            full_text += content + "\n"
            analyzed_chars += len(content)
            
        # 4. 文本分析
        if not full_text.strip():
            conn.close() 
            return jsonify({
                "top_words": [],
                "keywords": [],
                "word_cloud": [],
                "chapter_distribution": chapter_distribution,
                "sentiment": {"score": 0, "label": "中性", "pos": 0, "neg": 0},
                "stats": {
                    "total_chars": total_chars_all, # 使用所有章节的总字数
                    "avg_chars": avg_chars_all,
                    "estimated_time": round(total_chars_all / 500),
                    "chapter_count": len(all_chapters_stats)
                }
            })
            
        # 加载停用词
        stop_words = {
            "的", "了", "在", "是", "我", "有", "和", "就", "不", "人", "都", "一", "一个",
            "上", "也", "很", "到", "说", "要", "去", "你", "会", "着", "没有", "看", "好",
            "自己", "这", "那", "里", "就是", "为", "能", "他", "她", "它", "们", "这个",
            "那个", "什么", "怎么", "可以", "但是", "因为", "所以", "如果", "这样", "那样",
            "已经", "还是", "只是", "或者", "而且", "但", "与", "及", "等", "等等", "我们",
            "知道", "觉得", "时候", "现在", "开始", "出来", "起来", "有些", "这些", "那些",
            "什么", "没有什么", "一点", "一下", "一些", "一切", "一种", "一直", "一定"
        }
        
        # 分词
        words = jieba.lcut(full_text)
        filtered_words = [w for w in words if len(w) > 1 and w not in stop_words]
        
        # 高频词 Top 20
        word_counts = Counter(filtered_words)
        top_words = [{"word": w, "count": c} for w, c in word_counts.most_common(20)]
        
        # 关键词提取 (TF-IDF)
        keywords_tfidf = jieba.analyse.extract_tags(full_text, topK=20, withWeight=True)
        keywords = [{"word": w, "weight": round(weight, 4)} for w, weight in keywords_tfidf]
        
        # 词云数据 (Top 100)
        word_cloud = [{"name": w, "value": c} for w, c in word_counts.most_common(100)]

        # 5. 简单情感分析
        POSITIVE_WORDS = {
            "喜欢", "爱", "快乐", "幸福", "美好", "成功", "希望", "梦想", "勇敢", "坚强",
            "微笑", "温暖", "善良", "正义", "光荣", "胜利", "自由", "和平", "欢笑", "喜悦",
            "激动", "兴奋", "满意", "赞美", "优秀", "精彩", "美丽", "漂亮", "英俊", "可爱",
            "聪明", "智慧", "真诚", "信任", "感动", "舒服", "轻松", "顺利", "幸运", "好运",
            "神圣", "伟大", "辉煌", "灿烂", "光辉", "英勇", "崇高", "忠诚", "纯洁", "热情"
        }
        NEGATIVE_WORDS = {
            "讨厌", "恨", "悲伤", "痛苦", "绝望", "失败", "黑暗", "恐惧", "害怕", "焦虑",
            "愤怒", "生气", "嫉妒", "虚伪", "邪恶", "死亡", "毁灭", "战争", "哭泣", "眼泪",
            "孤独", "寂寞", "无奈", "遗憾", "糟糕", "差劲", "丑陋", "愚蠢", "冷漠", "怀疑",
            "背叛", "伤害", "疼痛", "沉重", "压抑", "困难", "挫折", "倒霉", "不幸", "灾难",
            "恐怖", "阴森", "凄惨", "绝望", "堕落", "腐朽", "残忍", "暴虐", "阴谋", "诡计"
        }
        
        pos_count = sum(1 for w in filtered_words if w in POSITIVE_WORDS)
        neg_count = sum(1 for w in filtered_words if w in NEGATIVE_WORDS)
        total_sentiment_words = pos_count + neg_count
        
        sentiment_score = 0
        sentiment_label = "中性"
        if total_sentiment_words > 0:
            # 简单分数: (pos - neg) / (pos + neg)  范围 [-1, 1]
            sentiment_score = round((pos_count - neg_count) / total_sentiment_words, 2)
            if sentiment_score > 0.1:
                sentiment_label = "积极"
            elif sentiment_score < -0.1:
                sentiment_label = "消极"
        
        sentiment_data = {
            "score": sentiment_score,
            "label": sentiment_label,
            "pos": pos_count,
            "neg": neg_count
        }
        
        conn.close()
        
        return jsonify({
            "success": True,
            "book_title": book["title"],
            "top_words": top_words,
            "keywords": keywords,
            "word_cloud": word_cloud,
            "chapter_distribution": chapter_distribution, # 新增
            "sentiment": sentiment_data, # 新增
            "stats": {
                "total_chars": total_chars_all, # 更新为全书统计
                "avg_chars": avg_chars_all,
                "estimated_time": round(total_chars_all / 500),
                "chapter_count": len(all_chapters_stats)
            }
        })

        
    except Exception as e:
        conn.close()
        return jsonify({"error": str(e)}), 500

