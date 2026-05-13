# SERVER_CHANGELOG (2)

服务器 (192.168.2.69 / 100.73.245.109) 上的所有改动按时间倒序记录. 每次 `make deploy` 完成必更新.

> 上一卷见 `SERVER_CHANGELOG.md` (截止 2026-05-01 H.7+ alias 身份 + 多 sheet IO + 操作记录).

格式:
```
## YYYY-MM-DD <commit-sha-short> <一句话标题>
- 动了什么
- 为什么动
- 验证方式
```

---

## 2026-05-13 3481008 设备 + 人员 聚合 (项目全局) + 蛛网展开 + 楼栋视图横排 (1 commit, 但是大块)

**抓手**: 之前 (黄昏收尾, 2553f91→abbfe03) 之后, 接着把"聚合"做成项目级全局, 蛛网展开 cluster, 同步给到大屏室内模式 + 人员定位场景. 顺便把楼栋视图标题修横排 (跟 use_type 色板对齐).

### 一锅囊括的子项
| 子项 | 说明 |
|------|------|
| **stores/clusterSettings.js** (新, Pinia) | enabled / radiusM / minPxPerM, 三字段 store. `load(projectId)` 从 `localStorage[nf:cluster:${pid}]` 读, watch 任一字段变化自动落盘. 跨 FloorCalibrationView (设备地图标定页) + IndoorView (大屏室内) 共享同一份 |
| **composables/useDeviceClustering.js** (新) | 通用网格聚合 (`items` ref + `getPos` 参数化), 输出 `singles` / `clusters` / `itemClusterMap` (item.id → cluster.id, 用于反查 list-click pulse). 同导出 `spiderfyOffsets(count, pxPerM, 70)`: ≤8 单圈均分, >8 双圈错位 |
| **FloorCalibrationView** | 本地三 ref → store; 内嵌算法 → composable; 点 cluster 行为 zoom-in 改 **蛛网式展开** (设 `expandedCluster.value`, watch zoom/floor 切换自动收起); SVG `<circle>` halo cyan dashed 圈 + 引线; 列表点击属于聚合的设备 → 该 cluster bubble pulse 3 次 (cluster-pulse-anim 金色 1.35x); 顶部三连 (开关/阈值/范围) 去掉 `v-if="floor && floor.scale"` → 永久可编辑 + `tb-divider` 分隔条 + `tb-group-global` 淡紫色背景框 + 紫色 label, "项目全局" 视觉上跟楼层相关项明显区分; 当前 px/m + 状态 chip 仍依赖 floor |
| **IndoorView** | 从零接入聚合, 设备 / 人员 分别跑同一份 store 配置 (`_devCluster` + `_personCluster`), 渲染时 `devSingles` 替换原 `floorDevices` v-for, `personSingles` 同理. Cluster bubble 设备 cyan / 人员 amber, 48px 圆 + 数字 + 白边. 点 cluster → 蛛网展开成员 (圆形 38px badge, `clusterBillboard` translate(-50%,-50%) 让视觉中心 = 锚点 = 引线终点, 避开 dev-marker pin offset (cap 在 anchor 正上方 62px) 引发的视觉错位); SVG halo dashed 圈 (设备 cyan / 人员 amber); 蛛网设备成员叠加 ↕N 跨层徽标 (放大 30×22 / 13px / 2px 白边 / hover scale 1.1, 跟普通 marker 的 cf-badge 行为一致); 列表 click → cluster pulse; 视图 pan/zoom/楼层切换自动收起 spider |
| **defineAsyncComponent fallback** (TopologyView + IndoorView 对 DeviceDetailPanel) | 加 `loadingComponent` (加载详情面板…) + `errorComponent` ("⚠ chunk 404, 多次部署清缓存所致, 请按 Ctrl+F5 强刷"). 之前 default `defineAsyncComponent(()=>import())` 失败渲染为空 → 多次部署 `rm -rf assets` 后旧 tab 引用的 chunk 静默 404, 用户看到 "返回列表" 按钮但右侧空白 |
| **楼栋视图头部横排** | `.bm-head` row → column flex; 「楼栋视图」4 字一行 (white-space:nowrap) 居中, 下方 "N 层" + 收起按钮 居中并排; 楼层底色不再用健康状态色 (alarm/normal/empty 红绿灰) 而用 `USE_TYPE_COLORS` 业态色板 (商业 cyan / 办公 blue / 停车场 amber / 机房 red / 公寓住宅 purple / 大堂公共区域 emerald / 餐饮 orange / 其他 slate / 未分类 灰), inline `backgroundColor` 写在 `_useTypeColor`; alarm 仍用 pulse 动画 + 红色 box-shadow 但不再覆盖底色; title 改为 `{楼层} · {业态} · {状态}` |

### 后续待办
- FloorCalibrationView 蛛网成员目前还没加 ↕N 跨层徽标 (calibration 页本来就不展示跨层关联), 如要补需要先把 `crossFloorMap` 数据源引过来
- 多次部署 `rm -rf assets` 这个操作其实跟 stale chunk 是 root cause, 后续应该改 `rsync --delete-after` 或临时保留旧 hash 至少 1 个版本

### 验证步骤
1. /devices 路由 → 设备管理 → 楼层标定 tab: 不选楼层时, 右侧聚合三连仍可勾选 + 调阈值, 持久化到 localStorage
2. 选楼层 → 打开聚合 → 点 cluster → 蛛网展开 + halo 底色出现; 列表点击聚合中设备 → bubble 跳金色; 再点 cluster = 收起
3. /indoor 路由 → 同一项目: 聚合开关已是开的; 设备 + 人员各自有 cyan/amber bubble; 点 cluster → 蛛网 + ↕N 徽标 (有跨层关联的设备); 列表点 → cluster pulse
4. 楼栋视图浮窗: 标题 "楼栋视图" 4 字一行, 下方 "N 层 + ⌃" 居中; 楼层色 = 业态色

### 部署
- `make build-fe` + `docker exec netflex-app rm -rf /app/frontend/dist/assets && docker cp dist/. netflex-app:/app/frontend/dist/`
- 用户必须 Ctrl+F5 强刷 (因为 rm -rf assets 导致旧 tab 的 chunk reference 失效)

### 回滚
- `git revert 3481008` + 重 build + cp; localStorage 里的 `nf:cluster:*` key 会保留但无人读

---

## 2026-05-13 (2553f91 → abbfe03) 黄昏收尾 — 大屏 stretch 修复 + 拓扑历史叠图 + Werkzeug→gunicorn (3 commits)

**抓手**: 5.13 全天后续 (上一条) 之后还有 3 处遗留打磨, 一锅落地.

| commit | 一句话 |
|--------|--------|
| 2553f91 | fix(overview): 全屏不再纵向拉伸 — 之前 transform: scale(scaleX, scaleY) 独立两轴, 视口非 16:9 时 ECharts 圆环/数字/文字纵向变扁; 改为 Math.min 统一缩放 (圆=圆, 字=字) + 设计画布尺寸反推为 视口/scale, 内层 inset:0/right:X/50vw 自动吃多出来的空间, 既不变形也不留黑边 |
| 8274010 | feat(topology): 详情面板历史 tab 改堆叠模式 — TopologyView 挂 DeviceDetailPanel 时传 stacked-history=true, 历史 tab 不再 chip 切单指标, 每指标一张 160px 小图垂直堆叠, 共用顶部 1h/6h/24h/7d 时间范围. 与室内楼层右栏行为对齐 |
| abbfe03 | perf(infra): Werkzeug → gunicorn gthread + DB 连接池扩容 — requirements.txt 加 gunicorn==21.2.0; Dockerfile CMD 改 gunicorn 1 worker × 16 threads gthread (1 worker 是因 sse_hub.py 单进程内存 pub-sub 多 worker 会丢事件); config.py 加 SQLALCHEMY_ENGINE_OPTIONS pool_size=20/max_overflow=30/pool_pre_ping; docker-compose.dev.yml 加 command: python run.py 让 dev 保留热重启 |

### 跑分对比 (gunicorn 切换前后, 项目 1 / 42 设备)

```
                   C=5    C=10           C=20           C=50
Werkzeug (改前)    149    305 ms         622 ms         —
gunicorn 1×16      —      288 ms (P95)   594 ms (P95)   1354 ms (P95)
KPI 卡 C=20 P95: 227ms (kpi-cards 是 I/O bound, 多线程明显受益)
```

健康度本身是 **CPU-bound** (compute_device_score 算分), GIL 限制下多线程对它帮助有限; 但 kpi-cards / areas / alarms 等 I/O 主导的接口受益显著. 大致能撑 **50-100 同时在线 / 5-10 瞬时并发** 流畅, 真要再翻倍要 sse_hub 改 Redis pub-sub 才能开多 worker.

### 部署
- `make deploy` (rebuild image + recreate container, smoke 自动跑)
- 验证: `curl -sI http://localhost:5003/api/realtime/_stats | head -1` 看 `Server: gunicorn` (之前是 `Werkzeug/3.1.8`)

### 回滚
- `git revert abbfe03` + `make deploy` 即可回到 Werkzeug
- dev 用户不受影响 (dev compose `command: python run.py` 覆盖了 gunicorn CMD)

---

## 2026-05-13 (322507c → b461d5f) 全天后续 — S6/S7/S8 + 地图打磨 + 历史叠图 (10 commits)

**抓手**: 在早上的 Sprint 5 残留 (896f04c) 之后, 接着推 plan 主线 S6/S7/S8 + 用户反馈打磨. 一天落地 10 commit 涵盖大屏 scale / 二级楼栋视图 / 跨层关联 / 室内透视点击 / 区域筛选 / 实时遥测面板 / 拓扑编辑 + 聚合展开框 + member 持久化 / 地图模式 3 项 / S8 bundle 拆分 / 室内历史叠图.

### 一句话概览
| commit | 一句话 |
|--------|--------|
| 322507c | fix(overview): 大屏 scale 由 contain (Math.min) 改 stretch (独立 X/Y), 占满浏览器窗口无黑边 |
| 18561fb | feat(overview): S6 楼栋迷你视图 (≥6 层楼定位中心下角) + S6.B 跨层关联 ↕N 角标 / popover + S7.A/B/C 详情面板接入拓扑 + 跨频合路器架构反转 (一级右下角 → 二级 parent_id 子节点) |
| 2488ead | fix(indoor): 透视模式下 marker 与 ↕N 角标 click 失效根因 `.floor-orbit { pointer-events: none }` 破坏 3D hit-test, 改 auto + 白名单 mousedown 守卫; 加 DeviceDetailPanel 右栏集成 |
| 978cbd3 | feat(overview): S7.E 地图区域筛选 — 单击 polygon 把右侧总览 5 个 API 加 `area_id` 缩范畴, 再点取消; 选中态高亮区分 hover |
| 6d2ee39 | feat(overview): 实时遥测面板 — 多选设备 (max 4) + 2x2 widget grid + 每 widget 当前值/状态色/mini sparkline/指标 chip 切换 + localStorage 持久化 (key: `overview-realtime:${projectId}:${areaId\|'global'}` 全局/各区域分开) + 5s latest / 60s history 双轮询 |
| aeb6c2f | feat(topology): 画布让位 (右侧面板宽 480px, 拓扑 inline style + ResizeObserver 触发 zoomToFit) + 编辑模式 / 保存位置 / 撤销 + 聚合展开框 (frame zIndex -1 + bbox 包围 + 连接线 anchor topLeft dy=38) + 每系统泳道 + system 标签 + 聚合展开/收起改右键长按 (DOM 级 capture mousedown + elementFromPoint 反查 cellId) |
| 1574409 | feat(topology): 聚合 member 位置持久化 — TopologyNode 加 `member_layout` JSON 字段 + auto-migrate; 后端 save-positions 接受 `[{m_idx, dx, dy}, ...]`; 前端 renderToGraph 读 member_layout 摆 member, mouseup 重算 dx/dy 写 dirtyMap, 保存后刷新仍停在拖动位置, frame 包围盒按实际位置算自动适应 |
| 437a4d0 | fix(overview): 地图模式 3 项打磨 — ①biz 卡 .biz-card-body min-height 36px 让无环卡 (通话统计) 与有环卡 (设备利用) 数字同基线; ②3D 透视下区域命中精确, 抛弃 AMap 内置 cursor:'pointer' + poly.on(click/hover) 走 ground-plane 反投影 (边界宽几像素), 改 map.on + lngLatToContainer 投到屏幕像素做 2D ray-casting, hover/click/dblclick 严格贴边; ③视角操作 pitchEnable/rotateEnable false + 自定义中键拖动 setRotation/setPitch (水平方向反向: 左拖 = 地图向左转), 右键禁浏览器菜单 |
| c02f492 | perf(s8): vite manualChunks 拆 echarts (626K) / x6 (443K) / lucide (28K) 三个 vendor chunk + OverviewScreen 的 TopologyView 改 defineAsyncComponent (切 topo 才拉 X6, 不进 topo 省 443K) + TopologyView 的 DeviceDetailPanel 改异步. 结果: OverviewScreen chunk 539K → 35K, DeviceDetailPanel chunk 523K → 11K |
| b461d5f | feat(indoor): 历史叠图 + 详情面板交互优化 — DeviceDetailPanel 加 stackedHistory prop, 历史 tab 不再选单指标而是每指标各画一张 160px 小图垂直堆叠, 共用上方 1h/6h/24h/7d 时间范围; IndoorView 详情态右栏 20% → 36% (min 460px) + 0.3s 过渡; marker 点击卡顿优化: history/告警 tab 改 v-if + eager loadHistoryAll 推迟到切 tab 才触发 + loadHistoryAll 收齐后一次 commit 避免 N 次 setOption; DeviceDetailPanel 改 defineAsyncComponent (S8 perf, 11K chunk); S7.D URL `?device_id=X` focus 落地 |

### S8 跑分 baseline (健康度 / 总览 API)

项目 1 (42 设备), 容器内 curl localhost:5003 → Werkzeug 单线程 Flask:

```
endpoint               C   N    P50    P95    P99    max     SLO(P95≤500ms)
overview/health/1      5   100  106    149    184    184 ms  ✅
overview/health/1     10   200  223    305    363    378 ms  ✅
overview/health/1     20   200  486    622    777    790 ms  ⚠ (单线程瓶颈, 生产换 gunicorn 解)
overview/kpi-cards/1   5   100   37     48     58     58 ms  ✅
overview/areas/1       5   100   12     20     34     34 ms  ✅
```

### Bundle 阶梯对照

```
                    BEFORE              AFTER
index entry         61K                 58K
OverviewScreen      539K (含 X6+echarts) 35K  ← -93%
DeviceDetailPanel   523K (echarts 重打) 11K  ← -98%
IndoorView          25K                  25K
vendor-echarts      —                   626K (shared, 跨路由缓存)
vendor-x6           —                   443K (shared, lazy 切 topo 才拉)
vendor-lucide       —                   28K  (shared)
```

### 部署链 (每次)
1. scp .vue / .py → `/root/Netflex_claude/Netflex/...`
2. `cd /root/Netflex_claude/Netflex && make build-fe` (host docker run node:20-slim)
3. `docker exec netflex-app rm -rf /app/frontend/dist/assets && docker cp dist/. netflex-app:/app/frontend/dist/`
4. .py 改动: `docker cp app/... netflex-app:/app/app/...` (image baked-in, restart 无效)
5. 容器内 `grep` 关键标识确认上线 + 用户视觉反馈

### 测试数据
跨频合路器 device 10885 (project=1 system=null parent_id=10859 cross_system_ids=[2,3]) + product_type 9991, 留作功能演示, 由用户决定何时删.

### 回滚
任一 commit 单独 `git revert <sha>` 都安全:
- 前端: revert + build-fe + docker cp dist + grep 验证
- 后端: `1574409` 加了 `topology_nodes.member_layout` 列, 数据安全 (NULL 不影响); 物理 drop 需手 SQL.

### 后续
- S8 待做: 拓扑 200 节点 FPS 实测 / SSE 重连模拟 / 24h 内存长跑 (需手动 / DevTools)
- 生产部署前考虑: gunicorn 替换 Werkzeug + nginx 启用 gzip (现转 ~1.2MB 原始, 启 gzip 后 ~280KB)
- IndoorView 详情面板首次切到「历史」tab 仍有 ~1 round-trip 延迟 (并发 N metric history) — 如反馈仍卡可考虑骨架占位

---

## 2026-05-13 896f04c Sprint 5 残留收尾 — 二级缩略图回溯 + 跨频合路器特殊节点

**抓手**: plan §6 拓扑模式 Sprint 5 残留两块: ①二级拓扑顶部加一级缩略图 + 当前位置回溯 (plan §6.2), ②跨频合路器节点固定一级右下角 + 连线从各系统末端汇入 + 独立显示状态不参与算分 (plan §6.1 决策 13/16).

### S5.A 二级拓扑顶部一级缩略图 (TopologyView.vue)
| 项 | 实现 |
|----|------|
| 入口 | level === 2 时右上角浮 absolute 面板 (top:92, right:20) |
| 数据 | onMounted 拉一次 `/api/systems?project_id=` 缓存; 复用已有 deviceMap 聚合 |
| 内容 | 行式 minimap-cell: 每个 system 一格 (色点 + 名 + 设备数 + ▲) + 跨频合路器单独一格 (紫色边框) |
| 状态色 | critical→红, alarm→黄, online→绿, offline→灰, empty→灰透明 |
| 当前位置 | parentDeviceId → deviceMap 反查 system_id → 高亮该 cell + ▲ 弹跳动画 + 底部 "📍 系统名 / 当前近端机" |
| computed | `level1Snapshot` (聚合) / `currentSystemLabel` (反查) |

### S5.B 跨频合路器特殊节点
**后端** `app/routes/topology.py`:
- `auto_layout()` 加 `system_end_node` dict, 每个 system 循环结束记录"最后一列 first_node" (近端机列)
- 跨频合路器节点建好 + db.flush 拿 id 后, 按 `dev.cross_system_ids` (空则兜底所有系统) 给每个目标 system 末端建一条 fiber TopologyLink 汇入
- `summary['links']` 计入

