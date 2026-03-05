from flask import Blueprint, request, jsonify, session
from db import get_connection, create_user, get_user_by_username, update_user_status, update_user_role, add_user_event
from .decorators import admin_required
import random
import string

admin_api_users_bp = Blueprint('admin_api_users', __name__)

@admin_api_users_bp.route("/api/admin/users", methods=["GET"])
@admin_required
def api_admin_users():
    """管理端 - 获取用户列表"""
    try:
        limit = int(request.args.get("limit", "20"))
        offset = int(request.args.get("offset", "0"))
        keyword = request.args.get("keyword", "").strip()
    except Exception:
        return jsonify({"error": "参数错误"}), 400
    
    conn = get_connection()
    cur = conn.cursor()
    
    # 构建查询
    if keyword:
        count_sql = "SELECT COUNT(*) as total FROM users WHERE username LIKE %s OR email LIKE %s"
        data_sql = """
            SELECT id, username, email, role, status, created_at, last_login_at
            FROM users
            WHERE username LIKE %s OR email LIKE %s
            ORDER BY created_at DESC
            LIMIT %s OFFSET %s
        """
        search_param = f"%{keyword}%"
        cur.execute(count_sql, (search_param, search_param))
        total = cur.fetchone()['total']
        cur.execute(data_sql, (search_param, search_param, limit, offset))
    else:
        cur.execute("SELECT COUNT(*) as total FROM users")
        total = cur.fetchone()['total']
        cur.execute("""
            SELECT id, username, email, role, status, created_at, last_login_at
            FROM users
            ORDER BY created_at DESC
            LIMIT %s OFFSET %s
        """, (limit, offset))
    
    rows = cur.fetchall()
    users = []
    for row in rows:
        user = dict(row)
        user["is_admin"] = user["role"] == "admin"
        user["is_banned"] = user["status"] == "banned"
        users.append(user)
    
    conn.close()
    
    return jsonify({
        "users": users,
        "total": total,
        "limit": limit,
        "offset": offset
    })

@admin_api_users_bp.route("/api/admin/users/create", methods=["POST"])
@admin_required
def api_admin_create_user():
    """管理端 - 管理员直接创建用户（可设置角色）"""
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip()
    email = (data.get("email") or "").strip() or None
    password = (data.get("password") or "").strip()
    is_admin = data.get("is_admin", False)
    
    if not username or not password:
        return jsonify({"error": "用户名和密码不能为空"}), 400
    
    if len(password) < 6:
        return jsonify({"error": "密码长度至少6位"}), 400

    if get_user_by_username(username):
        return jsonify({"error": "用户名已存在"}), 400

    # 密码明文存储
    password_hash = password
    role = "admin" if is_admin else "user"
    
    try:
        user_id = create_user(username, password_hash, email, role=role)
    except Exception as e:
        return jsonify({"error": f"创建失败: {str(e)}"}), 500

    # 记录操作日志
    admin_id = session.get("user_id")
    try:
        add_user_event(
            user_id=int(admin_id),
            event_type="admin_create_user",
            meta={"target_user_id": user_id, "username": username, "role": role},
            ip=request.remote_addr,
            user_agent=request.headers.get("User-Agent"),
        )
    except Exception:
        pass
    
    return jsonify({
        "success": True,
        "user_id": user_id, 
        "username": username,
        "role": role
    })

@admin_api_users_bp.route("/api/admin/users/<int:user_id>/ban", methods=["POST"])
@admin_required
def api_admin_ban_user(user_id):
    """管理端 - 封禁/解封用户"""
    data = request.get_json(silent=True) or {}
    banned = data.get("banned", False)
    
    try:
        new_status = "banned" if banned else "active"
        update_user_status(user_id, new_status)
        
        # 记录操作日志
        admin_id = session.get("user_id")
        add_user_event(
            user_id=int(admin_id),
            event_type="admin_ban_user" if banned else "admin_unban_user",
            meta={"target_user_id": user_id},
            ip=request.remote_addr,
            user_agent=request.headers.get("User-Agent")
        )
        
        return jsonify({"success": True, "status": new_status})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@admin_api_users_bp.route("/api/admin/users/<int:user_id>/admin", methods=["POST"])
@admin_required
def api_admin_set_admin(user_id):
    """管理端 - 设置/取消管理员"""
    data = request.get_json(silent=True) or {}
    is_admin = data.get("admin", False)
    
    try:
        new_role = "admin" if is_admin else "user"
        update_user_role(user_id, new_role)
        
        # 记录操作日志
        admin_id = session.get("user_id")
        add_user_event(
            user_id=int(admin_id),
            event_type="admin_set_admin" if is_admin else "admin_remove_admin",
            meta={"target_user_id": user_id},
            ip=request.remote_addr,
            user_agent=request.headers.get("User-Agent")
        )
        
        return jsonify({"success": True, "role": new_role})
    except Exception as e:
        return jsonify({"error": str(e)}), 500

