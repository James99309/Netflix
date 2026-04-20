import os
from flask import current_app


def save_floor_image(floor, file_obj):
    """Save uploaded image to disk and update floor record."""
    from werkzeug.utils import secure_filename
    ext = os.path.splitext(file_obj.filename)[1] or '.jpg'
    filename = f"area_{floor.area_id}_floor_{floor.id}{ext}"
    path = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
    file_obj.save(path)
    floor.image_path = filename

    # Try to get image dimensions
    try:
        from PIL import Image
        with Image.open(path) as img:
            floor.image_width, floor.image_height = img.size
    except Exception:
        pass


def delete_floor_image(floor):
    """Delete floor image file from disk."""
    if floor.image_path:
        path = os.path.join(current_app.config['UPLOAD_FOLDER'], floor.image_path)
        if os.path.isfile(path):
            os.remove(path)
        floor.image_path = None
        floor.image_width = None
        floor.image_height = None
