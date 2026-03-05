from flask import Blueprint, render_template, request, jsonify, session, redirect, url_for
from werkzeug.security import check_password_hash
from db import get_user_by_username, create_user, get_user_role, update_user_login, add_user_event
from .decorators import login_required, admin_required

auth_bp = Blueprint('auth', __name__)

@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    """统一登录入口（别名）"""
    return admin_login()

@auth_bp.route("/admin/login", methods=["GET", "POST"])
def admin_login():
    """统一登录入口"""
    if request.method == "GET":
        return render_template("auth/login.html")
    
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip()
    password = (data.get("password") or "").strip()
    
    if not username or not password:
        return jsonify({"error": "用户名和密码不能为空"}), 400

    user = get_user_by_username(username)
    if not user:
        return jsonify({"error": "用户名或密码错误"}), 400
    
    # 检查用户状态
    status = user.get("status", "active")
    if status == "banned":
        return jsonify({"error": "该账号已被封禁"}), 403
    if status != "active":
        return jsonify({"error": "账号状态异常"}), 403
    
    # 检查密码（支持明文和加密密码兼容）
    stored_password = user.get("password_hash") or ""
    
    # 先尝试明文比较
    if stored_password != password:
        # 明文不匹配，尝试加密密码验证（兼容旧数据）
        try:
            if not check_password_hash(stored_password, password):
                return jsonify({"error": "用户名或密码错误"}), 400
        except Exception:
            return jsonify({"error": "用户名或密码错误"}), 400

    # 获取用户角色
    role = get_user_role(int(user["id"]))

    # 设置会话
    session["user_id"] = user["id"]
    session["username"] = user["username"]
    session["role"] = role
    
    # 更新登录信息
    try:
        update_user_login(int(user["id"]))
        add_user_event(
            user_id=int(user["id"]),
            event_type="login",
            meta=None,
            ip=request.remote_addr,
            user_agent=request.headers.get("User-Agent"),
        )
    except Exception:
        pass
    
    # 根据角色决定跳转地址
    if role == "admin":
        redirect_url = "/admin/dashboard"
    else:
        redirect_url = "/"
    
    return jsonify({
        "success": True,
        "user_id": user["id"], 
        "username": user["username"],
        "role": role,
        "redirect_url": redirect_url
    })
    
@auth_bp.route("/logout", methods=["GET", "POST"])
def logout():
    """用户登出"""
    user_id = session.get("user_id")
    try:
        if user_id:
            add_user_event(
                user_id=int(user_id),
                event_type="logout",
                meta=None,
                ip=request.remote_addr,
                user_agent=request.headers.get("User-Agent"),
            )
    except Exception:
        pass
    
    session.clear()
    if request.method == "GET":
        return redirect(url_for("user_pages.index"))
    return jsonify({"success": True})

@auth_bp.route("/admin/logout", methods=["GET", "POST"])
def admin_logout():
    """管理员登出"""
    user_id = session.get("user_id")
    try:
        if user_id:
            add_user_event(
                user_id=int(user_id),
                event_type="admin_logout",
                meta=None,
                ip=request.remote_addr,
                user_agent=request.headers.get("User-Agent"),
            )
    except Exception:
        pass
    
    session.clear()
    if request.method == "GET":
        return redirect(url_for("auth.admin_login"))
    return jsonify({"success": True})

@auth_bp.route("/register", methods=["GET", "POST"])
def register():
    """用户注册"""
    if request.method == "GET":
        return render_template("auth/register.html")
    
    data = request.get_json(silent=True) or {}
    username = (data.get("username") or "").strip()
    email = (data.get("email") or "").strip() or None
    password = (data.get("password") or "").strip()
    
    if not username or not password:
        return jsonify({"error": "用户名和密码不能为空"}), 400
    
    if len(password) < 6:
        return jsonify({"error": "密码长度至少6位"}), 400

    if get_user_by_username(username):
        return jsonify({"error": "用户名已存在"}), 400

    # 密码明文存储（根据需求取消加密）
    password_hash = password
    try:
        user_id = create_user(username, password_hash, email, role="user")
    except Exception as e:
        return jsonify({"error": f"注册失败: {str(e)}"}), 500

    # 设置会话
    session["user_id"] = user_id
    session["username"] = username
    session["role"] = "user"
    
    try:
        add_user_event(
            user_id=int(user_id),
            event_type="register",
            meta=None,
            ip=request.remote_addr,
            user_agent=request.headers.get("User-Agent"),
        )
    except Exception:
        pass
    
    return jsonify({
        "success": True,
        "user_id": user_id, 
        "username": username,
        "role": "user"
    })
