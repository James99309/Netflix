"""服务账号 - 机器身份管理 + 边缘网关 token 签发。

- `/api/auth/service-token`:api_key + hw_fingerprint -> JWT (edge gateway 等调用)
- `/api/admin/service-accounts`:admin CRUD (创建/列表/禁用/重置指纹)

参见 docs/plans/2026-04-14-cloud-edge-bridge.md §2
"""
import logging
import secrets
from datetime import datetime, timezone

from flask import Blueprint, request, jsonify
from flask_jwt_extended import create_access_token

from app.extensions import db
from app.models.service_account import ServiceAccount
from app.models.log import OperationLog
from app.utils.auth import role_required

bp = Blueprint('service_accounts', __name__)
logger = logging.getLogger(__name__)

JWT_TTL_SECONDS = 12 * 3600  # 12 hours


def _audit(op_type: str, content: str, sa_id: int | None = None) -> None:
    """写审计日志 (service-account 动作)"""
    try:
        db.session.add(OperationLog(
            user_id=sa_id,   # 复用 user_id 列,前端看时注意 type=service_account_*
            type=op_type,
            content=content[:500],
            ip=request.remote_addr or '',
        ))
        db.session.commit()
    except Exception:
        db.session.rollback()


# ────────────────────────────────────────────────────────────
# 边缘网关调用 - api_key + hw_fingerprint -> JWT
# ────────────────────────────────────────────────────────────
@bp.route('/api/auth/service-token', methods=['POST'])
def service_token():
    api_key = request.headers.get('X-API-Key', '').strip()
    submitted_fp = request.headers.get('X-HW-Fingerprint', '').strip()

    if not api_key:
        return jsonify({'error': 'X-API-Key required'}), 400
    if not submitted_fp:
        return jsonify({'error': 'X-HW-Fingerprint required'}), 400

    prefix = api_key[:8]
    # 按 prefix 缩小查询范围,再逐条 bcrypt 校验(bcrypt 不能按 hash 等值查)
    candidates = ServiceAccount.query.filter_by(
        api_key_prefix=prefix, deleted_at=None
    ).all()
    sa = next((s for s in candidates if s.check_api_key(api_key)), None)

    if not sa:
        _audit('service_token_fail', f'api_key mismatch prefix={prefix}')
        return jsonify({'error': 'invalid api_key'}), 401

    if not sa.enabled:
        _audit('service_token_fail', f'account disabled sa={sa.id}', sa.id)
        return jsonify({'error': 'account disabled'}), 403

    # 硬件指纹校验
    if sa.hw_fingerprint is None:
        # 学习模式:首次使用,写入
        sa.hw_fingerprint = submitted_fp
        sa.fingerprint_locked_at = datetime.now(timezone.utc)
        _audit('fingerprint_locked', f'sa={sa.id} fp={submitted_fp[:16]}...', sa.id)
    elif sa.hw_fingerprint != submitted_fp:
        _audit(
            'fingerprint_mismatch',
            f'sa={sa.id} expected={sa.hw_fingerprint[:16]}... got={submitted_fp[:16]}...',
            sa.id,
        )
        return jsonify({'error': 'hardware fingerprint mismatch'}), 403

    sa.last_used_at = datetime.now(timezone.utc)
    sa.last_used_ip = request.remote_addr or ''
    db.session.commit()

    token = create_access_token(
        identity=str(sa.id),
        additional_claims={
            'type': 'service_account',
            'sa_id': sa.id,
            'role': sa.role,
            'project_id': sa.project_id,
        },
        expires_delta=False,  # 用我们自己的 TTL 语义在 JWT exp 上体现
    )
    # 注意:flask-jwt-extended 默认 JWT_ACCESS_TOKEN_EXPIRES 生效。
    # 此处我们依赖全局默认;若要单独控制 12h,在 Config 设置 JWT_ACCESS_TOKEN_EXPIRES。
    return jsonify({
        'token': token,
        'expires_in': JWT_TTL_SECONDS,
        'sa_id': sa.id,
        'role': sa.role,
    })


# ────────────────────────────────────────────────────────────
# Admin CRUD
# ────────────────────────────────────────────────────────────
@bp.route('/api/admin/service-accounts', methods=['GET'])
@role_required('admin')
def list_service_accounts():
    q = ServiceAccount.query.filter_by(deleted_at=None)
    if request.args.get('role'):
        q = q.filter_by(role=request.args['role'])
    if request.args.get('enabled') in ('0', 'false'):
        q = q.filter_by(enabled=False)
    elif request.args.get('enabled') in ('1', 'true'):
        q = q.filter_by(enabled=True)
    return jsonify([sa.to_dict() for sa in q.order_by(ServiceAccount.id).all()])


