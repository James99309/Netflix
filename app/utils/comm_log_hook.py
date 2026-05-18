"""通信日志 hook — 平台入站接口装饰器。

给接收"边缘网关→平台"的端点(alarms/batch, devices/by-code PATCH, recordings,
talkie-reports, drivers/me/report-status, devices/by-code/<code>/params)加上
@log_edge_inbound,自动记录 payload + 响应码 → comm_logs(source=platform,
target=edge, direction=recv)。

只有 JWT 身份是 edge_gateway 时才记录(避免 admin 直接调接口也被记)。
"""
import json
import logging
from datetime import datetime, timezone
from functools import wraps

from flask import request, g
from flask_jwt_extended import verify_jwt_in_request, get_jwt

logger = logging.getLogger(__name__)

_PAYLOAD_MAX = 4096


def log_edge_inbound(func):
    @wraps(func)
    def wrapper(*args, **kwargs):
        # Pre: capture body + identify edge_gateway caller
        try:
            verify_jwt_in_request(optional=True)
            claims = get_jwt() or {}
        except Exception:
            claims = {}

        is_edge = (claims.get('role') == 'edge_gateway'
                   and claims.get('type') == 'service_account')
        if is_edge:
            try:
                raw = request.get_data(cache=True, as_text=False) or b''
                body_text = raw[:_PAYLOAD_MAX].decode('utf-8', errors='replace')
                body_size = len(raw)
            except Exception:
                body_text = ''
                body_size = 0
            edge_sa_id = claims.get('sub')
            try:
                edge_sa_id = int(edge_sa_id) if edge_sa_id is not None else None
            except Exception:
                edge_sa_id = None
            g._comm_inbound = {
                'edge_sa_id': edge_sa_id,
                'body_text': body_text,
                'body_size': body_size,
                'start_ts': datetime.now(timezone.utc),
            }

        # Execute handler
        resp = func(*args, **kwargs)

        # Post: record only if we captured edge request
        rec = g.pop('_comm_inbound', None)
        if rec is not None:
            try:
                _record_inbound(resp, rec)
            except Exception as e:
                logger.warning('comm_log inbound record failed: %s', e)
        return resp
    return wrapper


def _extract_status_code(resp) -> int | None:
    """Flask handler 返回可能是 Response / tuple / str / dict。"""
    try:
        if resp is None:
            return 200
        if isinstance(resp, tuple):
            # (body, status) 或 (body, status, headers)
            if len(resp) >= 2 and isinstance(resp[1], int):
                return resp[1]
            return 200
        if hasattr(resp, 'status_code'):
            return resp.status_code
        return 200
    except Exception:
        return None


def _resolve_effective_version_id(edge_sa_id, device_id):
    """G-022: 查该日志产生时, 该网关激活的驱动版本 id。

    策略:
    - 该网关只有 1 个 active driver_target → 直接用它的 applied_version_id or version_id
    - 多个 active target → 通过 device → product_type → 驱动版本 device_models 匹配
    - 推不出 → None
    """
    if not edge_sa_id:
        return None
    from app.models import DriverTarget
    targets = DriverTarget.query.filter_by(
        edge_sa_id=edge_sa_id, is_active=True, deleted_at=None,
    ).all()
    if not targets:
        return None
    if len(targets) == 1:
        t = targets[0]
        return t.applied_version_id or t.version_id

    # 多个 active: 通过 device_id 反推
    if device_id:
        from app.models import Device, ProductType, DriverVersion
        dev = Device.query.get(device_id)
        if dev and dev.device_type_id:
            pt = ProductType.query.get(dev.device_type_id)
            if pt:
                model = pt.model or pt.name
                # 在 targets 里找 device_models 包含该 model 的
                for t in targets:
                    v = DriverVersion.query.get(t.applied_version_id or t.version_id)
                    if v and model in (v.device_models or []):
                        return v.id
    return None


def _record_inbound(resp, rec: dict):
    from app.extensions import db
    from app.models import CommLog, Device

    # Try to extract devCode from json body for device_id linkage
    dev_code = None
    device_id = None
    try:
        if request.is_json:
            data = request.get_json(silent=True) or {}
            for k in ('devCode', 'device_code', 'code'):
                v = data.get(k)
                if v:
                    dev_code = str(v)
                    break
            # batch events may carry devCode in first item
            if not dev_code:
                for k in ('events', 'logs', 'params'):
                    arr = data.get(k)
                    if isinstance(arr, list) and arr and isinstance(arr[0], dict):
                        v = arr[0].get('devCode') or arr[0].get('device_code')
                        if v:
                            dev_code = str(v)
                            break
    except Exception:
        pass
    # URL-embedded code (PATCH /devices/by-code/<code> ...)
    if not dev_code:
        try:
            path_parts = (request.path or '').split('/')
            if 'by-code' in path_parts:
                idx = path_parts.index('by-code')
                if idx + 1 < len(path_parts):
                    dev_code = path_parts[idx + 1]
        except Exception:
            pass
    dev_obj = None
    if dev_code:
        try:
            dev = Device.query.filter_by(device_code=dev_code).filter(Device.deleted_at.is_(None)).first()
            if dev:
                device_id = dev.id
                dev_obj = dev
                # G-023 + G-024 S3.1: 接 last_seen_at — 边缘任何设备相关 push 都算 "看见过".
                # 注意 dev.last_seen_at 是 DB TIMESTAMP (naive), datetime.now(tz=utc) 是 aware,
                # Python3 naive vs aware 比较抛 TypeError 被外层 except 吞掉 → last_seen_at 永远不更新.
                # 这里统一用 naive UTC 写入 + 比较, 跟 DB 列语义一致.
                _now_naive = datetime.utcnow()
                if not dev.last_seen_at or dev.last_seen_at < _now_naive:
                    dev.last_seen_at = _now_naive
        except Exception:
            pass

    # G-022: 查该网关此刻 active 的驱动版本
    effective_version_id = _resolve_effective_version_id(
        rec.get('edge_sa_id'), device_id,
    )

    # G-024 S3.6: driver_name 用 device_type 反查 (永远非空), 代替之前的 None.
    # None 让 OR NULL filter 把所有 platform→edge 入站记录混进每个驱动视图.
    # 注意 platform.devices.device_type 是中文 ('近端机'/'信道机'/...), 但
    # CommLogPanel 调 API 传入的 driver_name 是英文 slug, 这里需要中→英翻译,
    # 跟边缘 comm_log.driver_name 对齐. 未覆盖的中文型号原样回退避免漏数据.
    _driver_name = None
    if dev_obj:
        _CN_TO_EN_DEVICE_TYPE = {
            '信道机': 'channel_machine',
            '近端机': 'near_end_machine',
            '远端机': 'far_end_machine',
            '对讲机': 'walkie_talkie',
            '智能座充': 'charging_cabinet',
        }
        _driver_name = _CN_TO_EN_DEVICE_TYPE.get(dev_obj.device_type, dev_obj.device_type)

    log = CommLog(
        ts=rec.get('start_ts') or datetime.now(timezone.utc),
        edge_sa_id=rec.get('edge_sa_id'),
        driver_name=_driver_name,
        device_code=dev_code,
        device_id=device_id,
        source='platform',
        target='edge',
        direction='recv',
        protocol='http',
        endpoint=f'{request.method} {request.path}',
        payload=rec.get('body_text'),
        payload_size=rec.get('body_size'),
        status_code=_extract_status_code(resp),
        error=None,
        effective_version_id=effective_version_id,   # G-022
    )
    db.session.add(log)
    db.session.commit()
