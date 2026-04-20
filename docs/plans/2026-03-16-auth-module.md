# 认证模块实现计划

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 为 NetFlex 添加用户认证和角色权限系统，保护现有 API 端点。

**Architecture:** 使用 Flask-JWT-Extended 实现 JWT 认证，werkzeug.security 做密码哈希，装饰器实现角色控制。用户模型参照老系统的 4 种角色类型（管理员/服务单位/消防单位/运营单位），但简化字段。

**Tech Stack:** Flask-JWT-Extended, werkzeug.security (bcrypt/scrypt), PostgreSQL

---

## 老系统角色对照

| work_unit_type | 角色 | 新系统 role 值 |
|---|---|---|
| 0 | 管理员（全部权限） | `admin` |
| 1 | 服务单位（项目/设备/运维） | `service` |
| 2 | 消防单位（消防监测/录音） | `fire` |
| 3 | 运营单位（物业/巡更/工单/人员） | `operator` |

---

### Task 1: 添加依赖 + 配置

**Files:**
- Modify: `requirements.txt`
- Modify: `config.py`

**Step 1: 添加 Flask-JWT-Extended 到 requirements.txt**

在末尾添加:
```
Flask-JWT-Extended==4.7.1
```

**Step 2: 添加 JWT 配置到 config.py**

```python
import os
from datetime import timedelta

BASE_DIR = os.path.abspath(os.path.dirname(__file__))


class Config:
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        'DATABASE_URL',
        'postgresql://nijie@localhost:5432/netflex'
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    UPLOAD_FOLDER = os.path.join(BASE_DIR, 'uploads', 'floor_plans')
    MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB

    # JWT
    JWT_SECRET_KEY = os.environ.get('JWT_SECRET_KEY', 'dev-secret-change-in-production')
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(days=7)
```

**Step 3: 安装依赖**

Run: `cd /Users/nijie/Documents/netflex && pip install Flask-JWT-Extended==4.7.1`

**Step 4: 验证**

Run: `python -c "from flask_jwt_extended import JWTManager; print('OK')"`

---

### Task 2: 创建 User 模型

**Files:**
- Create: `app/models/user.py`
- Modify: `app/models/__init__.py`

**Step 1: 创建 app/models/user.py**

```python
from datetime import datetime, timezone
from werkzeug.security import generate_password_hash, check_password_hash
from app.extensions import db


class User(db.Model):
    __tablename__ = 'users'

    id = db.Column(db.Integer, primary_key=True)
    account = db.Column(db.String(100), unique=True, nullable=False)
    password_hash = db.Column(db.String(256), nullable=False)
    realname = db.Column(db.String(100), default='')
    phone = db.Column(db.String(20), default='')
    role = db.Column(db.String(20), nullable=False, default='operator')  # admin/service/fire/operator
    status = db.Column(db.Integer, default=1)  # 1=active, 0=frozen
    last_login_at = db.Column(db.DateTime)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    updated_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc),
                           onupdate=lambda: datetime.now(timezone.utc))

    def set_password(self, password):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password):
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        return {
            'id': self.id,
            'account': self.account,
            'realname': self.realname,
            'phone': self.phone,
            'role': self.role,
            'status': self.status,
            'last_login_at': self.last_login_at.isoformat() if self.last_login_at else None,
            'created_at': self.created_at.isoformat() if self.created_at else None,
        }
```

**Step 2: 添加 User 到 app/models/__init__.py**

在现有导入中添加:
```python
from app.models.user import User
```

在 `__all__` 列表中添加 `'User'`。

**Step 3: 验证**

Run: `cd /Users/nijie/Documents/netflex && python -c "from app.models import User; print('User model OK')"`

---

### Task 3: 初始化 JWT + 创建 auth 装饰器

**Files:**
- Modify: `app/extensions.py`
- Create: `app/utils/auth.py`

**Step 1: 在 extensions.py 中添加 JWTManager**

```python
from flask_sqlalchemy import SQLAlchemy
from flask_jwt_extended import JWTManager

db = SQLAlchemy()
jwt = JWTManager()
```

