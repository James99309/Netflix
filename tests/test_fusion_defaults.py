"""融合参数集中读取 + 默认兜底 — Spec C S6."""
from app.positioning.engine.rules.defaults import KPI_PARAMS_DEFAULTS, FUSION_PARAM_DEFAULTS, fusion_params


def test_kpi_defaults_has_fusion_keys():
    for k in ('kalman_q', 'kalman_r', 'hampel_window', 'hampel_k', 'state_ttl_sec'):
        assert k in KPI_PARAMS_DEFAULTS


class _FakeRules:
    def __init__(self, kpi):
        self._kpi = kpi
    def kpi(self):
        return self._kpi


def test_fusion_params_uses_kpi_when_present():
    fp = fusion_params(_FakeRules({'kalman_q': 0.9, 'hampel_k': 2.0}))
    assert fp['kalman_q'] == 0.9 and fp['hampel_k'] == 2.0
    # 缺的键回退默认
    assert fp['kalman_r'] == FUSION_PARAM_DEFAULTS['kalman_r']


def test_fusion_params_all_defaults_when_empty():
    fp = fusion_params(_FakeRules({}))
    assert fp == FUSION_PARAM_DEFAULTS