@admin_api_users_bp.route("/api/admin/users/<int:user_id>/reset_password", methods=["POST"])
@admin_required
def api_admin_reset_password(user_id):
    """管理端 - 重置用户密码"""
    # 生成随机密码（明文存储）
    new_password = "".join(random.choices(string.ascii_letters + string.digits, k=10))
    password_hash = new_password
    
    conn = get_connection()
    cur = conn.cursor()
    
    try:
        cur.execute(
            "UPDATE users SET password_hash = %s WHERE id = %s",
            (password_hash, user_id)
        )
        conn.commit()
        
        # 记录操作日志
        admin_id = session.get("user_id")
        add_user_event(
            user_id=int(admin_id),
            event_type="admin_reset_password",
            meta={"target_user_id": user_id},
            ip=request.remote_addr,
            user_agent=request.headers.get("User-Agent")
        )
        
        conn.close()
        return jsonify({"success": True, "new_password": new_password})
    except Exception as e:
        conn.close()
        return jsonify({"error": str(e)}), 500

@admin_api_users_bp.route("/api/admin/users/<int:user_id>/delete", methods=["POST"])
@admin_required
def api_admin_delete_user(user_id):
    """管理端 - 删除用户"""
    # 防止删除自己
    admin_id = session.get("user_id")
    if int(admin_id) == user_id:
        return jsonify({"error": "不能删除自己"}), 400
    
    conn = get_connection()
    cur = conn.cursor()
    
    try:
        # 检查用户是否存在
        cur.execute("SELECT username FROM users WHERE id = %s", (user_id,))
        user = cur.fetchone()
        if not user:
            conn.close()
            return jsonify({"error": "用户不存在"}), 404
        
        # 删除用户相关数据
        # 1. 删除用户的书籍
        cur.execute("SELECT id FROM books WHERE user_id = %s", (user_id,))
        book_ids = [row["id"] for row in cur.fetchall()]
        
        if book_ids:
            placeholders = ",".join(["%s"] * len(book_ids))
            # 删除章节
            cur.execute(f"DELETE FROM chapters WHERE book_id IN ({placeholders})", book_ids)
            # 删除书籍
            cur.execute(f"DELETE FROM books WHERE id IN ({placeholders})", book_ids)
        
        # 2. 删除收藏
        cur.execute("DELETE FROM favorites WHERE user_id = %s", (user_id,))
        
        # 3. 删除下载记录
        cur.execute("DELETE FROM download_logs WHERE user_id = %s", (user_id,))
        
        # 4. 删除用户事件
        cur.execute("DELETE FROM user_events WHERE user_id = %s", (user_id,))
        
        # 5. 删除用户
        cur.execute("DELETE FROM users WHERE id = %s", (user_id,))
        
        conn.commit()
        
        # 记录操作日志
        add_user_event(
            user_id=int(admin_id),
            event_type="admin_delete_user",
            meta={"target_user_id": user_id, "username": user["username"]},
            ip=request.remote_addr,
            user_agent=request.headers.get("User-Agent")
        )
        
        conn.close()
        return jsonify({"success": True})
    except Exception as e:
        conn.rollback()
        conn.close()
        return jsonify({"error": str(e)}), 500

@admin_api_users_bp.route("/api/admin/users/<int:user_id>/update", methods=["POST"])
@admin_required
def api_admin_update_user(user_id):
    """管理端 - 更新用户信息"""
    # 防止修改自己时失去管理员权限
    admin_id = session.get("user_id")
    
    data = request.get_json(silent=True) or {}
    email = (data.get("email") or "").strip() or None
    status = data.get("status", "active")
    role = data.get("role", "user")
    password = data.get("password", "").strip()
    
    # 验证状态
    if status not in ["active", "banned"]:
        return jsonify({"error": "无效的状态"}), 400
    
    # 验证角色
    if role not in ["user", "admin"]:
        return jsonify({"error": "无效的角色"}), 400
    
    # 防止自己取消自己的管理员权限
    if int(admin_id) == user_id and role != "admin":
        return jsonify({"error": "不能取消自己的管理员权限"}), 400
    
    conn = get_connection()
    cur = conn.cursor()
    
    try:
        # 检查用户是否存在
        cur.execute("SELECT username FROM users WHERE id = %s", (user_id,))
        user = cur.fetchone()
        if not user:
            conn.close()
            return jsonify({"error": "用户不存在"}), 404
        
        # 构建更新字段
        update_fields = ["email = %s", "status = %s", "role = %s", "updated_at = NOW()"]
        params = [email, status, role]
        
        # 如果有密码，也更新密码
        if password:
            if len(password) < 6:
                conn.close()
                return jsonify({"error": "密码长度至少6位"}), 400
            update_fields.append("password_hash = %s")
            params.append(password)
        
        params.append(user_id)
        
        # 执行更新
        sql = f"UPDATE users SET {', '.join(update_fields)} WHERE id = %s"
        cur.execute(sql, params)
        conn.commit()
        
        # 记录操作日志
        add_user_event(
            user_id=int(admin_id),
            event_type="admin_update_user",
            meta={
                "target_user_id": user_id,
                "username": user["username"],
                "changes": {
                    "email": email,
                    "status": status,
                    "role": role,
                    "password_updated": bool(password)
                }
            },
            ip=request.remote_addr,
            user_agent=request.headers.get("User-Agent")
        )
        
        conn.close()
        return jsonify({"success": True})
    except Exception as e:
        conn.rollback()
        conn.close()
        return jsonify({"error": str(e)}), 500
