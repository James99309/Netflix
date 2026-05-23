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
    """返回 list[dict]: 优先按驱动版本取真实监控参数, 缺失则 fallback.

    监控参数判定规则 (S3 user feedback 2026-05-23 放宽 + 按设备类别细化):
      优先级 1: data_class = 'telemetry' (新驱动 XML 显式标记)
      优先级 2: power_rw = 'R' AND param_type = '1' (只读且非告警使能位)
                — 排除 param_type='2' (告警使能开关) 和 RW 设置项

    设备类别细化 (S3 user feedback v2 2026-05-23):
      同一 DriverVersion (如光端机驱动 v=15) 同时绑近端机+远端机 ProductType,
      24 个 param 中近端/远端混在一起. 按 device 的 product_type.product_type
      过滤 param_code 拼音前缀:
        - 近端机: 含 '_jd' 或 'jd_' (拼音 JinDuan)
        - 远端机: 含 '_yd' 或 'yd_' (拼音 YuanDuan)
      其他类别 (信道机/对讲机等) 通常驱动独享, 不做前缀过滤.

      Heuristic 注意: 此前缀约定来自当前驱动开发者. 后续若新驱动用不同命名,
      需要驱动 XML 加 applicable_product_types 字段或人工配置映射. 标 follow-up.
    """
    from app.services.driver_resolver import resolve_active_driver_version
    version, _, _ = resolve_active_driver_version(dev)
    if version:
        from sqlalchemy import and_, or_
        is_telemetry = or_(
            DriverParam.data_class == 'telemetry',
            and_(DriverParam.power_rw == 'R', DriverParam.param_type == '1'),
        )
        params = (DriverParam.query
                  .filter(DriverParam.driver_version_id == version.id)
                  .filter(is_telemetry)
                  .order_by(DriverParam.is_common_metric.desc(),
                            DriverParam.is_health_metric.desc(),
                            DriverParam.id.asc())
                  .all())
        # 按设备类别筛 (近端机/远端机)
        pt = ProductType.query.get(dev.device_type_id) if dev.device_type_id else None
        pt_cat = (pt.product_type if pt else '') or ''
        CATEGORY_PATTERNS = {
            '近端机': ('_jd', 'jd_'),
            '远端机': ('_yd', 'yd_'),
        }
        if pt_cat in CATEGORY_PATTERNS:
            keys = CATEGORY_PATTERNS[pt_cat]
            params = [p for p in params if any(k in (p.param_code or '').lower() for k in keys)]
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
