"""G-031 B.1 (2026-05-20): 告警降噪规则 CRUD endpoint + 维护窗口 + R5 re-eval reactor.

8 endpoint:
  GET    /api/alarm-noise-rules                 列表 (含筛选)
  GET    /api/alarm-noise-rules/<rid>            详情 (含 maintenance_window 子表)
  POST   /api/alarm-noise-rules                  创建 + 触发 reactor
  PATCH  /api/alarm-noise-rules/<rid>            修改 + 触发 reactor
  DELETE /api/alarm-noise-rules/<rid>            软删 + 触发 reactor
  GET    /api/alarm-noise-rules/<rid>/preview    近 N 天若启用会屏多少条
  GET    /api/alarm-noise-rules/<rid>/affected-alarms  近 N 天已抦的告警明细
  POST   /api/alarm-maintenance-windows          单建窗口 (运维临时加, 不必先有规则就触发)

R5 reactor:
  POST/PATCH/DELETE 后异步调 noise_engine.reevaluate_for_rule()
  (V1 简化: scheduler.add_job 一次性, run_date=now+1s)
"""
import logging
from datetime import datetime, timezone, timedelta

from flask import Blueprint, jsonify, request
from sqlalchemy import and_, or_

from app.extensions import db, scheduler
from app.models import Alarm
from app.models.alarm_noise import AlarmNoiseRule, AlarmMaintenanceWindow, RULE_TYPES, SCOPE_TYPES
from app.services import noise_engine
from app.utils.auth import role_required


bp = Blueprint('alarm_noise', __name__)
logger = logging.getLogger(__name__)


# ──────────────────────────────────────────────────────────────────────
# 工具
# ──────────────────────────────────────────────────────────────────────
def _validate_rule_payload(data, is_update=False):
    """校验规则数据 (POST: 必填 name+rule_type+params; PATCH: 全可选).

    返回 None=OK, 否则返回 error string.
    """
    if not is_update:
        if not data.get('name'):
            return 'name 必填'
        if not data.get('rule_type'):
            return 'rule_type 必填'
    rt = data.get('rule_type')
    if rt is not None and rt not in RULE_TYPES:
        return f'rule_type 必须是 {RULE_TYPES}'
    st = data.get('scope_type')
    if st is not None and st not in SCOPE_TYPES:
        return f'scope_type 必须是 {SCOPE_TYPES}'
    if st in ('project', 'system', 'device'):
        # POST 时 scope_id 必填; PATCH 时如果改 scope_type 也得提供 scope_id (不在此严格校验)
        if not is_update and data.get('scope_id') is None:
            return 'scope_id 必填 (scope_type 不为 global 时)'
    # R1: correlation 规则强制 alarm_codes 非空
    if rt == 'correlation':
        codes = data.get('alarm_codes')
        if not codes or not isinstance(codes, list) or len(codes) == 0:
            return 'correlation 规则的 alarm_codes 必填非空 (限定哪些告警码走关联抑制)'
    return None


def _trigger_reevaluate_async(rule_id=None):
    """异步触发 R5 reactor. scheduler 已存在 (G-027), 用 add_job 一次性."""
    try:
        scheduler.add_job(
            noise_engine.reevaluate_for_rule,
            'date',
            run_date=datetime.utcnow() + timedelta(seconds=1),
            args=[rule_id],
            id=f'g031_reeval_{rule_id or "all"}_{int(datetime.utcnow().timestamp())}',
            misfire_grace_time=60,
        )
    except Exception as e:
        logger.warning('failed to schedule reevaluate_for_rule(%s): %s — running inline as fallback', rule_id, e)
        try:
            noise_engine.reevaluate_for_rule(rule_id)
        except Exception as e2:
            logger.error('inline reevaluate also failed: %s', e2)


