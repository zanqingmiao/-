from flask import Blueprint, render_template, send_file
from .decorators import login_required

user_pages_bp = Blueprint('user_pages', __name__)

@user_pages_bp.route("/")
def index():
    """用户端首页 - 爬取工具"""
    return render_template("user/index.html")

@user_pages_bp.route("/export")
def export():
    """数据导出页面（无需登录）"""
    return render_template("user/export.html")

@user_pages_bp.route("/favorites")
def favorites():
    """收藏页面（无需登录）"""
    return render_template("user/favorites.html")



@user_pages_bp.route("/test-favorites")
@login_required
def test_favorites():
    """收藏功能测试页面"""
    return send_file("test_favorites_ui.html")
