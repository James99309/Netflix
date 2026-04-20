# NetFlex 项目重组：单文件 → Flask Blueprint 模块化

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 将 app.py (1570行) 拆分为模块化结构，零功能损失、零 API 变更、零数据库变更。

**Architecture:** 使用 Flask Blueprint 将路由按业务域拆分，模型按实体分组，工具函数独立提取。db 实例放在 extensions.py 避免循环引用。

**Tech Stack:** Flask 3.1, Flask-SQLAlchemy 3.1, PostgreSQL, 现有依赖不变。

---

## 目标结构

```
netflex/
├── app/
│   ├── __init__.py          # create_app() 工厂
│   ├── extensions.py        # db = SQLAlchemy()
│   ├── models/
│   │   ├── __init__.py      # 统一导出所有 Model
│   │   ├── area.py          # Area, Floor
│   │   ├── device.py        # Device, ProductType, DeviceBinding
│   │   ├── personnel.py     # Personnel
│   │   └── patrol.py        # PatrolCheckpoint, PatrolRoute, PatrolRoutePoint, PatrolPlan, PatrolTask, PatrolCheckin
│   ├── routes/
│   │   ├── __init__.py      # register_blueprints() 注册所有 Blueprint
│   │   ├── areas.py         # /api/areas, /api/floors
│   │   ├── devices.py       # /api/devices, /api/product-types, /api/device-bindings
│   │   ├── personnel.py     # /api/personnel
│   │   ├── patrol.py        # /api/patrol/*
│   │   └── static_files.py  # /, /<path>, /api/map-data
│   ├── utils/
│   │   ├── __init__.py
│   │   ├── image.py         # _save_floor_image, _delete_floor_image
│   │   └── patrol.py        # _ensure_daily_tasks, _update_overdue_tasks
│   └── cli.py               # init-db, drop-db, _seed_demo_data
├── config.py                # 不变
├── run.py                   # 不变
├── requirements.txt         # 不变
├── Dockerfile               # 不变
├── docker-compose.yml       # 不变
├── deploy.sh                # 不变
├── uploads/                 # 不变
└── demo-*.html              # 不变
```

---

### Task 1: 创建 extensions.py — 提取 db 实例

**Files:**
- Create: `app/extensions.py`

**Step 1: 创建文件**

```python
# app/extensions.py
from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()
```

**Step 2: 验证文件存在**

Run: `python -c "from app.extensions import db; print('OK')"`
Expected: OK

---

### Task 2: 提取 Models — 4 个模型文件

**Files:**
- Create: `app/models/__init__.py`
- Create: `app/models/area.py`
- Create: `app/models/device.py`
- Create: `app/models/personnel.py`
- Create: `app/models/patrol.py`

**Step 1: 创建 app/models/area.py**

从 app.py 第 19-89 行提取 `Area` 和 `Floor`，将 `from flask_sqlalchemy import SQLAlchemy` 替换为 `from app.extensions import db`。

**Step 2: 创建 app/models/personnel.py**

从 app.py 第 92-140 行提取 `Personnel`。注意 `to_dict()` 中引用了 `Device`，需要导入。

**Step 3: 创建 app/models/device.py**

从 app.py 第 143-240 行提取 `ProductType`、`Device`、`DeviceBinding`。注意 `Device.to_dict()` 引用了 `ProductType`（同文件内，无需额外导入）。

**Step 4: 创建 app/models/patrol.py**

从 app.py 第 243-419 行提取全部 6 个 Patrol 模型。

**Step 5: 创建 app/models/__init__.py**

```python
from app.models.area import Area, Floor
from app.models.personnel import Personnel
from app.models.device import ProductType, Device, DeviceBinding
from app.models.patrol import (
    PatrolCheckpoint, PatrolRoute, PatrolRoutePoint,
    PatrolPlan, PatrolTask, PatrolCheckin,
)

__all__ = [
    'Area', 'Floor', 'Personnel', 'ProductType', 'Device',
    'DeviceBinding', 'PatrolCheckpoint', 'PatrolRoute',
    'PatrolRoutePoint', 'PatrolPlan', 'PatrolTask', 'PatrolCheckin',
]
```

