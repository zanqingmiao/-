from flask import Blueprint, request, jsonify
from db import get_connection
from .decorators import admin_required
import json

admin_api_events_bp = Blueprint('admin_api_events', __name__)

@admin_api_events_bp.route("/api/admin/events", methods=["GET"])
@admin_required
def api_admin_events():
    """管理端 - 获取用户事件日志"""
    try:
        limit = int(request.args.get("limit", "10"))
        offset = int(request.args.get("offset", "0"))
    except Exception:
        limit = 10
        offset = 0
    
    conn = get_connection()
    cur = conn.cursor()
    
    try:
        # 获取事件列表，关联用户表获取用户名
        cur.execute("""
            SELECT e.id, e.user_id, e.event_type, e.meta, e.ip as ip_address, e.created_at, u.username
            FROM user_events e
            LEFT JOIN users u ON e.user_id = u.id
            ORDER BY e.created_at DESC
            LIMIT %s OFFSET %s
        """, (limit, offset))
        
        rows = cur.fetchall()
        events = []
        for row in rows:
            event = dict(row)
            # 解析meta字段（如果是JSON字符串）
            if event.get("meta"):
                try:
                    if isinstance(event["meta"], str):
                        event["meta"] = json.loads(event["meta"])
                except:
                    pass
            events.append(event)
        
        # 获取总数
        cur.execute("SELECT COUNT(*) as total FROM user_events")
        total = cur.fetchone()["total"]
        
        conn.close()
        
        return jsonify({
            "items": events,
            "total": total,
            "limit": limit,
            "offset": offset
        })
    except Exception as e:
        import traceback
        print(f"[ERROR] /api/admin/events: {e}")
        print(traceback.format_exc())
        conn.close()
        return jsonify({"error": str(e)}), 500
