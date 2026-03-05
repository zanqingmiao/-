from flask import Blueprint, jsonify, request
from db import get_connection
from .decorators import admin_required

admin_api_settings_bp = Blueprint('admin_api_settings', __name__)

@admin_api_settings_bp.route("/api/admin/settings", methods=["GET"])
@admin_required
def get_settings():
    """获取所有系统设置"""
    conn = get_connection()
    try:
        cur = conn.cursor()
        cur.execute("SELECT setting_key, setting_value, description FROM system_settings")
        settings = {}
        for row in cur.fetchall():
            settings[row['setting_key']] = {
                "value": row['setting_value'],
                "description": row['description']
            }
        return jsonify(settings)
    except Exception as e:
        return jsonify({"error": str(e)}), 500
    finally:
        conn.close()

@admin_api_settings_bp.route("/api/admin/settings", methods=["POST"])
@admin_required
def update_settings():
    """更新系统设置"""
    data = request.json
    if not data:
        return jsonify({"error": "No data provided"}), 400
        
    conn = get_connection()
    try:
        cur = conn.cursor()
        for key, value in data.items():
            cur.execute("""
                UPDATE system_settings 
                SET setting_value = %s 
                WHERE setting_key = %s
            """, (str(value), key))
        conn.commit()
        return jsonify({"success": True, "message": "Settings updated successfully"})
    except Exception as e:
        conn.rollback()
        return jsonify({"error": str(e)}), 500
    finally:
        conn.close()
