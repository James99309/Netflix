import os
import uuid
from datetime import datetime, timezone
from flask import Blueprint, request, jsonify, send_from_directory, current_app
from flask_jwt_extended import create_access_token, get_jwt_identity
from werkzeug.utils import secure_filename
from app.extensions import db
from app.models.user import User
from app.models.log import LoginLog
from app.utils.auth import login_required, role_required
from app.utils.audit import audit_log
from app.utils.data_scope import visible_project_ids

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

    user = User.query.filter_by(account=account).filter(User.deleted_at.is_(None)).first()
    if not user or not user.check_password(password):
        return jsonify({'error': '账号或密码不正确'}), 401

    if user.status != 1:
        return jsonify({'error': '您的账户已被冻结'}), 403

    user.last_login_at = datetime.now(timezone.utc)
    db.session.add(LoginLog(
        user_id=user.id,
        type='login',
        platform='web',
        client=(request.headers.get('User-Agent') or '')[:200],
        ip=request.remote_addr or '',
    ))
    db.session.commit()

    # 附带角色 slug 列表 (JWT + 响应 body)
    from app.utils.auth import user_role_slugs, user_permissions
    role_slugs = user_role_slugs(user.id)
    token = create_access_token(
        identity=str(user.id),
        additional_claims={
            'type': 'admin',
            'role': user.role,     # legacy 字段, 过渡期保留
            'role_slugs': role_slugs,
            'account': user.account,
        },
    )
    user_dict = user.to_dict()
    user_dict['roles'] = role_slugs
    user_dict['permissions'] = sorted(user_permissions(user.id))
    return jsonify({'token': token, 'user': user_dict})


@bp.route('/api/auth/me', methods=['GET'])
@login_required
def me():
    user_id = get_jwt_identity()
    user = User.query.filter_by(id=int(user_id)).filter(User.deleted_at.is_(None)).first()
    if not user:
        return jsonify({'error': '用户不存在'}), 404
    return jsonify(user.to_dict())


@bp.route('/api/auth/me/projects', methods=['GET'])
@login_required
def my_projects():
    """当前用户可见的项目列表。admin 返回全部;其他角色按 data_scope 规则过滤。"""
    from app.models.org import Project, WorkUnit
    user_id = get_jwt_identity()
    user = User.query.filter_by(id=int(user_id)).filter(User.deleted_at.is_(None)).first()
    if not user:
        return jsonify({'error': '用户不存在'}), 404

    q = Project.query.filter(Project.deleted_at.is_(None))
    vids = visible_project_ids(user)
    if vids is not None:
        if not vids:
            return jsonify([])
        q = q.filter(Project.id.in_(vids))
    q = q.order_by(Project.sort_order.asc(), Project.id.asc())
    projects = q.all()

    unit_ids = {p.engineering_unit_id for p in projects if p.engineering_unit_id} \
        | {p.operating_unit_id for p in projects if p.operating_unit_id}
    name_map = {}
    if unit_ids:
        rows = WorkUnit.query.filter(WorkUnit.id.in_(unit_ids)).all()
        name_map = {w.id: w.name for w in rows}
    out = []
    for p in projects:
        d = p.to_dict()
        d['engineering_unit_name'] = name_map.get(p.engineering_unit_id)
        d['operating_unit_name'] = name_map.get(p.operating_unit_id)
        out.append(d)
    return jsonify(out)


@bp.route('/api/auth/change-password', methods=['POST'])
@login_required
@audit_log('change_password', '修改密码')
def change_password():
    user_id = get_jwt_identity()
    user = User.query.filter_by(id=int(user_id)).filter(User.deleted_at.is_(None)).first()
    if not user:
        return jsonify({'error': '用户不存在'}), 404
    data = request.get_json()

    old_password = data.get('old_password', '')
    new_password = data.get('new_password', '')

    if not user.check_password(old_password):
        return jsonify({'error': '原密码不正确'}), 400
    if len(new_password) < 6:
        return jsonify({'error': '新密码至少6位'}), 400
    if new_password == old_password:
        return jsonify({'error': '新密码不能与旧密码相同'}), 400

    user.set_password(new_password)
    user.must_change_password = False
    user.password_changed_at = datetime.now(timezone.utc)
    db.session.commit()
    return jsonify({'ok': True})


# ── User Management (admin only) ─────────────────────────

