def register_blueprints(app):
    from app.routes.areas import bp as areas_bp
    from app.routes.devices import bp as devices_bp
    from app.routes.personnel import bp as personnel_bp
    from app.routes.patrol import bp as patrol_bp
    from app.routes.patrol_applet import bp as patrol_applet_bp
    from app.routes.static_files import bp as static_bp
    from app.routes.auth import bp as auth_bp
    from app.routes.alarms import bp as alarms_bp
    from app.routes.logs import bp as logs_bp
    from app.routes.org import bp as org_bp
    from app.routes.workorders import bp as workorders_bp
    from app.routes.notifications import bp as notifications_bp
    from app.routes.export import bp as export_bp
    from app.routes.call_recordings import bp as recordings_bp  # Sprint 0 (2026-05-20): 通话录音业务模块, 替代老 recordings.py
    from app.routes.talkie_reports import bp as talkie_reports_bp
    from app.routes.drivers import bp as drivers_bp
    from app.routes.driver_types import bp as driver_types_bp
    from app.routes.service_accounts import bp as service_accounts_bp
    from app.routes.comm_logs import bp as comm_logs_bp
    from app.routes.pairing_codes import bp as pairing_codes_bp
    from app.routes.gateway_status_config import bp as gateway_status_config_bp
    from app.routes.roles import bp as roles_bp
    from app.routes.systems import bp as systems_bp
    from app.routes.alarm_rule_templates import bp as alarm_rule_templates_bp
    from app.routes.northbound import bp as northbound_bp
    from app.routes.departments import bp as departments_bp
    from app.routes.beacons import bp as beacons_bp
    from app.routes.icon_categories import bp as icon_categories_bp
    from app.routes.icon_assets import bp as icon_assets_bp
    from app.routes.building_markers import bp as building_markers_bp
    from app.routes.health import bp as health_bp  # Sprint 1
    from app.routes.topology import bp as topology_bp  # Sprint 4
    from app.routes.realtime import bp as realtime_bp  # Sprint 3 F
    from app.routes.telemetry import bp as telemetry_bp  # S7.A 设备遥测 API
    from app.routes.alarm_noise import bp as alarm_noise_bp  # G-031 降噪
    from app.routes.channel_machine_health import bp as channel_machine_health_bp  # Sprint F2 (2026-05-21)
    from app.routes.alarm_codes import bp as alarm_codes_bp  # 标准化映射 (2026-05-22)

    app.register_blueprint(areas_bp)
    app.register_blueprint(devices_bp)
    app.register_blueprint(personnel_bp)
    app.register_blueprint(patrol_bp)
    app.register_blueprint(patrol_applet_bp)
    app.register_blueprint(static_bp)
    app.register_blueprint(auth_bp)
    app.register_blueprint(alarms_bp)
    app.register_blueprint(logs_bp)
    app.register_blueprint(org_bp)
    app.register_blueprint(workorders_bp)
    app.register_blueprint(notifications_bp)
    app.register_blueprint(export_bp)
    app.register_blueprint(recordings_bp)
    app.register_blueprint(talkie_reports_bp)
    app.register_blueprint(drivers_bp)
    app.register_blueprint(driver_types_bp)
    app.register_blueprint(service_accounts_bp)
    app.register_blueprint(comm_logs_bp)
    app.register_blueprint(pairing_codes_bp)
    app.register_blueprint(gateway_status_config_bp)
    app.register_blueprint(roles_bp)
    app.register_blueprint(systems_bp)
    app.register_blueprint(alarm_rule_templates_bp)
    app.register_blueprint(northbound_bp)
    app.register_blueprint(departments_bp)
    app.register_blueprint(beacons_bp)
    app.register_blueprint(icon_categories_bp)
    app.register_blueprint(icon_assets_bp)
    app.register_blueprint(building_markers_bp)
    app.register_blueprint(health_bp)  # Sprint 1
    app.register_blueprint(topology_bp)  # Sprint 4
    app.register_blueprint(realtime_bp)  # Sprint 3 F
    app.register_blueprint(telemetry_bp)  # S7.A 设备遥测 API
    app.register_blueprint(alarm_noise_bp)  # G-031 降噪
    app.register_blueprint(channel_machine_health_bp)  # Sprint F2 (2026-05-21)
    app.register_blueprint(alarm_codes_bp)  # 标准化映射 (2026-05-22)
    from app.routes.device_stats import bp as device_stats_bp
    app.register_blueprint(device_stats_bp)  # S1-1 设备中心统计 (2026-05-23)
    from app.routes.dashboards import bp as dashboards_bp
    app.register_blueprint(dashboards_bp)  # S3-2 用户看板 CRUD (2026-05-23)
    from app.routes.telemetry_stream import bp as telemetry_stream_bp
    app.register_blueprint(telemetry_stream_bp)  # S4-2 1Hz SSE 推送 (2026-05-23)
    from app.routes.favorites import bp as favorites_bp
    app.register_blueprint(favorites_bp)  # RTP-PL S2 收藏夹 (2026-05-29)
    from app.routes.positions import bp as positions_bp
    app.register_blueprint(positions_bp)  # 位置服务中台 Spec A S2 (2026-05-29)
    from app.routes.location_rules import bp as location_rules_bp
    app.register_blueprint(location_rules_bp)  # 位置服务中台 Spec A S2 配置中心 (2026-06-02)
    from app.routes.internal_terminal import bp as internal_terminal_bp
    app.register_blueprint(internal_terminal_bp)  # Spec B S6.2 终端内部 API (2026-06-03)
