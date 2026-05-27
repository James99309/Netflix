import logging
from datetime import datetime, timedelta, timezone

from flask import Blueprint, request, jsonify
from flask_jwt_extended import get_jwt_identity
from sqlalchemy import text

from app.extensions import db
from app.models import Alarm, AlarmCode, AlarmEvent, Device, User  # G-031 A.2
from app.models.alarm import AlarmRuleTemplateItem
from app.models.device import ProductType
from app.models.org import System
from app.utils.auth import login_required, role_required
from app.utils.comm_log_hook import log_edge_inbound
from app.utils.data_scope import apply_project_scope
from app.utils.notification import notify_admins
from app.services.sse_hub import hub  # Sprint 3 F
from app.utils.timezone_helper import (project_now, utc_naive_to_local_hour_bucket, utc_naive_to_local_day_bucket)  # Sprint -1

bp = Blueprint('alarms', __name__)
logger = logging.getLogger(__name__)


def _snapshot_location(alarm, device_id):
    dev = Device.query.get(device_id)
    if not dev:
        return
    alarm.area_id = dev.area_id
    alarm.floor_id = dev.floor_id
    alarm.location_desc = dev.location
    alarm.position_lng = dev.position_lng
    alarm.position_lat = dev.position_lat


# G-027 (2026-05-19): 告警入库 helper.
# G-028 (2026-05-19) 修订: driver_version_id 反查优先 active driver_target (实际部署),
#                          template_item lookup 按 driver_version_id 颗粒度.
def _resolve_driver_version_id_for_device(device_id):
    """device → 实际生效的 driver_version_id (NULL = 反查不到).

    优先级:
      1. device → system → 该 system 关联网关 (service_accounts) → active driver_target →
         applied_version_id, 且 driver_version.device_models 含 product_type.model (Tier 1)
      2. fallback: product_type.driver_version_id (字典级配置, 可能 stale, Tier 2)
    """
    if not device_id:
        return None
    dev = Device.query.get(device_id)
    if not dev or not dev.device_type_id:
        return None
    pt = ProductType.query.get(dev.device_type_id)
    pt_model = pt.model if pt else None

    # Tier 1: 实际部署反查
    if dev.system_id and pt_model:
        row = db.session.execute(text("""
            SELECT dv.id
              FROM service_accounts sa
              JOIN driver_targets dt ON dt.edge_sa_id = sa.id
                                    AND dt.is_active = true
                                    AND dt.deleted_at IS NULL
              JOIN driver_versions dv ON dv.id = COALESCE(dt.applied_version_id, dt.version_id)
                                     AND dv.deleted_at IS NULL
             WHERE sa.system_id = :sid
               AND sa.deleted_at IS NULL
               AND dv.device_models::jsonb ? :model
             LIMIT 1
        """).bindparams(sid=dev.system_id, model=pt_model)).fetchone()
        if row:
            return row[0]

    # Tier 2: 字典级 fallback (老语义)
    return pt.driver_version_id if pt else None


