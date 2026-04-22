"""配对码 CRUD + 边缘兑换端点。

安全要点:
  - 兑换端点 /api/gateway/claim 无需 JWT (code 本身就是凭证), 但必须给速率限制 (未实现,TODO)
  - 兑换成功后 api_key 明文只在响应体返回一次
  - 同一个 code 只能兑换一次;兑换后进入 claimed 态
"""

import logging
import secrets
from datetime import datetime, timedelta, timezone

from flask import Blueprint, jsonify, request

from app.extensions import db
from app.models import PairingCode, ServiceAccount, Project
from app.models.log import OperationLog
from app.utils.auth import role_required
from flask_jwt_extended import get_jwt, verify_jwt_in_request
from flask_jwt_extended.exceptions import NoAuthorizationError


bp = Blueprint('pairing_codes', __name__)
logger = logging.getLogger(__name__)

# 字母数字,排除易混字符 (0/O/1/I/l)
_CODE_ALPHABET = '23456789ABCDEFGHJKLMNPQRSTUVWXYZ'
_CODE_HALF_LEN = 4  # 每段长度, 完整 code = XXXX-XXXX


def _generate_code() -> str:
    """返回 8 位 alphabet + 连字符分隔, 如 'A3K9-M7PZ'。冲突概率极低 (32^8=~10^12)。"""
    for _ in range(10):
        s = ''.join(secrets.choice(_CODE_ALPHABET) for _ in range(_CODE_HALF_LEN * 2))
        code = f'{s[:_CODE_HALF_LEN]}-{s[_CODE_HALF_LEN:]}'
        if not PairingCode.query.filter_by(code=code).first():
            return code
    raise RuntimeError('failed to generate unique pairing code')


def _current_user_id():
    try:
        verify_jwt_in_request(optional=True)
        claims = get_jwt() or {}
        sub = claims.get('sub')
        return sub if isinstance(sub, int) else None
    except NoAuthorizationError:
        return None


def _audit(op_type: str, content: str) -> None:
    try:
        db.session.add(OperationLog(
            user_id=_current_user_id(),
            type=op_type,
            content=content[:500],
            ip=request.remote_addr or '',
        ))
        db.session.commit()
    except Exception:
        db.session.rollback()


# ════════════════════════════════════════════════════════════
# Admin: 创建 / 列出 / 撤销
# ════════════════════════════════════════════════════════════

@bp.route('/api/admin/pairing-codes', methods=['POST'])
@role_required('admin')
def create_pairing_code():
    """
    body: {name, project_id?, description?, expires_in_seconds?}
      - expires_in_seconds 默认 900 (15 min), 最大 86400 (24h)
    """
    data = request.get_json(silent=True) or {}
    name = (data.get('name') or '').strip()
    project_id = data.get('project_id') or None
    system_id = data.get('system_id') or None
    description = (data.get('description') or '').strip() or None
    ttl = int(data.get('expires_in_seconds') or 900)
    ttl = max(60, min(86400, ttl))

    if not name:
        return jsonify({'error': 'name required'}), 400

    # 名字必须与目前任何 SA 不冲突 (因为兑换会创建同名 SA)
    existing = ServiceAccount.query.filter_by(name=name, deleted_at=None).first()
    if existing:
        return jsonify({'error': f'gateway name "{name}" already in use'}), 409

    if project_id:
        p = Project.query.filter_by(id=project_id).first()
        if not p:
            return jsonify({'error': f'project {project_id} not found'}), 404

    code = _generate_code()
    now = datetime.now(timezone.utc)

    # 预建 SA (pending 态) → 网关列表立刻能看到"等待配对"行
    placeholder_key = f'sk_pending_{secrets.token_urlsafe(16)}'
    sa = ServiceAccount(
        name=name,
        role='edge_gateway',
        project_id=project_id,
        system_id=system_id,  # 阶段 3: 预归属业务系统
        enabled=False,  # 未兑换前不可用
    )
    sa.set_api_key(placeholder_key)
    db.session.add(sa)
    db.session.flush()  # 拿到 sa.id

    pc = PairingCode(
        code=code,
        name=name,
        project_id=project_id,
        description=description,
        created_by=_current_user_id(),
        created_at=now,
        expires_at=now + timedelta(seconds=ttl),
        claimed_sa_id=sa.id,  # 预留引用, claimed_at 为空代表尚未兑换
    )
    db.session.add(pc)
    db.session.commit()

    _audit('create_pairing_code', f'code_id={pc.id} sa_id={sa.id} name={name} ttl={ttl}s')

    body = pc.to_dict(include_code=True)
    body['sa_id'] = sa.id
    return jsonify(body), 201


@bp.route('/api/admin/pairing-codes', methods=['GET'])
@role_required('admin')
def list_pairing_codes():
    """列表. 默认隐藏已兑换超过 7 天 / 已撤销超过 7 天的历史条目;
    传 ?all=1 看全部。"""
    include_all = request.args.get('all', '').lower() in ('1', 'true', 'yes')
    q = PairingCode.query.order_by(PairingCode.created_at.desc())
    if not include_all:
        cutoff = datetime.now(timezone.utc) - timedelta(days=7)
        from sqlalchemy import or_, and_
        q = q.filter(or_(
            PairingCode.claimed_at.is_(None),
            PairingCode.claimed_at > cutoff,
        )).filter(or_(
            PairingCode.revoked_at.is_(None),
            PairingCode.revoked_at > cutoff,
        ))
    items = [pc.to_dict(include_code=True) for pc in q.all()]
    return jsonify({'items': items, 'total': len(items)})


