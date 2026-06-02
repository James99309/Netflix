"""DDP-S3 (2026-05-27): SSE 事件名注册表 + payload schema.

提供 validate_event(name, data) 给 sse_hub.publish() 调用, 不通过则 log warn + skip.

设计:
- 事件名必须在 EVENT_REGISTRY 里 (注册表外的视为漂移, 拒绝)
- payload required 字段缺失 → log warn + skip
- payload optional 字段不强制, 也不丢弃
- 未来 Sprint 4 reactor 加新事件时, 此文件加条目即可

★ 跟 frontend/src/composables/useRealtimeStream.js 的 KNOWN_EVENTS Set 双侧白名单 —
   加新事件必须同时更新两侧, 否则前端 console.warn 报漂移.
"""
from __future__ import annotations

import logging
from typing import Optional

logger = logging.getLogger(__name__)


EVENT_REGISTRY = {
    'alarm.new': {
        'description': '新告警入库 (alarms.py:batch_report_alarms)',
        'required': ['id', 'device_id'],
        'optional': ['alarm_type', 'system_id', 'severity_at_create', 'project_id'],
    },
    'alarm.transition': {
        'description': '告警 5 态状态机转移 (alarm_facade.handle_alarm_transition)',
        'required': ['id', 'device_id', 'action', 'status'],
        'optional': [],
    },
    'position_update': {
        'description': '定位中台 1Hz 推送 (position_broadcaster diff)',
        'required': ['ts', 'items'],
        'optional': [],
    },
    'position_lost': {
        'description': '设备 last_update_at 超 stale_threshold (30s)',
        'required': ['ts', 'device_id', 'last_known'],
        'optional': [],
    },
    # Sprint 4 reactor 留位 (现在不发, 注释占位防 future 加事件忘了同步前端):
    #   'device.online_changed'    — 设备在线状态变化
    #   'health.score_refresh'     — 健康度分数刷新
    #   'personnel.location_update' — 人员位置更新
}


def validate_event(name: str, data) -> Optional[str]:
    """校验事件名 + payload required 字段.

    Args:
        name: 事件名字符串.
        data: payload (期望 dict, 否则拒).

    Returns:
        错误描述字符串 (None=通过校验).
    """
    spec = EVENT_REGISTRY.get(name)
    if spec is None:
        return f'event name "{name}" not in registry'
    if not isinstance(data, dict):
        return f'event data must be dict, got {type(data).__name__}'
    missing = [f for f in spec['required'] if f not in data]
    if missing:
        return f'event "{name}" missing required fields: {missing}'
    return None
