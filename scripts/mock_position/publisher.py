"""Mock 定位 publisher — 单信标 (PNR2000) snap-to-beacon 巡逻.

设备 11256-11260 绑定到人员 560-564 (project 1, 演示-张三/李四/王五/赵六/钱七).
这些设备无 device_code/beacon 身份, 故绕过 talkie_reports ingest, 直接写
device_position_current 快照 (+ device_positions_ts 历史). netflex-app 内的
broadcaster 读快照经 SSE position_update 推前端, 人员位置据此解析。

PNR2000 = 单信标定位: 戴 2000 对讲机的人出现在"最近信标"的点上 (不插值, snap).
因此每个设备始终坐落在某个真实 area-10 信标坐标上, 每 ~10s 跳到下一个信标
(忠实模拟单信标巡逻). 信标列表在启动时从 DB 查 (数据驱动, 不写死坐标).
各设备用不同的相位偏移轮转, 任一时刻 5 个人分散在不同信标/楼层。

开发期使用, 生产默认不启 (compose profile=mock). source='mock'.
"""
import json
import os
import time

import psycopg2

DATABASE_URL = os.environ['DATABASE_URL']
INTERVAL_S = float(os.environ.get('PUBLISH_INTERVAL_MS', '1000')) / 1000.0
PROJECT_ID = 1
AREA_ID = 10

# 每个信标停留 ~10s, 然后跳到下一个信标
DWELL_SECONDS = 10.0

# 绑定设备 (顺序固定, 各自相位偏移用其 index)
DEVICE_IDS = [11256, 11257, 11258, 11259, 11260]

ALGO_META = json.dumps({'mock': True, 'snap': True})


def _load_beacons(cur):
    """从 DB 查 area-10 信标 (数据驱动). 返回 [(id, floor_id, x, y), ...] 按 id 排序."""
    cur.execute(
        "SELECT id, floor_id, indoor_pos_x, indoor_pos_y FROM devices "
        "WHERE device_type='信标' AND area_id=10 AND deleted_at IS NULL "
        "AND indoor_pos_x IS NOT NULL ORDER BY id"
    )
    rows = cur.fetchall()
    return [(int(r[0]), int(r[1]) if r[1] is not None else None,
             float(r[2]), float(r[3])) for r in rows]


def main():
    print(f'[mock] connecting DB, {len(DEVICE_IDS)} bound devices, '
          f'interval={INTERVAL_S}s dwell={DWELL_SECONDS}s', flush=True)
    conn = psycopg2.connect(DATABASE_URL)
    conn.autocommit = False
    cur = conn.cursor()

    beacons = _load_beacons(cur)
    if not beacons:
        raise RuntimeError('[mock] no area-10 beacons found; cannot run snap mode')
    n = len(beacons)
    print(f'[mock] loaded {n} area-10 beacons: '
          + ' '.join(f'{b[0]}@f{b[1]}' for b in beacons), flush=True)

    # 各设备一个不同相位偏移, 让 5 个人初始分散到不同信标
    spread = max(1, n // len(DEVICE_IDS))
    phase = {dev: (i * spread) % n for i, dev in enumerate(DEVICE_IDS)}
    print(f'[mock] device phase offsets (beacon index): {phase}', flush=True)

    # 一次性置在线状态
    try:
        cur.execute(
            "UPDATE devices SET status='online' WHERE id IN (11256,11257,11258,11259,11260)")
        conn.commit()
        print(f'[mock] set status=online for 5 devices ({cur.rowcount} rows)', flush=True)
    except Exception as e:
        conn.rollback()
        print(f'[mock] WARN set status failed: {e}', flush=True)

    upsert_sql = """
        INSERT INTO device_position_current
            (device_id, project_id, ts, mode, source, accuracy_m,
             lng, lat, area_id, floor_id, indoor_x, indoor_y, nearest_beacon_id,
             algo_metadata, last_update_at, is_stale)
        VALUES (%(device_id)s, %(project_id)s, now(), 'indoor', 'mock', 5.0,
                NULL, NULL, %(area_id)s, %(floor_id)s, %(indoor_x)s, %(indoor_y)s,
                %(nearest_beacon_id)s, %(meta)s::jsonb, now(), false)
        ON CONFLICT (device_id) DO UPDATE SET
            project_id=EXCLUDED.project_id, ts=EXCLUDED.ts, mode=EXCLUDED.mode,
            source=EXCLUDED.source, accuracy_m=EXCLUDED.accuracy_m,
            lng=EXCLUDED.lng, lat=EXCLUDED.lat,
            area_id=EXCLUDED.area_id, floor_id=EXCLUDED.floor_id,
            indoor_x=EXCLUDED.indoor_x, indoor_y=EXCLUDED.indoor_y,
            nearest_beacon_id=EXCLUDED.nearest_beacon_id,
            algo_metadata=EXCLUDED.algo_metadata,
            last_update_at=EXCLUDED.last_update_at, is_stale=false
    """
    ts_sql = """
        INSERT INTO device_positions_ts
            (ts, device_id, project_id, mode, source, accuracy_m,
             lng, lat, area_id, floor_id, indoor_x, indoor_y, nearest_beacon_id, algo_metadata)
        VALUES (now(), %(device_id)s, %(project_id)s, 'indoor', 'mock', 5.0,
                NULL, NULL, %(area_id)s, %(floor_id)s, %(indoor_x)s, %(indoor_y)s,
                %(nearest_beacon_id)s, %(meta)s::jsonb)
    """

    t0 = time.monotonic()
    tick = 0
    # 记录每个设备上一次的信标 index, 用于检测 hop (变化时才写 ts 历史)
    last_idx = {dev: None for dev in DEVICE_IDS}
    print('[mock] entering publish loop (snap-to-beacon)', flush=True)
    while True:
        now_el = time.monotonic() - t0
        # 已经过了多少个 dwell 周期 -> 决定每个设备当前落在哪个信标
        hops = int(now_el // DWELL_SECONDS)
        hb = {}
        for dev in DEVICE_IDS:
            idx = (phase[dev] + hops) % n
            bid, floor_id, bx, by = beacons[idx]
            row = {
                'device_id': dev, 'project_id': PROJECT_ID,
                'area_id': AREA_ID, 'floor_id': floor_id,
                'indoor_x': bx, 'indoor_y': by,
                'nearest_beacon_id': bid, 'meta': ALGO_META,
            }
            cur.execute(upsert_sql, row)
            # 仅在 hop (信标变化) 时写一条 ts 历史, 避免每 tick 刷屏
            if last_idx[dev] != idx:
                cur.execute(ts_sql, row)
                last_idx[dev] = idx
            hb[dev] = f'b{bid}/f{floor_id}'
        conn.commit()
        if tick % 10 == 0:
            parts = ' '.join(f'{k}={v}' for k, v in hb.items())
            print(f'[mock] heartbeat tick={tick} hops={hops} {parts}', flush=True)
        tick += 1
        time.sleep(INTERVAL_S)


if __name__ == '__main__':
    main()
