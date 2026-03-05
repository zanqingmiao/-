from flask import Blueprint, request, jsonify, send_file
import os
from werkzeug.utils import safe_join

files_bp = Blueprint('files', __name__)

@files_bp.route("/download_file", methods=["GET"])
def download_file():
    """下载章节文件"""
    filename = request.args.get("filename")
    dir_name = request.args.get("dir", "chapters")

    if not filename:
        return jsonify({"error": "缺少 filename 参数"}), 400

    # 构建文件路径 - 如果是chapters，则使用C盘的NovelDownloads文件夹
    if dir_name == "chapters":
        file_dir = r"C:\\NovelDownloads"
    else:
        # 获取项目根目录（基于当前文件的相对位置）
        current_dir = os.path.dirname(os.path.abspath(__file__))
        project_root = os.path.dirname(current_dir)
        file_dir = os.path.join(project_root, dir_name)

    # 使用 safe_join 防止路径遍历攻击
    try:
        filepath = safe_join(file_dir, filename)
        if filepath is None:
            return jsonify({"error": "无效的文件路径"}), 400
    except Exception:
        return jsonify({"error": "无效的文件路径"}), 400

    # 检查文件是否存在
    if not os.path.exists(filepath):
        return jsonify({"error": f"文件不存在: {filename}"}), 404

    # 检查是否在允许的目录内
    if not os.path.abspath(filepath).startswith(os.path.abspath(file_dir)):
        return jsonify({"error": "访问被拒绝"}), 403

    try:
        return send_file(
            filepath,
            as_attachment=True,
            download_name=filename,
            mimetype="text/plain; charset=utf-8"
        )
    except Exception as e:
        import traceback
        return jsonify({"error": str(e), "traceback": traceback.format_exc()}), 500