@bp.route('/api/users', methods=['GET'])
@role_required('admin')
def list_users():
    from app.models.role import Role, UserRole
    q = User.query.filter(User.deleted_at.is_(None))
    # 过滤: role_slug (新, 推荐) / role (旧 legacy, 过渡期兼容)
    if request.args.get('role_slug'):
        slug = request.args['role_slug']
        sub = db.session.query(UserRole.user_id).join(
            Role, Role.id == UserRole.role_id,
        ).filter(Role.slug == slug, Role.deleted_at.is_(None))
        q = q.filter(User.id.in_(sub))
    if request.args.get('role'):
        q = q.filter_by(role=request.args['role'])
    if request.args.get('status'):
        q = q.filter_by(status=int(request.args['status']))
    # 搜索只匹配账号 (之前兼顾 realname/phone, 现在统一简化)
    if request.args.get('q'):
        search = f"%{request.args['q']}%"
        q = q.filter(User.account.ilike(search))

    # 分页
    try:
        page = max(int(request.args.get('page', 1)), 1)
    except ValueError:
        page = 1
    try:
        page_size = min(max(int(request.args.get('page_size', 20)), 1), 200)
    except ValueError:
        page_size = 20

    total = q.count()
    users = q.order_by(User.id).offset((page - 1) * page_size).limit(page_size).all()

    # 批量带出每个 user 的 roles (一次 JOIN 避免 N+1)
    user_ids = [u.id for u in users]
    role_map = {}
    if user_ids:
        rows = db.session.query(UserRole.user_id, Role).join(
            Role, Role.id == UserRole.role_id,
        ).filter(UserRole.user_id.in_(user_ids), Role.deleted_at.is_(None)).all()
        for uid_, r in rows:
            role_map.setdefault(uid_, []).append(r.to_dict())
    items = []
    for u in users:
        d = u.to_dict()
        d['roles'] = role_map.get(u.id, [])
        items.append(d)
    return jsonify({
        'items': items,
        'total': total,
        'page': page,
        'page_size': page_size,
    })


_ROLE_TO_WORK_UNIT_TYPE = {'admin': 0, 'service': 1, 'fire': 2, 'operator': 3}


def _set_user_roles(user_id: int, role_ids: list, assigner: int | None):
    """替换 user 的角色关联 (单角色策略: 一个账户最多绑一个角色)。"""
    from app.models.role import Role, UserRole
    clean_ids = {int(x) for x in (role_ids or []) if x}
    if len(clean_ids) > 1:
        raise ValueError('一个账户只能分配一个角色')
    if clean_ids:
        found = {r.id for r in Role.query.filter(
            Role.id.in_(clean_ids), Role.deleted_at.is_(None),
        ).all()}
        unknown = clean_ids - found
        if unknown:
            raise ValueError(f'unknown role ids: {sorted(unknown)}')
    UserRole.query.filter_by(user_id=user_id).delete()
    for rid in clean_ids:
        db.session.add(UserRole(user_id=user_id, role_id=rid, assigned_by=assigner))


DEFAULT_INITIAL_PASSWORD = '123456'


@bp.route('/api/users', methods=['POST'])
@role_required('admin')
@audit_log('create_user', '创建用户 {account}')
def create_user():
    data = request.get_json()
    account = (data.get('account') or '').strip()
    email = (data.get('email') or '').strip() or None

    if not account:
        return jsonify({'error': '账号不能为空'}), 400
    if User.query.filter_by(account=account).filter(User.deleted_at.is_(None)).first():
        return jsonify({'error': '账号已存在'}), 409
    if email and User.query.filter_by(email=email).filter(User.deleted_at.is_(None)).first():
        return jsonify({'error': '邮箱已存在'}), 409

    # 新账号密码策略: 固定初始密码 123456, 强制首次登录改密。
    # (管理员不再需要在创建时设置密码)
    password = DEFAULT_INITIAL_PASSWORD

    role = data.get('role', 'operator')
    user = User(
        account=account,
        realname=data.get('realname', ''),
        nickname=data.get('nickname', ''),
        phone=data.get('phone', ''),
        email=email,
        avatar=data.get('avatar', ''),
        gender=data.get('gender', ''),
        summary=data.get('summary', ''),
        province=data.get('province', ''),
        city=data.get('city', ''),
        county=data.get('county', ''),
        push_enabled=bool(data.get('push_enabled', False)),
        role=role,
        type=data.get('type', 'admin' if role == 'admin' else 'user'),
        work_unit_type=data.get('work_unit_type', _ROLE_TO_WORK_UNIT_TYPE.get(role, 0)),
        work_unit_id=data.get('work_unit_id'),
        is_vip=bool(data.get('is_vip', False)),
        vip_mode=data.get('vip_mode', ''),
        is_vip_auto_renew=bool(data.get('is_vip_auto_renew', False)),
        vip_auto_renew_mode=data.get('vip_auto_renew_mode', 0),
        must_change_password=True,
    )
    user.set_password(password)
    db.session.add(user)
    db.session.flush()  # 拿到 user.id
    # 新: 可选 role_ids 批量关联
    if 'role_ids' in data:
        try:
            _set_user_roles(user.id, data.get('role_ids') or [], assigner=int(get_jwt_identity()))
        except ValueError as e:
            db.session.rollback()
            return jsonify({'error': str(e)}), 400
    db.session.commit()
    # 响应里带 roles
    from app.models.role import Role, UserRole
    rs = db.session.query(Role).join(UserRole, UserRole.role_id == Role.id) \
        .filter(UserRole.user_id == user.id, Role.deleted_at.is_(None)).all()
    d = user.to_dict()
    d['roles'] = [r.to_dict() for r in rs]
    return jsonify(d), 201


