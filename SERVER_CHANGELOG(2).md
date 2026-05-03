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
