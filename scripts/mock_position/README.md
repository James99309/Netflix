# Mock Position Publisher

位置服务中台 Spec A 开发/演示期使用，模拟 PNR2000 对讲机走 `talkie_reports` POST 协议上报，
驱动后端位置引擎 (`NearestBeaconV1`) 产出 `device_position_current` 并经 SSE 广播。
生产默认不启 (docker compose `profile=mock`)。

## ★ 重要: 单项目部署 → MOCK 数据挂在项目 id=1

本部署是「单项目」模式。`app/__init__.py` 启动 bootstrap 步骤 E ("本地单项目清理") 会执行
`DELETE FROM projects WHERE id != 1`，即**每次 app 重启都会硬删除 id≠1 的项目**，
并经 FK `ON DELETE SET NULL` 把 devices 的 `project_id` 置空 (devices 不在后续归一化列表里)。

所以 MOCK 数据**必须挂在现存的唯一项目 id=1** 下 (不能用 999)。
seed SQL 末尾有兜底 `UPDATE devices SET project_id=1 ...`，若 app 重启置空了，**重跑一次 seed 即可修复**。
SSE 验证用 **`/api/projects/1/positions/stream`** (区域/楼层仍用 id=999 作 MOCK 命名空间，但归属项目 1)。

## 组成

| 文件 | 作用 |
|------|------|
| `seed_mock_data.sql` | 幂等预置 MOCK_PROJECT(999) + MOCK_AREA_1(999) + MOCK_F1(999) + 3 信标 + 2 对讲机 (全部 `MOCK_` 前缀, 防混真实数据) |
| `publisher.py` | 循环按 `config/mock_devices.json` 的 trajectory 给每台对讲机 POST `raw.blueTooth=<信标 device_code>` |
| `Dockerfile` | python:3.11-alpine + requests |
| `config/mock_devices.json` | 设备数 / 信标轨迹 / 步时长 / 电量 |

发的 `raw.blueTooth` 就是信标的 `device_code` (MOCK_BEACON_0x)；
`NearestBeaconV1` 按 `device_code OR ble_uuid` 匹配信标，取其静态 `indoor_pos_x/y` 作为对讲机位置。

## 预置 / 修复 DB 数据 (幂等, app 重启后需重跑)

```bash
docker exec -i netflex-db psql -U netflex -d netflex < scripts/mock_position/seed_mock_data.sql
# 验证 5 行, project_id 全为 1:
docker exec netflex-db psql -U netflex -d netflex -c \
  "SELECT device_code, device_type, positioning_capability, project_id FROM devices WHERE device_code LIKE 'MOCK_%' ORDER BY device_code;"
```

> app 重启会把 MOCK 设备的 project_id 置空 → 位置不带 project → SSE 收不到。重跑上面 seed 即恢复。

## 启动 / 停止

需要长效 JWT (identity='1' = 管理员用户 id, 满足 talkie-reports 的 role_required)。
注意: `create_app()` 启动时会往 stdout 打一堆 `[migrate]` 日志，会污染 token，
必须用 grep 抽出纯 JWT (三段 base64url, 点分隔)：

```bash
export MOCK_INGEST_TOKEN=$(docker exec netflex-app python -c "from flask_jwt_extended import create_access_token; from app import create_app; app=create_app()
import sys
with app.app_context(): sys.stdout.write('\n'+create_access_token(identity='1'))" 2>/dev/null \
  | grep -oE '^eyJ[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+\.[A-Za-z0-9_-]+$' | tail -1)
make mock-up     # 只 build+起 mock-position-publisher, 不碰 app (app 保持 dev 模式)
make mock-logs   # 跟随日志, 应见 [mock] starting with 2 devices
make mock-down   # 停止并删除容器
```

> 注意: `mock-up` 故意**不写** `depends_on: [app]`，避免在 dev 模式下重建 app 容器把它翻成 prod。
> app 容器需先单独 `make dev` 起好；mock 与 app 共享 compose 默认网络 `netflex_default`，
> 故 `http://app:5001` 可解析。

## 配置

改 `config/mock_devices.json` 调设备数 / 轨迹 / 步时长 (`duration_s`) / 频率 (compose env `PUBLISH_INTERVAL_MS`) / 电量。
config 以只读卷挂入容器 `/config`，改完 `make mock-down && make mock-up` 重起即可 (无需 rebuild image)。

## 验证

```bash
# 1) 位置已落库 (mode=indoor, source=engine_v1_nearest_beacon, x/y 在 (5,5)/(15,5)/(15,15) 间循环, project_id=1)
docker exec netflex-db psql -U netflex -d netflex -c "
  SELECT d.device_code, dpc.project_id, dpc.mode, dpc.indoor_x, dpc.indoor_y, dpc.source
  FROM device_position_current dpc JOIN devices d ON d.id=dpc.device_id
  WHERE d.device_code LIKE 'MOCK_PNR2000_%' ORDER BY dpc.last_update_at DESC;"

# 2) SSE 实时流 (project 1) — 容器内无 curl, 用宿主 :5003 或容器内 python urllib/socket
timeout 12 curl -sN "http://localhost:5003/api/projects/1/positions/stream?token=$MOCK_INGEST_TOKEN"
```