**Step 2: 创建 app/utils/auth.py**

```python
from functools import wraps
from flask import jsonify
from flask_jwt_extended import get_jwt, verify_jwt_in_request


def login_required(fn):
    """Require a valid JWT token."""
    @wraps(fn)
    def wrapper(*args, **kwargs):
        verify_jwt_in_request()
        return fn(*args, **kwargs)
    return wrapper


def role_required(*roles):
    """Require the current user to have one of the specified roles."""
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            verify_jwt_in_request()
            claims = get_jwt()
            if claims.get('role') not in roles:
                return jsonify({'error': '权限不足'}), 403
            return fn(*args, **kwargs)
        return wrapper
    return decorator
```

**Step 3: 在 create_app() 中初始化 JWT**

修改 `app/__init__.py`，在 `db.init_app(app)` 之后添加:
```python
from app.extensions import db, jwt
...
jwt.init_app(app)
```

**Step 4: 验证**

Run: `cd /Users/nijie/Documents/netflex && python -c "from app import create_app; app = create_app(); print('JWT initialized OK')"`

---

### Task 4: 创建 auth 路由

**Files:**
- Create: `app/routes/auth.py`
- Modify: `app/routes/__init__.py`

**Step 1: 创建 app/routes/auth.py**

```python
from datetime import datetime, timezone
from flask import Blueprint, request, jsonify
from flask_jwt_extended import (
    create_access_token, get_jwt_identity, get_jwt,
)
from app.extensions import db
from app.models.user import User
from app.utils.auth import login_required, role_required

bp = Blueprint('auth', __name__)


@bp.route('/api/auth/login', methods=['POST'])
def login():
    data = request.get_json()
    account = (data.get('account') or '').strip()
    password = data.get('password') or ''

    if not account:
        return jsonify({'error': '请输入账号'}), 400
    if not password:
        return jsonify({'error': '请输入密码'}), 400

    user = User.query.filter_by(account=account).first()
    if not user or not user.check_password(password):
        return jsonify({'error': '账号或密码不正确'}), 401

    if user.status != 1:
        return jsonify({'error': '您的账户已被冻结'}), 403

    user.last_login_at = datetime.now(timezone.utc)
    db.session.commit()

    token = create_access_token(
        identity=str(user.id),
        additional_claims={'role': user.role, 'account': user.account},
    )
    return jsonify({'token': token, 'user': user.to_dict()})


@bp.route('/api/auth/me', methods=['GET'])
@login_required
def me():
    user_id = get_jwt_identity()
    user = User.query.get(int(user_id))
    if not user:
        return jsonify({'error': '用户不存在'}), 404
    return jsonify(user.to_dict())


@bp.route('/api/auth/change-password', methods=['POST'])
@login_required
def change_password():
    user_id = get_jwt_identity()
    user = User.query.get(int(user_id))
    data = request.get_json()

    old_password = data.get('old_password', '')
    new_password = data.get('new_password', '')

    if not user.check_password(old_password):
        return jsonify({'error': '原密码不正确'}), 400
    if len(new_password) < 6:
        return jsonify({'error': '新密码至少6位'}), 400

    user.set_password(new_password)
    db.session.commit()
    return jsonify({'ok': True})


# ── User Management (admin only) ─────────────────────────

@bp.route('/api/users', methods=['GET'])
@role_required('admin')
def list_users():
    q = User.query
    if request.args.get('role'):
        q = q.filter_by(role=request.args['role'])
    if request.args.get('status'):
        q = q.filter_by(status=int(request.args['status']))
    if request.args.get('q'):
        search = f"%{request.args['q']}%"
        q = q.filter(
            db.or_(
                User.account.ilike(search),
                User.realname.ilike(search),
                User.phone.ilike(search),
            )
        )
    return jsonify([u.to_dict() for u in q.order_by(User.id).all()])


@bp.route('/api/users', methods=['POST'])
@role_required('admin')
def create_user():
    data = request.get_json()
    account = (data.get('account') or '').strip()
    password = data.get('password') or ''

    if not account:
        return jsonify({'error': '账号不能为空'}), 400
    if len(password) < 6:
        return jsonify({'error': '密码至少6位'}), 400
    if User.query.filter_by(account=account).first():
        return jsonify({'error': '账号已存在'}), 409

    user = User(
        account=account,
        realname=data.get('realname', ''),
        phone=data.get('phone', ''),
        role=data.get('role', 'operator'),
    )
    user.set_password(password)
    db.session.add(user)
    db.session.commit()
    return jsonify(user.to_dict()), 201


@bp.route('/api/users/<int:uid>', methods=['PUT'])
@role_required('admin')
def update_user(uid):
    user = User.query.get_or_404(uid)
    data = request.get_json()

    if user.account == 'admin' and 'account' in data:
        return jsonify({'error': '不能修改超级管理员账号'}), 400

    for key in ('realname', 'phone', 'role', 'status'):
        if key in data:
            setattr(user, key, data[key])
    if 'password' in data and data['password']:
        if len(data['password']) < 6:
            return jsonify({'error': '密码至少6位'}), 400
        user.set_password(data['password'])

    db.session.commit()
    return jsonify(user.to_dict())


@bp.route('/api/users/<int:uid>', methods=['DELETE'])
@role_required('admin')
def delete_user(uid):
    user = User.query.get_or_404(uid)
    if user.account == 'admin':
        return jsonify({'error': '不能删除超级管理员'}), 400
    db.session.delete(user)
    db.session.commit()
    return jsonify({'ok': True})
```

