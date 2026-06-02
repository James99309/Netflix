-- scripts/mock_position/seed_mock_data.sql
-- 位置服务中台 Spec A — Mock 数据预置 (幂等)
--
-- ★★ 重要修正 (2026-06-02 验证发现):
-- 本部署是「单项目」模式. app/__init__.py 启动 bootstrap 步骤 E
-- ("本地单项目清理") 会执行 `DELETE FROM projects WHERE id != 1`,
-- 即每次 app 重启都会硬删除 id!=1 的项目, 并经 FK ON DELETE SET NULL
-- 把 devices/areas/floors 的 project_id 置空 (areas/floors 随后被
-- 归一化重挂到 id=1, 但 devices 不在归一化列表 → 需本脚本显式 = 1).
--
-- 因此 MOCK 数据必须挂在【现存的唯一项目 id=1】下, 不能用 999.
-- SSE 验证用 /api/projects/1/positions/stream.
--
-- 真实 schema (已核实):
--   areas:   NOT NULL = id, name, center_lng/lat, bounds_sw_lng/lat, bounds_ne_lng/lat
--   floors:  NOT NULL = id, area_id, name   (无 label/level 列)
--   devices: NOT NULL = id, name, device_type; device_code 唯一靠 partial index
--            uq_devices_code_active UNIQUE (device_code) WHERE deleted_at IS NULL AND device_code IS NOT NULL

-- 区域 / 楼层 (id=999 仅作 MOCK 命名空间; project_id 挂到现存项目 1)
INSERT INTO areas (id, project_id, name, center_lng, center_lat,
                   bounds_sw_lng, bounds_sw_lat, bounds_ne_lng, bounds_ne_lat)
VALUES (999, 1, 'MOCK_AREA_1', 116.40, 39.90, 116.39, 39.89, 116.41, 39.91)
ON CONFLICT (id) DO UPDATE SET project_id=EXCLUDED.project_id;

INSERT INTO floors (id, area_id, name, project_id) VALUES (999, 999, 'MOCK_F1', 1)
ON CONFLICT (id) DO UPDATE SET area_id=EXCLUDED.area_id, project_id=EXCLUDED.project_id;

-- 3 信标 (static): indoor_pos_x/y 给定 → NearestBeaconV1 indoor 命中
INSERT INTO devices (device_code, name, device_type, project_id, area_id, floor_id,
                     indoor_pos_x, indoor_pos_y, positioning_capability)
VALUES
  ('MOCK_BEACON_01', 'Mock 信标 1', '信标', 1, 999, 999, 5.0,  5.0,  'static'),
  ('MOCK_BEACON_02', 'Mock 信标 2', '信标', 1, 999, 999, 15.0, 5.0,  'static'),
  ('MOCK_BEACON_03', 'Mock 信标 3', '信标', 1, 999, 999, 15.0, 15.0, 'static')
ON CONFLICT (device_code) WHERE deleted_at IS NULL AND device_code IS NOT NULL
DO UPDATE SET
  name=EXCLUDED.name, device_type=EXCLUDED.device_type, project_id=EXCLUDED.project_id,
  area_id=EXCLUDED.area_id, floor_id=EXCLUDED.floor_id,
  indoor_pos_x=EXCLUDED.indoor_pos_x, indoor_pos_y=EXCLUDED.indoor_pos_y,
  positioning_capability=EXCLUDED.positioning_capability;

-- 2 对讲机 (single_beacon): publisher 发 raw.blueTooth=信标 device_code → 取信标静态位置
INSERT INTO devices (device_code, name, device_type, project_id, positioning_capability)
VALUES
  ('MOCK_PNR2000_001', 'Mock 对讲机 A', '对讲机', 1, 'single_beacon'),
  ('MOCK_PNR2000_002', 'Mock 对讲机 B', '对讲机', 1, 'single_beacon')
ON CONFLICT (device_code) WHERE deleted_at IS NULL AND device_code IS NOT NULL
DO UPDATE SET
  name=EXCLUDED.name, device_type=EXCLUDED.device_type, project_id=EXCLUDED.project_id,
  positioning_capability=EXCLUDED.positioning_capability;

-- 兜底: 若设备已存在但 project_id 被 bootstrap 置空, 强制挂回项目 1
UPDATE devices SET project_id=1 WHERE device_code LIKE 'MOCK_%' AND project_id IS DISTINCT FROM 1;
