"""恒速 CV Kalman 滤波 — Spec C S4."""
from datetime import datetime, timezone, timedelta
from app.positioning.engine.kalman import CVKalman, KalmanState


def _ts(sec):
    return datetime(2026, 1, 1, tzinfo=timezone.utc) + timedelta(seconds=sec)


def test_init_state_sets_position_zero_velocity():
    kf = CVKalman(q=0.5, r=2.0)
    st = kf.init_state(5.0, 7.0, _ts(0))
    assert abs(st.s[0] - 5.0) < 1e-9 and abs(st.s[1] - 7.0) < 1e-9
    assert abs(st.s[2]) < 1e-9 and abs(st.s[3]) < 1e-9


def test_step_pulls_toward_measurement():
    kf = CVKalman(q=0.5, r=2.0)
    st = kf.init_state(0.0, 0.0, _ts(0))
    x, y = kf.step(st, 10.0, 0.0, _ts(1))
    # 一步后向观测靠拢但不完全到 (有惯性/不确定性)
    assert 0.0 < x <= 10.0
    assert abs(y) < 1.0


def test_smoothing_reduces_noise_variance():
    # 真值固定 (5,5), 加噪声观测 → 滤波后接近真值
    import random
    rng = random.Random(1)
    kf = CVKalman(q=0.1, r=4.0)
    st = kf.init_state(5.0, 5.0, _ts(0))
    last = None
    for i in range(1, 30):
        zx = 5.0 + rng.gauss(0, 2.0)
        zy = 5.0 + rng.gauss(0, 2.0)
        last = kf.step(st, zx, zy, _ts(i))
    assert abs(last[0] - 5.0) < 1.5 and abs(last[1] - 5.0) < 1.5


def test_nonpositive_dt_does_not_crash():
    kf = CVKalman(q=0.5, r=2.0)
    st = kf.init_state(0.0, 0.0, _ts(5))
    x, y = kf.step(st, 1.0, 1.0, _ts(5))  # dt=0
    assert x == x and y == y  # not NaN