**Step 2: 注册 auth Blueprint**

在 `app/routes/__init__.py` 的 `register_blueprints` 函数中添加:
```python
from app.routes.auth import bp as auth_bp
app.register_blueprint(auth_bp)
```

**Step 3: 验证**

Run: `cd /Users/nijie/Documents/netflex && python -c "
from app import create_app
app = create_app()
with app.app_context():
    routes = [r.rule for r in app.url_map.iter_rules() if '/auth' in r.rule or '/users' in r.rule]
    for r in sorted(routes):
        print(r)
"`

Expected:
```
/api/auth/change-password
/api/auth/login
/api/auth/me
/api/users
/api/users/<int:uid>
```

---

### Task 5: auto-migrate 添加 users 表 + 创建默认 admin

**Files:**
- Modify: `app/__init__.py` (在 _auto_migrate 函数中添加)
- Modify: `app/cli.py` (在 seed 函数中添加默认用户)

**Step 1: 在 _auto_migrate() 末尾添加 users 表创建**

```python
from app.models.user import User

if not insp.has_table('users'):
    User.__table__.create(db.engine)
    # Create default admin
    admin = User(account='admin', realname='系统管理员', role='admin')
    admin.set_password('admin123')
    db.session.add(admin)
    db.session.commit()
```

**Step 2: 在 _seed_demo_data() 末尾添加演示用户**

```python
from app.models.user import User

# Demo users
if User.query.count() == 0:
    admin = User(account='admin', realname='系统管理员', role='admin')
    admin.set_password('admin123')
    op = User(account='operator1', realname='张运营', phone='13800000001', role='operator')
    op.set_password('123456')
    svc = User(account='service1', realname='李服务', phone='13800000002', role='service')
    svc.set_password('123456')
    db.session.add_all([admin, op, svc])
```

**Step 3: 验证**

Run: `cd /Users/nijie/Documents/netflex && python -c "
from app import create_app
app = create_app()
client = app.test_client()

# Login
resp = client.post('/api/auth/login', json={'account': 'admin', 'password': 'admin123'})
print(f'Login: {resp.status_code}')
import json
data = json.loads(resp.data)
token = data.get('token')
print(f'Got token: {bool(token)}')
print(f'User role: {data[\"user\"][\"role\"]}')

# Get /api/auth/me
resp = client.get('/api/auth/me', headers={'Authorization': f'Bearer {token}'})
print(f'GET /api/auth/me: {resp.status_code}')

# List users (admin only)
resp = client.get('/api/users', headers={'Authorization': f'Bearer {token}'})
print(f'GET /api/users: {resp.status_code}')

# Unauthenticated access
resp = client.get('/api/users')
print(f'GET /api/users (no token): {resp.status_code} (should be 401)')
"
```

