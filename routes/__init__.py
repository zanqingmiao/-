from flask import Blueprint
from datetime import datetime

# 定义蓝图
bp_auth = Blueprint('auth', __name__)
bp_admin_pages = Blueprint('admin_pages', __name__)
bp_user_pages = Blueprint('user_pages', __name__)
bp_files = Blueprint('files', __name__)
bp_admin_api_users = Blueprint('admin_api_users', __name__)
bp_admin_api_stats = Blueprint('admin_api_stats', __name__)
bp_admin_api_books = Blueprint('admin_api_books', __name__)
bp_admin_api_events = Blueprint('admin_api_events', __name__)
bp_user_api = Blueprint('user_api', __name__)

def register_blueprints(app):
    from .auth import auth_bp
    from .admin_pages import admin_pages_bp
    from .user_pages import user_pages_bp
    from .files import files_bp
    from .admin_api_users import admin_api_users_bp
    from .admin_api_stats import admin_api_stats_bp
    from .admin_api_books import admin_api_books_bp
    from .admin_api_events import admin_api_events_bp
    from .user_api import user_api_bp
    from .crawler import crawler_bp
    from .admin_api_settings import admin_api_settings_bp
    from .admin_api_screen import admin_api_screen_bp
    from db import get_system_settings_dict

    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_pages_bp)
    app.register_blueprint(user_pages_bp)
    app.register_blueprint(files_bp)
    app.register_blueprint(admin_api_users_bp)
    app.register_blueprint(admin_api_stats_bp)
    app.register_blueprint(admin_api_books_bp)
    app.register_blueprint(admin_api_events_bp)
    app.register_blueprint(user_api_bp)
    app.register_blueprint(crawler_bp)
    app.register_blueprint(admin_api_settings_bp)
    app.register_blueprint(admin_api_screen_bp)

    @app.context_processor
    def inject_settings():
        """注入系统设置到所有模板"""
        return dict(
            site_settings=get_system_settings_dict(),
            current_year=datetime.now().year
        )