@bp.route('/api/users/<int:uid>', methods=['PUT'])
@role_required('admin')
@audit_log('update_user', '更新用户 #{uid}')
def update_user(uid):
    user = User.query.filter_by(id=uid).filter(User.deleted_at.is_(None)).first_or_404()
    data = request.get_json()

    if user.account == 'admin' and 'account' in data:
        return jsonify({'error': '不能修改超级管理员账号'}), 400

    if 'email' in data:
        new_email = (data.get('email') or '').strip() or None
        if new_email and new_email != user.email:
            exists = User.query.filter(User.email == new_email, User.id != uid) \
                .filter(User.deleted_at.is_(None)).first()
            if exists:
                return jsonify({'error': '邮箱已存在'}), 409
        user.email = new_email

    for key in (
        'realname', 'nickname', 'phone', 'avatar', 'gender', 'summary',
        'province', 'city', 'county', 'role', 'status',
        'type', 'work_unit_type', 'work_unit_id', 'vip_mode', 'vip_auto_renew_mode',
    ):
        if key in data:
            setattr(user, key, data[key])
    for key in ('push_enabled', 'is_vip', 'is_vip_auto_renew'):
        if key in data:
            setattr(user, key, bool(data[key]))

    if 'role' in data and 'work_unit_type' not in data:
        user.work_unit_type = _ROLE_TO_WORK_UNIT_TYPE.get(data['role'], user.work_unit_type)

    if 'password' in data and data['password']:
        if len(data['password']) < 6:
            return jsonify({'error': '密码至少6位'}), 400
        user.set_password(data['password'])

    # 新: 可选 role_ids 替换关联
    if 'role_ids' in data:
        try:
            _set_user_roles(user.id, data.get('role_ids') or [], assigner=int(get_jwt_identity()))
        except ValueError as e:
            db.session.rollback()
            return jsonify({'error': str(e)}), 400

    db.session.commit()
    from app.models.role import Role, UserRole
    rs = db.session.query(Role).join(UserRole, UserRole.role_id == Role.id) \
        .filter(UserRole.user_id == user.id, Role.deleted_at.is_(None)).all()
    d = user.to_dict()
    d['roles'] = [r.to_dict() for r in rs]
    return jsonify(d)


@bp.route('/api/users/<int:uid>', methods=['DELETE'])
@role_required('admin')
@audit_log('delete_user', '删除用户 #{uid}')
def delete_user(uid):
    user = User.query.get_or_404(uid)
    if user.account == 'admin':
        return jsonify({'error': '不能删除超级管理员'}), 400
    user.deleted_at = datetime.now(timezone.utc)
    db.session.commit()
    return jsonify({'ok': True})


@bp.route('/api/users/<int:uid>/status', methods=['PATCH'])
@role_required('admin')
@audit_log('toggle_user_status', '切换用户 #{uid} 启用状态')
def toggle_user_status(uid):
    """启用/禁用账户。body: {status: 0|1}"""
    user = User.query.filter_by(id=uid).filter(User.deleted_at.is_(None)).first_or_404()
    if user.account == 'admin':
        return jsonify({'error': '不能禁用超级管理员'}), 400
    data = request.get_json() or {}
    new_status = int(data.get('status', 1))
    if new_status not in (0, 1):
        return jsonify({'error': 'status 必须为 0 或 1'}), 400
    user.status = new_status
    db.session.commit()
    return jsonify({'ok': True, 'status': user.status})