def _resolve_alarm_metadata(device_id, alarm_type, code, driver_version_id=None):
    """解析 alarm 入库时 (level, category, alarm_name, standard_code).
    DDP-S1 (2026-05-26): level 加入返回, 4 层 chain — template_item.level → dac.level → code.level → 'medium'.

    优先级 (G-028 修订 — template_item 按 driver_version_id 颗粒度):
      1. AlarmRuleTemplateItem (device → system.alarm_template_id → driver_version_id+alarm_code → event)
      2. driver_alarm_codes (按驱动版本独立字典)
      3. AlarmCode 全局字典 (跨驱动通用 fallback)
      4. 默认: category='fault', name=alarm_type 原码, standard_code=None

    standard_code (2026-05-22): 跨驱动统计切片用. 1/2 路径走 driver_alarm_codes.standard_code,
    3 路径用 alarm_codes.code 本身, 4 路径为 None.

    category 同源 (2026-05-22): 已映射 standard_code 时, 优先取 alarm_codes (平台标准码) 的 category,
    让 "源头从告警规则归一到平台标准码" — 跟 codes-for-version 端点的 level_default 同语义.
    """
    from app.models.driver import DriverAlarmCode
    from app.models.alarm import AlarmCode
    dac = None
    if driver_version_id:
        dac = DriverAlarmCode.query.filter_by(
            driver_version_id=driver_version_id, code=alarm_type,
        ).first()

    # 已映射时反查 alarm_codes (平台标准码) 作为优先类别源
    std_ac = None
    if dac and dac.standard_code:
        std_ac = AlarmCode.query.filter_by(code=dac.standard_code).first()

    dev = Device.query.get(device_id) if device_id else None
    if dev and dev.system_id and driver_version_id:
        sys = System.query.get(dev.system_id)
        if sys and sys.alarm_template_id:
            it = AlarmRuleTemplateItem.query.filter_by(
                template_id=sys.alarm_template_id,
                driver_version_id=driver_version_id,
                alarm_code=alarm_type,
                trigger_type='event',
            ).first()
            if it:
                return (
                    it.level or (dac.level if dac else None) or (code.level if code else None) or 'medium',
                    it.category or 'fault',
                    code.name if code else alarm_type,
                    dac.standard_code if dac else None,
                )
    if dac:
        return (
            dac.level or (std_ac.level if std_ac else None) or (code.level if code else None) or 'medium',
            (std_ac.category if std_ac else None) or dac.category or (code.category if code else None) or 'fault',
            dac.name or (code.name if code else alarm_type),
            dac.standard_code,
        )
    if code:
        return (code.level or 'medium', code.category or 'fault', code.name, code.code)
    return ('medium', 'fault', alarm_type, None)


# ── Alarm list / detail / stats ──────────────────────────────────────

@bp.route('/api/alarms', methods=['GET'])
@login_required
def list_alarms():
    # DDP-S2: 下沉到 alarm_facade.list_alarms, view_mode 决定前台过滤
    from app.services import alarm_facade

    # system_ids 兼容多种参数形式
    system_ids_param = request.args.getlist('system_ids[]')
    if not system_ids_param:
        raw = request.args.get('system_ids') or request.args.get('system_id')
        if raw:
            system_ids_param = [s.strip() for s in str(raw).split(',') if s.strip()]
    try:
        system_ids = [int(s) for s in system_ids_param] if system_ids_param else None
    except ValueError:
        return jsonify({'error': 'system_ids 必须是整数列表'}), 400

    status_param = request.args.get('status')
    status_list = [s for s in status_param.split(',') if s] if status_param else None

    result = alarm_facade.list_alarms(
        project_id=request.args.get('project_id', type=int),
        view_mode=request.args.get('view_mode', alarm_facade.VIEW_USER),
        real_time=request.args.get('real_time') in ('1', 'true'),
        status=status_list,
        system_ids=system_ids,
        device_id=request.args.get('device_id', type=int),
        alarm_type=request.args.get('alarm_type'),
        sn=request.args.get('sn'),
        device_type=request.args.get('device_type'),
        area_id=request.args.get('area_id', type=int),
        since=request.args.get('since'),
        until=request.args.get('until'),
        suppress=request.args.get('suppress'),
        page=request.args.get('page', 1, type=int),
        page_size=request.args.get('page_size', 20, type=int),
    )
    return jsonify(result)


@bp.route('/api/alarms/<int:aid>', methods=['GET'])
@login_required
def get_alarm(aid):
    alarm = Alarm.query.get_or_404(aid)
    device_map = {alarm.device_id: Device.query.get(alarm.device_id)} if alarm.device_id else {}
    user_map = {alarm.handled_by: User.query.get(alarm.handled_by)} if alarm.handled_by else {}
    code = AlarmCode.query.filter_by(code=alarm.alarm_type).first()
    code_map = {alarm.alarm_type: code} if code else {}
    # Drop None values so tests don't explode on missing FKs
    device_map = {k: v for k, v in device_map.items() if v is not None}
    user_map = {k: v for k, v in user_map.items() if v is not None}
    return jsonify(alarm.to_dict(device_map, user_map, code_map))


