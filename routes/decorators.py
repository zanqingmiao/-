from functools import wraps
from flask import session, request, jsonify, redirect, url_for
from db import get_user_role

def login_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        if not session.get("user_id"):
            if request.is_json:
                return jsonify({"error": "未登录"}), 401
            return redirect(url_for("auth.admin_login"))
        return fn(*args, **kwargs)
    return wrapper

def admin_required(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        user_id = session.get("user_id")
        if not user_id:
            if request.is_json:
                return jsonify({"error": "未登录"}), 401
            return redirect(url_for("auth.admin_login"))
        
        # 使用新的角色系统检查权限
        role = get_user_role(int(user_id))
        if role != "admin":
            if request.is_json:
                return jsonify({"error": "无权限"}), 403
            return redirect(url_for("auth.admin_login"))
        return fn(*args, **kwargs)
    return wrapper
