# SERVER_CHANGELOG vol 3

### 2026-05-29 RTP-PL S2: tracking 复合 key 重构 + 收藏后端 + 一键定位 halo + PersonnelDetailDrawer

**Why**: S1 落地 PersonnelListPanel 后, S2 收口剩 3 大坑: tracking store 重构成复合 key (跟人/跟独立机统一) / 收藏后端 + store / 一键定位 (室外 halo / 室内 cinematic+楼层) / 新建 PersonnelDetailDrawer 替换旧 DeviceDetailDrawer.

**改动 (按 task 分块)**:

T1 后端 Favorite 表
- 新建 `app/models/favorite.py`: id / user_id (FK users CASCADE) / entity_type (person|device) / entity_id / created_at; UNIQUE(user_id, entity_type, entity_id) + index user_id
- `app/__init__.py` 加 inline import + raw SQL `CREATE TABLE IF NOT EXISTS` 在 _auto_migrate (跟项目惯例一致)

T2 后端 /api/me/favorites 路由 + pytest
- 新建 `app/routes/favorites.py`: GET 列表 / POST 加 (409 dup) / DELETE (404 missing); login_required + get_jwt_identity 拿 uid
- `app/routes/__init__.py` register_blueprint
- 新建 `tests/` 目录 (conftest + test_favorites, 7/7 pytest pass: add+list / dup 409 / invalid type 400 / invalid id 400 / delete / delete missing 404 / device 收藏)

T3 前端 useFavoritesStore (Pinia)
- 新建 `frontend/src/stores/favorites.js`: entries / keys (Set<string>) / isFavorite / load / add / remove / toggle / clear; 409 dup 静默忽略

T4 tracking.js 重构成复合 key
- `frontend/src/stores/tracking.js` 完全重写 (~130 行): 内部 `Set<string>` 复合 key (person:N / device:N) + primaryKey
- 新 API: trackedKeysSet / primaryKey / trackedKeys / track(key) / untrack / toggle / setPrimary / isTracked / isPrimary / registerExpandedDeviceIds(key, deviceIds) / parseKey export
- 兼容 getter: trackedIds (Set<number>) / tracked (number[]) / primaryId (number|null) 派生自 registeredDeviceIds map + device key 兜底
- `_normalize` helper: 旧 API 传 number/数字字符串时自动加 `device:` 前缀, 下游 (markerRenderer / trailRenderer / RealtimePositioning 旧 selectDevice 流程 / DeviceListPanel HistoryTrajectory 用) 不挂

T5 PersonnelListPanel 按钮拆 emit + tab 启用
- 行内 3 按钮: 定位 emit `locate` / 跟踪 emit `track-toggle` (Star → Lucide Route 轨迹 SVG, 区分收藏) / 详情 emit `open-detail`
- TABS: 跟踪/收藏不再 disabled (S1 占位移除)
- groups computed: tracked / favorited tab 派生 trackedKeys/favoriteKeys 过滤后的 rows

T6 RealtimePositioning 接通
- import useFavoritesStore + onMounted favorites.load()
- PersonnelListPanel 传 trackedKeys + favoriteKeys + 3 个 emit handler
- onTrackToggle: person 入跟踪前 `registerExpandedDeviceIds(key, [active_bindings.device_id])`, 让 markerRenderer/trail 兼容 getter 派生 trackedIds 正确
- enrichedDevices 加 `device_id: d.device_id ?? d.id` 标准化 (修真实 Device.to_dict 用 id, mock 用 device_id 不统一, 张贺跟踪后 chip bar 不显示)
- TrackingChipBar 删 + 添加 按钮 (用户反馈 仅保留 counter + chips)

T7 一键定位 locateEntity helper + halo CSS
- 新建 `frontend/src/views/location-map/realtime/locateEntity.js`: 解析复合 key → expanded device_ids → 取 first 在线位置 → outdoor/indoor 分流
  - **outdoor**: 不 panTo 地图 (用户反复强调跟踪不动视野), 只触发 marker halo (若在 indoor 先 cinematic exit)
  - **indoor**: 切到 area + floor (经 cinematic transition), 等楼层 markers 渲染后触发 halo; 找不到 marker 时 fallback toast 显位置坐标 (mock 数据架构限制)
- `markerRenderer.css` 加 `.is-locate-halo` 通用 class (`::before + ::after` 双环水波纹 scale 0.4→4.0, 3 次, 错开 0.35s, 雷达 ping 视觉)
- `markerRenderer.js` 早已 `root.dataset.deviceId` (等价 data-device-id), querySelector 通用
- `IndoorViewEmbedded.vue` 设备 marker + 人员 marker 加 `:data-device-id` attr 让 indoor halo 也能命中

T8 PersonnelDetailDrawer (替换 RealtimePositioning 旧 DeviceDetailDrawer; HistoryTrajectory 仍用旧的, 三方独立)
- 新建 `frontend/src/views/location-map/components/PersonnelDetailDrawer.vue` (~340 行): 双 v-if 切 person/device 卡; 360px 宽
  - head 56px 大头像 (状态色边框 + initials 性别色 fallback) + 姓名 + 昵称 + 部门 path + 职务 + #工号
  - 主操作行 4 button (icon+文字): 跟踪 (Route, 已跟踪填充) / 收藏 (Star, 已收藏填充) / 定位 (Crosshair) / 历史 (Lucide History 时钟+逆箭头)
  - 关键指标 grid: 📍 位置 / 📞 手机 (tel: 链接) / 🛡 角色 (engineer→工程 / security→保安) / 🕐 最后活跃 (相对时间: "5 分钟前")
  - 绑定对讲机卡片列表: 每台 1 卡 (📻 + name + #talkie_id + ● 在线 dot + 位置 + → 跳设备中心)
  - 备注 details 折叠 (无 remark 时整段隐藏)
  - 独立机版 (device key): head 📻 + name + #talkie_id; 同 4 button (favorite-toggle 用 device key); 关键指标只显位置 + 状态
- 详情卡位置改造 (T8.1 用户反馈):
  - 贴 PersonnelListPanel 右边 (left: 388px = 16+360+12)
  - top 跟点击 button 水平: PersonnelListPanel 行内 → 按钮传 `$event.currentTarget` 给 emit, 父 onOpenDetail 算 `btnEl.getBoundingClientRect().top - wrap.top` 设 drawerTop ref
  - 高度自适应: 删 `height:100%`, 改 `max-height: calc(100vh - 100px)`, 内容自由撑高
  - 右上角 × 关闭按钮 (.pdd-close)

T9 TrackingChipBar 适配复合 key (chip 展示人/机)
- 完全重写: 接收 `chips: Array<{key, kind, name, badge, isPrimary, status}>` (父派生), 不再接 devices
- Chip 显示 kind icon (👤 / 📻) + name + badge (人员: '2 台' 或 '#talkie_id'; 独立机: '#talkie_id') + dot + ★
- emit 改成接 key (set-primary / untrack); 父 onSetPrimaryKey / onUntrackKey 走 store._normalize 兼容
- RealtimePositioning 加 `trackedChips` computed: 遍历 trackedKeysSet, person 走 personnel + talkieBindings 统计 status, device 走 enrichedDevices

T10 DeviceMarkerTooltip hover 显示关联人员
- 加 `boundPersonnel` prop (Object | null)
- template 顶部 v-if 显示 person section: 28px 头像 + 姓名 + 部门·职务, cyan 浅底
- RealtimePositioning 加 `personnelByDeviceId` computed (device_id → first-bound-person map), 传 `:bound-personnel="hoverDevice ? personnelByDeviceId[hoverDevice.device_id] : null"`

**未做 (留后续)**:
- 真实环境 backend 对讲机 indoor_pos 数据接入: indoor 一键定位 halo 当前 fallback toast (mock 限制)
- 大屏/历史轨迹: PersonnelDetailDrawer 不复用 (三方独立; HistoryTrajectory 仍用旧 DeviceDetailDrawer)
- 移动端响应式适配 (PersonnelDetailDrawer 固定 360px)

**S1+S2 迭代教训沉淀 (写 memory)**:
- 复合 key (`<type>:<id>`) 在跨实体 (人/机) 跟踪/收藏统一最干净, 但要保留 backward-compatible getter (`trackedIds`, `tracked`, `primaryId`) 让下游不挂
- Vue scoped CSS 父 class 透传到子组件 root 时, 父 class 的 position 会覆盖子 root position (T7.2 fab 椭圆 bug), 解决: 加 shell wrapper 隔离父 class
- mock 数据 (前端造) 跟 IndoorViewEmbedded (后端拉) 自然隔离, mock 对讲机 indoor 看不到 marker; 真实环境后端有数据时 work, fallback toast 兜底

**部署**:
- 阶段 1 (T1-T6) + 阶段 2 (T7+) + 阶段 3 (T8) + 阶段 4 (T9-T10) 累计 ~10 次 make deploy, 每个 task 一次
- Smoke test 全程 pass


### 2026-05-29 RTP-PL S1: 左侧 PersonnelListPanel 落地 (按对讲机+人员组织展现)

**Why**: 用户要求重构实时定位左侧列表 — 从"按设备列出"改为"按对讲机+人员组织结构列出, 支持检索/跟踪/收藏/一键定位". 8 项原始需求中, S1 阶段处理: 数据源切对讲机 / 人员组织展现 / 在线状态 / 4 维检索 / 头像 / 独立机分组 / 位置展示. tracking 重构 / 收藏后端 / 一键定位 halo 留 S2.

**改动**:
- 新建 `frontend/src/views/location-map/components/PersonnelListPanel.vue` (~580 行)
  * 双根 template: 收起态 44x44 圆形 Users fab / 展开态 360px 列表 (shell wrapper 隔离父 absolute)
  * 4 segmented tab: 全部 / 跟踪 (S1 禁用) / 收藏 (S1 禁用) / 未绑定
  * 检索框 (4 维 OR: 姓名 / 工号 / 部门名 / talkie_id+device_code) + debounce 200ms
  * 部门下拉单选 (默认全部, 仅 all tab 显示)
  * 60px 双行行布局: line1 姓名+位置胶囊, line2 #talkie_id+定位按钮+跟踪按钮; 右侧详情按钮垂直居中
  * 头像 28px + 2px 状态色边框 (在线绿 / 离线灰), 无 avatar URL fallback initials + 性别色 (男蓝 / 女粉 / 未填灰)
  * 位置胶囊语义色 (室外绿 / 室内 cyan / 无灰)
  * 3 个 inline Lucide SVG: Crosshair (定位) / Star (跟踪, 已跟踪填充) / ChevronRight (详情)
  * sticky 部门 header + chevron 折叠 (本地 state)
  * localStorage 持久化 collapsed (key: lmg.plp.collapsed)
- 新建 `frontend/src/views/location-map/realtime/personnelRows.js` (~140 行)
  * 5 个纯函数 export: filterTalkieDevices / derivePersonRows / deriveOrphanTalkieRows / buildDepartmentPath / groupRowsByDepartment
- 修改 `frontend/src/views/location-map/RealtimePositioning.vue`:
  * import PersonnelListPanel 替换 DeviceListPanel (HistoryTrajectory 仍用旧的, 三方独立)
  * loadInitial 加 /api/personnel + /api/departments 并行加载
  * 新 onClickRow / onHoverRow handler 解析复合 key (person:N / device:N), 兼容现有 selectDevice 流程
  * .realtime__list 加 pointer-events: none + > * auto (避免 collapsed fab 周围挡地图)
- 修改 `frontend/src/views/location-map/components/ModeCapsule.vue`: width 360px + box-sizing border-box (跟列表宽度对齐)
- 修改 `frontend/src/services/positions/mock.js`: getMockDeviceMeta 增加 id / product_type='对讲机' / device_code 字段 (让 mock 4 个对讲机进 PersonnelListPanel orphan 组)
- 修改 `app/models/personnel.py`: Personnel.to_dict.active_bindings dict 增加 'talkie_id' (前端需要显示用户设置的 ID, 非 device_code uuid)
- 修改 `frontend/src/views/OrgTreeTab.vue`: 2 处显示 device_code 改成 `talkie_id || device_code || '#' + id` (同步修复"项目信息-组织构建"页 ID 显示)

**未做 (S2 范围)**:
- tracking 重构成复合 key (person:N / device:N), MAX_TRACKED = 人+独立机总和 ≤ 5
- 收藏后端表 favorites + /api/me/favorites + useFavoritesStore (跟踪 / 收藏 tab 启用)
- 一键定位 halo + 室内楼层切换 (locateEntity 函数)
- 新建 PersonnelDetailDrawer.vue 替换 DeviceDetailDrawer (人员卡片含部门 / 绑定列表 / 主操作)

**行高 4 轮反复迭代教训 (留 memory 备查)**:
spec 32px → 64px (T7, 用户"放大一倍") → 90px 双行 (T7.5) → 100px (T7.7) → 38px 单行+头像状态色+胶囊 (T7.8, 用户"还是高") → 60px 双行+详情按钮居中 (T7.9, 用户给精确规格"两行+详情按钮居中"才定稿). 教训: 提前问"每行需要展示哪些信息+几行排"反推 px 值, 比直接问"多少 px"少反复.

**T11.7 fab 椭圆 bug**: 父传 `class="realtime__list"` (absolute + top + bottom + height:auto) 通过 Vue class 透传应用到 PersonnelListPanel 根. 当 collapsed 时根是 `<button class="plp-fab realtime__list">`, 父 absolute 撑爆了 button 的 height:44 → 600px 椭圆. 修复: PersonnelListPanel 加 `.personnel-list-shell` wrapper 作根元素接受父 class, 内部 fab/list 不受影响. Vue 父组件向子组件透传 class 时, 子组件根元素的尺寸/定位 CSS 会被父 class 覆盖, 这是个反复踩坑点.

**部署**:
- 服务器 image 重建累计 ~10 次 (每个 task 一次 make deploy)
- Smoke test 全程 pass


承接 `SERVER_CHANGELOG(2).md`(vol2 已封卷,130KB)。本卷起记:**G-016 通信日志去重根治** + **G-017 驱动关联与陌生设备通路多网关化** + **G-018 驱动 devId 错配防御**。涉及跨平台 + 边缘双仓库,schema 改动 + 历史数据迁移。

时间:2026-05-14

---

## S4.3 v5 LayerPopover + 测距试错弃用 + MapToolbar 紧凑重排

**时间:** 2026-05-29
**前置:** HT-IMMERSIVE 完结 (commit b935bd1, 2026-05-28)
**范围:** 仅实时定位 (RTP-IMMERSIVE S4.3 收尾), 历史轨迹 MapToolbar 同步去 showRuler

### A. LayerPopover (新建) — 图层切换 popover

- `components/LayerPopover.vue` 新建: 4 toggle (设备 marker / 聚合 cluster / 跟踪拖尾 / 告警脉冲动画)
- localStorage 持久化 `lmg.layers`, 刷新页面恢复
- 接入 MapToolbar ┃图层 button: `@open-layers="layerPopoverOpen = !layerPopoverOpen"`
- RealtimePositioning `applyLayerVisibility()` 控:
  - 设备 marker: `el.style.display = 'none'/''`
  - cluster: `cluster?.setMarkers([])` / `refreshOutdoorMarkers()` 重建
  - trail: `trail?.clear?.()`
  - alarmPulse: `.realtime__map-wrap--immersive` toggle `.alarm-pulse-off` class
- `markerRenderer.css` 加 `.alarm-pulse-off .rt-marker[data-status="alarm"] .rt-marker__icon { animation:none; box-shadow:none }` 等 2 条

### B. 测距试错弃用 (v1→v5 4 轮迭代)

| 轮次 | 实现 | 失败原因 |
|---|---|---|
| v1 (subagent 实施) | AMap.MouseTool.rule() + draw 事件清状态 | 点击落点后线没跟鼠标 + 距离不显示 |
| v2 (诊断) | 加显式 strokeColor cyan 防浅底看不清 | 仍无效 |
| v3 (换 RangingTool) | AMap.RangingTool.turnOn() + end 事件 + 浮窗加 .ruler-active 关 backdrop-filter | 卡顿 + 删除后再启失败 (老实例累积) |
| v4 (单实例复用) | MouseTool 单实例 + close(true) 清残留 + cleanup helper | 仍卡顿 + 残留 |
| v5 (**用户决策放弃**) | 彻底删除测距功能 | AMap MouseTool/RangingTool 在浅色 3D 底图固有性能问题, 投入产出比低 |

**清理范围**:
- `MapToolbar.vue` 删 `showRuler` prop + `open-ruler` emit + 测距 button
- `RealtimePositioning.vue` 删 `rulerTool/rulerActive/_ensureRulerTool/_setRulerActiveClass/onToggleRuler` + onUnmounted ruler 清理
- `HistoryTrajectory.vue` 删 `:show-ruler="false"` + `@open-ruler="() => {}"`
- `location-map-glass.css` 删 `.ruler-active .lmg-panel { backdrop-filter: none }` 全局 override

### C. MapToolbar 紧凑重排

- 用户反馈"重排不要把文字删了, 紧凑一下"
- 试错过程: 先 icon-only (用户否决) → 回归 icon+文字 + 紧凑 padding/gap/font
- 当前布局: `[⟲ 复位] [⌖ 跟随] [┃ 图层] │ [⛶ 全屏] │ 17x`
  - padding: 6-10px → 4-8px
  - gap: 4px → 3px
  - icon size: 14px → 13px
  - 加分组 divider (视图组 / 系统组)
  - zoom 数字保留, border-left 跟 divider 视觉一致

### D. 影响文件 (6 个)

| 文件 | 改动 |
|---|---|
| `components/LayerPopover.vue` (新建) | popover + 4 toggle + localStorage |
| `components/MapToolbar.vue` | 删测距 button/showRuler prop/open-ruler emit + 紧凑文字布局 + 分组 divider |
| `RealtimePositioning.vue` | 加 layerVisibility/layerPopoverOpen state + applyLayerVisibility + LayerPopover mount; 删 ruler 全部代码 |
| `HistoryTrajectory.vue` | 删 :show-ruler + @open-ruler |
| `styles/location-map-glass.css` | 删 .ruler-active 全局 override (跟 ruler 一起删) |
| `realtime/markerRenderer.css` | 末尾加 .alarm-pulse-off 2 rule (LayerPopover 控告警脉冲动画) |

### E. 验证 (deploy 后)

- bundle hash 切到 `index-CdDpBusL.js` ✓
- container chunks 含: `layer-popover` (RealtimePositioning-dWzjvJ-Y.css) / `map-toolbar` + `mt-lbl` (markerRenderer-F2n-J1C0.css) / `alarm-pulse-off` (markerRenderer-F2n-J1C0.css) ✓
- 实时定位 MapToolbar: 4 button (复位/跟随/图层/全屏) + 17x zoom, 紧凑 ✓
- 历史轨迹 MapToolbar: 3 button (复位/跟随/全屏, 无图层), 同样紧凑 ✓
- 测距彻底删, 无残留代码

### F. memory 沉淀

(无 — AMap 测距投入产出比低的教训不写 memory, 跟 location-map 后端引擎/项目业务无关联)

### G. 累计提交链

```
73d6780 refactor(ddp-s3): SSE 总线统一
8d7c6e3 refactor(ddp-s4): B10 参数告警即时触发
867402b feat(realtime-positioning): 沉浸式重构 S1-S4.1
b935bd1 feat(history-trajectory): 沉浸式重构 HT-S1-S4.3 + RTP-S4.4 cleanup
(本 commit) feat(realtime-positioning): S4.3 LayerPopover + 测距弃用 + MapToolbar 紧凑重排
```

至此 RTP-IMMERSIVE 全部 S1-S4.x 已完结 (S4.2 性能测试用户自测后再决定是否优化, deferred).

---

## HT-IMMERSIVE 历史轨迹沉浸式重构 + RTP-S4.4 cleanup 打包

**时间:** 2026-05-28
**前置:** RTP-IMMERSIVE 完结 (commit 867402b)
**实施模式:** subagent-driven (主线 Opus 1M 主持决策+review diff, Sonnet 派单实施; 9 task + 多轮反馈调优)
**spec/plan:**
- `docs/superpowers/specs/2026-05-28-history-trajectory-immersive-redesign.md` (449 行, 18 节)
- `docs/superpowers/plans/2026-05-28-history-trajectory-immersive-redesign.md` (1373 行, 12 task)

### A. 历史轨迹沉浸式重构 (HT-IMMERSIVE)

把 `/location-map/history` 按 RTP-IMMERSIVE (commit 867402b) 同样的沉浸式 + 玻璃浮窗范式重构, 保留独有的时间轴回放 + 自动 mode-flip + 多目标统计。三方独立: 大屏 IndoorView / 实时定位 IndoorViewEmbedded / 历史轨迹 HistoryIndoorView 各自演化。

### B. 8 浮窗位布局 (跟 RTP-IMMERSIVE 7 浮窗 + 底部 player)

| 区位 | 浮窗 | RTP-IMMERSIVE 对应 |
|---|---|---|
| 左上 | TitleCapsule (历史专用, 无手动切 mode + 强制室外应急按钮) | ModeCapsule (实时专用) |
| 右上 | TrajectoryQueryBar 浮窗化 + head 折叠 + 查询后自动 collapse | OverviewPanel |
| 左中 | DeviceListPanel (复用, clickAction='addToQuery') | 同 |
| 右中 | TrajectoryStatsCard 浮窗化 (3 目标 tabs + 距离/时长/速度/停留) | DeviceDetailDrawer |
| 右下 | MapToolbar 简化版 (3 icon: 复位/回到当前播放点/全屏) | MapToolbar 5 icon |
| 底部全宽 | TrajectoryPlayer 浮窗化 0.96 不透明 (信息核心可读) | (无) |
| overlay | HistoryIndoorView 浅色+浮窗化 (overlay 模式, LocationMapBase 始终 mount) | IndoorViewEmbedded |

### C. 新建 (1 个)

- `frontend/src/views/location-map/components/TitleCapsule.vue` (历史轨迹专用左上, 模式指示器 + 区域 select + indoor 时含"⤴ 强制室外"应急按钮)

### D. 修改 (7 个)

| 文件 | 改动 |
|---|---|
| `HistoryTrajectory.vue` | 主框架沉浸式重排 + LocationMapBase 始终 mount + HistoryIndoorView 改 overlay + 7 浮窗位 + 删 chrome bars + 强制室外 handler (`onForceOutdoor` + `manualOutdoorAt` 防 auto-flip 立刻 revert) + MapToolbar handlers (`onResetView` / `onFollowPlayback` / `onToggleFullscreen`) + TitleCapsule area select watch + currentZoom 监听 |
| `HistoryIndoorView.vue` | 浅色化 (~45+ 处 token 替换跟 IndoorViewEmbedded 同表 + linear-gradient / cf-popover / floor-controls / hr-* / hm-label / ghost-toast / cf-overlay 等 plan 外细节也覆盖) + 浮窗化 (`floatingLayout` prop + `.indoor-screen.indoor-floating` 系列 override: 三栏拆为左 280px + 右 320px 浮窗, 中央 100%, 退出按钮悬右上) |
| `components/MapToolbar.vue` | 加 3 个跨页面 props: `showLayers/showRuler` (默认 true, 历史传 false) + `followLabel` (默认 '跟随', 历史传 '回到当前播放点'); 默认值保实时定位 0 感知 |
| `components/TrajectoryQueryBar.vue` | chrome 横条 → 内部浮窗 (320px, .lmg-panel 玻璃) + head 折叠 button + body 含 chip wrap + preset/custom + ▶ 查询; `defineExpose({ collapse })` 给父组件查询后自动折叠 |
| `components/TrajectoryStatsCard.vue` | 内部 style 重写: chrome 风格 → 玻璃主题 token (`--lmg-panel-bg` + tabs 改胶囊形 cyan accent); 业务色 `t.color` 内联 (蓝/紫/橙 3 目标编码) 保留 |
| `components/TrajectoryPlayer.vue` | 内部 style 重写: chrome 风格 → 0.96 不透明玻璃 (信息核心) + cyan 主题 + indoor 灰条/播放头/速度切换 全用 token; tp-frame-btn hover 变 accent |
| `RealtimePositioning.vue` (RTP-S4.4 cleanup) | 头部注释更新 (反映 RTP-IMMERSIVE 新结构) |

### E. 删除 (3 个, RTP-S4.4 cleanup)

- `components/ModeSwitcher.vue` (S1.3 起被 ModeCapsule 替代)
- `components/OutdoorStatsPanel.vue` (S1.4 起被 OverviewPanel 替代)
- `realtime/smartFollow.js` (Sprint 1.5 起被 cinematicTransition 接管, S2.4 移除 import)

### F. 关键技术决策 / 用户反馈调优

1. **D1 范围: 适中** — HistoryIndoorView 浅色+浮窗化 + HistoryTrajectory 主框架重排 + Trajectory* 3 件浮窗位调整 + outdoor 玻璃主题; 不接 cinematicTransition / Marker L1-L5 / TrackingChipBar / DeviceMarkerTooltip 富化 (历史无对应场景)
2. **D3 mode 切换驱动: 自动 flip 不允许手动** — 历史轨迹 mode 由播放进度自动 flip, 不加 ModeCapsule 手动 toggle (会跟 auto-flip 打架)
3. **D4 过渡: 保留现状 1.5s opacity** — 历史 flip 是被动播放触发, 不需要 cinematic 用户体感
4. **D5 MapToolbar 简化** — 删图层/测距 placeholder; 改"跟随"→"回到当前播放点"语义
5. **D7 DeviceListPanel 不动** — RTP-IMMERSIVE 已升级, 历史轨迹自动跟齐
6. **用户反馈 "怎么退出室内?"** — TitleCapsule 加 "⤴ 强制室外" 按钮 (indoor 时可见, cyan 玻璃胶囊), 点击暂停播放 + 强制 outdoor + `manualOutdoorAt = currentTs` 防 auto-flip 立刻 revert; 用户 play 或 scrub 时间轴 → 解锁, auto-flip 重新接管

### G. Sprint 进度

| Sprint | 状态 | 备注 |
|---|---|---|
| **HT-S1.1** TitleCapsule.vue | ✅ | |
| **HT-S1.2** MapToolbar 加 3 props | ✅ | 默认值保实时定位无感知 |
| **HT-S1.3** HistoryTrajectory 主框架 | ✅ | 删 chrome + 7 浮窗位 + LocationMapBase 始终 mount + overlay |
| **HT-S1.X** 强制室外 (用户反馈补) | ✅ | TitleCapsule + onForceOutdoor + manualOutdoorAt |
| **HT-S2.1** HistoryIndoorView 浅色化 | ✅ | ~45+ token 替换 (含 plan 外细节) |
| **HT-S3.1** HistoryIndoorView 浮窗化 | ✅ | floatingLayout prop + 三栏拆浮窗 |
| **HT-S4.1** TrajectoryQueryBar 浮窗化 | ✅ | head 折叠 + 查询后自动 collapse |
| **HT-S4.2** TrajectoryStatsCard 浮窗化 | ✅ | 玻璃主题 + tabs 胶囊形 |
| **HT-S4.3** TrajectoryPlayer 浮窗化 | ✅ | 0.96 不透明 + cyan 主题 |

### H. 未完成 sprint (后续 ticket)

- HT-S4.4 打磨循环 (用户无反馈, 跳过)
- HT-S4.5 commit (本 commit)
- S4.2 性能 / 兼容性 (deferred)
- S4.3 图层/测距 polish (deferred, MapToolbar placeholder)

### I. 不做的 (设计划界)

- 大屏 `/overview-screen` 和 `/indoor-screen` 不动
- 实时定位 `/location-map/realtime` 本轮不动 (除 MapToolbar 加默认值 = 旧 props 行为不变, 无视觉变化)
- 历史轨迹独有: cinematicTransition / Marker L1-L5 / TrackingChipBar / DeviceMarkerTooltip 富化 (不适用场景)
- 后端 API 不动
- 移动端深度适配 (deferred)

### J. 验证 (deploy 后)

- bundle hash 切到 `index-Djg4pRJu.js` ✓
- HT-IMMERSIVE 新 class 全部命中: `title-capsule` / `history__map-wrap--immersive` / `history__indoor-overlay` / `history__queryBar` / `indoor-floating` / `qb-head` / `qb-body` / `tsc-tab` / `tp-track-head` / `tp-track-indoor` 等 ✓
- 三方独立验证: 大屏 `IndoorView-Djal2oUT.css` 仍含 `#0a0e1a` (未被传染) ✓; 实时定位 IndoorViewEmbedded 不在浅色化清单 ✓; 实时定位 MapToolbar 5 icon + "跟随" label 保持 (props 默认值) ✓
- 用户截图验证: HT-S1.3 / HT-S2.1 / HT-S3.1 / HT-S4.1 / HT-S4.2 / HT-S4.3 各轮 ✓

### K. 累计提交链

```
73d6780 refactor(ddp-s3): SSE 总线统一
8d7c6e3 refactor(ddp-s4): B10 参数告警即时触发 (DDP roadmap 完结)
867402b feat(realtime-positioning): 沉浸式重构 S1-S4.1 (玻璃浮窗+影院过渡)
(本 commit) feat(history-trajectory): 沉浸式重构 HT-S1-S4.3 + RTP-S4.4 cleanup
```

至此 location-map 模块 (实时定位 + 历史轨迹) 全部完成沉浸式重构, 大屏不变保持独立。

---

## RTP-IMMERSIVE 实时定位沉浸式重构 (S1-S4.1 完结)

**时间:** 2026-05-28
**前置:** 阶段 1 完结 (commit Sprint 2C, `SERVER_CHANGELOG(3).md` 中段)
**实施模式:** subagent-driven (主线 Opus 1M 主持决策+review diff, Sonnet 派单实施; 14 task; 多轮用户反馈调优)
**spec/plan:** `docs/superpowers/specs/2026-05-28-realtime-positioning-immersive-redesign.md` + `docs/superpowers/plans/2026-05-28-realtime-positioning-immersive-redesign.md`

### A. 目标与原则

把 `/location-map/realtime` 从"顶栏+左列表+地图+右栏+抽屉"分段布局重构为**地图 100% 视口铺底 + 玻璃拟态浮窗叠加 + outdoor↔indoor 影院过渡**的沉浸式形态。三方独立: 大屏 IndoorView / 实时定位 IndoorViewEmbedded / 历史轨迹 HistoryIndoorView 各自演化, 本轮**仅改实时定位**, 大屏完全不动。

### B. 7 浮窗布局体系 (沉浸式分区)

| 区位 | 浮窗 | 默认状态 |
|---|---|---|
| 左上 | ModeCapsule (室外/室内 + 区域) | 永久显示 |
| 右上 | OverviewPanel (mode-aware: outdoor 项目统计 / indoor 区域楼层) | 展开, 折叠记 localStorage |
| 左中 | DeviceListPanel (320px, 升级版) | outdoor 默认收起 36px 竖条 |
| 右中 | DeviceDetailDrawer (400px) | 选中跟踪目标时滑入 |
| 左下 | TrackingChipBar (永久) | 永久 (无跟踪显空提示) |
| 右下 | MapToolbar (5 icon + zoom) | 永久 |
| (室内) | IndoorViewEmbedded 浮窗化 | 仅 indoor 模式 |

z-index 体系 (单一来源 `styles/location-map-glass.css`): overview=30, capsule=40, tracking/toolbar=45, list=50, drawer=60, tooltip=80, popover=100.

### C. 新建文件 (6 个)

| 文件 | 责任 |
|---|---|
| `frontend/src/styles/location-map-glass.css` | 玻璃拟态 CSS 变量 + `.lmg-panel` 基线 + `.lmg-z-*` z-index 类 |
| `frontend/src/views/location-map/components/ModeCapsule.vue` | 左上模式胶囊 (替代 ModeSwitcher) |
| `frontend/src/views/location-map/components/OverviewPanel.vue` | 右上概览 mode-aware (替代 OutdoorStatsPanel) |
| `frontend/src/views/location-map/components/TrackingChipBar.vue` | 左下跟踪芯片条 |
| `frontend/src/views/location-map/components/MapToolbar.vue` | 右下地图工具栏 (复位/跟随/图层/测距/全屏 + zoom) |
| `frontend/src/views/location-map/realtime/cinematicTransition.js` | outdoor↔indoor 过渡 orchestrator (zoom/center/pitch 全不动, 仅 fog+markers fade+mount/unmount) |

### D. 修改文件 (9 个)

| 文件 | 主要改动 |
|---|---|
| `LocationMapLayout.vue` | 去面包屑 + import 玻璃主题 css |
| `RealtimePositioning.vue` | 模板重构沉浸式 + cinematic transition 接入 + indoorContext computed + LocationMapBase 始终 mount + IndoorViewEmbedded 改 overlay + 7 浮窗布局 + 修 `refreshIndoorMarkers` pre-existing bug + 移除 followPrimary auto-pan + 删 smartFollow dead code |
| `components/LocationMapBase.vue` | 加 `externalIndoorMount` prop (业务接管时 dblclick 只 emit) + expose `setFogOpacity` / `getMapContainer` / `getCachedAreas` / `fitMapToAreas` |
| `IndoorViewEmbedded.vue` | 主题浅色化 (~45 处 token 深色→`var(--lmg-*)`) + 浮窗化 (`floatingLayout` prop, 三栏拆为左右浮窗+中央 100%) + 退出按钮悬右上 + 入场动画关 |
| `components/DeviceListPanel.vue` | 分组方式 dropdown (扁平/区域/楼层/类型/系统) + 视图模式 toggle (列表/卡片) + filter chip popover + 收起态 36px 竖条 (≡N+跟踪头像 stack) + 折叠按钮加大 22px 玻璃化 |
| `components/DeviceDetailDrawer.vue` | 主操作上移 (互斥大按钮"开始跟踪/设为主目标/取消跟踪") + 关键指标分区 + 详细字段折叠 + 多目标 tabs 溢出 `+N ▾` popover + 信号 0-1→dBm 估算 + set-primary emit |
| `components/DeviceMarkerTooltip.vue` | 富信息化 (类型/状态/位置/电量/信号 mini bar + 主目标 ★ 角标) + 钉位 marker 上方 (取代鼠标跟随) + 96% 不透明 (用户反馈穿透干扰) |
| `realtime/markerRenderer.css` | 加 `.rt-marker--faded` 过渡 + Marker L1-L5 视觉档 (L2 cyan ring / L3 cyan halo pulse+scale / L4 red halo pulse / L5 灰度+虚线) |
| `realtime/trailRenderer.js` | 颜色 #3b82f6→`#06b6d4` cyan + 幽灵渐变 (新段 3.3px@0.8 → 旧段 1.5px@0.15) + round 端头 |

### E. 关键技术决策 / 用户反馈调优 (按时间)

1. **沉浸式 + 玻璃 + 影院过渡 + 三方独立 + 范围 C** — brainstorming 收口 7 项决策 (D1-D7)
2. **面包屑合并入 ModeCapsule** — 去独立 chrome bar
3. **`make build-fe` prod 容器无效** — memory `feedback_make_deploy_not_build_fe` 沉淀, 全 plan 改用 `make deploy` / `docker compose build --no-cache app`
4. **影院过渡多轮调优** — 总时长 800→500ms; 退出**不复位**视野; cinematicTransition 移除所有 AMap 操作 (zoom/center/pitch 完全静止); 进入前 preload 默认楼层图片避免 progressive 半图; LocationMapBase 始终 mount, IndoorViewEmbedded 改 overlay 避免重 init "加载中" 提示
5. **跟踪不动地图** — 移除 SSE auto-pan (followPrimary) + chip 单击不 panTo; 用户主动飞跟随走 MapToolbar 跟随按钮
6. **幽灵拖尾** — cyan 渐变 + round 端头 + 透视感粗细
7. **MapToolbar "跟随"** — 单目标 panTo / 多目标 fitAllTracked; "复位" 调 LocationMapBase.fitMapToAreas
8. **Tooltip 透明度** — 用户反馈 72% 穿透字, 抬到 96% (其他浮窗保 72% 玻璃感, tooltip 单独抬)
9. **DeviceListPanel 折叠按钮** — 14px → 22px 玻璃化 + 移除 `overflow:hidden` (按钮被裁), z-index 提到 51

### F. Marker 视觉 5 档

| L | 触发 | 视觉 |
|---|---|---|
| L1 | online | 基线 |
| L2 | selected | cyan track-ring (替原蓝) |
| L3 | isPrimary | cyan halo pulse + icon 1.12x + z=200 |
| L4 | status=alarm | red halo pulse 在 icon 周围 (status-ring 原 rt-pulse 保留) |
| L5 | offline/stale | 灰度 65% + opacity 0.5 + 虚线 ring + 停 pulse |

### G. Sprint 进度

| Sprint | 状态 | 备注 |
|---|---|---|
| **S1 主题与浮窗壳子** | ✅ | 玻璃 token + ModeCapsule + OverviewPanel + 浮窗化 outdoor |
| **S2.1 cinematicTransition** | ✅ | orchestrator 模块 |
| **S2.2 LocationMapBase hooks** | ✅ | setFogOpacity + getMapContainer expose |
| **S2.3 marker fade class** | ✅ | `.rt-marker--faded` |
| **S2.4 cinematic 接入** | ✅ | 含 3 轮调优 (时长/不复位/LocationMapBase 始终 mount) |
| **S2.5 IndoorView 浅色化** | ✅ | ~45 处 token 替换 |
| **S2.6 IndoorView 浮窗化** | ✅ | floatingLayout prop + 三栏拆浮窗 + indoorContext |
| **S2.7 FloorRibbon** | ⊘ | 跳过 (indoor-left 浮窗已含楼层) |
| **S3.1 TrackingChipBar** | ✅ | 含取消 auto-pan + ghost trail + DIAG 诊断+清理 |
| **S3.2 MapToolbar** | ✅ | 5 icon + zoom + LocationMapBase.fitMapToAreas expose |
| **S3.3 Tooltip 富化** | ✅ | 钉位 + 96% 不透明 |
| **S3.4 Drawer 重排** | ✅ | 信息分区 + 主操作上移 + dBm + tabs 溢出 |
| **S3.5 List 升级** | ✅ | 分组+视图+filter popover+收起 36px |
| **S4.1 Marker L1-L5** | ✅ | CSS-only (JS 不动) |

### H. 未完成 sprint (后续 ticket)

| Sprint | 内容 |
|---|---|
| S4.2 | 性能测试 (backdrop-filter fps 影响) + mobile/<768px 适配评估 |
| S4.3 | 图层 popover + AMap.MouseTool ruler (S3.2 留的 placeholder) |
| S4.4 | cleanup 旧文件: `ModeSwitcher.vue` / `OutdoorStatsPanel.vue` / dead `smartFollow` import 已删 / `followPrimary` 函数已删 |
| S4.5 | 历史轨迹按本 spec 重构 (DeviceListPanel 升级已自动流到历史轨迹, 框架重构需后续 ticket) |

### I. 不做的 (设计划界)

- 大屏 `/indoor-screen` 和 `/overview-screen` 不动 (本 spec §1.3 + 用户原则)
- 历史轨迹本轮不动 (除 DeviceListPanel 因共享自动流过去)
- 后端 API 不动 (positionsService / SSE 协议保持)
- 移动端深度适配 (S4.2 仅评估)
- 自动 commit / 自动 Playwright 验证 (用户标准规则)

### J. 验证 (deploy 后)

- bundle 含全部 9 个新 class (rt-primary-halo / tracking-bar / map-toolbar / mode-capsule / overview-panel / indoor-floating / realtime__indoor-overlay / dlp-filter-popover / cinematicTransition) ✓
- 三方独立验证: 大屏 IndoorView-Djal2oUT.css 仍含 `#0a0e1a` 深色 (未被误伤) ✓
- 用户截图验证: S1.5 / S2.4 / S2.5 / S2.6 / S3.1 / S3.2 / S3.3 / S3.4 / S3.5 / S4.1 各轮 ✓
- 性能: cinematic transition 顺滑 (用户感官报"流畅"), tracking 时地图静止 (DIAG 拦截器验证, 已清理诊断 patch)

### K. memory 沉淀

- `feedback_make_deploy_not_build_fe` (★★ 新增): prod 容器下 `make build-fe` 无效, 必须 `make deploy` 或 `docker compose build --no-cache`. 含 Vite Rolldown CSS 合并陷阱 (IndoorViewEmbedded CSS 在 `RealtimePositioning-*.css` 不在 `IndoorView-*.css`)

---

## DDP-S4 设备数据中台 Sprint 4 — B10 参数告警即时触发 (DDP roadmap 完结)

**时间:** 2026-05-27
**前置:** DDP-S3 完结 (commit `73d6780`)
**实施模式:** inline (主线 Opus, 5 task 顺序完成, 单 commit, ~1.5 天工作量)
**spec/plan:** `~/.claude/plans/2026-05-27-ddp-sprint4-b10-spec.md` + `~/.claude/plans/2026-05-27-ddp-sprint4-implementation.md`

### A. Sprint 4 重定位 (启动前调研后)

启动 Sprint 4 前重摸现状, 发现 memory B8/B9/B11 状态过时, 实际已 ✅:

| 编号 | memory 说 | 实际代码状态 | 来源 |
|---|---|---|---|
| **B8** dedup 严格 status=triggered | 未解决 | ✅ G-031 已解决 | `uq_alarms_active_per_device WHERE status='triggered'` 索引谓词 |
| **B9** affects_health reactor | 未解决 | ✅ G-031 R5 已解决 | `noise_engine.reevaluate_for_rule()` 376 行 + alarm_noise.py POST/PATCH/DELETE 都调用 |
| **B11** telemetry 真数据 | 仍是 Mock | ✅ 已解决 | TimescaleStore 默认启用, `device_telemetry_ts` 表 59711 行真数据 |
| **B14** 三引擎共抽象 | 未解决 | ❌ 废弃 | 三引擎语义差异大 (评估+应用 / 计算 / 触发), 强抽象产无价值的统一. 用户决策不做 |
| **B10** 参数告警仅 project 级触发 | 未解决 | ❌ 真问题 | 本 Sprint 唯一目标 |

Sprint 4 缩成 ticket-size 单一目标: B10。

### B. 新建 trigger_for_device_metric() 单点函数

`app/services/parameter_alarm_service.py`:
- 签名 `trigger_for_device_metric(device_id, metric, value, *, project_id=None, system_id=None) -> int`
- 内部: 反查 device + system + template, 找匹配 `AlarmRuleTemplateItem` (按 `device.system.alarm_template_id + product_type_id + alarm_code` 锚定), 对每条独立做阈值评估 + L1/L2 去重, 落 alarm 后调 `noise_engine.apply_to_alarm`
- 复用 `_crosses_threshold` + `ACTIVE_STATUSES` + noise 联动逻辑 (跟 project 级触发函数一致)

### C. 重构 trigger_parameter_alarms_for_project()

内部循环改成调 `trigger_for_device_metric()` 单点函数 (DRY, 消除重复 ~80 行评估/去重逻辑).

接口兼容: 返回 dict shape `{triggered, deduped, skipped}` 三 key 保留, admin endpoint 调用方零侵入. 重构后 `deduped` 计数合并入 `skipped` (单点函数内部去重决策不暴露), 这是文档化的行为微变化.

### D. devices.py:1370 嵌入点

telemetry INSERT commit 后加 try/except 包的批量 trigger:
- 失败 log warn 不抛, 防止参数告警触发 bug 影响 device upsert 主路径
- 每条 ts_row 调一次 `trigger_for_device_metric`
- 5min 兑底自动复用 `_job_health_score_all` APScheduler (现有 + 不动)

### E. 验证

- smoke `scripts/smoke_ddp_s4_b10.py` 基础 4/4 PASS (T1 import / T2 nonexistent device / T3 unknown metric / T8 接口 shape)
- 临时数据完整验证 7/7 PASS (T4 below threshold n=0 / T5 above threshold n=1 / T6 L1 dedup n2=0 / T7 SKIP no bound_event_code), 验完清理
- DDP-S2 smoke 11/11 不回归
- DDP-S3 smoke 7/7 不回归
- 接口兼容: `trigger_parameter_alarms_for_project(1)` 返 `{triggered: 0, deduped: 0, skipped: 0}` shape 正确
- make deploy: image 重 build, area.py hash host=container, beacons HTTP 200, app create OK

注: T4-T7 在干净 DB 上 SKIP 是设计 — 业务尚未配置 parameter rule item, 配置后 smoke 自动跑完整路径。

### F. B 问题状态 — Sprint 4 完结

- ✅ B10 参数告警即时触发 (telemetry 写入路径单点 + 5min `_job_health_score_all` 兑底复用)

### G. DDP roadmap 完结 ✅

| Sprint | 状态 | commit |
|---|---|---|
| S0 摸现状 + 止血 | ✅ | `9123d6e` |
| S1 字典统一 + level chain | ✅ | `44360f5` |
| S2 视图层下沉 + 业务分层 (3 阶段) | ✅ | `3bf4f54` → `40e4c3e` → `4811665` |
| S3 SSE 总线统一 + 事件名规范 | ✅ | `73d6780` |
| **S4 B10 参数告警即时触发** | ✅ | **(本 commit)** |

后续: AlarmCenterAnalytics 数据层 (alarm_facade S3 占位) 独立 ticket; 设备数据中台模块拆分 / 大屏新视觉 等业务排期决定.

### H. 不做的 (设计划界)

- B14 三引擎共抽象 (语义差异, 抽象价值低)
- Celery / 消息队列异步触发 (同步触发 <30ms 足够)
- 改 5min 调度 (现状 `_job_health_score_all` 间接兜底正确)
- 加 SSE `parameter_alarm.triggered` 事件 (alarm.new 已经覆盖)
- AlarmRuleTemplateItem 查询索引优化 (当前数据量足够, EXPLAIN 跑过没瓶颈)

### I. 文件清单

新增:
- `scripts/smoke_ddp_s4_b10.py` (~165 行)

修改:
- `app/services/parameter_alarm_service.py` (136 → 202 行, 加 trigger_for_device_metric + 重构 project 函数)
- `app/routes/devices.py:1370` 区 (+13 行 try/except 包 trigger)

---

## DDP-S3 设备数据中台 Sprint 3 — SSE 总线统一 + 事件名规范

**时间:** 2026-05-27
**前置:** DDP-S2 完结 (commit 4811665)
**实施模式:** inline (主线 Opus, 5 task 顺序完成, 单 commit)
**spec/plan:** `~/.claude/plans/2026-05-27-ddp-sprint3-sse-bus-spec.md` + `~/.claude/plans/2026-05-27-ddp-sprint3-implementation.md`

### A. 新建 event_registry.py

`app/services/event_registry.py` (~70 行):
- `EVENT_REGISTRY` dict 列 2 个当前事件 (`alarm.new` + `alarm.transition`) + payload schema (required/optional 字段)
- `validate_event(name, data)` 校验函数, 返错误描述字符串 (None=通过)
- Sprint 4 reactor 留位注释 (device.online_changed / health.score_refresh / personnel.location_update)

### B. sse_hub.publish() 加 validate hook

`app/services/sse_hub.py`:
- 加 `logger = logging.getLogger(__name__)` (module 级)
- `publish()` 调用前调 `validate_event`, 不通过则 `logger.warning + return 0` (业务不报错, 但消息不发出去)
- 软模式: 不抛异常, 不打断业务

### C. 前端 useRealtimeStream composable 新建 (121 行)

`frontend/src/composables/useRealtimeStream.js`:
- API: `useRealtimeStream(projectIdRef, { 'alarm.new': fn, 'alarm.transition': fn, '*': fn })` per-event handler dict
- 内部 EventSource 连接 + 5s 重连 + 后端 15s 心跳 + 自动 close
- `KNOWN_EVENTS` Set 跟后端 EVENT_REGISTRY 双侧白名单
- 收到不在 KNOWN_EVENTS 的事件 → `console.warn` (开发期暴露漂移)
- projectIdRef 变化自动重连; 组件卸载自动 disconnect

### D. useAlarmSSE.js 改成薄包装 (74 → 43 行)

`frontend/src/composables/useAlarmSSE.js`:
- `@deprecated` JSDoc 注释, 标记新代码用 useRealtimeStream
- 内部包成 `useRealtimeStream({'*': fn})`, 仅响应 `alarm.*` 事件触发 onChange (debounce 300ms 不变)
- backwards-compat: AlarmCenterRealtime/Overview 调用方不动
- 清理虚构的 `alarm.handled / cleared` 注释 (S3.2)

### E. OverviewScreen.vue 迁移

`frontend/src/views/OverviewScreen.vue`:
- 删除手写 EventSource 块 (line 302-339, 38 行 `let sse / connectSSE / disconnectSSE`)
- 删 `onMounted` 的 `connectSSE()` + `onUnmounted` 的 `disconnectSSE()`
- 改用 `useRealtimeStream(effectiveProjectId, { 'alarm.new': fn, 'alarm.transition': fn })`
- `effectiveProjectId = computed(() => locked.value ? null : projectId.value)` — locked 时 useRealtimeStream watch 看到 null 自动断, 解锁后重连

### F. 验证

- smoke `scripts/smoke_ddp_s3_sse.py` 7/7 PASS (T1 registry contains, T2 valid passes, T3-T5 invalid rejected, T6-T7 hub.publish 返 0/N)
- DDP-S2 smoke 11/11 不回归
- 端到端: 真实触发 `POST /api/alarms/<id>/acknowledge` → alarm 状态 triggered → acknowledged, 后端日志无 "blocked" 警告 (合法事件)
- 漂移模拟: `hub.publish('alarm.fake_event', {...})` 返 0 + 日志 `WARNING in sse_hub: SSE publish blocked: event name "alarm.fake_event" not in registry`
- 缺 required 字段模拟: `hub.publish('alarm.new', {})` 返 0 + 日志 `SSE publish blocked: event "alarm.new" missing required fields: ['id', 'device_id']`
- grep OverviewScreen.vue → 0 处 `new EventSource(` 残留
- grep useAlarmSSE.js → 0 处 `alarm.handled|alarm.cleared` 注释残留
- make deploy: image 重 build, area.py hash host=container, beacons HTTP 200, app create OK

### G. S3 问题状态

- ✅ S3.1 OverviewScreen 重复造轮子 — 删手写 EventSource, 改用 useRealtimeStream
- ✅ S3.2 useAlarmSSE 文档/代码漂移 — 清理虚构事件名注释
- ✅ S3.3 事件名注册表 — event_registry.py 落地
- ✅ S3.4 漂移事件无声 — 前 (`console.warn`) + 后 (`logger.warning`) 双侧告警

### H. 不做的 (留 Sprint 4 / 后续)

- 前端全局 emitter (方向 B): 多 view 共享 EventSource → 当前规模没问题, 未来再说
- 后端新事件类型 (`device.online_changed` 等) — Sprint 4 reactor 加, 在 event_registry.py + useRealtimeStream.js KNOWN_EVENTS 双侧同步
- sse_hub 多 worker 化 (Redis pub-sub) — 单 worker 部署足够, 不预设
- telemetry stream 跟 realtime 合并 — 语义/频率差 1000 倍, 永不做

### I. 文件清单

新增:
- `app/services/event_registry.py` (~70 行)
- `frontend/src/composables/useRealtimeStream.js` (121 行)
- `scripts/smoke_ddp_s3_sse.py` (78 行)

修改:
- `app/services/sse_hub.py` (67 → 78 行, +logger +validate hook)
- `frontend/src/composables/useAlarmSSE.js` (74 → 43 行, 改包装)
- `frontend/src/views/OverviewScreen.vue` (line 302-339 删 + 顶部加 import + locked 后加 useRealtimeStream 调用)

### J. 续作下一步

Sprint 4 — 规则引擎抽象 + reactor (B8/B9/B10/B11/B14) + telemetry 真数据. Sprint 3 的 event_registry 框架是 Sprint 4 加新事件 (device.online_changed / health.score_refresh / personnel.location_update) 的前置: 后端 publish 自动走 validate, 前端 useRealtimeStream KNOWN_EVENTS 同步加项即可.

---

## DDP-S2 设备数据中台 Sprint 2 阶段 3 — 前端透传 + AlarmRule cleanup + 完结

**时间:** 2026-05-27
**前置:** Sprint 2 阶段 2 (commit 40e4c3e)
**实施模式:** inline (主线 Opus 连续, task 9-13 顺序完成, 本次 Sprint 2 完结)

### A. 前端 DeviceDetailDrawer.vue viewMode prop (Task 9)

`frontend/src/components/DeviceDetailDrawer.vue` (2277 行):

- 新增 `viewMode: { type: String, default: 'user' }` prop
- `_fetchAlarms()` 调 `/api/devices/<id>/alarm-summary` 时透传 `view_mode={user|admin}` query param
- 告警 tab 每条 code 渲染时, 若 `c.is_in_dict === false` 显示橙色 "字典外" 标识 (admin 模式才可见)
- 新 CSS `.dict-out-chip` (color #92400e on #fef3c7 with #f59e0b border) 一致跟 level-chip 风格

### B. 父 view 透传 (Task 10)

| 父 view | 抽屉 view-mode prop | /api/devices view_mode 参数 |
|---|---|---|
| `DeviceCenterList.vue` (前台 - 我的项目) | `user` | `user` (显式) |
| `Devices.vue` (后台 - 系统管理) | `admin` | `admin` (admin 视 pending 设备) |

### C. AlarmRule legacy cleanup (Task 11)

memory G-030 (2026-05-20) 已确认 `/api/alarm-rules` GET/PUT 0 调用. Sprint 2 阶段 3 安全 drop:

| 文件 | 改动 |
|---|---|
| `app/models/alarm.py:189-217` | 删除 `class AlarmRule(db.Model)` (-30 行), 替换为 DDP-S2 注释 |
| `app/models/__init__.py:12, 40` | import + `__all__` 移除 `AlarmRule` |
| `app/__init__.py:40` | import 移除 `AlarmRule` |
| `app/__init__.py:666-672` | `AlarmRule.__table__.create()` 改为 `DROP TABLE IF EXISTS alarm_rules` migration + 注释 |
| `app/__init__.py:1019` | 老注释 "alarm_rules 表不动" 改为 "已 DROP, G-030 0 调用确认" |

部署后服务器日志: `[migrate] DDP-S2: dropped legacy alarm_rules table`
DB 验证: `\dt alarm_rules` → `Did not find any relation named "alarm_rules"` ✅

### D. EXPLAIN ANALYZE 性能验证 (Task 12)

list_alarms user 视角的 EXISTS 字典锚子查询 EXPLAIN:

```
Sort Key: alarms.updated_at DESC
Sort Method: quicksort  Memory: 28kB
Seq Scan on alarms  (rows=11 width=303) (actual time=0.064..0.076 rows=14)
SubPlan 1: Seq Scan on driver_alarm_codes dac (rows=30 actual time=0.008..0.015)
SubPlan 2: Seq Scan on alarm_codes ac (rows=30 actual time=0.006..0.008)
Planning Time: 4.211 ms
Execution Time: 0.259 ms
```

**结果**: 远低于 spec §7.2 上限 (5ms 增量, 200ms 列表). 当前数据量 (alarms ~15 行) Seq Scan 已最优, 不需要加索引. 已有索引 `idx_alarms_status_created` / `idx_alarms_visible` / `idx_alarms_device_created` / `idx_alarms_system_created` 充足应对数据量增长.

driver_alarm_codes 有 `uq_driver_alarm_code_version` 覆盖 (driver_version_id, code), 字典锚 EXISTS 走 unique 索引高效.

### E. 前端 build + deploy 验证

- `make build-fe` host docker run node:20-slim, 输出新 dist `DeviceDetailDrawer-Bjax-Vtf.js` (35KB)
- `make deploy` rebuild image (dist baked-in), container 容器内 dist 跟 host 对齐
- smoke 11/11 PASS (T1-T11 全过)
- area.py hash host=container, beacons HTTP 200, app create OK

### F. Sprint 2 完结 B 问题状态

| 编号 | 问题 | 状态 |
|---|---|---|
| B5 | 前台未过滤 suppressed_by/affects_health | ✅ 解决 (alarm_facade._apply_user_filters + 4 facade view_mode 透传) |
| B12 | 字典外野告警显示一致 | ✅ 解决 (admin 见全 + is_in_dict=false 标识, user 锚字典) |
| B13 | 时间窗口标准化 | ✅ 部分 (top_alarm_devices/online_trend hours 必传; alarm_stats 保留 24h+7d 形状兼容前端不动) |

Sprint 4 待续 (规则引擎 + reactor + telemetry 真数据):
- B8 dedup 严格匹配 status=triggered
- B9 affects_health 改规则后历史告警重算
- B10 参数告警只在 project 级评分触发
- B11 device_telemetry_ts 接真数据
- B14 三规则引擎共抽象

Sprint 3 待续: SSE 事件总线统一 + 事件名规范.

### G. Sprint 2 总账 (3 commit)

| commit | 阶段 | 改动 |
|---|---|---|
| `3bf4f54` | 阶段 1 (task 1-3) | alarm_facade.py 新建 + alarms.py 908→493 |
| `40e4c3e` | 阶段 2 (task 4-8) | device/personnel facade + 9 endpoint 迁移 |
| (本 commit) | 阶段 3 (task 9-13) | 前端 viewMode prop + 字典外 badge + AlarmRule drop + EXPLAIN 验证 |

净影响:
- 新增 3 个 facade 文件 (alarm 673 / device 295 / personnel 110 = 1078 行)
- 删除 alarm_rules 表 + AlarmRule 模型 (~30 行 + DB 表)
- alarms.py 减少 415 行 (5 handler 下沉)
- device_stats.py 减少 94 行 (-53%, 5 handler 全下沉)
- 前端 1 通用组件 + 2 父 view 加 view_mode 透传

### H. 跳过的项 (设计决策, 已记入 spec §6.4 / changelog 各阶段)

- **health_facade.py 不建** — health_calculator.py 已是 facade 风格, 健康度无业务分层差异. spec §4.3 标记"薄包一层", 实施评估 YAGNI.
- **/api/topology/canvas 不动** — 独立子系统 (TopologyCanvas/Node/Link), 不是 view-mode 概念.
- **/api/overview/kpi-cards 不动** — 已是 alarm_stats + device_stats 组合调用, sub-call 已走 facade.
- **/api/overview/health 不动** — 已直接调 health_calculator.compute_project_score.
- **AlarmCenterAnalytics Analytics 数据层** — spec §6.4 推迟到独立 ticket, alarm_facade.py 文件末尾留 S3 占位注释.

### I. 文件清单

阶段 3 改动:
- `app/models/alarm.py` (删 AlarmRule 30 行)
- `app/models/__init__.py` (import + __all__ 移 AlarmRule)
- `app/__init__.py` (DROP TABLE migration + 注释)
- `frontend/src/components/DeviceDetailDrawer.vue` (viewMode prop + 字典外 badge + CSS)
- `frontend/src/views/DeviceCenterList.vue` (view-mode="user" prop + 显式 view_mode 参数)
- `frontend/src/views/Devices.vue` (view-mode="admin" prop + view_mode 参数)

---

## DDP-S2 设备数据中台 Sprint 2 阶段 2 — device/personnel facade + 7 endpoint 迁移

**时间:** 2026-05-27
**前置:** Sprint 2 阶段 1 (commit 3bf4f54)
**实施模式:** inline (主线 Opus 连续, plan task 4-8 顺序完成, 本次提交阶段 2)

### A. 新建 facade

| 文件 | 行数 | 公开函数 |
|---|---|---|
| `app/services/device_facade.py` | 295 | list_devices / device_detail / device_stats / online_trend / devices_by_type / devices_by_system / alarms_by_device_type (7 函数) |
| `app/services/personnel_facade.py` | 110 | list_personnel / personnel_stats (2 函数) |

**view_mode 语义** (跟 alarm_facade 一致, 都默认 'user'):
- `device_facade`: user 隐藏 status='pending' 待配对设备 + 软删; admin 含 pending, 仍隐藏软删
- `personnel_facade`: user 隐藏 status='leave' 离职人员 + 软删; admin 含离职, 仍隐藏软删
- 二者都默认 `view_mode='user'`, 跟 spec §3.2 + 业务原则一致

### B. health_facade.py 决策: **跳过** (YAGNI)

spec §4.3 原计划薄包一层 health_calculator.py. 实施时评估:
- 现有 `app/services/health_calculator.py` 已经是 service 风格, 暴露 compute_project_score / compute_system_score / compute_device_score
- 健康度计算前后台**无业务分层差异** (`view_mode` 是 no-op)
- 加一层包装只增加间接性, 不产生业务价值

决策: 不创建 health_facade.py. `health_calculator` 直接作为健康度 facade. 后续 ticket 如需统一 API 入口再加 (Sprint 3+).

### C. 路由迁移 (7 个 handler)

| Endpoint | 旧实现位置 | 现状 |
|---|---|---|
| `GET /api/devices` | devices.py:103-194 (90 行) | 非 edge_gateway 分支调 device_facade.list_devices; edge 路径保留 (G-017 Q1 特殊) |
| `GET /api/devices/<id>` | devices.py:199-207 | 调 device_facade.device_detail |
| `GET /api/devices/stats` | device_stats.py:50-58 | 调 device_facade.device_stats |
| `GET /api/devices/online-trend` | device_stats.py:61-76 | 调 device_facade.online_trend |
| `GET /api/devices/by-type-stats` | device_stats.py:79-95 | 调 device_facade.devices_by_type |
| `GET /api/devices/by-system-stats` | device_stats.py:98-118 | 调 device_facade.devices_by_system |
| `GET /api/alarms/by-device-type-stats` | device_stats.py:124-176 | 调 device_facade.alarms_by_device_type (跨 alarms+devices 聚合, 复用 alarm_facade._apply_user_filters 字典锚) |
| `GET /api/personnel` | personnel.py:88-108 | 调 personnel_facade.list_personnel |
| `GET /api/overview/top-alarms/<pid>` | health.py:665-730 | 调 alarm_facade.top_alarm_devices (跨 facade 路径) |

**device_stats.py 178 → 84 行** (-53%), `personnel.py:88-108` 20 行 → 18 行薄 wrapper.

### D. 不动 topology + overview/kpi-cards + project_health

| Endpoint | 不动原因 |
|---|---|
| `/api/topology/canvas/<pid>` | TopologyCanvas/Node/Link 独立子系统, 不是 view-mode 概念, 跟 spec §4.2 device_topology 语义不匹配 |
| `/api/overview/kpi-cards/<pid>` | 已是 alarm_stats + device_stats 的组合, 当前 handler 就是聚合调, 内部 sub-call 已走 facade |
| `/api/overview/health/<pid>` (project_health) | 已直接调 health_calculator.compute_project_score, 是事实 facade 路径 |
| `/api/health/history` | 直接查 HealthScoreHistory hypertable, 极简, 无业务分层 |

### E. 验证

- smoke `scripts/smoke_ddp_s2_facade.py` 11/11 PASS (T9 device admin=40/user=39, T10 KPI shape, T11 device_detail)
- curl `/api/devices?view_mode=user` len=39, `view_mode=admin` len=40 (1 pending 设备被前台过滤)
- curl `/api/devices/stats?project_id=1` total=39 online=0 rate=0.0 (符合数据库实际状态)
- curl `/api/devices/by-type-stats?project_id=1` 9 个类型分布
- curl `/api/alarms/by-device-type-stats?project_id=1&hours=168` total_alarms=12 across types
- curl `/api/overview/top-alarms/1?hours=168&limit=3` user/admin first count=2 一致 (字典外野告警都不在 top)
- curl `/api/personnel?view_mode=user|admin` len=13 (13 人全 active, 无 leave, user/admin 一致)
- make deploy: image 重 build, hash host=container 6 文件全对齐, app create OK, beacons HTTP 200

### F. B 问题进展

- ✅ B5 (前台过滤 suppressed/affects_health) — alarm 链路 + 跨 device 类型告警分布 解决
- ✅ B12 (字典锚) — admin 见全 + 标识 / user 锚字典
- ⏳ B13 (时间窗口标准化) — top_alarm_devices/online_trend hours 必传, alarm_stats 保留 24h+7d 形状兼容

### G. 不做的 (留阶段 3)

- DeviceDetailDrawer.vue viewMode prop 透传 — Task 9
- DeviceCenterList/Devices.vue 父 view 透传 + 字典外 badge — Task 10
- AlarmRule 旧扁平模型 drop — Task 11
- EXPLAIN ANALYZE + 索引检查 — Task 12

### H. 文件清单

新增:
- `app/services/device_facade.py` (295 行)
- `app/services/personnel_facade.py` (110 行)

修改:
- `app/routes/devices.py` (2299 → 2317 行, 净 +18, normal 路径下沉但 edge_gateway 分支保留)
- `app/routes/device_stats.py` (178 → 84 行, -53%)
- `app/routes/health.py` (936 → 893 行, overview_top_alarms 65 行 → 22 行)
- `app/routes/personnel.py` (209 → 207 行, list_personnel 下沉)

### I. 续作下一步

阶段 3 plan task 9-13: DeviceDetailDrawer viewMode prop + 2 父 view 透传 + 字典外 badge + AlarmRule cleanup + EXPLAIN + 最终总结 changelog. 估 1 周.

---

## DDP-S2 设备数据中台 Sprint 2 阶段 1 — alarm_facade 下沉 + alarms.py 5 handler 迁移

**时间:** 2026-05-27
**触发:** DDP-S1 完成后, 用户启动 Sprint 2 视图层下沉. 11 view 散布 SQL 在 10+ handler, 同指标在不同 view 因过滤/窗口不一致, 业务分层原则 (前台过滤 / 后台原始) 未落地.
**前置:** DDP-S1 (commit 44360f5), spec `~/.claude/plans/2026-05-26-ddp-sprint2-view-layer-spec.md` + plan `~/.claude/plans/2026-05-27-ddp-sprint2-implementation.md`
**实施模式:** inline (主线 Opus 一把梭, plan 13 task 拆分, 本次提交完成 task 1-3 = 阶段 1, 剩余 task 4-13 留下一阶段)

### A. 新建 alarm_facade.py (673 行, 公开 4 函数)

| 函数 | 用途 | view_mode 行为 |
|---|---|---|
| `list_alarms(project_id, view_mode, **filters)` | 告警列表分页 | user: 加 suppressed/affects_health/字典锚 三过滤 |
| `alarm_stats(project_id, view_mode, *, area_id=None)` | 5 态计数 + 24h/7d 趋势 + 设备健康分布 | user: 加三过滤 |
| `top_alarm_devices(project_id, view_mode, *, hours, limit)` | Top N 故障设备 | user: 加三过滤; hours 必传无默认 (B13) |
| `device_alarm_summary(device_id, view_mode, *, since)` | 单设备告警 codes 分组 | admin: 字典码 ∪ 实例码, 每组加 `is_in_dict` 标识 (B12); user: 严格锚字典 |
| `handle_alarm_transition(alarm_id, action, user_id, payload)` | 5 态状态机操作 | 不分 view_mode (mutation) |

**关键设计**:
- `_apply_user_filters(query)` 内部 helper, 三过滤一次性套上 (DRY)
- `_in_dict_subquery()` 用 SQLAlchemy ORM `exists().where(...)` (避 text() bindparams 坑, [[feedback_sqlalchemy_text_json]])
- 公开签名全部 `*` 强制 kwarg, 防顺序错位
- `VIEW_USER` / `VIEW_ADMIN` 常量
- 文件末尾留 Analytics S3 占位注释

### B. alarms.py 5 handler 全部下沉 (908 → 493 行, -415)

| handler | 改动 |
|---|---|
| `GET /api/alarms` | 调 alarm_facade.list_alarms, system_ids/status 参数解析保留在 route 层 |
| `GET /api/alarms/stats` | 调 alarm_facade.alarm_stats |
| `GET /api/devices/<id>/alarm-summary` | 调 alarm_facade.device_alarm_summary, 加 view_mode query param |
| `POST /api/alarms/<id>/handle` (legacy) | 走 _do_alarm_transition 薄 wrapper |
| `_do_alarm_transition(aid, action)` | 改成调 alarm_facade.handle_alarm_transition |
| `POST /api/alarms/<id>/{acknowledge,start,resolve,close,ignore}` 5 个 | 不动 (调 _do_alarm_transition) |

删除 alarms.py 的死代码: `_TRANSITION_RULES` / `_apply_alarm_transition` / `_publish_alarm_transition` (共 ~96 行), 全部迁到 facade。

### C. view_mode 默认值业务后果

所有调 `/api/alarms*` 没传 `view_mode` 的前端 view 现在默认拿 **user 视角** (过滤后)。grep 确认:
- ✅ 前台 AlarmCenterRealtime/History/Overview/Detail/ProjectOverview/IndoorViewEmbedded/HistoryIndoorView → 都符合 user 期望
- ✅ Devices.vue (admin 用) 不调 /api/alarms (只调 /api/devices), 无影响, Sprint 2 阶段 2 再处理 /api/devices 时统一加 view_mode=admin

### D. 验证

- smoke: `scripts/smoke_ddp_s2_facade.py` 8/8 PASS (T1: admin total>=user; T2: user 无 suppressed_by; T3: user 无 affects_health=False; T4: alarm_stats shape; T5: admin pending>=user; T6: top_alarm_devices 返 list; T7: admin 有 is_in_dict 字段; T8: admin codes>=user codes)
- curl 真实 endpoint: `/api/alarms?view_mode=user` total=14, `view_mode=admin` total=15 (1 条被过滤)
- curl `/api/devices/10844/alarm-summary?view_mode=admin` codes=2, is_in_dict=False x 2 (字典外野告警暴露给 admin 工作)
- curl `/api/devices/10844/alarm-summary?view_mode=user` codes=0 (该 device alarm_type 全在字典外, user 严格锚)
- make deploy: image 重 build, area.py hash host=container, beacons API HTTP 200

### E. B 问题状态

- ✅ B5 (前台过滤 suppressed/affects_health) — 阶段 1 解决 (alarm 链路)
- ✅ B12 (字典外野告警显示一致) — 阶段 1 解决 (admin 见全, user 锚字典)
- ⏳ B13 (时间窗口标准化) — 阶段 1 部分 (top_alarm_devices `hours` 必传, alarm_stats 仍 hardcoded 24h+7d 保持响应形状兼容)
- ⏳ B5 device 链路 / overview /api/overview/top-alarms / etc — 阶段 2 (Task 4-8) 解决
- ⏳ AlarmRule 旧扁平清理 — 阶段 2 (Task 11) 解决

### F. 不做的 (留阶段 2/3)

- device_facade.py / health_facade.py / personnel_facade.py — Task 4-8
- /api/overview/top-alarms /api/overview/kpi-cards 迁 facade — Task 6-7
- DeviceDetailDrawer.vue viewMode prop 透传 — Task 9-10
- AlarmRule 旧扁平模型 drop — Task 11
- EXPLAIN ANALYZE + 索引 — Task 12
- 用户可配置时间窗口 / SSE 总线统一 / 规则引擎抽象 — Sprint 3/4

### G. 文件清单

新增:
- `app/services/alarm_facade.py` (673 行, 略超 spec 600 行约束, 主要是 device_alarm_summary 195 行复杂逻辑)
- `scripts/smoke_ddp_s2_facade.py` (140 行)

修改:
- `app/routes/alarms.py` (908 → 493 行)

### H. 续作下一步

阶段 2 plan task 4-8: 建 device/health/personnel facade + 迁 /api/devices / /api/overview/* / /api/personnel handler. 估 1-1.5 周.

---

## DDP-S1 设备数据中台 Sprint 1 — 字典统一 + Level Chain 接通 (方案 C)

**时间:** 2026-05-26
**触发:** DDP-S0 完成后, 用户启动 Sprint 1 字典统一. 摸现状发现 level chain 五处独立断裂 (spec §1.2), 致系统级 level override 业务 100% 不生效.
**前置:** DDP-S0 (commit 9123d6e), spec `~/.claude/plans/2026-05-26-ddp-sprint1-dict-unification-spec.md` + plan `~/.claude/plans/2026-05-26-ddp-sprint1-dict-unification-plan.md`
**实施模式:** subagent-driven (Phase 1/2/3 各派 1 个 Sonnet implementer + 主线 review diff), 大幅偏离 skill 默认每 task 1+2 reviewer 模式

### A. 后端 Chain 接通 (Phase 1) — 方案 C 落地

**关键 spec 修订**: 原 spec 假设 `Alarm.level` 是已有字段 (基于误读 alarm.py:12, 实际是 AlarmCode.level). subagent 实施时发现 Alarm 类**本无 level 字段**, 自行加 schema + migration. **用户决策方案 C** 回退 schema, 复用已有 `severity_at_create` 字段作为告警等级权威源, 完全不动 schema. spec §12 已记录修订.

| 位置 | 改动 |
|---|---|
| `app/routes/alarms.py:_resolve_alarm_metadata` | 返 4 元组 `(level, category, name, standard_code)`, 4 层 chain — template_item.level → dac.level → alarm_codes.level → 'medium' |
| `app/routes/alarms.py:batch_report_alarms` INSERT | `severity_at_create=alarm_level` (不加 level 字段, 方案 C) |
| `app/services/parameter_alarm_service.py` INSERT | 同上, severity_at_create=rule.level |
| `app/models/alarm.py:Alarm.to_dict()` | level 移主 dict 改读 `self.severity_at_create or 'medium'` |

### B. 数据迁移 (Phase 2)

| 脚本 | 影响 | 用途 |
|---|---|---|
| `scripts/ddp_s1_dac_inherit_from_std.py --commit` | 30 行 COMMITTED | dac 从 alarm_codes 继承 level/category (V_GJZT_* / MNB_GJZT_* 系列) |
| `scripts/ddp_s1_severity_backfill.py --dry-run` | 0 候选 | 跳过 (severity_at_create 历史已 ~100% 有值, 无需 backfill) |

DB snapshot: `/root/backup_dac_pre_m1_20260526_1542.sql.gz`

### C. 字典维护 UI 增强 (Phase 3 + DriverAlarmCodeDict.vue)

- level / category 列 只读 → select 编辑 (调 `/api/driver_alarm_codes/<id>` PATCH)
- `onMapChange` 选 standard_code 时联动继承 alarm_codes 的 level/category, 静默无 confirm

### D. 设备详情抽屉 level chip (Phase 3 + DeviceDetailDrawer.vue)

告警 tab v2 每行 alarm-row-name 后插 level chip + CSS (.level-critical/.level-high/.level-medium/.level-low). 后端 `alarm_summary` 已返 level, 仅前端补显示.

### E. Bug 修复 — 全局色板统一

用户验收发现告警中心 medium=橙 / low 在 Realtime=绿 / History=蓝 三套色板割裂, 跟 AlarmRuleTemplates/DriverAlarmCodeDict 的 level-* 色板 (红/橙/蓝/绿) 不一致. 改 AlarmCenterRealtime/History/Detail 3 个 view 的 sev-* CSS 共 8 处:
- `sev-medium` #f59e0b/#b45309 → #1d4ed8 (蓝)
- `sev-low` #3b82f6/#10b981/#047857 → #15803d (绿)

整个项目色板现在统一红/橙/蓝/绿.

### F. 自动受益 (无代码)

- AlarmRuleTemplates 主 templates tab 显示的 `level_default` / `category_default` 不再永远 NULL
- HealthRules.vue "参与算分的告警类型" 列表有完整等级标签
- 告警中心 5 视图自动用上新 level (来自 severity_at_create)

### G. 验证

- smoke: `scripts/smoke_ddp_s1_level_chain.py` 13 PASS / 0 FAIL
- chunk 验真: container & curl :5003 md5 一致, 改动入 dist
- 用户截图验收: 颜色 + 抽屉编辑 + 联动 全过

### H. 不做的 (留后续 Sprint)

- B5 前台默认过滤 suppressed_by/affects_health → Sprint 2 视图层
- B12 字典外野告警隐藏决策 → Sprint 2
- B9 改规则后历史告警重算 reactor → Sprint 4 (固化语义有意为之)
- B11 device_telemetry_ts 接真数据 → Sprint 4

### I. Sprint 1 完成后状态

- ✅ B4 字典 fallback 不传 level — 解决
- ✅ B7 字典三表 level/category 不同步 — 解决
- ✅ B8 (dedup) / B9 / B10 / B11 / B13 / B14 留 Sprint 2/4


## DDP-S0 设备数据中台准备 — 重构残留清理 + B1/B3 止血

**时间:** 2026-05-26
**触发:** 用户启动「设备数据中台」工作流. Sprint 0 = 摸清现状 + 清理重构前死代码 + 修两个生产 bug, 为后续 Sprint 1 字典中台铺路.
**前置:** v0.6 告警中心已上线 (2026-05-22), 角色 Dashboard 看板早已废弃但代码 + 路由残留, 老菜单结构也未清.

### A. B1 修复 — ProjectOverview.vue 用废弃 status 致首屏 0/空 (4 天潜伏)

**症状:**
- 首屏 "未处理告警" 卡片永远显示 0
- "最近告警" 列表永远空
- 自 v0.6 (2026-05-22) 部署后 4 天, 用户首屏直接看到坏页, 无人察觉

**根因:** v0.6 把老 `pending/handled` 状态机迁成 5 态 `triggered/acknowledged/processing/resolved/closed` + `ignored` 旁路. `Alarm.to_dict()` 输出新状态, 但 `list_alarms()` 接收 `?status=` 参数走严格 `Alarm.status.in_(statuses)` 匹配 (无兼容层), `ProjectOverview.vue:157` 仍用 `?status=pending` → 永远 0 条.

**修复 (3 处):**
- `frontend/src/views/ProjectOverview.vue:157` — `?status=pending` → `?real_time=1` (语义对齐: 活跃告警 = triggered/ack/processing)
- `frontend/src/views/ProjectOverview.vue:142` — `alarmStatusClass` 老 3 态 → 新 6 态映射
- `frontend/src/views/ProjectOverview.vue:145` — `alarmStatusLabel` 同上 (中文 label: 未处理/已确认/处理中/已恢复/已关闭/已忽略)

### B. B3 修复 — OverviewScreen.vue 大屏 SSE 事件名错位

**症状:** 「项目总览(新) NEW」大屏在告警 ack/resolve/close 时不自动刷新, 只有新告警 (alarm.new) 才刷.

**根因:** 后端只发两个事件 `alarm.new` 和 `alarm.transition` ([alarms.py:683,842]), 但 `OverviewScreen.vue:321` 监听的是 `alarm.handled` + `alarm.cleared` (已淘汰的老事件名), 状态流转事件永远不触发刷新.

**修复:**
- `frontend/src/views/OverviewScreen.vue:321` — `alarm.handled || alarm.cleared` 合并为 `alarm.transition`

**注:** `AlarmCenterOverview.vue` / `AlarmCenterRealtime.vue` 等走 `useAlarmSSE.js` 前缀匹配 `alarm.*` 不受影响. 只有 OverviewScreen 这一个用原生 EventSource 精确匹配的页面受影响.

### C. 重构残留清理 (8 文件 + 2 路由)

**用户决策:** 5 个角色 Dashboard (Operator/Service/Admin/Fire/默认 fallback) 早已废弃, 新菜单结构里完全不存在, 代码 + router 残留只会污染中台改造工作.

**删除文件 (8):**

| 文件 | 行数 | 删除理由 |
|---|---|---|
| `frontend/src/views/Dashboard.vue` | 100 | 默认 fallback 看板 |
| `frontend/src/views/DashboardOperator.vue` | 691 | 运营单位看板 |
| `frontend/src/views/DashboardService.vue` | 812 | 服务单位看板 |
| `frontend/src/views/DashboardAdmin.vue` | 708 | 管理员看板 |
| `frontend/src/views/DashboardFire.vue` | 884 | 消防单位看板 (顺带解决 B2: status=handled 老 status 错位) |
| `frontend/src/views/DashboardRouter.vue` | - | role-based 分发器 |
| `frontend/src/views/DeviceBindings.vue` | - | 独立设备绑定页. ⚠️ 后端 API `/api/device-bindings` 由 `OrgTreeTab.vue` (项目信息→组织构建 tab) 继续在用, **API 保留** |
| `frontend/src/views/FloorBatchWizard.vue.bak` | - | `.bak` 备份残留 |

**删除 router 条目 (2):**
- `frontend/src/router/index.js:41` — `{ path: 'dashboard', ... DashboardRouter.vue ... }`
- `frontend/src/router/index.js:46` — `{ path: 'device-bindings', ... DeviceBindings.vue ... }`

**保留的兼容 redirect** (用户决策不动): `/system-topology` / `/personnel-locations` / `/pending-devices` / `/my-project/*` 共 8 条, 防老书签 404.

### D. 部署与验证

**部署:** `make deploy` — vite build + docker image rebuild + 容器重启 + smoke 通过.

**chunk 级验真:**
- 容器内 `assets/` 已无 `Dashboard*.js` / `DeviceBindings.js` chunk ✅
- `OverviewScreen-apHVnpFN.js` 含 `alarm.transition` + 不含 `alarm.handled`/`alarm.cleared` ✅
- `ProjectOverview-BEl3gWQ_.js` 含 `real_time=1` + 不含 `status=pending` ✅
- host vs container vs `curl :5003/` 三方 md5: container & curl 一致 (host dist 是 build 中间产物不参与部署)

**用户验收:** 截图反馈通过.

### E. 同一会话其它产出 (未落代码, 备 Sprint 1 用)

会话花大量篇幅做了完整告警链路盘点 (驱动→网关→平台→存储→规则→消费方), 形成:
- 14 条 B 编号问题清单 (B1/B3 本次已修, B2 随 DashboardFire 删除消失, B4-B14 留 Sprint 1+)
- 数据中台 4 范围边界 (字典 / 视图层 / SSE / 规则引擎) 已与用户对齐, 串行节奏: 字典 → 视图 → SSE → 规则
- 11 个 view (项目总览新+老/告警中心 5/设备中心 4/定位地图/大屏) 的数据源逐文件对账表
- 设备详情抽屉告警 tab v2 已发现是按驱动字典锚定 (字典外野告警在抽屉隐藏, 告警中心可见) — 待 Sprint 1 决策
- 字典 3 表 (alarm_codes/driver_alarm_codes/alarm_rule_template_items) 的 level/category 不同步现状

### F. Sprint 1 (数据中台 — 字典统一) 待办

- 后端 0 调用 endpoint / 0 引用 model 扫除 (含 `AlarmRule` 旧扁平模型)
- B4/B7 字典三表收敛 + level/category 权威源
- driver_xml 入库时补 level + admin UI 在驱动仓库或告警规则页增加字典编辑入口
- 决策: 字典外野告警在设备视角是否隐藏 (B12)


## LM-003 定位地图线路收尾 (孤儿备份 drop + 三项未闭环项结论 + 室内楼层 bug 移交定位引擎方案)

**时间:** 2026-05-26
**触发:** 用户回到 LM 线路检查是否遗漏, 顺带把抽屉数据来源调查结论也敲定 (告警字段错位另起 ticket)
**前置:** LM-001 (前端重构) + LM-002 (孤儿清理 + 三层约束 + 天空融合 + 基准层叠加) 均已上线验收

### A. 孤儿备份表清理 (执行)

- `personnel_orphan_backup_20260525` (70 行) **已 DROP** ✅
- spec §5.4 写「保留 90 天」与 changelog 写「1 周观察后清理」不一致, 用户裁决: **现场 drop, 无用**
- 验证: `\dt personnel_orphan*` 返回 "Did not find any relation"

### B. 三项未闭环项官方结论

| 项 | 结论 | 备注 |
|---|---|---|
| 立体 marker 浅色底配色 | **不再调整** | 用户 5/25 截图验收 OK |
| 中键拖动旋转 (无中键的笔记本) | **不考虑** | 不加触摸板备选交互 |
| `/api/map-data` 接口 | **保留, 不下线**; 后续定位引擎落地时一并废 + 重做 | 实查只剩 `PatrolRoutes.vue:897` 在用, 巡更模块也要重做废掉, 一并规划 |

### C. 区域 10 双击进室内 bug (移交定位引擎方案)

**现象:** 用户在「真实图纸区域」(area_id=10, 8 个楼层 + 全有 SVG 图纸) 双击未触发室内楼层显示

**调研结论:**
- `floors[].rulerData` 是 JSON null (DB 实查 ruler_data::text = 'null'), `cropPolygon/_imgW/_imgH` 全 undefined
- 代码走 「无 polygon」 fallback 分支, fpDiv.backgroundImage 仍设, floorPlanVisible=true 应可见整张方块图
- **理论可见, 实测不可见** — 前端某环节断了 (CSS 时序 / div 定位 / SVG 加载) 未精确定位

**处置:** **不修补** — 这块整体要在定位引擎方案里重做 (室内 markers 渲染 + 数据通道一起), 单独修一次过两天又要重写, 浪费

### D. DeviceDetailPanel (3-tab 抽屉) 调研结论 — 移交独立 ticket

抽屉里「实时 / 历史 / 告警」3 tab 的数据来源:

| Tab | API | 数据源 | 状态 |
|---|---|---|---|
| 实时 | `/api/devices/<id>/telemetry/latest` | TimescaleStore.latest → `device_param_values` | ✅ 真实数据 |
| 历史 | `/api/devices/<id>/telemetry/history` | TimescaleStore.query → `device_telemetry_ts` (TimescaleDB hypertable) | ✅ 接时序库, 但 device_telemetry_ts **2026-05-23 才上线写入逻辑** + UI 只到 7d 上限 → 「30 天」是 UI 限制 + 历史缺数据双因素 |
| 告警 | `/api/alarms?device_id=X&real_time=1` | `alarms` 表 | ⚠️ **显示字段错位**: 抽屉用 `a.alarm_type` (raw code `V_GJZT_ZBGJ`) 而非 `a.alarm_name` (中文名 `驻波告警`); 跟设备列表抽屉 `alarm-summary` API 也不一致 |

**用户决定:** 告警问题**本次会话暂不解决**, 等独立 ticket. 已知差异 + 修复建议: 见会话记录, 备忘 [[device_detail_panel_alarm_inconsistency]] (本次会话未落地, 后续重启此事时新增).

### E. LM 线路完整收尾状态

✅ **已闭环**:
- LM-001 (阶段 1 前端重构)
- LM-002 (阶段 2/3 + 天空融合 + 基准层叠加)
- 备份表 drop
- 三项未闭环项结论
- DeviceDetailPanel 数据源调研

⏳ **明确移交后续 sprint (定位引擎规划)**:
- 室内楼层 markers 真实数据接入
- 区域 10 双击 bug
- `/api/map-data` 废+重做
- 巡更模块重做
- 实时位置推流通道设计

⏳ **明确移交独立 ticket**:
- DeviceDetailPanel 告警字段错位 (alarm_type → alarm_name)
- DeviceDetailPanel ↔ DeviceDetailDrawer 告警 API 视角不一致

### F. 下一会话接续入口

**触发词:** 用户在新会话开头说 "继续定位引擎规划" 或类似, Claude 应:
1. 加载 memory [[project_location_engine_planning]] 拿规划骨架
2. 加载 memory [[project_pending_features]] 复核「室内 markers / 巡更重做」两条
3. 进入 `superpowers:brainstorming` 探索方案 (后端推流通道 + 数据模型 + Mock 阶段策略)
4. 不要重新调研 LM-001/002/003 的实施细节 — 已封存

---

## ST-001 设备中心 / 系统拓扑接入(复用大屏 X6 + 浅色版 + scope 独立化)

**时间:** 2026-05-26
**触发:** 用户提需求把大屏的「系统拓扑模式」展示页加到设备中心, 大屏端保留不变
**前置:** OverviewScreen.vue + TopologyView.vue (大屏 X6 拓扑, 1422 行) 已落地

### 决策矩阵 (用户签字)

| # | 决策点 | 选定方案 |
|---|---|---|
| D1 | 入口 | 设备中心 children, 顺序 概览 → 系统拓扑 → 列表 → 看板 |
| D2 | 拓扑实现 | 复用大屏 TopologyView.vue (X6) |
| D3 | 大屏端 | 保留, 完全不动 |
| D4 | 设备中心端 | 复制成独立浅色版 TopologyViewLight.vue (文件分叉) |
| D5 | projectId 来源 | useProjectStore().currentProjectId (与其它设备中心页一致) |
| D6 | 旧 /system-topology 顶层 | 删除 + redirect 到 /device-center/topology |
| D7 | 双击进二级行为 | 维持「仅近端机」原逻辑, 但用 click 流自识别绕开 X6 dblclick |
| D8 | 演示模式按钮 | 设备中心去掉, 大屏保留 |
| D9 | canvas 数据独立 | 后端加 scope 字段 (big-screen / device-center) |

### A. Phase 1 — 路由 + 菜单 + 占位页

- 新建 `frontend/src/views/DeviceCenterTopology.vue` (Phase 1 占位)
- `frontend/src/router/index.js`:
  - device-center children 加 `topology` 子路由
  - 顶层 `/system-topology` → `redirect: '/device-center/topology'`
  - `my-project/topology` redirect 目标改为新地址
- `frontend/src/layouts/MainLayout.vue`: 删顶层 `/system-topology` 菜单 + 在 device-center children 概览之后插入新菜单 (Network icon)
- `frontend/src/views/SystemTopology.vue`: 删除 (顶级旧占位, 无外部引用)

### B. Phase 2 — TopologyViewLight 复制 + 浅色化 + projectStore

- `cp TopologyView.vue → TopologyViewLight.vue` (1422 行 → 1430 行)
- 头注释替换为浅色版说明
- `props.projectId` 改 default=null + 加 `useProjectStore + storeToRefs + effectiveProjectId computed` (props 优先, 缺则 store 兜底)
- 全文 `props.projectId` → `effectiveProjectId.value` (7 处)
- `graphInlineStyle` 调整 (PageLayout 容器, 不再 left:90 让出模式切换栏): top:52 / left:0 / right: panel?480:0
- **X6 inline 颜色** (script):
  - `background: #0a1228 → #f8fafc`
  - `grid args color rgba(255,255,255,0.06) → rgba(15,23,42,0.10)`
  - Node body fill: `rgba(15,20,36,0.92) → #ffffff` (crossBand: `rgba(76,29,149,0.65) → rgba(168,85,247,0.14)`)
  - Node text fill: `#e5e7eb → #1e293b` (crossBand: `→ #6b21a8`)
  - Aggregate frame fill 微调 + label `rgba(103,232,249,0.85) → #0e7490`
  - sys-label fill/text 调成浅底深字 (cyan 保留)
- **CSS scoped** (style scoped):
  - `.topology-view / .topology-graph` 深蓝 → 白 + #f8fafc
  - `.topo-toolbar` 玻璃态深 → 白底浅边阴影
  - `.topo-back / .topo-level / .topo-meta` 深字 → CSS var
  - `.topo-minimap` 深玻璃态 → 白玻璃态, top 92→72 right 20→12
  - `.minimap-cell` 浅灰底 + 深字
  - `.topo-ddp-wrap` top/right 12px (容器内嵌)
  - `.topo-btn` 白底浅边 + cyan hover; `.primary` 浅渐变
  - `.topo-empty / .topo-loading` 文字色用 CSS var

### C. Phase 2.5 — 双击进二级 / 演示按钮

- **演示按钮**: 删 `<Sparkles>` 按钮 (template 注释保留 toggleDemo 函数防引用断裂)
- **双击进二级**: X6 `node:dblclick` 在「单击弹 panel + 容器收缩 + ResizeObserver zoomToFit 重排节点」三连击下不触发 (浏览器/X6 无法识别第二次 click 同一 cell). 改用 click 流自识别:
  ```js
  let _clickTimer = null
  graph.on('node:click', ({ node }) => {
    // 280ms 内第二次 click 同节点 → 视为双击, 调 drillDown
    if (_clickTimer) { clearTimeout(_clickTimer); ...; drillDown(data); return }
    _clickTimer = setTimeout(() => { selectedDeviceId.value = data.deviceId; ... }, 280)
  })
  graph.on('blank:click', () => { if (_clickTimer) clearTimeout(_clickTimer); ... })
  ```
  保留原 `_isJfrp` 守卫 (仅近端机进二级)

### D. Phase 3 — 后端 scope 字段独立化 canvas

**问题:** 大屏与设备中心共享 `topology_canvases` 表, 一边编辑另一边同步, 不能独立演进

**Schema:**
- `app/models/topology.py` TopologyCanvas:
  ```python
  scope = db.Column(db.String(32), nullable=False, default='big-screen', server_default='big-screen')
  ```
  to_dict 加 scope 字段

**Migration (`app/__init__.py` 紧跟 topology_nodes.member_layout 块):**
```python
try:
    topo_canvas_cols = {c['name'] for c in inspect(db.engine).get_columns('topology_canvases')}
    if 'scope' not in topo_canvas_cols:
        db.session.execute(text(
            "ALTER TABLE topology_canvases ADD COLUMN scope VARCHAR(32) "
            "NOT NULL DEFAULT 'big-screen'"
        ))
        db.session.commit()
        print('[migrate] topology_canvases.scope added (default big-screen)')
except Exception as e:
    print(f'[migrate] topology_canvases.scope migration skipped: {e}')
```

**Routes (`app/routes/topology.py`):**
- 顶部加 `ALLOWED_SCOPES = ('big-screen', 'device-center')` + `DEFAULT_SCOPE` + `_resolve_scope()`
- `get_canvas`: query 取 scope, filter_by + create 都带
- `auto_layout`: body 取 scope, filter_by + create + 传给 `_auto_layout_level2`
- `_auto_layout_level2`: 加 scope 形参 (default 'big-screen')
- `save_node_positions`: canvas_id 已含 scope, 不需要改

**Frontend (`TopologyViewLight.vue`):**
- `loadCanvas` URL 加 `&scope=device-center`
- `autoLayout` body 加 `scope: 'device-center'`
- `TopologyView.vue` (大屏) 不改 — 后端 `_resolve_scope(None)` 默认 'big-screen' 自动兼容

### E. 部署

**docker cp 阶段 (实时验证):** 三轮 scp + docker cp + restart, 每轮 curl :5003 验 md5 一致
- Phase 1 chunk: DeviceCenterTopology + index 入口对齐 ✅
- Phase 2 chunk: TopologyViewLight 22.6kB + scoped CSS 7kB ✅
- Phase 3: 后端 3 个 .py docker cp 进容器, restart 触发 migration 跑通

**make deploy 持久化:**
- `docker compose build app` 重建 image (含 backend 3 文件 + 前端 dist)
- `docker compose up -d app` 切到新 image (smoke 通过)
- 容器 + 磁盘 hash 三对齐:
  - app/models/topology.py: `66d8ced5...`
  - app/routes/topology.py: `4fab448e...`
  - app/__init__.py: `c131625c...`

### F. 验证

- **菜单/路由/redirect** ✅: 设备中心二级菜单顺序正确; `/system-topology` → `/device-center/topology` redirect 自动跳
- **浅色拓扑** ✅: 白底网格 + 节点深字 + 跨频紫色环 + 工具栏白底
- **大屏端零回归** ✅: `/overview-screen?project_id=X` 切 topo 模式仍深蓝沉浸风
- **双击进二级** ✅: 280ms click 流方案触发成功 (X6 dblclick 之前不触发)
- **演示按钮** ✅: 设备中心去掉, 大屏仍保留
- **scope 独立化** ✅: DB 行数 — `big-screen: 8` (历史) + `device-center: 2` (新建); 两边各自编辑互不影响

### G. 关键教训

1. **prod 模式镜像 baked-in 代码**: 改 host `.py` 不重启没用 — 必须 `docker cp` 进容器后 `restart` 才生效 (即使 dev compose 也是 baked, 跟 dist 一个道理). 引用 [[feedback_deploy_verify]] 已记录前端版本, 本次后端也是同样陷阱.
2. **X6 dblclick 在 panel transition + ResizeObserver zoomToFit 场景下不可靠**: 浏览器原生 dblclick 要求两次 click 击中同一 DOM, 容器尺寸变化引发节点 SVG 重排时第二次 click 命中空白. 解决方案: click 流自识别 (clickTimer + 280ms gap).
3. **大屏端 0 改动也能向后兼容**: 后端 `_resolve_scope()` 默认 'big-screen', 前端不带 scope query 也走该路径. 避免改大屏端代码的 review/回归风险.

---

## LM-002 定位地图重构(阶段 2 数据清理 + 阶段 3 三层约束 + Stage 1 微调)

**时间:** 2026-05-25
**触发:** LM-001 部署后用户反馈 — (a) 天空仍可见, 要么彻底去掉要么融合, (b) 区域没默认加载室内基准层图纸; 验证 OK 后用户授权进入阶段 2+3
**前置:** LM-001 (✅ 上方已记)

### A. Stage 1 微调 — 天空融合 + 区域基准层叠加

**LocationMap.vue 改动:**
- `pitch 50 → 30` (地平线推远, 压缩天空带)
- `zoom 16 → 17` (拉近视角)
- 新增 `zooms: [15, 20]` (限 zoom-out, 防用户拖到广角再看到天空)
- `skyColor: '#f0f4f8'` 跟 `.map-wrap` 浅灰背景同色, 残余天空带视觉融合
- 移植 `clipImageByPolygon` + `loadAreaOverlays` (源: OverviewScreen.vue 697-801):
  - 按区域 boundary_polygon 用 canvas clip + rotation 裁切楼层图纸
  - `AMap.ImageLayer` z-index 130 叠加到 3D 地图 (透视自动跟随)
  - onMounted 自动加载, onUnmounted 清理 URL.revokeObjectURL + map.remove
- 部署: build 通过, docker cp dist + :5003 三处 md5 一致 (`aa052c3e8631d8e48ad813879c6e9b4f`)

### B. Stage 2 — 70 条孤儿人员清理

**前置调研 (single tx 内):**
- `SELECT COUNT(*) FROM personnel WHERE department_id IS NULL` → 70
- 0 个 active bindings (`device_bindings`), 0 个 `last_active_at`, 0 个 soft-deleted
- FK 检查: `device_bindings/patrol_checkins/patrol_exceptions/recordings` 引用孤儿 personnel 全 0 → 无阻塞

**SQL (单事务 CTAS 备份 + DELETE):**
```sql
BEGIN;
CREATE TABLE personnel_orphan_backup_20260525 AS
  SELECT * FROM personnel WHERE department_id IS NULL;  -- 70 rows
DELETE FROM personnel WHERE department_id IS NULL;       -- 70 rows
COMMIT;
```
- 备份表保留, 后续无回滚需求可手动 drop
- 删除后 `personnel` 表 83 → 13 行

### C. Stage 3 — 三层约束防再产生孤儿

**3.1 模型层 (`app/models/personnel.py`):**
```python
department_id = db.Column(db.Integer,
    db.ForeignKey('departments.id', ondelete='RESTRICT'),  # 老: SET NULL → RESTRICT
    nullable=False)                                          # 老: 隐式 True → False
```
RESTRICT 关键: NOT NULL + SET NULL 在删部门时会矛盾崩, 必须 RESTRICT.

**3.2 数据层 migration (`app/__init__.py` C.2 块):**
```python
# 守护检查: 仅当 department_id 仍 nullable + 0 NULL 时执行
fk_rows = SELECT conname FROM pg_constraint ...  # 查到老约束名
DROP CONSTRAINT personnel_department_id_fkey      # 老的 SET NULL FK
ADD CONSTRAINT fk_personnel_department FK ... ON DELETE RESTRICT
ALTER COLUMN department_id SET NOT NULL
```
重启后 DB 验证: `is_nullable=NO`, `confdeltype=r` ✅

**3.3 API 层 (`app/routes/personnel.py`):**
- 新增 `_validate_department(department_id, project_id)`: 必填 + 存在 + 未软删 + project_id 一致
- POST: 强制必填 (放在 indoor_floor 校验之后, project_id 解析之后)
- PUT: 若 body 带 `department_id`, 同样校验 (不允许 set null)

**3.4 部门删除联动 (`app/routes/departments.py`):**
- 老逻辑: has_personnel → 返回 `options: [detach, manual]`, detach 把人员 department_id 置空
- 新逻辑: 直接 409 `请先用 ⇄ 转移把人员迁到其它部门后再删除` (detach 跟 NOT NULL 矛盾, 必须废)

**3.5 UI 层 (`frontend/src/views/OrgTreeTab.vue`):**
- 「所属部门」label 加 `<span class="req">*</span>` 必填标
- 部门只读框新建模式无 dept 时高亮 `.input-error`
- `savePersonnel` 新建模式新增前置校验: `请先在左侧树中选择一个部门再新建人员`
- `body.department_id = personnelForm.department_id || null` → `= personnelForm.department_id` (移除 || null fallback)
- 部门删除 409 错误处理: 不再依赖 `data.options`, dialog 保留显示后端文案

**部署 (5 文件):**
- scp + `docker cp` 4 个 Python 文件进 netflex-app (容器 /app/uploads 是唯一 mount, 代码 baked-in)
- 前端 build + docker cp dist; OrgTreeTab chunk md5 = `26e2ac7b8c05e15bd6b27623e86062fb` 三处一致 ✅
- `docker restart netflex-app` 触发 migration 跑通

**⚠️ rebuild image 待跟:**
- docker cp 是热改, 下次 `docker compose down` 或 image 重建会丢
- 计划: 紧跟本次 commit 跑 `docker compose build netflex-app` 固化

**用户验证 (2026-05-25 ✅):**
- [x] 天空带视觉融合 (用户截图反馈通过)
- [x] 区域基准层图纸正确叠加
- [x] 部门必填 (新建/编辑表单 + 后端拒空)
- [x] 部门有人员时删除被拦截 + 错误文案清晰

**不在本期范围 (推后):**
- `personnel_orphan_backup_20260525` 备份表清理 (观察 1 周后手动 drop)
- 室内楼层接入真实 markers (待定位引擎)

---

## LM-001 定位地图模块重构(阶段 1 前端)

**时间:** 2026-05-24
**触发:** 用户对话发起 — 把「人员定位」改造成「定位地图」, 移植大屏 3D 地图核心, 删除旧 MapView 抽屉/地址搜索/数据卡片, 改为纯区域可视化 + 室内楼层框架
**文档:** `docs/superpowers/specs/2026-05-24-location-map-module-redesign.md` + `docs/superpowers/plans/2026-05-24-location-map-stage1-frontend.md`
**阶段:** 1 of 3 (前端重构); 阶段 2 (清 70 孤儿人员) + 阶段 3 (后端约束三层加固) 待用户授权后启动

**变更清单:**

- 新建 `frontend/src/views/LocationMap.vue` (~710 行)
  - 浅色 3D AMap (`mapStyle: 'amap://styles/light'`, `pitch:50`)
  - 区域 Polygon 三色告警严重度配色 (`SEVERITY_STYLE` 复用大屏)
  - 区域名 marker 立体光晕 (`area-pin-stack` 胶囊+针+脉冲光晕)
  - 屏幕空间 point-in-polygon 命中 (`_findPolyAtPixel` + lngLatToContainer 反投影)
  - 中键拖动旋转+俯仰 (`_setupMiddleMouseRotate`)
  - 单击区域高亮 (`selectArea` + `_refreshAreaHighlight`)
  - 双击区域入室内楼层模式 (`enterIndoorViaPolygon` → setZoom 19 → `enterIndoor` overlay)
  - 室内态雾覆盖 + 楼层平面图 (CSS clip-path 裁切) + 退出室内按钮
  - 数据源: `/api/areas?project_id=X` (含 floors/bounds/layerTransform) + `/api/overview/areas/X` (含 alarm_severity) 双接口合并
- 删除 `frontend/src/views/MapView.vue` (1800 行旧抽屉式)
- 删除 `frontend/src/views/PersonnelLocations.vue` (36 行旧壳子)
- 改 `frontend/src/router/index.js`:
  - 删 `/map → MapView.vue` 路由
  - 改 `personnel-locations → PersonnelLocations.vue` 为 `location-map → LocationMap.vue` (name 同步)
  - 加 `personnel-locations → /location-map` redirect (老书签兼容)
  - 老 `my-project/locations` redirect 改指向 `/location-map`
- 改 `frontend/src/layouts/MainLayout.vue`: 菜单 label `人员定位 → 定位地图`, to `/personnel-locations → /location-map`

**部署:**
- docker run `node:20-slim npm run build` 通过 (1.90s, 无错误)
- `docker cp frontend/dist/. netflex-app:/app/frontend/dist/`
- curl :5003 验证 hash: dist `index.html` md5 = :5003 响应 md5 = `496b13b13ff80a4090c5e651b7e56ec9` ✅
- :5003 加载的 `index-BWml-EUx.js` 跟 dist 一致 ✅

**备份:**
- `_snapshots/location_map_pre_refactor_2026-05-24/` 含 MapView.vue + PersonnelLocations.vue + OverviewScreen.vue (保留 21 天)

**用户验证 (2026-05-25 ✅):**
- [x] 浏览器 `/location-map` 浅色 3D 地图正确加载
- [x] 浏览器 `/personnel-locations` 自动跳转 `/location-map` (兼容老书签)
- [x] 菜单条「定位地图」+ 图标 + 跳转
- [x] 区域 Polygon 三色 + 立体 marker 显示
- [x] hover / 单击高亮 / 双击入室内
- [x] 中键拖动旋转
- [x] 无 console error

**grep 验证 (假阳性已核对):**
- `PersonnelLocations`: 1 行 (仅 LocationMap.vue 头部注释作历史记录, 代码 0 残留)
- `\bMapView\b`: 1 行 (同上, 注释引用)
- `personnel-locations`: 1 行 (router/index.js 的 redirect)
- `LocationMap`: 4 行 (注释 + warn 日志 + router 主路由) + 1 假阳性 (`DeviceLocateDialog.vue` 的 `initLocationMap` 同名函数无关)
- `DeviceMapView` 路由保留 ✅

**踩坑:**
- 第一次 build 失败: 我以为 api 在 `../utils/api`、projectStore 在 `../store/project`,实际项目结构是 `../api` 和 `../stores/project` (复数)。修正后 build 通过
- 注意: `lucide-vue-next` 的 Map icon shadow 全局 Map 已在 LocationMap.vue 用 `globalThis.Map` 规避 (memory `feedback_lucide_map_shadow`)

**不在本期范围 (推后):**
- 阶段 2 (70 孤儿人员硬删) — 等用户授权 SQL
- 阶段 3 (API/DB/UI 三层约束防再产生孤儿) — 阶段 2 完成后启动
- 室内楼层接入真实人员/设备 markers — 待定位引擎落地
- `clipImageByPolygon` 区域基准层叠加 — 跟室内楼层模式不是同一回事, 推后单独 Sprint
- 立体 marker 在浅色底下的配色微调 — 看用户截图反馈再调

---

## G-018 驱动 devId 错配防御(L1 抓取 + L3 矛盾丢弃) + 假设备清理

### 背景

平台 comm_logs 出现一条"奇异"参数上报:`device_ip=192.168.3.2`(假设备,无真机),`devId=00 00 27 12`,频率 423.8375/413.8375 — 跟真机 `192.168.2.21` 的参数**byte-for-byte 一样**。深查发现真机 2.21 自己的 `device_param.updated_at` 停留在 2026-04-16(一个月前),**新数据全被错归到 3.2 假设备头上**,真机参数反而陈旧。

### 根因

驱动 Java 协议靠**硬件 devId**(UDP 帧字节[4..7],4 字节序列号)路由响应。边缘 `device.dev_id` 字段定义齐全但**整个项目无任何写入路径**(`grep -rn 'dev_id' app/` 只有 model 定义 + getAllDevIds 读取,**无 assignment**)。平台 Device model 完全没这个字段;`device_sync._cloud_to_local` 不映射 dev_id。重构时漏的链路。

驱动拿到全 NULL devId 的设备清单,无法靠 devId 路由 UDP 响应,fallback 到"清单末位"等不可靠规则 → 真机 2.21 响应被错归 3.2(后加入的)。

用户在白名单填的"设备 ID" = `repeater_id`(1000/1002,DMR 协议逻辑无线号,1~65535)**不是**硬件 devId(2.21 真机硬件烧录 0x2712=10002)。两者没数学映射,不能简单顶替。

### 改造

**只改边缘 `app/routes/compat.py`**,平台未动。

#### L1 — `update_drive_info` devId 抓取 + 冲突检测

预扫 payload(驱动 push 第一条永远是 `paramCode='devId'`),为每个 code 提取 `incoming_devid`。主循环前对每个 code 做判决:

- **冲突**:同一硬件 devId 已绑别的 device → 整批 reject + `ERROR logger devId collision: ...`(打 code/ip 方便定位)
- **mismatch**:device 已有 dev_id 但跟 incoming 不符 → reject + `ERROR devId mismatch: 人工核对硬件是否替换`
- **锁定**:device dev_id 为空且无冲突 → `dev.dev_id = incoming` + `INFO devId locked: ...`

#### L3 — 离线设备的参数丢弃

驱动**自己**通过 `updateDriveStatus` 报 `is_online=False`,又通过 `updateDriveInfo` 推该设备参数 → 自相矛盾,信状态丢参数。`INFO logger ... is_online=False — dropping params (driver self-contradiction)`。

#### L2 — 尝试后回退(死锁)

原计划:`getAllDevIds` 加 `dev_id IS NOT NULL` 过滤,不让驱动看到没抓到硬件 ID 的设备。

**实测失败**:驱动 `SynchronizationTask.heartBeat` 把 getAllDevIds 当**权威清单**,返回空 → 驱动把内部 polling 表也清空 → 已经在跑的 2.21 也停掉轮询 → **30 秒 0 个 update_drive_info 调用** → devId 永远抓不到 → 死锁。

回退,只保留 L1 + L3。设备发现走"路 A"(设备 push UDP → driver getDriveParamAlarmInfo 走白名单)不受影响;L2 不是必要,L1 单独足够防错配。

### 部署(临时,镜像未 rebuild)

```
scp compat.py root@100.73.245.109:/root/Netflex_claude/netflex-edge-gateway/app/routes/
docker cp /root/Netflex_claude/netflex-edge-gateway/app/routes/compat.py edge-gateway:/app/app/routes/compat.py
docker restart edge-gateway
```

**警告**:`docker cp` 只改容器 R/W layer,**容器删了重建会回到镜像版本**。后续要 `docker compose build` 把改动焊到镜像里(等用户确认时机)。

### 假设备清理

发现 3.1 / 3.2 都是手动加白名单但**从未部署真机**的占位:

| device | repeater_id | dev_id 抓到的内容 | 来源 |
|---|---|---|---|
| 192.168.2.21 (真) | 1000 | `00 00 27 12` (硬件) | 一直在跑 |
| 192.168.3.1 (假) | 1001 | NULL (从未通信) | 占位 |
| 192.168.3.2 (假) | 1002 | NULL (污染了 2.21 的值) | 占位 |

操作:
- 平台 `UPDATE devices SET deleted_at=NOW() WHERE id IN (10856, 10857)` 软删 3.1+3.2
- 边缘同步软删 `UPDATE device SET deleted_at=UTC_TIMESTAMP() WHERE id IN (155, 156)`
- 边缘清污染 `DELETE FROM device_param WHERE device_id IN (155, 156)` — 删 14 行(全是 2.21 的值被错归到 156)

### 验证

部署后 1 分钟内日志出现:
```
2026-05-14 07:21:10 INFO devId locked: dev#137 (192.168.2.21, code=4f0b...) = 00 00 27 12
```

边缘 device 表:
```
id=137  ip=192.168.2.21  dev_id=00 00 27 12  is_online=1
```

驱动后续 push 不再触发"未知 devId",collision/mismatch 日志为空(目前只一台 device,无冲突场景)。

### 未来工作(本次不做)

1. 表单加 `device_channel_id` 输入框,管理员能查到铭牌时手填硬件 devId → 跨越"首次轮询前的污染窗口"。需要平台 Device.device_channel_id 字段(已存在但 API 未暴露)+ 前端 DeviceDrawer.vue + 边缘 device_sync._cloud_to_local 添加映射。
2. UI 在设备详情页对比"配置 repeater_id"vs"抓取硬件 devId",冲突时告警。
3. 镜像 rebuild,焊住 G-018 改动(当前靠 docker cp 不持久,容器重建会丢)。

---

## G-016 通信日志(comm_logs)去重根治 + 真实时间戳 + retention

### 背景

`comm_logs` 表 665,914 行,**30%(197,921 行)按 5 元组重复**。3 个根因叠加:
1. 边缘 `comm_log_uploader._tick`:`push 成功才标 uploaded_at` → 网络超时(平台已 commit 但 ack 丢)下次又上传
2. 平台 `batch_ingest`:`ts = now()` 覆盖边缘真实事件时间,且**无 UNIQUE / 无 ON CONFLICT / 无 dedupe key**
3. 边缘业务层快速重复 PATCH(本质合法,不在工单范围)

### A-F 阶段完整改造

| 阶段 | 改动 |
|---|---|
| A 平台 schema | `comm_logs` 加 `client_id VARCHAR(32)` + `ix_comm_logs_client_id`;`app/__init__.py` ALTER 守护 |
| A 平台 batch_ingest 重写 | `pg_insert + on_conflict_do_nothing(index_where=client_id IS NOT NULL)`;保留 `item['ts']`(不再 now());`device_id` 用 `device_code` 反查不信任 client;`payload_size` 用 `len(payload)` 校准;空 `source/target/direction` reject 该行(不再 `'unknown'` fallback) |
| B 边缘 schema | `comm_log` 加 `client_id VARCHAR(32)` UNIQUE;**Python backfill 35w 老行 → SQL 一次性 UPDATE LIMIT 5000 分批**(避免内存炸);ALTER `ts DATETIME(6)` 微秒精度 |
| B 边缘 `_tick` 改"取出即占位" | 先 mark `uploaded_at=now()` commit,再 push;失败这批放弃(网络抖动丢日志 ≤ 200 条,可接受);**强幂等保证** |
| D 历史清理 | `DELETE WHERE ts < NOW() - 24h`,分批 50k × 13 批,删 **640,455 行**;剩 27,499 行(24h 内) |
| E partial UNIQUE | `CREATE UNIQUE INDEX CONCURRENTLY uq_comm_logs_dedupe ON comm_logs (edge_sa_id, client_id) WHERE client_id IS NOT NULL`;`on_conflict_do_nothing` 必须带 `index_where` 匹配 partial 谓词,否则 PG 不识别约束(中途踩坑) |
| F retention | TimescaleDB `add_job('comm_logs_retention', INTERVAL '1 hour')` + 存储过程 `DELETE WHERE ts < NOW() - 24h`;`app/__init__.py` 启动时幂等注册 |

### 时间显示修复

- 平台 `CommLog.to_dict` 输出 `ts.isoformat() + 'Z'`(显式标 UTC)
- 前端 `CommLogPanel.formatTs` 用 `Intl.DateTimeFormat(timeZone='Asia/Shanghai')` **强制按服务器时区显示**,不随浏览器变

### P1-P6 渡粒度数据质量

| 项 | 改动 |
|---|---|
| P1 空字段 reject | batch_ingest 收到 `source/target/direction` 空 → 跳过该行(数据质量优先) |
| P2 retention | (上 F) |
| P3 query OR null | 中途撤回 — 发现 `driver_name IS NULL` 不只是 hook 行,还包括边缘 sync 大量"网关整体活动",过滤会让通信日志页面消失大半 |
| P4 PATCH by-code self-heal | 接受 `body.device_ip` fallback,跟 `/params` 端点对齐 |
| P5 业务防抖 | 跳过 — 业务真实多次 PATCH 是合法事件(`client_id` 不同) |
| P6 边缘 ts DATETIME(6) | (上 B) |

### dabb174... 幽灵设备清理

定位:边缘 `device id=153`(IP/dev_id/sn/mn 全 NULL,9 天前创建,**驱动反复 push,平台 404 累积 22.9w 行**)。根因:边缘 `sync_log` 表 21,000 条 dabb 死循环 retry(8 条 pending + 20,903 dead)。**真正源头不是设备表,是 sync_log 死任务**。

清理:
- 边缘 `device id=153` 硬删 + `device_param` 16 条
- 边缘 `sync_log` 删 dabb 全部 + 后续硬删 133 行软删 device 残留(重构前废旧数据)+ 133 行 dead 历史
- 边缘 `device` active 39 → 真实 channel_machine 3 个,无 unknown,无软删残留

### 新增 `orphan_reconcile` worker

[netflex-edge-gateway/app/services/orphan_reconcile.py](netflex-edge-gateway/app/services/orphan_reconcile.py) — 每 24h 一次 reconcile:拉云端 `/api/devices`(full)→ 对比边缘 active codes → 差集 = 孤儿 → 软删 + 清对应 sync_log。**三重防误清**:云端不可达跳过 / 云端返 0 跳过 / 孤儿比 >50% 拒绝。

### 网关 UI 系列修复(独立 sprint,同日完成)

- 列表行加红色"删除"按钮(后端 DELETE 路由已有,只缺前端入口)
- 列表 5s 静默轮询 + 加载占位仅首次显示(消除整表闪烁)
- 详情页 3s 静默 reload(以前是 `onMounted` 只 call 一次,导致 `last_used_at` 不刷新 → 详情误判"网络不稳")
- 删标题旁重复的在线状态 span
- 新建 [utils/gatewayStatus.js](frontend/src/utils/gatewayStatus.js) 公共函数,详情/列表统一 4 态判定(在线/网络不稳/离线/长时间离线)+ 状态阈值动态读 config
- 列表 CSS 加 warn/warn2/err 配色,跟详情视觉一致
- 新建 [components/GatewayStatusHelp.vue](frontend/src/components/GatewayStatusHelp.vue) AlertCircle 叹号 + **Teleport `<body>`** hover 弹层显示阈值规则(原方案被表格 overflow 截断,Teleport 绕开)

---

## G-017 驱动 ↔ 设备类型显式关联 + 陌生设备通路多网关化

### 背景

- **Q1**:`driver_versions.device_models` JSON 字段已存(`["Mark1000 MAX"]` 等产品型号),但平台 `GET /api/devices` 给 edge 时**没用这个反向过滤** → 边缘收到全 project 设备
- **Q2-B**:`GATEWAY_BASE_URL` 硬编码 `host.docker.internal:5000`,**多网关不支持**
- **Q2-C**:5 个 `proxy_*` 路由实时调边缘 ops,边缘**离线时 UI 看不到该网关历史**

(Q2-A promote 死锁实际不存在 — 前端 `Devices.vue` 已经"先 POST /api/devices 后 PATCH status='promoted'")

### 改动总览

| 文件 | 改动 |
|---|---|
| 新建 `app/models/cached_rejected_attempt.py` | mirror 表 model,UNIQUE `(edge_sa_id, edge_attempt_id)` |
| `app/models/__init__.py` | 注册 `CachedRejectedAttempt` |
| `app/__init__.py` | 新表 `create_all` 守护 |
| `app/routes/devices.py` | **Q1** `list_devices` is_edge 加 JOIN(`DriverTarget → DriverVersion.device_models → ProductType.name/.model`)过滤;**Q2-C** 新增 `POST /api/edge-rejected-attempts/batch` 接收边缘 push;**Q2-B** 5 个 proxy 路由重写为读写 mirror + 按 `service_account.last_used_ip` 透传(撤销 `GATEWAY_BASE_URL`)|
| `netflex-edge-gateway/app/services/cloud_uplink.py` | `push_rejected_attempts` 方法 |
| 新建 `netflex-edge-gateway/app/services/rejected_attempt_uploader.py` | 60s 全量 push worker |
| `netflex-edge-gateway/app/__init__.py` | 注册 uploader |
| `netflex-edge-gateway/app/services/device_sync.py` | 撤回 `_own_device_types()` strip 协议前缀策略(脆弱),改 unknown-only 兜底 |

### Q1 关键点

```python
# is_edge 分支
edge_models = set()
for dt in DriverTarget.query.filter_by(edge_sa_id=sa_id, is_active=True).all():
    dv = db.session.get(DriverVersion, dt.applied_version_id or dt.version_id)
    if dv and dv.device_models:
        edge_models.update(dv.device_models)  # 例: {"Mark1000 MAX"}
matched_pt_ids = [r[0] for r in db.session.query(ProductType.id).filter(
    ProductType.deleted_at.is_(None),
    or_(ProductType.name.in_(edge_models), ProductType.model.in_(edge_models))
).all()]
q = q.filter(Device.device_type_id.in_(matched_pt_ids))
#                  ↑ DB 列名 device_type_id (legacy rename), API to_dict 输出别名是 product_type_id
```

**踩坑**:
1. Python local scope — 同函数下游 `from app.models.device import ProductType` 让整个函数视它为 local → UnboundLocalError 在 Q1 块崩溃。删 local import 修复。
2. `AttributeError: Device has no attribute 'product_type_id'` — Device 模型字段名是 `device_type_id`(legacy rename 兼容 NetFlex30),`to_dict` 才输出 `'product_type_id'` 别名。

### Q2-C mirror 流程

```
边缘 RejectedAttempt INSERT (SQLAlchemy)
  ↓ 60s
edge rejected_attempt_uploader push 全量 → POST /api/edge-rejected-attempts/batch
  ↓
平台 pg_insert.on_conflict_do_update(['edge_sa_id', 'edge_attempt_id'])
  ↓
mirror 表 (cached_rejected_attempts) 含全部网关聚合视图
  ↓
前端 GET /api/edge-rejected-attempts → 直接读 mirror (不再 ProxyCall)
  ↓
PATCH/DELETE → 写 mirror + 异步透传到 sa.last_used_ip:5000
  ↓
边缘下一轮 push 以真实 status 覆盖 mirror (最终一致)
```

### Q2-B 多网关代理

`_passthrough_to_edge(sa_id, method, sub_path, json_body)`:按 `ServiceAccount.last_used_ip` 拼 URL,`host.docker.internal` 处理(172.x / 127.0.0.1 时 fallback),timeout 5s 失败不阻塞前端响应。

### 业务规则

项目 → 多系统 → 每系统 1 网关(`service_account.system_id`)。陌生设备 promote 流程在前端已闭环:点"加入白名单" → 弹 device 创建对话框(`product_type_id / system_id / project_id` 表单)→ POST /api/devices 创建 → PATCH `/api/edge-rejected-attempts/<mirror_id>/status` `{status: 'promoted'}` → 30s 后边缘 device_sync 拉到。

### 端到端验证

- 模拟一台陌生设备(SQLAlchemy INSERT)→ 60s 内 mirror 表收到 ✅
- HEX 验证字符串正确 UTF-8(`E6 9C AC ...` 单层编码)
- 前端点 DELETE → mirror 行删除 + `_passthrough_to_edge` 调 `192.168.2.69:5000` DELETE → 边缘 `rejected_attempts` 表也删 ✅
- Q1:`device_sync: {'fetched': 3, 'updated': 3, 'unrelated': 0}` — 平台只发了匹配 `device_models=["Mark1000 MAX"]` 的 3 个 channel_machine 设备 ✅

### 后续单独跟踪

- 边缘下线场景 UI 提示"该网关已离线 X 分钟"
- driver_types ↔ device_types 显式 schema(用 `device_models` 已能间接关联,显式 JSON 字段是更彻底但本工单不涉及)

---

## 改动文件清单(双仓库)

### 平台(`/root/Netflex_claude/Netflex`)

| 状态 | 文件 |
|---|---|
| M | `app/__init__.py` |
| M | `app/models/__init__.py` |
| M | `app/models/comm_log.py` |
| M | `app/routes/comm_logs.py` |
| M | `app/routes/devices.py` |
| M | `frontend/src/components/CommLogPanel.vue` |
| M | `frontend/src/views/GatewayDetail.vue` |
| M | `frontend/src/views/SystemsGateways.vue` |
| ?? | `app/models/cached_rejected_attempt.py` |
| ?? | `frontend/src/components/GatewayStatusHelp.vue` |
| ?? | `frontend/src/utils/gatewayStatus.js` |

### 边缘(`/root/Netflex_claude/netflex-edge-gateway`)

| 状态 | 文件 |
|---|---|
| M | `app/__init__.py` |
| M | `app/models/comm_log.py` |
| M | `app/routes/compat.py` |
| M | `app/services/cloud_uplink.py` |
| M | `app/services/comm_log_uploader.py` |
| M | `app/services/device_sync.py` |
| ?? | `app/services/orphan_reconcile.py` |
| ?? | `app/services/rejected_attempt_uploader.py` |

---

## 验证终态

| 指标 | 数值 |
|---|---|
| `comm_logs` 总行数 | ~27k(24h retention 自动维护)|
| `comm_logs` 重复率(client_id 部分)| **0** |
| 边缘 `comm_log` 35w 老行 client_id 填充率 | 100% |
| 平台 timescale `add_job` `comm_logs_retention` | scheduled,1h interval,last_run Success |
| 边缘 `device` active | 3 行(纯 channel_machine,无 unknown)|
| 边缘 `sync_log` | 236 行全 success(无 pending/dead 历史包袱)|
| 边缘 `rejected_attempts` | 0 |
| 平台 `cached_rejected_attempts` mirror | 0(端到端 DELETE 验证后清干净)|

---

## Memory 更新指引(给后续会话)

- `server_changelog.md` 当前活跃卷 → `SERVER_CHANGELOG(3).md`(vol2 已封卷)
- 新增 `g017_orphan_reconcile_design.md`(待写):reconcile 三重防误清原则
- 已踩坑沉淀(写过):
  - `feedback_windows_tmp_edit_path.md` Edit tool D:\tmp 与 bash /tmp 不一致
  - `feedback_sqlalchemy_text_json.md`(已存在)
  - 新需补 `feedback_python_local_scope_import.md`:函数内 local import 让全局变量被识为 local

---

## G-019 驱动字典与运行时一致性改造 (读取层切换)

时间: 2026-05-15

### 背景

设备详情抽屉「驱动基本信息 / 设备参数」tab 显示的字典与边缘 JVM 实际运行版本**完全解耦**:

- `devices.py:1252-1257` 旧逻辑按 `DriverVersion.uploaded_at DESC` 取第一个 `device_models` 匹配的版本作为字典
- 边缘 JVM 实际跑哪版由 `DriverTarget.is_active=True` 决定
- 二者在代码里**无任何关联**

后果:
1. 上传新版本立即影响所有展示 (即使没指派/启用) — 用户"上传 → 指派 → 启用"的心智模型与实际行为不符
2. 多网关并存时, 全平台按"最新上传"那一套字典, A 网关跑 v1.0.0 但抽屉显示 v1.0.1 字典 → 字典/数据错位
3. 未来若改 paramCode/unit, 新字典 + 旧 JVM 会导致显示语义错乱 (高严重度)
4. 字典回滚只能靠"软删新版本"hack, 破坏 `driver_params` 历史

### 改造 (读取层切换)

**只动 4 处读取**, schema/写入路径不变。`driver_params` 表保持作为 XML 解析的只读快照。

#### 新增 `app/services/driver_resolver.py`

`resolve_active_driver_version(device)` 返回 `(DriverVersion | None, dict_source, DriverTarget | None)`。

resolve 优先级:
1. **capabilities 短路** — 设备 `product_type.capabilities` 不含 `driver_managed`/`remote_control` → 返 `none:not_driver_managed` (天线/信标/合路器等 manual_managed 设备不该查字典)
2. **Feature flag** — 环境变量 `DRIVER_DICT_BY_ACTIVE=0` 时走旧 `uploaded_at desc` 逻辑, 灰度回退用
3. **gateway + device_models 匹配** — 遍历 `DriverTarget(edge_sa_id=device.gateway_id, is_active=True)`, 按 `DriverVersion.device_models` 包含本设备型号匹配
4. **fallback** — 退回 `product_type.driver_version_id` (管理员手动绑定的兜底)
5. **none + reason** — 全部失败返回 `none:<reason>`, reason 取值: `device_no_gateway / no_product_type / no_active_target / not_driver_managed / version_deleted`

#### 改 `app/routes/devices.py:1235-1322` 详情接口

旧 uploaded_at 选取改为调 `resolve_active_driver_version()`。返回 JSON 新增字段:
- `dict_source`: `active_target / fallback_product_type / legacy_uploaded_at / none`
- `dict_source_reason`: 仅 `none` 时填具体 reason 给前端兜底文案
- `active_target`: 网关名/版本/JVM status 摘要

#### 改 `app/routes/telemetry.py:_metrics_for_device`

旧 `pt.driver_version_id` 改为 `resolve_active_driver_version(dev).id`。fallback 链路保留。

#### 改前端 `DeviceDetailDrawer.vue`

驱动/参数 tab 加 5 种兜底文案 (按 `dict_source_reason` 分支):
- `device_no_gateway`: 设备未绑定网关
- `no_product_type`: 设备未设置产品类型
- `no_active_target`: 该网关未激活「型号」类型的驱动
- `not_driver_managed`: 该设备通过手动方式管理, 无驱动字典
- `version_deleted`: 当前激活的驱动版本异常

加 `.dict-banner` (warning / error / info 三色) 用于 active_target 状态非 running 或 fallback 来源提示。

### 关键设计决策

- **不动产品型号维度字典查询**: `alarm_rule_templates.py / health.py / drivers.py:782,937` 共 3 处保持 `product_type.driver_version_id` 不变 — 它们语义是"规则编辑基准 / 仓库管理", 跨设备跨网关, 按 product_type 维度选字典是对的
- **不动写入路径**: `driver_params` 仍在上传 .driver 包时全量解析入库 (保留版本历史方便回溯)
- **「指派」和「激活」语义拆分**: 阶段 2 单独做, 本次保留现有 `slot_assign` 行为

### 影响文件

| Type | Path |
|---|---|
| A | `app/services/driver_resolver.py` |
| M | `app/routes/devices.py` |
| M | `app/routes/telemetry.py` |
| M | `frontend/src/components/DeviceDetailDrawer.vue` |

### 验证

Resolver 函数级 (容器 Python shell):

| 设备 | 期望 | 实际 |
|---|---|---|
| 10835 信道机 (gateway=6, v1.0.0 active) | active_target | ✅ active_target / 1.0.0 / running |
| 10837 测试待确认对讲机 (gateway NULL) | device_no_gateway | ✅ none:device_no_gateway |
| 10844 天线 (manual_managed) | not_driver_managed | ✅ none:not_driver_managed (短路保护) |
| 10850 近端机 (网关无近端机驱动) | no_active_target | ✅ none:no_active_target |

端到端 (浏览器抽屉):
- 信道机抽屉驱动/参数 tab 正常显示 v1.0.0 字典 ✓
- 天线抽屉无驱动/参数 tab (capabilities 控制) ✓
- 近端机 10850 显示新兜底文案 ✓

### 踩坑

`summarize_active_target` 字段名猜错: `ServiceAccount.username` 实际是 `name`, 部署后接口 500。原因: sanity 只测了 `resolve_active_driver_version` 函数, 漏测 summarize 链路。**教训**: sanity 必须走完整接口 (curl), 不能只调内部函数。

### Plan 文件

`~/.claude/plans/zany-bouncing-widget.md` (本次阶段 1; 阶段 2-4 后续单独 plan)

### 后续 (本次不做)

- 阶段 2: 「指派」(staged) vs 「激活」(active) API 语义拆分
- 阶段 3: 驱动库 / 网关下驱动列表 UI 优化 (生效徽章 / 范围展示)
- 阶段 4: `comm_logs.effective_version_id` 加列 (日志版本溯源)
- 信道机 1.0.0→1.0.1: 14 个参数加 `dataClass` (config/telemetry) — 阶段 1 完成后下一步
- 网关侧 `driver_param` 死表 (只写不读) 清理 — 单独 sprint

---

## G-019.5 信道机 dataClass 参数分类 + 驱动包 start.sh 硬编码修复 + driver_runtime timing bug 修复

时间: 2026-05-15

接续 G-019 (读取层切换), 把 driver_params 字典从扁平 → 按数据形态分类 (config/telemetry/status),
详情抽屉按此分块显示。中途踩了 2 个 surprise 坑, 一起记录。

### 一、dataClass 分类机制

#### 1.1 XML schema 扩展

`device-xml.xml` 的 `<param>` 子节点加 `<dataClass>` (三选一: `config` / `telemetry` / `status`):

```xml
<param>
  <paramCode>V_ZBB</paramCode>
  <paramName>驻波比</paramName>
  <powerRW>R</powerRW>
  <dataClass>telemetry</dataClass>   <!-- 新增, 老驱动 XML 无此字段 → 解析为 None -->
</param>
```

#### 1.2 平台改动

- `app/utils/driver_xml.py`: `_PARAM_FIELDS` 加 `dataClass`, 校验枚举值非法时归 None (老驱动兼容)
- `app/models/driver.py`: `DriverParam.data_class VARCHAR(16) NULL`
- `app/__init__.py`: migration `ALTER TABLE driver_params ADD COLUMN data_class VARCHAR(16)`
- `app/routes/drivers.py`: upload_driver 写 `data_class=p.get('dataClass')`

#### 1.3 前端 DeviceDetailDrawer.vue

- 新增 `paramGroups` computed: 按 data_class 分 3 组 (telemetry / config / 其他兜底), 空组不渲染
- 设备参数 tab 改为分块布局 (📈 实时遥测 / ⚙️ 配置参数), 每组带数量徽章
- 新增 `.param-group` CSS

#### 1.4 信道机 1.0.0 → 1.0.2 字典升级

14 个参数分类:
- `telemetry` (1): V_ZBB 驻波比 (实测连续变化)
- `config` (13): V_SBPD / V_XDDK / V_FSGL / V_SXPL / V_XXPL / V_SM / V_XDLX / V_XYLX /
  V_FSYY* / V_JSYY* / V_ZBBGJMX (配置类长期不变)

driVersion bump V1.0.0 → V1.0.2 (V1.0.1 因 start.sh bug 跳过)

### 二、Surprise 坑 1: start.sh 硬编码 install_dir 路径

#### 现象
切到 v1.0.1 后 driver_sync 报 `java alive but port not listening yet`, 自动 rollback v1.0.0 也失败。

#### 根因
信道机 1.0.0 .driver 包内的 `bin/start.sh` 和 `conf/scripts/start.sh` 写死了
`APP_HOME=${path}"/drive/udp_channel_machine-1.0.0"`。重打包 v1.0.1 只改了 device-xml.xml +
driVersion, **start.sh 没改**。结果:

- 边缘把 v1.0.1 ZIP 解压到 `/opt/netflex/drive/udp_channel_machine-V1.0.1/`
- start.sh 启动时 APP_HOME 仍指 v1.0.0 旧目录
- 实际 Java 跑的还是 v1.0.0 的 classes/lib, **dataClass 升级根本没被加载**

#### 修复 (v1.0.2)
重打包加修 start.sh 改为动态推导:

```bash
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"
APP_HOME="$( dirname "$SCRIPT_DIR" )"
cd "$APP_HOME/../.."   # 保留原 CWD 行为给 Spring Boot
```

`bin/start.sh` 和 `conf/scripts/start.sh` 都改 (副本同步)。

### 三、Surprise 坑 2: driver_runtime.start() timing bug

#### 现象
v1.0.2 切换 start.sh 路径推导验证 OK, java 实际启动成功 (Tomcat listen 8049, 收信道机消息),
但平台 UI 仍报 `rollback to v1.0.0 also failed: java alive but port not listening yet`。
每分钟死循环。

#### 根因
`app/services/driver_runtime.py:start()` 旧逻辑:

```python
while time.monotonic() < deadline:  # 最多 5s
    pid = _port_owner_pid(port) or _jps_find(main_class)
    if pid:
        discovered_pid = pid
        break    # ← 任一命中就 return
    time.sleep(0.3)
```

`_jps_find` 在 java 进程刚起来 (~200ms) 就能找到, 但 Spring Boot 启动到 listen 8049 需要
1-2s。导致 `start()` 在 ~300ms 内 break return → 上层 `probe()` 立刻看到端口未 listen
→ 误判 starting → driver_sync 算 failed → 触发 rollback → 同样 bug → 死循环。

只要 spring_port 在的驱动, 切版本必触发。

#### 修复
改 start() 探测优先级 (`netflex-edge-gateway/app/services/driver_runtime.py`):

```python
deadline = time.monotonic() + 15.0   # 5s → 15s, Spring Boot 慢启动留余量
while time.monotonic() < deadline:
    if port:
        # 优先: 端口 listen 且 psutil 能查 owner
        pid = _port_owner_pid(port)
        if pid: break
        # 降级: 端口 listen 但 psutil 拿不到 owner → jps 兜底
        if _port_listening(port):
            jps_pid = _jps_find(main_class)
            if jps_pid: break
    else:
        # 非 Spring Boot 驱动 (无 port) → jps 兜底
        jps_pid = _jps_find(main_class)
        if jps_pid: break
    time.sleep(0.5)
```

核心: **有 spring_port 时必须等端口 listen 才视作成功**, jps 仅做无端口驱动的兜底。

### 四、抢救动作 (SQL hack, 不入代码)

死循环期间 driver_sync 把边缘 `driver` 表 cloud_driver_id 反复 rollback 回 v1.0.0,
跟实际跑的 java (v1.0.2 classes) 状态错位。手工 SQL 同步:

```sql
-- edge MySQL
UPDATE driver SET
  cloud_driver_id=14, version='V1.0.2',
  sha256='e5b1db87...',
  lkg_cloud_driver_id=2, lkg_version='1.0.0', lkg_sha256='15173103...'
WHERE name='udp_channel_machine';
```

注意 lkg_* 保持指向 v1.0.0 (避免 rollback 形成 v1.0.0 ↔ v1.0.2 拉锯)。

平台 driver_targets 上次取消 v1.0.1 时把 v1.0.0 也连带 deactive 了 (UI bug), 同样手工恢复:
```sql
-- platform PG
UPDATE driver_targets SET is_active=True, status='running' WHERE id=1;
UPDATE driver_targets SET deleted_at=NOW() WHERE id=2;
```

### 五、影响文件

#### 平台 repo (Netflex)
| Type | Path |
|---|---|
| M | `app/utils/driver_xml.py` |
| M | `app/models/driver.py` |
| M | `app/routes/drivers.py` |
| M | `app/__init__.py` (migration) |
| M | `frontend/src/components/DeviceDetailDrawer.vue` |

#### 边缘 repo (netflex-edge-gateway)
| Type | Path |
|---|---|
| M | `app/services/driver_runtime.py` (timing fix) |

#### 驱动包仓库 (二进制, 不入 git)
- `uploads/drivers/udp_channel_machine-2-1.0.2.zip` (sha256 `e5b1db87...`)

### 六、验证

driver_sync 第一轮 (timing fix 后):
```
driver_sync: {'targets': 1, 'noop': 0, 'installed': 0, 'updated': 0,
              'restarted': 1, 'rolled_back': 0, 'failed': 0}   ✅ 0 failed
started pid=102 (port=8049)   ✅ start() 真等到 port listen 才 return
```

driver_params (v1.0.2):
- 13 个 config + 1 个 telemetry, 全部 data_class 入库正确

前端: 信道机抽屉设备参数 tab 显示分块 (📈 实时遥测 1 / ⚙️ 配置参数 13), CSS 正常。

回滚场景 (切回 v1.0.0): timing fix 后 5-10s 内 java 切换, status 干净, 抽屉回到不分块
(因 v1.0.0 字典无 data_class), 证明阶段 1 「按 active 版本读字典」也工作。

### 七、未做 (TODO)

1. **V_ZBBGJMX 下发功能独立立项** — 字典里 RW 但 5 层链路不通 (硬件协议 / 驱动 / 网关 / 平台 / 前端), 需厂商提供"参数写入"UDP 协议文档后启动
2. **driver_xml.py driVersion normalize** — 实际入库的 `V1.0.2` 带前缀, 跟 `1.0.0` (老版无前缀) 不一致。同 Driver 历史版本号格式混杂, 后续如果做版本号比较需 normalize
3. **driver_sync rollback 不回退 install_dir** — 只回退 record, 留 inconsistent state。本次 timing fix 后理论上不再触发 rollback, 但极端情况 (Java OOM 等) 仍会, 后续待修
4. **CommLogPanel.vue** 用户工作区改动未提交, 跟本次无关, 用户自决

### 八、Memory 更新指引 (给后续会话)

- 新增 `feedback_repack_driver_zip.md`: 重打驱动包时必须 grep 全包写死路径 (start.sh / shutdown.sh / restart.sh / properties), 不只 XML
- 新增 `feedback_driver_runtime_start_timing.md`: edge driver_runtime.start() 必须等 port listen 才 return (已修但记原理避免再翻车)
- 新增 `todo_v_zbbgjmx_writeback.md`: 信道机 V_ZBBGJMX 下发独立立项, 需厂商协议
- 更新 `g012_migration_lessons.md` 类似条目时关联本次 G-019/G-019.5


---

## G-020 「指派」vs「激活」语义拆分 + 历史版本管理 UI

时间: 2026-05-15

接续 G-019.5 暴露的 UX bug — 用户点「取消」v1.0.1 把 v1.0.0 也连带 deactive, 列表空白, 抢救要手工 SQL。根因: 前端「取消」按钮调兼容层只 deactivate 不删历史, 但列表过滤 `is_active=true`, 已停用历史不可见。后端**已有** `slot_history / slot_activate / slot_remove` 等细粒度 API, 前端没接。本次主要做前端 UI 重构 + 后端 slot_assign 加 `activate` 参数。

### 一、状态机定义

```
[unassigned]   未指派 (槽位空)
     │
     │ 「指派新驱动」+ 立即启用
     ▼
[staged]       已指派但未激活 — is_active=False, status='staged'
     │ ▲                          (本次新加状态, 现有 schema 已支持)
     │ │ 「暂停」
     │ │
     │ │ 「激活」
     ▼ │
[active]       生效中 — is_active=True
     │   status: pending → installing → running
     │
     │ 「删除」
     ▼
[deleted]      deleted_at IS NOT NULL (软删不可见)
```

每个 `(edge_sa_id, type_id)` 任一时刻最多 1 行 `is_active=True`。staged + deleted 行可并存。

### 二、后端改动 (1 文件, ~10 行)

#### `app/routes/drivers.py:slot_assign` 加 `activate` 参数

```python
data = request.get_json(silent=True) or {}
driver_id = data.get('driver_id')
version_id = data.get('version_id')
activate = data.get('activate', True)   # 默认 True 保持向后兼容

# 仅 activate=True 时降级旧 active
if activate:
    old_active = _active_target(...)
    if old_active and old_active.version_id != version_id:
        old_active.is_active = False
        old_active.deactivated_at = now

# 新建/复用行时
new_row.is_active = activate
new_row.status = 'pending' if activate else 'staged'
new_row.activated_at = now if activate else None
```

**向后兼容**: 现有调用方不传 `activate` 字段, 默认 True, 行为不变。

### 三、前端改动 (1 文件, 大改)

#### `frontend/src/views/GatewayDetail.vue`

**1. 数据层 (reload 函数)**

新增对每个 type_id 调 `GET /api/edges/<sa>/slots/<type_id>/history`, 维护 `historyByType: { [type_id]: HistoryTarget[] }` (过滤掉 is_active=true 那行避免重复)。

type_id 集合 = `gateway.targets` 的 type_id ∪ `allDrivers` 的 type_id (覆盖"暂停所有→槽位空但有历史"的场景)。

**2. UI 结构: 表格 + 折叠历史区**

```
[+ 指派新驱动]

┌── 当前生效驱动表格 (gateway.targets) ──┐
│ # | 类型 | 驱动 | 版本 | 状态 | 操作    │
│ 1 | 信道机 | Mark1000 MAX | V1.0.2 | ●运行中 │
│                    [启动][停止][重启][换版本][暂停] │
└──────────────────────────────────────┘

▶ 已停用历史 (1)   ← 默认折叠

  展开后表格:
  ┌────────────────────────────────────────────┐
  │ # | 类型 | 驱动 | 版本 | 状态 | 停用时间 | 操作 │
  │ 1 | 信道机 | udp_channel_machine | 1.0.0 | 已停用 │
  │              | 2026-05-15 06:30        [激活][删除] │
  └────────────────────────────────────────────┘
```

**3. 操作按钮语义重新映射**

| 按钮 | 语义 | API |
|---|---|---|
| 启动 / 停止 / 重启 | JVM 进程级控制 (active 不变) | 现有 `targets/<slug>/start\|stop\|restart` (不动) |
| 换版本 | 切换 active 到另一版本 (旧 active 自动暂停) | 现有兼容层 PUT (不动) |
| **暂停** (原"取消") | deactivate 当前 active, 保留指派记录, 边缘 sync 后停 JVM | 现有兼容层 `DELETE /targets/<slug>` (语义不变, 仅文案+按钮颜色改) |
| **激活** (新) | 把某个 staged/已停用记录重新设为 active | 现有 `POST /slots/<type>/activate/<id>` |
| **删除** (新) | 永久删除历史记录 (软删 deleted_at) | 现有 `DELETE /slots/<type>/targets/<id>` |

**4. 指派弹窗加「立即启用」开关**

```
┌─ 指派新驱动 ──────────────────┐
│ ① 驱动类型: [信道机 ▾]         │
│ ② 驱动:    [Mark1000 MAX ▾]    │
│ ③ 版本:    [V1.0.2 ▾]          │
│                              │
│ ────────────────             │
│ ☑ 立即启用                    │
│   勾选: 提交后立即生效, 旧版本自动暂停  │
│                              │
│            [取消] [指派并启用] │
└──────────────────────────────┘
```

按钮文案根据开关动态:
- 勾选: "指派并启用" / "切换版本"
- 不勾选: "仅指派 (草稿)" / "加入草稿"

submitAssign 根据开关分支:
- 勾选 → 走 PUT 兼容层 (现有行为)
- 不勾选 → POST `slot_assign` + `activate: false` (走 staged 路径)

### 四、UX 改进点

- 「取消」→「**暂停**」: 按钮颜色 danger 红色 → warn 黄色, 文案更准 (不删历史)
- 二次确认对话框文案明确分 3 条:
  - 此版本保留在历史中, 可重新激活
  - 边缘网关将停止该驱动 JVM
  - 槽位变为"未指派"状态
- 历史区折叠默认收起, 避免页面太长
- 历史行带【已停用】/【草稿】徽章, 区分场景

### 五、影响文件

| Type | Path | 改动 |
|---|---|---|
| M | `app/routes/drivers.py` | slot_assign 加 `activate` 参数 (~15 行) |
| M | `frontend/src/views/GatewayDetail.vue` | 历史区 + 弹窗开关 + 暂停文案 + CSS (~200 行) |

### 六、验证 (用户验收通过)

| # | 场景 | 通过 |
|---|---|---|
| 1 | 表格 + 折叠历史区双显示 | ✓ |
| 2 | 展开历史区显示 v1.0.0 + 激活/删除按钮 | ✓ |
| 3 | 「暂停」v1.0.2 → 槽位空, v1.0.2 进历史 | ✓ |
| 4 | 历史区「激活」v1.0.0 → 切回当前生效 | ✓ |
| 5 | 弹窗默认勾选「立即启用」, 文案动态变化 | ✓ |
| 6 | 不勾选「立即启用」→ 草稿进历史 | ✓ |
| 7 | 历史区「删除」→ 二次确认 → 软删 | ✓ |
| 8 | 「换版本」: 切换 + 历史自动归档 | ✓ |

### 七、未做 / 后续 (TODO)

- **阶段 3** 驱动库 UI 优化 (生效徽章 + 范围展示) — 单独立项
- **阶段 4** comm_logs.effective_version_id 加列 — 单独立项
- 操作审计日志 (谁/何时/什么操作) — 单独 epic
- 「指派新驱动」弹窗 type 下拉对未指派槽位的"未指派"状态展示 (当前一次只能指派一个槽位)
- 多个槽位同时暂停时的"网关无驱动可用"全局提示

### 八、关联

- G-019 / G-019.5 提到的「取消」UX bug 在本次根治
- 前端按钮 [GatewayDetail.vue:241](frontend/src/views/GatewayDetail.vue) 现在调用一致的 confirm + 二次确认机制
- 后端 6 个细粒度 API (slot_assign / slot_activate / slot_history / slot_remove / slot_clear + 兼容层 PUT/DELETE) **全部接入前端**, 不再有"后端有但前端没接"的情况

### 九、Memory 更新指引

- 关联 `feedback_repack_driver_zip` + `feedback_driver_runtime_start_timing` (G-019.5 教训仍适用本次)
- 不新建 memory — 本次没有新 feedback, 只是把已有 API 接入前端


---

## G-021 驱动库 UI 优化:生效状态徽章 + 当前生效范围 + 禁删保护

时间: 2026-05-15

阶段 3 (G-019 plan 第 8 节)。管理员视角补全:
- 驱动库列表加"生效状态" — 一眼看出哪些驱动还在跑/异常/历史归档/未指派
- 驱动版本详情抽屉加"当前生效范围" — 显示该版本被哪些网关激活及状态
- "active 版本禁删"保护 — 误删运行中驱动的可能性

### 一、后端改动

#### 1.1 `GET /api/drivers` 加 `effective_status` + `running_gateways`

`app/routes/drivers.py:list_drivers()` 在现有 `_collect_version_stats()` 批量预加载基础上追加:
- `ever_targeted_ids`: 1 次 distinct 查询找出曾经有过 driver_target 的 driver_id (含已 deleted 历史)
- `running_gateways_by_driver`: 从已存在的 `targets_by_driver` (active only) 过滤 status in _RUN_OK, JOIN ServiceAccount 拿网关名

每行 driver 计算 `effective_status` 4 种值 (优先级 running > failed > archived > unassigned):

| 值 | 触发条件 | UI 徽章 |
|---|---|---|
| `running` | 有 active target 且至少 1 个 status in {running, active, installed} | 🟢 运行中 N |
| `failed` | 有 active target 但全部 status not in _RUN_OK (failed/stopped/...) | 🔴 异常 N |
| `archived` | 无 active target 但曾有 driver_target 引用 (含 deleted) | ⚪ 历史归档 |
| `unassigned` | 完全无 driver_target 记录引用 | 🟡 未指派 |

后端改动约 30 行 (1 次额外 distinct 查询, 按 driver_id 索引, 性能可忽略)。

#### 1.2 `GET /api/drivers/<version_id>` 加 `usage_targets`

返回该版本当前在哪些网关激活, 含: edge_name / edge_enabled / desired_version /
applied_version / status / activated_at / last_error。前端抽屉直接用。

### 二、前端改动

#### 2.1 `Drivers.vue` 主表重构 (列从 11 → 8)

**前**: toggle / 类型 / 驱动名(中文) / 驱动名(英文 slug) / 最新版本 / 版本描述 / 版本数 / 设备型号 / 端口 / 最新上传 / 派发/运行
**后**: toggle / 类型 / 驱动名(中文, slug 入 tooltip) / **生效状态徽章(含计数)** / 最新版本 / 版本数 / 设备型号 / 最新上传

去掉的列:
- 驱动名英文 slug → 中文 strong 元素 title 属性
- 版本描述 → 移到子行
- 端口 → 移到详情抽屉
- 派发/运行 → 合并为"生效状态"徽章的计数后缀

新增"生效状态"前移到驱动名右侧 (重要信息位)。

#### 2.2 子行 colspan 横铺简化

**前**: 每个版本行重复显示父行字段 (类型/驱动名/型号/端口) — 视觉冗余
**后**: colspan="7" 整行平铺 flex 布局:
```
v1.0.2  测试分类第二版  2026/5/15 06:33  激活于:●本机测试网关  [详情][下载][删除]
v1.0.1  修改参数...     2026/5/15 06:15  未激活                [详情][下载][删除]
```

#### 2.3 DriverDetailDrawer.vue 加"当前生效范围"区

抽屉底部新增区块 ③, 表格显示该版本在哪些网关激活:
- 网关名 (含已禁用标记)
- 实际运行版本 (applied_version)
- status 彩色徽章 + 错误图标 (last_error 入 tooltip)
- 激活时间

无引用时显示"此版本当前未在任何网关激活"。

同步删除区块 ① 的"下载 ZIP"按钮 — 主表子行已有「下载」操作, 避免重复 UX。

### 三、active 版本禁删保护

#### 3.1 UX 路径

```
v1.0.2 (active, 正在跑)
   ↓ 删除按钮 disabled (灰色 + cursor:not-allowed)
   ↓ tooltip: "该版本正在 1 个网关激活 (本机测试网关), 请先到「系统与网关」暂停所有引用再删除"
用户必须先去网关详情 → 暂停 v1.0.2
   ↓ active 引用清空
   ↓ 删除按钮 enabled
   ↓ 正常 delete-preview 流程 (显示历史影响, 用户输入驱动名确认)
```

#### 3.2 实施

`Drivers.vue` 子行删除按钮:
- `:disabled="targetsOfVersion(...).length > 0"` (基于现有 `targetsOfVersion()` helper, 已只含 active targets)
- `:title="versionDeleteTitle(...)"` 动态 tooltip 列出激活网关名
- `confirmDelete()` 函数加程序化守护 (防绕过 disabled): 检测到 active 引用 → alert + return

CSS 给 `.action-link:disabled` 加 opacity 0.4 + not-allowed 视觉反馈。

#### 3.3 后端 force 兜底保留

后端 `DELETE /api/drivers/<id>?force=true` 路径不动 — UI 不暴露, 但 SQL/curl 应急时可用 (磁盘故障/损坏包清理)。

### 四、Bug 修复: 删除后子行卡"加载中..."

#### 现象
点删除 → confirm 输入驱动名 → 提交 → 主行版本数 -1 ✓ 但子行永远显示"加载中..."。

#### 根因
`doDelete()` 流程:
```js
delete detail[ctxId]      // 清子行数据缓存
await reload()            // 重拉主列表
// ← 这里漏了一步: detail 已删, 但 expanded[ctxId] 还是 true
// 子行 v-if="!detail[id]" → 显示加载中, 但没人触发加载
```

#### 修复
`doDelete()` 在 `await reload()` 之后, 若该 driver 还在主列表且 `expanded[ctxId]=true`,
重新调 `GET /api/drivers/by-id/<id>/versions` 拉 detail。失败兜底 collapse 子行。

### 五、影响文件

| Type | Path | 改动 |
|---|---|---|
| M | `app/routes/drivers.py` | list_drivers 加 effective_status + running_gateways; get_driver 加 usage_targets (~70 行) |
| M | `frontend/src/views/Drivers.vue` | 主表列重构 + 子行 colspan + 禁删守护 + delete bug fix + CSS (~200 行) |
| M | `frontend/src/components/DriverDetailDrawer.vue` | 加生效范围区 + 删下载按钮 + statusClass helper (~70 行) |

### 六、验证

用户验收 6 项:
- ✅ 列表精简: 8 列, 生效状态徽章前移
- ✅ 子行横铺: 不再重复父行字段
- ✅ 详情抽屉: 当前生效范围区显示网关列表 + status
- ✅ v1.0.2 (active) 删除按钮 disabled + tooltip 提示去暂停
- ✅ v1.0.1 (无引用) 删除按钮可用, 删除后影响范围 0
- ✅ 删除后子行立即刷新, 不卡"加载中..."

### 七、关联

- 跟 G-020 「暂停 vs 删除」的语义拆分一致: 强制用户"先解绑再删除", 不给 force 强删的 UI 入口
- 配合 G-019.5 dataClass 升级: V_ZBBGJMX 等 RW 参数的下发功能独立立项, 跟本次驱动管理 UI 解耦

### 八、未做 (后续 TODO)

- **阶段 4** comm_logs.effective_version_id 加列 (日志版本溯源)
- **边缘 install_dir cleanup cron** (用户 #2 问题, 推荐 7 天 GC, 待单独立项)
- 版本级 effective_status (本次只到 driver 级)
- 列表筛选: 按 effective_status 过滤 ("仅看异常" / "仅看未指派")


---

## G-022 收尾批: rollback bug fix + 网关死表清理 + comm_logs 版本溯源

时间: 2026-05-15

阶段 1-3 后的 3 个独立小项一次性清掉, 让"驱动管理"功能闭环更干净。改动量小, 风险低。

### 一、A: 边缘 driver_sync rollback 修 zip_path 同步回退

#### 现状 bug
`_restore_lkg_inplace()` 在 rollback 时只回写 record 字段 (cloud_driver_id/version/sha256/spring_port), **不动 zip_path**。导致 record 跟文件系统不一致:

```
v1.0.2 安装失败 → rollback
  record.version=1.0.0 ✓ (回退正确)
  record.zip_path=/drive/...1.0.2/ ✗ (没回退, 还指新版 install_dir)
  _safe_start → 启的还是 v1.0.2 的 classes → health check 再失败 → 二次报警
```

G-019.5 timing fix 后 rollback 触发概率降低, 但仍存在 bug。

#### 修复
`netflex-edge-gateway/app/services/driver_sync.py:_restore_lkg_inplace()` 加 4 行: 按 driver_runtime install_dir 约定 `{DRIVER_ROOT}/{name}-{version}` 推回 lkg path 并赋给 `local.zip_path`。

### 二、B: 网关 driver_param / driver_alarm_code 死表清理

#### 现状
- `_refresh_manifest()` 每次 sync 拉云端 manifest 全删全插, 写入 driver_param / driver_alarm_code 两张表
- **grep 全代码确认**: 这两张表**完全无 SELECT**, 纯死表
- 浪费每次 sync 的 N 行 DELETE + INSERT, 浪费磁盘

#### 改动
| 文件 | 改动 |
|---|---|
| `app/models/driver.py` (edge) | 删 DriverAlarmCode / DriverParam class (共 ~30 行) |
| `app/models/__init__.py` (edge) | 删 import + __all__ |
| `app/services/driver_sync.py` (edge) | 删 import / 删 `_refresh_manifest()` / 删调用点 (~32 行) |
| **DB** | `DROP TABLE driver_param;`  `DROP TABLE driver_alarm_code;` (FK CASCADE, 无阻拦) |

#### 验证
- `SHOW TABLES LIKE 'driver_%'` → empty ✓
- 边缘 driver_sync 重启后第一轮: `{'targets': 1, 'restarted': 1, 'failed': 0}` 无 refresh_manifest 报错 ✓

### 三、C: comm_logs.effective_version_id 版本溯源

#### 背景
comm_logs 表没字段记录"该日志产生时网关激活的驱动版本"。前端 CommLogPanel 解释 paramCode
靠 `product_type.driver_version_id` (规则编辑基准), **不一定是当时实际跑的版本**。

#### Schema 改动

```sql
ALTER TABLE comm_logs ADD COLUMN effective_version_id INTEGER;
CREATE INDEX ix_comm_logs_eff_version_id ON comm_logs(effective_version_id)
  WHERE effective_version_id IS NOT NULL;
```

migration 加在 `app/__init__.py` G-016 段后, 老数据 NULL 不回填。

#### 写入路径

**平台 hook** `@log_edge_inbound` (comm_log_hook.py):
- 新增 `_resolve_effective_version_id(edge_sa_id, device_id)`:
  - 该网关只 1 个 active target → 直接用 applied_version_id or version_id
  - 多个 active target → 通过 device → product_type → 驱动版本 device_models 匹配
  - 推不出 → None
- `_record_inbound()` 写入 CommLog 时填这个字段

**边缘批量上传** `/api/comm-logs/batch` (routes/comm_logs.py):
- `rows.append()` 加 `'effective_version_id': item.get('effective_version_id')` 字段
- 边缘暂不送 → NULL (向后兼容, 不破坏老边缘)

#### 边缘侧 batch upload 暂不改

按 plan 本次只动平台. 边缘批量上传字段先空着, 后续单独补 (边缘需要自己算 active 版本)。

#### 验证 (部署后 2 分钟)

```sql
SELECT effective_version_id, COUNT(*)
FROM comm_logs WHERE ts > NOW() - INTERVAL '2 min'
GROUP BY effective_version_id;

 effective_version_id | count
----------------------+-------
                      |    39   ← 边缘 batch 上传 (本次未改, 预期 NULL)
                   14 |    17   ← 平台 hook 装饰器路径 (G-022 填了)
```

平台 hook 路径 100% 填充, 边缘 batch 暂保留 NULL, 符合 plan 设计。

### 四、不做 (推迟)

**D. 边缘 install_dir 周期清理 cron** — 调研报告评估:
- 改动量 52 行 + 需加 `Driver.lkg_install_dir` 字段
- MEDIUM 风险 (误删 lkg 目录破坏 rollback)
- 边缘磁盘当前不紧张 (1 网关)
- 未来当多网关 / 嵌入式小盘时再做, 记 TODO 到 `project_pending_features.md` 第 12 条

### 五、影响文件

#### 平台 repo (Netflex)
| Type | Path | 改动 |
|---|---|---|
| M | `app/models/comm_log.py` | 加 effective_version_id 列 + to_dict |
| M | `app/utils/comm_log_hook.py` | _resolve_effective_version_id + 写入路径 |
| M | `app/routes/comm_logs.py` | batch_ingest 读字段 |
| M | `app/__init__.py` | migration ALTER TABLE + index |

#### 边缘 repo (netflex-edge-gateway)
| Type | Path | 改动 |
|---|---|---|
| M | `app/services/driver_sync.py` | _restore_lkg_inplace 补 zip_path + 删 _refresh_manifest |
| M | `app/models/driver.py` | 删 DriverAlarmCode / DriverParam |
| M | `app/models/__init__.py` | 删 import + __all__ |
| **DB** | DROP TABLE driver_param / driver_alarm_code | 手工 SQL (无 migration 文件) |

### 六、累计 G 编号统计

驱动管理一系列改造完整闭环:
- G-019 读取层切换 (字典按 active 版本路由)
- G-019.5 dataClass 分类 + start.sh 硬编码 fix + timing fix
- G-020 「指派」vs「激活」语义拆分 + 历史 UI
- G-021 驱动库 UI 优化 + 生效徽章 + 禁删保护
- **G-022 收尾批: rollback fix + 死表清理 + 版本溯源** (本次)


---

## G-024 模拟光端机驱动落地（含准备 + B 系列 + N 系列）

时间：2026-05-16 ~ 2026-05-17

### 背景

收到驱动包 `udp_simulation_near_num-1.0.0.zip`，目标支持"1 近端机 + N 远端机共享 IP"的拓扑。完整改造覆盖：驱动注册 + 产品库绑定 + 元数据修复（一阶段）+ 边缘 schema/sync/compat 改造（二阶段）+ 前端 DeviceDrawer 表单改造（三阶段）。仅 F-1/F-2 现场联调 + O-1/O-2/O-3 驱动包标准化推迟到 G-025（等现场设备 + 重打 1.0.1）。

### 一、分析与计划（无代码改动）

- 项目根新增 `模拟光端机驱动分析报告.md`：基于 javap 反编译事实，确认驱动是 TCP（包名误导）/ codeMap key = `ip+"/"+devNumber` / 远端机靠 parent_id 关联近端机共享 IP / TCP 60003 + Spring 8039 端口
- 项目根新增 `模拟光端机驱动落地_plan.md`：识别 5 个 Blocker（B-1~B-5）+ 4 个非 Blocker（N-1~N-4）+ 3 个标准化（O-1~O-3），含 §0 上传后实测 + §-1 待查证核证结果

### 二、DB 数据改动（4 条 SQL）

#### C-1：上传驱动 ZIP（前端 admin UI）

- 复用 `driver_types.id=7 slug=udp_simulation_near_num`（之前预留的占位槽）
- 入库结果：
  - `drivers.id=10 name=和源模拟近远端机驱动 type_id=7`
  - `driver_versions.id=15 version=V1.0.0 spring_port=8039 sha256=5051450eb0...`
  - `driver_versions.device_models` 自动解析入库（共 10 款型号，但**带 `,DEV_JDJ`/`,DEV_YDJ` 后缀**，详 B-5）

#### C-2：10 个 ProductType 绑定 driver_version_id=15

```sql
UPDATE product_types SET driver_version_id = 15
 WHERE deleted_at IS NULL
   AND name IN ('智能光纤近端机', '智能光纤远端直放站')
   AND brand = '和源通信'
   AND model IN ('RFS-100 LT/M','RFS-400 LT/M','RFS-800 LT/M','RFS-88 LT/M',
                 'RFT-BDA110 LT/M','RFT-BDA310 LT/M','RFT-BDA410 LT/M',
                 'RFT-BDA400B LT/M','RFT-BDA810 LT/M','RFT-BDA88 LT/M');
-- UPDATE 10
```

10 款型号（id=10/11/12/13/14/63/64/65/66/67）driver_version_id 从 NULL → 15。

#### N-2：DriverType 友好名

```sql
UPDATE driver_types SET name = '和源模拟近远端机驱动' WHERE slug = 'udp_simulation_near_num';
-- UPDATE 1
```

`driver_types.id=7` name 从 `"未分类 (udp_simulation_near_num)"` → `"和源模拟近远端机驱动"`。

#### B-5：去 device_models 后缀（修 xml_parser 把驱动 xml `<model>` 原文存进 JSON 的副作用）

驱动 xml `<model>RFS-100 LT/M,DEV_JDJ</model>` 带 `,DEV_JDJ` 后缀，xml_parser 老老实实存进 `driver_versions.device_models` JSON 数组。G-017 边缘过滤代码（`routes/devices.py:159-163`）用 `ProductType.name IN edge_models OR ProductType.model IN edge_models` 字面比，`'RFS-100 LT/M' != 'RFS-100 LT/M,DEV_JDJ'` → 边缘 device_sync 拿空设备列表。

短期 SQL 修：

```sql
UPDATE driver_versions
   SET device_models = '["RFS-100 LT/M","RFS-400 LT/M","RFS-800 LT/M","RFS-88 LT/M",
                        "RFT-BDA110 LT/M","RFT-BDA310 LT/M","RFT-BDA410 LT/M",
                        "RFT-BDA400B LT/M","RFT-BDA810 LT/M","RFT-BDA88 LT/M"]'::json
 WHERE id = 15;
-- UPDATE 1
```

长期：重打驱动 1.0.1 时去掉 xml `<model>` 后缀（标准化 O-3），或改 xml_parser 按 `,` 分段（影响面更大，先不做）。

### 三、Blocker 改造（B-1 ~ B-4）

#### B-2：edge.device 表加 parent_id 列

`netflex-edge-gateway/app/models/device.py` 加列：

```python
parent_id = db.Column(
    db.Integer,
    db.ForeignKey('device.id', ondelete='SET NULL'),
    nullable=True, index=True,
)
```

`app/__init__.py` 加幂等 ALTER（沿用现有 try/except 吞错风格）：

```python
try:
    db.session.execute(text('ALTER TABLE device ADD COLUMN parent_id INT NULL'))
    db.session.commit()
    app.logger.info('[migrate] device.parent_id added')
except Exception:
    db.session.rollback()
try:
    db.session.execute(text('ALTER TABLE device ADD INDEX ix_device_parent_id (parent_id)'))
    db.session.commit()
    app.logger.info('[migrate] device.parent_id index added')
except Exception:
    db.session.rollback()
```

`to_dict()` 也加 `parent_id` 输出。**不加 DB 层 FK constraint**——简化迁移，删父行为靠 sync 应用层保证。

部署：`docker compose build gateway` + `up -d gateway`。container 启动后 migration log 显示 `[migrate] device.parent_id added` + `index added`。`DESCRIBE device` 看到 `parent_id int YES MUL NULL`。

#### B-1：device_sync 拉 device_channel_id + parent_id（两阶段解析，含双写避让 fix）

`netflex-edge-gateway/app/services/device_sync.py` 两处改：

1. `_cloud_to_local` 加 `dev_id` 字段。⚠️ **双写避让**：云端 `device_channel_id` 为 NULL/空 时**不输出** `dev_id` 字段，避免覆盖 G-018 L1 路径（驱动协议抓取硬件 devId）已经填好的值。只有云端非空时才作为权威值同步：

```python
out = {...}
cloud_channel_id = cloud_dev.get('device_channel_id')
if cloud_channel_id:
    out['dev_id'] = cloud_channel_id
return out
```

2. `sync_from_cloud` 第一阶段 upsert 后加**第二阶段 parent_id 解析**：

```python
db.session.flush()  # 让第一阶段 INSERT 拿到 local.id
cloud_id_to_code = {cd.get('id'): cd.get('device_code')
                    for cd in rows if cd.get('id') and cd.get('device_code')}
for cd in rows:
    code = cd.get('device_code')
    if cd.get('deleted_at') or not code: continue
    local = Device.query.filter_by(code=code).first()
    if local is None or local.deleted_at is not None: continue
    cloud_parent_id = cd.get('parent_id')
    if cloud_parent_id is None:
        if local.parent_id is not None:
            local.parent_id = None
            stats['parent_cleared'] += 1
        continue
    parent_code = cloud_id_to_code.get(cloud_parent_id)
    if not parent_code:
        stats['parent_skipped'] += 1   # 本批没父, 等下次全量 sync 自愈
        continue
    local_parent = Device.query.filter_by(code=parent_code).first()
    if local_parent is None or local_parent.deleted_at is not None:
        stats['parent_skipped'] += 1
        continue
    if local.parent_id != local_parent.id:
        local.parent_id = local_parent.id
        stats['parent_resolved'] += 1
```

验证：单元测试 3 cases (`cloud 有值` / `cloud None` / `cloud 空字符串`) 全过；端到端 sync 前后 dev_id='00 00 27 12' 不变（L1 路径数据被保护）。

#### B-3：compat.py /connect/getDriveParamAlarmInfo 改造

`netflex-edge-gateway/app/routes/compat.py` 三件事：

1. **新增远端机分支**：`device_type == 'far_end_machine'` 时按 ip 找近端机 → 用 `near.id` 找它名下的远端机。远端机不落 RejectedAttempt（让管理员通过近端机的 attempt 解决）：

```python
if device_type == 'far_end_machine':
    near = Device.query.filter_by(
        ip=ip, device_type='near_end_machine', deleted_at=None,
    ).first()
    if near is None:
        return _err(f'no near_end_machine registered for ip={ip}...')
    devs = Device.query.filter_by(
        parent_id=near.id, device_type='far_end_machine', deleted_at=None,
    ).all()
    dict_dev = near
    return _build_drive_param_alarm_resp(ip=ip, device_type=device_type,
                                         dict_dev=dict_dev, devs=devs)
```

2. **非远端机分支加 ip 过滤**（之前 SQL 没按 ip 过滤会跨套近端机串数据；信道机单 IP 场景没显现但是潜伏 bug）：

```python
devs = Device.query.filter_by(
    ip=ip, device_type=device_type, deleted_at=None,
).all()
```

3. **devCodeList 加 `devNumber` 字段 + ip fallback**：

```python
dev_code_list = [
    {
        'ip': d.ip or ip,                       # 远端机 d.ip=NULL, fallback 到近端机 ip
        'code': d.code,
        'devNumber': d.dev_id or '',            # ★ 关键: driver codeMap key 后半段
        'sn': d.sn or '', 'mn': d.mn or '',
    }
    for d in devs
]
```

抽出辅助函数 `_build_drive_param_alarm_resp` 收敛两路逻辑（远端机/非远端机均调用）。

验证：5 个 case 全过

| # | 场景 | 结果 |
|---|------|------|
| 1 | 信道机 ip=192.168.2.21 type=4 回归 | 1 条 devCode, `devNumber: "00 00 27 12"` |
| 2 | 远端机 type=3 无近端机 | errorNo=-1 + "no near_end_machine registered..." |
| 3 | 近端机 fixture type=2 | 1 条 devCode, `devNumber: "NEAR-001"` |
| 4 | 远端机 fixture type=3 (1 近 + 3 远) | **3 条 devCode, devNumber=REM-001/002/003 互不覆盖** |
| 5 | 未知 ip type=2 | RejectedAttempt +1 行 status=pending |

#### B-4 + N-1 + N-4：前端 DeviceDrawer.vue 三件套

`Netflex/frontend/src/components/DeviceDrawer.vue`：

- **B-4 远端机 IP 处理**：
  - `form.value` 加 `device_channel_id` 字段
  - 模板 IP 输入框 v-if 加 `form.type !== '远端机'` 排除条件
  - 远端机时改显示只读虚框 `<div class="ctrl-input-readonly">共享上级近端机的 IP — 驱动按 parent_id 关联</div>`
  - `handleSave` driver_managed IP 强校验跳过远端机：`if (hasCap('driver_managed') && form.value.type !== '远端机')`
  - `payload.device_ip` 远端机时强制 null（防触发 `uq_proj_ip` partial unique）
- **N-1 设备编号 (SBBH) 输入框**：
  - 仅近端机/远端机展示，必填 + mono 字体
  - `handleSave` 同 parent_id 下 device_channel_id 不重复校验（远端机）；近端机间 device_channel_id 不重复（全局）
  - `payload.device_channel_id` 携带
- **N-4 远端机分批安装提示横幅**：
  - 远端机时在"上级近端机"下拉之后显示橙色横幅"⚠️ 新增远端机后, 如果上级近端机已经在线, 需要在【网关详情】页重启对应驱动..."
- **CSS 配套**：加 `.ctrl-input-readonly` + `.hint-remote-restart-row .hint-banner` 样式（按 [feedback_ui_class_with_css] 必须同步）

部署：`docker run --rm -v $(pwd):/workdir -w /workdir node:20-slim npm run build`（vite build 1.63s）+ `docker cp dist/. netflex-app:/app/frontend/dist/` 零 downtime。`curl -s http://localhost:5003/ | md5sum` = host dist md5 = container dist md5 = `f190f834c3c5...` 三方一致。

视觉验证：用户截图确认三种 type 表单 + UI 走查通过。

### 四、未做（推迟到 G-025）

| ID | 改造 | 阻塞原因 |
|----|------|------|
| F-1 | 现场抓 TCP 报文确认 devNumber 字面格式 | 现场设备未到位 |
| F-2 | 1 近端 + 3 远端端到端联调 | 同上 |
| O-1 | 驱动 xml 每个 `<param>` 加 `<dataClass>` 分类标记（跟信道机 1.0.2 对齐）| 等 F-1 抓字面格式后一并重打 |
| O-2 | `bin/start.sh` 中 `APP_HOME` 版本字符串 → 重打时同步 sed | 同上 |
| O-3 | 重打 1.0.1 | 同上 |

### 五、影响文件

#### 平台 repo (Netflex)

| Type | Path | 改动 |
|------|------|------|
| **DB** | `drivers` | INSERT 1 行（id=10）|
| **DB** | `driver_versions` | INSERT 1 行（id=15）+ UPDATE device_models 去 ,DEV_JDJ/,DEV_YDJ 后缀 |
| **DB** | `driver_params` / `driver_alarm_codes` | xml_parser 自动入库（条数未计）|
| **DB** | `product_types` | UPDATE 10 行 driver_version_id |
| **DB** | `driver_types` | UPDATE 1 行 name |
| M | `frontend/src/components/DeviceDrawer.vue` | B-4 + N-1 + N-4 三件套（模板+script+CSS, +97 行）|
| M (dist) | `frontend/dist/` | vite build 产物（hash 化新 chunk）|
| 文件 | `D:\ETC_project\Netflex_claude_ni\模拟光端机驱动分析报告.md` | 新建（本地）|
| 文件 | `D:\ETC_project\Netflex_claude_ni\模拟光端机驱动落地_plan.md` | 新建（本地）|

#### 边缘 repo (netflex-edge-gateway)

| Type | Path | 改动 |
|------|------|------|
| M | `app/models/device.py` | B-2 加 parent_id 列 + to_dict |
| M | `app/__init__.py` | B-2 migration ALTER TABLE + index |
| M | `app/services/device_sync.py` | B-1 加 dev_id 字段（双写避让）+ 两阶段 parent_id 解析 |
| M | `app/routes/compat.py` | B-3 远端机分支 + ip 过滤 + devCodeList 加 devNumber + 抽辅助函数 |

#### 服务器其它

| Path | 说明 |
|------|------|
| `/tmp/udp_simulation_near_num-1.0.0.zip` | scp 上服务器（临时备份，可清理）|

### 六、待解决（开 G-025 前先确认）

| 项 | 影响 | 备选 |
|---|------|-----|
| EVERTAC 品牌 id=119/120 撞 model 字面 | G-017 多匹配 2 行，目前无害 | A. 软删；B. G-017 改优先 driver_version_id 关联 |
| 远端机分批添加要重启驱动 | UX 不友好 | N-4 前端加提示文案（已完成）；长期可考虑 driver 加 reload codeMap 接口（改 Java 源码，本期不做）|
| 现场设备未到位 | F-1/F-2 阻塞 | 一周内约 |
| device_sync 双写避让的副作用 | 云端管理员清空 device_channel_id 后边缘 dev_id 不会跟随清空 | 业务上 acceptable；未来需要明确清空可加 sentinel 或显式 PATCH 接口 |


---

## G-025 模拟光端机驱动业务闭环 (远端机轮询 / 参数下发 / UI 精细化)

时间: 2026-05-18

### 背景

G-024 完成基础落地后 (近远端机 parent_id + 转正 + 自动上线最小通路), 设备显示在线但
业务层面 7 个缺陷:

1. 设备参数 24 个 MNB_* 全部 "—" (driver 不知道该 query 哪些 paramCode)
2. 告警字典空白, 设备告警状态永远 0
3. CommLogPanel 按驱动过滤不准 (driver_name=NULL 跨视图混合)
4. 激活时间 / 最后活动时间显示时区错乱 (last_seen_at < active_time)
5. driver SynchronizationTask NPE 阻断后续 MakeCodeAndSendThread (devAlarmList=[] fastjson 反序列化成 null)
6. 直接添加新设备 / 远端机 driver codeMap 不刷新 (channelActive 只一次)
7. 没有配置下发链路 (用户不能编辑参数值)

### 根因 (跨多个层次)

#### 主线: G-022 删了字典 bootstrap, 留下 driver query 死循环

driver `MakeCodeAndSendThread.run` 字节码确认: 给设备发 query 命令的 paramCode 列表
唯一来源是网关 `/connect/getDriveParamAlarmInfo` 返回的 `devParamList`. 当前 edge
`_build_drive_param_alarm_resp` 从 `DeviceParam` 表 join 查 — 新设备 device_param 表
为空 → 返 `[]` → driver Phase 1 `if size > 0` 短路 → 不发 query → 表永远空 (鸡生蛋).

2.21 信道机有 16 个 V_* 参数值是因为 G-022 之前 `_refresh_manifest()` bootstrap 流程
在 2026-04-16 留下了占位行 (db 验证 earliest=2026-04-16 latest=2026-05-18). 新装的
sim driver (V1.0.1) 设备全部空表.

#### 远端机轮询完整机制 (反编译还原)

driver `deviceInfoTaskWorker` 字节码 line 246-309: 对每个 channel 内部, 遍历
`ConnectDriveResp.getDevCodeList()` 每个 entry 起独立 MakeCodeAndSendThread,
devNumber 不同. 实现了"近端机一个物理 TCP + 多个远端机透传"的轮询模型.

driver `OperationMachineController.modifyMachine` 字节码: `POST /operation/modify`
body 含 `devParamList` (JSON 字符串, 每条带 ip+code+paramCode+paramValue) + `type=1`.
内部从 `NettyConfig.codeMap` 反查 `ip+"/"+devNumber` 找物理 channel, 拼 SET 命令字节
通过 channel.writeAndFlush 发送. 这就是配置下发接口.

### 改造主轴

Fix A — `_build_drive_param_alarm_resp` 改为从 driver xml 实时解析:
按 device_type → DEV_X (DEV_JDJ/DEV_YDJ/DEV_XDJ/...) map 过滤 `<deviceParam>/<devType>`,
返回完整 paramList + alarmList. `@lru_cache(128)` 按 (driver_id, zip_path, device_type)
缓存避免重复 IO. 取代 G-022 删除的 _refresh_manifest bootstrap 流程, 数据流路径变成:

```
driver channelActive → 调 paramAlarmUrl → 网关读 xml schema → 返完整 paramList
  → driver Phase 1 给 codeMap 每个 devNumber 起 thread 发 query → 设备回数据
  → driver 调 /connect/updateDriveInfo → 网关写 device_param + 上行 platform device_param_values
```

Fix B — 新建 `app/services/driver_dispatcher.py` (130 行) + edge endpoint
`POST /api/admin/devices/by-code/<code>/write-params`. dispatch_param_write() 反查
device → 通过 device_type pattern 反查 driver → 调 driver:spring_port `/operation/modify`.
对远端机 ip=NULL 走 parent.ip fallback (保持跟 codeMap key 一致).

Fix C — platform `PATCH /api/devices/<id>/params` 同步转发 (timeout 15s) 到 edge,
前端 DeviceDetailDrawer 参数 Tab RW 字段加 "下发" 按钮, window.prompt 输入新值, 调 API
等驱动确认, 1.5s 后刷新参数值.

Fix D — `device_sync.py` 末尾 `inserted_types` 不空时, 按 device_type → driver pattern
map 反查 driver 调 `driver_runtime.stop+start`. 解决用户直接 POST /api/devices 路径
codeMap 不刷新问题, 跟 S2.1 promote-hook (转正路径) 互补覆盖. 一轮 sync 加多个同 type
设备只重启一次.

Fix E — `device_driver_info` endpoint 用现有 xml 解析的 devType 信息按当前设备
device_type 过滤 params; 告警按 alarmCode 命名约定 (`_JD/_YD/_XD/_DJ` hint) 过滤.
driver_params 表无 dev_type 列, 这是改动局限.

### 配套修复 (S 系列)

| ID | 范围 | 修法 |
|---|---|---|
| S2.1 | edge `ops.py` | promote-hook: rejected_attempts status='promoted' 时 stop+start 对应 driver |
| S2.2 | platform `driver_xml.py` | model 解析 `.split(',')[0]` 剥 `,DEV_*` 后缀, 防 G-017 ProductType.model 字面 in_() 全部失配 |
| S2.3 | edge `device_sync.py` | snapshot_iso 减 60s buffer 防 cursor 越过转正瞬间漏拉 |
| S2.5 | platform `DeviceDrawer.vue` | SBBH 提示加强: 协议字面 != 机身/LCD 显示 |
| S3.1 | platform `comm_log_hook.py` | last_seen_at naive vs aware 比较抛 TypeError 被 except 吞掉永远不写; 改用 datetime.utcnow() naive 跟 DB TIMESTAMP 一致 |
| S3.2 / S4.4 | platform `comm_logs.py` | API filter 加 `__gateway_global__` 特殊值映射 (device_id IS NULL AND driver_name IS NULL); 去掉 OR NULL fallback 让单驱动视图严格匹配 |
| S3.3 | platform `devices.py` | _BY_CODE_ALLOWED 加 last_seen_at; active_time 只在 d.active_time IS NULL 时接受 (首次语义) |
| S3.4 | edge `compat.py` update_drive_status | body 加 last_seen_at; active_time 改为只在 offline->online 翻转时传 |
| S3.5 | edge `compat.py` update_device_basic_info | 重写支持新驱动 paramCode/paramValue 形式; 4 个 C_SBXX_* (SBBH/SBSN/SBMN/ZDBH) 同时写 dev.sn/mn/dev_id + device_param 表 |
| S3.6 | edge `compat.py` + platform hook | comm_log driver_name 反查 `dev.driver_name or dev.device_type` fallback; hook 加中文->英文 device_type map ('近端机' -> 'near_end_machine') |
| S4.1 | platform `models/device.py` | last_seen_at `.isoformat() + 'Z'` 让浏览器识别 UTC 自动 +8h |
| S4.2 | edge `cloud_uplink.py` | `_resolve_driver_by_code` fallback `dev.driver_name or dev.device_type` |
| B1 | platform `CommLogPanel.vue` | watch 数组加 `() => props.driverName` 让切换驱动重新拉日志 (前 sprint deploy 漏 commit) |
| N-2 | edge `compat.py` _build resp | devAlarmList 空时塞 `_PLACEHOLDER` 防 driver fastjson 反序列化成 null 触发 NPE (Fix A 后正常路径覆盖, 此为兜底) |

### 修改文件

#### platform repo (Netflex)

| Type | Path | 说明 |
|------|------|------|
| M | `app/models/device.py` | S4.1 |
| M | `app/routes/devices.py` | S3.3 + Fix C endpoint + Fix E xml-based filter |
| M | `app/routes/comm_logs.py` | S3.2 / S4.4 |
| M | `app/utils/comm_log_hook.py` | S3.1 + S3.6 |
| M | `app/utils/driver_xml.py` | S2.2 |
| M | `frontend/src/views/GatewayDetail.vue` | S4.4 网关全局选项 |
| M | `frontend/src/components/CommLogPanel.vue` | B1 |
| M | `frontend/src/components/DeviceDrawer.vue` | S2.5 |
| M | `frontend/src/components/DeviceDetailDrawer.vue` | Fix C 下发按钮 + CSS |

#### edge repo (netflex-edge-gateway)

| Type | Path | 说明 |
|------|------|------|
| M | `app/routes/compat.py` | Fix A xml 解析 + N-2 + S3.5 重写 update_device_basic_info + S3.6 |
| M | `app/routes/ops.py` | S2.1 promote-hook + Fix B write_device_params endpoint |
| M | `app/services/cloud_uplink.py` | S4.2 |
| M | `app/services/device_sync.py` | S2.3 cursor buffer + Fix D 新设备自动重启 |
| A | `app/services/driver_dispatcher.py` | 新文件 Fix B (~130 行) |
| M | `docker-compose.yml` | 加 60003 TCP 映射 (SIMULATION_TCP_HOST_PORT) |

#### 服务器其它

| Path | 说明 |
|---|---|
| edge `.env` | 加 SIMULATION_TCP_HOST_PORT=60003 (.env 在 .gitignore 内, 不入 git) |
| `gateway_drive/udp_simulation_near_num-1.0.1.zip` | 本地重打 (start.sh APP_HOME 动态推导 + driVersion=V1.0.1 + bsdtar 兼容 Python zipfile) |
| platform DB `driver_versions` id=16 | UPDATE device_models 去 `,DEV_*` 后缀 (历史数据 hotfix, S2.2 后新上传自动正确) |

### 验证

- Fix A: edge `device_param` 表 2.13 出现 8 个 MNB_JD* 真实值 + 4 个 C_SBXX_* basic info
- Fix B: `curl edge:5000 .../write-params` 返 `{success: true}`, driver 收到命令字节给设备
- Fix D: kill driver -> driver_runtime 30-60s 拉起 -> 远端机出现在 codeMap -> updateDriveStatus 含远端 code -> 远端机 ONLINE; device_sync 检测新增设备自动触发
- Fix E: 2.13 近端机详情参数 Tab 7 项 MNB_JD*; 真实模拟远端机 lite 详情 17 项 MNB_YD*; 告警 Tab 同样分流 (近端 2 条 / 远端 6 条)
- S4.1: 设备详情时间字段 "激活" / "最后活动" 显示正确时序 (last_seen >= active)
- S4.4: CommLogPanel 选模拟近远端机驱动只显示该驱动相关流量; 切换到 "网关全局" 选项只看心跳/sync 等无设备关联流量

### 关键反编译证据

整套方案以反编译字节码为铁证, 不是猜测:

```
sim driver MNBUtil: hardcode 24 个 MNB_* + 4 个 C_SBXX_* 常量, 支持 driver xml 所有 paramCode
sim driver ServerHandler.channelActive: 调 paramAlarmUrl 拿 devCodeList, 入 codeMap (ip+/+devNumber -> code)
sim driver MakeCodeAndSendThread.run: 唯一从 ConnectDriveResp.getDevParamList() 取 paramCode 发 query
sim driver SynchronizationTask.deviceInfoTaskWorker: 对每个 channel 内的 devCodeList 多 entry 起独立 thread (远端机 routing 实现)
sim driver OperationMachineController POST /operation/modify: ip+code 在 codeMap 反查 devNumber 路由 + getSCommands 拼 SET 命令
channel driver: 完全相同 schema (channel + sim 是同套老 NetFlex driver 设计)
```

### 待做 / Follow-up

| 项 | 影响 | 备选 |
|---|---|---|
| driver_params 表加 dev_type 列 | FixE 现靠运行时 xml 解析, 性能可接受但耦合 xml 文件 | 加 migration + driver upload 时写入 |
| `<deviceAlarm>` xml 加 devType 字段 | FixE-2 现靠 alarmCode 命名约定, 不稳健 | 跟驱动方协调 xml schema 扩展 |
| driver hot-reload codeMap | Fix D 现每次新增设备触发整体重启 30-60s 中断 | 跟驱动方协调加 `POST /operation/reload-codemap` 接口, 需改 Java 源码 |
| 配置下发 type 参数 | 暂只用 type='1' 单设备模式; modifyMachine 还有 type!=1 分支没探查 | 看 SET 操作场景需要时再反编译完整 |


---

## G-026 设备参数下发抽屉打磨 + 通信日志驱动归属修正 + 驻波比标准化

时间: 2026-05-18

### 背景

G-025 把模拟光端机驱动业务闭环 (远端机轮询 + 参数下发链路 + UI 精细化), 用户后续反馈
打磨了 5 轮:

1. 设备参数 Tab 只显示 (写) 不能编辑 — 当前值列只是文本, 不像信道机那样有写入控件
2. 抽屉刷新按钮是 "全部刷新" 一锅端, 设备信息 Tab 又用 props 数据父组件不感知
3. 驻波比物理值上报是 ×10 整数 (15 表示 1.5), 落库时没还原标准
4. 参数下发的步进 / 小数支持没核实就上线了 — 反编译铁证 sim/channel 都只接整数
5. CommLogPanel 选模拟近远端机驱动后 0 条日志 — driver_name 字段存的是 device_type slug, 跟下拉真名字面不匹配

每个问题都不是孤立 UI 调整, 涉及"驱动协议铁证 / 数据形态语义 / 跨层标准化", 一个一个搞.

### 模拟光端机驱动 V1.0.2 (xml `<dataClass>` 补全)

G-025 落地后抽屉 24 个 RW 参数全部落 "其他" 块, 因为 sim driver `device-xml.xml` 没标
`<dataClass>` 字段. 信道机驱动 V1.0.2 早就标好了 (14/14 全 classified). 这次重打 sim
驱动 V1.0.2, 按 `powerRW` 划分 9 telemetry (R-only 光功率/温度/驻波比) + 15 config
(RW 衰减/门限/告警使能). 全 24 个 `<param>` 块加 `<dataClass>` 子节点.

打包: 服务器 `unzip` 解开 → `python3 patch_sim_xml.py` 加 24 个 dataClass + 改
`<driVersion>V1.0.2</driVersion>` + 改 `<description>` → `zip -qr` 重新打 (Linux
zip 自带 Info-ZIP 兼容 Python zipfile, 不用 bsdtar). 验证: `parse_device_xml` 实际
读 24 项 dataClass = {config: 15, telemetry: 9} ✓.

落点: `gateway_drive/udp_simulation_near_num-1.0.2.zip`. 用户在平台 UI 上传后生效.

### Fix A — 设备参数 Tab valType 控件 (Phase 1 全套)

#### A.1 按 valType 切控件

XML 注释里写过 `1:增减数字框 / 2:开关(1开,0关) / 3:下拉 / 4:文本输入`. 之前
G-024 Fix C 只给所有 RW 一个 "下发" 按钮弹 window.prompt, 极不优雅. 改成:

| valType | 控件 | 触发提交 |
|---|---|---|
| 2 | 自定义 CSS toggle | `@change` (toggle 即发) |
| 1 / 4 | `<input type=number/text>` | `@blur` 或 Enter |
| 3 | (退化文本, 当前驱动未用到) | 同上 |
| R-only | 直接显示文本 | — |

`val_scope='0,30'` 解析为 `{min: 0, max: 30}`, 加到 `<input min max>` 属性.

#### A.2 写入确认状态机 + 轮询比对

反编译铁证 (driver `OperationMachineController.modifyMachine`):

- sim driver `writeAndFlush(setBytes)` 后立刻 return SUCCESS, **不等设备回包**
- 设备回包后驱动异步调 `/connect/updateDriveInfo` 把新值 push 回平台
- 轮询周期: sim 60s, channel 120s — 这只是"设备不回包"的兜底, 正常 RTT 几百 ms

UI 状态机:
```
idle → (用户改值) → sending → (PATCH 200) → confirming
                              ↓ (PATCH 非200)
                              error ⛔ (3.5s 后回 idle)
confirming → (poll 2s 一次比对 current_value == target) → synced ✅ (1.5s 后回 idle)
confirming → (超时 sim 30s / channel 60s) → timeout ⚠️
```

实现: `paramStates` / `paramEditing` / `paramMsg` / `paramTimers` 四个 ref, 每个
paramCode 一份状态. 抽屉关闭 / 切设备时 `clearAllPolls()` 防 timer 泄漏.

#### A.3 整数限制 (反编译铁证 sim/channel 全部 RW 不支持小数)

反编译 `MNBUtil.pmap` 静态初始化, 全 15 个 sim RW paramCode 的编码:

| paramCode | pmap | 编码 |
|---|---|---|
| MNB_JDSXSJ / JDXXSJ / YDSXSJ / YDXXSJ (ATT) | `40/41 04\|04\|1` | 1 (整数) |
| MNB_JDXXSRGGL (过功率门限) | `54 04\|04\|7` | 7 (signed 整数) |
| MNB_YDXXSCQGL (欠功率门限) | `55 04\|04\|7` | 7 |
| MNB_YDXXZBBMX (驻波比告警门限) | `50 04\|04\|1` | 1 |
| MNB_GJSN_* (8 个告警使能) | `XX 02\|04\|1` | 1 |

**编码 1/7 都是 plain integer**. 没有任何 RW 使用编码 5 (×100 定点小数).
channel driver `SZBUtil.getSCommand` 也是 `intToHex(...)`, V_ZBBGJMX 同样整数.

用户输入 `5.5` → driver `Integer.parseInt("5.5")` 抛 NumberFormatException →
`getSCommands` 返 null → SET 静默丢弃, HTTP 还是返 SUCCESS, 前端轮询永远等不到 →
timeout. 表面无错本质失败.

UI 改: `:step="1"` + `commitFromInput` 加 `Number.isInteger(n)` 校验 +
placeholder/title 标 "整数". 越界 → 红色 ⚠ 3.5s 提示 + 回退原值.

#### A.4 范围连接符 + 输入框尺寸

`整数 0 ~ 30` 取代 `0,30`. 输入框 width 110→80px / padding 2/8→5/8 (高了 + 紧凑).

#### A.5 tab-aware 刷新 + 状态指示 + 时间戳 + 单设备 GET

原 refresh 按钮一锅端 ("设备信息" Tab 还实际是 no-op 因为数据从 props 来).
拆成三条路径:

| 当前 tab | 刷新动作 | API |
|---|---|---|
| 设备信息 | emit `refresh-device` 让父组件拉单条 | **新加** `GET /api/devices/<int:did>` |
| 驱动基本信息 / 设备参数 | 只刷 driverInfo | `/driver-info` |
| 告警 | 只刷 alarmHistory | `/alarms` |

刷新按钮 4 态着色 (`idle/sending/synced/error`), tooltip 跟随 tab 切. 旁边加
"上次更新 X 前" 时间戳, 每 10s tick 重算. 切告警时间窗 (`alarmRange`) 也只重拉
alarms 不再拖驱动一起.

单设备 GET 接口避免老办法 (拉整列表然后 find by id) 的列表抖动副作用: 表格不重排、
选中不丢, 父组件 (`Devices.vue`) 顺便用同条 row 更新 list 中对应位置. 404 → 自动
关抽屉 + toast "该设备已被移除".

#### A.6 配置下发 partial-failure + 审计

反编译铁证 channel driver controller 用 `list.get(0)` **只接受首条 paramCode, 多余
静默丢弃**; sim driver 才会遍历整 list 拼单帧 SET. `driver_dispatcher.py` 按
`device_type` 二选一:

- sim (`near_end_machine` / `far_end_machine`): 一次 POST 多 paramCode
- channel (`channel_machine`): 串行 N 次 POST, 每次单条, 间隔 200ms 防淹设备

返回结构加 `results[]` 让前端按 paramCode 区分成功/失败.

平台 `patch_device_params` 落 `device_op_logs` 行 `action=param_write`, detail
JSON 含 `[{paramCode, old_value, new_value, sent, errorMsg}]` + overall_error.
业务错统一 HTTP 200 + `success=false`, 让前端走 then 分支不依赖 status code.

### Fix B — 驻波比 ÷10 后端标准化

设备硬件上报驻波比是 ×10 整数 (15 表示 VSWR=1.5, 22 表示 2.2). 用户要求**在
后端统一变换, 让落库 + 任何下游页面都用标准值**.

实现: edge `compat.py update_drive_info` 入库前应用 transform map:

```python
_PARAM_VALUE_TRANSFORMS = {
    'MNB_YDXXZBB': 'vswr_div10',
    'V_ZBB':       'vswr_div10',
}
```

`vswr_div10` 用 Python `f'{v:g}'` 格式化: 11→"1.1", 22→"2.2", 10→"1" (整数省小数).

变换在**单点** (update_drive_info入站), 同步影响:
- 边缘 `device_param.value`
- 平台 `device_param_values.value` (因为 by_code uplink 列表用的就是 stored_val)
- 任何后续读取 (设备抽屉显示 / 健康度规则 / 报表)

**不影响下发** (RW 阈值用户输入 5 就传 5, transform 只在入站读取路径).

验证: 部署后 1 分钟驱动新一轮 query, DB 实测 `MNB_YDXXZBB 11 → 1.1`,
`V_ZBB 11 → 1.1` ✓.

老数据继续显示原值直到下一轮 query 覆盖 (sim 60s / channel 120s 内自愈), 不做
迁移避免误改非 VSWR 类 11.

### Fix C — 通信日志 driver_name 真名修正 + 网关全局重定义

#### C.1 问题

用户在 CommLogPanel 选 "和源模拟近远端机驱动" 后 0 条日志, 但在"网关全局" 反而
能看到该驱动相关的下发 / 心跳. 数据流向反了.

#### C.2 根因 (4 处历史偷懒)

| 位置 | G-024 S 系列偷懒 |
|---|---|
| platform `comm_log_hook.py:194` | `driver_name = device_type slug` (例 `near_end_machine`) |
| platform `comm_logs.py` 查询过滤 | `__gateway_global__` 限定为 NULL & device_id IS NULL (排他), 跟用户认知反过来 |
| edge `cloud_uplink.py _resolve_driver_by_code` | 返 `dev.driver_name or dev.device_type` slug |
| edge `compat.py _record_comm` | 同样 slug 兜底 |

但 CommLogPanel 下拉的值是 `drivers.name` 真名 (`udp_channel_machine` /
`和源模拟近远端机驱动`). 字面字符串跟 DB 不匹配 → 0 行.

更复杂: edge `drivers.name` 跟 platform `drivers.name` 命名不同 — platform 取
XML `<name>` (`和源模拟近远端机驱动` 中文), edge 取 XML `<uniqueKey>` 或包名
(`udp_simulation_near_num` 英文). 同一驱动两边两个名.

#### C.3 修法

新建 `normalize_driver_name(raw)` 三层匹配 (`platform/comm_log_hook.py`):

1. **Tier 1**: raw 已是 `drivers.name` 真名 → 原样返
2. **Tier 2**: raw 是中文 device_type ('信道机') 或英文 slug ('channel_machine')
   → CN→EN map → pattern → `drivers.name`
3. **Tier 3**: raw 含某 pattern token (`'udp_simulation_near_num'` 含 `'simulation'`)
   → 用该 device_type 的 patterns 反查
4. 都查不到 → 原样返 raw (不丢日志)

pattern map 含中文 token (`模拟近`, `近远端`, `信道`, `对讲`, `座充`) 兼容
platform/edge 两边命名差异:

```python
_DEVICE_TYPE_TO_DRIVER_PATTERNS = {
    'channel_machine':  ['channel_machine', 'channel', '信道'],
    'near_end_machine': ['simulation_near', 'simulation', 'near_end', '模拟近', '近远端'],
    'far_end_machine':  ['simulation_near', 'simulation', 'far_end', '模拟近', '近远端'],
    'walkie_talkie':    ['walkie', 'talkie', '对讲'],
    'charging_cabinet': ['charge', 'cabinet', 'znzc', '座充', '智能座充'],
}
```

落点:

| 文件 | 改动 |
|---|---|
| platform `comm_log_hook.py` | 加 `normalize_driver_name` + 设备相关用 device_type 反查; driver-self (e.g. `/api/drivers/me/report-status`) 用 body 的 `driver_name` slug → normalize |
| platform `comm_logs.py batch_ingest` | 收 edge 上传后 normalize 每条 |
| platform `comm_logs.py query` | 入参先 normalize 再过滤, 兼容前端传 slug |
| edge `cloud_uplink.py _resolve_driver_by_code` | pattern map 反查 (edge 局部 drivers) |
| edge `compat.py _record_comm` | 复用 `_resolve_driver_by_code`, 不再 device_type slug 兜底 |

#### C.4 网关全局语义反转

用户定义: **"网关全局 = 网关全部通信内容 (含所有驱动 + 设备 + 网关层流量)"**.
G-024 S4.4 把它做成"无 device_id 且无 driver_name"(排他)反了.

改: `query_comm_logs` 收 `__gateway_global__` → 无 driver_name 过滤. 前端
`GatewayDetail.vue` dropdown 文案 "网关全局 (心跳/sync/陌生访问)" → "网关全局 (全部)".

#### C.5 历史数据迁移

```sql
UPDATE comm_logs SET driver_name = '和源模拟近远端机驱动'
  WHERE driver_name IN ('near_end_machine','far_end_machine');  -- 6634 行
UPDATE comm_logs SET driver_name = 'udp_channel_machine'
  WHERE driver_name = 'channel_machine';  -- 41151 行
```

总 47785 行迁好, 下拉立即生效.

#### C.6 验证

| 名称 | normalize 结果 |
|---|---|
| `'udp_simulation_near_num'` (edge 局部) | `'和源模拟近远端机驱动'` |
| `'channel_machine'` (device_type slug) | `'udp_channel_machine'` |
| `'near_end_machine'` (slug) | `'和源模拟近远端机驱动'` |
| `'和源模拟近远端机驱动'` (已真名) | 原样 |
| `'udp_channel_machine'` (已真名) | 原样 |

部署后 2 分钟入库分布: `udp_channel_machine 141 / 和源模拟近远端机驱动 56 / 空 295`.
空那批是 talkie-reports + `/connect/getDriveParamAlarmInfo` 等 driver-self
无设备绑定路径, 留作下轮 follow-up.

### 修改文件

#### platform repo (Netflex)

| Type | Path | 说明 |
|------|------|------|
| M | `app/routes/devices.py` | + `GET /api/devices/<id>`(单设备) + `_log_param_write` 审计 + 平台 PATCH params 返 200/`success=false` |
| M | `app/utils/comm_log_hook.py` | + `normalize_driver_name` + 中文 token + body driver_name 提取 + 真驱动名反查 |
| M | `app/routes/comm_logs.py` | batch_ingest normalize + 网关全局=全部 + query 入参 normalize |
| M | `frontend/src/components/DeviceDetailDrawer.vue` | Phase 1 全套: valType 控件 + 状态机 + poll + tab-aware refresh + 时间戳 + 整数 + `~` 连接符 + 输入框样式 |
| M | `frontend/src/views/Devices.vue` | + `@refresh-device` emit handler → 单设备 GET 替换 detailDevice + 表格同步 + 404 优雅关 |
| M | `frontend/src/views/GatewayDetail.vue` | 网关全局文案 "全部" |

#### edge repo (netflex-edge-gateway)

| Type | Path | 说明 |
|------|------|------|
| M | `app/services/driver_dispatcher.py` | `_DEVICE_TYPE_RULES` (sim batch / channel 串行) + `results[]` partial-failure |
| M | `app/services/cloud_uplink.py` | `_resolve_driver_by_code` 走 pattern map + 中文 token |
| M | `app/routes/compat.py` | + `_PARAM_VALUE_TRANSFORMS` VSWR ÷10 入库前应用 + `_record_comm` 复用 `_resolve_driver_by_code` |

#### 服务器其它

| Path | 说明 |
|---|---|
| `gateway_drive/udp_simulation_near_num-1.0.2.zip` | XML 24 个 `<param>` 加 `<dataClass>`, driVersion V1.0.2 (本地包, 用户 UI 上传) |
| platform DB `comm_logs` | UPDATE 47785 行: slug → 真驱动名 (`near_end_machine`/`far_end_machine` → `和源模拟近远端机驱动`; `channel_machine` → `udp_channel_machine`) |

### 待做 / Follow-up

| 项 | 影响 | 备选 |
|---|---|---|
| driver-self 路径补 driver_name | talkie-reports / `/connect/getDriveParamAlarmInfo` 等无设备绑定路径仍 NULL (网关全局能看, 单驱动看不到 — 量约 295/分钟) | edge `compat.py` form 加 `driveName` 字段提取 + platform talkie-reports hook 加 `talkieId → device → driver` 反查 |
| `device_param_values` 时序写入 | telemetry hypertable 早已建好但还没 INSERT, 当前抽屉读的是覆盖式单值 (`device_param_values.value`) | edge update_drive_info hook 加 `INSERT INTO device_telemetry_ts`, telemetry data_class 才写 |
| 告警事件 hypertable | alarms 表是 OLTP heap, 同 device+type 重复触发被 unique partial index 合并; 业务"告警时序"语义缺失 | 新建 `alarm_events (ts, device_id, alarm_code, action='raised/cleared')` hypertable + alarms hook 同步写 events |
| `device_op_logs` UI | 审计已落库但前端没列表/详情入口 | 设备抽屉新增"操作日志" Tab |

## G-031 告警降噪模块 (2026-05-20) — A schema + B engine + C UI 全期落地

### 背景

项目总览第一期触发的健康度告警 + 设备规模化后, 告警列表预计会出现以下噪声场景:
**抖动**(临界值波动) / **风暴**(网关掉线下挂设备齐告) / **维护期**(计划检修告警污染) /
**设备静默**(已知失效设备) / **关联抑制**(父子设备 N 倍告警) / **重复**(同设备同码反复刷新).

噪声让健康度算分被无效告警拉低, 也让用户看真正问题时分心. 本模块提供 6 类降噪规则,
落地后:

- 告警入库时按规则打标 (`suppressed_by` / `suppressed_reason` / `affects_health` 等 6 列),
  默认不出现在告警列表 + 不参与健康度算分
- 留作审计完整入库 (跟 G-027 alarm 链路对齐)
- 规则增删改后异步重算所有 active 告警 (R5 reactor)
- 维护窗口结束后自动恢复 (R2 scheduler 每 1 min 扫描)

设计落地: `~/.claude/plans/g031-alarm-noise-reduction.md` (~360 行, 13 项决策, 4 轮迭代).

### 4 阶段拆分 (~5 天)

| 阶段 | 内容 |
|---|---|
| A.1 schema | 新表 `alarm_noise_rules` + `alarm_maintenance_windows` + `alarms` 加 6 列 + `health_score_history` 加 `denoise_enabled` |
| A.2 时序 | `alarm_events` TimescaleDB hypertable + 3 处写入钩 (occurred / cleared / handled) |
| A.3 引擎 | `noise_engine.py` 6 规则判定 + 10s TTL 规则缓存 + `evaluate / apply_to_alarm / reevaluate_for_rule` |
| A.4 入库钩 | `batch_report_alarms` + `parameter_alarm_service` 入库瞬间调 `apply_to_alarm` 打标 |
| B.1 CRUD | 8 endpoint (列表 / 详情 / 增删改 / preview / affected-alarms / maintenance-window) + R5 reactor 触发 + correlation 校验 |
| B.2 反抑 | scheduler 每 1 min 扫窗口刚过期的 maintenance rule, 把它抑制的 active 告警 suppressed_by 清空 + affects_health 恢复 |
| B.3 健康度联动 | `health_calculator` query 加 `affects_health=true` 过滤 + scheduler 写 history 时填 `denoise_enabled=true` |
| C.1 顶部 Tab | AlarmRuleTemplates.vue 加水平 Tab 切换 (规则模板 \| 降噪规则) |
| C.2 新页 | AlarmNoiseRules.vue (新, 1300 行) — 列表 + 6 类编辑器 + 抽屉式说明 + 预览 + 命中明细 |
| C.3 告警列表改造 | AlarmsRealtime.vue 顶部加 3 Tab (未屏蔽 / 全部 / 已屏蔽) + 后端 `?suppress=hidden\|only` 过滤 + 已抑制行灰化 + 根因链 + 6 类彩色标签 |

### 关键设计 (3 处取舍)

#### 1. 入库时打标 (snapshot) vs 入库前拦截 vs 查询时实时算

用户选 **入库后打标** —— 留全审计 + 用户可"查看全部"反查 + 健康度算分按 `affects_health` 冗余列 query 零侵入.

#### 2. 规则变更生效 — 当前 vs 历史

| 维度 | 行为 |
|---|---|
| 当前发生的告警 | R5 reactor 异步扫所有 `status='pending'` 告警, 数秒内重新打标, 健康度下次 5min 周期立即反映 |
| 历史 `health_score_history` | **不重算** —— 历史是"那一刻的事实", 启用降噪不回溯改写. 前端时序图 (后期落地) 加竖线标"降噪启用时刻" 防误读 |

#### 3. scope 颗粒度 (C 修订)

原设计 4 级 (global/project/system/device), 用户反馈"单项目部署, 全局和项目同级 + 设备级不需要" → 简化为 **2 级 global + system**.
silence (设备静默) 通过 system scope + alarm_codes 白名单组合实现, 不影响功能.

### 数据模型

```sql
-- 降噪规则主表
CREATE TABLE alarm_noise_rules (
    id SERIAL PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    rule_type VARCHAR(16) NOT NULL,
        -- 'flapping' | 'storm' | 'maintenance' | 'silence' | 'correlation' | 'rate_limit'
    scope_type VARCHAR(16) NOT NULL DEFAULT 'global',  -- 'global' | 'system' (C 修订收口)
    scope_id INTEGER,
    alarm_codes JSONB DEFAULT '[]'::jsonb,
    driver_version_id INTEGER REFERENCES driver_versions(id) ON DELETE SET NULL,
    params JSONB NOT NULL DEFAULT '{}'::jsonb,
    exclude_from_health BOOLEAN NOT NULL DEFAULT TRUE,
    enabled BOOLEAN NOT NULL DEFAULT TRUE,
    priority INTEGER NOT NULL DEFAULT 100,
    created_by INTEGER REFERENCES users(id) ON DELETE SET NULL,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
    deleted_at TIMESTAMPTZ  -- soft delete
);
-- 索引: rule_type+enabled (活跃规则查询) + scope (R5 reactor scope 筛选)

-- 维护窗口子表 (V1 一对一; V2 可扩周期性)
CREATE TABLE alarm_maintenance_windows (
    id SERIAL PRIMARY KEY,
    rule_id INTEGER NOT NULL REFERENCES alarm_noise_rules(id) ON DELETE CASCADE,
    start_at TIMESTAMPTZ NOT NULL,
    end_at TIMESTAMPTZ NOT NULL,
    note TEXT,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

-- alarms 加 6 列
ALTER TABLE alarms
    ADD COLUMN suppressed_by INTEGER REFERENCES alarm_noise_rules(id) ON DELETE SET NULL,
    ADD COLUMN suppressed_reason VARCHAR(16),  -- 同 rule_type 枚举
    ADD COLUMN suppressed_at TIMESTAMPTZ,
    ADD COLUMN correlation_root INTEGER REFERENCES alarms(id) ON DELETE SET NULL,
    ADD COLUMN suppressed_count INTEGER NOT NULL DEFAULT 0,
    ADD COLUMN affects_health BOOLEAN NOT NULL DEFAULT TRUE;
-- idx_alarms_visible (status, suppressed_by) WHERE suppressed_by IS NULL — 用户视图主索引

-- alarm_events 时序流水 (R4: 真翻转检测)
CREATE TABLE alarm_events (
    id BIGSERIAL,
    alarm_id INTEGER NOT NULL REFERENCES alarms(id) ON DELETE CASCADE,
    device_id INTEGER NOT NULL,
    alarm_code VARCHAR(20) NOT NULL,
    event_type VARCHAR(16) NOT NULL,  -- 'occurred' | 'cleared' | 'handled' | 'reopened'
    occurred_at TIMESTAMPTZ NOT NULL,
    PRIMARY KEY (id, occurred_at)
);
SELECT create_hypertable('alarm_events', 'occurred_at', chunk_time_interval => '7 days');

-- health_score_history 加 denoise_enabled (R3: 防误读 marker)
ALTER TABLE health_score_history ADD COLUMN denoise_enabled BOOLEAN NOT NULL DEFAULT FALSE;
```

### 6 规则判定 (noise_engine.py)

| 规则 | 判定算法 | 性能 |
|---|---|---|
| **flapping** | 近 `window_sec` 内查 `alarm_events` 同 (device, code) 的 `occurred ↔ cleared` 翻转次数 ≥ `flip_threshold` | hypertable 时间段查 |
| **storm** | 近 `window_sec` 内 `alarms` 同 (system, code) `COUNT(*) ≥ count_threshold` (首条放行) | partial index 上 COUNT |
| **maintenance** | `alarm_maintenance_windows` 命中 (`start_at <= NOW() <= end_at`) | 索引扫 |
| **silence** | `params.absolute_until > NOW()` OR daily window 含当前时间 | 内存判断 |
| **correlation** | `device.parent_id` 不空 + 父设备有 `rule.alarm_codes` 名单内的 active 告警 | 1 次父告警 query |
| **rate_limit** | `alarm.alarm_times >= count_threshold` (V1 占位, V1.1 接推送通道时生效) | 当前不触发 |

多规则命中按 `priority` 升序 (数字小 = 高优) 取首条, 命中后写入 `alarm.suppressed_by/_reason/_at` + `correlation_root` (仅 correlation).

规则列表 **10s TTL 内存缓存**, 规则变更后 `invalidate_cache()` 强制重读. 规则数预期 < 100,
每次 `evaluate(alarm)` 平均 1 次 lookup + 至多 1 次 COUNT/查询.

### R5 reactor (规则变更 → 重算 active 告警)

`reevaluate_for_rule(rule_id)` 跑 status='pending' 全量告警:
- 对每条 alarm 重跑 `evaluate()`, diff 比对 `(suppressed_by, suppressed_reason)` 是否变化
- 变化则 UPDATE alarms 字段 + 同步 affects_health + correlation_root
- 实测 11 条 active 告警 ~5ms 内完成

触发点: `POST/PATCH/DELETE /api/alarm-noise-rules` 在成功响应后 `scheduler.add_job(reevaluate_for_rule, args=[rid], run_date=now+1s)` 异步触发 (不阻塞 API).

### R2 反抑 scheduler (维护窗口结束自动恢复)

```python
# __init__.py _maybe_start_scheduler 内
@scheduler.scheduled_job('interval', minutes=1, id='g031_noise_window_release')
def _job_release_expired_maintenance():
    # 找窗口刚过期 (< 5 min 内)
    expired = AlarmMaintenanceWindow.query.filter(
        AlarmMaintenanceWindow.end_at < now,
        AlarmMaintenanceWindow.end_at > now - timedelta(minutes=5),
    ).all()
    # 对应规则抑制的 active 告警 UPDATE: suppressed_by=NULL + affects_health=True
```

复用 G-027 health_score scheduler 同体系 (文件锁 `/tmp/netflex-scheduler.lock` 防多 worker 重复).

### C UI 关键设计

#### 顶部 Tab (AlarmRuleTemplates.vue)

不动现有 templates 内容, 加 4 行 HTML + 1 个 ref + 几行 CSS 就能切换:

```html
<div class="g031-top-tabs">
  <button :class="['g031-tab', { active: topTab === 'templates' }]" @click="topTab='templates'">规则模板</button>
  <button :class="['g031-tab', { active: topTab === 'noise' }]" @click="topTab='noise'">降噪规则</button>
</div>
<AlarmNoiseRules v-if="topTab === 'noise'" />
<div v-show="topTab === 'templates'" class="layout">原内容</div>
```

#### 抽屉式说明 (跟 HealthRules.vue 一致, C 第 1 次修订)

工具栏右侧"降噪规则说明"按钮 → 540px 右侧抽屉 (`<Teleport to="body">` + `.doc-mask` + `.doc-drawer`), h4 紫色左 border + `doc-table` 浅灰头 + `doc-intro` 蓝色淡底 — 全套类名跟 HealthRules 对齐.

内容 8 节: 总览 / 为什么需要降噪 / 6 种降噪方式 / 作用范围 / 与健康度关系 / 变更生效时间 / 维护窗口恢复 / 被屏蔽告警在哪查 / 实际操作建议.

#### 告警码白名单数据源 (C 第 2 次修订, 用户关键反馈)

**原方案**: 拉 `/api/alarm-codes` 全局静态字典 → **错** — 字典是 Sprint 1 种子 30 条数字码 (1-41), 跟当前驱动 (`V_GJZT_*` / `MNB_*`) 不对齐, 自定义参数告警也漏掉.

**修订**: 加 `GET /api/alarm-noise-rules/applicable-codes?scope_type=global|system&scope_id=X` —— 数据源 `System.alarm_template_id → AlarmRuleTemplateItem`:
- 全局 = 所有挂模板的系统 union
- 系统级 = 该系统模板内的 alarm_code 集合
- 自动包含事件告警 + 自定义参数告警
- 名称从 `DriverAlarmCode` 反查 (跟实际驱动版本对齐)
- 下拉项右侧附"事件 / 参数 / 事件+参数" trigger_type 标签

#### active driver_version 过滤 (C 第 3 次修订)

排查发现下拉显示了 `V_ZBB` (信道机驻波比参数告警), 但用户在告警规则模板页看不到. 根因:
- `V_ZBB` 配在 `driver_version_id=2` (udp_channel_machine v1.0.0)
- 当前 active 是 `driver_version_id=14` (V1.0.2, 通过 driver_targets)
- AlarmRuleTemplates UI 正确过滤了非 active 版本, 但我的 applicable-codes 漏过滤

修订 `applicable-codes` 加 active driver_version 过滤:
```python
active_vids = {dt.applied_version_id for dt in DriverTarget.query.filter(...)}
items_q = items_q.filter(or_(
    AlarmRuleTemplateItem.driver_version_id.is_(None),
    AlarmRuleTemplateItem.driver_version_id.in_(active_vids),
))
```

同时 hard-delete `alarm_rule_template_items` 表里 `id=7` 这条历史残留 (V_ZBB on v=2).

#### 告警列表 3 Tab (AlarmsRealtime.vue, C.3)

`?suppress=hidden|only` 后端过滤:
- `hidden` (默认 Tab "未屏蔽"): `WHERE suppressed_by IS NULL`
- `only` (Tab "已屏蔽"): `WHERE suppressed_by IS NOT NULL`
- absent (Tab "全部"): 无过滤

UI 视觉:
- 行级 `row-suppressed` class: `opacity: 0.55` + 浅灰底
- 等级 cell 后加 6 种彩色标签 (抖动/风暴/维护/静默/关联/限频)
- correlation 行额外显示 `-> #根因 ID`
- 标签 `title` 显示"来自降噪规则 #ID"

### 风险与待解决

| 项 | 状态 | 后续 |
|---|---|---|
| C.4 健康度时序图加 "降噪启用" marker line | **推迟** | HealthRules.vue 中未发现 echarts 时序图组件, 可能在大屏 (`OverviewRealtimePanel`, 另一对话在改, 暂不动). DB 列 `denoise_enabled` 已就绪, 待图表组件落地时直接读 |
| `rate_limit` 真生效 | **占位** | V1 占位返 False (`alarm_times >= K` 检查没意义因 batch_report 已折叠累加). V1.1 与推送通道对接时, 在 push hook 读规则阈值决定推不推 |
| 周期性维护窗口 (每周三 23:00-01:00) | V2 | 当前 maintenance window 是一次性 |
| 多命中 audit log | V1.1 | 目前多规则命中只记首条 (priority 顺序), 其他命中规则不记录 |
| `alarm_codes` 全局字典 (Sprint 1 30 条种子) | **历史遗留** | C 修订后无 UI 调用, 但 alarms.py / export.py 仍 4 处用做 fallback name lookup. 不删 (兼容), 不维护 (新告警码全走 DriverAlarmCode 路径) |
| AlarmsHistory.vue 加同样 3 Tab | **未做** | 历史告警通常希望看到全部, 没强烈降噪诉求. 用户反馈后再加 |

### 修改文件

#### platform repo (Netflex)

| Type | Path | 说明 |
|------|------|------|
| M | `app/__init__.py` | A.1 schema migrations (4 表/列) + A.2 alarm_events hypertable + B.2 反抑 scheduler + B.3 denoise_enabled 写入 |
| M | `app/models/__init__.py` | 加 AlarmNoiseRule / AlarmMaintenanceWindow / AlarmEvent import 到 `__all__` (避免 SQLAlchemy FK 字符串引用未注册报 NoReferencedTableError) |
| M | `app/models/alarm.py` | Alarm 加 6 列 (suppressed_by/_reason/_at/correlation_root/suppressed_count/affects_health) + AlarmEvent 类 + to_dict 同步 |
| N | `app/models/alarm_noise.py` | AlarmNoiseRule + AlarmMaintenanceWindow 模型 + RULE_TYPES/SCOPE_TYPES 枚举 |
| M | `app/models/health.py` | HealthScoreHistory 加 denoise_enabled 列 |
| M | `app/routes/__init__.py` | 注册 alarm_noise blueprint |
| M | `app/routes/alarms.py` | A.2 三处事件流写入钩 (insert→occurred / 恢复→cleared / handle→handled) + A.4 入库时 noise_engine.apply_to_alarm + C.3 list_alarms 加 `?suppress=hidden\|only` 过滤 |
| N | `app/routes/alarm_noise.py` | 8 endpoint CRUD + R5 reactor 触发 + correlation 校验 + applicable-codes (C 修订 + active version 过滤) |
| N | `app/services/noise_engine.py` | 6 规则判定 + 10s TTL 缓存 + evaluate / apply_to_alarm / reevaluate_for_rule |
| M | `app/services/parameter_alarm_service.py` | 参数告警入库时同步调 noise_engine.apply_to_alarm |
| M | `app/services/health_calculator.py` | open_alarms query 加 `Alarm.affects_health.is_(True)` 过滤 (降噪命中告警不算分) |
| N | `frontend/src/views/AlarmNoiseRules.vue` | 全新页 (~1300 行): 列表 + 6 类编辑器 + 抽屉式说明 + 预览 + 命中明细 + 告警码多选 + 系统下拉 + 健康度联动开关 |
| M | `frontend/src/views/AlarmRuleTemplates.vue` | 顶部加水平 Tab 切换 (规则模板 \| 降噪规则) |
| M | `frontend/src/views/AlarmsRealtime.vue` | 顶部加 3 Tab (未屏蔽 / 全部 / 已屏蔽) + 已抑制行灰化 + 6 类彩色标签 + 根因链 |

#### 服务器其它

| 操作 | 说明 |
|---|---|
| `DELETE FROM alarm_rule_template_items WHERE id=7` | 清 V_ZBB 历史残留 (配在 driver_version_id=2 即 udp_channel_machine v1.0.0, 早已被 V1.0.2 取代) |

### e2e 验证清单 (全部通过)

| 项 | 结果 |
|---|---|
| A.1 schema | alarm_noise_rules / alarm_maintenance_windows / 6 cols / denoise_enabled / 6 indexes 全部 psql `\d` 验证 |
| A.2 事件流 | POST /api/alarms/batch (alarm_value=1) → alarm_events 写 occurred; alarm_value=0 → 写 cleared; POST /api/alarms/`<id>`/handle → 写 handled, 3 个 hook 全部 e2e |
| A.3 noise_engine | 6 规则各 1 正 1 反例 + priority 优先级 + apply_to_alarm 字段写入 + reevaluate_for_rule 启停后正确恢复, 共 7/7 smoke pass |
| A.4 入库钩 | silence 规则覆盖 V_E2E_A4 → POST /api/alarms/batch 立即 suppressed_by 填好, affects_health=false |
| B.1 CRUD | 8 endpoint e2e: POST (含 correlation 空 alarm_codes 校验 400) / GET list (含 hit_count_7d) / GET detail (含 maintenance_windows) / PATCH / DELETE (soft) / preview / affected-alarms / maintenance-window |
| B.2 反抑 | maintenance 窗口设 [now-1s, now+2s], 创建 alarm 在窗口内 suppressed; 3s 后 scheduler 扫描, 告警 suppressed_by → NULL, affects_health → True |
| B.3 健康度联动 | 启用降噪规则前后 health_score 有台阶变化, health_score_history 新行 denoise_enabled=true |
| C 数据源 | `/api/alarm-noise-rules/applicable-codes` global → 10 条 active driver_version 的告警码, V_ZBB 已不出现 |

### 部署

`make deploy` (frontend build + 容器 recreate) 共 6 次, smoke 全通 (area.py SHA 一致 + beacons API 200 + app create OK).

### 关联

- 设计 plan: `~/.claude/plans/g031-alarm-noise-reduction.md`
- 用户说明文案草稿 (已嵌入 AlarmNoiseRules.vue 抽屉): `d:/tmp/g031_a1/user_doc_noise_rules.md`
- 依赖 G-027 (告警链路复活) + G-028 (告警规则模板) + G-029 (健康度白名单)


---

## G-032 + G-033 通话录音业务模块全期落地 (2026-05-21)

设计 plan: `~/.claude/plans/swirling-zooming-newt.md` (4 sprint 切片), 实际分两次 commit:
- **G-032** (云端仓库) — Sprint 0 + Sprint 1: schema + CRUD/统计 + 前端 CallRecordings.vue
- **G-033** (边缘网关仓库) — Sprint 3: 网关 7d 过渡缓存清理 + ops 上行链路统计

Sprint 2 (.driver ZIP V1.0.3 + SZBUtil.class 热补) 不在 git 仓库内, 已在 [server_changelog vol1] `驱动 ZIP 重打` 系列条目记录。

### G-032 Sprint 0 后端

| 文件 | 改动 |
|---|---|
| `app/__init__.py` | recordings 表 ALTER 加 device_code/file_path/original_name/mime_type/gateway_id/deleted_at; file_name 改 nullable; 索引重建为 partial (WHERE deleted_at IS NULL) |
| 新 `app/routes/call_recordings.py` | C.1 list + C.2 detail + C.3 stats + C.4 trend + C.5 distribution + C.5.1 duration-buckets + C.6 top + C.7 stream + C.8 download + C.9 multipart upload + C.10 soft delete (共 10 端点) |
| `app/models/recording.py` | 字段对齐云端为主 + 网关过渡的存储模型; 时区按 Sprint -1 架构 DB naive UTC, to_dict 输出原 UTC 让前端转项目时区 |
| `app/routes/__init__.py` | 注册从老 recordings 切到 call_recordings |
| 删 `app/routes/recordings.py` | 整文件删除 (199 行老"管理员手动上传"语义) |

存储路径: 云端 `uploads/recordings/{project_id}/{YYYY}/{MM}/{DD}/{uuid4}.mp3`, 原驱动文件名进 `original_name` 字段做排错保留。

### G-032 Sprint 1 前端

| 文件 | 改动 |
|---|---|
| 新 `frontend/src/views/CallRecordings.vue` | 顶部 Tab 切换 [数据分析\|通话列表]; 数据分析: 周期切换 (今日/本周/本月/近30天/自定义) + 4 卡 (总通话/总时长/活跃设备/有效率) + 趋势 line+bar + 类型饼 + 时长 7 桶 + 设备/人员 TOP10; 通话列表: 多维筛选 + 表格 + 播放抽屉 (audio Range 自动) + 下载 |
| `frontend/src/router/index.js` | /recordings → /call-recordings, name → CallRecordings |
| `frontend/src/layouts/MainLayout.vue` | "录音管理" → "通话录音" |
| 删 `frontend/src/views/Recordings.vue` | 整文件删除 (517 行) |
| `.gitignore` | 加 `uploads/recordings/*` 保留 `.gitkeep` |

ECharts 复用项目已有 `echarts@6.0` + `vue-echarts@8.0` (OverviewScreen 引入), 零新增依赖。

### G-032 数据迁移 (服务器 prod)

| 操作 | 说明 |
|---|---|
| `TRUNCATE TABLE recordings RESTART IDENTITY CASCADE` | 老 3480 条 2024 年迁移数据全无效 (device_id/file_size 全空 + file_url 死链), 用户明确放弃备份 |

### G-033 Sprint 3 网关 7d 清理 + 上行链路运维

| 文件 | 改动 |
|---|---|
| `app/config.py` | 新增 `GATEWAY_RECORDING_RETENTION_DAYS=int(os.getenv(...,"7"))` |
| 新 `app/services/recording_cleanup.py` | tick() 扫 `Recording WHERE uploaded_at IS NOT NULL AND uploaded_at < now()-7d AND file_path IS NOT NULL` (BATCH_LIMIT=1000), 删 mp3 + 清 file_path/uploaded_at, 保留 cloud_id 做审计指针; register_jobs() APScheduler cron 03:30 每日; run_once() CLI 入口 |
| `app/__init__.py` | (a) import + register recording_cleanup jobs; (b) ALTER TABLE recording MODIFY file_path VARCHAR(255) NULL (Sprint 3 必须, 否则清理时 NOT NULL 报错) |
| `app/models/recording.py` | `file_path` `nullable=False` → `nullable=True` |
| `app/routes/ops.py` | 新端点 `GET /api/ops/recording-uplink/stats` 返回 sync_log {pending/retrying/dead/success} + recording {total/uploaded/local_file_held} + latest_dead 快照 |

未上云成功 (`uploaded_at IS NULL`) 永不清理, 由 SyncLog 自身 retry-to-dead 兜底; 单次最多 1000 行防积压扫死。

### 容器内热改回写 (本期最大踩坑)

5/20 写完 Sprint 0 后端没回 git, 5/21 准备 commit 时 `git status` 看不出后端变更 — 容器 `/app/app/routes/call_recordings.py` 等 28KB 文件**完全不在宿主仓库**, docker 重 build 镜像就丢。同时还有容器内 4 个 `.bak.cluster/.preamble/.s2b/.s2b_B` 备份污染。

修复:
- `docker cp` 把容器内 14 个新/改 Python 文件回写到 `/root/Netflex_claude/Netflex/app/` 对应位置
- `docker exec edge-gateway rm /app/app/routes/call_recordings.py.bak.{cluster,preamble,s2b,s2b_B}` 清理
- 升级 `[[feedback_silent_class_hotpatch]]` 记忆: 从"驱动 class 必须 docker cp 回 ZIP 源"扩展为通用规则 (driver class + Python 源码 + 配置 + 模板, 任一容器热改必须当窗口 docker cp 回宿主源仓库 + `git status` 检查 + `[[server_changelog]]` 留痕)
- 协议含: baked-in 镜像 (`/app` 不挂 bind mount) 改完容器必须**同时**改宿主, 不允许只改容器以为 dev 模式重启会同步 — prod 不会同步

### e2e 验证 (服务器实测)

| 项 | 结果 |
|---|---|
| ALTER 迁移 | `[migrate] recording.file_path -> nullable` 重启日志可见; `DESC recording` 显示 file_path Null=YES |
| 清理 job 自愈 | id=29 (上次部分失败) 重跑 cleanup: `scanned=1, removed_files=0, missing_files=1, cleaned_rows=1`; DB 行 file_path/uploaded_at=NULL, cloud_id=34 保留 |
| 清理 job 完整 E2E | 把 id=31 `uploaded_at` 改 9d 前 (mp3 还在), 跑 cleanup: `scanned=1, removed_files=1, cleaned_rows=1, missing_files=0, errors=0`; 文件物理删, DB 行 file_path=NULL/uploaded_at=NULL/cloud_id=36 保留 |
| ops 接口 | `curl http://192.168.2.69:5000/api/ops/recording-uplink/stats` 返回 JSON 含 sync_log + recording + latest_dead 三段 (latest_dead 当前是 5/21 00:55 一条 "recording file gone: None") |
| 调度注册 | 启动日志 `recording_cleanup scheduled daily at 03:30 (retention=7d)` |

### Sprint 状态

| Sprint | 状态 | 备注 |
|---|---|---|
| Sprint 0 (云端 schema + API) | ✅ G-032 已 commit 未 push | |
| Sprint 1 (前端 CallRecordings.vue) | ✅ G-032 含 | |
| Sprint 2 (驱动上行链路修复) | ✅ 5/20 完成 | V1.0.3 重打 + SZBUtil 热补回 ZIP, 详 server_changelog vol2 驱动条目 |
| Sprint 3 (网关 7d 清理 + ops stats) | ✅ G-033 待 commit 未 push | |

### 关联

- 设计 plan: `~/.claude/plans/swirling-zooming-newt.md`
- 容器热改规则: `[[feedback_silent_class_hotpatch]]` (2026-05-21 扩展为通用)
- 驱动 ZIP 重打: vol2 `2026-05-15 G-019.5`, vol2 `驱动 V1.0.3 重打` 系列


---

## G-034 通话录音 Sprint A-D 应用问题修复 + 协议增强 (2026-05-21)

设计 plan: `~/.claude/plans/swirling-zooming-newt.md` (Sprint A-E 切片). G-032 + G-033 模块上线后用户实测发现 5 个应用问题, 围绕**驱动协议字段被网关丢弃 → 云端无法做人员/信道机关联 → 前端展示价值打折**主链路, 分 A-D 落地 + B-fix 紧急修复 + E 待校准。

### Sprint A 前端数据分析自动刷新 (云端仓库 — frontend)

| 文件 | 改动 |
|---|---|
| `frontend/src/views/CallRecordings.vue` | 仅当 `tab === 'analysis' && period === 'today'` 时 30s `setInterval(loadAnalysis)`; 切 tab/period/unmount 都 clearInterval |

### Sprint B 网关协议字段补全 (网关仓库)

驱动 V1.0.3 `RecordInfoDto` 反编译: 含 9 字段 (voicePath/speakerId/receiverId/communicationTimeSlot/channelMachineCode/callType/startTime/endTime/createTime), 网关 `compat.update_record_info` 老逻辑只接 5 个 (fileName/callType/startTime/overTime/duration) **且字段名错位** (driver 主名 voicePath/endTime, 网关误用 fileName/overTime)。

| 文件 | 改动 |
|---|---|
| `app/models/recording.py` | 加 4 列: `speaker_id_hex` VARCHAR(32), `receiver_id_hex` VARCHAR(32), `communication_timeslot` INT, `channel_machine_code` VARCHAR(64) |
| `app/__init__.py` | 启动 ALTER recording 加 4 列 (排在 [[migration_ordering_trap]] bootstrap 之前) |
| `app/routes/compat.py` | `update_record_info`: file_name 改 `voicePath` 主名 + `fileName` fallback; over_time 改 `endTime` 主名 + `overTime` fallback; 入库 4 新字段; `syn_recording_file`: 同样 voicePath/endTime 双向兼容, meta 透传 4 新字段给云端 (snake_case key 对齐云端 ingest) |

### Sprint B-fix 紧急: driver V1.0.3 发 `List<RecordInfoDto>` 不是 dict (网关仓库)

**根因**: 服务器 5/21 上午异常断电 + 手动启动 docker 后, driver JVM 重启, 第一通真实 PTT 进来时网关每次返回 `errorNo=-1 recordInfoDto must be object`. 反查驱动 log 抓到 driver 实际 POST body 是 `[{...}]` 一个 list (`List<RecordInfoDto>`), Sprint B 入口 `if not isinstance(rec, dict): return _err(...)` 拒收。

**这个 bug git HEAD 就在**(不是 Sprint B 引入), 之前 id 53-58 能成功只是 driver 重启较少没暴露。Sprint B 验证时 mock 用的 dict-form POST, 没覆盖真实 List 路径 — 教训记入 [[feedback_patch_script_protocol]] 衍生项。

| 文件 | 改动 |
|---|---|
| `app/routes/compat.py` | `update_record_info` 入口改 `items = raw if isinstance(raw, list) else [raw]; for rec in items: ...`, 单 list 多 dto 逐个入库, 返回 `{ids: [..]}`; `syn_recording_file` 同样兼容 (取 items[0] 因 multipart 一次一个文件) |

**E2E 验证**: HUP gunicorn (PID 1 graceful reload) → mock list-form POST 返回 `ids=[62]` → 等 driver 自然 retry → 真实 POST resp `{"data":"{\"ids\":[61/63/64/65/67]}","errorNo":"0"}` 全部入库, `uploaded_at` 写入, 云端 Sprint C 解析 `channel_machine_id=10835` ✅.

### Sprint C 云端 schema + ingest 重做 (云端仓库)

| 文件 | 改动 |
|---|---|
| `app/models/recording.py` | 加 5 列: `speaker_talkie_id` INT (= `int(speakerId, 16)`), `receiver_talkie_id` INT, `communication_timeslot` INT, `channel_machine_code` VARCHAR(64) index, `channel_machine_id` INT FK→devices.id; `relationship('Device', foreign_keys=[channel_machine_id])`; `to_dict()` 加 6 个 batch map kwargs + 返回 12 新字段 (speaker/receiver_talkie_id/personnel_name/department, channel_machine_name, frequency_mhz, communication_timeslot 等) |
| `app/__init__.py` | ALTER recordings 加 5 列 + 2 partial index (speaker_talkie_id, channel_machine_id, WHERE deleted_at IS NULL) |
| `app/routes/call_recordings.py` | C.9 `upload_recording` 重做: hex → int → Device.talkie_id 查主呼方设备 (兜底 device_code 老路径), DeviceBinding.unbound_at IS NULL 反查 personnel, channel_machine_code → channel_machine_id; C.1 list / C.2 detail 加 4 batch helper (`_build_dept_map`/`_build_channel_machine_map`/`_build_receiver_resolved_map`/`_build_freq_map`) 减少 N+1 |

**E2E 验证** (容器内 PYTHONPATH=/app python3): mock Recording (speaker_id_hex=`000007D1`, channel_machine_code=`4f0b5dea7375442289e080c00ccdb398`) → 6 batch helper 联查 → personnel_name=`张贺`, speaker_department=`保安一部`, channel_machine_name=`和源信道机-中继台1号`. 

**注意**: plan 里写 `DeviceBinding.filter_by(active=True)` 错了, 实际 schema 是 `unbound_at IS NULL` — patch 时纠正。

### Sprint D 前端通话列表 PageLayout + 13 列 (云端仓库 — frontend)

| 文件 | 改动 |
|---|---|
| `frontend/src/views/CallRecordings.vue` | 通话列表 Tab 用 `<PageLayout>` 三段式包: #top 筛选条 / 默认 slot 表格 (overflow-x:auto, 1590px min-width) / #bottom `<NfPagination>` 吸底; 13 列 (类型/呼叫方设备+talkie_id 副行/呼叫方/部门/被叫设备/被叫方/信道机/频率/时隙/时长/开始/结束/操作); 播放抽屉补呼叫方+部门/被叫方+部门/信道机/频率/时隙; `.recordings-page` h100 flex column overflow:hidden, `.tab-pane`/`.tab-pane-scroll`/`.data-table-12col`/`.cell-sub` 配套 CSS |

**部署**: `node:20-slim` docker run 构建 dist → docker cp 进 netflex-app → 三向 md5 一致 `d13b76683d01c83ef16bcb59bd23c949` (host=container=:5003 curl) ✅.

### Sprint E callType 现场校准 (待用户 PTT 三种呼叫各一通后确认)

驱动 V1.0.3 `ServerHandler.channelRead0` HJ 分支: `callType = arrVal[18]`, **无任何转换或字典查表**, 直接进 dto. 云端 `Recording.CALL_TYPE_LABELS = {0:'全呼', 1:'私呼', 2:'组呼'}` 是云端模型自己定的, 跟硬件原始字节语义可能不符. 待 PTT 三种各一通后看 DB 实际 call_type 数字, 若不对齐则改 CALL_TYPE_LABELS 字典.

### 重启/异常断电自愈盘点 (用户问的加固清单)

| 项 | 现状 | 评估 |
|---|---|---|
| docker daemon | `systemctl is-enabled docker = enabled` | ✅ 服务器重启自起 |
| 业务容器 restart policy | edge-gateway/edge-mysql/netflex-app/netflex-db 全部 `unless-stopped` | ✅ |
| mp3 / driver ZIP / 录音 uploads | 全部 host bind mount, 容器重建不丢 | ✅ |
| driver JVM 自愈 | `driver_sync` 每 60s probe + 拉起 stopped driver (MAX_CONSECUTIVE_FAILURES 上限) | ✅ |
| sync_log retry | MySQL 持久化, 容器重启继续 retry pending; 但 dead 状态 38 行**永不自动重试** | ⚠️ 长期黑洞, 需 ops 重激活接口 |
| **本次改动 baked-in** | 容器内 r-w layer 有 'Sprint B-fix', 镜像 grep 0 处 | 🔴 **B1 高优**: 任何 `docker compose down/up` 全部退回老代码, 需 git commit + rebuild image |
| docker daemon 自动启动后业务容器 38 分钟空窗 | 14:08 dockerd done, 容器从 14:46 才起, 中间 stale sandbox cleanup error | ⚠️ C1 待排查, 下次主动 reboot 抓 journalctl 看时间线 |
| driver 协议版本回归 | Sprint B mock 用 dict-form 没覆盖 driver 真实 List 形态 | ⚠️ B2 长期: driver 启动时自报 protocol_version, 网关按版本路由 |

### 关联

- 设计 plan: `~/.claude/plans/swirling-zooming-newt.md`
- 上一段: G-032 + G-033 通话录音模块全期落地 (2026-05-21 同日早些时候)
- driver V1.0.3 协议: vol2 `2026-05-15 G-019.5`
- 容器热改规则: `[[feedback_silent_class_hotpatch]]`

### Sprint D-fix 频率链路改走信道机 (云端仓库)

**根因**: Sprint D 时把频率参数 V_SXPL/V_XXPL 用 `_build_freq_map` 按 **对讲机 device_id** 批量查, 但 DB 实测确认这俩参数只在 **信道机 device** (id=10835 '和源信道机-中继台1号') 上有, 对讲机 device (talkie_id=2001 的 10855) 上 device_param_values 空. 业务上本来就该是"通话经过哪台信道机 → 哪个频段", 而不是对讲机自带频率. Sprint C ingest 设计时就该用 channel_machine_id 当 key, Sprint D plan 误抄了 device_id.

| 文件 | 改动 |
|---|---|
| `app/routes/call_recordings.py` | `_build_freq_map(items)` 改用 `channel_machine_id` 集合查 V_SXPL, 返回 `{channel_machine_id: freq_str}` |
| `app/models/recording.py` | `to_dict()` 频率 lookup 改 `freq_map.get(self.channel_machine_id)` (原 `self.device_id`) |

**部署**: docker cp 两文件入 netflex-app → `docker kill --signal=HUP netflex-app` graceful reload. 验证: 第 62 行 recording (channel_machine_id=10835) to_dict 返回 frequency_mhz=`413.8375` ✅.

### Sprint E callType 派生 + receiver_display 全体 (云端仓库 + 前端)

**3 通 PTT 实测校准结论**: 全呼 (call_type=0, receiver=0xFFFFFF=16777215), 个呼 (call_type=3, receiver=对讲机 ID), 组呼 (call_type=0, receiver=组 ID 1-65535). 也就是 raw call_type 单字段 (全呼/组呼 都是 0) **不能决定呼叫语义**, 必须 (call_type, receiver) 联合派生, Sprint C 用单字段查表是错的. 同时全呼时 receiver 是 DMR 广播地址 0xFFFFFF, 前端裸显 16777215 没意义, 应显 "全体".

| 文件 | 改动 |
|---|---|
| `app/models/recording.py` | 加 `BROADCAST_RECEIVER_ID = 16777215` 类常量 + `derive_call_kind(call_type, receiver_talkie_id)` classmethod (优先级: receiver=0xFFFFFF→全呼; call_type=3→私呼; call_type=0→组呼); `to_dict()` 的 `call_type_label` 改 `derive_call_kind(...)` 派生; 新增 `receiver_display` 字段 (16777215→'全体' / 其他→str(id)) |
| `app/routes/call_recordings.py` | list filter 增 `?call_kind=broadcast/private/group` enum 派生 SQL where (broadcast→receiver=0xFFFFFF; private→call_type=3; group→call_type=0 AND receiver≠0xFFFFFF); raw `?call_type=N` int filter 保留兼容内部排错 |
| `frontend/src/views/CallRecordings.vue` | `callTypeOpts` value 改 string enum (broadcast/private/group); `callTypeCls` 改按 label 字符串 key ({'全呼':'broadcast', ...}); 表格/抽屉 `:class="callTypeCls[r.call_type_label]"`; 表格 receiver 列裸 talkie_id 换 `r.receiver_display`; 抽屉 ID 行 `v-if r.receiver_display !== '全体'` 跳过广播 ID 显示; `loadList()` params 改 `call_kind` |

**部署**: docker cp 后端 2 文件 + HUP gunicorn; 前端 dist 三方 md5 对齐 `8bec60199ebf8461365cb79fbca0f148`.

### Sprint F2 信道机降级 monitor (设计 + 落地 + **当日回滚**)

**设计场景**: 5/21 上午异常断电 + 手动 docker restart 后, driver JVM 起来但**没发 REINIT**, 信道机进入"降级模式" — 持续发 81 keep-alive 帧但 speaker/receiver 全 0, 34 分钟黑洞直到物理重启信道机才恢复. 业务上录音 0 生成, 用户无任何可见信号.

**用户决策**: F2 全套 (网关 monitor + 云端接收 + 前端 banner) → 当日实施 → **回滚**.

**落地内容** (保留代码 + 表 + 路由, 但 monitor 关闭):

| 仓库 | 文件 | 状态 |
|---|---|---|
| 网关 | `app/models/channel_machine_health.py` (新) | 落地保留 |
| 网关 | `app/services/channel_machine_health.py` (新, 60s 轮询 comm_log) | 落地保留 |
| 网关 | `app/services/cloud_uplink.py` (`push_channel_machine_health` 加成员 + 模块包装) | 落地保留 |
| 网关 | `app/models/__init__.py` (import 注册) | 落地保留 |
| 网关 | `app/__init__.py` (ALTER channel_machine_health_event 建表 + 回滚后**注释掉 register_jobs 调用**) | monitor 已禁用 |
| 云端 | `app/models/channel_machine_health.py` (新, ChannelMachineHealthEvent) | 落地保留 |
| 云端 | `app/routes/channel_machine_health.py` (新, 3 路由: POST /api/edge/channel-machine-health 收 + GET /active banner + GET /events 审计) | 落地保留 |
| 云端 | `app/models/__init__.py`, `app/routes/__init__.py` | import + 注册保留 |
| 云端 | `app/__init__.py` (ALTER channel_machine_health_events 建表) | 表保留 |
| 前端 | `frontend/src/views/CallRecordings.vue` | banner template/script/CSS **已撤** |

**回滚原因 — 检测信号误判**:

设计假设: "0x81 帧 speaker 全 0 = degraded". 上线后立刻误报, 实测反证:
- 当前 10 分钟 (用户正在 PTT): speaker=`00 00 07 D1` **79 帧** + speaker=`00 00 00 00` **17 帧**
- 早上 PTT 测试 08:23-08:26 (确认有通话): speaker=`00 00 07 D1` 113 帧 + speaker=`00 00 00 00` **50 帧**

也就是 **`speaker=0` 的 81 帧在正常通话期间也大量出现**, 它就是 idle 心跳/通话间隙的填充帧, 不是 degraded 独有信号. 09:05 第一次 monitor 触发, 是网关 HUP 后头 60s 窗口没人讲话, 14 帧全是 idle 心跳, 误判为 degraded.

**回滚操作**:
1. 网关 `app/__init__.py` 注释 `_register_cm_health_jobs(app, scheduler)` 调用, HUP gunicorn → scheduler 重启不再有 cm_health job
2. 云端 `DELETE FROM channel_machine_health_events;` 清掉 3 行误报 event (1 行 degraded + 2 行后续 healthy transition)
3. 前端撤 banner template/script/watch/unmount/CSS, 重 build dist → `CallRecordings-D9-oTCg7.js` 三方 md5 对齐 `334a9c9068fba7cb4885121f2103c44d`
4. **schema/路由/model 全保留**: 空表不影响业务, 后续真要做可复用

**教训落地**: [[feedback_signal_negative_control]] — 任何异常检测信号上线前必须用正常期 SQL 反证 "X 在正常期不出现", 否则纯凭异常时刻的复合特征单抽一项必误报.

**真正的 degraded 信号假设** (后续真要做时的方向): "0x81 帧持续 X 分钟 + `recordings` 表无新行 + ${某个 idle 时长阈值}", **组合信号**才能去歧义, 单字段不够.

### 关联

- driver V1.0.3 协议: vol2 `2026-05-15 G-019.5`
- 容器热改规则: `[[feedback_silent_class_hotpatch]]`
- 异常检测反证规则: `[[feedback_signal_negative_control]]`
- 设计 plan: `~/.claude/plans/swirling-zooming-newt.md`

---

## G-035 通话录音 Sprint G 应用层 7 项整改 + 按系统区分 (2026-05-21)

### 背景

G-032/G-033/G-034 落地后用户做产品级 review, 提出 8 条整改 (前 7 条按编号 + 第 8 条按系统区分):

1. 数据分析 tab 0s 通话不算有效, 卡片/图表全部需排除
2. 通话列表"呼叫方设备"拆为"呼叫方设备 + 设备ID"两列; 删"被叫设备"列; 被叫方按 call_type + receiver_id 关联解析 (全体 / 私呼人员 / 组呼组ID)
3. 列表增加序号列
4. "隐藏空录音"checkbox 保持现状 (默认勾选 = 隐藏 0s)
5. 列表内容 30s 定时刷新 (跟分析 tab 30s 对齐)
6. 筛选条件去掉"设备"过滤项 (用处不大)
7. "人员"筛选下拉只显示当前项目组织人员 (老数据混入)
8. **关键**: 录音没区分系统, 一个项目多个系统时所有录音混在一起; 类似筛选条件加"系统"下拉, 默认/消防/保安各自看

### 关联逻辑设计 (按系统区分)

录音 → 系统映射主链:

```
Recording.channel_machine_id  →  Device.system_id  →  Recording.system_id
```

**为什么用信道机而不是对讲机**:

| 来源 | 可靠性 | 备注 |
|---|---|---|
| `channel_machine_id` | ★★★ | 驱动每条上行必带 `channelMachineCode`; 信道机一定注册在 system 下 |
| 主呼 `device_id` | ★★ | 对讲机有未注册风险, `device_id` 可能 NULL |
| `receiver_talkie_id` | ★ | 全呼是广播 ID, 组呼是组号, 都不是设备 ID |

**填充优先级** (upload + 历史回填同套):
1. 信道机查到 → `cm_dev.system_id` (主路径)
2. 主呼对讲机查到 → `dev.system_id` (兜底)
3. 都没有 → NULL

**回填实测**: 217 条历史录音全部走主路径 (`cm=217 fallback_dev=0`), 兜底 0 次, 信道机关联完整.
19 条 NULL 孤儿 = 早期 `000007D1` 没 `channel_machine_code` 的老数据, "全部系统"能看到, 选具体系统过滤掉.

### 改造 — 后端 (cloud)

#### `app/models/recording.py`

加 `system_id INTEGER FK → systems.id ON DELETE SET NULL` (`indexed`), `to_dict` 输出 `system_id`.

#### `app/__init__.py` (auto-migrate)

```python
if 'system_id' not in rec_cols:
    _rec_adds.append(('system_id', 'INTEGER'))
# 索引
CREATE INDEX IF NOT EXISTS idx_recordings_system ON recordings (system_id) WHERE deleted_at IS NULL
# 历史回填 (幂等, IS NULL 守护)
UPDATE recordings r SET system_id = d.system_id
FROM devices d
WHERE r.system_id IS NULL AND r.deleted_at IS NULL
  AND r.channel_machine_id IS NOT NULL AND d.id = r.channel_machine_id AND d.system_id IS NOT NULL
# 兜底: 主呼对讲机
UPDATE recordings r SET system_id = d.system_id
FROM devices d
WHERE r.system_id IS NULL AND ... AND d.id = r.device_id AND d.system_id IS NOT NULL
```

部署一次 log 出: `[migrate] Sprint G: recordings.system_id backfilled cm=217 fallback_dev=0`.

#### `app/routes/call_recordings.py`

| 改动 | 描述 |
|---|---|
| `_base_query` | 加 `system_id` 参数过滤; `ignore_min_duration` 改名 `enforce_min_duration` (反向语义), 数据分析路由传 True 强制 ≥1s |
| `upload_recording` | 落库前算 `system_id = cm_dev.system_id or dev.system_id`, 写入 Recording |
| `recordings_stats` | 加 `system_id` 过滤; 强制 `min_duration ≥ 1`; 移除 `effective_count` 单独算 (现在 = count, ratio 永远 1.0, 字段保留兼容老 build); **新增 `avg_duration_sec`** |
| `recordings_trend` | 加 `system_id` 过滤 + 强制 ≥1s |
| `recordings_distribution` | 加 `system_id` 过滤 + 强制 ≥1s; **按派生 `call_kind` 分组 (broadcast/private/group/unknown), 不再按 raw `call_type`** — 之前 raw 分组会把全呼+组呼合并 (call_type 都是 0), call_type=3 错标"未知", 跟列表口径对不上 |
| `recordings_duration_buckets` | 7 档 → **6 档** (去掉 `b0` 0s 桶), 用 `enforce_min_duration=True` 走相同 ≥1s 口径 |
| `recordings_top` | 加 `system_id` + 强制 ≥1s |

### 改造 — 前端

#### `frontend/src/views/CallRecordings.vue`

**数据分析 tab**:

- 周期切换栏右侧加"系统"下拉 (`analysisSystem` ref, `systemOpts` 来自 `projectStore.systems`); `margin-left: auto` 推到行尾
- 第 4 张统计卡 "有效通话率" → **"平均通话时长"** (因 0s 全局过滤后 effective_ratio 永远 100% 无意义, 用 `avg_duration_sec` 取而代之)
- 新 formatter `fmtAvgDuration(sec)`: `<60s` 输出 `2.8s` (1 位小数); `≥60s` 输出 `1m23.4s`; `≥3600s` 输出 `1h2.5m` — 不动 `fmtDurationLong` 避免影响趋势图

**通话列表 tab**:

- filter-bar 加"系统"下拉 (`filterSystem`, 同一份 `systemOpts`); 删"设备"下拉 + `devices` ref + `loadDevices()`
- 表头 13 列 → **14 列**: `# / 类型 / 呼叫方设备 / 设备ID / 呼叫方 / 部门 / 被叫方 / 信道机 / 频率 / 时隙 / 时长 / 开始时间 / 结束时间 / 操作`
- 序号 = `(page-1)*pageSize + idx + 1`
- 拆"呼叫方设备" 单元格的 sub `ID:` 为独立"设备ID"列, 显示 `speaker_talkie_id` (Radio ID 十进制)
- 删"被叫设备"列
- 被叫方按 `call_type_label` 分支渲染:
  - 全呼 → `"全体"`
  - 私呼 → `receiver_personnel_name` 或 `receiver_device_name` 或 `ID xxx`
  - 组呼 → `"组 xxx"` (等部门组呼 ID 配置落地后再翻译为部门名)
- CSS `data-table-12col` (类名保留) 重写 grid-template-columns: `60 80 140 90 100 110 140 150 100 80 80 160 160 150` (min-width 1600)
- 列表 30s 自动刷新 (`listTimer`, `tab === 'list'` 时启动, `onBeforeUnmount` 清理)
- `loadPersonnel()` 加 `project_id` 参数; `watch(currentProjectId)` 切项目时清空两个 system filter 并重载人员

#### 共享参数构造抽出

```js
function _analysisParams() {
  // project_id + system_id + 日期 (5 个数据分析路由共用)
}
```

### 验证

#### 后端 (Flask test_client)

```
STATS:           count=25, avg_duration_sec=2.84, range=今日
STATS sys=435:   count=7,  avg=2.71              (子集匹配)
DISTRIBUTION:    broadcast=1, private=1, group=23  (≥1s)
LIST (min=1):    broadcast=1, private=1, group=23  ✓ 与 distribution 对齐
DURATION-BUCKETS 6 档: b1(≤5s)=24, b2(6-15s)=1, b3-b6=0 (无 0s 桶)
```

#### DB

```
recordings.system_id:
  435 → 218 行 (默认系统)
  NULL → 19 行 (早期老数据, 信道机/对讲机都查不到)
orphan personnel dry-run: 83 全部归属活跃项目, 0 孤儿 — 不需要清理动作
```

### 部署

通过 `make deploy` 走 image rebuild + container recreate (两次 deploy: 后端三件套 + 前端 vue, 第二次叠加 distribution 派生口径修复 + `fmtAvgDuration` 1 位小数):

```
docker build -t netflex-app .   # bake src + frontend dist 到 image
docker compose up -d app         # recreate netflex-app, 加载新 image
smoke: area.py SHA1 一致, /api/edge/heartbeat 200
```

**镜像状态**: 已 baked-in 最新代码 (`make deploy` 自动 rebuild + restart). 后续 down/up 不会丢, 改 r-w layer 的风险点不存在.

### 不一致排查 (用户 review 暴露的口径错位)

用户反馈"数据分析的类型分布数据 vs 列表数据对不上": 根因 `recordings_distribution` 按 raw `call_type` 分组 + 用 `CALL_TYPE_LABELS={0:'全呼',1:'私呼',2:'组呼'}` 标签化, 跟列表用的 `derive_call_kind` 口径不一致:

- raw `call_type=0` 包含 全呼 (receiver=0xFFFFFF) + 组呼 (receiver=组号), 被错合并为"全呼"
- raw `call_type=3` 没在 LABELS 里, 错标"未知"

修复改 `case_when` 派生 kind 后分组, 两边完全对齐.

教训: **派生字段的统一口径**应在 model 层 `derive_call_kind` 落定; route 层后续如果还要 group/filter, 复用同一派生表达式 (case_when), 不能私自走 raw 字段. 类似 [[feedback_signal_negative_control]] 一类需 cross-check 的规则.

### 未来工作 (本次不做)

1. 组呼"组号 → 部门名"翻译: 等部门组呼 ID 配置功能上线后, 后端 `_build_receiver_resolved_map` 加 group_id → department 反查, 前端 "组 xxx" 自动变 "保安一部" 之类
2. 19 条孤儿 system_id 录音: 默认"全部"看, 选具体系统过滤掉, 不强迫归属

### 关联

- 通话录音模块全期: `2026-05-21 G-032+G-033 + G-034`
- 派生口径必须统一: model `Recording.derive_call_kind`
- 平均时长 formatter: `fmtAvgDuration` 在 `CallRecordings.vue`

## G-031.1 + G-031.2 告警入库 system_id 修复 + 设备详情告警 Tab 管理员视角重设计 (2026-05-21)

### 背景

用户报"信道机驻波比当前值 10.4 应该有告警但在告警 Tab 看不到", 排查链路得出 3 层问题:

1. **平台 alarms 表里有 V_GJZT_ZBGJ pending (id=9, 5/19 创建, alarm_times=10913 持续累加)**, 但全局告警 Tab 按 system_id 筛选看不到 — `alarms.system_id=0` 入库时没反查 `Device.system_id`
2. **设备详情抽屉「告警」Tab 显示"正常"** — 它用 since=24h 过滤的 alarmHistory 派生当前状态, 长期 pending (5/19, 已 2 天) 被时段窗口排除
3. **管理员视角缺失** — 抽屉的告警 Tab 是给"用户"看的简化视图 (一行一状态 + 历史列表), 没有统计、没有时序

用户原话(批准重设计):
> 这里是管理员的视角, 希望看到最真实、最新、最全面的关于告警的内容, 有别于用户看到的告警中心 (那些是经告警规则、降噪规则处理后的结果). 管理员偏向解决问题, 用户偏向有没有解决问题.

### G-031.1 全局告警链路修复 (3 件)

#### 1. alarms.system_id 入库反查

文件: `app/routes/alarms.py:402-414` (`batch_report_alarms`)

老代码:
```python
alarm = Alarm(
    device_id=device_id,
    system_id=ev.get('system_id', 0),    # ← 边缘从不传, 永远 0
    ...
)
```

改为 fallback 链:
```python
# G-031.1: payload 优先 → Device.system_id → 兜底 0
_payload_sid = ev.get('system_id')
if _payload_sid:
    _resolved_sid = int(_payload_sid)
else:
    _dev_for_sys = Device.query.get(device_id) if device_id else None
    _resolved_sid = (_dev_for_sys.system_id or 0) if _dev_for_sys else 0
alarm = Alarm(device_id=device_id, system_id=_resolved_sid, ...)
```

**根因复盘** (用户问"之前修过为什么又复发"): 实际从未修过. 5767092 `parameter_alarm_service.py` 是新写的代码自带 `system_id=sys.id` 反查 (Sprint B3); 而事件告警入库 `routes/alarms.py:404` 从 baseline 起就是 `ev.get('system_id', 0)`, G-027 修了 category/driver_version_id/alarm_name 但**漏盘点 system_id**, 验收维度只看 alarms 表有新行 + category != fault, 没人 SELECT system_id.

#### 2. 全局告警列表按 updated_at desc 排序

`app/routes/alarms.py:174` 列表查询 `order_by(Alarm.created_at.desc())` → `order_by(Alarm.updated_at.desc())`.

dedup 累加的"持续在响"告警会浮顶, 解决"列表里 5/19 那条像没动 (其实 updated_at 每 10 秒在刷)"的视觉错觉.

#### 3. 全局告警列表 UI: 「最近活动」双行单元格

`frontend/src/views/AlarmsRealtime.vue` 表头 "首次发生" → "最近活动"; 单元格双行: 主行 `formatRelative(updated_at)` (2 分钟前) + 副行 `首次 {{ formatRelative(created_at) }}` (alarm_times > 1 时显示).

CSS 加 `.time-primary` (主色 500 字重) + `.time-secondary` (text-3, 11px, margin-top 2px).

#### 4. DB 数据清理 (一次性 SQL)

```sql
-- 回填存量 2 条 V_GJZT_* (id=9 信道机驻波 + id=10 近端机测试码)
UPDATE alarms SET system_id = devices.system_id, updated_at = NOW()
  FROM devices WHERE alarms.device_id = devices.id AND alarms.id IN (9, 10);

-- 删 8 条历史脏数据 (2026-04-14, device_id NULL 无法反查)
DELETE FROM alarms WHERE id BETWEEN 1 AND 8;

-- 删 3 条 5/20 G-031 烟测残留通知
DELETE FROM notifications WHERE id IN (11, 12, 13);

-- 后续: V_GJZT_5 (id=10) 经核实是 5/19 G-027 烟测时手工 POST 的模拟告警
-- 驱动字典里完全不存在 V_GJZT_5, 只有 V_GJZT_WDGJ + V_GJZT_ZBGJ
DELETE FROM alarms WHERE id=10;
DELETE FROM notifications WHERE title LIKE '%V_GJZT_5%';
```

### G-031.2 设备详情抽屉告警 Tab 重设计

#### 新后端端点

文件: `app/routes/alarms.py:307-450` (新增 `device_alarm_summary`)

`GET /api/devices/<int:did>/alarm-summary[?since=ISO]`

返回结构化告警全景, **不经过 noise_engine 过滤** (管理员视角拿原始数据):

```json
{
  "device_id": 10835, "since": null, "now": "2026-05-21T...",
  "stats": { "active": 1, "in_range_total_times": 10913,
             "in_range_event_count": 1, "distinct_codes_ever": 1 },
  "codes": [
    { "code": "V_GJZT_ZBGJ", "name": "驻波告警", "level": "medium",
      "current_status": "pending", "current_alarm_id": 9,
      "total_times": 10913,
      "first_occurred": "2026-05-19T10:17:30", "last_seen": "2026-05-21T...",
      "instances": [
        { "alarm_id": 9, "status": "pending", "start": "2026-05-19T10:17:30",
          "end": null, "alarm_times": 10913, ... }
      ],
      "events": [ { "type": "occurred", "at": "2026-05-19T10:17:30" } ] },
    { "code": "V_GJZT_WDGJ", "name": "温度告警", "current_status": "never", ... }
  ]
}
```

数据源:
- 骨架: `driver_alarm_codes` (该设备所属驱动版本的字典, 复用 `_resolve_driver_version_id_for_device`)
- 实例: `alarms.query.filter_by(device_id=did)` 全量 (无 since 无 status 过滤)
- 事件: `alarm_events` hypertable (按 since 过滤)
- 排序: pending → processing → recovered → never, 组内按 last_seen desc

`current_status` 派生: 任一实例 pending → 'pending'; 否则任一 processing → 'processing'; 否则有实例但全 handled → 'recovered'; 无实例 → 'never'.

#### 抽屉模板重写

文件: `frontend/src/components/DeviceDetailDrawer.vue:416-540` (Tab 4 alarms 模板) + script 替换 (`_fetchAlarms` + helpers) + 新增 CSS ~150 行

**段 1: 4 张统计卡** (grid-template-columns repeat(4, 1fr))
- 当前活跃 (红卡: stat-card-active, 边框 + 24px 红色数字)
- 触发次数 (时段累计)
- 告警事件 (occurred/cleared 计数)
- 历史告警 (告警码种类)

**段 2: 时段切换** (1h / 24h / 7d / **全部默认**) + 告警明细卡片列表

每张 code 卡:
- 标题行: 状态点 (3 色: 红 pulse / 橙 / 绿 / 灰) + 名称 + code + 状态标签
- 信息行 (条件渲染按 current_status):
  - `pending`: `首次 5/19 10:17 · 最近 X 分钟前 · 触发 N 次`
  - `processing`: 同 pending
  - `recovered`: `首次 5/19 10:17 · 恢复 X 分钟前 (2026-05-21 13:46:08) · 持续 2d 3h · 触发 N 次`
- **时序条** (纯 CSS, 不引图表库):
  - 横轴: rangeStart → now (rangeStart = now - seconds, 全部时取最早 instance + 5% pad)
  - 实例: `<div class="inst-bar inst-{status}">` 用 absolute left/width%
  - 颜色: pending 红渐变 + tlpulse 2s 脉冲 / processing 橙 / handled 灰 0.7
  - 事件点: `<div class="event-dot evt-{type}">` 绝对定位 left%
    - occurred 红 / cleared 绿 / handled 紫 / reopened 橙, 白 1.5px 描边
  - 轴标: 起点 / 中点 / 现在 (M/D 格式)
- **实例明细表** (折叠展开, 默认折叠): `▶ 实例明细 (N)` 点击切换 expandedCodes Set
  - 列: 起 / 止 / 持续 / 次数 / 状态 (5 列 grid)
  - 进行中实例 `inst-row-pending` 浅红背景

**从未触发 (never)**: `.code-never` 整卡 opacity 0.55 弱化, 不渲染时序条 + 实例表

#### handled_at bug 修复

文件: `app/routes/alarms.py:617-633` (`batch_report_alarms` 的 alarm_value=0 分支)

老代码只在**人工"完成"按钮**走 `/api/alarms/<id>/handle` 时设 `handled_at`. 驱动主动发 value=0 → 平台 `existing.status = 'handled'` 但 **handled_at 没写**.

这导致新时序条画错: `inst.end = a.handled_at` 为 None 时, 前端 fallback 用 "now" → 红条会一直延伸到现在, 即便告警已经在 1 小时前恢复.

修复: clear 分支同步设 `existing.handled_at = _clear_ts`, 跟 alarm_events 的 cleared 事件时刻对齐.

#### 删除认领/完成按钮 (按用户决策)

用户在 review 时反馈: 抽屉里"认领"/"完成"在驱动还在持续上报场景下意义不大 (点完成会立刻被新建的 pending 告警替代, 因为 unique 约束 `uq_alarms_active_per_device WHERE status=pending`). 决策"暂时不需要", 已删除模板里两个按钮 + 对应 `openHandle` 函数.

#### 删除原"当前告警状态" + "历史告警"两个 section

旧 section (按 driverInfo.alarms 遍历 + alarmStateClass/alarmStateLabel + alarmHistory 列表) 完全被新设计的告警明细卡片取代. 同步删除 `latestAlarmByType` / `alarmStateClass` / `alarmStateLabel` / `currentAlarms` / `alarmHistory` 等过期 computed/ref.

### 验证

#### 后端端点实测

```bash
curl /api/devices/10835/alarm-summary?
→ stats: active=1, distinct_codes_ever=1, in_range_total_times=10913
→ V_GJZT_ZBGJ: status=pending, times=10913, inst=1
→ V_GJZT_WDGJ: status=never (字典里有但未触发)
```

#### 全局列表 endpoint 实测

```bash
curl /api/alarms?system_id=435&suppress=hidden&page_size=5
→ total: 2 (id=9 V_GJZT_ZBGJ + id=10 V_GJZT_5)  // 后被删, 现在 1
→ system_id 都是 435 (回填成功)
```

#### Image bake 验证

```
docker exec netflex-app grep -c 'G-031.1\|G-031.2\|alarm-summary' /app/app/routes/alarms.py  →  8
docker exec netflex-app grep -c '告警明细 · 时序' /app/frontend/dist/assets/Devices-*.js  →  1
docker exec netflex-app grep -c 'openHandle' /app/frontend/dist/assets/Devices-*.js  →  0  (按钮删除验证)
```

#### 时序条 cleared 视觉效果 (设计)

当驱动发 value=0 触发恢复:
- 状态点: 🔴 红脉冲 → 🟢 绿
- 状态标签: `⚠ 激活` (红底) → `✓ 已恢复` (绿底)
- 时序条: 红色脉冲渐变 → 灰色 70% 透明 + **终点停在 handled_at 时刻** (handled_at bug 修复确保正确)
- 事件点: 红点 + **绿点 (cleared)**
- 顶部统计: active 1 → 0

### 部署

`make deploy` 自动 rebuild image (3 次, 每次代码迭代后), bake 进容器. 状态机:
- `netflex-app` 13:24+ rebuild → 加 system_id 反查 + updated_at 排序 + AlarmsRealtime UI
- `netflex-app` ~13:40 rebuild → 加 alarm-summary endpoint + 抽屉重写
- `netflex-app` ~13:48 rebuild → handled_at bug 修复 + 去按钮 + 恢复信息

**镜像状态**: 最终 image 已 baked-in 所有改动. `docker compose down/up` 不会丢, r-w layer 风险点不存在.

### 未来工作 (本次不做)

1. 告警告警的"心跳间隔"判活: 驱动停发不写 cleared 时, 当前 UI 还显示红色脉冲条, 误导. 后续考虑后台 job 检测 updated_at 超过阈值 (如 5 分钟) 自动转 handled
2. 时序条 hover 显示工具提示: 当前用 `title` attribute, 后期可以做悬浮卡片 (时间 + 持续 + 次数 + 状态)
3. 抽屉里加"添加处理记录" 替代被删的认领/完成: 让管理员留下"我看了这个, 现场原因是 X"等审计信息, 不改变 alarm.status
4. 全局告警中心 AlarmsHistory.vue 也加同样的 "最近活动" 列 (本次只改 AlarmsRealtime.vue)
5. 鼓励驱动逐步迁移 value=0 心跳协议: 当前温度告警每分钟发 value=0 (恢复信号) → 平台 ignore. 业务侧应该把"温度正常"和"温度告警恢复"语义化分开

### 关联

- G-031 主线: 告警降噪模块 (本次是 G-031 之后的 UI 修正 + 入库 bug 修复)
- 派生口径统一: [[feedback_signal_negative_control]]
- 静默热改回写: [[feedback_silent_class_hotpatch]] (本次没踩, image 通过 make deploy 全程 bake)


---

## 告警中心 v0.6 S1.B — 五态状态机后端落地 + 全局字面值迁移

时间: 2026-05-22

### 背景

v0.6 签字方案 (memory `project_alarm_center_design_v0_6_signed.md`) 要求老告警中心全废 + 5 view 从零建 + 嵌套子路由 + 起手刀后端先. v0.5 双态 `pending/handled` 升级为 5 态状态机:

```
triggered → acknowledged → processing → resolved → closed
                                ↘ ignored (旁路)
```

S1.A (2026-05-22 早) 已落: ALTER alarms ADD 10 字段 + CREATE alarm_handle_logs + 2 索引. 本次 S1.B 把 ORM + 业务字面值全量切换.

### 改造范围 (B.1 - B.6, 9 个 server 文件)

#### B.1 — `app/models/alarm.py`

加 10 新字段 (S1.A 已 ALTER, 这里补 ORM):
- `severity_at_create` (string16): 落库时严重度快照
- `recovered_at` (datetime): 设备/工单/驱动恢复时刻
- `recovery_source` (string16): `device` / `manual` / `auto-clear`
- `closed_at` / `closed_by` (FK users SET NULL)
- `escalated` / `escalated_at`: S6 通知中心后用
- `locked_by_workorder` / `workorder_id`: 不挂接 work_orders, 字段占位
- `ignore_reason` (text)

`status` 列 `String(10)` 改 `String(16)` (`acknowledged` = 12 字符), 默认 `pending → triggered`. `to_dict()` 同步加 10 字段输出.

#### B.2 — `app/models/alarm_handle_log.py` (S1.A 已写, 补 commit)

完整 ORM: `alarm_id` (FK CASCADE), `user_id` (NOT NULL, indexed, 无 FK), `action`, `from_status`, `to_status`, `comment`, `extra` (JSON), `created_at`. `to_dict(user_map=None)` 输出用户姓名.

#### B.3 — 5 transition API (`app/routes/alarms.py`)

```python
_TRANSITION_RULES = {
    'acknowledge'     : ({'triggered'},                                  'acknowledged'),
    'start_processing': ({'triggered', 'acknowledged'},                  'processing'),
    'resolve'         : ({'triggered', 'acknowledged', 'processing'},    'resolved'),
    'close'           : ({'resolved'},                                   'closed'),
    'ignore'          : ({'triggered'},                                  'ignored'),
}
```

新增路由:
- `POST /api/alarms/<aid>/acknowledge`
- `POST /api/alarms/<aid>/start`
- `POST /api/alarms/<aid>/resolve`
- `POST /api/alarms/<aid>/close`
- `POST /api/alarms/<aid>/ignore`

每次 transition 落 `alarm_handle_logs` (action/from_status/to_status/comment/extra) + 同步发 SSE `alarm.transition` 事件.

#### B.4 — `GET /api/alarms/<aid>/handle_logs`

按时间倒序返回该告警的完整处理时间线 (含用户姓名).

#### B.5 — `system_ids[]` 多选过滤 (alarms.py list_alarms)

兼容老 `system_id=N` 单选, 新增 `system_ids=1,2,3` 多选. 跨 system 默认聚合 + 前端 chips 多选.

#### B.6 — 全局 `pending → triggered` / `handled → resolved|closed` 字面值替换 (8 文件)

| 文件 | 改动 |
|---|---|
| `app/models/alarm.py` | 默认值 + `String(16)` |
| `app/routes/alarms.py` | `list_alarms` real_time 过滤 / `stats` 5 态 buckets + 老 key 兼容 / `device_alarm_summary` 状态检查 / `_STATUS_RANK` / `batch_report_alarms` 拆分 dedup vs recovery 查询 / 老 `handle_alarm` 改 12 行 proxy |
| `app/__init__.py` | unique 索引 DDL `WHERE status = 'triggered'` + 调度器 `noise_release` 过滤改 active set |
| `app/services/health_calculator.py` | `open_alarms` 查 active set |
| `app/routes/health.py` | 3 处 `Alarm.status.in_(('pending', 'processing'))` 改 active set |
| `app/routes/export.py` | `ALARM_STATUS` dict 加 5 态 + 老 `pending/handled` 兼容 |
| `app/routes/workorders.py` | active 过滤 + WO 验收通过 → alarm `resolved` + `recovery_source='manual'` |
| `app/services/parameter_alarm_service.py` | `ACTIVE_STATUSES` 改 active set + 新 alarm `status='triggered'` |
| `app/services/noise_engine.py` | 4 处 active 查询 + 文档同步 |

关键设计点:
- **active set** = `('triggered', 'acknowledged', 'processing')`
- **terminal** = `('resolved', 'closed')`, **bypass** = `('ignored')`
- **dedup vs recovery 分离**: 老代码用单个 `existing` 查询同时做"重复触发计数"和"设备主动恢复". 5 态下 dedup 只 match `triggered` (避免认领后再触发不计数), recovery 要 match 整个 active set (认领/处理中都能被恢复信号关掉). 拆成两个独立查询.
- **老 `handle_alarm` 改 proxy**: 非前端调用方 (驱动/工单) 还在调 `POST /handle`, 改 12 行映射到新 transition (`processing → start_processing`, `handled → resolve`), 保持向后兼容.

### 部署窗口 (一气呵成, 4 步)

代码 + DB 必须同窗, 否则中间任一时刻新代码搜 `triggered` 但 DB 还是 `pending` → 列表空.

```
1. scp 9 server py 到宿主仓库 (非破坏性)        ✅
2. ⚠️ DB: ALTER COLUMN status TYPE varchar(16)    ⏭️ 跳过 (DB 已是 16)
3. ⚠️ DB: UPDATE alarms SET status='triggered'    ✅ (1 行影响)
       WHERE status='pending'
4. ⚠️ DB: DROP + CREATE uq_alarms_active_per_device ✅
       (WHERE status='triggered')
5. docker compose -f docker-compose.bundle.yml    ✅
       build app + up -d app
6. smoke: route 加载验证 (401 而非 404)            ✅
```

frontend layer 全 cached, build 耗时 ~10s. 启动日志 [migrate] 系列正常, heartbeat/comm-logs 200.

### 验证

- `GET /api/alarms?real_time=1` → 401 (auth required, route ok)
- `GET /api/alarms/stats` → 401
- `GET /api/alarms/<aid>/handle_logs` → 401
- `POST /api/alarms/<aid>/acknowledge` → 401

5 transition API + handle_logs 端点全部加载. bootstrap 索引 DDL 跟刚才手动 DROP/CREATE 的定义一致, 无冲突.

### 备份

`/root/Netflex_claude/Netflex/backups/B6_pre_deploy_20260522_143024/` — 9 个老 py 文件 (~300KB), 出问题原地 cp 回滚.

### B.9 (老数据反推 closed/resolved) 跳过原因

部署后查 alarms 全表: 仅 1 行测试数据, 已转 `triggered`. 无 `handled` 历史数据需要拆 `closed/resolved`, 跳过.

### 关联

- v0.6 plan: `~/.claude/plans/2026-05-22-alarm-center-v0_6.md`
- v0.6 memory: [[alarm-center-v0-6]]
- 4 菜单拆分前端改动 (顶级 /alarm-center 路由 + 老 4 alarm view 全删) 同 commit
- 下一步: B.10-17 前端 5 view 从零建 (overview/realtime/history/detail/analytics)
- 字典翻译 B1.5 后议: [[project_alarm_code_dict_translation_todo]]
- rebuild image 规则: [[feedback_rebuild_image_reminder]]


---

## v0.6 告警中心前端完成 + 顶级菜单 leaf 页面 (commit 8d1761c)

时间: 2026-05-22 晚

### 范围

承接 commit `852cd9d` (S1.B 后端 + 5 态状态机 + 顶级菜单壳)。本次落地前端从零的 5 view + 跨页复用组件 + 顶级菜单 leaf 页, 至此 v0.6 告警中心闭环, S1.A + S1.B (除 B.20 Analytics 数据层) 全数交付。

### 改动文件 (14 file, +2996 / -80)

**告警中心 (alarm-center)**:
- `views/AlarmCenter.vue` ← rewrite 为 passthrough `<router-view />` 外壳 (11 行)
- `views/AlarmCenterOverview.vue` ← 新 504 行 — 健康度 + KPI 2x2 + 24h 趋势(echarts line) + 状态分布(pie) + Top 设备 + Pending Top 5; SSE 轻刷
- `views/AlarmCenterRealtime.vue` ← 新 392 行 — PageLayout(top=面包屑+AlarmFilterBar / default=表 / bottom=吸底分页), 5 态状态机操作行内按钮, SSE 实时
- `views/AlarmCenterHistory.vue` ← 新 447 行 — 状态 tab(resolved/closed/ignored) + 时间范围 chips(默 7d) + 设备 SN 搜索 + xlsx 导出 (fetch blob)
- `views/AlarmCenterDetail.vue` ← 新 645 行 — 路由 `/alarm-center/detail/:id`; 2 列 (主 2fr + 边栏 1fr), 时间线合成 (告警触发 + handle_logs asc), 相关告警, 状态机操作面板 (ACTION_DEFS allowFrom 守护)
- `views/AlarmCenterAnalytics.vue` ← 新 205 行 — S3 骨架: 周期 chips(disabled) + MTTA/MTTR/处理率/忽略率 4 KPI(--) + 趋势/切片/绩效 placeholder; 接口待 S3 实装
- `views/AlarmCenterPlaceholder.vue` ← **删除** (老 v0.5 占位卡)

**跨页复用**:
- `components/AlarmFilterBar.vue` ← 新 166 行 — 跨 overview/realtime/history 复用; 接 `statusOpts` prop 自定义状态项 (history 用终态 3 选)
- `composables/useAlarmSSE.js` ← 新 74 行 — `useAlarmSSE(projectIdRef, onChange)`, Authorization Bearer 注入, 自动重连指数退避

**顶级菜单 leaf 页 (从 MyProject.vue 拆出)**:
- `views/ProjectOverview.vue` ← 新 253 行 — 项目总览, 统计卡 + 项目信息 + 最近告警
- `views/SystemTopology.vue` ← 新 181 行 — 系统拓扑视图
- `views/PersonnelLocations.vue` ← 新 36 行 — MapView 全屏嵌入

**路由 + 布局**:
- `router/index.js` ← `/alarm-center` 改嵌套 children (overview/realtime/history/detail/analytics 5 子) + redirect 到 overview
- `layouts/MainLayout.vue` ← 顶级菜单 +91 行/-0 行, alarm-center 提到顶级, 4 leaf 页加菜单项

### 关键技术决策

- **api.get response shape**: 直接返回 parsed JSON (非 axios `{data:...}` 形); 之前误用 `res.data` 导致 Overview 全 "加载中…", 4 处全部改成 `res`
- **echarts 树摇**: `use([CanvasRenderer, LineChart, PieChart, GridComponent, TooltipComponent, LegendComponent])`, vue-echarts 注册
- **lucide-vue-next Map icon 遮蔽**: Detail 页里 `import { Map }` 跟 globalThis.Map 冲突, 用了 `new globalThis.Map()` (沿用 [[feedback_lucide_map_shadow]])
- **NfBreadcrumb prop**: `label` 不是 `text` (有过踩坑)
- **PageLayout 三槽位**: #top / default / #bottom — 分页吸底必走 #bottom slot (沿用 [[ui_table_pagination_sticky]])
- **Detail 操作面板 ACTION_DEFS**:
  ```
  acknowledge: triggered → acknowledged
  start:       acknowledged → processing
  resolve:     {triggered,acknowledged,processing} → resolved
  close:       resolved → closed
  ignore:      {triggered,acknowledged,processing} → ignored (reason 必填)
  ```
- **Analytics 占位**: 浅条纹背景 + 92% 白色覆盖, 右上 S3 pill, 各区块列出预期 endpoint, S3 实装时一目了然

### Seed 测试数据 (一次性, 不入仓库)

执行 `/tmp/seed_alarms_v0_6_demo.sql` 灌测试数据 14 条新 + 修孤儿 #9, 覆盖 5 态 + ignored, 4 严重度, 15min→5d 时间跨度, 8 条 handle_logs 撑 Detail 时间线。
- 备份: pg dump 在 `backups/B6_pre_deploy_20260522_143024/` (B.6 部署前)
- 验证: `SELECT status,count(*)` 返回 6 triggered / 2 ack / 2 proc / 3 resolved / 1 closed / 1 ignored

### 部署

- `docker compose -f docker-compose.bundle.yml build app` ✅
- `docker compose -f docker-compose.bundle.yml up -d app` ✅
- bundle hash: `index-CVv8CrZC.js` (curl :5003 验证)

### S1.B 完成度对照

| 子任务 | 状态 | 备注 |
|---|---|---|
| B.1 ORM 10 字段 | ✅ | 早晨 852cd9d |
| B.2 alarm_handle_logs 模型 | ✅ | 早晨 852cd9d |
| B.3 5 transition API | ✅ | routes/alarms.py:806-834 |
| B.4 GET /handle_logs | ✅ | routes/alarms.py:837 |
| B.5 system_ids[] 多选 | ✅ | routes/alarms.py:145-158 |
| B.6 grep 'pending' | ✅ | 全清 |
| B.7 UPDATE pending→triggered | ✅ | 1 行影响 |
| B.8 重建 unique index | ✅ | WHERE status='triggered' |
| B.9 UPDATE 反推 closed | ⏭️ | 跳过 (无历史数据需迁移) |
| B.10-17 前端 5 view + 复用 + router | ✅ | 8d1761c |
| B.18 build + deploy + smoke | ✅ | |
| B.19 用户截图验证 | ✅ | |
| B.20 Analytics 数据层 | ⏳ | S3, 仅落骨架 |

### 关联

- v0.6 plan: `~/.claude/plans/2026-05-22-alarm-center-v0_6.md`
- v0.6 memory: [[project_alarm_center_design_v0_6_signed]]
- 上游 commit: `852cd9d` (S1.B 后端 + 顶级菜单壳)
- 下一步: 通知中心 S2 / 告警码字典翻译 [[project_alarm_code_dict_translation_todo]]
- 字典翻译 B1.5 后议, 高优待开

---

## 2026-05-22 (P.M.) — 告警码标准化映射 方案 A 完整落地 (S1.1 / S2 / S3 / S4 / S5 / P1)

### 背景

`alarms.alarm_type` 存的是**驱动私码** (dv2/14/18 `V_GJZT_WDGJ`、dv14/15 `MNB_GJZT_*`), 同语义"温度告警"跨驱动散成 N 列, 30 条平台标准码 (alarm_codes) 形同虚设。
方案 A: 加 `standard_code VARCHAR(20)` 列 (软引用 alarm_codes.code), 不动 alarm_type。
v0.6 交付后用户当天反馈, 同一窗口落完整链路 + 用户 P1 增强 (alarm_codes 当 level/category 源头 + 数字序排列)。

### S1.1 — 数据治理 (清孤儿)

```bash
docker exec netflex-db pg_dump -U netflex -t driver_alarm_codes netflex \
  > /root/Netflex_claude/backups/dac_pre_clean_20260522.sql
```
```sql
DELETE FROM driver_alarm_codes
WHERE driver_version_id IN (SELECT id FROM driver_versions WHERE deleted_at IS NOT NULL);
-- 65 rows deleted, 剩 30 条挂活 dv (2/14/15/16/17/18)
```

### S2 — Schema + ORM + bootstrap 守护

DDL (`docker exec netflex-db psql -U netflex -d netflex -c ...`):
```sql
ALTER TABLE driver_alarm_codes ADD COLUMN standard_code VARCHAR(20) NULL;
CREATE INDEX idx_dac_std_code ON driver_alarm_codes(standard_code);
ALTER TABLE alarms ADD COLUMN standard_code VARCHAR(20) NULL;
CREATE INDEX idx_alarms_std_code ON alarms(standard_code);
```

ORM:
- `app/models/driver.py` DriverAlarmCode 加字段 + to_dict
- `app/models/alarm.py` Alarm 加字段 + to_dict

Bootstrap 守护 (per [[migration_ordering_trap]]):
- `app/__init__.py` 新增 `_ensure_standard_code_columns(engine)`, 在 `db.create_all()` 前 inspect + ALTER, 幂等

### S3 — 后端 API

**新增 `app/routes/alarm_codes.py`** (blueprint):
- `GET /api/alarm_codes` — 30 条标准码 + mapped_count (软引用 driver_alarm_codes.standard_code 计数)
- `POST /api/alarm_codes` — admin 新建
- `PATCH /api/alarm_codes/<id>` — 编辑, code 变更时手工级联更新 driver_alarm_codes + alarms 引用
- `DELETE /api/alarm_codes/<id>` — mapped_count>0 返 409 守护

**`app/routes/drivers.py`** 新增:
- `GET /api/driver_alarm_codes/groups` — 按 device_type → version 两级分组返回 (WHERE dv.deleted_at IS NULL)
- `PATCH /api/driver_alarm_codes/<id>` — 改 standard_code (允许 null 清除), 校验存在性

**`app/routes/alarms.py`** 改:
- `_resolve_alarm_metadata` 签名变更 `(device_id, alarm_type, code, driver_version_id=None)`, 返回 3 元组 `(category, name, standard_code)`
- 4 路径解析: template_items → dac → alarm_codes 自匹配 → ('fault', alarm_type, None)
- batch 入库 (`/api/alarms`) 把 standard_code 写入 Alarm.standard_code

**`app/routes/__init__.py`** 注册 alarm_codes_bp。

### S4 — 前端 UI

- `frontend/src/views/AlarmRuleTemplates.vue` 加第 3 个 topTab "驱动告警码字典"
- 新建 `frontend/src/components/alarm/DriverAlarmCodeDict.vue` (两级 tabs + standard_code inline 下拉, 未映射黄底警示, 分页走 NfPagination)
- 新建 `frontend/src/components/alarm/AlarmStandardCodesDrawer.vue` (admin CRUD, Teleport-to-body + slide, 409 防删 → toast)

**vite alias 坑**: `vite.config.js` 没配 `@/`, 改 import 用相对路径 (`../components/...`, `../../api`)。

### S5 — 验证

- **S5.1** Seed 3 条 V_GJZT_WDGJ → '38' (dv 2/14/18, 注意: plan 原写的 dv17 没温度码, dv14 是 V_ 前缀不是 MNB_, 已纠正)
- **S5.2** 容器内 Python 直跑 `_resolve_alarm_metadata`, 返回 `('environment', '温度告警', '38')` ✅
- **S5.3** 历史回填 alarms.standard_code: UPDATE 1 (via dac) + UPDATE 14 (alarm_codes 自匹配) = 15 行
- **S5.4** 用户截图验收: 字典页 + 等级/类别列填充正常 ✅

### P1 用户当天增强 (alarm_codes 当 level/category 源头 + 数字序)

> "平台标准码中存在级别和类别了, 没有自动同步到告警规则; 平台标准码的排序按照编号大小依次排序"

**alarm_codes 当 level/category 单一源头** (跨 3 处端点同步):

1. `app/routes/alarm_rule_templates.py` codes-for-version: 已映射 dac 的 `level_default`/`category_default` 取 alarm_codes (via standard_code), fallback dac, payload 加 `standard_code` + `standard_code_name`
2. `app/routes/alarms.py` `_resolve_alarm_metadata` path 2: `(std_ac.category if std_ac else None) or dac.category or ...`
3. `app/routes/drivers.py` groups 端点: 已映射 dac 的 level/category 用 alarm_codes overlay, payload 加 `standard_code_name`

**alarm_codes GET 按 code 数字升序**:
```python
def _sort_key(ac):
    try: return (0, int(ac.code))
    except (TypeError, ValueError): return (1, ac.code or '')
```
表现: `1, 2, 3, 4, 5, 7, 8, 10, 11, 12, ...` (不再字符串序 `1, 10, 11, 12, 2, ...`)

**前端 categoryLabel** (`DriverAlarmCodeDict.vue`): `fault→故障 / performance→性能 / connectivity→连通 / environment→环境`, 跟 levelLabel 对齐。

### 验证 (容器内 Python 直跑)

```
dv=18 V_GJZT_WDGJ -> ('environment', '温度告警', '38')
  dac.category    = None (driver 私码没填)
  alarm_codes.38  = high / environment
  返回 'environment' ← 平台标准码源头 ✅

30/30 dac 全映射 (S5.1 + 用户 UI 补)
  dv=18 V_GJZT_ZBGJ  -> performance ← std 5 驻波告警
  dv=15 MNB_GJZT_J*  -> connectivity ← std 12/16 收/发无光
  ...
```

### 部署

- `docker compose -f docker-compose.bundle.yml build app` (含 frontend 多阶段, image sha: `7d932af01ba6` 终态)
- `docker compose -f docker-compose.bundle.yml up -d app` ✅
- bundle: `AlarmRuleTemplates-DH5_6ZPa.js` + categoryLabel map 已 grep 验证入 dist

### 关联

- plan: `~/.claude/plans/cuddly-pondering-pebble.md`
- 上游 v0.6: `260544c` (上一条 changelog)
- 下一步: S1.2 alarm_codes 重名合并 (用户自维护, 不入此 plan)

### 风险闭环

- S1.2 — 用户决策"自维护字典", 不再统一合并, 27 条字典维持现状
- 字典翻译 [[project_alarm_code_dict_translation_todo]] — 标准化层做完, 翻译入口已落 (字典 tab + 平台标准码抽屉), TODO 可关
- B.20 Analytics 数据层 — S3 排期, 此次落地的 alarms.standard_code 列已为切片预备好


## 2026-05-23 — 健康度规则参与算分的告警类型 走标准码字典 (方案 B)

### 背景

P1 增强落地后, 告警规则模板的 codes-for-version / _resolve_alarm_metadata / drivers.groups 三端口
已切到alarm_codes 单一源头模式. 但 health 模块第 4 个端口 `applicable_alarm_codes` 漏改:
当前 category 解析 fallback L1=template_items → L2=dac.category → L3='fault'.

dac.category 在 Plan A 落地后实际是 NULL (字典是单一源头, dac 不再填), 所以所有未被 template_items
覆写的告警全部命中 L3='fault'. 用户在健康度规则编辑器里看到:

  环境 (environment) ← 空, 温度告警没出现
  故障 (fault)       ← 温度告警 V_GJZT_WDGJ 误归这里

用户提诉求: 先判断当前项目各系统中有哪些正在加载运行的驱动, 然后将这些驱动在告警规则-驱动告警码字典

## 2026-05-23 — 健康度规则"参与算分的告警类型" 走标准码字典 (方案 B)

### 背景

P1 增强落地后, 告警规则模板的 codes-for-version / _resolve_alarm_metadata / drivers.groups 三端口
已切到"alarm_codes 单一源头"模式. 但 health 模块第 4 个端口 `applicable_alarm_codes` 漏改:
当前 category 解析 fallback L1=template_items → L2=dac.category → L3='fault'.

dac.category 在 Plan A 落地后实际是 NULL (字典是单一源头, dac 不再填), 所以所有未被 template_items
覆写的告警全部命中 L3='fault'. 用户在健康度规则编辑器里看到:

  环境 (environment) ← 空, 温度告警没出现
  故障 (fault)       ← 温度告警 V_GJZT_WDGJ 误归这里

用户提诉求: "先判断当前项目各系统中有哪些正在加载运行的驱动, 然后将这些驱动在告警规则-驱动告警码字典
中被定义的内容关联过来, 自动按照分类维度划分".

### 方案 B (用户裁决)

- 严格按"字典里被定义" = 已映射 standard_code 的驱动码才算告警源
- 未映射的不展示 → 强迫运维去字典页补映射, 避免误归类
- category 走 `dac.standard_code → alarm_codes.category` (跟 P1 三端口对齐)
- L1 template_items.category 保留作"项目级覆写"

### 实现

#### 后端 app/routes/health.py applicable_alarm_codes()

- driver_alarm_codes 查询加 `DriverAlarmCode.standard_code.isnot(None)` 过滤
- 加载 `std_map = {ac.code: ac for ac in AlarmCode.query.all()}`
- category 解析简化为 2 层:
  - L1: template_items[(vid, code)].category (项目级覆写, 最高优先级)
  - L2: alarm_codes.category via dac.standard_code (字典权威)
- 返回 JSON 每条加 `standard_code` + `standard_code_name` 字段
- source 标签新增 `standard_code` (绿色), 移除 `driver_default` / `default` 路径

#### 前端 frontend/src/views/HealthRules.vue

- sourceLabel map 加 `standard_code: '字典'`
- CSS `.src-standard_code` (绿色背景, 跟"已映射" tag 色调一致)
- 区块 hint 改写: 数据源 = 当前项目内 active 驱动已映射到平台标准码的告警 (未映射的请去
  告警规则 → 驱动告警码字典 补)

### 验证

项目 1 → 默认系统, active driver_targets:
- sa=6, dt=6, vid=17, V1.0.2 (和源模拟近远端机驱动)
- sa=6, dt=7, vid=18, V1.0.3 (udp_channel_machine 信道机)

容器内 SQL 实测 applicable_alarm_codes 输出:

```
=== fault (0) ===          ← 之前温度告警误归在这, 现在清空 ✅
=== performance (5) ===
  MNB_GJZT_YDSXALC → 31/上行ALC告警
  MNB_GJZT_YDXXALC → 32/下行ALC告警
  MNB_GJZT_YDXXSCQGL → 35/欠功率告警
  MNB_GJZT_YDZB → 5/驻波告警
  V_GJZT_ZBGJ → 5/驻波告警
=== connectivity (4) ===
  MNB_GJZT_JDFWG / YDFWG → 16/发无光
  MNB_GJZT_JDSWG / YDSWG → 12/收无光
=== environment (1) ===
  V_GJZT_WDGJ[温度告警] → 38/温度过高告警  ✅
```

未映射的驱动私码不再展示 (强迫运维去字典页补).

### 部署

- `docker compose -f docker-compose.bundle.yml build app` (含 frontend 多阶段)
  - 新 image: `sha256:858d31417bd6`
  - 新 bundle: `index-Bkh2_ksC.js` + `index-bGW5XL7u.css`
- `docker compose -f docker-compose.bundle.yml up -d app` ✅
- :5003 已拉到新 hash, Last-Modified 16:27:20

### 关联

- 上游 c3fe56d feat: 告警码标准化映射 方案 A (P1 三端口)
- 健康度规则模块 G-029 (2026-05-20 落地) 第二轮迭代
- TODO 闭环: 健康度规则现已正确按字典维度归类, 跨驱动告警归一在标准码层级


## 2026-05-23 — 设备中心模块上线 (S1~S6 全 sprint 一次性落地)

### 背景

「我的项目」分类新增第 5 个一级菜单「设备中心」, 用户视角的设备查看 / 实时监控.
范围 = 管理员在「系统管理-设备管理」配置的项目设备 (Device.project_id 限定).

spec: `docs/superpowers/specs/2026-05-23-device-center-design.md` (10 项决策签字)
plan: `docs/superpowers/plans/2026-05-23-device-center.md` (21 task / 6 sprint)

### 模块结构

```
/device-center                  ← 壳 (DeviceCenter.vue)
  /device-center/overview       ← 设备概览
  /device-center/list           ← 设备列表 (含位置弹窗 + 详情抽屉 readonly)
  /device-center/dashboard      ← 实时看板 (多 Tab + 1Hz SSE + 放大下钻)
```

### Sprint 切片落地

**S1 概览页 + stats API**
- 新增 `app/routes/device_stats.py` 5 endpoint
- `app/routes/health.py:overview_top_alarms` 加 `system_id` 过滤
- 前端 `DeviceCenter.vue` 壳 + `DeviceCenterOverview.vue` + `SystemSegmented.vue`
- 后端 GROUP BY 聚合 (无 N+1), hours clamp ≤168, apply_project_scope 一致
- smoke 6/6 通过

**S2 列表页 + 抽屉抽取**
- `DeviceDetailDrawer.vue` 加 `readonly` prop
- `DeviceLocationDialog.vue` 复用项目历史版 (室内/室外/无位置三态)
- `DeviceCenterList.vue` 复用 /api/devices, NfPagination 吸底, 在线优先排序

**S3 看板骨架 + 持久化**
- 新表 `user_dashboards` + `user_dashboard_cards` (ON DELETE CASCADE), 索引到位
- `app/routes/dashboards.py` 9 endpoint, 跨用户 403, 单看板上限 16
- `useDashboardStore.js` + `DashboardTabs.vue` + `TelemetryCard.vue` + `AddDevicesDrawer.vue`
- 卡片网格 N<=4 时 N 列均分, >4 固定 4 列
- smoke 7/7 通过

**S4 SSE 实时流**
- `telemetry_store.py` 加 `latest_batch(subs)` + `meta` 参数
- 新增 `telemetry_broadcaster.py` 1Hz daemon 线程
- 新增 `telemetry_stream.py` SSE endpoint (token 走 query)
- 帧格式: `event: tick` + `{ts, values:[{d,m,v,color,stale}]}`
- `useTelemetryStream.js` composable: subs watch + 重连 + visibility 30s 自动断
- `TelemetryCard.vue` 从轮询切到 prop tick, stale 折线淡色
- smoke broadcaster 3/3 + stream 4/4 通过

**S5 放大态 + 下钻**
- `TelemetryCardExpanded.vue` 居中 Modal, 时间预设 + 自定义 datetime range (上限 30d)
- 拖选 zoom + 面包屑下钻栈
- 4 值同显 + 阈值 markLine
- 后端 history 增加 `from`/`to` ISO 参数

**S6 列表批量加入看板**
- `BatchAddToDashboardDialog.vue` 选目标 / 新建 + 上限校验

### Bug 修复 (用户反馈)

1. Overview 整页超出 viewport → pg-scroll overflow:hidden + grid 等分剩余高度
2. 列表排序: 在线优先 (online > fault > offline, 同状态 zh locale 名称排序)
3. 信道机告警 → 时间窗 7d + 新「按设备类型告警分布」横向柱状 (含 0 告警类型)
4. 看板卡片下拉全相同 → `_metrics_for_device` 放宽过滤: `data_class='telemetry' OR (power_rw='R' AND param_type='1')`
5. 近端/远端混在一起 → 按 product_type 启发式过滤 param_code 拼音前缀 `_jd`/`_yd`
6. Mock 数值不像物理量 → `_generate_point` 加 meta 参数, 按 unit/param_name 分类
7. dBm 负值曲线"反向"填充 → `areaStyle.origin: 'start'`
8. 放大态无法选任意时间段 → 加 datetime range picker + 后端 from/to 支持

### Follow-up (代码内已标注)

- 近端/远端筛选靠拼音命名约定 — 后续驱动 XML 加 `applicable_product_types` 字段做严格映射
- Mock 数值分类靠 unit 关键字 — 真实 TimescaleStore 接入后该层不再生效
- NfConfirm 替换 prompt/confirm (DashboardTabs/DeviceLocationDialog) — ui_confirm_dialog_todo
- alert 替换 NfToast — ui_confirm_dialog_todo
- 概览 online-trend 一期占位 — 等 health snapshot 接入改真实分桶
- 卡片 stale 角标 mock 永远 False — 等真实 store hold 逻辑激活

### 关键决策 (来自 spec)

| 决策点 | 选择 |
|--------|------|
| 实时推送机制 | SSE (单向 + 复用 alarm hub 模式) |
| 看板存储维度 | per-user (本地单项目) |
| 看板套数 | 多套 + Tab |
| 添加设备 UX | 右侧抽屉 (左系统树 + 右多选表) |
| 时间下钻 | 拖选 + 面包屑 |
| 1Hz 数据 | 驱动原生频率 + 后端 hold 补 1Hz |
| 显示模式 | 小卡下拉切换, 放大态四值同显 |

### 部署

- 全部改动: host 代码已在仓 + 容器 r/w 层已 docker cp + gunicorn HUP / vite build + dist docker cp
- **未 rebuild image** — `docker compose down` 后所有改动会丢, 需 `make build` 把改动 bake 进新 image

### 关联

- spec: `docs/superpowers/specs/2026-05-23-device-center-design.md`
- plan: `docs/superpowers/plans/2026-05-23-device-center.md`
- 上游 v0.6 告警中心交付 (3f0e5f9, 复用 telemetry / health 模块)
- 后续真实数据: telemetry_store factory 切 TimescaleStore


## 2026-05-23 (P.M.) — 真实驱动 telemetry 数据接入 (TimescaleStore 落地)

### 背景

设备中心 S1~S6 全模块以 MockTelemetryStore 一期交付, 看板/详情/历史均是 mock 数据.
本次接入真实驱动数据, 把 mock 切到 TimescaleStore.

### 现状摸底

- `device_telemetry_ts` TimescaleDB hypertable 早在 Sprint 1 已建好 (schema ts/device_id/metric/value), 但 **0 行写入** — 历史没人写
- `device_param_values` 当前值表正常工作 (54 行/4 设备, 边缘 POST /api/devices/by-code/<code>/params 持续 upsert)
- 真实数据流: 驱动 → 边缘 → 上云 upsert 当前值表, **完全没进时序**

### 改动

**1) `app/services/telemetry_store.py`** 新加 `TimescaleStore(TelemetryStore)` 类:
- `latest(d, m)`: SELECT value, updated_at FROM device_param_values, try float
- `latest_batch(subs)`: 单 SELECT WHERE device_id=ANY + param_code=ANY, stale 判定 (>60s)
- `query(d, m, from, to, agg)`: raw 直查 device_telemetry_ts, 1m/1h 用 `date_trunc` (PG 标准, 不依赖 timescaledb extension, smoke 也跑得通)

**2) factory 切换** — `get_telemetry_store()` 默认走 `TimescaleStore`;
   `TELEMETRY_STORE=mock` env 切回 `MockTelemetryStore` (dev/test 兜底).
   新加 `reset_store_singleton()` 给 smoke 用.

**3) `app/routes/devices.py:upsert_device_params_by_code`** upsert 时同步入时序:
- 每个 param 后 try float(value); 成功就 collect 到 ts_rows
- 主 commit 后, 独立 INSERT INTO device_telemetry_ts ON CONFLICT DO NOTHING
- 失败不影响主路径 (try/except 包裹)
- 响应增加 `ts_rows` 字段返回入库数量

**4) smoke** `scripts/smoke_telemetry_timescale.py` 9/9 通过

### 决策

- **非数值参数**: try float 失败就跳过时序入库 (但 device_param_values 仍记当前值). 字符串/枚举不计入时序.
- **历史灌入**: 不灌. 现有 54 行 device_param_values 不补到时序, 从现在开始累积. 避免假数据.
- **stale 阈值**: 60s. 驱动上报通常 5~30s, 超 60s 视为"数据延迟" (TelemetryCard 角标激活).
- **time_bucket vs date_trunc**: 改用 `date_trunc` 标准 PG 函数, smoke 兼容, 生产仍 hypertable 加速.

### 验证 (HUP 后 ~90 秒)

```
rows | dev_cnt | metric_cnt |         min         |         max
  90 |       3 |         33 | 2026-05-23 14:01:35 | 2026-05-23 14:03:12
```

真实驱动每 ~30s 一轮上报, 1 轮 33 个数值参数 (信道机/远端机 等).
看板/列表卡片现在显示真实数值; 历史从 14:01:35 累积.

### Mock 副作用

- MockTelemetryStore 保留 (env var 兜底); `_generate_point` 按 unit 分类 heuristic 不再生效
- 卡片 stale 角标真实激活: 驱动停上报 >60s 时显示 ⚠

### Follow-up

- 字符串值 enum mapping (如 normal=0/warn=1) 暂不实现
- 时序数据 retention policy 后续按数据量评估; 当前全保留
- TimescaleStore.query 大区间 raw 数万点 → 依赖 history endpoint agg 自适应 (≤6h raw/1m, >6h 1h)

### 关联

- spec/plan: docs/superpowers/{specs,plans}/2026-05-23-device-center-*.md
- 上游设备中心 commit: 26be46a (S1~S6 全模块)


## 2026-05-24 — 设备详情抽屉「告警」tab v2 重设计 + 设备列表 tabs 重构

### Part A — 设备列表 (DeviceCenterList) tabs 重构 (前次工作收尾)

- 列表顶部按设备类别分 Tab (信道机/近端机/远端机/天线/信标/分路器/双工器/合路器/对讲机...)
  来源 = productTypes distinct product_type, 顺序对齐 Devices.vue STAT_TYPE_ORDER
- 首个 Tab「全部」count = allDevices.length
- 取消顶部全局 SystemSegmented + 复选 + 批量加入看板入口
- 每 Tab 独立筛选: 搜索(名称/IP/型号) + 系统 + 状态 + 区域楼层二级联动
- 区域楼层二级: 区域下拉 + 楼层下拉 (选区域后楼层下拉缩小到本区域内, 切区域清空已选楼层)
- 表格列重构 (10 列): 序号 / 名称 / 设备ID / IP / 系统 / 状态 / 位置(区域-楼层) / 描述 / 最近通讯 / 操作
- 设备ID 用 talkie_id(对讲机) / repeater_id(信道机) 用户设定 ID, 其他类型显示 —
- 表格白色背景, hover 淡灰

### Part B — 设备详情抽屉「告警」tab v2 (G-031.2 重设计)

用户反馈 8 点疑问 (没显示告警类型/triggered 英文/活跃缺视觉指示/表现不易理解/
大量告警一字排开/期望按告警项聚合/alarm_events hypertable 必要性/跨抽屉复用影响)
驱动 UI 表达重设计.

**后端** app/routes/alarms.py:device_alarm_summary
- 新增 stats.last_24h_times (近 24h 累计触发次数, 顶部 stats 卡 2 用)
- 新增 codes[].description / codes[].driver_version_id 透传 (未触发项展开后驱动定义说明)

**前端** frontend/src/components/DeviceDetailDrawer.vue 告警 tab 完全重写
- 顶部 stats 精简 2 卡: 当前活跃 (活跃>0 红卡 / =0 绿卡 「全部正常」) + 近 24h 触发次数
- 告警项列表 (一起列出全部 codes, 含从未触发)
- 排序 (前端 sortedAlarmCodes): triggered>acknowledged>processing > recovered > never, 同组 last_seen DESC
- 状态词汇中文化: triggered→触发中 / acknowledged→已确认 / processing→处理中 / recovered→已恢复 / never→未触发
- code fallback: 未知告警 #N
- 手风琴展开 (toggleExpanded 复用; 多项可同时展开)
  - 已触发: 当前状态卡 + 历史统计卡 (累计持续/平均间隔, 前端 cumulativeDuration/averageInterval/_formatMs) + 最近记录表
  - 未触发: 「该告警项暂未触发过」+ 驱动定义说明 (description/level/dv_id)
- 行内时间窗 segmented [近 7d|30d|全部], 默认 30d, 每行独立 (perRowRange Map)
- 4 种状态色卡 (红 #fef2f2 / 橙 #fff7ed / 灰 #f9fafb / 透明) + 左侧色条

### 共享

DeviceDetailDrawer.vue 同时用于 /devices (admin) + /device-center/list (user readonly).
告警 tab 不涉及编辑, 改一处两边生效.

### alarm_events hypertable 决策

保留 (flapping 检测 + 聚合统计, 不冗余). 仅后端使用, UI 不直接暴露事件流.
当前 UI 暴露的是 instances 聚合数据 (alarms 表), 而非 raw events.

### smoke

scripts/smoke_alarm_summary_v2.py 3/3 通过 (stats.last_24h_times + description + driver_version_id)

### 关联

- spec: docs/superpowers/specs/2026-05-24-device-alarm-tab-redesign.md
- plan: docs/superpowers/plans/2026-05-24-device-alarm-tab-redesign.md
- 上游 G-031.2 (5/21) 管理员视角告警全景 endpoint
- 上游 b63491a..79f8932 设备中心列表 / 实时遥测真实数据接入



## 2026-05-24 (晚) — 设备详情抽屉「告警」tab v2 重设计 (v2 修订版) + 排版优化

### 背景

5/24 上午刚交付的告警 tab v1 用户实际试用后给出 6 点反馈:
1. 顶部 2 卡 stats (当前活跃 / 近 24h 触发次数) 信息密度太低, 删掉
2. 行内时间窗 [7d|30d|全部] 三档冗余, 30d 已够大
3. "持续 2d 5h" 紧凑摘要不直观, 缺乏事件 ID 锚点
4. 缺少与告警中心的"事件 ID / 处理流程"联动
5. 列表里出现驱动字典外的"野"告警码 ("2" / "10"), 用户认为"不应该出现"
6. 状态指示不够直观, 要求红/绿圆点

### Part A — 后端 alarm-summary scope 收紧 + instance 字段扩展

**app/routes/alarms.py:device_alarm_summary**

1. **scope 修复 (1 行)**: `all_codes = set(code_dict_map.keys())` (旧: 与 `by_code_instances.keys()` 并集),
   字典外的"野"告警实例 (如 driver_version_id=NULL 的历史 stray) 不再混入设备视角.
   告警中心仍可见, 仅设备详情抽屉隐藏. 不动 alarm 表数据.

2. **批量预加载 user_map**: 一次性 `User.query.filter(User.id.in_({handled_by, closed_by ...}))`,
   避免 N+1.

3. **instances[] 新增 8 字段** (v0.6 5 态状态机数据透传):
   - handled_by_name (join users.realname or .account)
   - recovered_at / recovery_source
   - closed_at / closed_by / closed_by_name
   - handle_note / ignore_reason

### Part B — 前端告警 tab 重设计

**frontend/src/components/DeviceDetailDrawer.vue** 告警 tab 完全重写.

**视觉/交互简化:**
- 删除顶部 2 张 stats 卡 (`alarm-stats-v2`/`alarmActiveCount` 等全部移除)
- 左侧 8px 红/绿圆点 (active = 红 + glow shadow / 正常 = 绿) 替代 4 种状态色卡背景
- 中文化状态: triggered→触发中, recovered→已恢复, never→正常
- 行内时间窗 segmented 删 'all' 档, 仅保留 [近 7d | 近 30d], 默认 7d
- 删除"累计持续 / 平均间隔"卡 + 对应 cumulativeDuration/averageInterval helpers

**新增展开面板 4 区块:**
- 活跃面板 4 字段 2×2 网格 (当前状态 / 触发时间 / 持续时间 / 累计触发次数)
- 事件ID 区: `#33` + [📋 FileClock 流程时间线] + [→ ExternalLink 打开告警详情]
- 行内时间线 (默认收起, 点 📋 展开): 4 节点 (触发 / 已确认 / 设备恢复 / 已关闭),
  实心彩色 = 已发生, 空心灰 = 未发生
- 最近记录表 5 列: 事件ID / 触发时间 / 持续 / 流程 / 操作 (每行末尾 2 图标按钮独立展开 per-row 时间线)

**时间线节点映射** (按 Alarm 5 态状态机字段):
| 节点 | 出现条件 | 字段 |
|-----|---------|------|
| 触发 | 总是 | created_at + alarm_times |
| 已确认 / 处理中 | handled_at 非空 | handled_at + handled_by_name |
| 设备恢复 | recovered_at 非空 | recovered_at + recovery_source |
| 已关闭 / 已忽略 | closed_at 或 status='ignored' | closed_at/_by_name + handle_note 或 ignore_reason |

**跳转告警中心:**
`router.push('/alarm-center/detail/' + alarmId)` (路由已存在 G-031.2)

**排版优化 (用户反馈"撑满抽屉宽度不舒服"):**
- 列表外层去掉整体大白卡, 每行改为独立白卡 (border + radius 8px + shadow + hover 阴影加深)
- 行与行 gap 10px, 卡片"浮起来"感
- 行高 padding 14px×16px (恢复原始舒适高度, 不再 squish 到 10px)
- 展开 body 白底, 顶部分割线; 内部信息块淡灰背景 + 浅边框, 形成"白卡+灰块"视觉层级
- 表格 table-layout: fixed + colgroup 固定列宽 (64/—/64/72/72)

### 共享

DeviceDetailDrawer.vue 仍同时服务 /devices (admin) + /device-center/list (user readonly),
改一处两边生效. 告警 tab 不涉及编辑, readonly prop 不影响其行为.

### smoke

scripts/smoke_alarm_summary_v3.py 4/4 通过:
1. codes 严格锚到字典 (野告警 X/Y 已过滤)
2. instances[] 含 8 新字段
3. handled_by_name / closed_by_name 正确 join users
4. 字典外 instance 完全隔离

### 部署

热部署: docker cp app/routes/alarms.py + dist/ → docker kill --signal=HUP netflex-app.
**需要 make deploy 全量 rebuild 才能永久化** (当前在 r-w 层, docker compose down 会丢).

### 关联

- spec: docs/plans/2026-05-24-device-alarm-tab-redesign-v2-spec.md
- plan: docs/plans/2026-05-24-device-alarm-tab-v2-plan.md
- 上游 v1 (5/24 上午) 936db94 feat(device-center): 设备列表 tabs 重构 + 详情抽屉告警 tab v2
- 告警中心详情路由: /alarm-center/detail/:id (frontend/src/router/index.js:70)

## 2026-05-26 — 定位地图阶段 1 Sprint 0 (基础骨架 + RBAC + LocationMapBase 抽取)

### 范围

定位引擎三阶段路线之**阶段 1 Sprint 0**, 把现有"定位地图"一级菜单从单页扩成**父级 + 2 个二级**:
- 实时定位 (`/location-map/realtime`) — Sprint 1 实施
- 历史轨迹 (`/location-map/history`) — Sprint 2 实施

Sprint 0 仅做"骨架": 路由 + 菜单 + 公共组件抽取 + service 抽象层 + RBAC 权限. 两个二级页面是带 banner 的占位 shell, 都渲染相同的 LocationMapBase (沿用现有高德 3D + 区域 polygon + indoor 楼层模式).

**11 个 task** (全签):
1. T1 RBAC: 加 `location:view` + `location:history` 2 个 permission code, 分配 engineer + operator (viewer 通过 `:view` 后缀规则自动获得 view)
2-3. T2/T3 前端 service 抽象层: `services/positions/` (mock + http + factory) — Mock 默认开, 阶段 2 后端落地后设 `VITE_USE_POSITIONS_MOCK=0` 切真实 HTTP
4. T4 路由父子重构: `/location-map` 父级 + realtime + history children + `/personnel-locations` + `/my-project/locations` + `/trajectory` 全兼容重定向
5. T5 路由 guard: 第三个 `router.beforeEach` 检查 `meta.requiresPermission`, 拒了 redirect `/` + console.warn
6. T6 菜单父级 + 2 children (跟 alarm-center / device-center 风格一致)
7. T7 LocationMapBase 抽取: 现 818 行 LocationMap.vue → 30 行 LocationMapLayout.vue + 849 行 components/LocationMapBase.vue (props 化 projectId + readOnly + emit 5 事件 + defineExpose 4 方法)
8-9. T8/T9 RealtimePositioning + HistoryTrajectory shells (Sprint 1/2 占位 banner + 渲染 LocationMapBase)
10. T10 旧 LocationMap.vue + Trajectory.vue 加 `[DEPRECATED 2026-05-26]` header (Sprint 1/2 落地后删, Sprint 0 保留防回滚)
11. T11 build + deploy + 用户视觉验证

### 翻车与恢复

**事件**: T1-T6 实施期间全走 `docker cp` (容器 r-w 层), 在 T6 → T7 中间用户那边触发 `make deploy` (用于 ddp-s1 commit `44360f5`), 容器被 recreate, T1-T6 的 r-w 层改动全丢. T7-T10 在 recreate 之后才 docker cp, 留在新 r-w 层活下来.

**症状**: 容器内 `permissions_catalog.py` mtime 回到 5/22 (image baked), MainLayout.vue 回到 5/25; T2/T3 的 `services/positions/` 目录消失; 路由 router/index.js 回到 pre-T4 状态. **DB 行保留** (bootstrap_rbac 已 INSERT, 不会因文件回滚而 DELETE).

**根因**: 违反 memory `feedback_rebuild_image_reminder` ★★ — 多 task Sprint 全部走 docker cp 而不改 host 源码, 任何 third-party `make deploy` 都会摧毁中间产物.

**恢复 (单 subagent 7 phase 完成)**:
- Phase 1: 从容器把 T7-T10 4 个新文件 + 2 个改 header extract 回 host (这些是容器独有的, 不能丢)
- Phase 2-6: 重做 T1-T6 改动**直接编辑 host 源码** `/root/Netflex_claude/Netflex/`
- Phase 7: `make build-fe` + `make deploy` 全部 baked into image

**新教训**: memory `feedback_rebuild_image_reminder` 已升级 — 多 task Sprint **必须直接改 host 源码**, 不要全程 docker cp 当 r-w 工作. 仅单次紧急 hotpatch 才允许 docker cp.

### 文件 (10 处改动)

**修改**:
- `app/utils/permissions_catalog.py` — PERMISSION_CATALOG 加 2 条 + engineer/operator 各加 2 个 perm code
- `frontend/src/router/index.js` — 父子路由 + 旧路径兼容 redirect + 第三个 beforeEach guard
- `frontend/src/layouts/MainLayout.vue` — 定位地图菜单加 children
- `frontend/src/views/LocationMap.vue` — 加 `[DEPRECATED 2026-05-26]` header
- `frontend/src/views/Trajectory.vue` — 同上

**新增**:
- `frontend/src/services/positions/{types,mock,http,index}.js` — service 抽象层 (Mock 默认 + Factory)
- `frontend/src/views/location-map/LocationMapLayout.vue` — 父级路由壳子 (面包屑 + router-view)
- `frontend/src/views/location-map/RealtimePositioning.vue` — Sprint 1 shell
- `frontend/src/views/location-map/HistoryTrajectory.vue` — Sprint 2 shell
- `frontend/src/views/location-map/components/LocationMapBase.vue` — 公共地图基础组件 (props: projectId, readOnly; emit: area:dblclick, indoor:enter, indoor:exit, floor:change, map:ready; expose: enterIndoor, exitIndoor, switchFloor, getMarkerLayer)

### 验证 (post-deploy)

**DB**:
```
SELECT code FROM permissions WHERE code LIKE 'location:%';
→ location:history, location:view (2 rows)

SELECT r.slug, p.code FROM role_permissions rp
  JOIN roles r ON r.id=rp.role_id
  JOIN permissions p ON p.id=rp.permission_id
  WHERE p.code LIKE 'location:%';
→ engineer×2, operator×2, viewer×1 (admin 隐式)
```

**容器**: T1-T10 全部文件 baked into image (mtime > deploy 时间), 经 `make deploy` smoke pass (area.py SHA1 host=container, beacons API 200, app create OK).

**用户视觉验证**:
- /location-map → redirect /location-map/realtime, banner "Sprint 1 待实施" + 地图 ✓
- /location-map/history → banner "Sprint 2 待实施" ✓
- /trajectory → redirect /location-map/history ✓
- /personnel-locations → redirect /location-map/realtime ✓

### 部署

`make deploy` (image rebuild + compose up --force-recreate). 不是热 patch — Sprint 0 改动持久化 in image.

### 关联

- spec: `docs/plans/2026-05-26-location-map-stage1-presentation-spec.md` (13 决策点)
- plan: `docs/plans/2026-05-26-location-map-stage1-sprint0-plan.md` (11 task)
- 路线 memory: `project_location_engine_planning.md` (outside-in 三阶段)
- 教训 memory: `feedback_rebuild_image_reminder.md` 升级 (多 task Sprint 必须改 host 源)
- 上游: LM 系列 (2026-04-24 重构) + LM-001/002/003 实施 (2026-05-24 LocationMap.vue 重构)
- 下游 Sprint 1 (实时定位完整功能 14 子组件) + Sprint 2 (历史轨迹回放 6 子组件) 待单独 plan


---

## 2026-05-26 — 定位地图阶段 1 Sprint 1 (实时定位完整功能)

### 范围

阶段 1 Sprint 1: 在 Sprint 0 (路由 + LocationMapBase 抽取) 之上把 `RealtimePositioning.vue` shell 扩成 spec §3 完整业务页 — 顶部模式 tab、左侧设备列表 + chip filter、右侧详情抽屉、右上室外统计浮卡、右下楼层指示器、markers + 状态环 + (cluster TODO)、多目标跟踪 ≤5 + primary + 拖尾、智能跟随、Mock SSE 1Hz 推流接入.

**12 个 task** (全签):
1. **T1** LocationMapBase 扩展: 新增 expose `getMapInstance / floorWorldToPixel / getCurrentFloor` + emit `floor:resize` + `currentFloor` ref + resize listener. **Code 审抓出 critical bug**: 我 plan 假设的 `floor.width_m/height_m` 字段不存在, 改用 `image_width/image_height/scale` 派生
2. **T2** `markerRenderer.js` — icon + 状态环 + 跟踪环 + primary 内描边 DOM 工厂. **Implementer 抓出**: plan 假设的 `getDeviceIconSvg` util 不存在, 改用项目实际的 `device.icon_asset` (DB 存 emoji 或图片 URL), `_iconAssetHtml` helper 沿用 IconAssetThumb.vue 逻辑
3. **T3** `tracking.js` Pinia store — 多目标跟踪 ≤5, primary 切换, 4 入口共享态, `lastFullError` 满载 toast 触发器
4. **T4** `trailRenderer.js` + `smartFollow.js` — outdoor 5s 拖尾分段 polyline alpha 渐变 + 模式切换智能跟随决策表
5. **T5** `ModeSwitcher.vue` — 顶部 [室外][室内] tab + 区域 selector + 1Hz live 呼吸点 + ⊞ 全部框选按钮
6. **T6** `DeviceListPanel.vue` — 左侧 280px 列表 + 4 类 chip filter (类型/状态/系统/区域) + 搜索 + outdoor 默认折叠 / indoor 默认展开
7. **T7** `DeviceDetailDrawer.vue` + `DeviceMarkerTooltip.vue` — 右侧 360px 抽屉 (多目标 tabs / 字段表 / 5 个快捷按钮) + hover 简略 2 行 tooltip
8. **T8** `OutdoorStatsPanel.vue` — 右上浮卡 (在线/离线/告警 + 区域分布 + 1h sparkline)
9. **T9** `FloorIndicator.vue` (原 `FloorElevation.vue`, 用户拍板改名) — 右下楼层指示器 widget, 垂直堆叠色块 + 当前层蓝高亮 + 目标层闪烁 + 跨层提示
10. **T10** `markerCluster.js` — AMap.MarkerCluster 接入 (zoom < 14 聚合阈值). **运行时翻车**: AMap 2.0 MarkerCluster 在我们环境下不自动 add markers, 需显式 `map.add(marker)` 配合
11. **T11** `RealtimePositioning.vue` 主整合 — 替换 Sprint 0 shell, ~640 行, 串联 10 子组件 + 4 模块 + Pinia + service. **Code 审 APPROVED + 2 minor**: 加 `tracking.clear()` 到 onUnmount + `@floor:change` 安全网
12. **T12** build + 部署 + 用户视觉验证

### 翻车与恢复

**翻车 1: build 源不在容器**: T1-T11 全部 `docker cp` 写到 `netflex-app:/app/frontend/src/...` 容器 r-w 层. T12 `vite build` 从 host `/root/Netflex_claude/Netflex/frontend/` 拉源 (`docker run -v $(pwd)/frontend:/work`), 但 host 源还是 Sprint 0. 结果 build 出 1.15 KB 的 Sprint 0 shell chunk, 用户进页只看到地图 + "Sprint 1 待实施" banner.
- **修复**: scp 13 个文件从本地 mirror 到 host `/root/Netflex_claude/Netflex/frontend/`, 重 build → `RealtimePositioning-CJ-4xEit.js` 33.58 KB (Sprint 1 真实装).
- **memory 沉淀**: `feedback_host_source_vs_container.md` — docker cp ≠ build source, 必须 scp 到 host.

**翻车 2: markers 不可见 (1 of 2 - 数据)**: Sprint 1 主整合后, 用户硬刷新只看到地图骨架 + 部分子组件 (列表 / mode tab), 但 §3.4-§3.8 全部缺失 (markers / cluster / 抽屉 / 浮卡 / 楼层指示器). 浮卡数据没显示 → 是更大问题.
- **根因**: mock 设备 ID 是虚构 101-104, 跟真实 devices API 返回的 ID 不重合 → enrichedDevices 里所有真实设备 `_position` 都是 null → markers 数 = 0 → 抽屉/拖尾/cluster/浮卡数据全没来源.
- **修复**: ①mock outdoor 坐标 `[121.47, 31.23]` → `[121.377, 31.278]` 对齐真实"测试区域" (area_id=8). ②mock indoor area_id 5/floor 12 (虚构) → 8 ("测试区域") / 18 ("Default1") (真实库 ID). ③`ghostDevices` computed 合成: positions 里有但 devices 里没的 mock ID, 自动注入 4 个 ghost device meta 到 enrichedDevices, 让真实 + ghost 共存.

**翻车 3: markers 不可见 (2 of 2 - 渲染)**: ghost device 合成后 HUD 显示 outMarkers=2 创建成功, cluster items=2, 但地图上还是看不到 markers.
- **根因**: AMap.MarkerCluster 在 AMap 2.0 不会自动 `map.add(marker)`, 但官方文档没明说. 我代码只把 markers push 给 cluster, 期待 cluster 接管显示, 结果 cluster 没把 markers 渲染出来 (可能高 zoom 期望直接显示但未触发).
- **修复**: 显式 `map.add(marker)` 兜底 + 保留 `cluster.setMarkers()` 让 cluster 在低 zoom 接管. §3.7 cluster 高 zoom 散开行为还需 follow-up 调优 (4 mock 设备演示无影响, 真后端百级设备前再处理).

### 中途用户决策

- **改名 FloorElevation → FloorIndicator** (2026-05-26): 用户指出"立面图"是建筑学术语 (指建筑剖面绘图), 跟我们的"楼层导航 widget"概念脱钩. 改名 spec §3.8 + 组件文件 + import 引用 全部同步. Sprint 1 plan 是已执行历史文档不改.

### 改动清单

**前端** (host `/root/Netflex_claude/Netflex/frontend/src/`):
- **修改** `services/positions/mock.js` — outdoor 坐标对齐 / indoor area_id=8 / 添加 `getMockDeviceMeta` export / projectStats 多区域 + 12 点 sparkline
- **修改** `views/location-map/RealtimePositioning.vue` — 重写, ~640 行, 整合 10 子组件 + 4 模块 + ghost device 合成 + map.add 兜底
- **修改** `views/location-map/components/LocationMapBase.vue` — 加 3 expose + 1 emit + currentFloor ref + resize listener (Sprint 0 818 → 902 行)
- **新增** `stores/tracking.js` (85 行, Pinia 多目标)
- **新增** `views/location-map/components/{ModeSwitcher,DeviceListPanel,DeviceDetailDrawer,DeviceMarkerTooltip,OutdoorStatsPanel,FloorIndicator}.vue` (6 文件)
- **新增** `views/location-map/realtime/{markerRenderer,markerCluster,trailRenderer,smartFollow}.js` (4 文件)

**文档**:
- **更新** `docs/plans/2026-05-26-location-map-stage1-presentation-spec.md` — FloorElevation/立面图 → FloorIndicator/指示器
- **新增** `docs/plans/2026-05-26-location-map-stage1-sprint1-plan.md` — 完整 12 task plan (历史文档)

### 验证 (post-deploy)

**Chunk**:
```
dist/assets/RealtimePositioning-*.js 34.50 KB (vs Sprint 0 shell 1.15 KB)
dist/assets/RealtimePositioning-*.css 13.52 KB
```

**用户视觉验证**: §3.1 三栏布局 / §3.2 模式 tab + live / §3.3 智能跟随 / §3.4 跟踪 (markers + 抽屉 + toast 上限) / §3.5 详情抽屉 / §3.6 室外浮卡 (含 sparkline) / §3.9 列表 + chip filter / §3.10 1Hz SSE ✓. **§3.7 cluster (高 zoom 散开) 暂不工作, 待 follow-up**. §3.8 楼层指示器 (需进 indoor 模式验证).

### 部署方式

热改 + dist docker cp (memory `feedback_host_source_vs_container` + `feedback_rebuild_image_reminder`). 等本次 commit 后 `make deploy` 把改动烘进 image 持久化.

### 待办 follow-up

1. **§3.7 cluster 渲染调优**: AMap 2.0 MarkerCluster 在高 zoom 不正确散开个体 markers, 需研究是否要绕开 AMap.MarkerCluster 自实现简单聚合
2. **Indoor markers 像素映射**: `floorWorldToPixel` 依赖 `floor.scale + image_width + image_height`, 若楼层数据缺失会退化为 1m=1px, 需要 audit 是否补 floor meta
3. **Sprint 2** (历史轨迹完整功能 6 子组件 + 旧 Trajectory.vue 删除): 待单独 plan

### 关联

- spec: `docs/plans/2026-05-26-location-map-stage1-presentation-spec.md`
- plan: `docs/plans/2026-05-26-location-map-stage1-sprint1-plan.md` (12 task)
- 上游: 阶段 1 Sprint 0 (commit `4b29624`)
- 教训 memory: `feedback_host_source_vs_container.md` (新, ★★)
- 路线 memory: `project_location_engine_planning.md` (更新 Sprint 1 完成态)


---

## 2026-05-26 — 定位地图 Sprint 1.5: indoor 模式接管 (大屏 IndoorView embed)

### 范围

用户决策路线转向: 不再继续修补 Sprint 1 自实现的 AMap-based indoor 体验 (zoom 范围 / fog pointer-events / floor opacity / floorWorldToPixel / 手动 cluster 等系列踩坑), 改为**完全复用大屏 `/indoor-screen` 的 IndoorView 组件**作为 RealtimePositioning 的 indoor 模式. spec §3.8 楼层指示器 / §3.7 cluster / §3.3 indoor 跟踪等改由 IndoorView 自带能力实现 (CSS 3D 透视 / 业态网格 / 跨层角标 / spider 聚合等).

预案: 后期 Sprint 2 (历史轨迹) 启动时, 从 IndoorView **抽出地图渲染核心** (image + 3D 透视 + markers + cluster 等中央渲染) 作为独立组件, 三处 (大屏 / Sprint 1 RealtimePositioning / Sprint 2 HistoryTrajectory) 共用. 本次 1.5 先用最小代价"整页复制 + 最小适配"路线.

### 改动

**新增** `frontend/src/views/location-map/IndoorViewEmbedded.vue` (2291 行):
- 从 `views/IndoorView.vue` (2288 行) **整文件复制**, 3 处最小适配:
  1. `defineProps`: 加 `projectId / initialAreaId / initialFloorId / focusDeviceId / embedded` 接受外部状态注入, 退化到 route.query 兼容独立模式
  2. `defineEmits`: 加 `exit` 事件
  3. `exit()` 函数: 嵌入模式 (`props.embedded=true`) 时 `emit(exit)` 而非 `router.push(/overview-screen)`
- CSS 根容器 `.indoor-screen` 改 `position:fixed; inset:0; width:100vw; height:100vh` → `position:relative; flex:1; min-height:0`. 原视口定位会被 NETFLEX 主侧栏覆盖, 改为相对父容器后被 RealtimePositioning 完整框住
- import 路径 `../api` / `../stores/clusterSettings` / `../composables/useDeviceClustering` / `../components/DeviceDetailPanel.vue` 全部多 `../` (从 views/ 移到 views/location-map/ 子目录)

**修改** `frontend/src/views/location-map/RealtimePositioning.vue` (+90 / -177):
- template: `mode === outdoor` 渲染原 Sprint 1 全套 (ModeSwitcher / DeviceListPanel / LocationMapBase / OutdoorStatsPanel / DeviceMarkerTooltip / DeviceDetailDrawer); `mode === indoor` 整页交给 `<IndoorViewEmbedded :embedded="true" @exit="onIndoorViewExit" />` 全屏接管
- 删 `import FloorIndicator` (现 indoor 由 IndoorView 自带楼层切换)
- 删 `indoorMarkers` Map / `refreshIndoorMarkers` 函数 (~50 行 — DOM 浮层 indoor marker 渲染)
- 删 `currentBuilding` ref / `currentBuildingFloors` computed / `targetFloorIds` computed / `countDevicesOnFloor` / `countAlarmsOnFloor` 助手 (~35 行 — 都只供 FloorIndicator 用)
- 删 `onSwitchFloor` 函数 (FloorIndicator @switch-floor 不再触发)
- 简化 mode watcher: 仅处理 outdoor 回归时刷 markers, 不再走 smart follow indoor 方向
- 简化 `onIndoorEnter` / `onJumpFloor` / `fitAllTracked`: 只设置 `mode + selectedAreaId + currentFloorId` 让 IndoorViewEmbedded 接管, 不再调 baseRef.value.enterIndoor / switchFloor
- 删 LocationMapBase template 上 `@floor:resize` `@floor:change` 监听 (indoor 已不走 LocationMapBase)
- 删 onUnmounted 里 indoor markers cleanup loop
- 保留 `currentFloorId` ref 仅作 `:initial-floor-id` 传给 IndoorViewEmbedded 的暗示值

### 路线说明

- spec §3.4 multi-target 跟踪 / §3.5 详情抽屉: 仅 outdoor 走 Sprint 1 自实现的 useTrackingStore + DeviceDetailDrawer. indoor 用 IndoorView 自带的 DeviceDetailPanel (右栏抽屉) + 自身选中态. 跨 mode 跟踪态后期再合 (放 Sprint 2 之后的"统一定位态"工作)
- spec §3.7 cluster (自实现版): 仅 outdoor 用, indoor 用 IndoorView 的 useDeviceClustering composable + spider 展开
- spec §3.8 楼层指示器: indoor 用 IndoorView 左栏楼层列表替代 (信息更密度更高 + 业态网格)
- 配色: IndoorView 暗主题在浅色 outdoor 上下文里有沉浸感, 暂不调色, 后期 brainstorm

### 部署

dist hot-patch (docker cp), Sprint 1 + Sprint 1.5 累计未 `make deploy` 烘 image, **下次容器重建会丢**. 等 Sprint 2 plan 落地前一个稳定 checkpoint 时统一 `make deploy`.

### 关联

- 上游: Sprint 1 commit `ce10d17` (主体实现) + `5777b0f` (Round 2 7 个 fix)
- 大屏入口: `/indoor-screen` (沿用 IndoorView 独立模式, 互不影响)
- 后续: Sprint 2 历史轨迹 brainstorm 时启动 IndoorView 抽出件设计


---

## 2026-05-27 — 定位地图阶段 1 Sprint 2A: 历史轨迹 outdoor 完整可用

### 范围

HistoryTrajectory.vue 从 Sprint 0 占位 shell 重写为 spec §4 outdoor 完整业务页. 串联 5 个新子组件 (TrajectoryQueryBar / TrajectoryPlayer / TrajectoryStatsCard + 复用 LocationMapBase / DeviceListPanel) + 3 个 history/ 业务模块 (trajectoryRenderer / trajectoryStats / douglasPeucker) + mock 扩展 (4 device 轨迹模板 + getTrajectoriesBatch).

indoor 段 Sprint 2A 不渲染: TrajectoryPlayer 时间轴标灰条 + marker hide + toast "Sprint 2B 渲染". 楼层切换次数 / 区域停留 Top 统计 留 Sprint 2B.

### 10 个 task (subagent-driven 全程, 零 review 翻车)

1. **T1** mock.js 扩展 — 4 device 轨迹模板 (`outdoor-loop` / `out-in-out` / `indoor-cross-floor` / `long-dwell`) + `getTrajectoriesBatch` + 6 helper (`_generateTemplate` / `_detectStopsInPoints` / `_computeStats` / `_haversine` 等). http.js 同步加 batch endpoint 占位. mock.js 212 → 424 行
2. **T2** `history/douglasPeucker.js` — outdoor Haversine 抽稀 + indoor (x,y) 米抽稀 + 复合分段抽稀 (`simplifyOutdoor` / `simplifyIndoor` / `simplifyTrajectory`)
3. **T3** `history/trajectoryStats.js` — `totalDistance` / `speedStats` / `detectStops` (5min/5m sliding window) / `computeFullStats` 一站式
4. **T4** `history/trajectoryRenderer.js` — `createTrajectoryRenderer(map)` 工厂: AMap.Polyline 分段 (SEG_SIZE=8, 已播实线 / 未播虚线) + AMap.CircleMarker 停留点 + 当前位置 marker (复用 Sprint 1 markerRenderer.createMarkerEl, 颜色环重写为 device.color). indoor 段跳过
5. **T5** `components/TrajectoryQueryBar.vue` — 多目标 ≤3 chip + 时间预设 (1h/6h/24h/7d) + 自定义 datetime + 查询按钮
6. **T6** `components/TrajectoryPlayer.vue` — 底部 dock 播放控件: ▶/❚❚ + 0.5x/1x/2x/4x/8x 速度档 + 时间轴 (含 indoor 灰斜纹条) + 当前时间 + 逐帧 ⋘⋙ + hover tooltip
7. **T7** `components/TrajectoryStatsCard.vue` — 右侧 320px 统计 + 多目标 tabs (色 chip + 名) + 总距离 (km/m 自适应) / 总时长 (HH:MM:SS) / 平均/最大速度 / 停留点数 + 详情列表 (前 5)
8. **T8** `components/DeviceListPanel.vue` 修改 — 加 `clickAction: addToTrack | addToQuery` prop (default addToTrack 保 Sprint 1 行为). history 模式下 checkbox 走 emit(click-device) 而非 tracking store. **已知小 UX**: addToQuery 模式 checkbox 视觉态不反 selectedDeviceIds (Sprint 2B 改 — 改用父 selectedDeviceIds prop)
9. **T9** `HistoryTrajectory.vue` 主整合 — 重写 Sprint 0 shell. 404 行: import 8 个子组件/模块, ghostDevices 合并 (复用 Sprint 1), 共享时间轴 requestAnimationFrame 播放循环, indoor toast 5s 节流, viewport fit outdoor 包围盒, 逐帧基于 statsActiveId 目标
10. **T10** build (vite 1.80s 无 error) + docker cp dist + curl :5003 md5 一致 `ea66818c` + chunk `HistoryTrajectory-CPHNzQ9f.js` 20.47 KB (Sprint 0 shell 1.9 KB → +18 KB 真功能)

### 关键决策实施 (跟 spec §2 + 用户 brainstorming 签字 一致)

- **多目标颜色**: 按目标分色 (蓝 #3b82f6 / 紫 #a855f7 / 橙 #f59e0b) 替代 spec 原"时间渐变色" (颜色已用掉一维度, 时间靠 player 时间轴 + 已播/未播表达)
- **混合布局**: 顶查询条 / 左设备列表 (Sprint 1 复用) / 中地图 / 右统计 + 目标卡片 / 底 Player
- **indoor 段处理**: TrajectoryPlayer 灰斜纹条 + marker hide + toast (而非跳过 / 不渲染整段)
- **数据源**: 先 mock 扩展, 阶段 2 后端接 trajectory API 时无缝切 (http.js 占位已就位)

### 部署

dist hot-patch (跟 Sprint 1.5 同款). 累计 Sprint 2A 未 `make deploy`, **下次容器重建会丢**. Sprint 2B 主体落地后一起烘 image.

### Sprint 2B 待办 (单独 plan)

- 抽 `IndoorMapRenderer.vue` 从 IndoorView 中央渲染 (image + 3D 透视 + markers + cluster + spider, ~800-900 行新件)
- 三处接入: 大屏 IndoorView / Sprint 1 IndoorViewEmbedded / Sprint 2 HistoryTrajectory indoor 段 (全部从 IndoorView 中央改成 IndoorMapRenderer)
- HistoryTrajectory indoor 段渲染 — 在 IndoorMapRenderer 的 overlay slot 上画轨迹 SVG/Canvas
- 跨界 outdoor ↔ indoor 自动 flip (300ms fade + 末点 1-2s 幽灵延续)
- 跨楼层垂直箭头 (FloorIndicator 复活)
- 统计补齐 (floor_switches / area_dwell_top 接到 stats 面板)
- 删旧 `Trajectory.vue`

### 关联

- spec: `docs/plans/2026-05-26-location-map-stage1-sprint2-design.md` (§2 Sprint 2A 详细)
- plan: `docs/plans/2026-05-27-location-map-stage1-sprint2a-outdoor-plan.md` (10 task)
- 上游: Sprint 1 commit `ce10d17` + Round 2 `5777b0f` + Sprint 1.5 `74bb2d0` (image `33d0c510`)

---

## 2026-05-27 — 定位地图阶段 1 Sprint 2B (Plan B 复制路线): 历史轨迹 indoor 段独立渲染

### 背景与路线选择 (Plan A → Plan B)

**Plan A (抽件路线, 翻车)**: 原 spec §3.1 设计 — 抽 `IndoorMapRenderer.vue` 公共件从 IndoorView 中央渲染抽出, 三处复用 (大屏 / Sprint 1 IndoorViewEmbedded / Sprint 2 HistoryTrajectory). 执行中**`floor.image_path` 字段不存在导致三处同时挂** (API 实际字段是 `floor.image_url` 或 floor 平面图 URL 由前端拼), 抽件路径破坏了所有 indoor 入口. 用户决策**放弃 Plan A**.

**Plan B (复制路线, 已交付)**: 不抽件, 改为复制 `IndoorViewEmbedded.vue` → 新文件 `HistoryIndoorView.vue` 作为**第 3 份独立副本**, 在第 3 份上裁剪 + 添加历史轨迹专属渲染. **故障域隔离** (改 history 不影响大屏 / 实时定位).

### 11 task 全交付 (inline 执行, 非 subagent)

1. **T1** 复制 IndoorViewEmbedded.vue → HistoryIndoorView.vue + 顶部身份注释 (90KB 起点)
2. **T2** props/emits 调整 — drop `focusDeviceId` / `embedded`, 加 `trajectoriesMap` (globalThis.Map) / `currentPlaybackTs` (Number); emits 加 `floor:change` / `area:change`
3. **T3** 移除 live device/person markers / cluster / spider / 搜索 / 跨层 popover / DeviceDetailPanel — 13 个 script 大块 + 6 个 template 区块全删. grep 验证 14 个标识符残留 0
4. **T4** 右栏整体替换为"当前帧轨迹目标列表" — `trackedAll` / `_findPointAtTs` / `isOnCurrentFloor` 等 6 个 helper + 5 类 tag (本层/其他楼层/室外/无数据)
5. **T5** 新建 `history/trajectoryInterp.js` — `findAdjacentPoints` / `interpolatePosition` 线性插值 / `splitFloorPointsByPlayback` 已播/未播分段
6. **T6** `.floor-board` 内追加轨迹 SVG 层 + 当前帧 markers 层 (跟随 boardTransform). 双层 polyline (白色描边 + 主色) + 未播虚线 + 停留点圆圈
7. **T7** 楼层切换垂直箭头 (transient 1.5s 红↑/蓝↓)
8. **T8** HistoryTrajectory.vue 接入 — `currentMode` ref + `<transition mode="out-in" name="mode-flip">` 300ms fade + watch(currentTs) → `_evaluateModeFlip(ts)` helper. 删 `_checkIndoorToast` Sprint 2A 占位
9. **T9** trajectoryStats.js 扩展 — `countFloorSwitches` + `computeAreaDwellTop` (Top 5) + computeFullStats 补这两个字段; TrajectoryStatsCard 加显
10. **T10** 删 deprecated `views/Trajectory.vue` (本地 + 服务器); router/index.js 仅更新注释 (path: 'trajectory' redirect 已是 redirect 模式无 import)
11. **T11** scp 7 文件 + host node 太老换 `docker run node:20-slim` build (1.85s vite 缓存命中) + docker cp dist + curl :5003 md5 一致

### 用户验证发现的 5 个 follow-up 修复

**Round 1 - 双击 area 走错路径** (用户截图显示浅色 ImageOverlay + "真实图纸区域 | 1F 退出室内"浮窗 = LocationMapBase 自带 indoor 模式, 而非 HistoryIndoorView):
- **修复**: HistoryTrajectory.vue 监听 `@area:dblclick`, 立即设 `currentMode='indoor'` + `currentIndoorAreaId=area.id`. LocationMapBase 内部 500ms 后的 enterIndoor setTimeout 还没触发就被 v-if unmount

**Round 2 - 播放推进不切但拖动 slider 切** (用户 device 104 + 8x 测试):
- **根因**: Vue 3 `watch(ref)` 默认 `flush='pre'`, 在 RAF 循环 `currentTs.value = next` 高频更新下 watch 不保证每帧触发, 多次更新被合并到 microtask
- **修复**: 提 `_evaluateModeFlip(ts)` helper, RAF tick 内 `currentTs.value = next` 后**同步**调一次 + watch 也调一次 (双保险)

**Round 3 - 字段名契约错位** (盘点 plan 时发现, 用户没直观察觉):
- **根因**: plan/spec 假设 `indoor.x_m` / `indoor.y_m`, mock 实际给 `indoor.x` / `indoor.y` (后缀 _m 没有). trajectoryInterp.js + HistoryIndoorView.vue 全部用了 _m 字段 → SVG `points="NaN,NaN ..."` 不渲染 / marker `left: 'NaN%'` 不显示
- **修复**: 全替换 `x_m` → `x`, `y_m` → `y`. 自测验证 interp x:5 y:0 正确

**Round 4 - 轨迹线视觉不可见** (用户反馈):
- **根因**: `stroke-width="3"` 在 SVG viewBox 单位 (= 楼层原像素), 2000px 大图上只占 0.15%, 缩放后肉眼几乎不可见
- **修复**: `trajectoryStrokeWidth = max(image_width * 0.006, 6)` 自适应 + **双层描边** (白色 1.8× 宽 + 主色) — 任何底色都能看清, 类 Google Maps 路径效果. 未播虚线 + 停留圆圈半径全部按 strokeWidth 比例换算

**Round 5 - 跨楼层图纸不跟随当前帧** (用户 device 103 测试):
- **根因**: HistoryIndoorView 内 `currentFloor` 只在 mount 时根据 `props.initialFloorId` 选定, 后续 props 变化不响应
- **修复**: 加 `watch(() => props.initialFloorId, ...)` + `watch(() => props.initialAreaId, ...)`. 跨 area 时跨 floor 也能 fallback 找到

### 关键决策实施 (跟 plan Self-Review §限制 一致)

- **故障域隔离**: 大屏 / 实时定位 / 历史轨迹 三份独立 indoor view, 改一份不影响其他
- **不动 Sprint 1 + Sprint 1.5**: IndoorView.vue / IndoorViewEmbedded.vue 零修改
- **transition 简化**: spec §4.3 "outdoor 末点保留半透明 1-2s 渐隐"幽灵, Plan B 简化为 Vue `<transition>` 300ms fade out/in (Self-Review 接受, 留 Sprint 2C)
- **暗色主题继承**: HistoryIndoorView 直接复制 IndoorViewEmbedded 暗色样式, 满足 spec §10 决策
- **mock 设计**: device 104 (long-dwell) 故意 ±1m 抖动 (测停留点圆圈), 看明显移动用 device 102 / 103

### 部署

- dist hot-patch (跟 Sprint 1.5 / 2A 同款)
- 服务器 host node 版本过老 (`ERR_UNSUPPORTED_ESM_URL_SCHEME` for `node:` scheme), 改用 `docker run --rm -v $(pwd)/frontend:/app -w /app node:20-slim sh -c 'npm run build'`. 后续 host 升 node 或 dockerized build 固化成 Makefile target 待办
- 累计 Sprint 2A + 2B + 5 hotfix 全部 hot-patch dist, **下次容器重建会丢**. 本次 commit 后 `make deploy` 烘 image

### 文件清单

**新建**:
- `frontend/src/views/location-map/HistoryIndoorView.vue` (~84 KB, 1880+ 行)
- `frontend/src/views/location-map/history/trajectoryInterp.js`

**修改**:
- `frontend/src/views/location-map/HistoryTrajectory.vue` (mode flip + `_evaluateModeFlip` + 5 hotfix)
- `frontend/src/views/location-map/history/trajectoryStats.js` (+ countFloorSwitches + computeAreaDwellTop)
- `frontend/src/views/location-map/components/TrajectoryStatsCard.vue` (+ 楼层切换 + 区域停留 Top 显示)
- `frontend/src/router/index.js` (注释更新, 已是 redirect 模式)

**删除**:
- `frontend/src/views/Trajectory.vue` (Sprint 0 已 redirect, 现真删)

### 阶段 1 spec 列了但 Plan B 简化/未做的细节 (留 Sprint 2C)

- outdoor↔indoor 幽灵延续 1-2s (Plan B 用 transition 300ms fade 替代)
- 跨楼层上一层最后一个点保留半透明 1-2s 幽灵
- 当前层轨迹起点闪烁 (CSS pulse 2 次)
- 当前位置 marker 播放指示动画 (光圈)
- 室内停留点时长 label ("12min")
- Sprint 1 spec §3.4/3.6/3.8 可能漏的: primary follow ⭐ + 群体视图 + 右上浮卡时序 sparkline + 跨楼层闪烁

### 关联

- spec: `docs/plans/2026-05-26-location-map-stage1-sprint2-design.md` (§3 Sprint 2B 范围)
- plan: `docs/plans/2026-05-27-location-map-stage1-sprint2b-plan-b-copy-plan.md` (Plan B, 实际执行的)
- 废 plan: `docs/plans/2026-05-27-location-map-stage1-sprint2b-indoor-extract-plan.md` (Plan A, 翻车, 已贴 deprecated header 保留历史)
- 上游: Sprint 2A `f32d2a2`, Sprint 1.5 `74bb2d0`, Sprint 1 `ce10d17` / `5777b0f`, Sprint 0 `4b29624`

---

## 2026-05-27 — 定位地图阶段 1 Sprint 2C (收尾): 历史轨迹 indoor 视觉打磨 + 阶段 1 ✅ 完整

### 范围

Sprint 2B Plan B 因故障域隔离明确简化掉的 5 项视觉打磨 (A1-A5), 本 sprint 全部补齐. 阶段 1 (业务呈现) ✅ 完整闭环, 准备切阶段 2 后端引擎设计.

### 6 task 全交付 (inline 执行)

1. **T1** HistoryTrajectory.vue 顶部 toolbar 加 "显示停留时长" toggle + dwellLabelVisible ref + 给 HistoryIndoorView 传 `:playing` + `:dwell-label-visible` props
2. **T2** HistoryTrajectory.vue `.mode-flip-leave-active` 0.3s → 1.5s (A5: outdoor↔indoor 切换更柔和的"幽灵渐隐"折中-1 路线, 非 spec 严格"末点保留"); `.mode-flip-enter-active` 保持 0.3s 快速进入
3. **T3** HistoryIndoorView.vue props (`playing` / `dwellLabelVisible`) + `.history-marker.playing .hm-dot { animation: marker-glow infinite }` (A3: 播放时呼吸光圈, 暂停静态)
4. **T4** HistoryIndoorView.vue `ghostToast` ref + setTimeout 1.5s + watch(currentFloor) 切前快照旧楼层最后点 + 左上角 transition fade toast "从 Default1 (x=..., y=...) 切来" (A1)
5. **T5** HistoryIndoorView.vue `_floorStartPulse` ref + SVG `<circle class="trajectory-start-pulse">` + `@keyframes svg-start-pulse` 0.75s × 2 次 (A2: 跨楼层新层起点引导视线 pulse)
6. **T6** HistoryIndoorView.vue `formatDwellShort()` + `stopLabelStyle()` helpers + `.history-markers-layer` 内 HTML 层叠加彩色 stop-label (A4); 6 case 自测 pass (30秒/12min/1h5min/0秒/59秒/1min)

### 用户验证发现的 3 个 hotfix

**HF1 - Vue 3 `<template>` 同时用 v-if + v-for silent bug** (T6 后用户报 stop-label 完全不显示):
- **根因**: Vue 3 编译时 `<template>` 标签上同时用 `v-if` + `v-for`, v-for 优先级高于 v-if 但 template 节点不渲染只透传, v-if 在 template 层级失效, 子节点全部不渲染. Vue 3 风格指南明确反对这种写法
- **修法**: v-if 提到外层 `<template v-if="dwellLabelVisible">`, v-for 在内层 `<div>`

**HF2 - device 选择导致 stop-label 数据空** (用户报 device 102 看不到 label):
- **根因**: device 102 (Mock 对讲机-A-02, `out-in-out` 模板) indoor 段 x:50→150m 横穿整个楼面, 不会被 mock `_detectStopsInPoints` 识别为停留 (要求连续 ≥8 点在 ±3m 内). trajectory.stops = []
- **结论**: 不是 bug 是 mock 数据特性. device 104 (`long-dwell`) ±1m 抖动 48+ 点必然产生 stop, 是验证 stop-label 的对象

**HF3 - rt-marker DOM 复用 Sprint 1 CSS 时 scope trap** (用户报 outdoor marker 只剩 "?" 没外圈):
- **根因**: `.rt-marker*` 全套 CSS (status ring / track ring / icon / placeholder) 之前放在 `RealtimePositioning.vue` 的 `<style>` (non-scoped global) 块. 这是 Vue SFC "全局样式" — 只有该组件 mount 时 Vue/vite 才把 CSS 注入 document.head. 用户 Ctrl+F5 强刷直接进历史轨迹, RealtimePositioning.vue 没 mount → CSS 没注入 → marker DOM (createElement) 拿不到样式, 只剩内部 `<span class="rt-marker__icon-placeholder">?</span>` 一个无样式字符
- **修法**: rt-marker CSS 抽到 `realtime/markerRenderer.css` 独立文件, `realtime/markerRenderer.js` 顶部 `import './markerRenderer.css'`. 任何 import markerRenderer 的模块 (trajectoryRenderer / RealtimePositioning) 都自动注入 CSS, 不再依赖谁先 mount. RealtimePositioning.vue 删除 `<style>` 块避免重复

### 关键决策实施

- **A1+A2 同机触发**: 同一个 `watch(() => currentFloor.value?.id, (id, oldId) => {...})` 内做 3 件事 (箭头 / ghost toast / start pulse), 时间窗一致 (1.5-1.6s) 视觉一组
- **A1 toast 路径选择**: spec 原意"末点保留半透明"在 view flip 架构下无法实现 (旧 view v-if 销毁), 用 toast 卡片表达"从哪来"的信息, 视觉位置不在原坐标但信息更清晰
- **A3 仅 playing pulse**: 区分"静态查看 / 播放中", 暂停时光圈消失, 不喧宾夺主
- **A4 toggle state lift**: 在父 HistoryTrajectory toolbar, prop 注入子, 后续视图也共享
- **A5 折中-1 路线**: 不重做 mode flip 架构 (zoom-in 动画 + 单 view 内变形 跟当前 v-if 切 view 路径冲突), 仅 transition leave-active 拉到 1.5s, 视觉是整体 fade 不是"末点保留" — Self-Review 接受作为工程折中

### 部署

- dist hot-patch + 多轮迭代 (5 轮: 主体 + HF1 + HF3 + V-if/v-for 修 + marker CSS 抽件)
- 服务器 `docker run node:20-slim` build 跟 Sprint 2A/2B 同款 (host node 太老)
- 本次 commit 后 `make deploy` 固化进 image

### 文件清单

**新建**:
- `frontend/src/views/location-map/realtime/markerRenderer.css` (60 行, Sprint 1 的 .rt-marker CSS 抽出 + HF3 修)
- `docs/plans/2026-05-27-location-map-stage1-sprint2c-polish-spec.md` (Sprint 2C 设计 spec, 4 个决策签字)
- `docs/plans/2026-05-27-location-map-stage1-sprint2c-polish-plan.md` (8 task 实施 plan)

**修改**:
- `frontend/src/views/location-map/HistoryTrajectory.vue` (T1 + T2: toolbar / props 传递 / mode-flip 1.5s)
- `frontend/src/views/location-map/HistoryIndoorView.vue` (T3-T6: 2 新 props / 2 transient ref / 2 helpers / 1 SVG circle / 1 HTML label 层 + HF1 修)
- `frontend/src/views/location-map/realtime/markerRenderer.js` (HF3 顶部 import css)
- `frontend/src/views/location-map/RealtimePositioning.vue` (HF3 删 `<style>` 块, 注释说明)

### 阶段 1 ✅ 完整闭环

| Sprint | 内容 | commit |
|---|---|---|
| **Sprint 0** | 父子路由 + 2 二级 shell + LocationMapBase 抽取 + RBAC | `4b29624` |
| **Sprint 1** | 实时定位 14 子组件 + Pinia tracking + Mock SSE | `ce10d17` + `5777b0f` |
| **Sprint 1.5** | indoor 路线转向: 用大屏 IndoorView embed, 弃 Sprint 1 AMap-based indoor | `74bb2d0` |
| **Sprint 2A** | 历史轨迹 outdoor 完整可用 (10 task) | `f32d2a2` |
| **Sprint 2B Plan B** | 历史轨迹 indoor (复制路线, IndoorViewEmbedded 第 3 份独立副本) + 5 hotfix | `5738b09` |
| **Sprint 2C** | 5 项视觉打磨 (A1-A5) + 3 hotfix + 阶段 1 收尾 | (本次) |

阶段 1 (业务呈现) 完成. 准备进阶段 2 (后端引擎设计: 数据模型 / ingest / 推流 / Mock 推流器 / 算法落地).

### 关联

- spec: `docs/plans/2026-05-27-location-map-stage1-sprint2c-polish-spec.md`
- plan: `docs/plans/2026-05-27-location-map-stage1-sprint2c-polish-plan.md`
- 上游 commits: Sprint 2B `5738b09` / Sprint 2A `f32d2a2` / Sprint 1.5 `74bb2d0` / Sprint 1 `ce10d17`+`5777b0f` / Sprint 0 `4b29624`
- 阶段 2 决策点: memory `project_location_engine_planning` § "阶段 2: 后端引擎设计"
