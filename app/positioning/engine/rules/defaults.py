# app/positioning/engine/rules/defaults.py
"""LocationRule 7 类 scope 默认值 (spec §9). 种子 migration + restore-defaults 共用."""

GLOBAL_PARAMS_DEFAULTS = {
    'default_path_loss_n': 2.5,
    'rssi_min_threshold': -85,
    'grid_resolution_m': 1.0,
    'min_beacons_for_trilateration': 3,
    'calibration_radius_m': 5.0,
    'min_calibration_samples': 3,
    'min_r_squared': 0.6,
    'max_rmse_db': 5.0,
    'n_value_min': 1.5,
    'n_value_max': 5.0,
    'confidence_threshold_calibrated': 0.85,
    'confidence_threshold_zone': 0.65,
    'confidence_threshold_floor': 0.45,
    'enable_wall_attenuation': False,
}

# scope=scene: key 是列，parameters 存 {name, n, description}
SCENE_DEFAULTS = [
    {'key': 'free_space',    'name': '自由空间',   'n': 2.0, 'description': '户外开阔'},
    {'key': 'outdoor_obstr', 'name': '室外有障碍', 'n': 2.7, 'description': '园区路'},
    {'key': 'open_indoor',   'name': '空旷室内',   'n': 2.5, 'description': '大堂中庭'},
    {'key': 'office',        'name': '办公室',     'n': 3.0, 'description': '隔断办公'},
    {'key': 'factory',       'name': '工厂厚墙',   'n': 3.5, 'description': '重工业'},
]

# scope=wall: parameters 存 {name, extra_db, color}
WALL_DEFAULTS = [
    {'key': 'brick',     'name': '标准砖墙', 'extra_db': 8,  'color': '#999999'},
    {'key': 'concrete',  'name': '承重墙',   'extra_db': 15, 'color': '#333333'},
    {'key': 'glass',     'name': '玻璃',     'extra_db': 3,  'color': '#66CCFF'},
    {'key': 'wood_door', 'name': '木门',     'extra_db': 2,  'color': '#B5651D'},
    {'key': 'metal',     'name': '金属隔断', 'extra_db': 12, 'color': '#555555'},
]

# scope=beacon_default: key=product_type_id
BEACON_DEFAULTS = [
    {'key': '121', 'name': '蓝牙定位信标', 'parameters': {
        'is_beacon_node': True,
        'default_tx_power_dbm': -59,
        'default_path_loss_n': 2.5,
        'computed_max_range_m': 11.0,
        'bluetooth_role': 'beacon',
    }},
]

# scope=coverage, key=singleton, parameters 是 list
COVERAGE_THRESHOLDS_DEFAULT = [
    {'cover_count': 0,     'name': '盲区',       'color': '#FF0000', 'opacity': 0.30},
    {'cover_count': 1,     'name': '单点定位区', 'color': '#FFCC00', 'opacity': 0.30},
    {'cover_count': 2,     'name': '双点可定位', 'color': '#99FF66', 'opacity': 0.25},
    {'cover_count': '>=3', 'name': '三角可定位', 'color': '#33CC33', 'opacity': 0.20},
]

KPI_PARAMS_DEFAULTS = {
    'target_coverage_ratio': 0.90,
    'max_blind_area_ratio': 0.05,
    'node_density_per_100m2': 1.0,
    'enable_auto_recommendation': True,
    'min_recommend_gain_m2': 30.0,
    'max_recommendations_per_floor': 5,
    # Spec C 融合算法参数
    'kalman_q': 0.5,
    'kalman_r': 2.0,
    'hampel_window': 5,
    'hampel_k': 3.0,
    'state_ttl_sec': 30,
    'accuracy_floor_m': 2.0,
}

# Spec C 融合参数兜底默认 (kpi scope 缺键时用)
FUSION_PARAM_DEFAULTS = {
    'kalman_q': 0.5,
    'kalman_r': 2.0,
    'hampel_window': 5,
    'hampel_k': 3.0,
    'state_ttl_sec': 30,
    'accuracy_floor_m': 2.0,
}


def fusion_params(rules_cache):
    """从 kpi scope 读融合参数, 缺键回退 FUSION_PARAM_DEFAULTS."""
    kpi = rules_cache.kpi() or {}
    return {k: kpi.get(k, v) for k, v in FUSION_PARAM_DEFAULTS.items()}