@bp.route('/api/alarms/stats', methods=['GET'])
@login_required
def alarm_stats():
    # DDP-S2: 下沉到 alarm_facade.alarm_stats
    from app.services import alarm_facade
    return jsonify(alarm_facade.alarm_stats(
        project_id=request.args.get('project_id', type=int),
        view_mode=request.args.get('view_mode', alarm_facade.VIEW_USER),
        area_id=request.args.get('area_id', type=int),
    ))


# ── G-031.2 (2026-05-21): 设备告警全景 (管理员视角, 不经过 noise_engine) ──

@bp.route('/api/devices/<int:did>/alarm-summary', methods=['GET'])
@login_required
def device_alarm_summary(did):
    # DDP-S2: 下沉到 alarm_facade.device_alarm_summary
    # admin 模式显示所有告警含字典外 (is_in_dict=False), user 模式严格锚字典 (B12).
    from app.services import alarm_facade
    Device.query.get_or_404(did)  # 404 边界
    result = alarm_facade.device_alarm_summary(
        device_id=did,
        view_mode=request.args.get('view_mode', alarm_facade.VIEW_USER),
        since=request.args.get('since'),
    )
    if 'error' in result:
        return jsonify(result), 400
    return jsonify(result)


# ── Alarm code dictionary ────────────────────────────────────────────

@bp.route('/api/alarm-codes', methods=['GET'])
@role_required('admin', 'service', 'operator', 'edge_gateway')
def list_alarm_codes():
    codes = AlarmCode.query.order_by(AlarmCode.id.asc()).all()
    return jsonify([c.to_dict() for c in codes])


# G-030 (2026-05-20): /api/alarm-rules GET/PUT 已删 (旧 AlarmRule 扁平结构, G-028 重构后 0 调用,
#                      AlarmRuleTemplate + AlarmRuleTemplateItem 替代)


# ── Batch report (edge gateway / test injection) ─────────────────────