@bp.route('/api/users/<int:uid>/reset-password', methods=['POST'])
@role_required('admin')
@audit_log('reset_password', '重置用户 #{uid} 密码')
def reset_password(uid):
    """管理员重置用户密码: 统一重置为 DEFAULT_INITIAL_PASSWORD (123456),
    并强制首次登录改密。不再生成随机密码, 简化管理员运维。"""
    user = User.query.filter_by(id=uid).filter(User.deleted_at.is_(None)).first_or_404()
    if user.account == 'admin':
        return jsonify({'error': '不能重置超级管理员密码 (请用超管自己修改)'}), 400

    user.set_password(DEFAULT_INITIAL_PASSWORD)
    user.must_change_password = True
    user.password_changed_at = datetime.now(timezone.utc)
    db.session.commit()

    return jsonify({
        'ok': True,
        'initial_password': DEFAULT_INITIAL_PASSWORD,
        'note': '密码已重置为系统默认值 123456, 该用户下次登录时必须修改密码。',
    })


@bp.route('/api/me/change-password', methods=['POST'])
@login_required
@audit_log('change_password_self', '个人中心改密')
def change_password_self():
    """个人中心改密。若用户处于 must_change_password 态, 不需要输入旧密码。
    body: {new_password, old_password?}"""
    user_id = get_jwt_identity()
    user = User.query.filter_by(id=int(user_id)).filter(User.deleted_at.is_(None)).first()
    if not user:
        return jsonify({'error': '用户不存在'}), 404
    data = request.get_json() or {}
    new_password = data.get('new_password', '')
    old_password = data.get('old_password', '')

    if len(new_password) < 6:
        return jsonify({'error': '新密码至少 6 位'}), 400

    # 非强改态必须输旧密码验证
    if not user.must_change_password:
        if not old_password:
            return jsonify({'error': '请输入当前密码'}), 400
        if not user.check_password(old_password):
            return jsonify({'error': '当前密码不正确'}), 400
        if new_password == old_password:
            return jsonify({'error': '新密码不能与旧密码相同'}), 400

    user.set_password(new_password)
    user.must_change_password = False
    user.password_changed_at = datetime.now(timezone.utc)
    db.session.commit()
    return jsonify({'ok': True})


# ── 头像上传 ──

AVATAR_ALLOWED_EXT = {'.jpg', '.jpeg', '.png'}
AVATAR_MAX_SIZE = 2 * 1024 * 1024  # 2MB


def _avatar_dir():
    # 与 UPLOAD_FOLDER 同一层, 单独一个 avatars 子目录
    return os.path.join(os.path.dirname(current_app.root_path), 'uploads', 'avatars')


@bp.route('/api/me/avatar', methods=['POST'])
@login_required
def upload_my_avatar():
    """个人中心上传头像. multipart: file=<jpg|png>"""
    uid = int(get_jwt_identity())
    user = User.query.filter_by(id=uid, deleted_at=None).first_or_404()

    f = request.files.get('file')
    if not f:
        return jsonify({'error': '缺少 file 字段'}), 400

    orig_name = secure_filename(f.filename or '')
    ext = os.path.splitext(orig_name)[1].lower()
    if ext not in AVATAR_ALLOWED_EXT:
        return jsonify({'error': '仅支持 JPG / PNG 格式'}), 400

    data = f.read()
    if not data:
        return jsonify({'error': '文件为空'}), 400
    if len(data) > AVATAR_MAX_SIZE:
        return jsonify({'error': f'图片超过 {AVATAR_MAX_SIZE // 1024 // 1024}MB 限制'}), 400

    avatar_dir = _avatar_dir()
    os.makedirs(avatar_dir, exist_ok=True)

    # 清理旧的本系统头像文件 (避免孤儿文件堆积)
    if user.avatar and user.avatar.startswith('/uploads/avatars/'):
        old_name = secure_filename(user.avatar.rsplit('/', 1)[-1])
        old_path = os.path.join(avatar_dir, old_name)
        try:
            if os.path.isfile(old_path):
                os.remove(old_path)
        except OSError:
            pass

    new_name = f'u{uid}_{uuid.uuid4().hex}{ext}'
    new_path = os.path.join(avatar_dir, new_name)
    with open(new_path, 'wb') as fp:
        fp.write(data)

    url = f'/uploads/avatars/{new_name}'
    user.avatar = url
    db.session.commit()
    return jsonify({'ok': True, 'avatar': url})


@bp.route('/uploads/avatars/<path:filename>', methods=['GET'])
def serve_avatar(filename):
    """公开 serve 头像文件 (SPA fallback 路由里已排除 /uploads/ 前缀)."""
    return send_from_directory(_avatar_dir(), filename)
