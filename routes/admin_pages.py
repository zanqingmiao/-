from flask import Blueprint, render_template, session, redirect, url_for
from db import get_user_role
from .decorators import admin_required

admin_pages_bp = Blueprint('admin_pages', __name__)

@admin_pages_bp.route("/admin")
def admin_redirect():
    """管理端入口 - 检查登录状态"""
    user_id = session.get("user_id")
    if not user_id:
        return redirect(url_for("auth.admin_login"))
    
    # 检查是否为管理员
    role = get_user_role(int(user_id))
    if role != "admin":
        session.clear()
        return redirect(url_for("auth.admin_login"))
    
    return redirect(url_for("admin_pages.admin_dashboard"))

@admin_pages_bp.route("/admin/dashboard")
@admin_required
def admin_dashboard():
    """管理端首页"""
    return render_template("admin/dashboard.html")

@admin_pages_bp.route("/admin/users")
@admin_required
def admin_users():
    """用户管理"""
    return render_template("admin/users.html")

@admin_pages_bp.route("/admin/books")
@admin_required
def admin_books():
    """书籍管理"""
    return render_template("admin/books.html")

@admin_pages_bp.route("/admin/analytics")
@admin_required
def admin_analytics():
    """数据分析"""
    return render_template("admin/analytics.html")

@admin_pages_bp.route("/admin/settings")
@admin_required
def admin_settings():
    """系统设置"""
    return render_template("admin/settings.html")

@admin_pages_bp.route("/admin/screen")
@admin_required
def admin_screen():
    """数据可视化大屏"""
    return render_template("admin/screen.html")
