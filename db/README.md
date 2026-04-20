# NetFlex 数据库初始化文件

`netflex-init.sql` 是完整的 PostgreSQL dump（schema + 数据），
由 `docker-compose.bundle.yml` 里的 postgres 容器首次启动时自动加载。

## 自动加载（推荐）
无需手动操作。`docker compose -f docker-compose.bundle.yml up -d` 第一次启动时，
postgres 官方镜像会扫描 `/docker-entrypoint-initdb.d/`，按文件名顺序执行。

## 手动重置
```bash
docker compose -f docker-compose.bundle.yml down -v   # -v 删除 pgdata 卷
docker compose -f docker-compose.bundle.yml up -d     # 重新初始化
```

## 重新生成 dump（开发机上）

**⚠️ 不要直接 `pg_dump`。** 开发库里 `areas` / `floors` / `product_types`
历史上曾存在 **物理删除** 的代码路径（已在 2026-04-16 改为软删除），
会留下孤立外键行。直接 dump 出来给新环境 import 时 PG 会强校验 FK → init
中途 abort，容器卷进入"半初始化"死状态。

**正确做法**：走 `scripts/build_bundle.sh`，它会

1. 连 dev PG 先清洗所有孤立外键行（DELETE / UPDATE SET NULL）；
2. 再 `pg_dump` 覆盖 `db/netflex-init.sql`；
3. 打 tar.gz。

```bash
# 默认: 本机 PG 是 nijie@localhost/netflex
bash scripts/build_bundle.sh

# 自定义连接参数:
PGHOST=10.0.0.1 PGUSER=ops PGDATABASE=netflex \
  bash scripts/build_bundle.sh /tmp/netflex-bundle.tar.gz

# 已经有干净的 netflex-init.sql(不要 override)就加 SKIP_DB_DUMP=1:
SKIP_DB_DUMP=1 bash scripts/build_bundle.sh
```

清洗覆盖的表：`departments`、`devices`、`floors`、`areas`、`personnel`、
`patrol_routes/plans/tasks/checkpoints`、`work_orders`、`recordings`、
`alarms`。具体规则见 `scripts/build_bundle.sh` 里的 SQL 段。
