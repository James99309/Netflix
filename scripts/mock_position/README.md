# mock-position-publisher — 定位演示数据发布器

给**实时定位**和**历史轨迹**前端做效果验证用的模拟数据源。开发/演示期使用,生产默认不启
(docker-compose profile=`mock`)。

## 原理 (为什么 DB 直写就能驱动实时动画)

publisher 用 psycopg2 **直写** 两张表:
- `device_position_current` — 当前位置 (实时)
- `device_positions_ts` — 历史轨迹点 (hypertable)

netflex-app 内有个 **1Hz `position_broadcaster` 后台线程** (`app/positioning/broadcaster/`),
每秒轮询 `device_position_current` 做 diff,变化的行经 `sse_hub` 推 `position_update` 事件到
`/api/projects/<pid>/positions/stream` (SSE)。所以 **publisher 只要写库,app 内广播器 1 秒内
就会推给前端动画** —— 无需跨进程调 pipeline,也不需要任何 ingest token。

前端必须处于 **HTTP 真实接口模式** (`frontend/src/services/positions/index.js` 默认即 http;
`VITE_USE_POSITIONS_MOCK=1` 才切回客户端 mock.js)。

## 驱动的演示 actor (project 1, area 10 "真实图纸区域")

| device | personnel | 路线 |
|---|---|---|
| 11256 | 演示-张三 | 纯室外 GPS 巡逻 (展示 outdoor 追踪) |
| 11257 | 演示-李四 | 纯 1F (floor 24) 室内 |
| 11258 | 演示-王五 | 纯 2F (floor 25) 室内 |
| 11259 | 演示-赵六 | 室外 ↔ 1F ↔ 2F 跨楼层混合 (showcase) |
| 11260 | 演示-钱七 | 室外 ↔ 1F 混合 |
| 12259 | 演示-徐昊 | 混合 (反向) |

actor 的 personnel/device/binding 数据来自 commit `8875f39` (560-564 / 11256-11260) +
徐昊演示种子。publisher **不创建** actor,只驱动已存在的 (DB 里缺的会跳过不崩)。
area10 室外边界 + 1F/2F 信标坐标在启动时从 DB 查 (数据驱动)。

每 actor 一条循环路线 (waypoint 列表),按时间在相邻 waypoint 间平滑插值:同模式同楼层线性
插值,跨模式/跨楼层在段中点 snap (模拟进出楼/换层)。各 actor 用不同启动相位错开。

## 用法

```bash
make mock-up      # 起 (build + profile=mock up)
make mock-logs    # 看日志 (心跳每 15 tick 打一次)
make mock-down    # 停 + 删容器
```

环境变量 (compose 已设默认): `DATABASE_URL`、`PUBLISH_INTERVAL_MS` (默认 1000)。

source 标记 `mock`,前端/库里可据此区分真实 vs 演示数据。
