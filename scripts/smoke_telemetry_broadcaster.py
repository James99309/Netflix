"""telemetry_broadcaster smoke (S4-1, 2026-05-23).

验证:
- latest_batch 返回 list[dict] 含 d/m/v/stale 等字段
- 颜色按 thresholds 正确 (mock generated value 落入阈值区间 → green; 越界 → red)
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.services.telemetry_store import get_telemetry_store
from app.services.telemetry_broadcaster import get_broadcaster, _color_for


def main():
    store = get_telemetry_store()

    print('=== 1. latest_batch returns list of dicts with d/m/v/stale ===')
    subs = [
        (1, 'TEMP', {'param_name': '温度', 'unit': '°C'}),
        (1, 'VSWR', {'param_name': '驻波比', 'unit': ''}),
        (2, 'TX_POWER', {'param_name': '下行输出功率', 'unit': 'dBm'}),
    ]
    items = store.latest_batch(subs)
    assert len(items) == 3
    for it in items:
        assert 'd' in it and 'm' in it and 'v' in it
        assert isinstance(it['v'], (int, float))
        assert 'stale' in it
    print(f'  OK items: {items}')

    print('=== 2. _color_for thresholds work ===')
    thr = {'greenMin': 0, 'greenMax': 50, 'yellowMin': 50, 'yellowMax': 60}
    assert _color_for(30, thr) == 'green'
    assert _color_for(55, thr) == 'yellow'
    assert _color_for(70, thr) == 'red'
    assert _color_for(None, thr) == 'unknown'
    assert _color_for(50, None) == 'unknown'
    print('  OK color thresholds')

    print('=== 3. broadcaster stream yields hello + at least 2 tick frames within 3s ===')
    import threading
    bcast = get_broadcaster()
    metas = {(1, 'TEMP'): {'param_name': '温度', 'unit': '°C'}}
    seen = []
    def consume():
        gen = bcast.stream([(1, 'TEMP')], metas)
        for i, chunk in enumerate(gen):
            seen.append(chunk)
            if len(seen) >= 3:
                break
    t = threading.Thread(target=consume, daemon=True)
    t.start()
    t.join(timeout=4)
    assert any('event: hello' in c for c in seen), f'no hello in {seen}'
    tick_cnt = sum(1 for c in seen if 'event: tick' in c)
    assert tick_cnt >= 2, f'expected >=2 ticks in 3s, got {tick_cnt}; seen={seen}'
    print(f'  OK got {len(seen)} chunks ({tick_cnt} ticks)')

    print('\n[ALL PASS] smoke_telemetry_broadcaster')


if __name__ == '__main__':
    main()
