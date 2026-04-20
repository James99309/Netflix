-- G-012 驱动仓库三级模型 + 指派历史 迁移
-- 2026-04-20
-- 假设迁移前 pg_dump 已备份到 /root/backup/netflex-premigrate-20260420.sql

BEGIN;

-- ═══════════════════════════════════════════════════════════
-- 1. driver_types: 新表 + 种子
-- ═══════════════════════════════════════════════════════════
CREATE TABLE driver_types (
  id SERIAL PRIMARY KEY,
  name VARCHAR(64) NOT NULL,
  slug VARCHAR(64) NOT NULL,
  description TEXT,
  sort_order INT NOT NULL DEFAULT 0,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  deleted_at TIMESTAMP
);
CREATE UNIQUE INDEX uq_driver_types_name_active
  ON driver_types(name) WHERE deleted_at IS NULL;
CREATE UNIQUE INDEX uq_driver_types_slug_active
  ON driver_types(slug) WHERE deleted_at IS NULL;

-- 每个不同的旧 drivers.name 建一个类型,slug 保留旧 name 以维持边缘契约
-- 含已软删的驱动也要建类型, 以维持 alarm_codes/params FK 完整
-- name 必须全局唯一,所以在 "未分类" 后附加 slug 区分
INSERT INTO driver_types (name, slug, description, sort_order)
SELECT '未分类 (' || name || ')', name, '自动迁移生成,需管理员手工重分类', 9999
FROM (SELECT DISTINCT name FROM drivers) AS uniq_names;

-- ═══════════════════════════════════════════════════════════
-- 2. 旧表改名
-- ═══════════════════════════════════════════════════════════
ALTER TABLE drivers RENAME TO drivers_legacy_20260420;
ALTER TABLE driver_targets RENAME TO driver_targets_legacy_20260420;

-- ═══════════════════════════════════════════════════════════
-- 3. 新 drivers (产品身份)
-- ═══════════════════════════════════════════════════════════
CREATE TABLE drivers (
  id SERIAL PRIMARY KEY,
  type_id INT NOT NULL REFERENCES driver_types(id),
  name VARCHAR(128) NOT NULL,
  description TEXT,
  created_by INT REFERENCES users(id) ON DELETE SET NULL,
  created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  deleted_at TIMESTAMP
);
CREATE UNIQUE INDEX uq_drivers_type_name_active
  ON drivers(type_id, name) WHERE deleted_at IS NULL;
CREATE INDEX idx_drivers_type ON drivers(type_id);

-- 回填: 每个 (type, 旧 name) 建一条 Driver (含已软删的,以保留 alarm/param FK)
INSERT INTO drivers (type_id, name, description, created_by, created_at, deleted_at)
SELECT
  dt.id,
  old.name,  -- 初始 display name = 旧 name,管理员之后改中文
  MIN(old.description),
  (SELECT uploaded_by FROM drivers_legacy_20260420 x WHERE x.name = old.name ORDER BY uploaded_at ASC LIMIT 1),
  MIN(old.uploaded_at),
  -- 若该 name 的所有版本都已软删,则此 Driver 也标软删
  CASE WHEN BOOL_AND(old.deleted_at IS NOT NULL) THEN MAX(old.deleted_at) ELSE NULL END
FROM drivers_legacy_20260420 old
JOIN driver_types dt ON dt.slug = old.name
GROUP BY dt.id, old.name;

-- ═══════════════════════════════════════════════════════════
-- 4. driver_versions (按版本拆分)
-- ═══════════════════════════════════════════════════════════
CREATE TABLE driver_versions (
  id SERIAL PRIMARY KEY,
  driver_id INT NOT NULL REFERENCES drivers(id) ON DELETE CASCADE,
  version VARCHAR(32) NOT NULL,
  file_path VARCHAR(500),
  file_size BIGINT,
  sha256 VARCHAR(64),
  spring_port INT,
  application_name VARCHAR(128),
  device_models JSON,
  description TEXT,
  uploaded_by INT REFERENCES users(id) ON DELETE SET NULL,
  uploaded_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  deleted_at TIMESTAMP,
  legacy_driver_id INT  -- 临时,用于 alarm/param/target 回填匹配
);
CREATE UNIQUE INDEX uq_driver_versions_driver_version_active
  ON driver_versions(driver_id, version) WHERE deleted_at IS NULL;
CREATE INDEX idx_driver_versions_sha256 ON driver_versions(sha256);
CREATE INDEX idx_driver_versions_legacy ON driver_versions(legacy_driver_id);

INSERT INTO driver_versions (driver_id, version, file_path, file_size, sha256, spring_port,
                             application_name, device_models, description, uploaded_by,
                             uploaded_at, deleted_at, legacy_driver_id)
SELECT
  d.id,
  old.version, old.file_path, old.file_size, old.sha256, old.spring_port,
  old.application_name, old.device_models, old.description, old.uploaded_by,
  old.uploaded_at, old.deleted_at, old.id
FROM drivers_legacy_20260420 old
JOIN driver_types dt ON dt.slug = old.name
JOIN drivers d ON d.type_id = dt.id AND d.name = old.name;

-- ═══════════════════════════════════════════════════════════
-- 5. driver_alarm_codes: driver_id → driver_version_id
-- ═══════════════════════════════════════════════════════════
ALTER TABLE driver_alarm_codes ADD COLUMN driver_version_id INT;
UPDATE driver_alarm_codes dac
SET driver_version_id = dv.id
FROM driver_versions dv
WHERE dv.legacy_driver_id = dac.driver_id;

