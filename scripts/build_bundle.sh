#!/usr/bin/env bash
# 打包发布版 netflex-bundle.tar.gz
#
# 自动工作流:
#   1. 连接本地 dev PG,先清理孤立外键行(开发期 area/floor/product_type
#      等历史上曾物理删除父行留下的脏数据);
#   2. pg_dump 成 db/netflex-init.sql (覆盖);
#   3. 打 tar.gz。
#
# 可用环境变量: PGHOST / PGUSER / PGDATABASE (默认 localhost / nijie / netflex)
# 跳过清洗+dump(已手工准备好 init.sql): SKIP_DB_DUMP=1 bash scripts/build_bundle.sh

set -euo pipefail
cd "$(dirname "$0")/.."

OUT="${1:-/tmp/netflex-bundle.tar.gz}"
PGHOST="${PGHOST:-localhost}"
PGUSER="${PGUSER:-nijie}"
PGDATABASE="${PGDATABASE:-netflex}"

if [ "${SKIP_DB_DUMP:-0}" != "1" ]; then
  echo "==> 连接 $PGUSER@$PGHOST/$PGDATABASE 清理孤立 FK..."
  psql -h "$PGHOST" -U "$PGUSER" -d "$PGDATABASE" -v ON_ERROR_STOP=1 <<'SQL'
BEGIN;
-- ── departments.project_id → projects.id (ondelete: CASCADE in DDL,
--    但开发库曾绕过 ORM 硬删 project,DB 层可能还残留孤立行) ──
DELETE FROM departments
 WHERE project_id IS NOT NULL
   AND project_id NOT IN (SELECT id FROM projects);

-- ── devices.* FK 清理(全部 ondelete=SET NULL,所以 UPDATE) ──
UPDATE devices SET area_id = NULL
 WHERE area_id IS NOT NULL
   AND area_id NOT IN (SELECT id FROM areas);
UPDATE devices SET floor_id = NULL
 WHERE floor_id IS NOT NULL
   AND floor_id NOT IN (SELECT id FROM floors);
UPDATE devices SET project_id = NULL
 WHERE project_id IS NOT NULL
   AND project_id NOT IN (SELECT id FROM projects);
UPDATE devices SET system_id = NULL
 WHERE system_id IS NOT NULL
   AND system_id NOT IN (SELECT id FROM systems);
UPDATE devices SET device_type_id = NULL
 WHERE device_type_id IS NOT NULL
   AND device_type_id NOT IN (SELECT id FROM product_types);
UPDATE devices SET parent_id = NULL
 WHERE parent_id IS NOT NULL
   AND parent_id NOT IN (SELECT id FROM devices);

-- ── floors: area_id 是 NOT NULL (CASCADE 语义),孤立行直接删 ──
DELETE FROM floors WHERE area_id NOT IN (SELECT id FROM areas);
UPDATE floors SET project_id = NULL
 WHERE project_id IS NOT NULL
   AND project_id NOT IN (SELECT id FROM projects);

-- ── areas.project_id → projects.id (SET NULL) ──
UPDATE areas SET project_id = NULL
 WHERE project_id IS NOT NULL
   AND project_id NOT IN (SELECT id FROM projects);

-- ── personnel / patrol_* / alarms / work_orders / recordings project_id ──
UPDATE personnel SET project_id = NULL
 WHERE project_id IS NOT NULL AND project_id NOT IN (SELECT id FROM projects);
UPDATE patrol_routes SET project_id = NULL
 WHERE project_id IS NOT NULL AND project_id NOT IN (SELECT id FROM projects);
UPDATE patrol_plans SET project_id = NULL
 WHERE project_id IS NOT NULL AND project_id NOT IN (SELECT id FROM projects);
UPDATE patrol_tasks SET project_id = NULL
 WHERE project_id IS NOT NULL AND project_id NOT IN (SELECT id FROM projects);
UPDATE patrol_checkpoints SET project_id = NULL
 WHERE project_id IS NOT NULL AND project_id NOT IN (SELECT id FROM projects);
UPDATE work_orders SET project_id = NULL
 WHERE project_id IS NOT NULL AND project_id NOT IN (SELECT id FROM projects);
