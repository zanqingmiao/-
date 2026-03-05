from flask import Blueprint, jsonify, request
import random
import time
from datetime import datetime, timedelta
from db import get_connection
from .decorators import admin_required

admin_api_screen_bp = Blueprint('admin_api_screen', __name__)

# --- Mock Data Generation Helpers ---

def get_realtime_logs():
    """生成模拟实时日志流"""
    actions = ["阅读章节", "下载全本", "加入书架", "搜索书籍", "查看详情", "发表评论", "用户注册", "分享链接"]
    provinces = ["北京", "上海", "广东", "浙江", "江苏", "四川", "湖北", "陕西", "山东", "辽宁"]
    users = [f"User_{random.randint(1000, 9999)}" for _ in range(5)]
    
    logs = []
    now = datetime.now()
    for i in range(10):
        t = now - timedelta(seconds=i*random.randint(1, 5))
        logs.append({
            "time": t.strftime("%H:%M:%S"),
            "user": random.choice(users),
            "action": random.choice(actions),
            "province": random.choice(provinces),
            "status": "success" if random.random() > 0.1 else "failed"
        })
    return logs

def get_map_data():
    """生成模拟地图数据"""
    provinces = [
        {"name": "北京", "value": random.randint(500, 2000)},
        {"name": "天津", "value": random.randint(100, 500)},
        {"name": "上海", "value": random.randint(500, 2000)},
        {"name": "重庆", "value": random.randint(200, 800)},
        {"name": "河北", "value": random.randint(100, 600)},
        {"name": "河南", "value": random.randint(200, 900)},
        {"name": "云南", "value": random.randint(50, 400)},
        {"name": "辽宁", "value": random.randint(100, 500)},
        {"name": "黑龙江", "value": random.randint(50, 400)},
        {"name": "湖南", "value": random.randint(200, 800)},
        {"name": "安徽", "value": random.randint(100, 600)},
        {"name": "山东", "value": random.randint(300, 1200)},
        {"name": "新疆", "value": random.randint(20, 200)},
        {"name": "江苏", "value": random.randint(400, 1500)},
        {"name": "浙江", "value": random.randint(400, 1500)},
        {"name": "江西", "value": random.randint(100, 500)},
        {"name": "湖北", "value": random.randint(200, 900)},
        {"name": "广西", "value": random.randint(100, 500)},
        {"name": "甘肃", "value": random.randint(50, 300)},
        {"name": "山西", "value": random.randint(100, 500)},
        {"name": "内蒙古", "value": random.randint(50, 300)},
        {"name": "陕西", "value": random.randint(100, 600)},
        {"name": "吉林", "value": random.randint(50, 400)},
        {"name": "福建", "value": random.randint(200, 800)},
        {"name": "贵州", "value": random.randint(50, 300)},
        {"name": "广东", "value": random.randint(500, 2000)},
        {"name": "青海", "value": random.randint(10, 100)},
        {"name": "西藏", "value": random.randint(10, 100)},
        {"name": "四川", "value": random.randint(300, 1000)},
        {"name": "宁夏", "value": random.randint(10, 100)},
        {"name": "海南", "value": random.randint(50, 300)},
        {"name": "台湾", "value": random.randint(10, 100)},
        {"name": "香港", "value": random.randint(50, 300)},
        {"name": "澳门", "value": random.randint(10, 100)}
    ]
    return provinces

def get_server_load():
    """生成模拟服务器负载"""
    return {
        "cpu": random.randint(10, 60),
        "memory": random.randint(30, 80),
        "network_in": random.randint(100, 5000), # KB/s
        "network_out": random.randint(500, 10000) # KB/s
    }

# --- API Endpoints ---

@admin_api_screen_bp.route("/api/admin/screen/data", methods=["GET"])
@admin_required
def get_screen_data():
    """获取大屏综合数据（混合真实与模拟数据）"""
    conn = get_connection()
    try:
        cur = conn.cursor()
        
        # 1. 真实核心指标 (如果没有数据，给个保底值)
        cur.execute("SELECT COUNT(*) as c FROM users")
        real_users = cur.fetchone()['c']
        cur.execute("SELECT COUNT(*) as c FROM books")
        real_books = cur.fetchone()['c']
        cur.execute("SELECT COUNT(*) as c FROM download_logs")
        real_downloads = cur.fetchone()['c']
        
        # 放大倍数 (为了看起来好看)
        stats = {
            "total_users": real_users * 15 + 1205,
            "total_books": real_books,
            "total_downloads": real_downloads * 23 + 5600,
            "active_today": random.randint(100, 500) + int(real_users * 0.5)
        }
        
        # 2. 真实分类数据
        cur.execute("SELECT category, COUNT(*) as count FROM books GROUP BY category")
        categories = [{"name": row['category'] or "未分类", "value": row['count']} for row in cur.fetchall()]
        
        # 3. 真实热门下载
        cur.execute("""
            SELECT b.title, COUNT(*) as count 
            FROM download_logs dl 
            JOIN books b ON dl.book_id = b.id 
            GROUP BY b.id 
            ORDER BY count DESC 
            LIMIT 5
        """)
        top_downloads = [{"name": row['title'], "value": row['count']} for row in cur.fetchall()]
        # 如果没有真实下载，模拟一些
        if not top_downloads:
            top_downloads = [
                {"name": "斗破苍穹", "value": 12450},
                {"name": "凡人修仙传", "value": 9860},
                {"name": "遮天", "value": 8750},
                {"name": "全职高手", "value": 7620},
                {"name": "庆余年", "value": 6540}
            ]

        # 4. 模拟数据部分
        screen_data = {
            "stats": stats,
            "map_data": get_map_data(),
            "realtime_logs": get_realtime_logs(),
            "server_load": get_server_load(),
            "categories": categories,
            "top_downloads": top_downloads,
            "online_trend": [random.randint(100, 800) for _ in range(24)] # 24小时在线趋势
        }
        
        return jsonify(screen_data)
        
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        conn.close()