# ──────────────────────────────────────────────────────────────────────
# 1) GET list
# ──────────────────────────────────────────────────────────────────────
@bp.route('/api/alarm-noise-rules', methods=['GET'])
@role_required('admin', 'service', 'operator')
def list_rules():
    q = AlarmNoiseRule.query.filter(AlarmNoiseRule.deleted_at.is_(None))
    rule_type = request.args.get('rule_type')
    if rule_type:
        q = q.filter(AlarmNoiseRule.rule_type == rule_type)
    scope_type = request.args.get('scope_type')
    if scope_type:
        q = q.filter(AlarmNoiseRule.scope_type == scope_type)
    enabled_param = request.args.get('enabled')
    if enabled_param in ('true', '1'):
        q = q.filter(AlarmNoiseRule.enabled.is_(True))
    elif enabled_param in ('false', '0'):
        q = q.filter(AlarmNoiseRule.enabled.is_(False))

    rules = q.order_by(AlarmNoiseRule.priority.asc(),
                       AlarmNoiseRule.id.asc()).all()

    # 附近 7 天命中告警数 (按 suppressed_by group by)
    cutoff = datetime.now(timezone.utc) - timedelta(days=7)
    rid_to_count = dict(
        db.session.query(Alarm.suppressed_by, db.func.count(Alarm.id))
        .filter(Alarm.suppressed_by.isnot(None),
                Alarm.created_at >= cutoff)
        .group_by(Alarm.suppressed_by).all()
    )

    items = []
    for r in rules:
        d = r.to_dict()
        d['hit_count_7d'] = int(rid_to_count.get(r.id, 0))
        items.append(d)
    return jsonify({'items': items, 'total': len(items)})


# ──────────────────────────────────────────────────────────────────────
# 2) GET detail
# ──────────────────────────────────────────────────────────────────────
@bp.route('/api/alarm-noise-rules/<int:rid>', methods=['GET'])
@role_required('admin', 'service', 'operator')
def get_rule(rid):
    r = AlarmNoiseRule.query.filter_by(id=rid).filter(
        AlarmNoiseRule.deleted_at.is_(None)).first_or_404()
    d = r.to_dict()
    # 附 maintenance 子表 (仅 maintenance 规则有)
    if r.rule_type == 'maintenance':
        windows = AlarmMaintenanceWindow.query.filter_by(rule_id=r.id).order_by(
            AlarmMaintenanceWindow.start_at.asc()).all()
        d['maintenance_windows'] = [w.to_dict() for w in windows]
    return jsonify(d)


# ──────────────────────────────────────────────────────────────────────
# 3) POST create
# ──────────────────────────────────────────────────────────────────────
@bp.route('/api/alarm-noise-rules', methods=['POST'])
@role_required('admin', 'service')
def create_rule():
    data = request.get_json() or {}
    err = _validate_rule_payload(data, is_update=False)
    if err:
        return jsonify({'error': err}), 400
    from flask_jwt_extended import get_jwt_identity
    uid = None
    try:
        uid = int(get_jwt_identity())
    except Exception:
        pass
    r = AlarmNoiseRule(
        name=data['name'],
        description=data.get('description') or '',
        rule_type=data['rule_type'],
        scope_type=data.get('scope_type') or 'global',
        scope_id=data.get('scope_id'),
        alarm_codes=data.get('alarm_codes') or [],
        driver_version_id=data.get('driver_version_id'),
        params=data.get('params') or {},
        exclude_from_health=bool(data.get('exclude_from_health', True)),
        enabled=bool(data.get('enabled', True)),
        priority=int(data.get('priority', 100)),
        created_by=uid,
    )
    db.session.add(r)
    db.session.flush()
    # maintenance 规则附带 window
    if r.rule_type == 'maintenance':
        win = data.get('window') or {}
        if win.get('start_at') and win.get('end_at'):
            try:
                w = AlarmMaintenanceWindow(
                    rule_id=r.id,
                    start_at=_parse_dt(win['start_at']),
                    end_at=_parse_dt(win['end_at']),
                    note=win.get('note') or '',
                )
                db.session.add(w)
            except Exception as e:
                db.session.rollback()
                return jsonify({'error': f'window 参数无效: {e}'}), 400
    db.session.commit()
    noise_engine.invalidate_cache()
    _trigger_reevaluate_async(r.id)
    return jsonify(r.to_dict()), 201


