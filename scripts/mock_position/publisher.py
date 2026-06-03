"""Mock 定位 publisher — 室外 GPS + 室内 1F/2F 混合平滑轨迹 (前端效果验证用).

DB 直写 device_position_current (实时) + device_positions_ts (历史). netflex-app 内的
1Hz position_broadcaster 轮询 device_position_current → SSE position_update 推前端,
故 DB 直写即可驱动实时动画 (无需跨进程 pipeline)。

6 个演示 actor (device → personnel, project 1):
  11256 张三 — 纯室外 GPS 巡逻 (展示 outdoor 追踪)
  11257 李四 — 纯 1F 室内
  11258 王五 — 纯 2F 室内
  11259 赵六 — 室外 ↔ 1F ↔ 2F 跨楼层混合 (showcase)
  11260 钱七 — 室外 ↔ 1F 混合
  12259 徐昊 — 混合 (反向)

每 actor 一条循环路线 (waypoint 列表), 按时间在相邻 waypoint 间平滑插值;
同模式同楼层 → 线性插值; 跨模式/跨楼层 → 段中点 snap (模拟进出楼/换层)。
各 actor 用不同启动相位错开。area10 边界 + 1F/2F 信标坐标启动时从 DB 查 (数据驱动)。

开发期使用, 生产默认不启 (compose profile=mock). source='mock'.
"""
import json
import math
import os
import time

import psycopg2

DATABASE_URL = os.environ['DATABASE_URL']
INTERVAL_S = float(os.environ.get('PUBLISH_INTERVAL_MS', '1000')) / 1000.0
PROJECT_ID = 1
AREA_ID = 10
FLOOR_1F = 24
FLOOR_2F = 25
SEG_SECONDS = 28.0      # 每段 waypoint→waypoint 行走时长 (长段 → 室内外切换稀疏, 回放进度条不被 tip 淹)
TS_INTERVAL_S = 5.0     # 每 actor 每 ~5s 写一条历史 ts
RETENTION_DAYS = 3      # mock 历史 ts 保留期 (超期自动清, 防无限增长)
CLEANUP_INTERVAL_S = 3600.0  # 每小时清一次超期数据

# actor → personnel 名 (仅日志友好)
ACTORS = [11256, 11257, 11258, 11259, 11260, 12259]


def _load_geometry(cur):
    """查 area10 室外边界 + 1F/2F 信标坐标. 返回 (bounds, beacons_by_floor)."""
    cur.execute("SELECT bounds_sw_lng, bounds_sw_lat, bounds_ne_lng, bounds_ne_lat "
                "FROM areas WHERE id=%s", (AREA_ID,))
    sw_lng, sw_lat, ne_lng, ne_lat = [float(v) for v in cur.fetchone()]
    bounds = (sw_lng, sw_lat, ne_lng, ne_lat)

    beacons_by_floor = {}
    for fid in (FLOOR_1F, FLOOR_2F):
        cur.execute(
            "SELECT id, indoor_pos_x, indoor_pos_y FROM devices "
            "WHERE area_id=%s AND floor_id=%s AND major IS NOT NULL "
            "AND indoor_pos_x IS NOT NULL AND deleted_at IS NULL ORDER BY indoor_pos_x, indoor_pos_y",
            (AREA_ID, fid))
        beacons_by_floor[fid] = [(int(r[0]), float(r[1]), float(r[2])) for r in cur.fetchall()]
    return bounds, beacons_by_floor


def _outdoor_ring(bounds, margin=0.6):
    """区域**外**的室外环点. 区域(bounds)=室内范围, 室外定位点必须落在 bounds 外,
    所以把环建在向外扩张 margin 比例后的矩形周边 (整圈都在原区域外)."""
    sw_lng, sw_lat, ne_lng, ne_lat = bounds
    dl, da = (ne_lng - sw_lng), (ne_lat - sw_lat)
    mx, my = dl * margin, da * margin
    x0, x1 = sw_lng - mx, ne_lng + mx           # 外扩矩形 (整圈在区域外)
    y0, y1 = sw_lat - my, ne_lat + my
    xc, yc = (x0 + x1) / 2, (y0 + y1) / 2
    return {
        'SW': ('out', x0, y0), 'S': ('out', xc, y0), 'SE': ('out', x1, y0),
        'E':  ('out', x1, yc), 'NE': ('out', x1, y1), 'N': ('out', xc, y1),
        'NW': ('out', x0, y1), 'W': ('out', x0, yc),
    }