---

### Task 6: 保护现有 API 端点

**Files:**
- Modify: `app/routes/areas.py`
- Modify: `app/routes/devices.py`
- Modify: `app/routes/personnel.py`
- Modify: `app/routes/patrol.py`

**策略:** GET（读取）端点保持公开访问（地图展示等需要），POST/PUT/DELETE（写入）端点添加 `@login_required`。

**Step 1: 为每个路由文件添加 import**

在每个路由文件顶部添加:
```python
from app.utils.auth import login_required
```

**Step 2: 为写入端点添加装饰器**

在以下端点的函数定义前添加 `@login_required`:

areas.py:
- `create_area`, `update_area`, `delete_area`
- `create_floor`, `update_floor`, `replace_floor_image`, `delete_floor`, `reorder_floors`

devices.py:
- `create_device`, `update_device`, `delete_device`
- `create_product_type`, `update_product_type`, `delete_product_type`
- `create_device_binding`, `update_device_binding`, `unbind_device`

personnel.py:
- `create_personnel`, `update_personnel`, `delete_personnel`

patrol.py:
- `create_patrol_checkpoint`, `update_patrol_checkpoint`, `delete_patrol_checkpoint`
- `create_patrol_route`, `update_patrol_route`, `delete_patrol_route`
- `create_patrol_plan`, `update_patrol_plan`, `delete_patrol_plan`
- `create_patrol_task`
- `create_patrol_checkin`

**Step 3: 验证**

Run: 测试未认证的写操作被拒绝，已认证的写操作正常:
```bash
cd /Users/nijie/Documents/netflex && python -c "
from app import create_app
import json
app = create_app()
client = app.test_client()

# Unauthenticated write should fail
resp = client.post('/api/areas', json={'name': 'test', 'center': [121, 31]})
print(f'POST /api/areas (no token): {resp.status_code} (expect 401)')

# Authenticated write should work
resp = client.post('/api/auth/login', json={'account': 'admin', 'password': 'admin123'})
token = json.loads(resp.data)['token']
headers = {'Authorization': f'Bearer {token}'}

resp = client.post('/api/areas', json={'name': '__auth_test__', 'center': [121, 31]}, headers=headers)
print(f'POST /api/areas (with token): {resp.status_code} (expect 201)')
area_id = json.loads(resp.data)['id']

# Read should still work without token
resp = client.get('/api/areas')
print(f'GET /api/areas (no token): {resp.status_code} (expect 200)')

# Cleanup
client.delete(f'/api/areas/{area_id}', headers=headers)
print('Auth protection verified!')
"
```

**Step 4: Commit**

```bash
git add app/ config.py requirements.txt
git commit -m "feat: add JWT authentication with role-based access control

- User model with bcrypt password hashing and 4 roles (admin/service/fire/operator)
- Login, profile, change-password endpoints
- Admin-only user management (CRUD)
- @login_required decorator on all write endpoints
- GET endpoints remain public for map/dashboard display
- Default admin account created on first run"
```

---

## 验证清单

- [ ] `POST /api/auth/login` 返回 JWT token
- [ ] `GET /api/auth/me` 返回当前用户信息（需 token）
- [ ] `POST /api/auth/change-password` 修改密码
- [ ] `GET /api/users` 仅 admin 可访问
- [ ] `POST /api/users` 创建用户（admin only）
- [ ] `PUT /api/users/<id>` 更新用户（admin only）
- [ ] `DELETE /api/users/<id>` 删除用户（禁止删除 admin）
- [ ] 所有 GET 端点仍然公开可访问
- [ ] 所有 POST/PUT/DELETE 端点需要 token
- [ ] 未认证请求返回 401
- [ ] 权限不足返回 403
- [ ] 现有 47 个端点全部正常