# ──────────────────────────────────────────────────────────────────────
# 4) PATCH update
# ──────────────────────────────────────────────────────────────────────
@bp.route('/api/alarm-noise-rules/<int:rid>', methods=['PATCH'])
@role_required('admin', 'service')
def update_rule(rid):
    r = AlarmNoiseRule.query.filter_by(id=rid).filter(
        AlarmNoiseRule.deleted_at.is_(None)).first_or_404()
    data = request.get_json() or {}
    err = _validate_rule_payload(data, is_update=True)
    if err:
        return jsonify({'error': err}), 400
    # R1 重确认: 若改了 rule_type 或 alarm_codes, 重跑校验
    new_type = data.get('rule_type') or r.rule_type
    new_codes = data.get('alarm_codes', r.alarm_codes) or []
    if new_type == 'correlation' and not new_codes:
        return jsonify({'error': 'correlation 规则的 alarm_codes 必填非空'}), 400

    for k in ('name', 'description', 'rule_type', 'scope_type', 'scope_id',
              'alarm_codes', 'driver_version_id', 'params',
              'exclude_from_health', 'enabled', 'priority'):
        if k in data:
            setattr(r, k, data[k])
    r.updated_at = datetime.now(timezone.utc)
    db.session.commit()
    noise_engine.invalidate_cache()
    _trigger_reevaluate_async(r.id)
    return jsonify(r.to_dict())


# ──────────────────────────────────────────────────────────────────────
# 5) DELETE soft
# ──────────────────────────────────────────────────────────────────────
@bp.route('/api/alarm-noise-rules/<int:rid>', methods=['DELETE'])
@role_required('admin', 'service')
def delete_rule(rid):
    r = AlarmNoiseRule.query.filter_by(id=rid).filter(
        AlarmNoiseRule.deleted_at.is_(None)).first_or_404()
    r.deleted_at = datetime.now(timezone.utc)
    r.enabled = False
    db.session.commit()
    noise_engine.invalidate_cache()
    _trigger_reevaluate_async(r.id)
    return jsonify({'ok': True, 'id': rid})


# ──────────────────────────────────────────────────────────────────────
# 6) GET preview (\xe8\xbf\x91 N \xe5\xa4\xa9\xe5\x91\xa3\xe8\x8b\xa5\xe5\x90\xaf\xe5\x8a\xa8\xe4\xbc\x9a\xe5\xb1\x8f\xe5\xa4\x9a\xe5\xb0\x91\xe6\x9d\xa1)
# ──────────────────────────────────────────────────────────────────────
@bp.route('/api/alarm-noise-rules/<int:rid>/preview', methods=['GET'])
@role_required('admin', 'service', 'operator')
def preview_rule(rid):
    r = AlarmNoiseRule.query.filter_by(id=rid).filter(
        AlarmNoiseRule.deleted_at.is_(None)).first_or_404()
    days = int(request.args.get('days', 7))
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)

    # 简化: 查最近 N 天 alarms, 按 alarm_codes + scope 筛选, 估算"会被屏蔽"数量
    # 注: 这不是真实回放 (flapping/storm 等动态条件无法准确回放), 仅给参考值
    q = Alarm.query.filter(Alarm.created_at >= cutoff)
    if r.alarm_codes:
        q = q.filter(Alarm.alarm_type.in_(r.alarm_codes))
    # scope 过滤 (粗略)
    if r.scope_type == 'system':
        q = q.filter(Alarm.system_id == r.scope_id)
    elif r.scope_type == 'device':
        q = q.filter(Alarm.device_id == r.scope_id)
    elif r.scope_type == 'project':
        from app.models import Device
        device_ids = [d.id for d in Device.query.filter_by(project_id=r.scope_id).all()]
        if device_ids:
            q = q.filter(Alarm.device_id.in_(device_ids))
        else:
            q = q.filter(False)
    total_in_scope = q.count()
    return jsonify({
        'rule_id': rid,
        'days': days,
        'total_alarms_in_scope': total_in_scope,
        'note': 'preview 是按 alarm_codes + scope 的粗估计, flapping/storm 等动态规则按近似值估算 (仅供参考)',
    })


