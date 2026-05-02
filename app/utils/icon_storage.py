"""图标资源存储工具 - 上传/删除 PNG/SVG"""
import os
import uuid
from werkzeug.utils import secure_filename
from flask import current_app

ALLOWED_EXTENSIONS = {"png", "svg", "jpg", "jpeg"}
MAX_SIZE_BYTES = 200 * 1024  # 200 KB


def allowed_filename(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def save_icon_file(file_storage, sub_category):
    """
    保存上传的图标文件
    返回: (file_path, file_url, file_format, file_size)
    """
    if not file_storage or not allowed_filename(file_storage.filename):
        raise ValueError("Invalid file format. Allowed: png, svg, jpg, jpeg")

    # 检查大小
    file_storage.seek(0, 2)
    size = file_storage.tell()
    file_storage.seek(0)
    if size > MAX_SIZE_BYTES:
        raise ValueError(f"File too large: {size} bytes, max {MAX_SIZE_BYTES}")

    ext = file_storage.filename.rsplit(".", 1)[1].lower()
    new_name = f"{uuid.uuid4().hex}.{ext}"

    upload_root = current_app.config.get("UPLOAD_ROOT", "/app/uploads")
    icons_dir = os.path.join(upload_root, "icons", sub_category or "misc")
    os.makedirs(icons_dir, exist_ok=True)

    file_path = os.path.join(icons_dir, new_name)
    file_storage.save(file_path)

    rel_url = f"/uploads/icons/{sub_category or misc}/{new_name}"
    return file_path, rel_url, ext, size


def delete_icon_file(file_path):
    """删除图标文件 (静默失败)"""
    if file_path and os.path.exists(file_path):
        try:
            os.remove(file_path)
        except OSError:
            pass