**Step 6: 验证模型可导入**

Run: `cd /Users/nijie/Documents/netflex && python -c "from app.models import Area, Floor, Personnel, Device, ProductType, DeviceBinding, PatrolCheckpoint, PatrolRoute, PatrolRoutePoint, PatrolPlan, PatrolTask, PatrolCheckin; print('All models OK')"`
Expected: All models OK

---

### Task 3: 提取工具函数

**Files:**
- Create: `app/utils/__init__.py`
- Create: `app/utils/image.py`
- Create: `app/utils/patrol.py`

**Step 1: 创建 app/utils/image.py**

从 app.py 第 1367-1393 行提取 `_save_floor_image()` 和 `_delete_floor_image()`。这两个函数接收 `app` 和 `floor` 参数，改为使用 `flask.current_app`。

```python
import os
from flask import current_app

def save_floor_image(floor, file_obj):
    from werkzeug.utils import secure_filename
    ext = os.path.splitext(file_obj.filename)[1] or '.jpg'
    filename = f"area_{floor.area_id}_floor_{floor.id}{ext}"
    path = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
    file_obj.save(path)
    floor.image_path = filename
    try:
        from PIL import Image
        with Image.open(path) as img:
            floor.image_width, floor.image_height = img.size
    except Exception:
        pass

def delete_floor_image(floor):
    if floor.image_path:
        path = os.path.join(current_app.config['UPLOAD_FOLDER'], floor.image_path)
        if os.path.isfile(path):
            os.remove(path)
        floor.image_path = None
        floor.image_width = None
        floor.image_height = None
```

**Step 2: 创建 app/utils/patrol.py**

从 app.py 第 499-562 行提取 `_ensure_daily_tasks()` 和 `_update_overdue_tasks()`。保持原有逻辑不变。

**Step 3: 创建空的 app/utils/__init__.py**

---

### Task 4: 提取路由 — 5 个 Blueprint 文件

**Files:**
- Create: `app/routes/__init__.py`
- Create: `app/routes/areas.py`
- Create: `app/routes/devices.py`
- Create: `app/routes/personnel.py`
- Create: `app/routes/patrol.py`
- Create: `app/routes/static_files.py`

**Step 1: 创建 app/routes/areas.py**

```python
from flask import Blueprint, request, jsonify, abort
from app.extensions import db
from app.models import Area, Floor
from app.utils.image import save_floor_image, delete_floor_image

bp = Blueprint('areas', __name__)

# 从 app.py 第 584-740 行搬入所有 area 和 floor 路由
# 装饰器从 @app.route 改为 @bp.route
# _save_floor_image(app, floor, image) 改为 save_floor_image(floor, image)
# _delete_floor_image(app, floor) 改为 delete_floor_image(floor)
```

搬入的路由（保持 URL 不变）:
- `GET /api/areas`
- `POST /api/areas`
- `PUT /api/areas/<area_id>`
- `DELETE /api/areas/<area_id>`
- `POST /api/areas/<area_id>/floors`
- `PUT /api/floors/<floor_id>`
- `PUT /api/floors/<floor_id>/image`
- `GET /api/floors/<floor_id>/image`
- `DELETE /api/floors/<floor_id>`
- `PUT /api/floors/reorder`

**Step 2: 创建 app/routes/devices.py**

从 app.py 搬入:
- `GET/POST /api/devices`
- `PUT/DELETE /api/devices/<did>`
- `GET/POST /api/product-types`
- `PUT/DELETE /api/product-types/<pt_id>`
- `GET/POST /api/device-bindings`
- `PUT /api/device-bindings/<bid>`
- `POST /api/device-bindings/<bid>/unbind`

**Step 3: 创建 app/routes/personnel.py**

从 app.py 搬入:
- `GET/POST /api/personnel`
- `PUT/DELETE /api/personnel/<pid>`

**Step 4: 创建 app/routes/patrol.py**

从 app.py 搬入所有 `/api/patrol/*` 路由（第 982-1347 行）。
导入 `from app.utils.patrol import ensure_daily_tasks, update_overdue_tasks`。

**Step 5: 创建 app/routes/static_files.py**