def _indoor_pts(beacons, floor_id, k=4):
    """取该楼层最多 k 个信标坐标作室内 waypoint ('in', floor, x, y)."""
    bs = beacons.get(floor_id, [])
    if not bs:
        return []
    step = max(1, len(bs) // k)
    picked = bs[::step][:k] if len(bs) > k else bs
    return [('in', floor_id, x, y) for (_bid, x, y) in picked]


def _build_routes(bounds, beacons):
    r = _outdoor_ring(bounds, margin=0.6)
    f1 = _indoor_pts(beacons, FLOOR_1F)
    f2 = _indoor_pts(beacons, FLOOR_2F)
    if not f1:
        f1 = [r['SW']]
    if not f2:
        f2 = f1
    # 室外环序列 (两条不同方向, 让两个室外 actor 路线区分)
    ring_cw = [r['SW'], r['S'], r['SE'], r['E'], r['NE'], r['N'], r['NW'], r['W']]
    ring_ccw = [r['NE'], r['N'], r['NW'], r['W'], r['SW'], r['S'], r['SE'], r['E']]
    # 设计原则 (用户反馈): 室内外切换要**稀疏且每段够长** — 只让徐昊一个人跨室内外,
    # 且室外/室内各连续走很久 (整圈才 2 次交叉), 回放进度条不被 tip 淹没。
    # 跨楼层对象要"几个" (李四/赵六/徐昊), 用于演示切楼层提示 + 持续跟踪。其余单一模式。
    routes = {
        11256: ring_cw + ring_cw,                          # 张三: 纯室外 (区域外, 长)
        11257: f1 + f2,                                    # 李四: 室内跨楼层 1F↔2F
        11258: f2 + f2,                                    # 王五: 纯 2F (长)
        11259: f1 + f1 + f2 + f2 + f1,                     # 赵六: 室内跨楼层, 每层长驻留
        11260: ring_ccw + ring_ccw,                        # 钱七: 纯室外 (反向, 长)
        12259: ring_cw + ring_cw + f1 + f2 + f1,           # 徐昊: 长室外 → 长室内(跨楼层) (唯一跨室内外, 整圈 2 次)
    }
    return routes


def _prune_old(conn, cur):
    """删除超过保留期的 mock 历史 ts (source='mock'), 防止无限增长. 不碰真实数据."""
    try:
        cur.execute(
            "DELETE FROM device_positions_ts WHERE source=%s AND ts < now() - make_interval(days => %s)",
            ('mock', RETENTION_DAYS))
        conn.commit()
        print('[mock] pruned old mock ts (>%dd): %d rows' % (RETENTION_DAYS, cur.rowcount), flush=True)
    except Exception as e:
        conn.rollback()
        print('[mock] WARN prune failed: %s' % e, flush=True)


def _nearest_beacon(beacons, floor_id, x, y):
    """该楼层离 (x,y) 最近的信标 id (用于 nearest_beacon_id)."""
    bs = beacons.get(floor_id, [])
    if not bs:
        return None
    return min(bs, key=lambda b: (b[1] - x) ** 2 + (b[2] - y) ** 2)[0]


def _pos_at(route, t, phase):
    """route=waypoint 列表, t=已运行秒, phase=该 actor 相位偏移秒.
    返回 (mode, ...) 当前位置. 相邻 waypoint 平滑插值; 跨模式/楼层段中点 snap."""
    n = len(route)
    total = n * SEG_SECONDS
    tt = (t + phase) % total
    i = int(tt // SEG_SECONDS)
    f = (tt % SEG_SECONDS) / SEG_SECONDS
    a = route[i]
    b = route[(i + 1) % n]
    same_mode = a[0] == b[0]
    same_floor = same_mode and (a[0] == 'out' or a[1] == b[1])
    if same_floor:
        if a[0] == 'out':
            return ('out', a[1] + (b[1] - a[1]) * f, a[2] + (b[2] - a[2]) * f)
        return ('in', a[1], a[2] + (b[2] - a[2]) * f, a[3] + (b[3] - a[3]) * f)
    # 跨模式/跨楼层: 段前半停 a, 后半 snap 到 b (模拟进出楼/换层)
    return a if f < 0.5 else b


UPSERT_SQL = """
    INSERT INTO device_position_current
        (device_id, project_id, ts, mode, source, accuracy_m,
         lng, lat, area_id, floor_id, indoor_x, indoor_y, nearest_beacon_id,
         algo_metadata, last_update_at, is_stale)
    VALUES (%(device_id)s, %(project_id)s, now(), %(mode)s, 'mock', %(acc)s,
            %(lng)s, %(lat)s, %(area_id)s, %(floor_id)s, %(indoor_x)s, %(indoor_y)s,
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
TS_SQL = """
    INSERT INTO device_positions_ts
        (ts, device_id, project_id, mode, source, accuracy_m,
         lng, lat, area_id, floor_id, indoor_x, indoor_y, nearest_beacon_id, algo_metadata)
    VALUES (now(), %(device_id)s, %(project_id)s, %(mode)s, 'mock', %(acc)s,
            %(lng)s, %(lat)s, %(area_id)s, %(floor_id)s, %(indoor_x)s, %(indoor_y)s,
            %(nearest_beacon_id)s, %(meta)s::jsonb)
"""


def _row_for(dev, pos, beacons):
    """(mode, ...) → upsert/ts 参数 dict. 写全部空间列, 非本模式列置 NULL (切换清残留)."""
    base = {'device_id': dev, 'project_id': PROJECT_ID, 'acc': 5.0,
            'lng': None, 'lat': None, 'area_id': None, 'floor_id': None,
            'indoor_x': None, 'indoor_y': None, 'nearest_beacon_id': None}
    if pos[0] == 'out':
        # 室外 GPS 误差较大 (~12m); accuracy_m 驱动前端"误差圈"半径 (定位引擎语义)
        base.update(mode='outdoor', acc=12.0, lng=pos[1], lat=pos[2],
                    meta=json.dumps({'mock': True, 'mode': 'outdoor'}))
    else:
        _m, fid, x, y = pos
        # 室内蓝牙融合误差较小 (~4m)
        base.update(mode='indoor', acc=4.0, area_id=AREA_ID, floor_id=fid, indoor_x=x, indoor_y=y,
                    nearest_beacon_id=_nearest_beacon(beacons, fid, x, y),
                    meta=json.dumps({'mock': True, 'mode': 'indoor', 'floor_id': fid}))
    return base


def main():
    print(f'[mock] connecting DB, {len(ACTORS)} actors, interval={INTERVAL_S}s', flush=True)
    conn = psycopg2.connect(DATABASE_URL)
    conn.autocommit = False
    cur = conn.cursor()

    # 只驱动 DB 里真实存在的 actor (鲜活 DB 上 6 个都在; 缺的跳过不崩)
    cur.execute("SELECT id FROM devices WHERE id IN %s AND deleted_at IS NULL",
                (tuple(ACTORS),))
    existing = {int(r[0]) for r in cur.fetchall()}
    actors = [d for d in ACTORS if d in existing]
    missing = [d for d in ACTORS if d not in existing]
    if missing:
        print(f'[mock] WARN actors not in DB, skipped: {missing}', flush=True)
    if not actors:
        raise RuntimeError('[mock] no demo actors found in devices; nothing to drive')

    bounds, beacons = _load_geometry(cur)
    routes = _build_routes(bounds, beacons)
    print(f'[mock] area10 bounds={bounds}', flush=True)
    print(f'[mock] beacons 1F={len(beacons.get(FLOOR_1F, []))} 2F={len(beacons.get(FLOOR_2F, []))}', flush=True)
    for dev in actors:
        print(f'[mock]   actor {dev}: {len(routes[dev])} waypoints', flush=True)

    # 相位错开: 各 actor 起点散开到路线不同位置
    phase = {dev: i * SEG_SECONDS * 1.7 for i, dev in enumerate(actors)}

    placeholders = ','.join(str(d) for d in actors)
    try:
        cur.execute(f"UPDATE devices SET status='online' WHERE id IN ({placeholders})")
        conn.commit()
        print(f'[mock] set status=online ({cur.rowcount} rows)', flush=True)
    except Exception as e:
        conn.rollback()
        print(f'[mock] WARN set status failed: {e}', flush=True)

    # 演示 actor 绑定的人员标记在线 (实时列表 locText 依赖 personnel.is_online)
    try:
        cur.execute(
            f"UPDATE personnel SET is_online=true WHERE id IN "
            f"(SELECT personnel_id FROM device_bindings WHERE device_id IN ({placeholders}) "
            f"AND unbound_at IS NULL AND personnel_id IS NOT NULL)")
        conn.commit()
        print(f'[mock] set personnel is_online ({cur.rowcount} rows)', flush=True)
    except Exception as e:
        conn.rollback()
        print(f'[mock] WARN set personnel online failed: {e}', flush=True)

    _prune_old(conn, cur)               # 启动先清一次超期数据
    t0 = time.monotonic()
    tick = 0
    last_ts_write = {dev: -TS_INTERVAL_S for dev in actors}
    last_cleanup = time.monotonic()
    print('[mock] entering publish loop (smooth mixed routes)', flush=True)
    while True:
        t = time.monotonic() - t0
        if (time.monotonic() - last_cleanup) >= CLEANUP_INTERVAL_S:
            _prune_old(conn, cur)
            last_cleanup = time.monotonic()
        hb = {}
        for dev in actors:
            pos = _pos_at(routes[dev], t, phase[dev])
            row = _row_for(dev, pos, beacons)
            cur.execute(UPSERT_SQL, row)
            if (t - last_ts_write[dev]) >= TS_INTERVAL_S:
                cur.execute(TS_SQL, row)
                last_ts_write[dev] = t
            hb[dev] = (f'out({pos[1]:.5f},{pos[2]:.5f})' if pos[0] == 'out'
                       else f'f{pos[1]}({pos[2]:.0f},{pos[3]:.0f})')
        conn.commit()
        if tick % 15 == 0:
            print(f'[mock] tick={tick} t={t:.0f}s ' + ' '.join(f'{k}={v}' for k, v in hb.items()),
                  flush=True)
        tick += 1
        time.sleep(INTERVAL_S)


if __name__ == '__main__':
    main()