# ──────────────────────────────────────────────────────────────────────
# 7) GET affected-alarms (\xe5\x91\xbd\xe4\xb8\xad\xe6\x98\x8e\xe7\xbb\x86)
# ──────────────────────────────────────────────────────────────────────
@bp.route('/api/alarm-noise-rules/<int:rid>/affected-alarms', methods=['GET'])
@role_required('admin', 'service', 'operator')
def affected_alarms(rid):
    AlarmNoiseRule.query.filter_by(id=rid).filter(
        AlarmNoiseRule.deleted_at.is_(None)).first_or_404()
    days = int(request.args.get('days', 7))
    limit = min(int(request.args.get('limit', 100)), 1000)
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)

    rows = Alarm.query.filter(
        Alarm.suppressed_by == rid,
        Alarm.created_at >= cutoff,
    ).order_by(Alarm.created_at.desc()).limit(limit).all()
    return jsonify({
        'rule_id': rid,
        'days': days,
        'items': [a.to_dict() for a in rows],
        'total': len(rows),
    })


# ──────────────────────────────────────────────────────────────────────
# 8) POST maintenance window (\xe7\x8b\xac\xe7\xab\x8b endpoint, \xe8\xbf\x90\xe7\xbb\xb4\xe4\xb8\xb4\xe6\x97\xb6\xe5\x8a\xa0)
# ──────────────────────────────────────────────────────────────────────
@bp.route('/api/alarm-maintenance-windows', methods=['POST'])
@role_required('admin', 'service')
def create_maintenance_window():
    data = request.get_json() or {}
    rid = data.get('rule_id')
    if not rid:
        return jsonify({'error': 'rule_id 必填'}), 400
    r = AlarmNoiseRule.query.filter_by(id=rid).filter(
        AlarmNoiseRule.deleted_at.is_(None)).first_or_404()
    if r.rule_type != 'maintenance':
        return jsonify({'error': '该规则不是 maintenance 类型, 不能加窗口'}), 400
    start_str = data.get('start_at')
    end_str = data.get('end_at')
    if not start_str or not end_str:
        return jsonify({'error': 'start_at + end_at 必填'}), 400
    try:
        start_at = _parse_dt(start_str)
        end_at = _parse_dt(end_str)
    except Exception as e:
        return jsonify({'error': f'时间参数无效: {e}'}), 400
    if end_at <= start_at:
        return jsonify({'error': 'end_at 必须晚于 start_at'}), 400

    w = AlarmMaintenanceWindow(
        rule_id=rid,
        start_at=start_at,
        end_at=end_at,
        note=data.get('note') or '',
    )
    db.session.add(w)
    db.session.commit()
    noise_engine.invalidate_cache()
    _trigger_reevaluate_async(rid)
    return jsonify(w.to_dict()), 201


