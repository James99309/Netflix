"""恒速 (constant-velocity) Kalman 滤波. 状态 [x, y, vx, vy]. Spec C S4."""
import numpy as np


class KalmanState:
    __slots__ = ('s', 'P', 'last_ts')

    def __init__(self, s, P, last_ts):
        self.s = s          # np.array shape (4,)
        self.P = P          # np.array shape (4,4)
        self.last_ts = last_ts  # datetime


class CVKalman:
    def __init__(self, q=0.5, r=2.0):
        self.q = float(q)
        self.r = float(r)

    def init_state(self, x, y, ts):
        s = np.array([x, y, 0.0, 0.0], dtype=float)
        P = np.diag([10.0, 10.0, 10.0, 10.0])
        return KalmanState(s, P, ts)

    def step(self, state, x_meas, y_meas, ts):
        """predict(dt) + update(观测). 原地更新 state, 返回平滑后 (x, y)."""
        dt = (ts - state.last_ts).total_seconds() if state.last_ts is not None else 0.1
        if dt <= 0:
            dt = 0.1
        F = np.array([[1, 0, dt, 0],
                      [0, 1, 0, dt],
                      [0, 0, 1, 0],
                      [0, 0, 0, 1]], dtype=float)
        q = self.q
        Q = q * np.array([[dt**4/4, 0, dt**3/2, 0],
                          [0, dt**4/4, 0, dt**3/2],
                          [dt**3/2, 0, dt**2, 0],
                          [0, dt**3/2, 0, dt**2]], dtype=float)
        s_pred = F @ state.s
        P_pred = F @ state.P @ F.T + Q
        H = np.array([[1, 0, 0, 0], [0, 1, 0, 0]], dtype=float)
        R = self.r * np.eye(2)
        z = np.array([x_meas, y_meas], dtype=float)
        S = H @ P_pred @ H.T + R
        K = P_pred @ H.T @ np.linalg.inv(S)
        s_new = s_pred + K @ (z - H @ s_pred)
        P_new = (np.eye(4) - K @ H) @ P_pred
        state.s = s_new
        state.P = P_new
        state.last_ts = ts
        return float(s_new[0]), float(s_new[1])
