"""多信标 RSSI 融合定位. Spec C 核心: Hampel→RSSI距离→WLS→楼层投票→Kalman.

返回 Optional[DevicePosition]: None 表示子降级 (解析<3 / WLS 不可解), 由路由落 nearest_beacon.
"""
import logging
from collections import defaultdict

from app.models.device import Device
from app.positioning.engine.observation import PositionObservation
from app.positioning.engine.result import DevicePosition, IndoorPosition
from app.positioning.engine.filters.hampel import hampel_filter
from app.positioning.engine.rssi_distance import rssi_to_distance, resolve_a, DEFAULT_A
from app.positioning.engine.wls import solve_wls
from app.positioning.engine.kalman import CVKalman
from app.positioning.engine.state_store import get_filter_store
from app.positioning.engine.rules.rules_cache import get_rules_cache
from app.positioning.engine.rules.location_estimator import LocationEstimator
from app.positioning.engine.rules.defaults import fusion_params

logger = logging.getLogger(__name__)


class TrilaterationV2:
    SOURCE = 'engine_v2_trilateration'

    def locate(self, obs: PositionObservation):
        rules = get_rules_cache()
        params = fusion_params(rules)
        store = get_filter_store()
        min_beacons = int(rules.global_settings().get('min_beacons_for_trilateration', 3) or 3)

        # 1) 解析信标 → (Device, rssi)
        resolved = []
        for b in obs.beacons:
            if b.major is None or b.minor is None or b.rssi is None:
                continue
            dev = (Device.query.filter_by(major=b.major, minor=b.minor)
                   .filter(Device.deleted_at.is_(None)).first())
            if dev is None or dev.indoor_pos_x is None or dev.indoor_pos_y is None or dev.floor_id is None:
                continue
            resolved.append((dev, float(b.rssi)))
        if len(resolved) < min_beacons:
            return None

        # 2) Hampel 离群过滤 (按 device×beacon 历史)
        filtered = []
        for dev, rssi in resolved:
            key = f'{dev.major}:{dev.minor}'
            hist = store.get_rssi_history(obs.device_id, key)
            val, _is_out = hampel_filter(hist, rssi, k=params['hampel_k'])
            # push 原始 rssi (非过滤值) — 保留真实历史, 让持续电平漂移最终重新基线化
            store.push_rssi(obs.device_id, key, rssi, maxlen=int(params['hampel_window']))
            filtered.append((dev, val))

        # 3) n bootstrap: 最强信标坐标作 get_n 种子 (n 是 zone 级, 种子落对 zone 即可)
        strongest = max(filtered, key=lambda t: t[1])
        sdev = strongest[0]
        n_est = LocationEstimator(rules).get_n(sdev.indoor_pos_x, sdev.indoor_pos_y, sdev.floor_id)
        n_value = n_est.n_value

        # 4) RSSI → 距离 + 权重
        anchors = []
        for dev, rssi in filtered:
            a = resolve_a(dev.tx_power, default_a=DEFAULT_A)
            d = rssi_to_distance(rssi, a=a, n_value=n_value)
            w = 1.0 / (d * d + 1e-6)
            anchors.append((dev.indoor_pos_x, dev.indoor_pos_y, d, w))

        # 5) WLS
        res = solve_wls(anchors)
        if res is None:
            return None
        x, y, rms = res

        # 6) 楼层加权投票 (RSSI 线性化权重)
        votes = defaultdict(float)
        floor_area = {}
        for dev, rssi in filtered:
            votes[dev.floor_id] += max(0.0, rssi + 100.0)  # 线性化保正, guard rssi<-100
            floor_area[dev.floor_id] = dev.area_id
        floor_id = max(votes, key=votes.get)
        area_id = floor_area[floor_id]

        # 7) Kalman 平滑 (按 device_id 状态)
        kf = CVKalman(q=params['kalman_q'], r=params['kalman_r'])
        st = store.get_kalman(obs.device_id, now=obs.ts, ttl_sec=int(params['state_ttl_sec']))
        if st is None:
            st = kf.init_state(x, y, obs.ts)
            store.set_kalman(obs.device_id, st)
            sx, sy = x, y
        else:
            sx, sy = kf.step(st, x, y, obs.ts)
            store.set_kalman(obs.device_id, st)

        # 8) 输出 (最近信标 = 最强信标 sdev, 步骤 3 已取)
        accuracy = max(rms, params['accuracy_floor_m'])
        return DevicePosition(
            device_id=obs.device_id, ts=obs.ts, mode='indoor', source=self.SOURCE,
            accuracy_m=accuracy, is_stale=False,
            indoor=IndoorPosition(area_id=area_id, floor_id=floor_id, x=sx, y=sy,
                                  nearest_beacon_id=sdev.id),
            algo_metadata={
                'beacon_count': len(filtered),
                'n_value': round(n_value, 3), 'n_source': n_est.source,
                'wls_residual_rms': round(rms, 3),
                'raw_x': round(x, 3), 'raw_y': round(y, 3),
            })
