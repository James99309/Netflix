"""三级降级 n 值评估 (BLE 文档 § H). calibrated → zone → floor_scene → default."""
from typing import Literal
from dataclasses import dataclass

DataSource = Literal['calibrated', 'zone', 'floor_scene', 'default']


@dataclass
class NEstimate:
    n_value: float
    source: DataSource
    confidence: float
    metadata: dict


class LocationEstimator:
    def __init__(self, rules_cache):
        self.rules = rules_cache

    def get_n(self, x: float, y: float, floor_id: int) -> NEstimate:
        n_cal = self._try_calibration(x, y, floor_id)
        if n_cal is not None:
            return n_cal
        n_zone = self._try_zone(x, y, floor_id)
        if n_zone is not None:
            return n_zone
        n_floor = self._try_floor_scene(floor_id)
        if n_floor is not None:
            return n_floor
        g = self.rules.global_settings()
        return NEstimate(
            n_value=g.get('default_path_loss_n', 2.5),
            source='default', confidence=0.30,
            metadata={'reason': 'no rule configured'})

    def _try_calibration(self, x, y, floor_id):
        from app.models import LocationCalibration
        g = self.rules.global_settings()
        radius = g.get('calibration_radius_m', 5.0)
        min_samples = g.get('min_calibration_samples', 3)
        nearby = (LocationCalibration.query
                  .filter_by(floor_id=floor_id, status='active')
                  .filter((LocationCalibration.x_m - x) * (LocationCalibration.x_m - x)
                          + (LocationCalibration.y_m - y) * (LocationCalibration.y_m - y) <= radius * radius)
                  .all())
        if len(nearby) < min_samples:
            return None
        n_fit, r2 = self._fit_n_log_distance(nearby)
        if r2 < g.get('min_r_squared', 0.6):
            return None
        return NEstimate(n_value=n_fit, source='calibrated',
                         confidence=g.get('confidence_threshold_calibrated', 0.85),
                         metadata={'sample_count': len(nearby), 'r_squared': r2})

    def _try_zone(self, x, y, floor_id):
        from app.models import FloorZone
        for zone in FloorZone.query.filter_by(floor_id=floor_id).all():
            if self._point_in_polygon(x, y, zone.polygon):
                if zone.override_n is not None:
                    n = zone.override_n
                else:
                    scene = self.rules.scenes().get(zone.scene_key)
                    if not scene:
                        continue
                    n = scene['n']
                return NEstimate(n_value=n, source='zone',
                                 confidence=self.rules.global_settings().get('confidence_threshold_zone', 0.65),
                                 metadata={'zone_id': zone.id, 'scene_key': zone.scene_key})
        return None

    def _try_floor_scene(self, floor_id):
        fmap = self.rules.floor_mappings().get(floor_id)
        if not fmap:
            return None
        scene = self.rules.scenes().get(fmap.get('scene_key'))
        if not scene:
            return None
        n = fmap.get('override_n') or scene['n']
        return NEstimate(n_value=n, source='floor_scene',
                         confidence=self.rules.global_settings().get('confidence_threshold_floor', 0.45),
                         metadata={'scene_key': fmap.get('scene_key')})

    @staticmethod
    def _fit_n_log_distance(calibrations):
        """对数距离模型反算 n: RSSI(d)=TxPower-10n*log10(d). 返 (n, R²). 简化版, 全功能留 Spec C."""
        import math
        from app.models.device import Device
        points = []
        for cal in calibrations:
            for beacon_id_str, rssi in (cal.rssi_vector or {}).items():
                beacon = Device.query.get(int(beacon_id_str))
                if beacon is None or beacon.indoor_pos_x is None:
                    continue
                d = math.hypot(cal.x_m - beacon.indoor_pos_x, cal.y_m - beacon.indoor_pos_y)
                if d <= 0.1:
                    continue
                tx_power = -59  # 默认 iBeacon, 配置可覆盖 (Spec C)
                points.append((d, rssi, tx_power))
        if len(points) < 3:
            return 2.5, 0.0
        sum_x = sum_y = sum_xx = sum_xy = 0.0
        for d, rssi, tx in points:
            x_val = math.log10(d)
            y_val = (tx - rssi) / 10.0
            sum_x += x_val; sum_y += y_val; sum_xx += x_val * x_val; sum_xy += x_val * y_val
        n = len(points)
        denom = sum_xx * n - sum_x * sum_x
        if abs(denom) < 1e-9:
            return 2.5, 0.0
        n_fit = (sum_xy * n - sum_x * sum_y) / denom
        mean_y = sum_y / n
        ss_tot = ss_res = 0.0
        for d, rssi, tx in points:
            x_val = math.log10(d)
            y_val = (tx - rssi) / 10.0
            y_pred = n_fit * x_val
            ss_tot += (y_val - mean_y) ** 2
            ss_res += (y_val - y_pred) ** 2
        r2 = 1.0 - (ss_res / ss_tot) if ss_tot > 1e-9 else 0.0
        return n_fit, r2

    @staticmethod
    def _point_in_polygon(x, y, polygon):
        """ray casting. polygon=[[x1,y1],...]."""
        n = len(polygon)
        if n < 3:
            return False
        inside = False
        j = n - 1
        for i in range(n):
            xi, yi = polygon[i][0], polygon[i][1]
            xj, yj = polygon[j][0], polygon[j][1]
            if ((yi > y) != (yj > y)) and (x < (xj - xi) * (y - yi) / (yj - yi + 1e-9) + xi):
                inside = not inside
            j = i
        return inside