@bp.route('/api/alarms/batch', methods=['POST'])
@role_required('admin', 'service', 'edge_gateway')
@log_edge_inbound
def batch_report_alarms():
    """Replicates NetFlex.old DriveConnectServiceImpl dedup logic.

    Payload:
      {
        "events": [
          {
            "device_code": "HYG-001",  // 优先 (跨系统业务主键, 边缘/驱动用这个)
            "device_id": 123,          // 兼容: 若传了 device_code 则忽略
            "system_id": 1,            // optional, default 0
            "alarm_type": "21",
            "alarm_value": 1,          // 1=出现, 0=恢复
            "occurred_at": "...",      // optional, server records created_at=now()
            "extra": {...}             // optional, unused MVP
          }
        ]
      }
    """
    data = request.get_json() or {}
    events = data.get('events') or []
    if not events:
        return jsonify({'error': '缺少 events'}), 400
    # G-027: edge 透传告警归属 (driver_name), 平台仅记日志, driver_version_id 自己反查
    payload_driver_name = data.get('driver_name')
    if payload_driver_name:
        logger.info('batch_report_alarms from driver=%s events=%d',
                    payload_driver_name, len(events))

    code_map = {c.code: c for c in AlarmCode.query.all()}
    # 批量解析 device_code -> id (一次 IN 查询,避免 N+1)
    codes_in_batch = {
        ev['device_code'] for ev in events
        if ev.get('device_code') and not ev.get('device_id')
    }
    code_to_id = {}
    if codes_in_batch:
        code_to_id = {
            d.device_code: d.id
            for d in Device.query.filter(
                Device.device_code.in_(codes_in_batch),
                Device.deleted_at.is_(None),
            ).all()
        }

    result = {'inserted': 0, 'updated': 0, 'cleared': 0, 'ignored': []}

    for ev in events:
        device_id = ev.get('device_id')
        if not device_id and ev.get('device_code'):
            device_id = code_to_id.get(ev['device_code'])
        alarm_type = str(ev.get('alarm_type') or '')
        try:
            alarm_value = int(ev.get('alarm_value', 1))
        except (TypeError, ValueError):
            alarm_value = 1

        # G-027: 放宽校验 — 仅 device_id/alarm_type 为空才 ignore;
        # alarm_type 不在 alarm_codes 字典也软入库 (驱动迭代时新码不丢).
        if not device_id or not alarm_type:
            result['ignored'].append(ev)
            continue
        code = code_map.get(alarm_type)
        if code is None:
            logger.warning('unknown alarm_code %r from edge — soft-insert (device_id=%s)',
                           alarm_type, device_id)

        # v0.6 dedup 语义: 只对 'triggered' (新建未处理) 累加 alarm_times.
        # acknowledged/processing 的设备复触发 → 视为新告警另立一条 (unique 索引也只盯 triggered).
        existing = Alarm.query.filter_by(
            device_id=device_id, alarm_type=alarm_type, status='triggered'
        ).first()

        if alarm_value == 1 and existing is None:
            # G-027: 入库时填 category (3 层 fallback: template → driver_alarm_codes → 全局字典 → fault)
            #         + driver_version_id (device → product_type 反查)
            driver_version_id = _resolve_driver_version_id_for_device(device_id)
            alarm_level, alarm_category, alarm_name, alarm_std_code = _resolve_alarm_metadata(
                device_id, alarm_type, code, driver_version_id,
            )

            # G-031.1 (2026-05-21): system_id 反查 — payload 优先, 否则 Device.system_id, 兜底 0
            # 老 bug: 边缘不传 system_id, alarms.system_id=0 导致按系统筛选丢失
            _payload_sid = ev.get('system_id')
            if _payload_sid:
                _resolved_sid = int(_payload_sid)
            else:
                _dev_for_sys = Device.query.get(device_id) if device_id else None
                _resolved_sid = (_dev_for_sys.system_id or 0) if _dev_for_sys else 0

            alarm = Alarm(
                device_id=device_id,
                system_id=_resolved_sid,
                alarm_type=alarm_type,
                alarm_name=alarm_name,
                alarm_times=1,
                status='triggered',
                severity_at_create=alarm_level,
                category=alarm_category,
                driver_version_id=driver_version_id,
                standard_code=alarm_std_code,
            )
            _snapshot_location(alarm, device_id)
            db.session.add(alarm)
            db.session.flush()
            # G-031 A.4: noise engine -> suppressed_by/_reason/_at/affects_health/correlation_root
            try:
                from app.services.noise_engine import apply_to_alarm as _g031_apply
                _g031_apply(alarm)
            except Exception as _e:
                logger.warning('G-031 noise_engine apply failed (alarm=%s): %s', alarm.id, _e)
            # G-031 A.2: event-stream occurred
            db.session.add(AlarmEvent(
                alarm_id=alarm.id,
                device_id=device_id,
                alarm_code=alarm_type,
                event_type='occurred',
                occurred_at=alarm.created_at or datetime.now(timezone.utc),
            ))
            dev = Device.query.get(device_id)
            dev_name = dev.name if dev else f'设备{device_id}'
            notify_admins('alarm', f'新告警：{alarm_name}',
                          f'设备「{dev_name}」触发{alarm_name}',
                          ref_type='alarm', ref_id=alarm.id)
            result['inserted'] += 1
            try:
                pid = (dev.project_id if dev else None)
                if pid:
                    hub.publish(pid, 'alarm.new', {
                        'id': alarm.id,
                        'device_id': device_id,
                        'device_name': dev_name,
                        'alarm_type': alarm_type,
                        'alarm_name': alarm_name,
                        'category': alarm_category,
                        'created_at': alarm.created_at.isoformat() if alarm.created_at else None,
                    })
            except Exception:
                pass

        elif alarm_value == 1 and existing is not None:
            existing.alarm_times += 1
            existing.updated_at = datetime.now(timezone.utc)
            result['updated'] += 1

        elif alarm_value == 0:
            # v0.6: device 恢复要覆盖任意 active 态 (triggered/acknowledged/processing) → resolved
            active = Alarm.query.filter(
                Alarm.device_id == device_id,
                Alarm.alarm_type == alarm_type,
                Alarm.status.in_(['triggered', 'acknowledged', 'processing']),
            ).order_by(Alarm.created_at.desc()).first()
            if active is not None:
                _clear_ts = datetime.now(timezone.utc)
                active.status = 'resolved'
                active.recovered_at = _clear_ts
                active.recovery_source = 'device'
                active.handle_note = '设备上报恢复'
                active.handled_at = _clear_ts
                active.updated_at = _clear_ts
                db.session.add(AlarmEvent(
                    alarm_id=active.id,
                    device_id=device_id,
                    alarm_code=alarm_type,
                    event_type='cleared',
                    occurred_at=_clear_ts,
                ))
                result['cleared'] += 1
            else:
                result['ignored'].append(ev)

        else:
            result['ignored'].append(ev)

    db.session.commit()
    return jsonify(result)