UPDATE recordings SET project_id = NULL
 WHERE project_id IS NOT NULL AND project_id NOT IN (SELECT id FROM projects);
UPDATE alarms SET project_id = NULL
 WHERE project_id IS NOT NULL AND project_id NOT IN (SELECT id FROM projects);
COMMIT;
SQL

  echo "==> pg_dump → db/netflex-init.sql"
  pg_dump -h "$PGHOST" -U "$PGUSER" \
    --no-owner --no-acl --clean --if-exists \
    "$PGDATABASE" > db/netflex-init.sql
fi

if [ ! -s db/netflex-init.sql ]; then
  echo "ERROR: db/netflex-init.sql 缺失或为空。" >&2
  echo "  - 如果设置了 SKIP_DB_DUMP=1,请先手动准备好这个文件;" >&2
  echo "  - 否则检查本机 PG 是否能连上($PGUSER@$PGHOST/$PGDATABASE)" >&2
  exit 1
fi

# frontend 可选:如果本地已 build 就带 dist,否则让容器构建
# 这里默认不带 dist,靠 Dockerfile 多阶段构建

# 确保 uploads 子目录存在(即使空的),避免对方启动时 DRIVER_UPLOAD_DIR 创建失败
mkdir -p uploads/drivers uploads/floor_plans

# 一致性校验: DB 里的 driver 记录在磁盘上必须有对应 ZIP,
# 否则打出来的包对方解开后就是"DB 有记录但文件缺失"死状态
if [ "${SKIP_DB_DUMP:-0}" != "1" ] && [ "${SKIP_DRIVER_CHECK:-0}" != "1" ]; then
  echo "==> 校验 driver DB 记录与磁盘文件一致..."
  MISSING=$(psql -h "$PGHOST" -U "$PGUSER" -d "$PGDATABASE" -t -A -c "SELECT file_path FROM drivers WHERE deleted_at IS NULL" | while read -r fp; do
    [ -z "$fp" ] && continue
    [ -f "$fp" ] || echo "    $fp"
  done)
  if [ -n "$MISSING" ]; then
    echo "ERROR: 以下 driver 记录在 DB 里但磁盘上找不到 ZIP:" >&2
    echo "$MISSING" >&2
    echo "  - 先把缺的 ZIP 放回 uploads/drivers/ 或清掉孤立 DB 记录;" >&2
    echo "  - 或 SKIP_DRIVER_CHECK=1 强制打包(不推荐)" >&2
    exit 1
  fi
fi

# 需要纯代码包(不带 driver ZIP)时设 SKIP_UPLOADS=1
UPLOADS_EXTRA_EXCLUDE=""
if [ "${SKIP_UPLOADS:-0}" = "1" ]; then
  UPLOADS_EXTRA_EXCLUDE="--exclude=uploads/drivers/*"
  echo "==> SKIP_UPLOADS=1,不打包 uploads/drivers 下的 ZIP"
fi

tar czf "$OUT" \
  --exclude='venv' \
  --exclude='__pycache__' \
  --exclude='*.pyc' \
  --exclude='node_modules' \
  --exclude='.git' \
  --exclude='.venv' \
  --exclude='frontend/dist' \
  --exclude='netflex.db' \
  --exclude='instance' \
  --exclude='*.log' \
  --exclude='screenshots' \
  --exclude='*.png' \
  --exclude='uploads/floor_plans/*' \
  --exclude='.claude' \
  --exclude='.playwright-mcp' \
  --exclude='docker-compose.yml' \
  $UPLOADS_EXTRA_EXCLUDE \
  -s '|^|Netflex/|' \
  app frontend db scripts docs uploads \
  Dockerfile docker-compose.bundle.yml requirements.txt \
  config.py run.py DEPLOY.md CLAUDE.md .dockerignore

echo "✅ 打包完成: $OUT"
ls -lh "$OUT"
echo
echo "发给对方后,对方执行:"
echo "  tar xzf $(basename "$OUT")"
echo "  cd Netflex"
echo "  docker compose -f docker-compose.bundle.yml up -d"
echo "  # 访问 http://localhost:5003"
