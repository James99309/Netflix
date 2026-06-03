"""Hampel 离群过滤: 中位数 ± k·MAD. Spec C S1."""
import statistics

MAD_TO_STD = 1.4826  # MAD → 标准差换算常数 (正态假设)


def hampel_filter(history, new, k=3.0):
    """history=近 window 个原始 RSSI (不含 new). 返回 (采用值, is_outlier).

    历史 < 3 或 MAD=0 时不判离群, 直接采用 new (无足够离散度信息).
    离群 → 用 median 替代本帧 (保留参与下游, 不污染历史).
    """
    new = float(new)
    if len(history) < 3:
        return new, False
    median = statistics.median(history)
    mad = statistics.median([abs(x - median) for x in history])
    if mad == 0:
        return new, False
    threshold = k * MAD_TO_STD * mad
    if abs(new - median) > threshold:
        return float(median), True
    return new, False