ALTER TABLE driver_alarm_codes DROP CONSTRAINT driver_alarm_codes_driver_id_fkey;
ALTER TABLE driver_alarm_codes DROP CONSTRAINT IF EXISTS uq_driver_alarm_code;  -- 旧 (driver_id, code)
ALTER TABLE driver_alarm_codes DROP COLUMN driver_id;
ALTER TABLE driver_alarm_codes ALTER COLUMN driver_version_id SET NOT NULL;
ALTER TABLE driver_alarm_codes ADD CONSTRAINT driver_alarm_codes_version_fkey
  FOREIGN KEY (driver_version_id) REFERENCES driver_versions(id) ON DELETE CASCADE;
ALTER TABLE driver_alarm_codes ADD CONSTRAINT uq_driver_alarm_code_version
  UNIQUE (driver_version_id, code);

-- ═══════════════════════════════════════════════════════════
-- 6. driver_params: 同上
-- ═══════════════════════════════════════════════════════════
ALTER TABLE driver_params ADD COLUMN driver_version_id INT;
UPDATE driver_params dp
SET driver_version_id = dv.id
FROM driver_versions dv
WHERE dv.legacy_driver_id = dp.driver_id;

ALTER TABLE driver_params DROP CONSTRAINT driver_params_driver_id_fkey;
ALTER TABLE driver_params DROP CONSTRAINT IF EXISTS uq_driver_param;
ALTER TABLE driver_params DROP COLUMN driver_id;
ALTER TABLE driver_params ALTER COLUMN driver_version_id SET NOT NULL;
ALTER TABLE driver_params ADD CONSTRAINT driver_params_version_fkey
  FOREIGN KEY (driver_version_id) REFERENCES driver_versions(id) ON DELETE CASCADE;
ALTER TABLE driver_params ADD CONSTRAINT uq_driver_param_version
  UNIQUE (driver_version_id, param_code);

-- ═══════════════════════════════════════════════════════════
-- 7. 新 driver_targets (多行一槽,一行 is_active)
-- ═══════════════════════════════════════════════════════════
CREATE TABLE driver_targets (
  id SERIAL PRIMARY KEY,
  edge_sa_id INT NOT NULL REFERENCES service_accounts(id) ON DELETE CASCADE,
  type_id INT NOT NULL REFERENCES driver_types(id),
  driver_id INT NOT NULL REFERENCES drivers(id),
  version_id INT NOT NULL REFERENCES driver_versions(id),
  is_active BOOLEAN NOT NULL DEFAULT FALSE,
  applied_version_id INT REFERENCES driver_versions(id) ON DELETE SET NULL,
  status VARCHAR(16) NOT NULL DEFAULT 'pending',
  last_error TEXT,
  applied_spring_port INT,
  port_conflict_with VARCHAR(255),
  assigned_by INT REFERENCES users(id) ON DELETE SET NULL,
  assigned_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
  activated_at TIMESTAMP,
  deactivated_at TIMESTAMP,
  deleted_at TIMESTAMP
);
CREATE UNIQUE INDEX uq_driver_targets_slot_version_active
  ON driver_targets(edge_sa_id, type_id, version_id) WHERE deleted_at IS NULL;
CREATE UNIQUE INDEX uq_driver_targets_active_per_slot
  ON driver_targets(edge_sa_id, type_id) WHERE is_active = TRUE AND deleted_at IS NULL;
CREATE INDEX idx_driver_targets_edge ON driver_targets(edge_sa_id);
CREATE INDEX idx_driver_targets_type ON driver_targets(type_id);

-- 回填: 每条旧 target → 1 条新 target (is_active=TRUE)
INSERT INTO driver_targets (edge_sa_id, type_id, driver_id, version_id, is_active,
                            applied_version_id, status, last_error, applied_spring_port,
                            port_conflict_with, assigned_by, assigned_at, activated_at)
SELECT
  t.edge_sa_id,
  d.type_id,
  d.id,
  dv.id,
  TRUE,
  (SELECT id FROM driver_versions WHERE legacy_driver_id = t.applied_driver_id),
  t.status,
  t.last_error,
  t.applied_spring_port,
  t.port_conflict_with,
  t.assigned_by,
  t.assigned_at,
  t.applied_at
FROM driver_targets_legacy_20260420 t
JOIN driver_versions dv ON dv.legacy_driver_id = t.desired_driver_id
JOIN drivers d ON d.id = dv.driver_id;

-- ═══════════════════════════════════════════════════════════
-- 8. 清理临时列
-- ═══════════════════════════════════════════════════════════
ALTER TABLE driver_versions DROP COLUMN legacy_driver_id;

-- ═══════════════════════════════════════════════════════════
-- 9. 验收
-- ═══════════════════════════════════════════════════════════
DO $$
DECLARE
  old_drivers INT;
  new_versions INT;
  old_targets INT;
  new_active INT;
BEGIN
  SELECT COUNT(*) INTO old_drivers FROM drivers_legacy_20260420 WHERE deleted_at IS NULL;
  SELECT COUNT(*) INTO new_versions FROM driver_versions WHERE deleted_at IS NULL;
  SELECT COUNT(*) INTO old_targets FROM driver_targets_legacy_20260420;
  SELECT COUNT(*) INTO new_active FROM driver_targets WHERE is_active = TRUE;
  IF old_drivers != new_versions THEN
    RAISE EXCEPTION 'version count mismatch: old=% new=%', old_drivers, new_versions;
  END IF;
  IF old_targets != new_active THEN
    RAISE EXCEPTION 'target count mismatch: old=% new_active=%', old_targets, new_active;
  END IF;
  RAISE NOTICE 'migration OK: versions=% targets_active=%', new_versions, new_active;
END $$;

COMMIT;

-- 手动执行下面命令,2 周后清理 legacy:
-- DROP TABLE drivers_legacy_20260420;
-- DROP TABLE driver_targets_legacy_20260420;