@bp.route('/api/admin/service-accounts/<int:sa_id>/pairing-code', methods=['GET'])
@role_required('admin')
def get_sa_pairing_code(sa_id):
    """返回某 pending SA 当前的配对码信息 (status=pending 或 expired)。
    已 claim/revoke 的码不返回。"""
    pc = PairingCode.query.filter_by(claimed_sa_id=sa_id, revoked_at=None, claimed_at=None) \
        .order_by(PairingCode.created_at.desc()).first()
    if not pc:
        return jsonify({'error': 'no pairing code for this sa'}), 404
    return jsonify(pc.to_dict(include_code=True))


@bp.route('/api/admin/service-accounts/<int:sa_id>/regenerate-pairing', methods=['POST'])
@role_required('admin')
def regenerate_sa_pairing(sa_id):
    """为已存在的 pending SA 重发配对码。
    - 作废该 SA 下所有未 claim 的旧码
    - 新生成一个配对码, 继承原 name/project_id/description
    - 若 SA 已 claim (fingerprint_locked_at 非空), 拒绝
    """
    sa = ServiceAccount.query.filter_by(id=sa_id, deleted_at=None).first_or_404()
    if sa.fingerprint_locked_at:
        return jsonify({'error': 'sa already paired; delete and re-create instead'}), 409

    data = request.get_json(silent=True) or {}
    ttl = int(data.get('expires_in_seconds') or 900)
    ttl = max(60, min(86400, ttl))

    # 作废旧码
    now = datetime.now(timezone.utc)
    revoked = 0
    for old in PairingCode.query.filter_by(
        claimed_sa_id=sa.id, claimed_at=None, revoked_at=None).all():
        old.revoked_at = now
        revoked += 1

    # 生成新码
    new_code = _generate_code()
    old_description = None
    old_pc = PairingCode.query.filter_by(claimed_sa_id=sa.id) \
        .order_by(PairingCode.created_at.desc()).first()
    if old_pc:
        old_description = old_pc.description

    pc = PairingCode(
        code=new_code,
        name=sa.name,
        project_id=sa.project_id,
        description=old_description,
        created_by=_current_user_id(),
        created_at=now,
        expires_at=now + timedelta(seconds=ttl),
        claimed_sa_id=sa.id,
    )
    db.session.add(pc)
    db.session.commit()

    _audit('regenerate_pairing_code',
           f'sa_id={sa.id} revoked={revoked} new_code_id={pc.id} ttl={ttl}s')

    body = pc.to_dict(include_code=True)
    body['sa_id'] = sa.id
    body['revoked_count'] = revoked
    return jsonify(body), 201


@bp.route('/api/admin/pairing-codes/<int:code_id>', methods=['DELETE'])
@role_required('admin')
def revoke_pairing_code(code_id):
    pc = PairingCode.query.filter_by(id=code_id).first_or_404()
    if pc.claimed_at:
        return jsonify({'error': 'already claimed, cannot revoke'}), 409
    if pc.revoked_at:
        return jsonify({'ok': True, 'note': 'already revoked'})
    pc.revoked_at = datetime.now(timezone.utc)
    db.session.commit()
    _audit('revoke_pairing_code', f'code_id={pc.id} name={pc.name}')
    return jsonify({'ok': True})


# ════════════════════════════════════════════════════════════
# Edge: 兑换 (无需 JWT, code 就是凭证)
# ════════════════════════════════════════════════════════════

@bp.route('/api/gateway/claim', methods=['POST'])
def claim_pairing_code():
    """
    body: {code, hw_fingerprint}
    返回: {api_key, sa_id, name, project_id}
      - api_key 只在本次响应里明文返回一次
      - 边缘收到后写入 .env 作为 CLOUD_API_KEY
    """
    data = request.get_json(silent=True) or {}
    code = (data.get('code') or '').strip().upper()
    fp = (data.get('hw_fingerprint') or '').strip()

    if not code or not fp:
        return jsonify({'error': 'code and hw_fingerprint required'}), 400
    if len(fp) < 16:
        return jsonify({'error': 'invalid hw_fingerprint'}), 400

    pc = PairingCode.query.filter_by(code=code).first()
    if not pc:
        return jsonify({'error': 'invalid code'}), 404

    status = pc.status()
    if status != 'pending':
        return jsonify({'error': f'code {status}'}), 409

    # 取预建的 SA (创建 code 时已建);若被手工删除则 404
    sa = ServiceAccount.query.filter_by(id=pc.claimed_sa_id, deleted_at=None).first()
    if not sa:
        return jsonify({'error': 'pending gateway was deleted; regenerate pairing code'}), 410

    # 重新签发真实 api_key + 锁定指纹 + 启用
    api_key = f'sk_live_{secrets.token_urlsafe(32)}'
    sa.set_api_key(api_key)
    sa.hw_fingerprint = fp
    sa.fingerprint_locked_at = datetime.now(timezone.utc)
    sa.enabled = True

    pc.claimed_at = datetime.now(timezone.utc)
    pc.claimed_fingerprint = fp
    pc.claimed_ip = request.remote_addr or ''
    db.session.commit()

    logger.info('pairing_code claimed: code_id=%s sa=%s fp=%s... ip=%s',
                pc.id, sa.id, fp[:12], pc.claimed_ip)

    return jsonify({
        'api_key': api_key,
        'sa_id': sa.id,
        'name': sa.name,
        'project_id': sa.project_id,
    }), 201
