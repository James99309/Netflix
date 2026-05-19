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


# G-026: device_type → drivers.name 反查 (跟 driver_dispatcher.py 同一份 PATTERN map)
# 让 comm_logs.driver_name 跟 CommLogPanel 下拉值 (drivers.name 真名) 严格对齐.
_CN_TO_EN_DEVICE_TYPE = {
    '信道机': 'channel_machine',
    '近端机': 'near_end_machine',
    '远端机': 'far_end_machine',
    '对讲机': 'walkie_talkie',
    '智能座充': 'charging_cabinet',
}
_DEVICE_TYPE_TO_DRIVER_PATTERNS = {
    # G-026: 含中文 token 是因为平台 drivers.name 可能是 xml <name> 中文显示名
    # (e.g. '和源模拟近远端机驱动'), edge drivers.name 是英文 slug (e.g. 'udp_simulation_near_num').
    # 两边的 pattern 需要兼容
    'channel_machine':  ['channel_machine', 'channel', '信道'],
    'near_end_machine': ['simulation_near', 'simulation', 'near_end', '模拟近', '近远端'],
    'far_end_machine':  ['simulation_near', 'simulation', 'far_end', '模拟近', '近远端'],
    'walkie_talkie':    ['walkie', 'talkie', '对讲'],
    'charging_cabinet': ['charge', 'cabinet', 'znzc', '座充', '智能座充'],
}

# G-026 第二阶段: device_type "宿主驱动" 关系 — 该设备类型没有独立驱动进程,
# 业务流量通过另一类型的驱动透传. 例: 对讲机数据由信道机驱动收集. 当 pattern map
# 找不到自身驱动时, 沿 host 链找宿主驱动.
_DEVICE_TYPE_HOST_DRIVER = {
    'walkie_talkie': 'channel_machine',  # 对讲机靠信道机驱动收集 BLE + 通话/录音
}


def _resolve_real_driver_name(device_type):
    """device_type (中/英) → drivers.name 真名, 查不到回 None.

    流程:
      1. 用 device_type 自身 patterns 反查 drivers 表 → 命中则返
      2. 自身没驱动 → 看 _DEVICE_TYPE_HOST_DRIVER 有无宿主驱动 (e.g. 对讲机 → 信道机)
         → 用宿主 device_type 重试
      3. 都不行 → None

    不做跨请求缓存 — driver 表改了立即生效.
    """
    if not device_type:
        return None
    dt_en = _CN_TO_EN_DEVICE_TYPE.get(device_type, device_type)
    try:
        from app.models import Driver
        # 1. 自身 pattern 反查
        for p in _DEVICE_TYPE_TO_DRIVER_PATTERNS.get(dt_en, [dt_en]):
            d = (Driver.query
                 .filter(Driver.deleted_at.is_(None))
                 .filter(Driver.name.like(f'%{p}%'))
                 .order_by(Driver.id.desc())
                 .first())
            if d:
                return d.name
        # 2. 宿主驱动 fallback (对讲机 → 信道机)
        host = _DEVICE_TYPE_HOST_DRIVER.get(dt_en)
        if host:
            for p in _DEVICE_TYPE_TO_DRIVER_PATTERNS.get(host, [host]):
                d = (Driver.query
                     .filter(Driver.deleted_at.is_(None))
                     .filter(Driver.name.like(f'%{p}%'))
                     .order_by(Driver.id.desc())
                     .first())
                if d:
                    return d.name
    except Exception:
        pass
    return None


def normalize_driver_name(raw):
    """任意 driver_name 字符串 → drivers.name 真名 (跟 CommLogPanel 下拉一致).

    分层尝试:
      1. raw 已是真名 → 直接返回
      2. raw 是中文 device_type ('信道机') → CN→EN → pattern map → 真名
      3. raw 是英文 slug 或 edge 局部驱动名 (e.g. 'udp_simulation_near_num')
         → 含 token (simulation/channel/...) → pattern map → 真名
      4. 都查不到 → 原样返回 raw (不丢日志)
    """
    if not raw:
        return None
    try:
        from app.models import Driver
        # Tier 1: 直接命中
        if Driver.query.filter(Driver.deleted_at.is_(None), Driver.name == raw).first():
            return raw
        # Tier 2: device_type → pattern (中文 or 标准英文 slug)
        name = _resolve_real_driver_name(raw)
        if name:
            return name
        # Tier 3: raw 含某个 driver_type pattern token (e.g. 'udp_simulation_near_num' 含 'simulation')
        raw_lower = raw.lower()
        for dt_en, patterns in _DEVICE_TYPE_TO_DRIVER_PATTERNS.items():
            if any(p in raw_lower for p in patterns):
                for q in patterns:
                    d = (Driver.query
                         .filter(Driver.deleted_at.is_(None))
                         .filter(Driver.name.like(f'%{q}%'))
                         .order_by(Driver.id.desc())
                         .first())
                    if d:
                        return d.name
    except Exception:
        pass
    return raw   # 不丢: 真没匹配上, 至少留着原值, 不要变 NULL 漏到"网关全局"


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
    body_driver_name = None    # G-026: /api/drivers/me/report-status 等驱动自身端点 body 里有
    try:
        if request.is_json:
            data = request.get_json(silent=True) or {}
            for k in ('devCode', 'device_code', 'code'):
                v = data.get(k)
                if v:
                    dev_code = str(v)
                    break
            body_driver_name = data.get('driver_name') or data.get('driverName')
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

    # G-026: 解析真驱动名, 优先级:
    #   1. 设备相关: dev.device_type → pattern map (含宿主驱动 fallback) → drivers.name
    #   2. driver-self (e.g. /api/drivers/me/report-status): body 'driver_name' slug normalize
    #   3. 端点静态映射: /api/talkie-reports → 信道机驱动 (devCode 多为 null)
    # 都失败 → None
    _driver_name = _resolve_real_driver_name(dev_obj.device_type) if dev_obj else None
    if not _driver_name and body_driver_name:
        _driver_name = normalize_driver_name(body_driver_name)
    if not _driver_name and request.path == '/api/talkie-reports':
        _driver_name = _resolve_real_driver_name('walkie_talkie')  # 走 host fallback → channel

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