从 app.py 搬入:
- `GET /` (serve demo-map.html)
- `GET /<path:filename>` (serve static files)
- `GET /api/map-data`

**Step 6: 创建 app/routes/__init__.py**

```python
def register_blueprints(app):
    from app.routes.areas import bp as areas_bp
    from app.routes.devices import bp as devices_bp
    from app.routes.personnel import bp as personnel_bp
    from app.routes.patrol import bp as patrol_bp
    from app.routes.static_files import bp as static_bp

    app.register_blueprint(areas_bp)
    app.register_blueprint(devices_bp)
    app.register_blueprint(personnel_bp)
    app.register_blueprint(patrol_bp)
    app.register_blueprint(static_bp)
```

---

### Task 5: 提取 CLI 命令

**Files:**
- Create: `app/cli.py`

**Step 1: 创建 app/cli.py**

从 app.py 第 1398-1570 行提取 `register_cli()`、`_seed_demo_data()`。将 `db` 引用改为 `from app.extensions import db`，模型引用改为 `from app.models import ...`。

---

### Task 6: 重写 app/__init__.py — 组装工厂函数

**Files:**
- Create: `app/__init__.py`

**Step 1: 创建 create_app()**

```python
import os
from flask import Flask
from flask_cors import CORS
from config import Config
from app.extensions import db

def create_app():
    app = Flask(__name__, static_folder=None)
    app.config.from_object(Config)
    CORS(app)
    db.init_app(app)

    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

    from app.routes import register_blueprints
    register_blueprints(app)

    from app.cli import register_cli
    register_cli(app)

    # Auto-migrate (保持原有逻辑不变)
    with app.app_context():
        _auto_migrate()

    return app

def _auto_migrate():
    """从 app.py 第 436-493 行搬入 auto-migrate 逻辑"""
    from sqlalchemy import inspect, text
    from app.models import ProductType, DeviceBinding, PatrolCheckpoint, PatrolRoute, PatrolRoutePoint, PatrolPlan, PatrolTask, PatrolCheckin

    insp = inspect(db.engine)
    if not insp.has_table('areas'):
        return
    # ... (完整搬入原有 auto-migrate 代码)
```

---

### Task 7: 删除旧 app.py 并验证

**Step 1: 备份旧文件**

Run: `cp /Users/nijie/Documents/netflex/app.py /Users/nijie/Documents/netflex/app.py.bak`

**Step 2: 删除旧 app.py**

Run: `rm /Users/nijie/Documents/netflex/app.py`

**Step 3: 本地启动验证**

Run: `cd /Users/nijie/Documents/netflex && python run.py`
Expected: 服务在 port 5001 启动，无报错

**Step 4: 测试核心 API 端点**

```bash
# 测试 areas
curl -s http://localhost:5001/api/areas | python -m json.tool | head -5

# 测试 devices
curl -s http://localhost:5001/api/devices | python -m json.tool | head -5

# 测试 personnel
curl -s http://localhost:5001/api/personnel | python -m json.tool | head -5

# 测试 patrol tasks
curl -s http://localhost:5001/api/patrol/tasks | python -m json.tool | head -5

# 测试 patrol stats
curl -s http://localhost:5001/api/patrol/stats | python -m json.tool

# 测试 product types
curl -s http://localhost:5001/api/product-types | python -m json.tool | head -5

# 测试 map-data
curl -s http://localhost:5001/api/map-data | python -m json.tool | head -5

# 测试 demo 页面
curl -s -o /dev/null -w '%{http_code}' http://localhost:5001/
# Expected: 200
```

**Step 5: 确认所有端点正常后删除备份**

Run: `rm /Users/nijie/Documents/netflex/app.py.bak`

**Step 6: Commit**

```bash
git add app/ && git add -u
git commit -m "refactor: restructure single-file app.py into Flask Blueprint modules"
```

---

## 验证清单

- [ ] 所有 47 个 API 端点路径未变
- [ ] 数据库表结构未变
- [ ] 现有数据完整保留
- [ ] demo HTML 页面正常加载
- [ ] 图片上传/下载正常
- [ ] auto-migrate 逻辑正常
- [ ] CLI 命令 (init-db, drop-db) 正常
- [ ] Docker 构建正常