**前端** `frontend/src/components/TopologyView.vue`:
- `addDeviceNode()` 检测 `dev.is_cross_system`: 紫色 stroke (#a855f7) + 紫色背景 (rgba(76,29,149,0.65)) + label 改 `⚡跨频 · ${name}` + bodyClass 加 `topo-node-crossband`
- CSS 加 `@keyframes topo-crossband-glow` 紫色呼吸动画 (alarm/critical 提速, offline 暂停)
- 状态环色不主导节点配色 (status 独立显示)

**健康度算分**: 后端之前已过滤 (compute_device_score 222 / compute_system_score 320 / compute_project_score 398), 本次无改动.

### 验证
1. ✅ vite build (docker `node:20-slim`) → `OverviewScreen-Bxktacuk.js` 1035 KB
2. ✅ docker cp dist + 容器内 md5 一致 (ff07c8...)
3. ✅ bundle grep `topo-minimap` / `isCrossBand` / `跨频` 都在
4. ✅ python ast.parse(topology.py) OK
5. ✅ docker restart netflex-app + healthz 200
6. ✅ 用户视觉确认 ⚡跨频 + 紫色 stroke 生效 (二级缩略图与连线汇入用户后续反馈)

### 测试数据 (待清理)
为视觉验证临时建, 等用户后续指示再删:
```sql
DELETE FROM devices WHERE id=10884;          -- 'TEST 跨频合路-1'
DELETE FROM product_types WHERE id=9991;     -- 'TEST 跨频合路器' sub_type=cross_band
```

### 回滚
- 前端 / 后端: `git revert <this commit>` + 重 build/cp + restart
- DB: 清测试数据即可, 无 schema 变更

### 后续
- S6 残留: 楼栋迷你视图 + 跨楼层关联 API + 角标
- S7 详情面板 (实时遥测 + 时序图 + 告警面板 + 跨视图联动)
- S8 验收 + SLO

---

## 2026-05-11 项目总览模块 Sprint -1/0/1 + 2+3 架构重构 — 31 commits 一锅 (a82cb6d → 29d8fd1)

**抓手**: 用户 5/10 晚一锅 Survey 签字的 32 条产品决策 (plan `~/.claude/plans/2026-05-10-overview-module-design.md`), 5/11 一日完成数据底盘 + 三级算分引擎 + 健康度规则 UI + 告警规则模板架构重构. 单 repo (Netflex), `feature/overview-module` 分支.

**前置**: Sprint 0/1 起手前用户用 AskUserQuestion Survey 一锅签 32 个决策.

### 顶层抓手 (按主题归类)

#### 主题 1: Sprint -1 — 时区改造 + TimescaleDB 接入 (1 commit a82cb6d)
- DB 切 `Asia/Shanghai` 时区
- 启用 TimescaleDB 2.26.4 扩展, 为 Sprint 1 hypertable 做准备

#### 主题 2: Sprint 0 — 数据模型整改 + 子类型 UX (3 commits 6490e2e/0583e28/ffcefec)
- ProductType 字段整改 (`sub_type` 子类型 + 双工器 `sub_type=null` 清理)
- DeviceDrawer 加系统/网关下拉
- 图标资源搬迁

#### 主题 3: Sprint 1 — 健康度评分体系 5 刀 (5 commits 7dc2bac → d116039)
- **第一刀** 数据底盘: `driver_params` +3 列 (`is_health_metric` / `is_common_metric` / `health_default_thresholds`) + 3 张表 (`health_rule_sets` / `health_score_history` hypertable / `device_telemetry_ts` hypertable) + `default-global` 规则
- **第二刀** 驱动 XML 解析扩展: `<healthMetric>` / `<isCommonMetric>` / `<healthDefaultThresholds>` 三标签读取
- **第三刀** 算分引擎: 设备/系统/项目 三级聚合 + `MockTelemetryStore` (确定性 hash) + 跨频合路器跳过
- **第四刀** API: `/health-rules` CRUD + `/preview` + `/overview/health/:pid` + `/health/history`
- **第五刀** UI: `HealthRules.vue` 权重滑块 + 严重度 + 评估范围 + 双段预览

#### 主题 4: Sprint 1 修正 (2 commits c52b658/9fa7c16) — 用户反馈 6 项
- **α 后端**: `scope=system` + 分层覆盖 + 乘性折扣 + `included_device_ids` 白名单 + DELETE 端点
- **β 前端**: 样式标准化 + 权重联动 100% + 设备白名单 + 系统/设备双段预览

#### 主题 5: 截图驱动 UI 收口 (3 commits b630aea/3245a04/3e59cef)
- 6 项布局/toolbar/类别简化/严重度中文/抽屉文案 修正
- 健康度说明文案改交付语言 (去开发术语)
- 设备贡献显示名称 + 预览二级筛选

#### 主题 6: 补差 — `ProductType↔DriverVersion` (2 commits 4ca757a/a1c27a2)
- **α 后端**: `ProductType` 加 `driver_version_id` 字段 + `_param_score` 启用真实算法
- **β 前端**: `ProductTypeDrawer` 加驱动版本绑定下拉

#### 主题 7: 问题 1+2+3+4 修正 (3 commits ee9e6a8/a2a702e/b1b1a3c)
- **γ 后端**: `applicable-params` 端点 (规则级选参量参与算分)
- **δ 前端**: 参与算分的参量与阈值 UI (按 ProductType 嵌套, 4 列阈值 input)
- 问题 1+4: 默认全部折叠 + 新建规则 eager create (POST 立即创建草稿, 取消即删)

#### 主题 8: 删除流程修正 + 2+3 A 切片 (2 commits bd5c4fd/acbb5ba)
- 删除 confirm 文案去 `(软删, 可后期恢复)` + 容忍 404 (防止 cancelEdit 二次 DELETE 报错)
- 2+3 A: `alarm_rule_template_items` 加 `trigger_type VARCHAR(16) DEFAULT 'event'` + 唯一约束改名 `uq_arti_tpl_pt_tt_ac`

#### 主题 9: 2+3 架构重构 — 10 切片 (B0/B1/B1.5/B2/B2-fix/B3/C/E/D/文档) ⭐ 当日核心
**对齐**: 阈值 single source of truth = 告警规则模板; 健康度规则只管"选哪些告警计入算分 + 权重".

| 切片 | commit | 内容 |
|---|---|---|
| B0 | `33dc357` | 业务类别字段地基 (3 张表加 `category VARCHAR(16) DEFAULT 'fault'`) |
| B1 | `a374907` | 告警规则模板 UI/API 加业务类别 + 30 条全局字典按 4 类一次性归类 |
| B1.5 | `18f4e0e` | 弹窗选告警码自动联动类别 (`onAlarmCodeChange` 查字典同步) |
| B2 | `0d45a59` | 告警规则模板 UI 加参数告警段 (`trigger_type=parameter` + 阈值 + 绑定事件) |
| B2-fix | `f28870a` | 布局延伸到底部 (`.layout` `min-height: 680px` → `flex:1 + min-height:0`) |
| B3 | `5767092` | 参数告警触发服务 + 2 层去重 (L1 自身 / L2 绑定事件), 不挂 scheduler |
| C | `ad3ea81` | 算法按 4 类业务桶 + 删 `_param_score`/`_link_score` + 闭环 B3 |
| E | `6e0d35a` | HealthRules.vue 权重 UI 4 维 → 在线+4 类 + 严重度键改 critical/high/medium/low |
| D | `2a3a46c` | HealthRules.vue 删参量阈值段 + 加按 4 类勾告警代码段 + 后端 `included_alarm_codes` |
| 文档 | `29d8fd1` | 健康度说明抽屉补 八、参与算分的告警类型 + 修七章阈值残留文案 |

**新算法 (C 切片)**:
```
total = 100 × online × Σ(cat_score × cat_weight / Σ cat_weight)
cat_score = max(0, 1 - 0.15 × Σ severity_weights[level])  // 桶内告警按严重度累加扣分
```
默认权重: `fault: 0.40 / performance: 0.25 / connectivity: 0.20 / environment: 0.15` (和=1)

### 关键架构决策

1. **健康度新维度**: 在线 (乘性门槛, 离线直接 0) + 4 类业务桶 (故障/性能/连通/环境)
2. **业务类别 4 类固化** — fault/performance/connectivity/environment, 暂不做字典维护
3. **告警去重 2 层** — L1 同 device+code 活跃跳; L2 `bound_event_code` 不空且事件活跃跳 (avoid 双扣)
4. **B3 不挂 scheduler** — mock 阶段无意义, 在 `compute_project_score` 头部调用即闭环
5. **`compute_device_score` 5 维 breakdown** — `online + fault/performance/connectivity/environment`
6. **`_alarm_score` / `_param_score` / `_link_score` 全删**, 合并到按类别桶算分

### 待解决 (memory 已记账)

1. **告警码字典翻译**: 平台 `alarm_codes` vs 驱动专属 (`V_GJZT_*`) 不对应, 缺翻译/维护入口
   → `memory/project_alarm_code_dict_translation_todo.md`
2. **真采集 worker**: 当前 mock TelemetryStore, Sprint 2+ 实时采集接入后挂定时器
3. **健康度异常通知**: 用户决定后续统一做"通知模块"时一并接入

### 验证方式

- migration 日志 (`docker logs netflex-app | grep migrate`):
  - `[migrate] 2+3 A: trigger_type added`
  - `[migrate] 2+3 B0: 3 张表 category added (default fault)`
  - `[migrate] 2+3 B1: alarm_codes 30 conds classified (fault=4 perf=8 conn=10 env=8)`
  - `[migrate] 2+3 B2: alarm_rule_template_items.bound_event_code added`
  - `[migrate] 2+3 D: health_rule_sets.included_alarm_codes added`
- DB 直查: `information_schema.columns` + `SELECT category, COUNT(*) FROM alarm_codes GROUP BY category;`
- Python 烟测: `docker exec netflex-app python3 -c '...'` 直调 `compute_device_score` / `trigger_parameter_alarms_for_project`
- 前端三方 md5: `host == container == curl(:5003)` (真实入口 :5003 不是 :80, memory 已记)
- UI 截图驱动: 用户每轮反馈 → 修

### 部署方式

```bash
# Backend (Python)
docker cp app/{__init__,models,routes,services}/*.py netflex-app:/app/...
docker restart netflex-app

# Frontend (Vite build + dist cp)
cd frontend && docker run --rm -v $(pwd):/work -w /work node:20-slim sh -c 'npm run build'
docker cp frontend/dist/. netflex-app:/app/frontend/dist/

# Verify
docker logs netflex-app | grep migrate
curl -s http://localhost:5003/assets/<file>.js | md5sum
```

### 文件清单

**后端 (新增 3 / 改 9)**:
- 新增: `app/models/health.py` / `app/services/health_calculator.py` / `app/services/telemetry_store.py` / `app/services/parameter_alarm_service.py`
- 改: `app/__init__.py` (多块 migration 累积) / `app/models/{alarm,device,driver}.py` / `app/routes/{alarm_rule_templates,devices,drivers,health}.py` / `app/utils/driver_xml.py`

**前端 (新增 1 / 改 4)**:
- 新增: `frontend/src/views/HealthRules.vue` (~1070 行, 多轮大改)
- 改: `frontend/src/views/AlarmRuleTemplates.vue` (B1/B1.5/B2/B2-fix 累计 +~300 行)
- 改: `frontend/src/components/ProductTypeDrawer.vue` (加驱动版本绑定)
- 改: `frontend/src/router/index.js` (+`/health-rules` 路由)
- 改: `frontend/src/layouts/MainLayout.vue` (+菜单 健康度规则)

总计 31 commits, 约 3000 行代码改动.

---

## 2026-05-07 楼层渲染策略 (B+A+A+C) + 标定页一锅 (1 commit 506c8f0, 截图驱动 ~25 轮迭代)

**抓手**: 用户截图驱动. 一天内完成 楼层图纸 PDF→SVG/PNG 双输出 + 智能阈值切换 + 标定页 marker 视觉/交互 + 数据持久化 + IconResource 联动 等多模块修复. 单 repo (Netflex), 1 个大 commit + 1 个 changelog commit.

**前置**: 上一天 (5/6) 设备/能力字典/陌生访问 收口 (commit 733e6cd) 已归档.

### 顶层抓手 (按主题归类)

#### 主题 1: 楼层图纸渲染策略 (B+A+A+C 决策, 用户拍板)
- 用户截图: B2F 标定时图纸纯白 (无线条) + 6F 标定卡顿
- **B**: PNG 长边 2400px (平衡清晰/体积, 1-2MB)
- **A**: 切换按钮放视口右下 (跟缩放按钮一组)
- **A**: B2F 显示问题 S1 一起修 (vector-effect 注入)
- **C**: 智能阈值 (<2MB 矢量/2-10MB 可切/>10MB 默认位图)

技术修复:
- `pdf_to_svg.py`: hairline 兜底 (`stroke-width="0"` → `0.5`) + `<style>vector-effect:non-scaling-stroke</style>` 注入. 修 PyMuPDF 输出的 path 用 `transform="matrix(0,-.03,...)"` 缩 0.03×, stroke 跟着缩到 0.015px 全透明 — vector-effect 让 stroke 不随 transform 缩放
- `pdf_to_png.py` 新建: PyMuPDF `get_pixmap(zoom=2400/longer_side)` 输出 PNG (alpha=False 白底)
- `image.py`: 同时输出 SVG + PNG, 写 `preview_path` / `svg_size` / `image_strategy` 字段
- Floor 模型 + DB 加 3 字段 + alignment_locked (4 字段)
- `GET /api/floors/{id}/preview` API
- 前端 `floorImgUrl(floorId)` helper + `effectiveMapMode` 智能选择
- Step 1 Eye 预览永远 PNG; Step 2/3/4/5 + FloorCalib `:icon-reload-key` prop + `cycleMapMode` 三态切换 (智能/矢量/位图)
- `floor.image_width` 替代 `img.naturalWidth` (PNG 2400 / SVG 842 自然 size 不一致 → Step 3 上下层对齐 size 错位修)
- 容器棋盘格 → 白底 (.scale-viewer/.preview-canvas/.canvas-container, MapView 不动)
- 一次性脚本: 8 张 area_10 SVG vector-effect 注入 + 生 PNG (2400×1696, 123-266 KB) + 写 DB (svg_size 列实测 6F=46.7MB, B2F=1.7MB)

#### 主题 2: 楼层 Wizard 数据保存 (退出/进入 全字段保留)
- 用户痛点: 退出 wizard 后再进, Step 2 比例尺保留但 Step 3 锁定状态丢, 业态丢, Step 4 选框丢
- 后端 `PUT /api/floors` 加接住 5 字段:
  - `use_type` (业态)
  - `pivot_anchor` (Step 3 第二对齐点)
  - `align_offset_abs` (绝对偏移)
  - `align_ref_floor_id` (参考层)
  - `alignment_locked` (锁定状态, 新加 BOOL 列)
- 前端 `onCancel` 改 async, 退出前调 `persistBasisData/persistAllAlignments/persistAllCrops`
- `loadExistingFloors` 还原 `use_type` / `pivot_anchor` / `alignment_locked` 到 reactive maps
- Step 4 `.floor-side-list-sm` 加 `flex: 1 + overflow-y: auto` (之前 `max-height: 240px + flex: 0 0 auto` 卡 4 张, 8 张全显)

#### 主题 3: 设备 Marker 视觉/交互一锅 (FloorCalibrationView)
- 双击设备 → 点画布无落点 (drag.mode='list-to-canvas' 被 onCanvasPointerDown 覆盖成 'pan' → idle return) — 加 `if (drag.mode === 'list-to-canvas') return` 守卫
- 选中态蓝色巨圆 (38×38 ::before 在 stage 5x scale 下变 200px+) — `--inv-scale` CSS var + `transform: scale(var(--inv-scale))` 反向缩, 后续连同 ::before 移除 (clip-path 裁掉)
- marker hit area 38×38 矩形覆盖相邻设备 — `clip-path: circle(50%)` 圆形 hit (角落 pointer events 透传)
- 缩放后 hit area 跟视觉不一致 (5x 时 hit 190px 但视觉 38px) — `.marker` 整体 inline `transform: translate(-50%,-50%) scale(1/view.scale)`, marker-inner 简化 (parent 已 inverse-scale)
- 位置描述文字不显示 (clip-path 把子元素 marker-note 也裁了) — 移出 .marker 容器, `<template v-for>` 包 `<div v-if>` 单独 absolute, `markerNoteOuterStyle(m)` 跟图标位置一致 inverse-scale
- v-for + v-if 同元素 (Vue 3 `m` 在 v-if 阶段未定义) → **整个组件 runtime 崩白屏**, 拆 `<template v-for>` + 内嵌 `<div v-if>`
- ESC 键取消落图 (`startListTapDrag`/`startAssetTapDrag` 注册 `_onTapDragEsc` keydown listener, 触发 `cancelTapDrag` 清状态 + 移除所有 listener)
- 双击已标定设备屏蔽 (`onListItemDblClick` 加 `if (d._calibrated) return` + toast)
- 右键 [修改位置描述] → [位置描述] 文案; `window.prompt()` 改用 confirm 卡 (`action='edit-desc'`); `name` `<input>` 改 `<span>` 只读; saveConfirm 'edit-desc' 分支只 PUT location_desc

#### 主题 4: IconResource 管理 (创建/编辑/联动)
- 用户痛点: 通信射频类目下创建双工器图标关联产品类型 → 设备列表/图纸用默认图标 (没生效)
- POST `/api/icon-assets` **不接** `product_type_id` form 字段 → 加 form 接收 + 跟 PUT 一致的反向绑定逻辑 (`ProductType.icon_asset_id`)
- `IconAsset.to_dict` **不返** `product_type_id` → 反向 query `ProductType` 加上 (编辑时回填正确选中)
- IconManagerDrawer 改完图标 → 设备列表/图纸不实时刷新 → DeviceMapView 加 `@changed="onIconResourceChanged"` 调 `loadDevices()` + `iconReloadKey++`
- `iconReloadKey` 刚开始用 `:key` remount FloorCalibrationView, 但 IconManagerDrawer 也加了 `:key` → IconManagerDrawer remount 后 `watch(visible)` 不触发 (immediate=false), loadAll 不调, 抽屉显示空 → 撤销 IconManagerDrawer 的 :key, FloorCalibrationView 改 `iconReloadKey` prop + watch 触发 `loadDevices` (保留 selectedFloorId, 不破坏当前楼层选择)
- 使用数量只显示 `building_marker_count` → 改显示 `pt_count + bm_count` 之和

#### 主题 5: UI / Layout 细节
- 设备视角列表无垂直滚动也无分页器 — 自定义分页器 `<button>上一页</button>` 替换为标准 `NfPagination` (`«‹ [1] 2 3 ›»  每页 15`); `pageSize` 改 `ref(15)`; `.device-pagination` 用 `position: sticky; bottom: 0` 始终贴底; sticky thead
- 修改密码点保存后强跳 `/my-project/overview` (不回原页) — 改 `router.back()` (与 `goBack` 一致), fallback 时才 push

### 用户原则沉淀

- `memory/project_floor_image_strategy.md` (新增): SVG+PNG 双输出方案 + 智能阈值, 后期机场/会展级 (PDF>5MB) 必做瓦片化 (PyMuPDF + gdal2tiles + Leaflet, 1-2 周, 占坑字段 image_strategy='tiles' 已加)

### 部署链路 (host=container=curl 全程验证)

- 后端: 多次 docker cp app/. + restart, host 改代码后必须 docker cp (容器代码 baked-in, 只 uploads 是挂载)
- 前端: 多次 build (node:20-slim docker run) + dist docker cp, 最后 commit 时 dist hash 实时 ~30 个 MapManagement bundle (累积旧版未删, 后续可清)
- DB 迁移: alignment_locked + preview_path + image_strategy + svg_size 列加完, 自动迁移在 floors 块 (一次手工 ALTER 兜底因 _auto_migrate 中途 NameError)

### 复盘要点

1. **PyMuPDF SVG 输出陷阱**: stroke-width=0 不绘制 + path transform 0.03× 让 stroke 跟着缩 — 一行 vector-effect CSS 标准属性兜底, 比每条 path 加属性轻 (但要内联在 `<svg>` 后立刻插, 不能在 `<defs>` 后, 因为有的 PDF 转出来没 defs)
2. **CSS clip-path 副作用**: 修了 hit area 圆形, 但**裁掉所有子元素**, marker-note 完全不显示 — 提醒后续: 用 clip-path 时检查所有子元素位置, 必要时把溢出元素 (徽章/标注) 移出容器单独定位
3. **Vue 3 v-for + v-if 同元素**: v-if 优先级高, `m` 未定义 → ReferenceError → **整个组件白屏** (而不是单元素丢失). 标准模式 `<template v-for>` 包 `<div v-if>`. 这次教训: build pass 不等于 runtime OK
4. **SPA chunk 缓存**: 部署后用户必须**硬刷** (Ctrl+Shift+R) 才拿新 chunk. 已加到验收路径标准说法. 后续 memory 补一条规范?
5. **keep-alive 误用**: 用户说"返回时保留页面" 我以为是状态保留, 加了 keep-alive (cache state), 用户说"不要影响数据刷新" → 撤销, 改用 `router.back()`. 教训: "保留页面" ≠ "保留状态"
6. **`:key` 强制 remount 副作用**: IconManagerDrawer 加 :key 后 `watch(visible)` 不触发 (immediate=false), 抽屉空白. 教训: remount 跟数据加载入口绑定, 检查 watch 是否依赖 visible 切换

### Sprint 收口标识

- 1 commit 506c8f0 + 1 docs commit (本文)
- 双输出 + 智能切换 + marker 交互 + 数据持久化 + IconResource 联动 + 路由返回 全部交付
- 瓦片化方案 已沉淀 memory, 等用户场景 (机场/会展) 触发再启动
- 下一阶段: 等用户驱动

## 2026-05-06 设备模块 / 能力字典 / 陌生访问 — 23 commits 一锅 (6da8e29→29b748c, edge 8a5b71a)

**抓手**: 用户截图驱动整理. 一天内完成 设备白名单 UI 重构 + 能力字典升级到用户线下 16 项规范 + 信道机/对讲机 ID 字段双轨 + 详情页 6 项整改 + 陌生访问 屏蔽改造 + UI 滚动条/IP 等细节修复. 共触及 双 repo (Netflex 22 commits + edge-gateway 1 commit).

**前置**: 上一天 (5/5) Sprint 2.5 设备地图深度重构 (20 commits eb17164) 已收口.

### 顶层抓手 (按主题归类)

#### 主题 1: 路由/菜单/详情页瘦身 (-3500 行)
- 6da8e29 精简菜单 — 侧栏删 5 项 + 项目信息删 3 tabs
- ce71ddf / 5853431 / d5791f3 三连删 真孤儿 view (UnitManagement / AlarmRules / ProjectManagement / Gateways / EdgeTargets / Personnel / map-management 等), 净减 ~3230 行
- 044bb7f 操作列删 [位置] 按钮 + 整体清理 DeviceLocationDialog 组件 (-278 行)
- 19f0297 删 2 个 stale 筛选状态 (网关托管 / 历史待确认)

#### 主题 2: 设备白名单 UI 大改造 (用户截图 5+ 轮迭代)
- f535d27 UI 三连改: 工具按钮上移 tab 行 / filters 单行 / 统计排序
- 64333d0 按类型 tab 第一层过滤 (产品库驱动, sortedStatTypes)
- c9f259b 重置按钮排除 filters.type
- ac2d790 / da198b6 能力筛选 — 宽度 450 + 按 tab 类型派生 + 切 tab 清理 stale chip
- 0f4284b / 24ce036 对讲机 talkie_id 字段 (DB 列 + DeviceDrawer 必填表单 + 列表 ID 列)
- dc6ae2d 设备详情页 6 项整改 + 信道机 repeater_id (镜像 talkie_id)
- d0f3034 列表 BLE 三列 (UUID/Major/Minor) + 状态列条件门控 (天线/信标 tab 不显示状态)
- bd2a419 天线/信标 不显示 IP — 列表/编辑/详情 4 处一并隐藏

#### 主题 3: 能力字典升级 (产品库 → 16 项用户线下规范)
- c300d5c 能力字典 12 → 16 项 — 用户 Excel 定义的中文名/group 严格落库
  - 删 6 项: ble_locator/ble_scanner/ble_advertiser/voice_talkie/antenna_radiator
  - 加 9 项: ble_beacon/oneway_talkie/twoway_talkie/message_dmr/gps_dmr/ble_dmr/remote_control/alarm_report/power_level
  - 70 条产品库 capabilities 数组按 Excel 重新落库 (68 UPDATE + 2 SOFT-DELETE id=111/114)
  - DeviceDrawer 业务代码同步迁 ble_locator → ble_beacon, 删对讲机 MAC 段
- a3eb270 产品库管理页 类型筛选 派生自实际产品库 (修硬编码遗漏)

#### 主题 4: 陌生访问 忽略 → 屏蔽 (业务真终态)
- 29b748c 前端 + edge 8a5b71a 后端: dismissed → blocked
  - 边缘 compat.py 加 blocked 早退分支 (复发不重置 pending, 仅累 count, UI 安静)
  - DELETE 改硬删 (db.session.delete), blocked 状态拒删 (防误删审计断链)
  - 一次性迁移 老 dismissed → blocked (实测 2 条)
  - 前端 4 状态 footer: pending [转正][屏蔽] / blocked [取消屏蔽] / promoted [删除记录]
  - 批量"忽略"→"屏蔽"

#### 主题 5: UI 细节修复
- 101dbd6 网关列表 5s 轮询闪烁 — 静默模式 (silent param + 模板条件)
- 25c5b93 远端机 [上级近端机] 3 连击 — parentNearEndOptions 漏定义 + 必填 + 关联数徽章
- e22e561 / 3e6e3a3 4+1 个滚动条 / 状态显示 假阳性修
  - 全部 tab 中天线/信标行 状态显 — (行级 deviceSupportsStatus)
  - .type-tabs / .nf-tabs-header 显式 overflow-y: hidden 修垂直滚动条假阳性
  - DeviceDetailDrawer 滚动条贴右 (与 DeviceDrawer 对齐)

### 用户原则沉淀 (memory/项目规范)

- memory/project_pending_features.md (commit dc6ae2d 同步沉淀): 对讲机在线判活 + 位置信息按定位引擎规则 (2 项, 等心跳源/定位引擎落地)
- memory/project_delete_strategy_design.md (本日新增, 不入 commit): 用户两大删除原则 (产品库硬删/白名单选择性+占位) + 动态关联机制 (CascadeRegistry 注册中心 + 元数据扫描兜底 + CI 强校验), 等业务收口后重启评估再落地

### 部署链路 (host=container=curl 三方一致全程验证)

- 多次前端 build + docker cp dist + restart, 各 commit 部署 hash 见 commit msg
- 后端 4 文件 (含 edge 4 文件) host=container 全 OK
- DB 迁移: talkie_id INTEGER + repeater_id INTEGER 加列 ✓; rejected_attempts dismissed→blocked 一次性迁移 ✓

### 复盘要点

1. **patch 脚本协议补丁第 5 次纠偏 (沉淀回 memory/feedback_patch_script_protocol)**: Devices.vue 是 CRLF, E() helper 加 NL 自动探测 + .replace(LF, NL) 适配, 防"anchor count=0 假阴性"
2. **能力字典语义升级风险**: 后端 /api/capabilities 改 12→16 + DeviceDrawer hasCap 迁移 ble_locator→ble_beacon 一并执行, 否则 BLE 段消失
3. **owner 意识颗粒度**: 用户 Excel 自定义中文名时, 我曾推断后被纠偏 ("不要改我定义的中文名"), 立即回滚 + 用 Excel sheet 真值

### Sprint 收口标识

- 23 commits 一锅, 双 repo 同步, 0 业务断链
- 删除策略 已沉淀 memory, 等业务收口后重启评估
- 下一阶段: 用户决定的"业务收口"时间点

## 2026-05-05 Sprint 2.3 续 / 2.4 / 2.5 — 设备地图深度重构 (20 commits, 7f77540→78aacb3)

**抓手**: Sprint 2.3 入库 (d9bfc27) 后用户连续驱动深度重构. 20 commits 跨设备白名单/楼层标定/室外标定 三大模块, 完成顶层设计 location_mode 字段重构 + 室内外 UX 完全对齐.

### Commit 链 (倒序)

```
78aacb3  fix:  outdoor 布局还原 — 与室内一致 (左 aside + 右地图)
c197932  fix:  4 bug 一锅 — confirm 边界 + 列表样式 + bm infoCard + 显隐聚合
8d6b2b5  fix:  outdoor Tab 样式 + 标识物模板 0 条 双修
3a0db6f  feat: Sprint 2.5 outdoor 建筑标识物 (schema + API + UI 全套)
e4df55e  feat: 单/双击拉通 + 列表 location_desc 显示
29ec103  feat: 室外交互拉通 (DOM marker + 状态机) + fitView + overlay 校正
efa14e1  feat: 室外标定 — Tab 重命名/重排 + 楼层叠加 + 拖拽落地 + 禁区检测
6adb2bd  feat: Sprint 2.4 location_mode 互斥重构
8b72fdc  fix:  pending/calibrated 过滤改 indoor_pos 真值 (outdoor 设备掉链子)
603cb15  style: pane 320px + tab nowrap
711d623  feat: 同图层 + 三 Tab + 删 mode 互斥
29e5e10  feat: pending pane 双 Tab 重构 — 标定不移除
c444079  fix:  fixed_position 允许 floor_id 单独存在 (待标定)
20c461d  feat: Sprint 2.3 Q123 — 测试数据清理 + product_types 去重 + 后端兜底
5da0553  feat: op-log 刷新加完成 NfToast
5444323  fix:  refresh 闪烁 — 增量不触发 v-if 切换
d357766  fix:  op-log 真彻底修 — 去 directive + 刷新增量
1c2806c  fix:  hotfix — 表头复制 + operator 历史回填
4c00053  feat: Sprint 2.3 设备白名单 4 项拉通
7f77540  feat: 楼层下拉树形 popover
```

---

### 顶层设计变更

#### Sprint 2.4: `location_mode` 显式互斥字段 (commit 6adb2bd)

**底层逻辑**: 弃用 `calibration_status` 派生 4 态 (untagged/indoor/outdoor/both) — 它依赖多字段组合做语义判断, 永远会有边界遗漏 (如 outdoor 状态被前端两边过滤都不收的真因). 改为**显式字段** `devices.location_mode VARCHAR(10) ∈ {indoor, outdoor}` 互斥单选, 一处真值, 全链路对齐.

- DB: `ALTER TABLE devices ADD COLUMN location_mode`
- 启动迁移: 派生规则 (有 floor_id → indoor, 仅 GPS → outdoor, 全空默认 indoor, 冲突 floor_id 优先清 GPS)
- POST/PUT 互斥: indoor 清 GPS / outdoor 清 floor+area+indoor_pos
- DeviceDrawer 加位置归属单选 + 切换 NfConfirm 警告清反向字段
- DeviceDetailDrawer 加 mode 徽章 + 互斥字段块
- 13 设备迁移: 6 indoor + 0 outdoor + 7 默认 indoor + 1 冲突 GPS 清

#### Sprint 2.5: `building_markers` schema 扩展 (commit 3a0db6f)

**抓手**: 设备已支持 outdoor, 标识物也必须对齐.

- DB: `floor_id NULL 化 + 加 project_id + location_mode + outdoor_pos_lng/lat`
- 启动迁移: 老 bm 全 `location_mode='indoor'`, project_id 从 floor→area→project 反推
- POST 双分支互斥 (indoor 必 floor_id+indoor_pos / outdoor 必 project_id+outdoor_pos)
- PUT 加 location_mode 切换互斥
- 新接口 `GET /api/projects/{pid}/outdoor-building-markers`
- `list_floor_markers` 加 `location_mode='indoor'` 过滤拉通

---

### 三大模块改造

#### 模块 1: 设备白名单 (Devices.vue + DeviceDrawer.vue + DeviceDetailDrawer.vue)

| 抓手 | 真因 + 修法 |
|---|---|
| op-log 弹窗表头复制 | v-data-table directive autoWrap MutationObserver 在 reactive 更新时 wrap 二次, 删 directive |
| op-log 刷新闪烁 | refreshOpLog 触发 opLogLoading=true → v-if 切 table 销毁/重建. 加 opLogRefreshing 独立 flag, 不动 opLogLoading |
| op-log 完成提示 | 复用 NfToast: `刷新成功, 新增 N 条` / `已是最新` / `刷新失败` |
| operator 显示账户ID | _current_user_label 改查 User.realname \|\| account; 历史 40 条 SQL 一次性 backfill |
| product_types 重复 (信道机 Mark1000 MAX × 3) | DB 7 组 dup, 14 条软删, partial unique index `uq_product_types_active` 防再发, POST/PUT 加 4-tuple 拦截 |
| 转正后产品型号空 | watch type 在编辑模式不重置 product_type_id; 后端 create_device 加必填兜底 |
| 编辑产品型号丢失 | watch type 加 `if (props.editing) return` 门控, 防初始化时清空 |
| 区域楼层 + 室内坐标 校验冲突 | _validate_device_by_capabilities 规则 2 (fixed_position+floor 必 indoor_pos) 与渐进 UX 冲突, 删 |
| 字段拉通 | device.remark 弃用统一 location_desc (6 处 frontend + DB 迁移) |
| area_id 自动反推 | floor_id 变更时 PUT 自动反推 area_id, Device.to_dict() 兜底反推 |

#### 模块 2: 楼层标定 (FloorCalibrationView.vue)

| 抓手 | 实现 |
|---|---|
| 楼层下拉 | inline 树形 popover (区域可折叠, 楼层缩进, 镜像 MapManagement 区域树) |
| pending pane 三 Tab | 本楼层 (未标定+已标定 chip 区分) / 未分配 / 建筑标识物 (模板池) |
| 标定不消失列表 | 双 ref pending+calibrated 维护, Tab 1 floorListItems computed 合并显示, 切 chip 状态而非移除 |
| 同图层显示 | 删 mode='device'/'building_marker' 互斥, 加 showDevicesLayer/showBuildingMarkersLayer 双 checkbox 控显隐 |
| 取消标定 UX | 只清 indoor_pos 不清 floor_id, 设备保留在本楼层切 untagged |
| 真值过滤 | pending/calibrated 改用 indoor_pos 真值, 不依赖 calibration_status 派生 (修 outdoor 设备掉链子) |
| 单/双击区分 | 250ms timer 区分: 单击 → 居中+highlight pulse / 双击 → tap-drag (绑 window pointermove + click 释放) |
| 列表 location_desc | 加 .pending-loc-desc 11px muted 显示 "📍 描述" |
| pane 加宽 | 280→320 防 "标识物" 换行, tab 加 nowrap |

#### 模块 3: 室外标定 (DeviceMapView.vue outdoor)

| 抓手 | 实现 |
|---|---|
| Tab 改名 | "室外 GPS" → "室外标定" (含标题 + tab) |
| Tab 顺序 | 楼层标定 → 室外标定 → 设备视角 |
| 楼层图层叠加 | 复用 MapManagement DOM overlay+clipPath: layerTransform.sw/ne 算屏幕 px + cropPolygon 转 clip-path 黄色虚线轮廓 |
| 缩小 overlay 错位 | zoom < 12 时返空数组隐藏 overlay, 防极端缩放屏幕坐标飘移 |
| DOM marker 替高德 | 删高德原生 Marker (click 跳 DeviceLocateDialog 旧路径), 改 DOM div + lngLatToContainer 算坐标, 监听 zoom/move 重算 |
| 状态机镜像 device | outdoorEditingId/Following/InfoCard/CtxMenu refs + click→infoCard / contextmenu→菜单 [编辑位置/锁定/修改位置描述/取消标定] / pointerdown→follow |
| fitView 默认全貌 | 用 cachedAreas.boundaryPolygon 顶点 + outdoorDevices.pos 算 AMap.Bounds, setBounds 加 [40,40,40,40] padding |
| 拖拽落地 | tap-drag 模式: dblclick 启动, ghost 跟随 + 落点禁区检测 + 弹 confirm card → PUT pos+location_mode=outdoor |
| 禁区检测 | cropPolygon 像素 → 比例 → GPS lerp (sw/ne) → ray-casting 点在多边形内, ghost 红边 + drop 拒绝 |
| outdoor 标识物 | list 双 Tab (设备 + 标识物模板池) + 地图 DOM bm marker 紫边渲染 + 拖拽到地图 → POST building-markers location_mode=outdoor + bm marker 状态机 |
| 图层显隐 | 加 outdoor-toolbar 含 设备/标识物 双 checkbox + 聚合 toggle |
| 聚合简版 | shouldClusterOutdoor (zoom < 16) 时聚合气泡居中显示总数 + 点击 zoom+2 |
| 单/双击拉通 | outdoor list item: 单击 → 已标定 setCenter+zoom 18 + outdoor highlight pulse / 双击 → tap-drag |
| confirm 边界校正 | outdoorConfirmCardStyle computed 镜像 FloorCalibrationView, 超右/下边缘翻转锚点 + 不足夹紧 margin |
| bm infoCard 字段 | onOutdoorBmMarkerClick spread m 时派生 type='建筑标识物' + pos=outdoor_pos + location_desc=notes |
| 列表样式拉通 | 加 .outdoor-list .bm-group-header / .bm-chev / .bm-group-dot 等 CSS, 与 FloorCalibrationView 视觉一致 |
| 布局还原 | outdoor-mode flex column (toolbar 顶部) + outdoor-content flex row (aside left + map right), 修上下堆叠 bug |

---

### 颗粒度纠偏沉淀 (本期累计 13 次踩坑)

1. **patch script sys.exit 前必 write back** (踩 6 次, 浪费 3 轮交付)
2. **CRLF/LF EOL 检测必加** — Devices.vue CRLF, FloorCalib LF, 写 EOL helper
3. **bytes literal 不支持中文** — 用 `.encode('utf-8')` 替 `b"""..."""`
4. **triple-quote 与 vue `}"` 边界冲突** — escape `\"` (踩 2 次)
5. **helper 错插类** — `find first def to_dict(` 命中 ProductType 而非 Device, 必先定位 `class Device`
6. **容器 baked image, backend 必 docker cp** — 不只 frontend dist, deploy 流程缺顶层设计
7. **跨组件 scoped CSS 复用断** — class 名相同样式无效, 必每组件加同样 CSS 或全局抽
8. **抄逻辑必抄 API 解包** — `(cr && cr.items) || []` 不能省 `.items`
9. **加新元素覆盖容器 CSS 前必看原 CSS** — 盲改 `.outdoor-mode flex-direction:column` 把左右分屏改上下堆叠

### Sprint 2.3-2.5 真闭环

- **数据层**: devices.location_mode + building_markers.location_mode 互斥, 一处真值
- **后端 API**: POST/PUT 互斥清反向字段, GET ?mode 过滤, 数据迁移自洽
- **室内 UX**: 三 Tab + 同图层 + 双 checkbox + 标定不消失 + 单/双击拉通
- **室外 UX**: DOM marker + 状态机 + fitView + 楼层叠加 + 禁区 + 标识物 + 显隐 + 聚合 + 布局对齐室内
- **共同抓手**: location_desc 字段拉通 + 单/双击交互拉通 + 列表样式拉通

防 compact 后丢上下文, 全部归档.

---

## 2026-05-05 4c00053 Sprint 2.3 — 设备白名单 4 项拉通 (operator/oplog/编辑/字段)

**抓手**: 用户测设备白名单转回管理后台界面, 4 项痛点 1 commit 一锅端: ① 操作记录显示账户ID `user:1` 不友好+刷新看到一堆"重复"老记录; ② 设备详情区域/楼层信息常显 "—" 即便地图标定过; ③ 设备编辑打开时产品型号字段被静默清空; ④ 设备地图"备注"和设备管理"位置描述"是不同字段, 用户不理解.

### 真因速览 (4 个 issue 都是冰山, 都跨 2-3 层)

#### I1 — 操作人员显示账户ID + 刷新"重复"

- 真因 A: 后端 `_current_user_label()` 写死 `f'user:{uid}'`, 写日志时不查 User 表
- 真因 B: 同设备短时间多次 PUT 都 INSERT 一条 op_log (eg. 10 分钟内同"2#定位天线" 5 条 update)
- 修法: A 改查 `User.realname || account`; B 后端 SELECT 时 30s 窗口相邻去重 + `collapsed_count` 字段返给前端

#### I2 — 设备详情区域/楼层显示空 (3 层冰山)

- 真因 A (写入侧): FloorCalibrationView 标定 PUT 只传 `floor_id` 不传 `area_id`, DB 历史 area_id 留空
- 真因 B (读取侧): DeviceDetailDrawer `floorName` computed 短路 `if (!area_id || !floor_id) return ''`, 即便 floor_id 有值, 没 area_id 也不显
- 真因 C (后端兜底缺): `Device.to_dict()` 直接返 raw `area_id`, 没 floor 反推
- 修法 (3 处都改才闭环):
  1. 写入侧 FloorCalibrationView 3 处 PUT 加 `area_id: getAreaIdByFloorId(floor.value.id)`
  2. 读取侧 floorName/areaName 解短路 + floor → area 反推
  3. 后端 Device.to_dict() 加 `_eff_area_id()` helper, area_id 空时查 Floor 反推
  4. DB 一次性 backfill: `UPDATE devices SET area_id=f.area_id FROM floors f WHERE devices.floor_id=f.id AND devices.area_id IS NULL`. 实测回填 3 行 (10844/10845/测试转正)

#### I3 — 编辑打开产品型号被清空 (race condition)

- 真因: DeviceDrawer init 时 `form.value = { type: d.type, product_type_id: d.product_type_id, ... }` 整体替换触发 watch type, watch 内 `form.value.product_type_id = ''` (filtered.length !== 1) 把刚赋的清掉
- UI 现象: NfSelect `:disabled="!!editing"` 看着 disabled 但底下 product_type_id 已空, PUT 必丢字段
- 修法: watch 加 `if (props.editing) return` 门控, 编辑模式下 product_type_id 已从 device 取, 不再重置

**教训沉淀**: Vue watch 组合 reactive 整体替换时, 所有依赖字段都会触发. 编辑模式不能把 watch 当"用户操作触发"用 — 必须区分初始化 vs 用户交互.

#### I4 — 设备字段 remark vs location_desc 拉通

- 现状: 两个字段并存. `device.location` (API location_desc, varchar 200) 用于"位置描述"; `device.remark` (varchar 255) 用于地图标定备注. 用户不理解为何同一设备两份位置文本
- 用户拍板: 全部"备注"改"位置描述", 共用 `location_desc` 一个字段
- 改造范围 (端到端 6 处):
  1. FloorCalibrationView marker 下气泡 `m.remark` → `m.location_desc`
  2. infoCard `device.notes` → `device.location_desc` (顺手修一个潜在 bug, notes 字段后端不返回, 永远为空)
  3. confirm card label "备注" → "位置描述", v-model `confirm.remark` → `confirm.location_desc`
  4. 右键菜单 [修改备注] → [修改位置描述] (设备 + 标识物 都改文案, 字段层面 device 改 location_desc, bm 仍用 notes 字段)
  5. saveConfirm payload `remark` → `location_desc`, 乐观更新 create + update 两分支同步
  6. onCtxDeviceEditRemark prompt + PUT 字段 + showToast 文案
- DB 一次性迁移: `UPDATE devices SET location = remark WHERE remark 有值 AND location 空 AND deleted_at IS NULL`

### 验证证据

| 抓手 | 取证 |
|---|---|
| operator 改名 | `User.query.get(1).realname='管理员'`, helper 返 `'管理员'` (新 PUT 触发后才生效, 历史 op_log 保留 user:1) |
| 30s 去重 | 后端 SELECT 后 Python 端 dedup, 同 device+action+result 折叠 |
| Device.to_dict | id 10845: `area_id=8 floor_id=18 location_desc='2#定位天线'` (反推 + 迁移双重生效) |
| DB migration 启动日志 | `[migrate] Sprint 2.3: device.area_id backfill + location<-remark done (area_id rows: 3)` |
| host=container md5 | DeviceMapView-CiyB5Qda.js: 02483dbe... 一致 |

### 部署链路

`make build-fe` → `docker cp dist/.` (frontend) + `docker cp app/__init__.py + routes/devices.py + models/device.py` (backend, 容器 baked image 必须 cp 不能依赖 bind mount) → `docker restart`. 启动日志确认 Sprint 2.3 migration 执行成功 (3 行 area_id 回填).

### 颗粒度纠偏沉淀 (本期 2 次)

1. **patch script 中插 helper 找 'def to_dict(' 第 1 处** — 命中 ProductType 而非 Device, helper 错插. 修法: 必须先定位 `class Device(db.Model):` 再找该范围内 to_dict
2. **容器 baked image, backend 改了不 cp 不生效** — 第一次 restart 没看到 Sprint 2.3 migrate log, 一查发现容器内 `/app/app/__init__.py` 还是老版本. memory 里 deploy_verify 一直强调 "host=container md5 双验" 但只针对 frontend dist, **backend 也得 docker cp**. 顶层设计应该把 deploy 流程做成 makefile target, 一条命令同步前+后端 + restart, 不靠人工记忆.

### 文件变动 (1 commit, 6 文件, +142/-30)

| 文件 | 改动 |
|---|---|
| app/__init__.py | +20 (Sprint 2.3 启动迁移块) |
| app/models/device.py | +13 (`_eff_area_id` helper + to_dict 反推) |
| app/routes/devices.py | +44 (operator User 表查询 / 30s 去重 SQL+Python / PUT floor→area 反推) |
| frontend/src/components/DeviceDetailDrawer.vue | +18 (floorName/areaName 解短路 + 反推) |
| frontend/src/components/DeviceDrawer.vue | +1 (watch editing 门控) |
| frontend/src/views/FloorCalibrationView.vue | +52/-40 (6 处 remark→location_desc + 文案 + 3 处 area_id PUT + getAreaIdByFloorId helper) |

### 下一步候选

- frontend 设备列表 (Devices.vue) 还是显示 `remark` 字段? grep 一遍是否需要切到 location_desc — **TODO 用户驱动**
- op log 加 `collapsed_count` 字段, 前端如何展示 (eg. "× 3次") — 现版本前端不知道这个字段, 显示和单条无差别. **TODO 待用户反馈是否需要前端可视化**
- DB.devices.remark 列保留作历史, 不再写入. 若长期不用可考虑迁数据 + drop 列 (Sprint 后期重构再处理)

---

## 2026-05-04 Sprint 2.2 — 楼层标定页 UX 拉通 (8 commits, FloorCalibrationView 1767→2104)

**抓手**: 用户在 IconManagerDrawer polish (commit 0f3a5ad) 之后转向楼层标定页. 用户痛点 3 大类: ① 控件风格不统一 ② 标识物 UX 与设备割裂 ③ 备注/取消标定/编辑能力缺失. 一周累计 8 commits 把 FloorCalibrationView.vue 从 1767 行扩到 ~2104 行 (+337), 设备 + 标识物两类 marker UX 完全拉通.

### 顶层分层 + Commit 链 (倒序)

```
4b2898d  feat: 设备右键菜单加 [修改备注] (与标识物拉通)
e256802  feat: 设备拖入也加 名称+备注 编辑 + marker 下显备注
de99641  fix:  bm-note zoom 间距变大 — top 锚点 inverse-scale 真因
bbd1573  fix:  bm-note 备注气泡 inverse-scale (视觉大小恒定)
78a4714  fix:  4 项 UX 修 — label 不换行 / bm 拖 ghost / 备注显示+修改 / bm 左键 info
49b2a1c  fix:  取消标定 401 — 详细 error toast + 延迟 redirect
c11b2e0  fix:  NfSelect 不 emit change → 楼层切换不触发 (一行 watch 修复)
422a2e0  feat: 楼层标定页 3 项 UX 拉通 — 主体 5 phase 一锅 (+167 行)
```

### 真因 + 修法 速览

#### Commit 422a2e0 (主体 5 phase)
- P1 楼层 `<select>` → NfSelect (拍平 area×floor 二维)
- P2 设备 marker 右键加 [取消标定] → PUT floor_id:null indoorPos:null
- P3 标识物模板池 grid → list (保留子类折叠)
- P4 bm-marker 镜像 device 状态机 (editingBmId/bmFollowing + 7 handlers: onBmClick / PointerDown / EditFollowMove / CtxBmEdit / Lock / Rename / Cancel)
- P5 NfConfirm + NfToast 替 native confirm/alert

#### Commit c11b2e0 (NfSelect 不 emit change)
**真因**: NfSelect.vue line 36 `defineEmits(['update:modelValue'])` — 不 emit `change`. 我用 `@change="onFloorChange"` 永不触发, 导致 floor.value 始终 null, 所有 `v-if="floor && floor.scale"` 模板项 (mode toggle / 聚合 / 复位 / 画布) 全隐藏. 用户报"楼层选了但什么都没了". 修法: 删 @change, 加 watch(selectedFloorId) → onFloorChange.

**教训**: Vue 通用组件 emit 名称不与原生 HTML 元素等价. 替 native `<select>` 时务必查 emit 列表, **v-model + watch 替 @change 才是通用方案**.

#### Commit 49b2a1c (401 + UX)
真因: api wrapper 401 立刻 `window.location.href='/login'` 打断用户操作. 修法: catch 显示 `[HTTP X] message` + delayed redirect (2.5s). 同 onCtxBmCancel 改 api.delete 走 wrapper 自动加 token.

#### Commit 78a4714 (4 项 UX)
1. `.tb-label` 加 `white-space:nowrap + flex-shrink:0`
2. drag-ghost `v-if` 改 `drag.device || drag.asset`, 内部按 kind 分支
3. building_markers.notes 字段已存, marker 下加 `<div class="bm-note" :style="bmNoteStyle">`, 菜单 [改名] → [修改备注]
4. onBmClick 不在 editing 时弹 infoCard (适配 device 卡模板 + 加 _bm 字段)

#### Commit bbd1573 + de99641 (.bm-note 视觉恒定 — 两阶段真因)

**阶段 1 (bbd1573)**: 视觉大小. stage transform scale 让内部元素视觉随 zoom 等比放大. 修法: `bmNoteStyle` 加 `transform: scale(1/view.scale)` 抵消, 视觉恒定.

**阶段 2 (de99641)**: **锚点位置**. 视觉恒定后用户报间距随 zoom 变大. 几何深挖:
- `.bm-marker` layout 38×38 stage → 视觉 38×scale 拉伸
- `.bm-inner` inverse-scale 后视觉仅 38px **居中**
- `.bm-note top:100%` 锚到 layout 底部 (38×scale visual)
- 但 inner 视觉底部仅在 (19×scale + 19) visual
- 差 = 19 × (scale − 1) visual, zoom 4× 时差 57 visual

修法: `top: ${19 + 23 * inv}px` (19 marker layout 中心 + 23×inv = inner 半高 19 + gap 4 visual). 数学验证 zoom 1×/2×/4× 都 4 visual px gap 恒定.

**owner 意识沉淀**: stage 内 layout vs visual 分离是 inverse-scale 模式核心隐患. **绝不能用 `top: 100%` / `left: 50%` 等百分比** (layout 比例随 zoom 拉伸). 锚点必须 `:style` 公式计算, 含 inverse-scale 项.

#### Commit e256802 + 4b2898d (设备 UX 拉通)
- 设备 confirm card 加 [名称] + [备注] 输入 (与标识物 confirm 一致)
- saveConfirm device 分支 PUT 加 name + remark (newName 与原值不同时才传)
- device marker 模板加 `<div class="marker-note" :style="bmNoteStyle">` 复用 inverse-scale
- 设备右键菜单加 [📝 修改备注] (与标识物菜单完全拉通)

字段映射: device.remark (LEGACY String 255) ←→ building_marker.notes (Text), 不同表不同字段, UI 显示用相同模板.

### 设备 vs 标识物 UX 对照表 (拉通后)

| 操作 | 设备 | 标识物 |
|---|---|---|
| 拖入画布 | confirm card 含 位置/楼层/名称/备注 | confirm card 含 位置/类型/名称/备注 |
| 视觉显示 | marker + remark 气泡下方 | marker + notes 气泡下方 |
| 左键 marker | 弹 infoCard (含 备注) | 弹 infoCard (含 备注) |
| 右键 [编辑位置] | editingId+follow 状态机 | editingBmId+bmFollowing 状态机 |
| 右键 [锁定位置] | PUT /api/devices indoorPos | PUT /api/building-markers indoor_pos_x/y |
| 右键 [修改备注] | PUT /api/devices remark | PUT /api/building-markers notes |
| 右键 [取消标定] | PUT 清 floor_id+indoorPos (回 pending) | DELETE building_marker (从画布消失) |

### 部署 hash 链路 (host=container 全验)

| Commit | DeviceMapView md5 | 关键 verify |
|---|---|---|
| 422a2e0 | e3959ff5 | bm-group-header 模板化 |
| c11b2e0 | 191bcd15 | watch 修复楼层切换 |
| 49b2a1c | 5510737f | 401 详细 error |
| 78a4714 | 6714832b | floor-select-wrap + bm-note |
| bbd1573 | d7e32d31 | bm-note inverse-scale |
| de99641 | b90c8b4e | top 锚点 inverse 公式 |
| e256802 | 8a6db39e | marker-note + bm-note CSS |
| 4b2898d | f247648b | 修改备注 字符串 |

每 commit `make build-fe` + `docker cp dist/.` + `restart` + curl host=container md5 双验.

### 颗粒度纠偏教训沉淀 (本期 4 次)

1. **NfSelect emit 不是 change** — 替 native control 必查 emit 列表, v-model + watch 才通用
2. **api wrapper 401 不应立即 redirect** — toast-then-redirect (2.5s) 让用户看清错误信息
3. **stage 内元素必 inverse-scale 双补偿** — visual size + anchor position 都要补; 百分比锚点会被 stage layout 拉伸
4. **patch script 中间步骤 sys.exit 前必 write back** — 否则部分成功 = 全部丢 (本期 2 次踩坑)

### Sprint 2.2 真闭环

- 设备 + 标识物 UX 完全拉通 (拖入/编辑/锁定/备注/取消 5 大操作)
- 楼层下拉用 NfSelect 与项目风格一致
- 备注气泡 inverse-scale 视觉 + 锚点双恒定 (zoom 任意级别正常)
- alert/confirm 全部 NfConfirm/NfToast 替换
- 错误反馈带 HTTP status code, debug 闭环

下一步候选:
- BLE 锚点 (Sprint 2 删除的 C/D phase 用户后续可能要回归)
- bm 改名 (现仅 prompt) UX 升级
- 备注气泡多行支持

防 compact 后丢上下文, 全部归档.

---

## 2026-05-04 Sprint 2 修正版 — 彻底删除 [蓝牙节点] + [已标定全览] (-3 commits)

**抓手**: 用户拍板下线两个 Phase, 不只关 tab, 全清代码 + 入口 + CSS + 文件 + 历史. 顶层逻辑: 这两 Phase 在用户业务上属于 over-engineering, Sprint 2 最终交付收窄到 A+B (DeviceLocateDialog 抽组件 + outdoor GPS).

### Commit 链 (3 commits)

```
99b2fdd  Revert "feat(sprint2-D): 已标定全览模式 + FloorOverviewPanel 抽组件"
         -430 行 (含删 FloorOverviewPanel.vue 145 行文件)

f412450  Revert "feat(sprint2-C): BLE 锚点双视图"
         -210 行 (DMV + FCV 两处复原)

0faa83c  feat(sprint2-cleanup): 彻底删除 [蓝牙节点] 和 [已标定全览] 模块
         -20 行 残留 (Sprint 2 之前就在的占位 tab + placeholder div + modeLabel + CSS)
```

### 残留清理 (revert 不能覆盖的部分)

revert 仅撤销 commit 中的改动. 但 [蓝牙节点] / [已标定全览] tab 按钮在 Sprint 2 之前就埋了占位 (line 51-52 of original), revert 后还在. 必须二刀手动清:

- Tab 按钮: `<button mode='beacon'>蓝牙节点</button>` + `<button mode='overview'>已标定全览</button>` 全删
- v-else placeholder div (引用 "Phase C/D 中实现" 已过时)
- modeLabel computed 的 `beacon: '蓝牙节点'` + `overview: '已标定全览'` key
- `.placeholder-content` CSS (无 v-else 调用即孤儿)

### Sprint 2 最终态 (修正)

```
Phase A   抽 DeviceLocateDialog 真组件 (T13 留的债 ✓)         commit 26f7c5f
Phase B   outdoor GPS 模式真落地 (Amap + 双面板 + dialog 复用)   commit 4469954
─────────────────────────────────────────
Phase C   BLE 锚点双视图                                       (已下线)
Phase D   已标定全览                                           (已下线)
```

3 tab (楼层标定 / 设备视角 / 室外 GPS), 从原 5 tab 缩到 3.

### 文件清单 (Sprint 2 最终)

| 文件 | 改动 | 备注 |
|---|---|---|
| frontend/src/components/DeviceLocateDialog.vue | 新增 742 行 | Phase A 抽出, outdoor marker click 复用 |
| frontend/src/views/Devices.vue | 2131 → 1413 (-718) | Phase A 死代码切除 |
| frontend/src/views/DeviceMapView.vue | 450 → 683 (+233) | Phase B outdoor + cleanup 后净增 |
| frontend/src/views/FloorCalibrationView.vue | 1767 (无变化) | Sprint 1 终态 |
| frontend/src/components/FloorOverviewPanel.vue | (已删) | Phase D revert 删除 |

净增 ~257 行 (vs 之前的 ~866), Devices.vue 减肥 33% 不变.

### 部署 hash

- DeviceMapView-C2BAvp6p.js  md5 `2356fdc38e2264d10461d3e64f83937b`  host=container ✓
- index-BX6s1nhX.js          md5 `f87056525f2b0ef1c2c840471eb36ce2`  host=container ✓

Bundle grep `beacon|overview|蓝牙节点|已标定全览|FloorOverviewPanel|ble-anchor|placeholder-content` = **0 命中**.

### 颗粒度: revert + 二刀清残留

**真因**: revert 是 atomic 但只覆盖原 commit 的 diff, Sprint 2 之前埋下的占位代码 (tab 按钮等) 不在 revert 范围. 不二刀清就会留 ghost 入口 (用户点了什么也不显示).

**修法**: revert + 全文 grep 残留关键词 + 二刀 patch + 0 命中验证.

### owner 意识

用户说"彻底删除", 意思是连 tab 入口都不要看到, 不是改 mode router. 颗粒度对齐: 全删才叫闭环.

下一步: 上一 entry "Sprint 2 真闭环 4 commits" (63015db) 历史不准确, 但不 amend 既往 commit (按 git safety rule). 本 entry 作为修正记录, 阅读时倒序看到本 entry 即知最新状态.

---

## 2026-05-04 Sprint 2 真闭环 — outdoor GPS / BLE 锚点 / 全览 三模式 + DeviceLocateDialog 真抽组件 (4 commits)

**抓手**: 承接 Sprint 1 16/16 + Issue 3 (commit 08f863a). DeviceMapView 已埋 4 mode 占位 (`device` / `outdoor` / `beacon` / `overview`), 仅 device 模式落地. T13 hotfix 留下"600 行 LocationModal 抽组件"的债. Sprint 2 4 task 一锅闭环, 4 commits 4 文件改动 (新增 2 + 修改 2).

### 顶层分层 + Commit 链

```
Phase A  抽 DeviceLocateDialog 真组件 (T13 留的债, 顶层基础)
  26f7c5f  feat(t13/sprint2-A): Devices.vue -718 行
                        发现真因: 600 行 inline modal 是死代码 (无调用点)
                        新建 DeviceLocateDialog.vue 742 (props/emit/expose 包装)
                        Devices.vue 2131 → 1413 (-33%)

Phase B  outdoor GPS 模式真落地
  4469954  feat(sprint2-B): DeviceMapView +253 行
                        镜像 MapView.vue 原生 AMap.Map + Marker + Polygon
                        左 list + 右 Amap 双面板, marker click 复用 DeviceLocateDialog
                        watch(mode) lifecycle: 切走 destroy 防内存泄漏

Phase C  BLE 锚点双视图
  3b1d42d  feat(sprint2-C): DeviceMapView +155 + FloorCalibrationView +47
                        视图 1: DeviceMapView mode='beacon' 列表 (天线/信标 chip)
                        视图 2: FloorCalibrationView showBeacons toggle
                                (蓝色脉冲 marker overlay, 不影响标定操作)
                        BLE filter: product_type_id IN (113, 121) 客户端过滤
                                   (capability ble_locator, 后端未返字段)

Phase D  已标定全览 + FloorOverviewPanel 抽组件
  690bba3  feat(sprint2-D): + FloorOverviewPanel.vue 145 + DeviceMapView +242
                        FloorOverviewPanel: 轻量只读 (静态 fit, 无 zoom/pan/drag)
                                            米→px 公式镜像 markerImagePxStyle
                        DeviceMapView overview: 4 stats 卡 + 楼层选择器 +
                                                FloorOverviewPanel 渲染 +
                                                <details> 折叠的户外 Amap section
```

### 三处复用 (DeviceLocateDialog 单一事实源)

```
DeviceLocateDialog.open(d)     ← Phase B outdoor marker click
                                ← Phase C beacon list [编辑位置] 按钮
                                ← Phase D overview marker click
```

### Phase A 真因修法

**真因**: 600 行 inline LocationModal 在 Devices.vue (line 423-468 模板 + 965-1469 state/handler + 1885-2046 CSS) — **是死代码**. grep 整 frontend/ 确认 `openLocationModal` 无任何调用点. T11/T12 之后 [位置] 按钮调 `openLocationDialog` (readonly DeviceLocationDialog), inline modal 入口被绕过.

**修法**: 抽组件不仅是减肥, 更是激活该能力作为 Phase B/D 的复用基础. 新建 `DeviceLocateDialog.vue` (742 行) 接收 `cachedAreas` prop, expose `open(device)/close()` API, emit `saved(deviceId)`. Devices.vue 三块 patch 切除:
- 模板 41 行 (`<!-- Fullscreen Location Modal --> ... </Teleport>`)
- 脚本 515 行 (`DEVICE LOCATION MODAL` section: state + 12 handlers)
- CSS 161 行 (`.location-* + .loc-* + @keyframes pin-pulse`)
- 顺手清 2 unused imports (Crosshair / metersPointToImgPct)

命名规避: 现有 `DeviceLocationDialog.vue` (262 行只读) 不动, 新组件叫 `DeviceLocateDialog.vue` (Locate 动词 vs Location 名词).

### Phase B 真因修法

**Issue**: DeviceMapView outdoor mode 占位, 需要落地 GPS 编辑能力.

**真因发现**: 数据底盘已贯通 — `device.position_lng/lat (double precision)` 已存在, `to_dict()` 输出 `pos: [lng,lat]`, POST/PUT 接 `data['pos']`. Sprint 2 不需要 DB schema 改动, 纯前端 UI 工作.

**修法**: 镜像 `MapView.vue` 原生 AMap 用法 (`window.AMap.Map / Marker / Polygon`), 不引依赖. 双面板布局: 左侧设备列表 (IconAssetThumb + GPS 坐标 + status badge) + 右侧 Amap. marker icon 优先 device.icon_asset.url, fallback 默认蓝色圆点. 区域边界 polygon (轻量 fillOpacity 0.05). watch(mode) lifecycle 管理 — 进 outdoor init, 离 outdoor destroy 防内存泄漏.

### Phase C 真因修法

**Issue**: BLE 锚点 (天线 / 信标) 是已知位置的信号源, 需要可视化以辅助室内定位算法.

**修法**:
- 双视图设计 (按用户拍板"双视图推荐"):
  - 视图 1 (DeviceMapView mode='beacon') — 列表全览, 4 stats 卡 + 类型 chip + [编辑位置]
  - 视图 2 (FloorCalibrationView toggle) — 标定页可叠加显示锚点作参考, 不影响主流程
- BLE 识别: 客户端过滤 `product_type_id IN (113, 121)` (capability `ble_locator`, 但后端 `/api/devices/positionable` 未返 capabilities 字段, 改后端可作 Sprint 3 优化)
- 视觉差异化: 蓝色脉冲 marker (`@keyframes ble-pulse-ring` 0.6→1.8 缩放 + 透明度 0.85→0)

### Phase D 真因修法

**Issue**: 跨楼层全览模式 — 需要快速浏览所有 calibrated 设备分布, 包括跨楼层和室外.

**修法**:
- FloorOverviewPanel 抽组件 (~145 行 轻量) — 不带 zoom/pan/drag 状态机, 仅 props 驱动 fit + 渲染
- 米→px 公式镜像 `FloorCalibrationView.markerImagePxStyle` (`indoor_pos_x * floor.scale`)
- inverse-scale inner element (34x34 视觉恒定, 无论 fitScale)
- 数据聚合: 并发拉 indoor + outdoor + both 三 status, both 同时算入两边 (Set 去重)
- UX: 4 stats + 楼层选择器 (按 floor 设备数下钻) + FloorOverviewPanel + `<details>` 折叠 Amap
- watch(ovOutdoorOpen): 折叠态时 destroy 户外 map, 节省资源

### Sprint 2 累计变化

| 文件 | 改动 |
|---|---|
| frontend/src/components/DeviceLocateDialog.vue | 新增 742 行 |
| frontend/src/components/FloorOverviewPanel.vue | 新增 145 行 |
| frontend/src/views/Devices.vue | 2131 → 1413 (-718) |
| frontend/src/views/DeviceMapView.vue | 450 → 1100 (+650) |
| frontend/src/views/FloorCalibrationView.vue | 1767 → 1814 (+47) |

净增 ~866 行, Devices.vue 减肥 33%, 模块化提升 (DeviceLocateDialog 三处复用, FloorOverviewPanel 一处用但留下复用空间).

### 部署 hash 链路对照表 (host=container 全验)

| Phase | DeviceMapView | index | 验证 |
|---|---|---|---|
| A | (旧 D06bSZqI) | (旧 CbjLbynp) | 0 hits 残留 |
| B | CVKxe1fK md5 7bc91ca6 | YoK-6y0d md5 e35923cc | locateDlg/outdoor-mode ✓ |
| C | CsvRzlvJ md5 5a02d2be | Uuw-gxCD md5 6f13bd4d | beacon-mode/ble-anchor-marker ✓ |
| D | B_Pn8ICO md5 e494244d | Ai7_f795 md5 286671d5 | overview-mode/FloorOverviewPanel ✓ |

每 phase 一刀 commit, host=container 全验, build pass + curl md5 对比, 无任何 dist 不一致情况.

### 派单决策 (delegation_policy.md)

全程 **Opus 主线**:
- Phase A: 移代码 + 改契约 (props/emit/expose), 易踩 race
- Phase B: Amap lifecycle + 跨 ref 协调
- Phase C: 双视图 + 跨文件 + CSS 动画
- Phase D: 抽新组件 + 跨数据聚合 + lifecycle

T6 教训后老页面增量 + 跨数据源 + 状态机扩展 — 一律 Opus 主线, 不派 Sonnet.

### 颗粒度纠偏 (Sprint 2 期间踩过的坑)

1. **Python f-string 不能含 backslash**: `f'{x.count(b"\\n")}'` 报 SyntaxError, 改先取 `n = x.count(NL)` 再 f-string. (沉淀至 patch_script_protocol)
2. **CRLF 文件 patch 用 LF anchor 失败**: Devices.vue 是 CRLF (FCV/DMV 是 LF). 用 `EOL = b'\r\n' if b'\r\n' in src[:200] else b'\n'` 自动检测.
3. **anchor 字符串 ASCII 错失中文 anchor**: T12 注释 `<!-- T12: 建筑标识物 markers -->` (中文) 我写成 `building_marker markers` (英文), F4 patch skip了, 第二刀小 patch 修正.
4. **死代码识别需全 frontend grep**: 第一直觉 600 行 LocationModal 是活代码, grep `openLocationModal` 才发现是死代码 (Sprint 1 T11 之后被绕过). 教训: 抽组件前先 grep 所有调用点确认.

### Sprint 2 真闭环 — 4/4 + 三处复用 ✓

```
Sprint 2 状态:
  Phase A   抽 DeviceLocateDialog 真组件 (T13 留的债 ✓)
  Phase B   outdoor GPS 模式真落地 (Amap + 双面板)
  Phase C   BLE 锚点双视图 (DeviceMapView mode + FloorCalibrationView toggle)
  Phase D   已标定全览 + FloorOverviewPanel 抽组件
```

**存量痛点全清**:
- DeviceMapView 空占位 0 处 ✅ (5 mode 全真渲染)
- DeviceLocateDialog 单一事实源 ✅ (三处复用, 新增/编辑位置统一)
- 跨楼层全览能力 ✅ (Phase D)
- BLE 锚点可视化 ✅ (Phase C 双视图)

下一步 Sprint 3 候选: BLE 锚点信号范围圆圈 (按 tx_power_dbm + path_loss_n 估算) / BLE 设备特殊字段 (UUID/Major/Minor/MAC/TxPower) DB schema + UI / 后端 /api/devices/positionable 加 capabilities 字段返回.

防 compact 后丢上下文, 全部归档.

---

## 2026-05-04 Sprint 1 真闭环 — T6+T5+T12+T13 一锅 5 commits + Issue 3 ✅

**抓手**: 承接 5 月 3 日 Layer A/B/C 三层闭环后, Sprint 1 余下 4 个 task (T5/T6/T12/T13) 拉通对齐 + Issue 3 验收. 颗粒度: 5 commits 5 文件, 不一锅大改, 每刀独立闭环 build pass + curl md5 + Playwright 实测打靶.

### 顶层分层 + Commit 链

```
T6  Excel 三接口 Sprint 1 字段增量
  8e69970  feat(t6):     export+template+import 加 area_id/floor_id/sn/location/indoor_pos_x_y
                         (3 刀 patch 不替业务, 保留 capability 校验/alias 探测/op_log)

T5  设备 modal area+floor+sn+location 补齐 + 编辑回显反推
  f98df4b  feat(t5):     DeviceDrawer 加位置归属 sect (area+floor+sn+location)
                         capability 解耦 (任何类型可绑楼层) + 删旧 onSetLocation
  07e29b9  fix(t5):      编辑回显历史数据 area_id 空 + floor_id 有值 → 反推 area_id
                         (DB 实测 4 条历史脏数据 ID 10845/10844/10842/10839)

T12 楼层标定页 — 建筑标识物模式切换 + 模板池 + 双层 markers
  99edd71  feat(t12):    18 anchor patch 单文件 +426 -9
                         模式 radio + IconResource 同源数据 + bm-marker 双层 + ctx 分流

T13 doCalibrate 跳 T11 标定页 + 高亮设备 (Sprint 1 收口)
  f9c9777  feat(t13):    DeviceMapView.doCalibrate 替 alert → 跳 floor + props 联动
  ad6a0e6  fix(t13):     race + highlight 时序两连击 (Playwright t 序列实测取证)

存量 Issue
  Issue 3 ✅ DB 实测: product_type 113(MA12)→icon_asset 2 / 121(iBeacon-01)→icon_asset 1
                  + UI 渲染验证 (Playwright 截图 📶/📡 已显示)
```

### Layer T6 真因 + 修法 (8e69970)

**Issue T6**: Excel 导入/导出/模板下载 三接口缺 Sprint 1 关键字段 (area_id, floor_id, indoor_pos_x/y, sn, location)

**真因**: 之前派给 Sonnet 第一次落地把现有业务**整段替换**, 丢了 multi-sheet 模板 / capability 校验 / alias dedup / soft-delete restore / parent_alias / op_log. 用户拍板"全部回滚, 不再派 Sonnet". Opus 主线接刀.

**修法**: 3 刀增量 patch, 每刀独立 anchor (不大段重写):
- 刀 1: `_BASE_COLS` 末尾 +6 可选列 (sn / area_id / floor_id / indoor_pos_x / indoor_pos_y / location)
- 刀 2: `device_export()` +3 filter (area_id/floor_id/search) + 12 字段输出 (8→20 列)
- 刀 3: `device_import()` 解析 6 新字段 + soft-delete restore 路径条件覆盖 (`if v is not None`) 不覆写

**验证**: docker cp + restart, host=container md5 fb9f5c3..., curl 三接口实测落库 (sn=SN-T6-001, x=3.14, y=2.71, location='T6 测试位置'), capability 校验保留 ("BLE 信标 UUID 必填"测试通过).

### Layer T5 真因 + 修法 (f98df4b + 07e29b9)

**Issue T5 主体**: DeviceDrawer 缺 area_id (无 state/UI), 缺 sn (T6 已加 Excel 但 modal 缺), floor_id/indoor_pos_x_y form state 有但**模板没渲染** (死代码), 转正提示"转正后到详情抽屉设位置"流程断裂.

**修法 1 (f98df4b, 5 改点)**:
- props +areas / state +area_id+sn / watch 回填同步
- 新增"位置归属" sect (area + floor + 位置描述 + SN + 室内坐标提示)
- 删旧"设备位置"占位行 + onSetLocation 函数 + 不用的 MapPin import
- payload +area_id+sn, **floor_id capability 解耦** (任何类型可绑楼层, 不再限 fixed_position)
- CSS 替 .loc-link-btn/.loc-promote-hint → .loc-coord-hint, **回填**误删的 .pt-info-* 4 项

**Issue T5 BugFix (07e29b9, 用户复测命中)**:
- 现象: "编辑中没有标定位置设备的位置信息回显"
- DB 实测: 4 条设备 area_id=NULL 但 floor_id=18, floor 18 自带 area_id=8
- 真因链路: filteredFloors area_id 空时 return [] → NfSelect 找不到 floor option → 楼层框看着空白
- 修法: editing 回显时反推 `_effArea = floor.area_id when !d.area_id && d.floor_id`
- 副作用: 用户保存时 payload 带新 area_id, 顺手补脏数据 (无需 DB UPDATE 脚本)

**验证**: f98df4b hash Devices-BWHINeVH md5 f29dfc8f.., 07e29b9 hash Devices-mx-_dGWY md5 2217c586..

### Layer T12 真因 + 修法 (99edd71)

**Issue T12**: 楼层标定页仅支持设备模式, 无法标记楼梯/电梯/出口/消防设施等参考物.

**底盘红利**: 后端表 building_markers + 路由 4 端点 + 8 个 IconAsset (4 子类) **全部就绪**. T12 = 纯前端, 18 anchor patch 单文件 +426 -9.

**顶层逻辑** (用户提问驱动): "图标是否以资源管理中配置的保持一致" — 是, 单一事实源.
- 模板池数据 = `GET /api/icon-categories` + `GET /api/icon-assets` (与 IconAssetPicker.vue 同源)
- 子类名/颜色不前端 hardcode, 来自 IconCategory 表过滤
- 用户在 [图标资源管理] 页加 building_marker 类资源 → 标定页模板池实时反映

**修法**: 18 个独立 anchor 替换/插入 (state/computed/handlers/template/CSS 5 块):
- state +mode/iconCategories/iconAssets/buildingMarkers/collapsedGroups
- computed +templateGroups (镜像 IconAssetPicker.filteredGroups) +bmImagePxStyle/bmInnerStyle
- 7 个 handler: loadIconResources / loadBuildingMarkers / onAssetPointerDown / toggleGroup / onBmContextMenu / onBmEdit / onBmDelete
- drag.kind/asset 字段扩展 (兼容旧 device 分支)
- toolbar +模式 radio / aside 双模式条件渲染 / canvas +bm-marker 双层 / ctx +bm 分流 / confirm +bm 确认卡

**复盘**: Python `b"中文"` 字面量 SyntaxError (T5 已踩同坑没固化). 修法: 全部 `str + .encode('utf-8')` helper, **`b"..."` 仅 ASCII**. 后续 patch 一律此模式.

**验证**: hash DeviceMapView-CLHAY4XH md5 dceffc24.., bundle 含 building_marker / bm-template / 模式 / 建筑标识物 / /api/building-markers 五字符串.

### Layer T13 真因 + 修法 (f9c9777 + ad6a0e6)

**Issue T13 主体**: DeviceMapView.doCalibrate 仍是 alert 占位.

**修法 1 (f9c9777)**: 不重抽 600 行 LocationModal (留 Sprint 2). 顺势用 T11 主战场 — doCalibrate 跳楼层标定页 + props 传 targetFloorId/highlightDeviceId, FloorCalibrationView watch + CSS @keyframes highlight-pulse-anim 红色脉冲 1.2s × 2.

**Issue T13 BugFix (ad6a0e6, 用户 Playwright 复测命中两条 bug)**:

复测现象: "设备视角点 [标定] → 不再 alert + 设备已分配楼层自动选 + 红色脉冲 — 以上两条没看到实现"

Playwright 实测打靶证据 (3 轮取证):
1. **hash 链路 OK**: index → DeviceMapView 新版, bundle 含期望字符串
2. **race 实测**: 切设备视角 → 点标定 → mode 切到 floor + selectedFloorId 设到 'Default1' ✓ 但 blockTitle="请先选择楼层", floor.value=null ❌
3. **highlight 时序实测** (race fix 后): markerCount t=200ms=0 / t=600ms+=4 ✓ 但 highlightCount=0 持续 3s ❌

**双真因**:
- #1 race: `watch(props.targetFloorId, immediate:true)` 在 onMounted loadAreas() 之前跑, areas=[] → onFloorChange() 找不到 floor 对象 → floor.value 留 null
- #2 时序: `watch(props.highlightDeviceId)` 缺 immediate:true + 即使 watch 跑了, marker 还没渲染 → class 无法挂上

**合并修法**: highlight 折进 applyTargetFloor 流, 在 onFloorChange 之后再 trigger:
```js
async function applyTargetFloor() {
  if (!fid || areas.value.length === 0) return
  if (selectedFloorId.value === fid && floor.value && floor.value.id === fid) {
    triggerHighlight(did); return
  }
  selectedFloorId.value = fid
  await onFloorChange()
  triggerHighlight(did)  // floor + marker 都加载完才触发
}
watch(() => props.targetFloorId, applyTargetFloor, { immediate: true })
watch(() => props.highlightDeviceId, applyTargetFloor)
watch(() => areas.value.length, applyTargetFloor)
```

**Playwright 闭环验证 (t 序列硬证据)**:
| t (ms) | markerCount | highlightCount | title              |
|--------|-------------|----------------|--------------------|
| 300    | 0           | 0              | loading            |
| 800    | 4           | 1 ✓            | 1#定位天线 (87.19m, 70.96m) |
| 1500   | 4           | 1              | 持续动画           |
| 2200   | 4           | 1              | 持续动画           |
| 3500   | 4           | 0              | 2.4s 后自动清 ✓    |

**验证**: hash DeviceMapView-B4XjgFIM md5 42c37088.., 截图 t13_highlight_2dingweitianxian.png 存档.

### Issue 3 验收 ✅ (DB + UI 双证据)

**DB 实测**:
```sql
SELECT pt.id, pt.product_type, pt.name, pt.model, pt.icon_asset_id, ia.name AS icon_name
FROM product_types pt LEFT JOIN icon_assets ia ON ia.id = pt.icon_asset_id
WHERE pt.id IN (113, 121);
-- 113 | 天线 | 智能室内蓝牙全向吸顶天线 | MA12       | 2 | 蓝牙天线
-- 121 | 信标 | 蓝牙定位信标             | iBeacon-01 | 1 | iBeacon 信标
```

**UI 渲染验证** (Playwright 截图证据):
- 设备视角表 `1/2/3#定位天线` → 📶 (icon_asset_id=2 蓝牙天线 ✅)
- 设备视角表 `1/2/3#蓝牙信标` → 📡 (icon_asset_id=1 iBeacon 信标 ✅)
- 同步映射到 T11 标定页 marker 渲染 (走同一 IconAsset 链路)

### 派单决策 (全程 Opus 主线, 不派 Sonnet)

按 `delegation_policy.md` 严格执行 — T6 派 Sonnet 替业务被回滚后, 写入血泪教训:
- **老接口/老组件扩字段一律 Opus 主线**, 不派 Sonnet
- T5/T12/T13 三个 task 都涉及多文件 / 多状态 / 多 watch 联动, 复杂度中高
- T13 hotfix 涉及 race + 时序双修, 必须 Opus 拉通

### 部署 hash 链路 (host = container 全链路一致)

| commit  | 文件                   | hash                  | host md5      | container md5 |
|---------|------------------------|-----------------------|---------------|---------------|
| 8e69970 | app/routes/devices.py  | (后端)                | fb9f5c36..    | fb9f5c36..    |
| f98df4b | DeviceDrawer.vue       | Devices-BWHINeVH      | f29dfc8f..    | f29dfc8f..    |
| 07e29b9 | DeviceDrawer.vue       | Devices-mx-_dGWY      | 2217c586..    | 2217c586..    |
| 99edd71 | FloorCalibrationView   | DeviceMapView-CLHAY4XH| dceffc24..    | dceffc24..    |
| f9c9777 | DM + FCV               | DeviceMapView-BCMGff5s| c2848fd4..    | c2848fd4..    |
| ad6a0e6 | FloorCalibrationView   | DeviceMapView-B4XjgFIM| 42c37088..    | 42c37088..    |

### 复盘清单 (本期颗粒度纠偏 4 次)

1. **T5 第 1 次** — build redeclaration: 原文件已有 floorOptions, 新加重定义. **教训**: patch 前全名 grep, 不只看模板用法.
2. **T5 第 2 次** — CSS regex `.*?` + DOTALL 误吞 .pt-info-* 4 项 (产品规格面板模板还在用). **教训**: 改 CSS 必须 grep 模板确认 class 是否还在用 (`feedback_ui_class_with_css.md` 反面).
3. **T12** — Python `b"中文"` 字面量 SyntaxError. **教训**: T5 patch 时已踩同坑, T12 重写脚本骨架 — 全部 `str + .encode('utf-8')` helper, `b"..."` 仅 ASCII. **后续 patch 一律此模式**.
4. **T13** — race + highlight 时序双坑. **教训**: 顶层逻辑应该把"用户期望 X" 拆到时序级 (areas 加载是异步 + marker 渲染是 await 之后), 不能停在"watch 加 immediate". 用 Playwright t 序列实测取证, 不再凭推理修.

### Sprint 1 真闭环 — 16/16 + Issue 3 ✅

```
T1-T11   数据底盘 + 后端 + T11 楼层标定主战场 (Layer A/B/C)
T5      设备 modal Sprint 1 字段补齐 + 反推 BugFix
T6      Excel 三接口 Sprint 1 字段增量
T12     建筑标识物模式 + 模板池 + 双层 markers
T13     doCalibrate 跳 T11 + 高亮 + race/时序 hotfix
T14     设备视角兜底
T15     DeviceMapStats 统计卡

Issue 3  product_type 113/121 icon_asset_id 已绑 ✅
```

**存量痛点全清**:
- alert 占位 0 处 ✅ (T13 收口)
- 死代码 0 处 ✅ (T5 显式渲染)
- 数据底盘单一事实源 ✅ (T12 IconResource 同源)
- icon_asset 关联 100% (核心 product_type) ✅ (Issue 3)

防 compact 后丢上下文, 全部归档. 下一步 Sprint 2 启动: 室外 GPS / 蓝牙节点 / 已标定全览 三模式 + DeviceLocateDialog 真抽组件 (T13 留的债).

---

## 2026-05-03 Layer A/B/C 三层闭环 — 设备地图 7 大需求一锅交付 (10 commits)

**抓手**: 用户列出 7 大需求 (#1-7), 跨数据底盘 + T11 UX + 增量功能 三个层次. 顶层设计颗粒度: 分 3 Layer 拉通对齐, 不一锅端. owner 意识: 改完发现底层数据不对会返工, 数据底盘必须先扎实.

### 顶层分层 + Commit 链

```
Layer A 数据底盘 (Issue 1, 3, 4)
  f8cefa5  fix(icon-manager): 产品下拉去 50 截断 + 按 product_type 分组折叠 (#4)
  17de90e  feat(area):        后端 areas.scale + cascade endpoint (#1 后端)
  e69c2de  feat(area):        前端 CreateAreaDrawer 比例尺 UI (#1 前端 v1, 后撤)
  268b2b2  fix(floor-wizard): 基准楼层 scale 自动 cascade 到 area + 全楼层 (#1 根治)
  176cefc  refactor(area):    revert CreateAreaDrawer 多余 UI (隐式 cascade 唯一)
  + SQL 兜底: areas[8].scale=12.101 + floors[19/20].scale=12.101

Layer B T11 UX 闭环 (Issue 2, 5, 7)
  cc8f7a6  feat(t11):  Layer B 三合一 — marker 38x38 + clip-path + 右键菜单 (CSS skip bug)
  f4eadac  fix(t11):   marker hit 区与 inverse-scale 解耦 (但 CSS 还缺没用)
  04002b9  fix(t11):   补 Layer B-3 CSS 真因 — 信息卡/菜单/编辑态完整入 dist
  a67b4ed  feat(t11):  marker 编辑模型重做 v1 — follow 状态机
  5894305  feat(t11):  marker 编辑三态机 v2 — 锁定/编辑·静/编辑·跟随 + 双向 toggle

Layer C 增量功能 (Issue 6)
  6a216b9  feat(t11):  Layer C 设备聚合显示 — 视口 px/m 阈值 + 米格 grid + 点击展开
```

### Layer A — 数据底盘

#### Issue 4 产品库下拉不全 (commit f8cefa5)
**真因**: `IconManagerDrawer.vue:566` `filteredProductTypes` 默认 `.slice(0, 50)`. 产品库 85 条, MA12 (id=113) + iBeacon-01 (id=121) 排在 50 之后 → 不搜索看不到.

**修法**: 删 slice + 加 `groupedProductTypes` computed (按 product_type 分组) + `expandedGroups` Set + toggleGroup. 默认折叠列表, 点开看内, 搜索时全展开. 85 条无性能问题, 不上虚拟列表.

#### Issue 1 floor.scale 同步 bug (commits 17de90e + 268b2b2 + revert 176cefc)
**真因 1**: floors.scale 完全 per-floor, 后端无 area/project 级 cascade. 19/20 创建时未填 scale = NULL → T11 标定时被 ⚠ 拦截.

**真因 2 (颗粒度漏点)**: 用户实际入口是 FloorBatchWizard Step 2 拉标尺线, 不是 CreateAreaDrawer 区域抽屉. `persistBasisData()` 只 PUT 基准楼层 (Default1) scale, 不下发同区域其它楼层. 这是 owner 意识缺位的体现.

**修法**:
- 后端 (17de90e): areas 表 + scale FLOAT, migration ALTER TABLE 启动幂等. PUT /api/areas/{id} 接 scale + sync_to_floors=true cascade. POST /api/areas/{id}/sync-scale batch endpoint.
- 前端根治 (268b2b2): FloorBatchWizard.persistBasisData() 写完基准楼层后, 自动 PUT /api/areas/{aid} {scale, sync_to_floors:true}. 用户感知"配置一次, 全区生效".
- UI revert (176cefc): 用户对齐"不要在区域新建/编辑显式展示比例尺 UI", 走隐式 cascade 唯一抓手. 撤 CreateAreaDrawer 区域抽屉的 scale + 复选框 (e69c2de 的前端部分).
- 历史数据 SQL: UPDATE areas SET scale=12.101 WHERE id=8; UPDATE floors SET scale=12.101 WHERE area_id=8 AND scale IS NULL. floors[18/19/20] 全部齐 12.101.

#### Issue 3 默认图标 (用户 UI 操作收尾)
**真因**: `product_types[113].icon_asset_id = NULL` (MA12), `product_types[121].icon_asset_id = NULL` (iBeacon-01). icon_assets 资源现成 (id=1 iBeacon 信标, id=2 蓝牙天线). 单纯没关联.

**修法**: 用户在 IconResource 管理界面 (issue 4 修复后能看到 MA12/iBeacon-01) 手动关联. 后端 to_dict 自动 join 出 icon_asset, T11 marker 渲染 IconAssetThumb 自然换正式图标.

### Layer B — T11 UX 闭环

#### Issue 5 marker 38x38 不缩放 + Issue 2 clip-path
**真因**: marker 用 imagePx 直接定位, 父级 stage transform scale(s) 把 marker 也缩放. 楼层图未套 crop_polygon, 用户在裁切区外标定时 MapManagement 看不见.

**修法 (cc8f7a6 → f4eadac)**:
- v1 cc8f7a6: outer transform `translate(-50%,-50%) scale(1/s)` — 但 hit 区跟着 scale 飘, 用户点击位置和实际 hit target 错位
- v2 f4eadac: 双层结构. .marker (hit 区, layout 38×38, position:absolute, translate(-50%,-50%) 静态) + .marker-inner (pointer-events:none, transform: scale(1/view.scale) 抵消 stage). hit 区严格 = visual.

#### Issue 7 右键菜单 + 左键单击信息卡
**修法 v1 (cc8f7a6)**: editingId state, 右键菜单两选项 (编辑位置 + 锁定位置 灰).

**修法 v2 (a67b4ed)**: 用户对齐"单选项切换" — editing 中只显示锁定, 否则只显示编辑. mousemove follow 进入编辑后 marker 实时跟随.

**修法 v3 三态机 (5894305)**: 用户细化"双向 toggle". 三态:
```
锁定 (editingId=null) → 右键 ✏️编辑位置 → 编辑·静止 (following=false)
编辑·静止 → 左键 marker → 编辑·跟随 (following=true)
编辑·跟随 → 左键任何位置 → 编辑·静止 (固定)
编辑·跟随 → 右键 marker → ★立刻 following=false → 菜单 🔒锁定位置
菜单 🔒锁定位置 → PUT 入库 → 锁定
```

★ 关键: 右键时立刻关 follow, 防 mousemove 漂移用户已选点 (用户隐藏需求, owner 主动还原物理感)

视觉:
- 静止: 蓝虚线 outline 2px + cursor:pointer
- 跟随: 蓝实线 outline 3px + cursor:move

#### Layer B-3 CSS 真因 (commit 04002b9)
**真因**: 上一刀 patch script 用 `'.marker-info-card' not in s` 判重, 但 template/JS 中作 string literal 已含此名字 → 误中 → CSS append 被 skip → CSS 完全没进 dist → v-if 触发 div 渲染但**没 position:fixed**, 走 static block 被 Teleport mount 到 body 末尾 → 推大 body 高度 → 页面右侧出垂直滚动条 + 弹窗看不见.

**症状链**: 滚动条 + 弹窗看不见 = CSS-缺失典型特征. 我前一刀盯 hit 区盲打没看 dist CSS, 颗粒度严重不到位.

**修法**: 改 patch 检查为 `'.marker-info-card {' in s` 严格 selector. 重新追加 CSS 70 行. 验证 dist `marker-info-card[data-v-...]{position:fixed;z-index:10000;...}` 完整入库.

### Layer C — 增量功能

#### Issue 6 设备聚合显示 (commit 6a216b9)
**底层逻辑**:
- 视口 px/m = floor.scale × view.scale (1 米实物在屏幕上多少像素)
- 阈值默认 10 px/m (即 100px=10m), 用户可调
- 聚合距离默认 30m, 用户可调
- shouldCluster = clusterEnabled && currentPxPerM < clusterMinPxPerM

**算法**: 米格 grid Map (cell=30m), cell 内 ≥2 marker → cluster bubble (蓝实色 + count + 白边), 单点走原 marker.

**点击展开**: view.scale = clusterMinPxPerM × 1.5 / floor.scale → 视口放大到阈值 1.5 倍. 平移让 cluster 中心对齐画布中心. 一键解聚合.

**UI**:
- toolbar: [聚合显示] 复选框 + 阈值 input (px/m / radius m) + 当前 px/m 实时显示 + 状态徽章 [聚合中/展开]
- cluster-bubble: 双层结构复用 Layer B 经验, hit 区 44×44 + inner inverse-scale 视觉

### 派单复盘 (delegation_policy.md)

| Layer | 涉及 | 派单决策 |
|-------|------|---------|
| A | schema + cascade + 双重 UI 入口 + UX 文案对齐 | 主线 Opus 全程 |
| B | 状态机 (3 态) + 双层结构 + transform 数学 + UX 一致性 | 主线 Opus 全程 |
| C | 阈值算法 + grid 聚合 + 双层结构 + view.scale 反算 | 主线 Opus 全程 |

T 这一波涉及多次顶层设计颗粒度纠偏 (Issue 1 入口错位, Layer B-3 CSS 漏 patch, 编辑模型 v1→v2→v3 三态), 不派 Sonnet, 全程 Opus 主线.

### 验证清单

| Layer | 验证 | 状态 |
|-------|------|------|
| A 1 | 进 T11 选 Default2/Default3 不再 ⚠ 拦截 | ✓ DB 已 12.101 |
| A 3 | IconResource 关联 MA12/iBeacon-01 → T11 显示正式图标 | ⏳ 用户操作 |
| A 4 | IconResource 编辑 device 类 icon → 看分组折叠列表 | ✓ |
| B 5 | T11 marker 38×38 不随 stage 缩放 | ✓ |
| B 2 | T11 stage-img 套 crop_polygon clip-path | ✓ |
| B 7 | marker 左键信息卡 / 右键三态机 / follow toggle | ✓ |
| C 6 | 工具栏聚合开关 + 阈值 + cluster bubble + 点击展开 | ✓ |

### 部署 hash 链路

```
f8cefa5  → IconManagerDrawer dist hash 变 (具体 hash skip)
17de90e  → 后端 docker cp app + restart 触发 ALTER TABLE
268b2b2  → FloorBatchWizard build, MapManagement-B5qvz19l.js
176cefc  → revert build, MapManagement-CNWXL5tl.js
cc8f7a6  → Layer B build, DeviceMapView-DTlH7s5V.js
f4eadac  → hit fix build, DeviceMapView-DThmGtro.js (md5 c3e83b496eab26a)
04002b9  → CSS fix build, DeviceMapView-C1DkYKSu.css (md5 b7ed657081661d4)
a67b4ed  → follow v1 build, DeviceMapView-CBqVPhCz.js (md5 c153fb0d9708d19)
5894305  → 三态机 build, DeviceMapView-C_iW7qG4.js (md5 56d5e7915e7f99f)
6a216b9  → 聚合 build, DeviceMapView-BNuIY56c.js (md5 62161e277069df4f)
```

每刀 `make build-fe` (1.21-1.25s) + `docker cp dist .` 落库 + md5 host=container 校对.

### 复盘 owner 意识 (3 次重大颗粒度纠偏)

1. **Issue 1 入口错位**: 我盯 CreateAreaDrawer (区域抽屉), 漏 FloorBatchWizard (楼层向导). 用户实际入口在向导, 改完发现没生效. 教训: 改前必先 grep 所有相关入口拉通对齐, 不能盯单点.

2. **Layer B-3 CSS skip**: patch 用子串判重, 误中 string literal, CSS 全部漏. 教训: 部署后必看 dist 验证内容真的在, 不能假定 patch 成功.

3. **编辑模型三次迭代 v1→v2→v3**: 拖动 → follow → 三态机. 用户分次细化, 每次都有隐藏需求. 教训: UX 模型对齐时多问 (双向 toggle? 右键防漂?), 不能猜.

### 待续

- Issue 3 用户在 IconResource 关联 MA12 + iBeacon-01 → T11 显示正式图标 (单纯 UI 操作)
- Sprint 1 余下 task: T5 Devices 转正 modal / T6 Excel 三接口 / T12 建筑标识物模板池 / T13 抽 DeviceLocateDialog (12/16 → 16/16)
- T11 此期实质完成度: 模式 A 楼层标定 (拖拽 + 缩放/平移 + 双向编辑 + 聚合) 已收口, 后续看 Sprint 1 整体进度

---

## 2026-05-02 T11 模式 A 楼层标定 (拖拽) — Sprint 1 Phase 3-B 起手式 (12/16)

**抓手**: Phase 3-B 5 个 task (T5/T6/T11/T12/T13) 起手, 选最重的硬骨头 T11 — 设备拖拽标定的核心闭环. 4 切片实施, 3 commits 落地, ~750 行 Vue 主组件 + 122 行坐标工具.

### Commits 链路

```
a58a947  feat(device-map): T11 Phase A 楼层标定骨架 + scale=NULL 护栏
7470ff4  feat(device-map): T11 Phase B 拖拽标定闭环 + 上层 stats emit 同步
e5e08bd  feat(device-map): T11 Phase C 滚轮缩放/拖空白平移 + indoorPos 字段契约对齐
```

### Phase A 骨架 (a58a947)

- `frontend/src/utils/floor-coords.js` 新建 (122 行)
  T11 专用 CSS transform 工具: imagePxToContainer / containerToImagePx
  / screenToMeters / metersToContainer / fitTransform / zoomAtPoint
  米/像素/百分比换算复用 `coords.js` v1 契约不重写
- `frontend/src/views/FloorCalibrationView.vue` 新建 (487 行)
  ✓ 楼层选择 (项目 → 区域+楼层 联级 select)
  ✓ scale=NULL 楼层挡门 (中央卡 ⚠ + [前往楼层管理] 引导按钮 + 下拉 disabled)
  ✓ 楼层图加载 (Blob → URL.createObjectURL, PNG/SVG 同路径, unmount cleanup)
  ✓ 已标定 markers 静态渲染 (image px 直定位, transform 父级应用)
  ✓ 未标定设备列表 (左侧 280px pane, 含未分配楼层 + 当前楼层未标定)
  ✓ Footer 统计 (本楼层已/应/率)
  ✓ 初始 fit-to-container (大小图自适应)

### Phase B 拖拽 + PUT API (7470ff4, +292 行)

- 5 个 pointer event handlers:
  ```
  onPendingPointerDown(d, e)    pending → drag.mode='list-to-canvas'
  onMarkerPointerDown(m, e)     marker  → drag.mode='marker-move' (微调)
  onGlobalPointerMove(e)        ghost 跟手
  onGlobalPointerUp(e)          drop → 米坐标 + 弹确认卡 (create / update)
  saveConfirm() / cancelConfirm()
  ```
- 拖拽 ghost: Teleport to body, position:fixed, 跟手影子 (圆角胶囊 + 蓝边)
- 落点确认卡: Teleport to body, position:fixed, 落点屏幕坐标 + 16px 偏移
  (右/下边缘自动翻转)
- 落点边界检查: 米坐标 ∈ [0, image_width/scale] × [0, image_height/scale]
- PUT API: `indoorPos: [mx, my]` 数组 + floor_id (camelCase v1 契约)
- 本地乐观更新: create → pending -1, calibrated +1; update → calibrated[idx] 改坐标
- 失败 alert + 自动还原, confirmSaving 状态防双击
- 上层 stats 同步: `emit('calibrated')` → DeviceMapView.onCalibrated → loadStats + loadDevices

### Phase C 缩放/平移 + 字段契约对齐 (e5e08bd, +85 行)

- 滚轮缩放:
  ```js
  factor = e.deltaY < 0 ? 1.15 : (1 / 1.15)
  zoomAtPoint(view, pivotCx, pivotCy, factor, 0.1, 8.0)
  // 锚点公式: tx_new = pivotCx - (pivotCx - tx_old) × scaleFactor
  ```
- 拖空白画布平移:
  ```
  pointerdown on container (排除 marker / confirm-card)
    → drag.mode='pan', drag.panStart={clientX, clientY, viewTx, viewTy}
  pointermove → view.tx = panStart.viewTx + (e.clientX - panStart.clientX)
  ```
- cursor: grab / grabbing 状态切换
- touch-action: none (禁默认滚动)
- transform 限幅: scale [0.1, 8.0]

**字段契约 fix**: 后端 `device.to_dict()` 返回 `indoorPos: [x, y]` 数组 (v1 契约)
不暴露 indoor_pos_x/y 单独字段. 前端原 filter 用 `d.indoor_pos_x !== null` →
永远 null → calibrated.length=0. 修:
- filter 改用 `calibration_status` (in ['indoor', 'both'])
- markerImagePxStyle 用 `d.indoorPos[0]/[1]` 兼容老字段
- saveConfirm 乐观更新双写 indoorPos + indoor_pos_x/y
- 新增 `markerTitle()` helper

### 验证清单 (Playwright)

| 场景 | 期望 | 实测 |
|------|------|------|
| 默认进入 | 空状态卡 "请先选择楼层" | ✓ |
| 选 Default1 (scale=12.34) | 楼层图 fit + 11 设备列表 + PNG 徽章 | ✓ |
| 选 Default2 (scale=NULL) | ⚠ 拦截卡 + [前往楼层管理] 按钮 | ✓ |
| 拖 1#定位天线 到画布中心 | 弹确认卡 X=129.62m, Y=81.01m | ✓ |
| 点保存 | pending 11→10, marker 0→1 (left:832.7, top:1210.5) | ✓ |
| 拖该 marker 上移 80px | 弹更新卡 X=67.46m, Y=71.55m | ✓ |
| 点保存 | marker top 883.215, 顶部 stats 已标定 +1 | ✓ |
| 滚轮放大 (中心 pivot) | scale 0.244→0.281, tx 234→175.5 (公式校验) | ✓ |
| 滚轮缩小回原 | transform 完全对称还原 | ✓ |
| 拖右上空白 -100x +50y | tx -100, ty +50, scale 不变 | ✓ |
| 楼层重新加载 | calibrated.length=2 (DB 持久化), title 含坐标 | ✓ |

### Sprint 1 进度全景 (累计)

```
✅ Phase 1 (T0-T4 + T8) 6 task: 数据底盘 + 路由
✅ Phase 2 (T9 + T10) 2 task: UI 骨架 + 通用组件
✅ Phase 3-A (T7 + T15 + T14) 3 task: 后端端点 + 统计卡 + 兜底视图
✅ Phase 3-B-1 (T11) 1 task: 模式 A 楼层标定 (拖拽 + 缩放/平移)
─────────────────────────────────────────
完成: 12/16 = 75%

⏳ Phase 3-B 余下 4 task:
  T5  Devices.vue 新增/转正 modal +area/floor
  T6  Excel 导入/导出/模板 三接口
  T12 模式 A 建筑标识物切换 + 模板池
  T13 抽 DeviceLocateDialog (注: DeviceLocationDialog 已被占用为只读)
```

### 派单复盘 (delegation_policy.md)

- T11 全程 Opus 主线: 复杂状态机 (4 drag mode) + 跨函数共享变量 (transform / drag) +
  数学正确性 (透视变换 + 锚点缩放) + UX 一致性. 不派 Sonnet.

### 文件清单 (T11 增量)

- + `frontend/src/utils/floor-coords.js` (122)
- + `frontend/src/views/FloorCalibrationView.vue` (944)
- M `frontend/src/views/DeviceMapView.vue` (+8 onCalibrated handler + @calibrated listener + import)

### 部署 hash 链路

```
Phase A: index-jdiSl5WJ.js   (build 1.23s)
Phase B: index-DnuRJRKs.js   (build 1.22s)
Phase C: (含 indoorPos fix, 1.22s)
```

每切片 push 后均 `make build-fe` (1.22-1.24s 范围) + `docker cp dist/.` 落库.

---

## 2026-05-02 d121943 设备地图 Sprint 1 Phase 2+3 — UI 骨架 + 关联系统 + 8 轮迭代调优

**抓手**: Phase 1 数据底盘已就绪, 接续完成 UI 骨架 + 图标↔产品反向关联 + 设备视角兜底 + 顶部统计 + 大量产品/UX 修复迭代。Sprint 1 完成度从 6/16 推到 11/16 (~69%)。

### 完成 task 清单

| ID | 任务 | 派单 | 状态 |
|----|------|------|------|
| T9  | IconManagerDrawer 抽屉 (3 Tab + 上传 + 反向关联) | Sonnet+主线 | ✅ |
| T10 | IconAssetThumb 通用展示组件 (圆形 + 透明度) | Sonnet | ✅ |
| T7  | GET /api/devices/positionable + /stats 端点 | 主线 | ✅ |
| T15 | DeviceMapStats 统计卡接入真实数据 + 可点击 | Sonnet | ✅ |
| T14 | 模式 B 设备视角兜底 (5 筛选 + 分页) | Sonnet | ✅ |

### 8 轮 UX 迭代 (用户反馈驱动)

```
迭代 1: 抽屉加载失败 (cr.data.items)
  根因: api wrapper 是 fetch 风格, 不是 axios. cr 直接是 data
  修: r.items 替代 r.data.items, multipart 用 api.upload()
  附带: 抽屉样式对齐 ProductTypeDrawer 模板 (drawer-mask + design tokens)

迭代 2: 修改图标缺替换文件 + 使用情况惰性加载 + 文案歧义
  修 1: 编辑模式加 "替换文件 (可选)" + 调 PUT /replace-file
  修 2: Tab 3 进入自动 Promise.all 批量预加载 usage
  修 3: "产品/标识" 简称 → "产品类型 / 标识物实例" + 顶部 3 行说明

迭代 3: 反向关联 + 单选 (从产品库改图标侧, 一对一)
  根因: 用户反馈 "在产品库逐个勾图标 = 反人类"
  修: IconAsset 编辑表单加 "关联产品" 单选 popover
       后端 POST/PUT 接收 product_type_id (单值), 解绑+绑定
       新增 GET /api/icon-assets/{id}/product-types
       ProductTypeDrawer 去掉 IconAssetPicker, 改为只读展示
  原则: 一个图标只能关联一个产品类型 (UI 强制 + 后端解绑保证)

迭代 4: 分类字典 tag 内外不一致 + 使用情况冗余
  修 1: 列表 tag 拆为两维 — 大类 [设备/标识/系统] (3 色) + 锁图标 🔒
        删除歧义 "系统" 单 tag, 与编辑下拉 100% 对齐
  修 2: Tab 3 卡片删除产品类型行 (单选下永远 0/1 无意义)
        改为右上角蓝色 badge (仅 ≥1 时显示)

迭代 5: 形状圆角方形 → 圆形 + 透明度可配置
  修: IconAssetThumb borderRadius 6px → 50%
       IconAsset 加 bg_opacity 字段 (0-100, 默认 20)
       编辑表单加 range 滑块 + 实时圆形预览
       后端 _auto_migrate ALTER + POST/PUT 接收

迭代 6: 反向关联 vs 自动识别 (capabilities 替代 positionable)
  根因: 用户洞察 — capabilities 已含 fixed_position, 不需要再加字段
  修: 后端 /positionable + /stats 改用 capabilities 含 fixed_position 过滤
       ProductTypeDrawer 删除 positionable 勾选 + device_category 下拉
       + display_color 输入, 仅保留"关联图标 只读展示"
       device_category 自动从 icon_asset.category.sub_category 派生
  效果: 用户在产品库定义 capabilities 一次, 自动识别落图能力

迭代 7: 状态 select 空白 bug
  根因: __tagged__ 特殊值不在 options 中 → 触发空白渲染
  修: <option value="__tagged__">已标定 (任意)</option>

迭代 8: 列表显示 ID 而非 name
  根因: 后端没 JOIN Project/Floor/Area, 前端拿不到 name
  修: 后端 pre-load project_map / floor_map / area_map
       items 加 project_name / floor_name / area_name
       (area_name 从 floor.area_id 反查, 兼容 device.area_id 为空)
       前端列改名 "楼层" → "区域 · 楼层", 显示 "测试区域 · Default1"
       字段名修复: d.device_type → d.type || d.device_type
       楼层兜底: "室外 GPS" / "—"
       doCalibrate alert 改详细占位说明 (T13 真正实现)
```

### 数据库变更

**新增字段**:
- `icon_assets.bg_opacity INT DEFAULT 20` (背景透明度 0-100)

**累计 Phase 1+2 数据库改动**:
- 3 张新表: icon_categories / icon_assets / building_markers
- product_types 新增 4 列: positionable / device_category / icon_asset_id / display_color
- icon_assets 新增 1 列: bg_opacity

### API 端点 (Phase 2/3 新增 4 个)

```
GET  /api/devices/positionable                # 应落图设备列表
GET  /api/devices/positionable/stats          # 应/已/未/标定率统计
GET  /api/icon-assets/{id}/product-types      # 关联的产品类型
PUT  /api/icon-assets/{id}                    # +product_type_id 接收
```

### 前端组件清单 (累计 Sprint 1)

```
新建:
  frontend/src/components/IconAssetThumb.vue       通用图标展示 (圆形+透明度)
  frontend/src/components/IconManagerDrawer.vue    抽屉 (3 Tab + 关联产品)
  frontend/src/components/IconAssetPicker.vue      [v1.3 撤掉 UI, 文件保留以备复用]
  frontend/src/views/DeviceMapView.vue             主视图 (统计 + 5 Tab)

修改:
  frontend/src/components/ProductTypeDrawer.vue    去掉 4 字段, 只读图标展示
  frontend/src/router/index.js                     +/device-map
  frontend/src/layouts/MainLayout.vue              +菜单 (LocateFixed 图标)
```

### Sprint 1 进度全景

```
✅ Phase 1 (T0-T4 + T8) 6 task: 数据底盘 + 路由
✅ Phase 2 (T9 + T10) 2 task: UI 骨架 + 通用组件
✅ Phase 3-A (T7 + T15 + T14) 3 task: 后端端点 + 统计卡 + 兜底视图
─────────────────────────────────────────
完成: 11/16 = 68.75%

⏳ Phase 3-B (留下次会话):
  T5  Devices.vue 新增/转正 modal +area/floor
  T6  Excel 导入/导出/模板 三接口
  T11 模式 A 楼层标定 + 拖拽 ★ 重头戏
  T12 模式 A 建筑标识物切换 + 模板池
  T13 抽 DeviceLocateDialog (注: DeviceLocationDialog 已被占用为只读)
```

### 部署校验

每轮迭代均 `make build-fe (1.16-1.25s)` + `docker cp app/. + frontend/dist/.`,
最后部署 hash: `875b10b0825f3b90d4f16629081610e9`

### 派单复盘 (delegation_policy.md)

- Sonnet 200K Agents: 3 次 (后端基础设施 9 文件 / 抽屉 525 行 / T14+T15 426 行)
- 主线 Opus: 复杂跨组件改造 + _auto_migrate + 大量 patch 脚本

### 文件清单 (Phase 2+3 增量)

**后端** (5 改 + 4 新):
- M `app/models/device.py` (ProductType +relationship + to_dict)
- M `app/__init__.py` (_auto_migrate +bg_opacity ALTER)
- M `app/routes/devices.py` (POST/PUT +字段 + /positionable + /stats + name JOIN)
- M `app/routes/icon_assets.py` (POST/PUT 接收 product_type_id + bg_opacity + GET /product-types)
- M `app/models/icon_asset.py` (+bg_opacity 字段)

**前端** (3 改 + 4 新):
- M `frontend/src/components/ProductTypeDrawer.vue` (移除 4 字段输入, 改只读图标)
- M `frontend/src/views/DeviceMapView.vue` (统计卡 + 模式 B + name 显示)
- + 新组件: IconAssetThumb, IconManagerDrawer, IconAssetPicker (deprecated)

### 顶层逻辑闭环

```
用户在产品库定义 capabilities (一次)
   ↓ 含 'fixed_position' 自动识别
   ↓
设备地图 顶部统计 + 设备视角列表自动汇集
   ↓
管理员在 IconManagerDrawer 上传 PNG 图标 → 关联到产品类型
   ↓
设备地图 marker 自动渲染对应图标 (Sprint 1 Phase 3-B 拖拽时生效)
```

---

## 2026-05-02 设备地图 Sprint 1 Phase 1 — 数据底盘 (IconCategory/IconAsset/BuildingMarker + ProductType 字段)

**抓手**: 设备地图与定位规则模块顶层设计 (v1.3) GO 信号收到, 启动 Sprint 1 第一阶段 — 后端数据底盘搭建。本阶段完成 16 task 中的 6 个 (T0-T4 + T8), 前端只做路由/菜单/占位 view, 复杂 UI 留下一阶段。

### 完成 task 清单

| ID | 任务 | 派单 | 状态 |
|----|------|------|------|
| T0 | IconCategory 模型 + 11 条预置子类种子 | Sonnet+主线协作 | ✅ |
| T1 | IconAsset 模型 + 文件上传 API | Sonnet | ✅ |
| T2 | 默认 IconAsset 种子 (20 条 emoji 占位) | 主线 | ✅ |
| T3 | BuildingMarker 模型 + CRUD API | Sonnet | ✅ |
| T4 | ProductType 字段补全 (positionable/icon_asset_id/device_category/display_color) | 主线 | ✅ |
| T8 | 路由 + 菜单 + DeviceMapView 占位 | 主线 | ✅ |

### 三层引用模型 (v1.3 顶层设计)

```
IconCategory (字典, 用户可增减子类)
     ▲ FK: category_id
IconAsset (PNG/SVG, 用户可上传)
     ▲ FK              ▲ FK
ProductType        BuildingMarker
(产品库)            (大门/楼梯直挂图标, 不需 ProductType)
```

### 数据库变更

**3 张新表**:
- `icon_categories` (id/category/sub_category/name/icon_color/sort_order/is_system/is_active/...)
- `icon_assets` (id/name/category_id FK/file_path/file_url/file_format/file_size/display_color/w/h/...)
- `building_markers` (id/floor_id FK/icon_asset_id FK/name/indoor_pos_x/y/rotation_deg/direction/capacity/...)

**product_types 新增 4 列**:
- `positionable BOOLEAN DEFAULT FALSE NOT NULL`
- `device_category VARCHAR(32)`
- `icon_asset_id INTEGER REFERENCES icon_assets(id) ON DELETE SET NULL`
- `display_color VARCHAR(7)`

### 预置种子数据 (启动时 _auto_migrate 自动写入)

**11 条 IconCategory** (系统预置):
- 设备类 6: bluetooth_node / rf_communication / signal_amplifier / video_surveillance / access_control / patrol
- 建筑标识物类 4: vertical_traffic / exit_evacuation / fire_safety / service_facility
- 系统类 1: misc

**20 条 IconAsset** (emoji 占位, file_url='emoji:📡' 形式, 后期可换 PNG):
- iBeacon 信标/蓝牙天线/BLE Gateway (📡📶🛜)
- 信道机/合路器/分路器 (📻🔀🔁)
- 直放站 (📶)
- 摄像头/NVR (📷📹)
- 闸机/读卡器 (🚧💳)
- 巡检节点 (🔍)
- 楼梯/电梯/扶梯 (🪜🛗⬆)
- 大门/安全出口/紧急出口 (🚪🚪🚨)
- 消防楼梯 (🔥)
- 卫生间 (🚻)

### API 端点 (16 个新)

**IconCategory** (5):
- GET /api/icon-categories?category=device|building_marker
- POST /api/icon-categories (用户新增子类)
- PUT /api/icon-categories/{id}
- DELETE /api/icon-categories/{id} (系统预置禁删)
- GET /api/icon-categories/{id}/usage

**IconAsset** (6):
- GET /api/icon-assets?category=...&category_id=...
- POST /api/icon-assets (multipart 上传, ≤200KB, png/svg/jpg)
- PUT /api/icon-assets/{id}
- PUT /api/icon-assets/{id}/replace-file
- DELETE /api/icon-assets/{id}
- GET /api/icon-assets/{id}/usage (查 ProductType + BuildingMarker 引用数)

**BuildingMarker** (4):
- GET /api/floors/{id}/building-markers
- POST /api/building-markers
- PUT /api/building-markers/{id}
- DELETE /api/building-markers/{id}

### 前端

- `frontend/src/views/DeviceMapView.vue` 占位 view (Tab 切换 + 抽屉占位 + API 探测按钮)
- `frontend/src/router/index.js` 加 `/device-map` 路由
- `frontend/src/layouts/MainLayout.vue` 加菜单 "设备地图" (LocateFixed 图标), 紧邻 "设备管理", 在 "系统构建" 分组下

### 派单复盘 (按 delegation_policy.md)

- ✅ Sonnet 200K Agent 一次性完成 9 文件 (3 model + 3 route + 1 utils + 2 init.py)
- ✅ 主线 Opus 处理 ProductType 字段补全 + _auto_migrate (跨已有逻辑) + 前端
- 派单率: Sonnet 9 file / Opus 4 file = 2.25:1

### 踩坑记录

1. **app.logger.info NameError**: 在 _auto_migrate() 内 `app` 不在作用域, 改用 `print()` 风格 (与现有迁移块一致)
2. **api 导入路径**: DeviceMapView 初版用 `'../utils/api.js'` 错, 项目实际是 `'../api'` 命名导出 `import { api } from '../api'`
3. **prod 模式镜像 baked-in**: docker cp app/ 必做, 否则改源代码不生效
4. **顺序问题**: ProductType 模型已声明新列后, 老的 freq/power backfill SELECT 会带上新列报错。现状: 这些 backfill 走 try/except 跳过, 不阻断启动。下次启动后列已 ALTER, 自动恢复。

### 部署校验

- `make build-fe` (1.16s) ✅
- `docker cp app/. netflex-app:/app/app/` ✅
- `docker cp frontend/dist/. netflex-app:/app/frontend/dist/` ✅
- 宿主机 dist md5 = 容器内 dist md5 = `119dbffb22d0ccd86e077afa336adc75` ✅
- API curl: `/api/icon-categories?category=device` 返回 6 条 ✅
- DB 验证: 3 张新表存在 ✅, product_types 4 新列存在 ✅, 11+20 种子写入 ✅

### Sprint 1 剩余 Task (Phase 2/3, 下一阶段)

- T5 Devices.vue 新增/转正 modal +area/floor 字段
- T6 import/export/template 三接口 + Excel
- T7 GET /api/devices/positionable + stats
- T9 IconManagerDrawer 抽屉 UI (3 Tab + 上传表单)
- T10 IconAssetThumb 通用展示组件
- T11 模式 A 楼层标定 (设备模式 + 拖拽)
- T12 模式 A 建筑标识物切换 + 模板池
- T13 抽 DeviceLocationDialog + Devices.vue 替换
- T14 模式 B 设备视角兜底
- T15 DeviceMapStats 统计卡

### 文件清单

**后端**:
- `app/models/icon_category.py` (新建)
- `app/models/icon_asset.py` (新建)
- `app/models/building_marker.py` (新建)
- `app/models/__init__.py` (+3 import + __all__)
- `app/models/device.py` (ProductType +4 字段 + to_dict)
- `app/utils/icon_storage.py` (新建, 文件上传工具)
- `app/routes/icon_categories.py` (新建, 5 端点)
- `app/routes/icon_assets.py` (新建, 6 端点)
- `app/routes/building_markers.py` (新建, 4 端点)
- `app/routes/__init__.py` (+3 register_blueprint)
- `app/__init__.py` (_auto_migrate 加 Sprint 1 块: 3 表创建 + 4 列 ALTER + 11+20 种子)

**前端**:
- `frontend/src/views/DeviceMapView.vue` (新建占位)
- `frontend/src/router/index.js` (+1 路由)
- `frontend/src/layouts/MainLayout.vue` (+菜单项 + LocateFixed 导入)

**文档**:
- `docs/BLE定位技术底层说明.md` (本地, 已 v1.3 完成)
- `docs/设备地图模块方案.md` (本地, 已 v1.3 完成)
- `docs/定位规则模块方案.md` (本地, 已 v1.3 完成)

---

## 2026-05-01 eaf87aa v4 表格规范双态架构终态 (v4.0+v4.1+v4.2+v4.3)

**抓手**: v4.2 上线后用户反馈设备管理两表"操作列内容/表头没有左对齐, 列宽太宽"。审计确认 `.dev-tbl .col-ops { width: 15%; text-align: right }` 是元凶, 列宽 234px 单纯放 4 个文字按钮浪费空间, 且 `text-align: right` 让表头/单元格都右对齐, 与全表 left-align 风格不一致。

### 双表统一修法

```css
/* 之前 */
.dev-tbl .col-ops { width: 15%; text-align: right; }

/* 现在 */
.dev-tbl .col-ops { width: 11%; }     /* text-align 继承默认 left */
```

### 释放出的 4% 重新分配 (各表均维持 100%)

**白名单 12 列**:
- 设备别名 12 → 14 (内容信息密度高的列加宽)
- 能力 16 → 17 (chip 容器空间)
- 状态 6 → 7 (badge 适度加宽)

**陌生访问 9 列**:
- 来源 23 → 25 (edge-gateway · channel_machine 类长字串)
- 设备 IP 14 (微调)
- 处理状态 10 → 11 (badge 适度加宽)

### Playwright 实测验证

| 表 | 操作列宽改前 | 改后 | 对齐 |
|---|---|---|---|
| 白名单 | 234px (右) | **172px (左)** | ✅ "详情 编辑 位置 删除" 4 按钮左对齐 |
| 陌生访问 | 234px (右) | **172px (左)** | ✅ "转正 忽略 详情" 3 按钮左对齐 |

`text-align` computed 验证:
- `ops_th_align: "left"` ✓
- `ops_th_w: 172` (vs 之前 234, 缩 62px) ✓
- table_w: 1561 = 容器, 无横向滚动条 ✓

### 部署校验

`make build-fe` (1.17s) → `docker cp frontend/dist/. netflex-app:/app/frontend/dist/` → curl md5 vs disk md5 ✅ HASH MATCH。

### 文件清单

- `frontend/src/views/Devices.vue` (col-ops 删 text-align:right + 11%, 12/9 列 % 重分到 100)

---

## 2026-05-01 v4.2 显式 inline width — 解决拖列压缩兄弟列 + 子像素溢出

**抓手**: v4 上线后用户实测 (1) 设备白名单/陌生访问初始仍出横向滚动条, (2) 陌生访问复选框前有空列, (3) 拖宽某列时兄弟列被压缩。审计三级根因, 一次性闭环。

### 三个根因 + 三个修法

#### 根因 1: 子像素累积溢出

12 列 % 总和 100% 时, 浏览器 round 每列后总宽 = 1564px > 容器 1561px (溢出 3px), 触发 `overflow-x: auto` 出滚动条。

**修法**: `.nf-table-wrap` 默认 `overflow-x: hidden`, 解锁后切 `overflow-x: auto`。directive `unlockTable()` 给父级 wrap 加 `.nf-wrap-unlocked` 类。

```css
.nf-table-wrap { overflow-x: hidden; }                       /* 锁定: 子像素溢出全 hide */
.nf-table-wrap.nf-wrap-unlocked { overflow-x: auto; }        /* 解锁: 用户拖出滚动条 */
```

#### 根因 2: 陌生访问复选框前空列

`<th class="col-unread"></th>` 是"未读小红点"指示列, 但 thead 无文字 + 当前数据无未读 → 视觉 100% 空白。

**修法**: 删除 col-unread 列, 把 unread-dot 移到 col-ip-rej 单元格前缀:

```html
<!-- 之前 -->
<td class="col-unread"><span v-if="isUnread(r)" class="unread-dot" /></td>
<td class="col-ip-rej">{{ r.ip }}</td>

<!-- 现在 -->
<td class="col-ip-rej">
  <span v-if="isUnread(r)" class="unread-dot" />{{ r.ip }}
</td>
```

陌生访问从 10 列减为 9 列, 百分比重新分配到 100% (ip-rej 11→13, source-rej 22→23, count 6→7, rej-status 9→10)。`.unread-dot` 加 `margin-right: 6px + vertical-align: middle` 适应内联前缀。

#### 根因 3: 拖列压缩兄弟列

`.nf-table-wrap > table.nf-unlocked { width: auto }` 在浏览器 layout 时被算成 "fit-content of parent" (= 容器宽), 不是 "sum of children"。即使 ths 设了 inline px 宽, table 总宽仍被锁定 1561, 拖某列变宽 → 浏览器主动压缩兄弟列腾空间。

**修法**: directive **显式给 table 设 inline `style.width = ∑ths`**, 绕开 `width: auto` 的 shrink-to-fit 行为。

```js
function unlockTable(table) {
  let total = 0
  table.querySelectorAll('thead th').forEach(th => {
    if (!th.style.width) th.style.width = Math.max(40, Math.round(th.getBoundingClientRect().width)) + 'px'
    total += parseInt(th.style.width, 10)
  })
  table.style.width = total + 'px'             // ← 关键: 显式总宽
  table.classList.add(UNLOCK_CLASS)
  table.parentElement?.classList.add('nf-wrap-unlocked')
}
function syncTableWidth(table) {
  let total = 0
  table.querySelectorAll('thead th').forEach(t => total += parseInt(t.style.width, 10) || 0)
  if (total > 0) table.style.width = total + 'px'
}
// onMove 末尾调 syncTableWidth(table) 实时跟随
```

#### 附带修复: LS key 污染

发现 Devices.vue 白名单和陌生访问表共用 `v-data-table="'devices-whitelist'"` 同一 key, LS 互相污染 (白名单解锁过, 陌生访问也命中同 LS 进解锁态)。分离为:
- 白名单: `'devices-whitelist'`
- 陌生访问: `'devices-stranger'`
- 操作记录: `'devices-op-log'` (从 `'devices-aux'` 拆出)

### Playwright 实测验证 (浏览器实景)

```
拖前 (锁定态):
  table_w=1561, wrap_overflowX=hidden, wrap_scrollW-clientW=3 (子像素 hide ✓)
  col-name w=187

拖 col-name +200px (mousedown→mousemove→mouseup):
  table_classes="dev-tbl nf-unlocked"
  wrap_classes="nf-table-wrap nf-wrap-unlocked"
  wrap_overflowX="auto"
  table_inline_w="1761px"          ← 显式总宽 = ∑列宽
  table_w=1761                     ← 真增长 200
  col-name w=387                   ← target +200 ✓
  兄弟列波动 ≤9px                  ← round 误差, 不再被强制压缩
  wrap_scrollW=1764, clientW=1561  ← 容器出滚动条 (溢出 203px) ✓
```

### 部署校验

`make build-fe` (1.16-1.22s) → `docker cp frontend/dist/. netflex-app:/app/frontend/dist/` → curl md5 vs disk md5 ✅ HASH MATCH。

### 文件清单

- `frontend/src/composables/nf-data-table.js` (v4.2 unlockTable + syncTableWidth + onMove)
- `frontend/src/assets/nf-data-table.css` (overflow-x:hidden 默认 + nf-wrap-unlocked 解锁)
- `frontend/src/views/Devices.vue` (col-unread 列删除 + unread-dot 前缀 + LS key 分离)
- 文档同步: `docs/frontend-table-spec.md` + 本地 `D:\ETC_project\Netflex_claude_ni\`

---

## 2026-05-01 v4 双态架构 — 锁定态零滚动条 + 解锁态拖谁谁变

**抓手**: 上一批次 (fa6d672) 落地后用户反馈"表格初始就有横向滚动条很丑, 而且拖列会压兄弟列"。审计根因 — `width: max-content` 让总宽 = ∑列宽, 内容总长一超容器就出滚动条, 与拖拽无关。这是策略层错误, 不是参数问题。

### 顶层重构: 双态架构

| 状态 | CSS | 触发 | 行为 |
|---|---|---|---|
| 🔒 **锁定态** (初始) | `width: 100%; table-layout: fixed` + cell ellipsis | 默认 | 表格 = 容器宽, 内容截断, **零横向滚动条** |
| 🔓 **解锁态** | `width: auto; min-width: 100%; table-layout: auto` + th 显式 px | directive `unlockTable()` 在首次 startResize / LS 命中时触发 | 拖谁谁变, 兄弟列不动, 总宽超容器出滚动条 |

### directive v4 关键改动

`nf-data-table.js`:
- 新增 `unlockTable(table)`: 快照所有 th 当前 `getBoundingClientRect().width` 成 px 内联, 加 `.nf-unlocked` 类
- `startResize` 入口先调 `unlockTable(table)`, 之后该列拖动只影响自己
- `applyStoredWidths` 命中持久化值时也调 `unlockTable(table)` (LS 恢复 ≈ 用户已拖过)

### 视图层 layout 规则全部移交全局

清理了 9 个视图共 10 处和全局规范冲突的局部 layout 规则:

| 文件 | 清理内容 |
|---|---|
| Devices.vue | `.dev-tbl { table-layout: auto; width: max-content; min-width: 100%; }` 整行删 |
| Drivers.vue | 同款 layout 行删 |
| FloorBatchWizard.vue | `.data-table { width:max-content; ...; table-layout: auto; }` → 仅留 `border-collapse: collapse` |
| Gateways.vue | `table-layout: auto;` 行删 |
| OrgTreeTab.vue | `.data-table` + `.bind-table` 各一行 layout 清理 |
| ProductTypes.vue | layout 行删 |
| ProjectManagement.vue | `.data-table` layout 清理 |
| SystemsGateways.vue | layout 部分剥离, 保留 `border-collapse / font-size / box-sizing` |
| Users.vue | layout 行删 |

清理后视图层 0 个 `width: max-content` / 0 个 `table-layout` 出现, 全局唯一权威。

### 硬合规扫描 (CI / 审计可复制)

```bash
# 1. 视图层不得设置 width: max-content (这是锁定态被破坏的根因)
grep -rn 'width:\s*max-content' frontend/src/views/ frontend/src/components/ | grep -v '.bak'
# 期望: 0 行
# 2. 视图层不得设置 table-layout (任何值, 全交全局接管)
grep -rn 'table-layout:' frontend/src/views/ frontend/src/components/ | grep -v '.bak'
# 期望: 0 行
# 3. 所有 <table> 必有 v-data-table
grep -rn '<table' frontend/src/views/ | grep -v 'v-data-table'
# 期望: 0 行 (除注释/示例)
```

执行均为 **0 行**, 全合规。

### 部署校验

按 feedback_deploy_verify 流程:
- `make build-fe` 构建 (1.18s, dist/index-SevtR0PP.css)
- `docker cp frontend/dist/. netflex-app:/app/frontend/dist/` 同步 (零 downtime)
- curl http://localhost:5003 vs disk md5 比对 → ✅ HASH MATCH (`bd36e316f06c961a4087d073a0da4eef`)
- 上线 CSS 含 `.nf-table-wrap > table { table-layout: fixed; width: 100% }` + `.nf-unlocked { table-layout: auto; ... }`

### 文件清单

- 改动: `frontend/src/composables/nf-data-table.js` (v4 unlockTable), `frontend/src/assets/nf-data-table.css` (双态), 9 个视图 layout 清理
- 文档大改: `docs/frontend-table-spec.md` 新增 §二 双态架构 + §三 CSS 契约 (含禁令), 并同步本地 `D:\ETC_project\Netflex_claude_ni\`

---

## 2026-05-01 fa6d672 严格合规修复 — auto-wrap + 全局 fixed 清零

**抓手**: 上一批次 (07a0209) 落地后审计发现两类合规漏洞: (1) 9 张表 0 个 `.nf-table-wrap` 容器 (只改了 CSS, HTML 结构层未改), (2) 4 个视图仍有 `table-layout: fixed` 残留 (OrgTreeTab/Gateways/Users/FloorBatchWizard).

### 底层修法升级

- **directive v3 auto-wrap**: `nf-data-table.js` 在 mounted 时检测 parent 是否 `.nf-table-wrap`, 没有则插入 div 包裹; unmounted 时还原。模板层 0 改动, 16 张表自动获得三层规范结构。
- **新增 `.no-wrap` 修饰符** 给已手写容器的场景留口子。

### 合规清单二次扩展 (从 9 张 → 16 张)

| 新加入 | 文件 | key |
|---|---|---|
| 网关 (独立) | Gateways.vue | `gateways` |
| 用户管理 | Users.vue | `users` |
| 楼层批量向导 | FloorBatchWizard.vue | `floor-batch` |
| OrgTreeTab `.bind-table` 第 3 张 | OrgTreeTab.vue | `org-bind` |

### 残留 fixed 全部清零

- OrgTreeTab.vue `.data-table` (line 1219) → auto + max-content
- OrgTreeTab.vue `.bind-table` (line 1403) → 同上
- Gateways.vue → 同上
- Users.vue → 同上
- FloorBatchWizard.vue → 同上

### 硬合规扫描 (供 CI / 审计直接 copy)

```bash
# 1. 全局禁 fixed
grep -rn 'table-layout:\s*fixed' frontend/src/views/ frontend/src/components/ | grep -v '.bak'
# 期望: 0 行
# 2. 所有 <table> 必有 v-data-table
grep -rn '<table' frontend/src/views/ | grep -v 'v-data-table'
# 期望: 0 行 (除注释/示例)
```

执行后均为 **0 行**, 全合规。

### 文档同步本地

将 `docs/frontend-table-spec.md` 与 `SERVER_CHANGELOG(2).md` 同步到本地 `D:\ETC_project\Netflex_claude_ni\` 路径供查阅。

### 文件清单

- 改动: `frontend/src/composables/nf-data-table.js` (v3 auto-wrap), `frontend/src/views/OrgTreeTab.vue` `Gateways.vue` `Users.vue` `FloorBatchWizard.vue`
- 文档: `docs/frontend-table-spec.md` 大改 §九 覆盖清单 + 新增 §十一 工程文件位置

---

## 2026-05-01 07a0209 Sprint H.7+ — 全局表格规范统一

**抓手**: 把 6 个表格各自为政的样式碎片化拉通到一份规范, 所有数据表底层共用同一套 directive + CSS 契约. 列宽手动调整 + 溢出 tooltip + localStorage 持久化, 规范文件 `docs/frontend-table-spec.md` 沉淀.

### 一、问题清单 → 根因 → 修复

| 现象 | 根因 | 修法 |
|---|---|---|
| 组织构建人员列表列宽不能调 | OrgTreeTab.vue 表格未挂 directive | 挂 `v-data-table` (3 张表) |
| 网关详情驱动列表列宽不能调 | GatewayDetail.vue 同上 | 挂 `v-data-table` |
| 系统与网关多余横滚条 | table 默认 width 100% + 容器无 box-sizing | width 改 max-content + box-sizing border-box |
| 驱动仓库列全显示也有横滚条 | 同上 | 同上 |
| 设备白名单/陌生访问拖列压缩其他列 | `table-layout: fixed` 强制总宽固定 | 全部改 `table-layout: auto` + max-content |
| 产品类型库分页档位错误 | NfPagination 默认 [20,30,50,100] | 改默认 [15,30,50,100] + default 15 |

### 二、底层组件升级 (`composables/nf-data-table.js` v2)

| 能力 | 实现 |
|---|---|
| 列宽手动调整 | th 自动注入 6px 拖拽手柄, mousedown→mousemove 写 `th.style.width` 像素 |
| 溢出 tooltip | mouseover 委托检测 scrollWidth > clientWidth 动态写 td.title |
| **localStorage 持久化** | `<table v-data-table="'unique-key'">` → 拖拽后保存到 `localStorage["nf-table-cols/<key>"]`, 刷新自动恢复 |
| MutationObserver | thead 子节点变化 (v-for 列数变) 自动重注入手柄 |
| 修饰符 | `.no-resize` 关 resize, `.no-tip` 关 tooltip |

### 三、CSS 契约 (`assets/nf-data-table.css`)

```css
.nf-table-wrap { width: 100%; overflow-x: auto; box-sizing: border-box; }
.nf-table-wrap > table { width: max-content; min-width: 100%; table-layout: auto; }
.nf-table-wrap td, .nf-table-wrap th { white-space: nowrap; }
.cell-ellipsis { max-width: 280px; overflow: hidden; text-overflow: ellipsis; }
```

**禁令**: 全项目不再写 `table-layout: fixed`. 已存在的 4 处全部替换为 `auto + width: max-content + min-width: 100%`.

### 四、覆盖范围 (9 张表 / 7 个视图)

| 视图 | key | 表数 |
|---|---|---|
| Devices.vue | `devices-whitelist` (×2) `devices-aux` (×2) | 4 |
| Drivers.vue | `drivers` | 1 |
| ProductTypes.vue | `product-types` | 1 |
| SystemsGateways.vue | `systems-gateways` | 1 |
| ProjectManagement.vue | `project-management` | 1 |
| OrgTreeTab.vue | `org-personnel` `org-bind` (×2) | 3 |
| GatewayDetail.vue | `gateway-detail` | 1 |

### 五、分页器统一

- `NfPagination.vue` 默认 `pageSize: 15`, `pageSizes: [15, 30, 50, 100]`
- 各视图 `pageSize = ref(20)` 改为 `ref(15)` (4 处: Devices/Drivers/ProductTypes/SystemsGateways)

### 六、其他 quirks 修复

- ProjectManagement 移除 `min-width: 1100px` 硬约束 (与 max-content 冲突)
- SystemsGateways 加 `box-sizing: border-box` 防 1-2px 误差产生横滚条

### 七、文档沉淀

- `docs/frontend-table-spec.md` 沉淀全套规范, 含三层结构、列宽契约、持久化 key 命名、视觉规范、新表接入清单
- 新加表必须在该文档 §九 "覆盖现状" 备案 key

### 验证方式

- 浏览器: 任意表拖列宽 → 容器横滚条出现, 其他列宽不变 → 刷新后保持
- bundle: `index-*.js` 含 `nf-col-resizer`, `nf-table-wrap` 全局 CSS 生效
- localStorage: `nf-table-cols/devices-whitelist` 等 key 写入

### 文件清单

- 改动: `frontend/src/composables/nf-data-table.js` `frontend/src/assets/nf-data-table.css` `frontend/src/components/NfPagination.vue` `frontend/src/views/Devices.vue` `frontend/src/views/Drivers.vue` `frontend/src/views/ProductTypes.vue` `frontend/src/views/SystemsGateways.vue` `frontend/src/views/ProjectManagement.vue` `frontend/src/views/OrgTreeTab.vue` `frontend/src/views/GatewayDetail.vue`
- 新增: `docs/frontend-table-spec.md` (规范文档), `SERVER_CHANGELOG(2).md` (本文件)