# ── Manual handle ────────────────────────────────────────────────────

@bp.route('/api/alarms/<int:aid>/handle', methods=['POST'])
@login_required
def handle_alarm(aid):
    """v0.6 (2026-05-22): 老接口保留, 映射到新 transition.
    target='processing' → start_processing; target='handled' → resolve.
    新前端用 /api/alarms/:id/{acknowledge,start,resolve,close,ignore}.
    """
    data = request.get_json(silent=True) or {}
    target = data.get('status', 'handled')
    action_map = {'processing': 'start_processing', 'handled': 'resolve'}
    action = action_map.get(target)
    if action is None:
        return jsonify({'error': 'status 必须是 processing 或 handled'}), 400
    return _do_alarm_transition(aid, action)


# G-030: /api/alarm-rules PUT 已删 (见上方注释)


# DDP-S2: 5 态状态机已下沉到 alarm_facade.handle_alarm_transition
# 这里只剩薄 wrapper 给 5 个 action endpoint 用 + legacy /handle endpoint


def _do_alarm_transition(aid, action):
    """Thin wrapper delegating to alarm_facade.handle_alarm_transition."""
    from app.services import alarm_facade
    Alarm.query.get_or_404(aid)  # 404 边界
    uid = int(get_jwt_identity())
    payload = request.get_json(silent=True) or {}
    result = alarm_facade.handle_alarm_transition(aid, action, uid, payload)
    if not result.get('ok'):
        return jsonify({'error': result.get('error')}), result.get('http_code', 500)
    return jsonify(result['alarm'])


@bp.route('/api/alarms/<int:aid>/acknowledge', methods=['POST'])
@login_required
def alarm_acknowledge(aid):
    return _do_alarm_transition(aid, 'acknowledge')


@bp.route('/api/alarms/<int:aid>/start', methods=['POST'])
@login_required
def alarm_start(aid):
    return _do_alarm_transition(aid, 'start_processing')


@bp.route('/api/alarms/<int:aid>/resolve', methods=['POST'])
@login_required
def alarm_resolve(aid):
    return _do_alarm_transition(aid, 'resolve')


@bp.route('/api/alarms/<int:aid>/close', methods=['POST'])
@login_required
def alarm_close(aid):
    return _do_alarm_transition(aid, 'close')


@bp.route('/api/alarms/<int:aid>/ignore', methods=['POST'])
@login_required
def alarm_ignore(aid):
    return _do_alarm_transition(aid, 'ignore')


# B.4: 告警处理流水查询 (审计 + MTTA/MTTR 统计 + 详情页时间线)
@bp.route('/api/alarms/<int:aid>/handle_logs', methods=['GET'])
@login_required
def list_alarm_handle_logs(aid):
    from app.models.alarm_handle_log import AlarmHandleLog
    Alarm.query.get_or_404(aid)
    logs = AlarmHandleLog.query.filter_by(alarm_id=aid)\
        .order_by(AlarmHandleLog.created_at.asc()).all()
    uids = {l.user_id for l in logs if l.user_id}
    user_map = {u.id: u for u in User.query.filter(User.id.in_(uids)).all()} if uids else {}
    return jsonify([l.to_dict(user_map) for l in logs])
