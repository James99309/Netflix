"""指纹库 KNN 定位 — Spec C 留口槽位 (本轮不实现).

未来接口契约 (现场勘测热力图就绪后填):
  is_available(obs) -> bool : 该楼层指纹库密度足够覆盖时 True
  locate(obs) -> Optional[DevicePosition] : KNN 匹配, 无解返 None

本轮恒 False / None, 路由直接跳过, 落 trilateration_v2.
"""


class FingerprintKnnV1:
    SOURCE = 'engine_v2_fingerprint_knn'

    def is_available(self, obs):
        return False

    def locate(self, obs):
        return None