# ──────────────────────────────────────────────────────────────────────
# 工具: 解析 ISO 时间, 支持 'Z' 后缀
# ──────────────────────────────────────────────────────────────────────
# G-031 C 再修: applicable-codes — 数据源来自 System.alarm_template_id -> AlarmRuleTemplateItem
@bp.route('/api/alarm-noise-rules/applicable-codes', methods=['GET'])
@role_required('admin', 'service', 'operator')
def applicable_alarm_codes():
    """根据 scope 返回可用的告警码列表 (告警规则模板绑系统时的全集).

    Query:
      scope_type: 'global' | 'system'
      scope_id: int (系统级时必传)

    逻辑:
      1) 确定涉及系统 IDs
      2) 取这些系统绑定的模板 id
      3) 拉模板里 enabled=true 的项目
      4) 按 alarm_code 去重, 拿名称 (driver_alarm_codes / alarm_codes 字典 fallback)
    """
    from app.models import AlarmRuleTemplateItem, AlarmCode
    from app.models.org import System
    from app.models.driver import DriverAlarmCode

    scope_type = request.args.get('scope_type', 'global')
    scope_id = request.args.get('scope_id', type=int)

    # 1) 系统集合
    sys_q = System.query.filter(
        System.deleted_at.is_(None),
        System.alarm_template_id.isnot(None),
    )
    if scope_type == 'system':
        if not scope_id:
            return jsonify({'items': [], 'system_count': 0, 'note': 'scope_type=system 需 scope_id'}), 200
        sys_q = sys_q.filter(System.id == scope_id)
    systems = sys_q.all()
    if not systems:
        return jsonify({'items': [], 'system_count': 0,
                        'note': '根据 scope 未找到已绑模板的系统'}), 200

    # 2) 模板 id 集合
    tpl_ids = list({s.alarm_template_id for s in systems if s.alarm_template_id})

    # 3) items (禁用条目也含在内; G-031 C 修订 3: 仅拉 active driver 版本的 items)
    from app.models.driver import DriverTarget
    active_vids = {dt.applied_version_id for dt in DriverTarget.query.filter(
        DriverTarget.applied_version_id.isnot(None)
    ).all()}
    items_q = AlarmRuleTemplateItem.query.filter(
        AlarmRuleTemplateItem.template_id.in_(tpl_ids),
    )
    # 允许 driver_version_id IS NULL (全局事件类) OR 在 active 集合里
    from sqlalchemy import or_ as _or
    if active_vids:
        items_q = items_q.filter(_or(
            AlarmRuleTemplateItem.driver_version_id.is_(None),
            AlarmRuleTemplateItem.driver_version_id.in_(list(active_vids)),
        ))
    else:
        items_q = items_q.filter(AlarmRuleTemplateItem.driver_version_id.is_(None))
    items = items_q.all()
    if not items:
        return jsonify({'items': [], 'system_count': len(systems),
                        'note': '绑定模板内暂无案例项'}), 200

    # 4) 合并按 code, 拿名称
    # 收取 driver_alarm_codes (每种 driver_version_id 的字典)
    vids = list({it.driver_version_id for it in items if it.driver_version_id})
    drv_codes_map = {}
    if vids:
        for dc in DriverAlarmCode.query.filter(DriverAlarmCode.driver_version_id.in_(vids)).all():
            drv_codes_map[(dc.driver_version_id, dc.code)] = dc
    # 全局字典 fallback
    codes_set = list({it.alarm_code for it in items if it.alarm_code})
    global_codes_map = {c.code: c for c in AlarmCode.query.filter(AlarmCode.code.in_(codes_set)).all()} if codes_set else {}

    # 按 code 汇总
    agg = {}
    for it in items:
        code = it.alarm_code
        if not code:
            continue
        if code not in agg:
            # 取名称: driver_alarm_codes 优先 -> alarm_codes 字典 -> code 兜底
            name = None
            if it.driver_version_id and (it.driver_version_id, code) in drv_codes_map:
                name = drv_codes_map[(it.driver_version_id, code)].name
            if not name and code in global_codes_map:
                name = global_codes_map[code].name
            if not name:
                name = code
            agg[code] = {
                'code': code,
                'name': name,
                'level': it.level or 'medium',
                'category': it.category or 'fault',
                'trigger_types': set(),
                'tpl_ids': set(),
                'enabled': it.enabled,
            }
        agg[code]['trigger_types'].add(it.trigger_type or 'event')
        agg[code]['tpl_ids'].add(it.template_id)
        # 如果任何一条 enabled, 汇总算 enabled
        if it.enabled:
            agg[code]['enabled'] = True

    # 格式化
    result = []
    for code, d in agg.items():
        result.append({
            'code': code,
            'name': d['name'],
            'level': d['level'],
            'category': d['category'],
            'trigger_type': 'parameter' if ('parameter' in d['trigger_types'] and 'event' not in d['trigger_types']) else ('event' if 'event' in d['trigger_types'] else 'unknown'),
            'has_parameter': 'parameter' in d['trigger_types'],
            'has_event': 'event' in d['trigger_types'],
            'template_count': len(d['tpl_ids']),
            'enabled': d['enabled'],
        })
    # 排序: enabled 优先, 再按 code 字典序
    result.sort(key=lambda x: (not x['enabled'], x['code']))
    return jsonify({
        'items': result,
        'system_count': len(systems),
        'scope_type': scope_type,
        'scope_id': scope_id,
    })


def _parse_dt(s):
    if isinstance(s, datetime):
        return s if s.tzinfo else s.replace(tzinfo=timezone.utc)
    if not isinstance(s, str):
        raise ValueError('expected str')
    s = s.strip()
    if s.endswith('Z'):
        s = s[:-1] + '+00:00'
    dt = datetime.fromisoformat(s)
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt
