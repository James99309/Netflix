"""设备中心统计 API (Sprint S1).

DDP-S2 (2026-05-27): 全部 handler 下沉到 app.services.device_facade.

5 endpoint (路由保留, body 调 facade):
- GET /api/devices/stats              KPI 5 值 → device_facade.device_stats
- GET /api/devices/online-trend       24h-168h 在线率趋势 → device_facade.online_trend
- GET /api/devices/by-type-stats      按 product_type 分布 → device_facade.devices_by_type
- GET /api/devices/by-system-stats    按系统横向对比 → device_facade.devices_by_system
- GET /api/alarms/by-device-type-stats 按 device_type 告警分布 → device_facade.alarms_by_device_type
"""
from __future__ import annotations

import logging
from flask import Blueprint, jsonify, request

from app.services import device_facade
from app.utils.auth import login_required

logger = logging.getLogger(__name__)

bp = Blueprint('device_stats', __name__)


@bp.route('/api/devices/stats', methods=['GET'])
@login_required
def stats():
    return jsonify(device_facade.device_stats(
        project_id=request.args.get('project_id', type=int),
        view_mode=request.args.get('view_mode', device_facade.VIEW_USER),
        system_id=request.args.get('system_id', type=int),
    ))


@bp.route('/api/devices/online-trend', methods=['GET'])
@login_required
def online_trend():
    hours = request.args.get('hours', type=int) or 24
    return jsonify(device_facade.online_trend(
        project_id=request.args.get('project_id', type=int),
        view_mode=request.args.get('view_mode', device_facade.VIEW_USER),
        hours=hours,
        system_id=request.args.get('system_id', type=int),
    ))


@bp.route('/api/devices/by-type-stats', methods=['GET'])
@login_required
def by_type_stats():
    return jsonify(device_facade.devices_by_type(
        project_id=request.args.get('project_id', type=int),
        view_mode=request.args.get('view_mode', device_facade.VIEW_USER),
        system_id=request.args.get('system_id', type=int),
    ))


@bp.route('/api/devices/by-system-stats', methods=['GET'])
@login_required
def by_system_stats():
    project_id = request.args.get('project_id', type=int)
    if not project_id:
        return jsonify({'error': 'project_id required'}), 400
    return jsonify(device_facade.devices_by_system(
        project_id=project_id,
        view_mode=request.args.get('view_mode', device_facade.VIEW_USER),
    ))


@bp.route('/api/alarms/by-device-type-stats', methods=['GET'])
@login_required
def alarms_by_device_type_stats():
    """概览页 by-device-type 告警分布卡片用.

    默认时窗 7d (168h). 支持 project_id / system_id 过滤.
    以 device_type x 有实际设备 为基准集合, 告警数 LEFT JOIN 相加,
    确保零告警类型 (如信道机) 也会出现 (alarm_count=0).
    """
    hours = request.args.get('hours', type=int) or 168
    return jsonify(device_facade.alarms_by_device_type(
        project_id=request.args.get('project_id', type=int),
        view_mode=request.args.get('view_mode', device_facade.VIEW_USER),
        hours=hours,
        system_id=request.args.get('system_id', type=int),
    ))
