import os
from flask import current_app

from app.utils.pdf_to_svg import pdf_to_svg, PdfConversionError


def save_floor_image(floor, file_obj):
    """保存上传的楼层图纸 (PDF / PNG / JPG).

    - PDF: 原始 → /uploads/area_X_floor_Y.pdf; 转出 → /uploads/area_X_floor_Y.svg
    - PNG/JPG: 原始 = 展示用同一文件 (image_path == source_path)

    更新 floor 的字段:
      source_path / source_type      (永远写)
      image_path / image_type        (展示用; PDF→svg, 图片→自身)
      image_width / image_height     (单位: PDF 是 point, 图片是 px)

    异常:
      PdfConversionError: 上传失败 (PDF 转换错 / 类型不支持). 已自动清理临时文件.
    """
    from werkzeug.utils import secure_filename
    upload_dir = current_app.config['UPLOAD_FOLDER']
    os.makedirs(upload_dir, exist_ok=True)
    base = f"area_{floor.area_id}_floor_{floor.id}"

    orig_filename = secure_filename(file_obj.filename or '') or 'unknown'
    detected_type = _detect_type(orig_filename, file_obj)

    source_filename = f"{base}.{detected_type}"
    source_full = os.path.join(upload_dir, source_filename)
    file_obj.save(source_full)
    floor.source_path = source_filename
    floor.source_type = detected_type
    floor.original_filename = file_obj.filename or orig_filename
    try:
        floor.file_size = os.path.getsize(source_full)
    except OSError:
        floor.file_size = None

    if detected_type == 'pdf':
        svg_filename = f"{base}.svg"
        svg_full = os.path.join(upload_dir, svg_filename)
        try:
            info = pdf_to_svg(source_full, svg_full)
        except PdfConversionError:
            # 清理已保存的原始文件 + 重置字段
            if os.path.isfile(source_full):
                try: os.remove(source_full)
                except OSError: pass
            floor.source_path = None
            floor.source_type = None
            raise
        floor.image_path = svg_filename
        floor.image_type = 'svg'
        floor.image_width = int(info['width'])
        floor.image_height = int(info['height'])
    else:
        # PNG / JPG: image_path 直接指向原始文件
        floor.image_path = source_filename
        floor.image_type = 'png'  # 展示路径都按 'png' 分支 (含 jpg)
        try:
            from PIL import Image
            with Image.open(source_full) as img:
                floor.image_width, floor.image_height = img.size
        except Exception:
            floor.image_width = None
            floor.image_height = None


def _detect_type(filename: str, file_obj) -> str:
    """同时看文件头 + 扩展名, 返回 'pdf' / 'png' / 'jpg'.
    无法识别抛 PdfConversionError (复用同一异常类型, 让路由统一处理)."""
    head = b''
    try:
        pos = file_obj.tell()
        head = file_obj.read(8)
        file_obj.seek(pos)
    except Exception:
        pass

    if head.startswith(b'%PDF-'):
        return 'pdf'
    if head.startswith(b'\x89PNG'):
        return 'png'
    if head.startswith(b'\xff\xd8\xff'):
        return 'jpg'

    ext = os.path.splitext(filename or '')[1].lower()
    if ext == '.pdf':  return 'pdf'
    if ext == '.png':  return 'png'
    if ext in ('.jpg', '.jpeg'): return 'jpg'

    raise PdfConversionError(f'不支持的文件类型 (仅 PDF / PNG / JPG): {filename}')


def delete_floor_image(floor):
    """删除楼层图纸: image_path + source_path 两份文件都清掉."""
    upload_dir = current_app.config['UPLOAD_FOLDER']
    deleted = set()
    for attr in ('image_path', 'source_path'):
        rel = getattr(floor, attr, None)
        if rel and rel not in deleted:
            full = os.path.join(upload_dir, rel)
            if os.path.isfile(full):
                try: os.remove(full)
                except OSError: pass
            deleted.add(rel)
    floor.image_path = None
    floor.image_width = None
    floor.image_height = None
    floor.image_type = None
    floor.source_path = None
    floor.source_type = None
