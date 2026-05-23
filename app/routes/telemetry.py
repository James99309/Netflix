"""S7.A 设备遥测 API (2026-05-13).

3 个 endpoint, 全部依赖 MockTelemetryStore 一期 (二期 TimescaleStore 切 factory 即可):
- GET /api/devices/<id>/telemetry/metrics — 该设备可用 metric 列表
- GET /api/devices/<id>/telemetry/latest?metrics=A,B — 多 metric 当前值 + 阈值色
- GET /api/devices/<id>/telemetry/history?metric=X&hours=24&agg=raw|1m|1h — 单 metric 时序

metric 来源优先级:
  1) device.device_type_id → product_types.driver_version_id → driver_params (真实)
  2) fallback by product_type name (mock 阶段, 等产品库绑驱动后自动替代)

阈值色 (与健康度规则一致):
  green:  greenMin <= v <= greenMax
  yellow: yellowMin/Max 区间
  red:    其他 (越界, 仅当 thresholds 存在)
  unknown: thresholds 缺失
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from flask import Blueprint, jsonify, request

from app.extensions import db
from app.models.device import Device, ProductType
from app.models.driver import DriverParam
from app.services.telemetry_store import get_telemetry_store
from app.utils.auth import login_required


bp = Blueprint('telemetry', __name__)


# ── Fallback metric 定义 (按产品类型) ──
# 产品库未绑驱动版本时使用, 等产品库配齐后真实 driver_params 自动覆盖
_FB_VSWR    = ('VSWR',  '驻波比',       '',     {'greenMin': 1.0, 'greenMax': 1.5,  'yellowMin': 1.5,   'yellowMax': 2.0})
_FB_TEMP    = ('TEMP',  '温度',         '°C',   {'greenMin': 0,   'greenMax': 50,   'yellowMin': 50,    'yellowMax': 60})
_FB_TX      = ('TX_POWER', '下行发射功率', 'dBm', {'greenMin': 30,  'greenMax': 40,   'yellowMin': 25,    'yellowMax': 30})
_FB_RX      = ('RX_POWER', '上行接收功率', 'dBm', {'greenMin': -80, 'greenMax': -60,  'yellowMin': -90,   'yellowMax': -80})
_FB_FREQ    = ('FREQ',  '工作频率',     'MHz',  None)
_FB_LOSS    = ('INS_LOSS', '插入损耗',  'dB',   {'greenMin': 0,   'greenMax': 5,    'yellowMin': 5,     'yellowMax': 8})
_FB_RSSI    = ('RSSI',  '信号强度',     'dBm',  {'greenMin': -65, 'greenMax': -45,  'yellowMin': -80,   'yellowMax': -65})
_FB_VOLT    = ('VOLT',  '工作电压',     'V',    {'greenMin': 215, 'greenMax': 230,  'yellowMin': 200,   'yellowMax': 240})

_FALLBACK_BY_TYPE = {
    '远端机': [_FB_VSWR, _FB_TEMP, _FB_TX, _FB_RX, _FB_VOLT],
    '近端机': [_FB_VSWR, _FB_TEMP, _FB_TX, _FB_VOLT],
    '信道机': [_FB_TEMP, _FB_TX, _FB_FREQ, _FB_VOLT],
    '合路器': [_FB_VSWR, _FB_LOSS, _FB_TEMP],
    '分路器': [_FB_VSWR, _FB_LOSS],
    '双工器': [_FB_VSWR, _FB_LOSS],
    '天线':   [_FB_VSWR, _FB_RSSI],
    '__default__': [_FB_TEMP, _FB_RSSI],
}


def _fb_dict(t):
    code, name, unit, th = t
    return {
        'param_code': code,
        'param_name': name,
        'val_type': 'float',
        'val_scope': None,
        'def_value': None,
        'unit': unit,
        'power_rw': 'r',
        'param_type': 'metric',
        'is_health_metric': True,
        'is_common_metric': True,
        'health_default_thresholds': th,
    }


def _color_for(v, thresholds):
    if v is None or thresholds is None:
        return 'unknown'
    try:
        v = float(v)
    except (TypeError, ValueError):
        return 'unknown'
    g_min = thresholds.get('greenMin')
    g_max = thresholds.get('greenMax')
    y_min = thresholds.get('yellowMin')
    y_max = thresholds.get('yellowMax')
    if g_min is not None and g_max is not None and g_min <= v <= g_max:
        return 'green'
    if y_min is not None and y_max is not None and y_min <= v <= y_max:
        return 'yellow'
    return 'red'


def _device_or_404(device_id):
    dev = Device.query.filter_by(id=device_id).filter(Device.deleted_at.is_(None)).first()
    if not dev:
        return None, (jsonify({'error': 'device not found'}), 404)
    return dev, None


def _metrics_for_device(dev):
    """返回 list[dict]: 与设备详情抽屉「实时遥测」分组完全对齐.

    2026-05-23 (P.M.) v4 改造 — 用户反馈"详情抽屉已经能正确分组, 看板下拉直接复用同样逻辑":
      1. resolve_active_driver_version(dev) 拿当前网关 active 装载的驱动版本
         (不是 product_type.driver_version_id, 因为可能不同)
      2. 取 DriverParam WHERE driver_version_id = active.id AND data_class = 'telemetry'
      3. 按 device.device_type 用 param_code 命名 hint (_JD/_YD/_XD/_DJ/_ZNZC) 过滤
         (一致于 device_driver_info G-024 FixE 用 XML devType 过滤的效果, 但不用解析 XML)
         - 含本类型 hint  → 保留
         - 含其他类型 hint → 排除 (跨 devType 共享驱动时, 别人的参数不进来)
         - 无任何 hint    → 通用保留 (适用于全设备如信道机 V_ZBB)
      4. 该 dv 没标 data_class (老驱动) → fallback heuristic: R+1 + 排除配置回读关键字
      5. 设备无 active 驱动 → fallback _FALLBACK_BY_TYPE

      驱动开发者更新 XML 加 dataClass='telemetry' 后, 看板下拉自动同步, 不依赖代码改动.
    """
    from sqlalchemy import and_
    from app.services.driver_resolver import resolve_active_driver_version

    # Step 1: 拿当前 active 驱动版本
    version, _src, _tgt = resolve_active_driver_version(dev)

    if not version:
        # 无 active 驱动 → 走 _FALLBACK_BY_TYPE (按 product_type 名找通用 metric 集)
        if dev.device_type_id:
            pt = ProductType.query.get(dev.device_type_id)
            if pt:
                fb = _FALLBACK_BY_TYPE.get(pt.product_type)
                if fb:
                    return [_fb_dict(t) for t in fb]
        return [_fb_dict(t) for t in _FALLBACK_BY_TYPE['__default__']]

    # Step 2: 优先 data_class='telemetry'
    params = (DriverParam.query
              .filter_by(driver_version_id=version.id, data_class='telemetry')
              .order_by(DriverParam.id)
              .all())

    # Step 2b fallback: 该 dv 没标 data_class (老驱动) → heuristic R+1+关键字排除
    if not params:
        params = (DriverParam.query
                  .filter(DriverParam.driver_version_id == version.id)
                  .filter(DriverParam.power_rw == 'R')
                  .filter(DriverParam.param_type == '1')
                  .order_by(DriverParam.id)
                  .all())
        EXCLUDE_KEYS = ('类型', '门限', '告警', '使能', '色码', '带宽', '亚音', '协议', '频率', '频段')
        params = [p for p in params
                  if not any(k in (p.param_name or '') for k in EXCLUDE_KEYS)]

    # Step 3: 按设备类别 hint 过滤跨 devType 参数
    # (一致于 device_driver_info G-024 FixE 的 XML devType 过滤; 这里用命名 hint 等效)
    HINT_BY_TYPE = {
        '近端机': '_JD',
        '远端机': '_YD',
        '信道机': '_XD',
        '对讲机': '_DJ',
        '智能座充': '_ZNZC',
    }
    target_hint = HINT_BY_TYPE.get(dev.device_type)
    if target_hint:
        other_hints = {h for k, h in HINT_BY_TYPE.items() if h != target_hint}
        def _belongs(p):
            code_upper = (p.param_code or '').upper()
            if target_hint in code_upper:
                return True  # 含本类 hint
            if any(h in code_upper for h in other_hints):
                return False  # 含其他类 hint → 别人的参数, 排除
            return True   # 无 hint = 通用, 保留 (如信道机 V_ZBB)
        params = [p for p in params if _belongs(p)]

    if params:
        return [p.to_dict() for p in params]
    # fallback by product_type name
    if dev.device_type_id:
        pt = ProductType.query.get(dev.device_type_id)
        if pt:
            fb = _FALLBACK_BY_TYPE.get(pt.product_type)
            if fb:
                return [_fb_dict(t) for t in fb]
    return [_fb_dict(t) for t in _FALLBACK_BY_TYPE['__default__']]


@bp.route('/api/devices/<int:device_id>/telemetry/metrics', methods=['GET'])
@login_required
def list_metrics(device_id):
    dev, err = _device_or_404(device_id)
    if err: return err
    metrics = _metrics_for_device(dev)
    # source 标识: 让前端知道是真驱动还是 fallback (debug / 提示用户去产品库配置)
    from app.services.driver_resolver import resolve_active_driver_version
    _v, _ds, _ = resolve_active_driver_version(dev)
    if _v and DriverParam.query.filter_by(driver_version_id=_v.id).first():
        source = 'driver'
    else:
        source = 'fallback'
    return jsonify({
        'device_id': dev.id,
        'device_name': dev.name,
        'source': source,
        'metrics': metrics,
    })


@bp.route('/api/devices/<int:device_id>/telemetry/latest', methods=['GET'])
@login_required
def latest(device_id):
    """?metrics=A,B,C — 缺则返回所有可用 metric 当前值."""
    dev, err = _device_or_404(device_id)
    if err: return err
    raw = request.args.get('metrics', '').strip()
    all_metrics = _metrics_for_device(dev)
    if raw:
        codes = {c.strip() for c in raw.split(',') if c.strip()}
        metrics = [m for m in all_metrics if m['param_code'] in codes]
    else:
        metrics = all_metrics

    store = get_telemetry_store()
    out = {}
    latest_ts = None
    for m in metrics:
        pt = store.latest(dev.id, m['param_code'], meta=m)
        if pt is None:
            continue
        ts, v = pt
        latest_ts = ts if (latest_ts is None or ts > latest_ts) else latest_ts
        out[m['param_code']] = {
            'param_code': m['param_code'],
            'param_name': m['param_name'],
            'unit': m['unit'],
            'value': v,
            'status': _color_for(v, m['health_default_thresholds']),
            'thresholds': m['health_default_thresholds'],
            'is_health_metric': m['is_health_metric'],
            'is_common_metric': m['is_common_metric'],
        }
    return jsonify({
        'device_id': dev.id,
        'device_name': dev.name,
        'ts': (latest_ts.isoformat() + 'Z' if latest_ts else None),
        'metrics': out,
    })


@bp.route('/api/devices/<int:device_id>/telemetry/history', methods=['GET'])
@login_required
def history(device_id):
    """?metric=X&hours=24&agg=raw|1m|1h

    或 ?metric=X&from=<ISO>&to=<ISO>&agg=...   (S5 user feedback 2026-05-23: 支持任意时间段)
    from/to 优先, 缺则用 hours+now 切片. 最大跨度 30d.
    """
    dev, err = _device_or_404(device_id)
    if err: return err
    metric = request.args.get('metric', '').strip()
    if not metric:
        return jsonify({'error': 'metric required'}), 400

    all_metrics = _metrics_for_device(dev)
    m = next((x for x in all_metrics if x['param_code'] == metric), None)
    if m is None:
        return jsonify({'error': f'metric {metric} not defined for device'}), 404

    # 解析 from/to (优先) 或 hours
    from_arg = request.args.get('from', '').strip()
    to_arg = request.args.get('to', '').strip()
    now = datetime.utcnow().replace(second=0, microsecond=0)
    from_ts = None
    to_ts = None
    if from_arg and to_arg:
        try:
            # 支持 'Z' 后缀和无后缀两种 ISO 格式
            from_ts = datetime.fromisoformat(from_arg.replace('Z', '+00:00')).replace(tzinfo=None)
            to_ts = datetime.fromisoformat(to_arg.replace('Z', '+00:00')).replace(tzinfo=None)
        except ValueError:
            return jsonify({'error': 'invalid from/to (ISO-8601 expected)'}), 400
        if to_ts <= from_ts:
            return jsonify({'error': 'to must be after from'}), 400
        # 上限 30d
        if (to_ts - from_ts).total_seconds() > 30 * 24 * 3600:
            return jsonify({'error': 'range too large (max 30d)'}), 400
    else:
        try:
            hours = int(request.args.get('hours', 24))
        except (TypeError, ValueError):
            hours = 24
        hours = max(1, min(hours, 24 * 30))
        to_ts = now
        from_ts = now - timedelta(hours=hours)

    agg = request.args.get('agg', '').strip()
    if agg not in ('raw', '1m', '1h'):
        # 按区间长度自适应: <=6h 用 1m, 否则 1h
        span_h = (to_ts - from_ts).total_seconds() / 3600
        agg = '1m' if span_h <= 6 else '1h'

    store = get_telemetry_store()
    pts = store.query(dev.id, metric, from_ts, to_ts, agg=agg, meta=m)
    series = [[ts.isoformat() + 'Z', v] for (ts, v) in pts]
    return jsonify({
        'device_id': dev.id,
        'metric': metric,
        'param_name': m['param_name'],
        'unit': m['unit'],
        'agg': agg,
        'from': from_ts.isoformat() + 'Z',
        'to': to_ts.isoformat() + 'Z',
        'thresholds': m['health_default_thresholds'],
        'series': series,
        'count': len(series),
    })