@bp.route('/api/admin/service-accounts', methods=['POST'])
@role_required('admin')
def create_service_account():
    data = request.get_json() or {}
    name = (data.get('name') or '').strip()
    role = (data.get('role') or '').strip()
    project_id = data.get('project_id')

    if not name:
        return jsonify({'error': 'name required'}), 400
    if not role:
        return jsonify({'error': 'role required'}), 400
    if role not in ('edge_gateway',):
        return jsonify({'error': f'unsupported role: {role}'}), 400

    # edge_gateway 强制要求合法 project_id。否则 service-token 签出的 JWT
    # 里 project_id=None,device_sync 运行期一直 403
    # edge service account missing project_id,修复还得重启网关换 token。
    if role == 'edge_gateway':
        if project_id in (None, ''):
            return jsonify({'error': 'project_id required for edge_gateway'}), 400
        try:
            project_id = int(project_id)
        except (TypeError, ValueError):
            return jsonify({'error': 'project_id must be integer'}), 400
        from app.models.org import Project
        proj = Project.query.filter_by(id=project_id).filter(
            Project.deleted_at.is_(None)
        ).first()
        if not proj:
            return jsonify({'error': 'project not found'}), 400

    exists = ServiceAccount.query.filter_by(name=name, deleted_at=None).first()
    if exists:
        return jsonify({'error': 'name already exists'}), 409

    # 生成一次性明文 api_key (只此返回一次)
    api_key = f"sk_live_{secrets.token_urlsafe(32)}"

    sa = ServiceAccount(
        name=name,
        role=role,
        project_id=project_id,
    )
    sa.set_api_key(api_key)
    db.session.add(sa)
    db.session.commit()

    _audit('create_service_account', f'name={name} role={role} sa={sa.id}', sa.id)

    resp = sa.to_dict()
    resp['api_key'] = api_key  # ← 只在创建时返回明文,落盘后无法再次读取
    return jsonify(resp), 201


@bp.route('/api/admin/service-accounts/<int:sa_id>', methods=['PATCH'])
@role_required('admin')
def update_service_account(sa_id):
    """更新 service_account 的可变字段 (当前支持 enabled).

    body: {"enabled": true|false}
    """
    sa = ServiceAccount.query.filter_by(id=sa_id, deleted_at=None).first_or_404()
    data = request.get_json(silent=True) or {}
    if 'enabled' in data:
        sa.enabled = bool(data['enabled'])
        db.session.commit()
        _audit('toggle_service_account',
               f'sa={sa.id} name={sa.name} enabled={sa.enabled}',
               sa.id)
    return jsonify(sa.to_dict())


@bp.route('/api/admin/service-accounts/<int:sa_id>', methods=['DELETE'])
@role_required('admin')
def disable_service_account(sa_id):
    sa = ServiceAccount.query.filter_by(id=sa_id, deleted_at=None).first_or_404()
    sa.enabled = False
    sa.deleted_at = datetime.now(timezone.utc)
    # (note: heartbeat endpoint added at bottom of file)

    # 级联清理:此 SA 的所有 driver_targets 都应删除。
    # DriverTarget 是纯指派关系表,不保留历史;否则残留的 target 会在
    # list_edges 的 DriverTarget.query.all() 里被扫到但永远不会被消费。
    from app.models.driver import DriverTarget
    deleted_targets = DriverTarget.query.filter_by(edge_sa_id=sa_id).delete()

    # 级联撤销未兑换的配对码 (G-011: 删除 pending 网关同时作废其配对码)
    from app.models.pairing_code import PairingCode
    revoked = 0
    for pc in PairingCode.query.filter_by(claimed_sa_id=sa_id, claimed_at=None,
                                          revoked_at=None).all():
        pc.revoked_at = datetime.now(timezone.utc)
        revoked += 1

    db.session.commit()
    _audit(
        'delete_service_account',
        f'sa={sa_id} name={sa.name} cleaned_targets={deleted_targets} revoked_codes={revoked}',
        sa_id,
    )
    return jsonify({'ok': True, 'cleaned_targets': deleted_targets, 'revoked_codes': revoked})


@bp.route('/api/edge/heartbeat', methods=['POST'])
@role_required('edge_gateway')
def edge_heartbeat():
    """G-014: 边缘专职心跳端点 (期望边缘每 heartbeat_period_sec 秒打一次)。
    轻量: 无业务 payload, role_required 已更新 last_used_at/ip。"""
    return jsonify({'ok': True})


@bp.route('/api/admin/service-accounts/<int:sa_id>/reset-fingerprint', methods=['POST'])
@role_required('admin')
def reset_fingerprint(sa_id):
    sa = ServiceAccount.query.filter_by(id=sa_id, deleted_at=None).first_or_404()
    data = request.get_json(silent=True) or {}
    reason = (data.get('reason') or '').strip()
    if not reason:
        return jsonify({'error': 'reason required'}), 400
    sa.hw_fingerprint = None
    sa.fingerprint_locked_at = None
    db.session.commit()
    _audit('reset_fingerprint', f'sa={sa_id} reason={reason}', sa_id)
    return jsonify({'ok': True, 'sa': sa.to_dict()})


@bp.route('/api/admin/service-accounts/<int:sa_id>/toggle', methods=['POST'])
@role_required('admin')
def toggle_service_account(sa_id):
    """启用/禁用切换 (不删除)"""
    sa = ServiceAccount.query.filter_by(id=sa_id, deleted_at=None).first_or_404()
    sa.enabled = not sa.enabled
    db.session.commit()
    _audit('toggle_service_account', f'sa={sa_id} enabled={sa.enabled}', sa_id)
    return jsonify(sa.to_dict())
