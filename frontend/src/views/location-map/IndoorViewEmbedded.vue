<!--
  Sprint 5 T1 (2026-05-12): 室内楼层模式 - 三栏布局骨架.
  路径: /indoor-screen?project_id=X[&area_id=Y][&floor_id=Z]

  T1 范围:
    - 三栏骨架 (顶部 60px + 左 20% / 中 60% / 右 20%)
    - 1920×1080 设计基准 transform: scale 自适应 (复用 OverviewScreen 同款)
    - 退出按钮 → 返回 /overview-screen
    - 默认进入第一个有楼层的区域 + 第一个 is_basis 楼层

  后续 T2-T7: 区域树/楼层选择/平面图/设备点位/搜索/跨层角标/告警脉冲.
-->
<template>
  <!-- P1_LAYOUT_REFLOW: 全屏布局 + 室外地图背景 -->
  <div class="indoor-screen" :class="{ 'indoor-floating': floatingLayout }">
    <img v-if="bgMapUrl" :src="bgMapUrl" class="bg-map" alt="" />
    <div class="bg-overlay"></div>

    <div class="indoor-body">
      <!-- 左栏: 搜索/退出 + 区域树 + 楼层列表 -->
      <aside class="indoor-left">
        <!-- P1_FIX_LEFT_HEADER: 搜索 + 退出 (無面包屑) -->
        <div class="left-header">
          <!-- P1_SEARCH_REBUILD: 退出在左 -->
          <button class="lh-exit" @click="exit" title="返回大屏 (ESC)">
            <LogOut :size="14" />
          </button>
          <div class="indoor-search" :class="{ active: searchOpen }">
            <Search :size="14" class="search-icon" />
            <input type="text" v-model="searchKw"
                   @input="onSearchInput"
                   @focus="searchOpen = true"
                   @keydown.esc="closeSearchPanel"
                   placeholder="搜索设备..." />
            <button v-if="searchKw" class="search-clear" @click="clearSearch" title="清空">
              <X :size="12" />
            </button>
            <div class="search-dropdown" v-if="searchOpen && searchKw">
              <div v-if="searching" class="search-empty">搜索中…</div>
              <template v-else-if="searchResults.length">
                <div v-for="r in searchResults" :key="r.id"
                     class="search-item"
                     @mousedown.prevent
                     @click="jumpToDevice(r)">
                  <div class="search-item-cap" :style="{ '--mk-color': statusColor(r) }"></div>
                  <div class="search-item-main">
                    <div class="search-item-name">{{ r.name || '未命名' }}</div>
                    <div class="search-item-meta">{{ r.floor_name || '未分楼' }}<span v-if="r.location_desc"> · {{ r.location_desc }}</span></div>
                  </div>
                  <div class="search-item-tag">{{ r.device_category || r.device_type || '设备' }}</div>
                </div>
              </template>
              <div v-else class="search-empty">无匹配结果</div>
            </div>
          </div>
        </div>
        <div class="left-section" :class="{ collapsed: !sectionOpen.areas }">
          <div class="left-title" @click="toggleSection('areas')">
            <span>区域</span>
            <ChevronDown :size="14" class="sec-toggle" :class="{ rotated: !sectionOpen.areas }" />
          </div>
          <div class="area-tree placeholder" v-show="sectionOpen.areas">
            <div v-for="a in areas" :key="a.id"
                 class="area-item" :class="{ active: currentArea?.id === a.id }"
                 @click="selectArea(a)">
              {{ a.name }}
              <span class="area-meta" v-if="a.floors?.length">{{ a.floors.length }} 层</span>
            </div>
            <div v-if="!areas.length" class="placeholder-hint">暂无区域</div>
          </div>
        </div>
        <!-- T3_USETYPE_GRID: 业态缩略图 chip 网格 -->
        <div class="left-section" :class="{ collapsed: !sectionOpen.useType }" v-if="useTypeChips.length">
          <div class="left-title" @click="toggleSection('useType')">
            <span>业态</span>
            <ChevronDown :size="14" class="sec-toggle" :class="{ rotated: !sectionOpen.useType }" />
          </div>
          <div class="use-type-grid" v-show="sectionOpen.useType">
            <div v-for="ut in useTypeChips" :key="ut.key"
                 class="use-chip"
                 :class="{ active: activeUseType === ut.key }"
                 :style="{ '--ut-color': ut.color }"
                 @click="toggleUseType(ut.key)"
                 @mouseenter="hoverUseType = ut.key"
                 @mouseleave="hoverUseType = null">
              <div class="use-chip-bar"></div>
              <div class="use-chip-info">
                <div class="use-chip-name">{{ ut.name }}</div>
                <div class="use-chip-num">{{ ut.count }} 层</div>
              </div>
            </div>
          </div>
        </div>
        <div class="left-section floors-section" :class="{ collapsed: !sectionOpen.floors }">
          <div class="left-title" @click="toggleSection('floors')">
            <span>楼层</span>
            <ChevronDown :size="14" class="sec-toggle" :class="{ rotated: !sectionOpen.floors }" />
          </div>
          <div class="floor-list" v-show="sectionOpen.floors">
            <!-- P2_FLOOR_GRID_ALIGN: 5 列 grid (楼层号/基准/业态/设备/人员) -->
            <div v-for="f in floors" :key="f.id"
                 class="floor-item"
                 :class="{ active: currentFloor?.id === f.id, 'ut-highlight': isFloorHighlighted(f) }"
                 @click="selectFloor(f)">
              <span class="fl-num">{{ f.floor_num != null ? f.floor_num + 'F' : f.name }}</span>
              <span v-if="f.is_basis" class="fl-cell fl-basis" title="基准层">基准</span>
              <span v-else class="fl-cell fl-ghost"></span>
              <span v-if="f.use_type" class="fl-cell fl-ut"
                    :style="{ '--ut-color': useTypeColor(f.use_type) }"
                    :title="f.use_type">{{ useTypeShort(f.use_type) }}</span>
              <span v-else class="fl-cell fl-ghost"></span>
              <span class="fl-cell fl-stat fl-dev"
                    :title="`${getCount(f, 'device_count')} 台设备`">
                <Cpu :size="10" /><span>{{ getCount(f, 'device_count') }}</span>
              </span>
              <span class="fl-cell fl-stat fl-person"
                    :title="`${getCount(f, 'person_count')} 人员`">
                <Users :size="10" /><span>{{ getCount(f, 'person_count') }}</span>
              </span>
            </div>
            <div v-if="!floors.length" class="placeholder-hint">该区域无楼层</div>
          </div>
        </div>

      </aside>

      <!-- T4_FLOORPLAN_3D: 楼层平面图 + CSS 3D 透视 -->
      <!-- P3_WHEEL_AXIS_FIX: 事件挂稳定父 -->
      <main class="indoor-center" ref="centerEl"
            :class="{ 'has-marker-hover': !!hoverTip }"
            @mousedown="onMouseDown"
            @mousemove="onFloorHover"
            @mouseleave="hideTip"
            @click="onFloorClick"
            @contextmenu.prevent>
        <div v-if="loading" class="center-state">加载中…</div>
        <div v-else-if="!currentFloor" class="center-state">
          <Building2 :size="64" class="state-icon" />
          <p>请从左侧选择区域和楼层</p>
        </div>
        <div v-else-if="!floorHasImage" class="center-state">
          <ImageOff :size="56" class="state-icon" />
          <p>该楼层未上传图纸</p>
          <p class="state-sub">floor_id: {{ currentFloor.id }} · 去 我的项目 → 楼层配置 上传</p>
        </div>
        <div v-else class="center-floor">
          <div class="floor-stage">
            <!-- P3D_MARKER_PIN: orbit 绕视口中心旋转, board 平移缩放 -->
            <div class="floor-orbit"
                 :class="{ interacting: isInteracting }"
                 :style="{ transform: orbitTransform }">
            <div class="floor-board"
                 :class="{ interacting: isInteracting }"
                 :style="{ transform: boardTransform }">
              <!-- P3B_CROP_CLIP_PATH: 图纸裁切 -->
              <img :src="floorImgUrl" class="floor-img"
                   :style="cropPath ? { clipPath: cropPath, WebkitClipPath: cropPath } : null"
                   @load="onFloorImgLoad" @error="onFloorImgError" />
              <!-- 2026-06-03: 定位误差圈 (accuracy_m 米半径, 贴地随缩放+3D倾斜, 在 marker 之下) -->
              <svg v-if="currentFloor && canRenderMarkers" class="acc-overlay" preserveAspectRatio="none"
                   :viewBox="`0 0 ${currentFloor.image_width || 1} ${currentFloor.image_height || 1}`">
                <defs>
                  <radialGradient id="indoorAccGrad" cx="50%" cy="50%" r="50%">
                    <stop offset="0%" stop-color="#06b6d4" stop-opacity="0.30" />
                    <stop offset="55%" stop-color="#06b6d4" stop-opacity="0.13" />
                    <stop offset="100%" stop-color="#06b6d4" stop-opacity="0" />
                  </radialGradient>
                </defs>
                <circle v-for="ac in personAccCircles" :key="`acc-${ac.id}`"
                        :cx="ac.cx" :cy="ac.cy" :r="ac.r" fill="url(#indoorAccGrad)" />
              </svg>
              <div class="markers-layer" v-if="canRenderMarkers"
                   :style="{ '--inv-zoom': markerInvScale }">
                <!-- 2026-06-01: 标识物图层 (建筑标识物, 图标居中锚定 + billboard, 纯展示不拦交互) -->
                <div v-for="lm in shownLandmarks" :key="`lm${lm.id}`"
                     class="lm-marker"
                     :style="landmarkStyle(lm)">
                  <div class="lm-inner" :style="landmarkBillboard" :data-htip="'lm:' + lm.id">
                    <IconAssetThumb v-if="lm.icon_asset" :asset="lm.icon_asset" :size="30" />
                    <span v-else class="lm-fallback">◆</span>
                    <span v-if="lm.name" class="lm-label">{{ lm.name }}</span>
                  </div>
                </div>
                <!-- 5.13: 聚合开启后 v-for 数据源 floorDevices → devSingles (clusters 单独渲染) -->
                <div v-for="d in shownDevSingles" :key="d.id"
                     class="dev-marker"
                     :class="[`mk-${devKind(d)}`, { highlighted: d.id === highlightedDeviceId }]"
                     :style="markerStyle(d)"
                     :data-device-id="d.id"
                     @pointerdown.stop
                     @mousedown.stop
                     @mouseup.stop
                     @click.stop="onMarkerClick(d)">
                  <!-- 整根针 (线+帽) 用 stem 一起 billboard 立起, 不再各自处理 -->
                  <div class="dev-pin-stem" :style="capBillboard">
                    <div class="dev-pin-line"></div>
                    <div class="dev-pin-cap" :data-htip="'dev:' + d.id">
                      <span class="dev-pin-label">{{ devShort(d) }}</span>
                    </div>
                    <!-- S6.B 跨层关联角标 — 2026-06-01 移进 stem 跟随大头针一起 billboard 立起;
                         data-cfbadge 供 3D 委托点击 (原生命中在 3D 不可靠) -->
                    <button v-if="crossFloorMap[d.id]"
                            type="button"
                            class="cf-badge"
                            :data-cfbadge="d.id"
                            :title="`${crossFloorMap[d.id].cross_count} 个跨层关联设备 · 点击查看`"
                            @pointerdown.stop
                            @pointerup.stop
                            @mousedown.stop
                            @mouseup.stop
                            @click.stop.prevent="openCrossPopover(d)">↕{{ crossFloorMap[d.id].cross_count }}</button>
                  </div>
                  <div class="dev-pin-glow"></div>
                </div>
                <!-- P4B_PERSON_MARKER: 人员 marker (amber) — 同样换为 personSingles
                     2026-06-02: 占用信标的人员显示头像 + 姓名 (头像走 p.avatar, 缺省回退首字 glyph) -->
                <div v-for="p in shownPersonSingles" :key="`p${p.id}`"
                     class="dev-marker mk-person"
                     :class="{ highlighted: p.id === highlightedPersonnelId, 'is-stale': p.is_stale, 'is-tracking-focus': isPersonFocused(p) }"
                     :style="personMarkerStyle(p)"
                     :data-device-id="p.bound_device_id || ''">
                  <div class="dev-pin-stem" :style="capBillboard">
                    <div class="dev-pin-line"></div>
                    <div class="dev-pin-cap dev-pin-cap-person" :data-htip="'person:' + p.id">
                      <img v-if="p.avatar" :src="p.avatar" class="person-avatar" alt=""
                           @error="$event.target.style.display='none'" />
                      <span v-else class="dev-pin-label">{{ personShort(p) }}</span>
                    </div>
                    <span class="person-name-label" :data-htip="'person:' + p.id">{{ p.name || '未命名' }}</span>
                  </div>
                  <div class="dev-pin-glow"></div>
                </div>
                <!-- 5.13: 设备聚合 bubble -->
                <div v-for="c in shownDevClusters" :key="`dc-${c.id}`"
                     class="cluster-bubble cluster-dev"
                     :class="{
                       'cluster-expanded': expandedCluster && expandedCluster.id === c.id,
                       'cluster-pulse': pulsedClusterId === c.id,
                     }"
                     :style="posStyle(c.cx, c.cy)"
                     :title="`聚合 ${c.count} 个设备 — 点击展开`"
                     @click.stop="onClusterClick(c, 'dev', $event)"
                     @pointerdown.stop @mousedown.stop @mouseup.stop>
                  <div class="cluster-inner" :style="clusterBillboard">{{ c.count }}</div>
                </div>
                <!-- 5.13: 人员聚合 bubble (amber 区分) -->
                <div v-for="c in shownPersonClusters" :key="`pc-${c.id}`"
                     class="cluster-bubble cluster-person"
                     :class="{
                       'cluster-expanded': expandedCluster && expandedCluster.id === c.id,
                       'cluster-pulse': pulsedClusterId === c.id,
                       'has-tracking-focus': clusterHasFocus(c),
                     }"
                     :style="posStyle(c.cx, c.cy)"
                     :title="`聚合 ${c.count} 个人员 — 悬停看名单 · 点击展开`"
                     @click.stop="onClusterClick(c, 'person', $event)"
                     @pointerdown.stop @mousedown.stop @mouseup.stop>
                  <!-- 2026-06-02: data-htip 接入 hover-tip 系统 → 悬停列出 N 人姓名 -->
                  <div class="cluster-inner" :style="clusterBillboard" :data-htip="'pcluster:' + c.id">{{ c.count }}</div>
                </div>
                <!-- 5.13: 蜘蛛式展开 — halo 底色 + 引线 + 圆形成员 (视觉中心 = 锚点 = 线终点) -->
                <template v-if="expandedCluster">
                  <svg class="spider-lines-indoor" v-if="currentFloor" preserveAspectRatio="none"
                       :viewBox="`0 0 ${currentFloor.image_width||1} ${currentFloor.image_height||1}`">
                    <!-- halo 底色: 整体可识别 -->
                    <circle :cx="(expandedCluster.cx) * (currentFloor.scale||1)"
                            :cy="(expandedCluster.cy) * (currentFloor.scale||1)"
                            :r="spiderHaloR"
                            :fill="expandedCluster._kind === 'person' ? 'rgba(245,158,11,0.18)' : 'rgba(6,182,212,0.18)'"
                            :stroke="expandedCluster._kind === 'person' ? 'rgba(245,158,11,0.6)' : 'rgba(6,182,212,0.6)'"
                            stroke-width="2"
                            stroke-dasharray="6 4" />
                    <!-- 引线: cluster 中心 → 各成员中心 (锚点) -->
                    <line v-for="(m, mi) in spiderfyMembers" :key="`sl-${mi}`"
                          :x1="(expandedCluster.cx) * (currentFloor.scale||1)"
                          :y1="(expandedCluster.cy) * (currentFloor.scale||1)"
                          :x2="(expandedCluster.cx + m.dx) * (currentFloor.scale||1)"
                          :y2="(expandedCluster.cy + m.dy) * (currentFloor.scale||1)"
                          :stroke="expandedCluster._kind === 'person' ? 'rgba(245,158,11,0.85)' : 'rgba(6,182,212,0.85)'"
                          stroke-width="2" />
                  </svg>
                  <!-- 成员: 圆形 badge, 居中在 (cx+dx, cy+dy) 锚点, 视觉中心 = 引线终点
                       2026-06-02: 人员成员显示头像(缺省回退首字) + 姓名标签, 且 data-htip 接 hover 弹人员详情 -->
                  <div v-for="(m, mi) in spiderfyMembers" :key="`sm-${mi}`"
                       class="spider-member"
                       :class="[
                         m.kind === 'person' ? 'spider-person' : `spider-dev mk-${devKind(m.item)}`,
                         { 'is-tracking-focus': m.kind === 'person' && isPersonFocused(m.item) },
                       ]"
                       :style="posStyle(expandedCluster.cx + m.dx, expandedCluster.cy + m.dy)"
                       :title="m.item.name || m.item.device_type || ''"
                       @click.stop="onSpiderMemberClick(m)"
                       @pointerdown.stop @mousedown.stop @mouseup.stop>
                    <div class="spider-inner" :style="clusterBillboard"
                         :data-htip="m.kind === 'person' ? ('person:' + m.item.id) : null">
                      <template v-if="m.kind === 'person'">
                        <img v-if="m.item.avatar" :src="m.item.avatar" class="spider-person-avatar" alt=""
                             @error="$event.target.style.display='none'" />
                        <span v-else class="spider-person-glyph">{{ personShort(m.item) }}</span>
                      </template>
                      <template v-else>{{ devShort(m.item) }}</template>
                    </div>
                    <!-- 人员成员姓名标签 (圆下方小标) -->
                    <span v-if="m.kind === 'person'" class="spider-person-name"
                          :data-htip="'person:' + m.item.id">{{ m.item.name || '未命名' }}</span>
                    <!-- 5.13: spider 设备成员也带 ↕N 跨层关联徽标, 跟普通 marker 行为一致 -->
                    <button v-if="m.kind === 'dev' && crossFloorMap[m.item.id]"
                            type="button"
                            class="cf-badge cf-badge-spider"
                            :title="`${crossFloorMap[m.item.id].cross_count} 个跨层关联设备 · 点击查看`"
                            @pointerdown.stop
                            @pointerup.stop
                            @mousedown.stop
                            @mouseup.stop
                            @click.stop.prevent="openCrossPopover(m.item)">↕{{ crossFloorMap[m.item.id].cross_count }}</button>
                  </div>
                </template>
              </div>
            </div>
            </div>
          </div>
          <!-- S6.A 楼栋迷你视图 (plan §8.3) — 中央左下角浮起, 整栋楼缩略
               阈值 ≥6 层启用; 超高层 (>30) 拉满中央高度, 普通建筑紧凑显示
               @mousedown.stop 同样阻止 pan 拖拽吸走 click -->
          <!-- 历史轨迹/大屏 (非 floating): 保留旧楼栋迷你视图 (≥6 层) -->
          <div v-if="!floatingLayout && floors.length >= 6" class="building-mini-floating"
               @mousedown.stop @mouseup.stop>
            <div class="bm-head">
              <div class="bm-head-title">楼栋视图</div>
              <div class="bm-head-bottom">
                <span class="bm-head-count">{{ floors.length }} 层</span>
                <button class="bm-head-toggle" @click="sectionOpen.building = !sectionOpen.building"
                        :title="sectionOpen.building ? '收起' : '展开'">
                  <ChevronDown :size="14" :class="{ rotated: !sectionOpen.building }" />
                </button>
              </div>
            </div>
            <div class="bm-stack" v-show="sectionOpen.building"
                 :title="`整栋楼缩略 (${floors.length} 层) · 点击任一层跳转`">
              <div v-for="f in buildingMiniFloors" :key="`bm-${f.id}`"
                   class="bm-floor"
                   :class="[`bm-status-${f._status}`, { active: currentFloor?.id === f.id }]"
                   :style="{ flex: bmFloorFlex, backgroundColor: f._useTypeColor }"
                   :title="`${f._label} · ${f._useTypeLabel} · ${f._statusText}`"
                   @click.stop="selectFloor(f)">
                <span class="bm-floor-num" v-if="bmShowLabel">{{ f._label }}</span>
              </div>
            </div>
          </div>

          <!-- 2026-06-01 v2 楼栋视图: 业态段竖向堆叠 (横向条+文字+告警), hover 段平滑弹出该业态楼层 -->
          <div v-if="floatingLayout && buildingSegments.length >= 1"
               class="bv2" ref="bvFloatingEl"
               :style="{ left: bvLeft }"
               @mouseleave="onBvLeave"
               @mousedown.stop @mouseup.stop>
            <!-- 业态段条 (随业态数增高, 不撑满) -->
            <div class="bv2-rail">
              <div v-for="(seg, idx) in buildingSegments" :key="`bv2s-${idx}`"
                   class="bv2-seg"
                   :class="{ active: hoveredSeg && hoveredSeg.idx === idx }"
                   :style="{ '--seg-color': seg.color }"
                   @mouseenter="onSegHover(seg, idx)">
                <span class="bv2-seg-name">{{ seg.useType }}</span>
                <span class="bv2-seg-range">{{ seg.range }}</span>
                <span class="bv2-seg-alarm-slot">
                  <span v-if="seg.hasAlarm" class="bv2-seg-alarm" title="该业态段有告警"></span>
                </span>
              </div>
            </div>
            <!-- 楼层弹层 (单个, 底部锚定; 左边框取业态色做关联; 段间只换内容不消失) -->
            <div class="bv2-popup" v-show="hoveredSeg"
                 @mouseenter="onPopupEnter" @mouseleave="onPopupLeave"
                 :style="{ '--seg-color': hoveredSeg ? hoveredSeg.color : '#64748b' }">
              <div class="bv2-popup-head">
                <span class="bv2-popup-dot"></span>{{ hoveredSeg ? hoveredSeg.useType : '' }}
                <span class="bv2-popup-range">{{ hoveredSeg ? hoveredSeg.range : '' }}</span>
              </div>
              <div class="bv2-popup-list">
                <div v-for="f in (hoveredSeg ? hoveredSeg.floors : [])" :key="`bv2pf-${f.id}`"
                     class="bv2-pf"
                     :class="{ active: currentFloor?.id === f.id, alarm: f._status === 'alarm' }"
                     @click.stop="onFloorPick(f)">
                  <span class="bv2-pf-num">{{ f._label }}</span>
                  <span class="bv2-pf-dot" :class="`st-${f._status}`"></span>
                  <span class="bv2-pf-counts">
                    <span v-if="f._deviceCount" class="cnt">{{ f._deviceCount }}台</span>
                    <span v-if="f._personCount" class="cnt cnt-person">{{ f._personCount }}人</span>
                    <span v-if="f._alarmCount" class="cnt cnt-alarm">{{ f._alarmCount }}告警</span>
                  </span>
                </div>
              </div>
            </div>
          </div>

          <!-- S6.B 跨层关联 popover (plan §8.5)
               @mousedown.stop: 同样防止冒泡触发 pan (避免在 popover 内点击启动 pan) -->
          <transition name="cf-pop">
            <div v-if="crossPopoverData" class="cf-popover"
                 @click.stop @mousedown.stop @mouseup.stop>
              <div class="cf-pop-head">
                <span class="cf-pop-title">{{ crossPopoverDeviceName }} · 跨层关联</span>
                <span class="cf-pop-count">{{ crossPopoverData.cross_count }}</span>
                <button class="cf-pop-close" @click="closeCrossPopover" title="关闭">×</button>
              </div>
              <div class="cf-pop-list">
                <div v-for="r in crossPopoverData.related"
                     :key="`${r.relation}-${r.device_id}`"
                     class="cf-pop-item"
                     :class="`cf-dir-${r.direction}`"
                     @click="jumpToCrossFloor(r)"
                     :title="`跳转到 ${r.floor_label}`">
                  <span class="cf-pop-arrow">{{ r.direction === 'up' ? '↑' : r.direction === 'down' ? '↓' : '·' }}</span>
                  <span class="cf-pop-name">{{ r.device_name }}</span>
                  <span class="cf-pop-floor">{{ r.floor_label }}</span>
                  <span class="cf-pop-rel" :class="`rel-${r.relation}`">{{ r.relation === 'parent' ? '父' : '子' }}</span>
                </div>
              </div>
            </div>
          </transition>

          <!-- popover 打开时的全屏 click-away 兜底 -->
          <div v-if="crossPopoverData" class="cf-overlay" @click="closeCrossPopover"></div>

          <div class="floor-meta" :class="{ 'meta-faded': searchOpen && searchKw }">
            <span class="floor-meta-name">{{ currentFloor.name || ('F' + currentFloor.floor_num) }}</span>
            <span class="floor-meta-sep">·</span>
            <span class="floor-meta-info">{{ currentFloor.image_width || '?' }} × {{ currentFloor.image_height || '?' }}</span>
            <span class="floor-meta-sep" v-if="currentFloor.use_type">·</span>
            <span class="floor-meta-ut" v-if="currentFloor.use_type"
                  :style="{ '--ut-color': useTypeColor(currentFloor.use_type) }">{{ currentFloor.use_type }}</span>
          </div>
          <div class="floor-controls">
            <button @click="setMode('flat')" :class="{ active: mapMode === 'flat' }" title="平面视角">
              <Square :size="13" /><span>平面</span>
            </button>
            <button @click="setMode('perspective')" :class="{ active: mapMode === 'perspective' }" title="透视 (中键拖动旋转+倾角)">
              <Box :size="13" /><span>透视</span>
            </button>
            <div class="ctrl-divider"></div>
            <button class="ctrl-icon-btn" @click="resetView" title="复位视图">
              <RotateCcw :size="13" />
            </button>
            <div class="ctrl-zoom">{{ Math.round(zoom * 100) }}%</div>
          </div>
        </div>
      </main>

      <!-- 2026-06-01: floating 模式右侧面板默认隐藏, 收起态显示一个展开球 (跟人员列表一致) -->
      <button v-if="floatingLayout && !rightPanelOpen && !selectedDeviceId"
              class="bv-right-fab" @click="rightPanelOpen = true" title="展开楼层人员设备详情" type="button">
        <ClipboardList :size="20" />
      </button>

      <!-- 右栏: 面包屑+退出 + 搜索 + 信息面板 -->
      <!-- 5.13 详情态右栏加宽 (with-detail), 给堆叠时序图留出可读宽度 -->
      <aside class="indoor-right" :class="{ 'with-detail': !!selectedDeviceId }"
             v-show="!floatingLayout || rightPanelOpen || selectedDeviceId">
        <!-- 2026-06-01: floating 模式收起按钮 (右上角) -->
        <button v-if="floatingLayout" class="bv-right-collapse"
                @click="rightPanelOpen = false; selectedDeviceId && closeDetail()" title="收起" type="button">
          <ChevronRight :size="16" />
        </button>
        <!-- S7.C 室内集成: 选中设备时切换到详情面板 -->
        <template v-if="selectedDeviceId">
          <div class="ddp-back-bar">
            <button class="ddp-back-btn" @click="closeDetail" title="返回列表">
              <ChevronLeft :size="14" /> 返回列表
            </button>
          </div>
          <DeviceDetailPanel
            class="ddp-in-right"
            :device-id="selectedDeviceId"
            :device="selectedDeviceData"
            :compact="true"
            :can-close="false"
            :stacked-history="true"
          />
        </template>
        <template v-else>
        <!-- P4_RIGHT_TABS: 人员/设备 Tabs -->
        <div class="right-tabs">
          <button class="right-tab" :class="{ active: rightTab === 'person' }"
                  @click="rightTab = 'person'">
            <Users :size="13" /><span>人员</span>
            <span class="tab-count">{{ floorPersons.length }}</span>
          </button>
          <button class="right-tab" :class="{ active: rightTab === 'device' }"
                  @click="rightTab = 'device'">
            <Cpu :size="13" /><span>设备</span>
            <span class="tab-count">{{ floorDevices.length }}</span>
          </button>
        </div>
        <div class="right-list-wrap">
          <table class="right-table" v-if="rightTab === 'person'">
            <thead>
              <tr><th>#</th><th>名称</th><th>组别</th><th>对讲机</th></tr>
            </thead>
            <tbody>
              <tr v-for="(p, i) in floorPersons" :key="p.id"
                  :class="{ active: highlightedPersonnelId === p.id }"
                  @click="jumpToPerson(p)">
                <td>{{ i + 1 }}</td>
                <td>{{ p.name || '未命名' }}</td>
                <td>{{ p.department_name || '—' }}</td>
                <td>{{ personDeviceCode(p) || '—' }}</td>
              </tr>
              <tr v-if="!floorPersons.length">
                <td colspan="4" class="empty-row">该楼层暂无人员</td>
              </tr>
            </tbody>
          </table>
          <table class="right-table" v-else>
            <thead>
              <tr><th>#</th><th>名称</th><th>类型</th><th>状态</th></tr>
            </thead>
            <tbody>
              <tr v-for="(d, i) in floorDevices" :key="d.id"
                  :class="[`row-${devKind(d)}`, { active: highlightedDeviceId === d.id }]"
                  @click="jumpToDeviceFromList(d)">
                <td>{{ i + 1 }}</td>
                <td>{{ d.name || '未命名' }}</td>
                <td>{{ d.product_type || d.device_category || d.product_name || '—' }}</td>
                <td>
                  <span class="status-dot" :style="{ '--mk-color': statusColor(d) }"></span>
                  {{ devKindLabel(devKind(d)) }}
                </td>
              </tr>
              <tr v-if="!floorDevices.length">
                <td colspan="4" class="empty-row">该楼层暂无设备</td>
              </tr>
            </tbody>
          </table>
        </div>
        </template>
      </aside>

      <!-- 2026-06-01: 复位/图层 工具栏卡片 (复用室外 MapToolbar) — 仅浮窗(实时定位)室内.
           复位 → resetView; 图层 → LayerPopover(设备/人员/聚合); 全屏隐藏. -->
      <template v-if="floatingLayout">
        <MapToolbar
          class="lmg-z-toolbar"
          :style="toolbarStyle"
          :zoom-level="null"
          :show-follow="false"
          :show-fullscreen="false"
          :vertical="true"
          @reset-view="resetView"
          @open-layers="onOpenLayers"
        />
        <LayerPopover
          v-if="layerPopoverOpen"
          v-model="indoorLayers"
          :layers="INDOOR_LAYERS"
          :anchor-rect="layerAnchorRect"
          @close="layerPopoverOpen = false"
        />
      </template>
    </div>

    <!-- 2026-06-01: 悬浮信息气泡 (跟随光标; Teleport 到 body 避免祖先 transform 影响 fixed 定位) -->
    <Teleport to="body">
      <div v-if="hoverTip" class="indoor-hover-tip" :class="`iht-${hoverTip.kind}`"
           :style="{ left: hoverTip.x + 'px', top: hoverTip.y + 'px' }">
        <div class="iht-title">
          <span class="iht-dot" :class="`st-${hoverTip.status}`"></span>{{ hoverTip.title }}
        </div>
        <div v-for="(ln, i) in hoverTip.lines" :key="i" class="iht-line">{{ ln }}</div>
      </div>
    </Teleport>
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, onUnmounted, watch, watchEffect, nextTick, defineAsyncComponent } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { Building2, LogOut, Square, Box, ImageOff, Search, X, ChevronDown, ChevronLeft, ChevronRight, Cpu, Users, ClipboardList, RotateCcw } from 'lucide-vue-next'
// 2026-06-01: 室内复用室外的复位/图层工具栏卡片
import MapToolbar from './components/MapToolbar.vue'
import LayerPopover from './components/LayerPopover.vue'
// 2026-06-01: 标识物图层 — 楼层建筑标识物 (FloorCalibrationView 里摆放), 图标走 IconAssetThumb
import IconAssetThumb from '../../components/IconAssetThumb.vue'
// S8 perf: DeviceDetailPanel 只在选中第一台 marker 时才下载 (跟 TopologyView 共享同一份 chunk)
//   加 errorComponent + loadingComponent fallback: 多次部署清 assets 后, 旧 tab 引用的旧 chunk hash 会 404,
//   原来 defineAsyncComponent 默认对失败渲染为空 → 用户看到空白. 给出明确提示让用户刷新.
const DeviceDetailPanel = defineAsyncComponent({
  loader: () => import('../../components/DeviceDetailPanel.vue'),
  loadingComponent: {
    template: '<div style="padding:20px;color:#94a3b8;font-size:12px">加载详情面板…</div>',
  },
  errorComponent: {
    template: '<div style="padding:20px;color:#fbbf24;font-size:12px;line-height:1.6">⚠ 详情面板加载失败 (chunk 404)<br>多次部署清缓存所致, 请按 Ctrl+F5 强刷新页面</div>',
  },
  delay: 200,
  timeout: 12000,
})
import { api } from '../../api'
// 2026-06-02 LIVE_SSE: 复用 RealtimePositioning 同一份定位 service, 让室内图与人员列表 SSE 同步 (≈1s)
import { positionsService } from '../../services/positions'
// 5.13: 聚合显示 — 全局设置 (跟 FloorCalibrationView 同一份 store)
import { useClusterSettings } from '../../stores/clusterSettings'
import { useDeviceClustering, spiderfyOffsets } from '../../composables/useDeviceClustering'

const route = useRoute()
const router = useRouter()

// Sprint 1.5 embed: 接受 props 用于在 RealtimePositioning 内嵌时, 退化到 route.query 兼容独立 /indoor-screen 入口
const props = defineProps({
  projectId: { type: Number, default: null },
  initialAreaId: { type: Number, default: null },
  initialFloorId: { type: Number, default: null },
  focusDeviceId: { type: Number, default: null },
  // 2026-06-02: 当前"激活聚焦"对象展开的设备 id 数组 (实时定位跟踪卡片点击聚焦 → tracking.focusDeviceIds).
  //   驱动: 被聚焦人员 marker 持久波纹 ("跟踪中") + 跨楼层自动跟随. 与上面单值 focusDeviceId (URL 反查) 解耦.
  focusDeviceIds: { type: Array, default: () => [] },
  embedded: { type: Boolean, default: false },  // true 时 exit emit 而非 router.push
  // Sprint 2.6 (2026-05-28): 浮窗模式 — 实时定位入口默认 true, 把三栏布局重排为左右浮窗叠在中央楼层图之上
  floatingLayout: { type: Boolean, default: false },
  // 2026-06-01: 左侧人员列表折叠态 → 楼栋缩略条 left 定位跟随
  personnelListCollapsed: { type: Boolean, default: false },
  // 2026-06-05: 图层强制覆盖 (派单页用 { device:false } 屏蔽设备/天线, 保留人员/标识物).
  //   默认 null → 完全不改变 RTP 行为 (indoorLayers 初值/持久化均与原来一致).
  //   非 null 时: 覆盖键被强制为给定值且不可被开关改回, 且不写入共享 localStorage (不污染 RTP 偏好).
  layerOverrides: { type: Object, default: null },
})
const emit = defineEmits(['exit'])

const projectId = computed(() => props.projectId || Number(route.query.project_id) || null)
const focusDeviceId = computed(() => props.focusDeviceId || Number(route.query.device_id) || null)
const projectName = ref('项目')
// T3_USETYPE_GRID: 8 种业态 映射 8 色板
const USE_TYPE_COLORS = {
  '商业':         '#06b6d4',
  '办公':         '#3b82f6',
  '停车场':       '#f59e0b',
  '机房':         '#ef4444',
  '公寓/住宅':   '#a855f7',
  '大堂/公共区域': '#10b981',
  '餐饮':         '#f97316',
  '其他':         '#64748b',
  '__unset':      '#475569',
}
const activeUseType = ref(null)
const hoverUseType = ref(null)
// P1_COLLAPSE_SCROLL: 左栏 section 折叠状态
const sectionOpen = ref({ areas: true, useType: true, floors: true, building: true })
function toggleSection(k) { sectionOpen.value[k] = !sectionOpen.value[k] }
const areas = ref([])
const currentArea = ref(null)
const currentFloor = ref(null)
const loading = ref(true)

const floors = computed(() => {
  if (!currentArea.value?.floors) return []
  let arr = [...currentArea.value.floors].sort((a, b) => (b.floor_num ?? 0) - (a.floor_num ?? 0))
  if (activeUseType.value) {
    arr = arr.filter(f => (f.use_type || '__unset') === activeUseType.value)
  }
  return arr
})
// S6.A 楼栋迷你视图 (plan §8.3): 整栋楼缩略, 每层一条
//   5.13 改: 底色用业态色 (与左栏业态 chip 同色), alarm 仍 pulse 提醒但不覆盖底色; 当前层高亮; 高度按楼层数自适应
const buildingMiniFloors = computed(() => {
  // 与 floors 顺序一致 (从顶层到底层), 直接复用排序
  return floors.value.map(f => {
    const b = floorBadges.value[f.id] || {}
    let status = 'empty'
    if (b.alarm_count > 0) status = 'alarm'
    else if (b.device_count > 0) status = 'normal'
    const utColor = f.use_type
      ? (USE_TYPE_COLORS[f.use_type] || USE_TYPE_COLORS['其他'])
      : 'rgba(148,163,184,0.22)'  // 未分类 → 中性灰
    return {
      ...f,
      _status: status,
      _label: f.floor_num != null ? `${f.floor_num}F` : (f.name || ''),
      _statusText: status === 'alarm' ? `${b.alarm_count} 告警 · ${b.device_count || 0} 设备`
                  : status === 'normal' ? `${b.device_count} 设备`
                  : '无设备',
      _useTypeColor: utColor,
      _useTypeLabel: f.use_type || '未分类',
      _deviceCount: b.device_count || 0,
      _alarmCount: b.alarm_count || 0,
      _personCount: b.person_count || 0,
    }
  })
})
// 2026-06-01: 业态分段 — 按"楼层连续性"切分 (1-5F 办公 / 6-9F 酒店 / 10-20F 办公 算 3 段, 不合并)
const buildingSegments = computed(() => {
  const out = []
  for (const f of buildingMiniFloors.value) {
    const ut = f._useTypeLabel
    const last = out[out.length - 1]
    if (last && last.useType === ut) last.floors.push(f)   // 仅连续同业态才并入上一段
    else out.push({ useType: ut, color: f._useTypeColor, floors: [f] })
  }
  // 派生: 楼层范围 / 是否告警 / 人数合计
  for (const seg of out) {
    const labels = seg.floors.map(f => f._label)   // floors 顶→底 排序
    seg.range = labels.length > 1 ? `${labels[labels.length - 1]}-${labels[0]}` : (labels[0] || '')
    seg.hasAlarm = seg.floors.some(f => f._status === 'alarm')
    seg.personTotal = seg.floors.reduce((s, f) => s + (f._personCount || 0), 0)
  }
  return out
})

// 2026-06-01 v2: 楼栋视图 = 业态段(竖向堆叠) + hover 段弹出该业态楼层(单弹层, 平滑跟随)
const bvFloatingEl = ref(null)
const hoveredSeg = ref(null)   // { useType, color, floors, range, idx }
// 业态条 left: 人员列表收起 → 跟收起图标左对齐 (16, 左下角); 展开 → 切到人员列表右侧 (16+360+12=388)
const bvLeft = computed(() => (props.personnelListCollapsed ? 16 : 388) + 'px')
let _bvHideTimer = null
function _bvCancelHide() { if (_bvHideTimer) { clearTimeout(_bvHideTimer); _bvHideTimer = null } }
function _bvScheduleHide() { _bvCancelHide(); _bvHideTimer = setTimeout(() => { hoveredSeg.value = null }, 160) }
function onSegHover(seg, idx) {
  _bvCancelHide()
  hoveredSeg.value = { ...seg, idx }   // 弹层底部锚定 (不再 top-follow), 段间只换内容
}
// 160ms 延迟隐藏 = rail↔popup 之间移动的"悬停桥", 避免穿过间隙时闪掉
function onBvLeave() { _bvScheduleHide() }
function onPopupEnter() { _bvCancelHide() }
function onPopupLeave() { _bvScheduleHide() }
// 右侧人员设备面板: 默认隐藏, 点楼层才显示, 切楼层自动更新; 收起球切换
const rightPanelOpen = ref(false)
function onFloorPick(f) { selectFloor(f); rightPanelOpen.value = true }
// 浮动楼栋视图: 用 flex 让色块条按容器高度拉伸
//  - <=10 层: 每条较高 + 显示楼层号
//  - 10~30 层: 中等
//  - >30 层: 紧凑, 不显示楼层号
const bmFloorFlex = computed(() => '1 1 0')  // 平均填满
const bmShowLabel = computed(() => (floors.value.length || 0) <= 12)

// T3_USETYPE_GRID: 当前区域业态分布 (按楼层数降序)
const useTypeChips = computed(() => {
  if (!currentArea.value?.floors) return []
  const groups = {}
  for (const f of currentArea.value.floors) {
    const ut = f.use_type || '__unset'
    groups[ut] = (groups[ut] || 0) + 1
  }
  return Object.entries(groups).map(([key, count]) => ({
    key, count,
    name: key === '__unset' ? '未分类' : key,
    color: USE_TYPE_COLORS[key] || '#64748b',
  })).sort((a, b) => b.count - a.count)
})
function toggleUseType(key) {
  activeUseType.value = (activeUseType.value === key) ? null : key
}
function useTypeColor(ut) {
  return USE_TYPE_COLORS[ut] || USE_TYPE_COLORS.其他
}
// P2_FLOOR_GRID_ALIGN: 业态首字 + 角标 count getter
function useTypeShort(ut) {
  if (!ut) return '—'
  return String(ut).charAt(0)
}
function getCount(f, k) {
  return floorBadges.value[f.id]?.[k] || 0
}
function isFloorHighlighted(f) {
  if (!hoverUseType.value) return false
  return (f.use_type || '__unset') === hoverUseType.value
}
// T6_FLOOR_BADGES: 楼层设备数 + 告警数聚合
const floorBadges = ref({})  // { floor_id: { device_count, alarm_count } }
let _badgeTimer = null
async function loadFloorBadges() {
  if (!projectId.value) return
  try {
    const [devResp, almResp, prsResp] = await Promise.all([
      api.get(`/api/devices/positionable?project_id=${projectId.value}`),
      api.get(`/api/alarms?project_id=${projectId.value}&real_time=1&page_size=200`),
      api.get(`/api/personnel?page_size=1000`).catch(() => ({ items: [] })),
    ])
    const allDevs = devResp?.items || []
    const alms = almResp?.items || []
    const persons = prsResp?.items || (Array.isArray(prsResp) ? prsResp : [])
    const dev2floor = {}
    const devByFloor = {}
    for (const d of allDevs) {
      dev2floor[d.id] = d.floor_id
      if (d.floor_id) devByFloor[d.floor_id] = (devByFloor[d.floor_id] || 0) + 1
    }
    const almByFloor = {}
    for (const a of alms) {
      const fid = dev2floor[a.device_id]
      if (!fid) continue
      almByFloor[fid] = (almByFloor[fid] || 0) + 1
    }
    const prsByFloor = {}
    for (const p of persons) {
      if (!p.floor_id) continue
      prsByFloor[p.floor_id] = (prsByFloor[p.floor_id] || 0) + 1
    }
    const merged = {}
    const allFids = new Set([
      ...Object.keys(devByFloor).map(Number),
      ...Object.keys(almByFloor).map(Number),
      ...Object.keys(prsByFloor).map(Number),
    ])
    for (const fid of allFids) {
      merged[fid] = {
        device_count: devByFloor[fid] || 0,
        alarm_count: almByFloor[fid] || 0,
        person_count: prsByFloor[fid] || 0,
      }
    }
    floorBadges.value = merged
  } catch (e) {
    console.warn('[Indoor] loadFloorBadges error', e)
  }
}

async function loadAreas() {
  if (!projectId.value) {
    loading.value = false
    return
  }
  try {
    const list = await api.get('/api/areas')
    const arr = Array.isArray(list) ? list : (list?.items || [])
    areas.value = arr.filter(a => !a.project_id || a.project_id === projectId.value)
    // 自动选择
    const qAreaId = props.initialAreaId || Number(route.query.area_id) || null
    const qFloorId = props.initialFloorId || Number(route.query.floor_id) || null
    let area = qAreaId ? areas.value.find(a => a.id === qAreaId) : null
    if (!area) area = areas.value.find(a => Array.isArray(a.floors) && a.floors.length) || areas.value[0]
    if (area) {
      currentArea.value = area
      const sorted = [...(area.floors || [])].sort((a, b) => (a.floor_num ?? 999) - (b.floor_num ?? 999))
      let floor = qFloorId ? sorted.find(f => f.id === qFloorId) : null
      if (!floor) floor = sorted.find(f => f.is_basis) || sorted.find(f => f.floor_num === 1) || sorted[0]
      currentFloor.value = floor || null
    }
  } catch (e) {
    console.warn('[Indoor] loadAreas error', e)
  } finally {
    loading.value = false
  }
}

async function loadProject() {
  if (!projectId.value) return
  try {
    const list = await api.get('/api/projects')
    const p = (list || []).find(x => x.id === projectId.value)
    projectName.value = p?.name || `项目 #${projectId.value}`
  } catch (_) {}
}

function selectArea(a) {
  currentArea.value = a
  const sorted = [...(a.floors || [])].sort((x, y) => (x.floor_num ?? 999) - (y.floor_num ?? 999))
  currentFloor.value = sorted.find(f => f.is_basis) || sorted.find(f => f.floor_num === 1) || sorted[0] || null
}

function selectFloor(f) {
  currentFloor.value = f
}

// 2026-06-01: 浮窗(实时定位)模式取消了内部区域树, 区域/楼层切换改由父组件 (ModeCapsule)
// 经 initialAreaId / initialFloorId 驱动 → 监听 prop 变化切区域/楼层 (修复切区域后楼层图不显示).
watch(() => props.initialAreaId, (id) => {
  if (!id || id === currentArea.value?.id) return
  const area = areas.value.find(a => a.id === id)
  if (area) selectArea(area)
})
watch(() => props.initialFloorId, (id) => {
  if (!id || id === currentFloor.value?.id) return
  const floor = (currentArea.value?.floors || []).find(f => f.id === id)
  if (floor) selectFloor(floor)
})
// P3_MAP_INTERACTION: 模式 + transform state
const mapMode = ref('perspective')  // 'flat' | 'perspective'
const pitch = ref(30)  // 透视倾角, flat 模式时 effectivePitch 强制 0
const yaw = ref(0)     // 水平旋转 (rotateZ)
const zoom = ref(1)    // 缩放倍率
const panX = ref(0)    // 平移 X (px)
const panY = ref(0)    // 平移 Y (px)
const isInteracting = ref(false)  // 拖拽中: 关 transition
const centerEl = ref(null)
const effectivePitch = computed(() => mapMode.value === 'flat' ? 0 : pitch.value)
// P3D_MARKER_PIN: orbit 求 rotation, board 求 pan/zoom
const orbitTransform = computed(() =>
  `rotateX(${effectivePitch.value}deg) rotateZ(${yaw.value}deg)`
)
const boardTransform = computed(() =>
  `translate(${panX.value}px, ${panY.value}px) scale(${zoom.value})`
)
// 2026-06-01: 大头针固定屏幕尺寸 — board 整体 scale(zoom), marker 反向 scale(1/zoom) 抵消, 不随缩放变大变小
const markerInvScale = computed(() => 1 / (zoom.value || 1))
// cap billboard: 抵消 orbit rotation, 始终面向相机 (逆序 Rx*Rz)
const capBillboard = computed(() => ({
  transform: `translateX(-50%) rotateZ(${-yaw.value}deg) rotateX(${-effectivePitch.value}deg)`,
}))
// 5.13: cluster bubble 用的 billboard: 居中 (X+Y 都要 -50%) 而非只 X (cluster 圆心要居中在 0,0 锚点)
const clusterBillboard = computed(() => ({
  transform: `translate(-50%, -50%) rotateZ(${-yaw.value}deg) rotateX(${-effectivePitch.value}deg)`,
}))
// 2026-06-01: 标识物 billboard — 居中锚点 + 始终面向相机 + 反向 scale 抵消 board 缩放 (与大头针一样固定屏幕尺寸)
const landmarkBillboard = computed(() => ({
  transform: `translate(-50%, -50%) rotateZ(${-yaw.value}deg) rotateX(${-effectivePitch.value}deg) scale(${markerInvScale.value})`,
}))
function setMode(m) {
  mapMode.value = m
  if (m === 'flat') yaw.value = 0  // 平面模式重置旋转
  else if (pitch.value === 0) pitch.value = 30  // 切回透视给默认
}
function resetView() {
  panX.value = 0; panY.value = 0
  zoom.value = 1; yaw.value = 0
  pitch.value = mapMode.value === 'perspective' ? 30 : 0
}
// 2026-06-01: 室内复位/图层工具栏 (复用 MapToolbar + LayerPopover)
const layerPopoverOpen = ref(false)
const layerAnchorRect = ref(null)
function onOpenLayers(rect) {
  layerAnchorRect.value = rect || null
  layerPopoverOpen.value = !layerPopoverOpen.value
}
// 右侧人员设备面板打开时工具栏左移让位 (floating 下面板固定 300px @ right:16)
const toolbarStyle = computed(() => {
  const panelShown = rightPanelOpen.value || !!selectedDeviceId.value
  return { right: panelShown ? '328px' : '16px', bottom: '16px' }
})
// 滚轮 zoom (锚定鼠标点) — rAF 节流避免高 zoom 时事件堆积造成的卡顿
let _pendingZoomDelta = 0
let _zoomRafScheduled = false
function _flushZoom() {
  _zoomRafScheduled = false
  if (_pendingZoomDelta === 0) return
  zoom.value = Math.max(0.3, Math.min(10, zoom.value + _pendingZoomDelta))
  _pendingZoomDelta = 0
}
function onWheel(e) {
  e.preventDefault()
  _pendingZoomDelta += e.deltaY > 0 ? -0.1 : 0.1
  if (!_zoomRafScheduled) {
    _zoomRafScheduled = true
    requestAnimationFrame(_flushZoom)
  }
}
// drag state
let _drag = null
let _dragMoved = false   // 拖拽中是否移动过 → 委托点击据此区分"点击 vs 拖拽收尾的伪点击"
// P3_WHEEL_AXIS_FIX: wheel 绑定响应 centerEl mount
let _wheelTarget = null
function _bindWheel() {
  if (_wheelTarget && _wheelTarget !== centerEl.value) {
    _wheelTarget.removeEventListener('wheel', onWheel)
    _wheelTarget = null
  }
  if (centerEl.value && _wheelTarget !== centerEl.value) {
    centerEl.value.addEventListener('wheel', onWheel, { passive: false })
    _wheelTarget = centerEl.value
  }
}
const AXIS_LOCK_THRESHOLD = 8  // px
function onMouseDown(e) {
  _dragMoved = false
  // S6.B + S7.C 兜底: 跨层角标 / popover / marker 上的点击不应触发 pan 拖拽
  // (3D transform + preserve-3d 下 stopPropagation 偶尔不可靠, 此处 target 自检兜底)
  if (e.target && e.target.closest && (
    e.target.closest('.cf-badge') ||
    e.target.closest('.cf-popover') ||
    e.target.closest('.dev-marker')
  )) {
    return
  }
  // 3D 兜底: 原生 target 在 3D 下命中不到 marker/角标 → 用 gBCR 反查, 命中则不起 pan (交给 @click 委托)
  if (e.button === 0 && _hitTest('[data-cfbadge],[data-htip]', e.clientX, e.clientY)) return
  if (e.button === 0) {
    _drag = { mode: 'pan', x: e.clientX, y: e.clientY, panX: panX.value, panY: panY.value }
    isInteracting.value = true
    e.preventDefault()
  } else if (e.button === 1) {
    if (mapMode.value !== 'perspective') return
    _drag = { mode: 'rotate', x: e.clientX, y: e.clientY,
              yaw: yaw.value, pitch: pitch.value, axis: null }
    isInteracting.value = true
    e.preventDefault()
  }
}
function onMouseMoveGlobal(e) {
  if (!_drag) return
  const dx = e.clientX - _drag.x
  const dy = e.clientY - _drag.y
  if (Math.abs(dx) > 4 || Math.abs(dy) > 4) _dragMoved = true
  if (_drag.mode === 'pan') {
    panX.value = _drag.panX + dx
    panY.value = _drag.panY + dy
  } else if (_drag.mode === 'rotate') {
    // P3_WHEEL_AXIS_FIX: 首次拖过阈值锁主轴, 避免倾角和旋转频繁交替
    if (!_drag.axis) {
      if (Math.abs(dx) > AXIS_LOCK_THRESHOLD || Math.abs(dy) > AXIS_LOCK_THRESHOLD) {
        _drag.axis = Math.abs(dx) > Math.abs(dy) ? 'yaw' : 'pitch'
      }
    }
    if (_drag.axis === 'yaw') {
      yaw.value = _drag.yaw + dx * 0.3
    } else if (_drag.axis === 'pitch') {
      pitch.value = Math.max(0, Math.min(75, _drag.pitch + dy * 0.2))
    }
  }
}
function onMouseUpGlobal() {
  if (_drag) {
    _drag = null
    isInteracting.value = false
  }
}
const SVG_LARGE_THRESHOLD = 5 * 1024 * 1024
// P3B_CROP_CLIP_PATH: 图纸裁切 polygon (图纸像素→百分比)
const cropPath = computed(() => {
  const f = currentFloor.value
  if (!f?.crop_polygon || !Array.isArray(f.crop_polygon) || f.crop_polygon.length < 3) return null
  if (!f.image_width || !f.image_height) return null
  const pts = f.crop_polygon.map(p => {
    const x = Array.isArray(p) ? p[0] : (p?.x ?? 0)
    const y = Array.isArray(p) ? p[1] : (p?.y ?? 0)
    return `${(x / f.image_width * 100).toFixed(3)}% ${(y / f.image_height * 100).toFixed(3)}%`
  })
  return `polygon(${pts.join(', ')})`
})
const floorHasImage = computed(() => {
  const f = currentFloor.value
  if (!f?.id) return false
  return !!(f.hasFloorPlan || f.has_preview || f.has_source || f.image_width)
})
const floorImgUrl = computed(() => {
  const f = currentFloor.value
  if (!f?.id) return ''
  const isRaster = f.image_type === 'png' || (f.svg_size && f.svg_size > SVG_LARGE_THRESHOLD)
  return isRaster ? `/api/floors/${f.id}/preview` : `/api/floors/${f.id}/image`
})
function onFloorImgLoad() { /* placeholder, 实际需求再扩 */ }
function onFloorImgError() { console.warn('[Indoor] floor image load failed') }
// 2026-06-01: 当前楼层建筑标识物 (图层开关 landmark 控制显隐)
const floorLandmarks = ref([])
async function loadFloorLandmarks() {
  const f = currentFloor.value
  if (!f?.id || !f.scale) { floorLandmarks.value = []; return }
  const fid = f.id
  try {
    const resp = await api.get(`/api/floors/${fid}/building-markers`)
    if (currentFloor.value?.id !== fid) return  // 切楼层竞态保护
    const arr = resp?.items || resp || []
    floorLandmarks.value = arr.filter(m => m.indoor_pos_x != null && m.indoor_pos_y != null)
  } catch (e) {
    console.warn('[Indoor] loadFloorLandmarks error', e)
    floorLandmarks.value = []
  }
}
// T4B_DEVICES_LAYER: 当前楼层设备点位
const floorDevices = ref([])
async function loadFloorDevices() {
  const f = currentFloor.value
  if (!f?.id || !f.scale) { floorDevices.value = []; return }
  try {
    const resp = await api.get(`/api/devices/positionable?floor_id=${f.id}`)
    const arr = resp?.items || resp || []
    // 只留有 indoor 坐标的
    floorDevices.value = arr.filter(d => {
      const ip = Array.isArray(d.indoorPos) ? d.indoorPos : [d.indoor_pos_x, d.indoor_pos_y]
      return ip && ip[0] != null && ip[1] != null
    })
  } catch (e) {
    console.warn('[Indoor] loadFloorDevices error', e)
    floorDevices.value = []
  }
}
const canRenderMarkers = computed(() => {
  const f = currentFloor.value
  if (!f || !f.scale || !f.image_width || !f.image_height) return false
  return floorDevices.value.length > 0 || floorPersons.value.length > 0 || floorLandmarks.value.length > 0
})
// P3D_MARKER_PIN: marker 整体不旋转 (line/glow 随 orbit 倾斜), cap 自己 billboard
function markerStyle(d) {
  const f = currentFloor.value
  if (!f?.scale || !f.image_width || !f.image_height) return { display: 'none' }
  const ip = Array.isArray(d.indoorPos) ? d.indoorPos : [d.indoor_pos_x, d.indoor_pos_y]
  const pxX = (ip[0] || 0) * f.scale
  const pxY = (ip[1] || 0) * f.scale
  return {
    left: `${(pxX / f.image_width) * 100}%`,
    top:  `${(pxY / f.image_height) * 100}%`,
  }
}
// 2026-06-01: 标识物定位 (indoor_pos_x/y 米 → 楼层图百分比, 锚点居中由 landmarkBillboard 处理)
function landmarkStyle(lm) {
  const f = currentFloor.value
  if (!f?.scale || !f.image_width || !f.image_height) return { display: 'none' }
  const pxX = (lm.indoor_pos_x || 0) * f.scale
  const pxY = (lm.indoor_pos_y || 0) * f.scale
  return {
    left: `${(pxX / f.image_width) * 100}%`,
    top:  `${(pxY / f.image_height) * 100}%`,
  }
}
// 5.13: 把 [米] 坐标 → 楼层图百分比 (cluster bubble / 蛛网成员复用)
function posStyle(xM, yM) {
  const f = currentFloor.value
  if (!f?.scale || !f.image_width || !f.image_height) return { display: 'none' }
  const pxX = (xM || 0) * f.scale
  const pxY = (yM || 0) * f.scale
  return {
    left: `${(pxX / f.image_width) * 100}%`,
    top:  `${(pxY / f.image_height) * 100}%`,
  }
}
function devKind(d) {
  const s = (d.status || '').toLowerCase()
  if (d.active_alarm_count > 0 || s === 'alarm' || s === 'error') return 'alarm'
  if (s === 'offline' || s === 'inactive' || d.online === false) return 'offline'
  return 'online'
}
function devShort(d) {
  const s = d.device_category || d.name || d.device_type || '?'
  return (s + '').trim().charAt(0).toUpperCase()
}
// P4B_PERSON_MARKER: 人员 marker 定位
// 2026-06-03: 室内定位误差圈数据 (米→图纸px: accuracy_m × floor.scale). 贴地, SVG 随 board 缩放.
const personAccCircles = computed(() => {
  const f = currentFloor.value
  if (!f?.scale) return []
  const out = []
  for (const p of floorPersons.value) {
    const acc = Number(p.accuracy_m)
    if (!(acc > 0) || p.indoor_pos_x == null || p.indoor_pos_y == null) continue
    out.push({ id: p.id, cx: p.indoor_pos_x * f.scale, cy: p.indoor_pos_y * f.scale, r: acc * f.scale })
  }
  return out
})
function personMarkerStyle(p) {
  const f = currentFloor.value
  if (!f?.scale || !f.image_width || !f.image_height) return { display: 'none' }
  const ip = Array.isArray(p.indoorPos) ? p.indoorPos : [p.indoor_pos_x, p.indoor_pos_y]
  if (ip == null || ip[0] == null || ip[1] == null) return { display: 'none' }
  const pxX = (ip[0] || 0) * f.scale
  const pxY = (ip[1] || 0) * f.scale
  return {
    left: `${(pxX / f.image_width) * 100}%`,
    top:  `${(pxY / f.image_height) * 100}%`,
  }
}
function personShort(p) {
  const s = p.name || p.nickname || '?'
  return (s + '').trim().charAt(0).toUpperCase()
}
// P4_RIGHT_TABS: 人员列表数据 + Tab 状态
const rightTab = ref('person')
const highlightedPersonnelId = ref(null)

// 2026-06-02 LIVE_SSE: 人员"元数据" (name/avatar/bound_device_id/active_bindings/部门) 每次进楼层拉一次;
//   位置则从 SSE 驱动的 livePosByDevice 实时派生, 与人员列表同步.
const personnelMeta = ref([])
// device_id -> { area_id, floor_id, indoor_pos_x, indoor_pos_y, nearest_beacon_id, mode, is_stale }
const livePosByDevice = reactive({})

// SSE item.indoor (后端 positions 路由) 形如 { area_id, floor_id, x, y, nearest_beacon_id, ... }
//   统一映射为内部 indoor_pos_x / indoor_pos_y 命名 (与 personnel live_pos 一致, 下游 personMarkerStyle 复用)
function _ingestLiveItem(it) {
  if (!it || it.device_id == null) return
  const ind = it.indoor
  if (it.mode === 'indoor' && ind && ind.floor_id != null) {
    livePosByDevice[it.device_id] = {
      area_id: ind.area_id ?? null,
      floor_id: ind.floor_id,
      indoor_pos_x: ind.x ?? null,
      indoor_pos_y: ind.y ?? null,
      nearest_beacon_id: ind.nearest_beacon_id ?? null,
      accuracy_m: it.accuracy_m ?? null,
      mode: it.mode,
      is_stale: !!it.is_stale,
    }
  } else {
    // 2026-06-05 修 #5: 非室内 (outdoor/unknown) — 写"室外墓碑"而非 delete.
    // 若 delete, floorPersons 会回退到人员静态 live_pos (初始室内坐标) 把人"复活"在楼层上,
    // 导致左侧列表已显示其室外、室内地图 marker 却长期滞留. 墓碑让 floorPersons 明确"该设备有实时数据且不在楼层" → 不渲染.
    livePosByDevice[it.device_id] = { area_id: null, floor_id: null, mode: it.mode || 'outdoor', is_stale: !!it.is_stale }
  }
}

// 2026-06-02: 聚焦跟踪 — 实时定位跟踪卡片点击聚焦的对象 (props.focusDeviceIds).
//   驱动: 被聚焦人员 marker 持久波纹 ("跟踪中") + 跨楼层自动跟随.
const focusDeviceIdSet = computed(() => new Set(props.focusDeviceIds || []))
function isPersonFocused(p) {
  return !!(p && p.bound_device_id != null && focusDeviceIdSet.value.has(p.bound_device_id))
}
function clusterHasFocus(c) {
  return !!(c && Array.isArray(c.items) && c.items.some(isPersonFocused))
}
// 聚焦对象的实时楼层 (取首个有室内位置的聚焦设备) — 用于跨楼层跟随
const focusedLiveTarget = computed(() => {
  for (const id of (props.focusDeviceIds || [])) {
    const lp = livePosByDevice[id]
    if (lp && lp.floor_id != null) return { area_id: lp.area_id ?? null, floor_id: lp.floor_id }
  }
  return null
})
// 聚焦对象换楼层/区域 → 室内自动切到其所在楼层 ("人走哪里页面跟到哪里"; 楼内移动由 floorPersons computed 平移)
watch(() => {
  const t = focusedLiveTarget.value
  return t ? `${t.area_id}:${t.floor_id}` : null
}, () => {
  const t = focusedLiveTarget.value
  if (!t || currentFloor.value?.id === t.floor_id) return
  let area = currentArea.value
  if (t.area_id && area?.id !== t.area_id) {
    const a = areas.value.find(x => x.id === t.area_id)
    if (a) { currentArea.value = a; area = a }
  }
  const floor = (area?.floors || []).find(f => f.id === t.floor_id)
  if (floor) selectFloor(floor)
})

// 已拉取的人员元数据是否就绪 (用于初始 fallback 判定)
let _personnelMetaLoaded = false
async function loadPersonnelMeta() {
  try {
    const resp = await api.get(`/api/personnel?page_size=1000`)
    personnelMeta.value = resp?.items || (Array.isArray(resp) ? resp : [])
    _personnelMetaLoaded = true
    // 用 live_pos 给 livePosByDevice 做初始 seed (SSE snapshot 之外的兜底, 二者最终一致)
    for (const p of personnelMeta.value) {
      const lp = p.live_pos
      if (lp && lp.floor_id != null && p.bound_device_id != null && livePosByDevice[p.bound_device_id] == null) {
        livePosByDevice[p.bound_device_id] = {
          area_id: lp.area_id ?? null,
          floor_id: lp.floor_id,
          indoor_pos_x: lp.indoor_pos_x ?? null,
          indoor_pos_y: lp.indoor_pos_y ?? null,
          nearest_beacon_id: lp.nearest_beacon_id ?? null,
          accuracy_m: lp.accuracy_m ?? null,
          mode: lp.mode || 'indoor',
          is_stale: !!lp.is_stale,
        }
      }
    }
  } catch (e) {
    console.warn('[Indoor] loadPersonnelMeta error', e)
    if (!_personnelMetaLoaded) personnelMeta.value = []
  }
}

// floorPersons: 元数据 × 实时位置 × 当前楼层 的派生 — 任一 SSE tick 都重算, 进/出楼层即时与列表同步.
//   每个人 position 来源优先级: livePosByDevice[bound_device_id] > 人员静态 live_pos/floor_id (兜底).
const floorPersons = computed(() => {
  const f = currentFloor.value
  if (!f?.id) return []
  const out = []
  for (const p of personnelMeta.value) {
    const live = p.bound_device_id != null ? livePosByDevice[p.bound_device_id] : null
    if (live) {
      // 2026-06-05 修 #5: 有实时数据 (含室外墓碑 floor_id=null) → 完全以实时为准, 绝不回退静态 live_pos.
      // 不在本楼层 / 已室外 / 无室内坐标 → 不渲染 (避免人已室外但 marker 滞留室内).
      if (live.floor_id == null || live.floor_id !== f.id) continue
      if (live.indoor_pos_x == null || live.indoor_pos_y == null) continue
      out.push({
        ...p,
        floor_id: live.floor_id,
        indoor_pos_x: live.indoor_pos_x,
        indoor_pos_y: live.indoor_pos_y,
        indoorPos: [live.indoor_pos_x, live.indoor_pos_y],
        nearest_beacon_id: live.nearest_beacon_id ?? null,
        accuracy_m: live.accuracy_m ?? null,
        is_stale: live.is_stale,
        _live: true,
      })
      continue
    }
    // 兜底: 无实时位置但人员自带 live_pos (初始) 或静态楼层坐标
    const lp = p.live_pos
    if (lp && lp.floor_id === f.id && lp.indoor_pos_x != null && lp.indoor_pos_y != null) {
      out.push({
        ...p,
        floor_id: lp.floor_id,
        indoor_pos_x: lp.indoor_pos_x,
        indoor_pos_y: lp.indoor_pos_y,
        indoorPos: [lp.indoor_pos_x, lp.indoor_pos_y],
        nearest_beacon_id: lp.nearest_beacon_id ?? null,
        accuracy_m: lp.accuracy_m ?? null,
        _live: true,
      })
      continue
    }
    // 纯静态人员 (无 live 数据的项目): 用 personnel 表的 floor_id/indoor_pos_x/y
    if (p.floor_id === f.id && p.indoor_pos_x != null && p.indoor_pos_y != null) {
      out.push({
        ...p,
        indoorPos: [p.indoor_pos_x, p.indoor_pos_y],
      })
    }
  }
  return out
})

// 5.13 聚合 — Pinia store + 设备/人员 双独立聚合
const clusterStore = useClusterSettings()
// 2026-06-01: 室内图层开关 (复位/图层卡片复用室外) — 设备/人员/聚合; localStorage 持久
const INDOOR_LAYERS = [
  { key: 'device', label: '设备 marker', hint: '关闭后地图无设备点' },
  { key: 'person', label: '人员 marker', hint: '关闭后地图无人员点' },
  { key: 'landmark', label: '标识物', hint: '楼层建筑标识 (灭火器/出口等)' },
  { key: 'cluster', label: '聚合 cluster', hint: '密集时合并显示' },
]
const indoorLayers = ref({ device: true, person: true, landmark: true, cluster: true })
try { const _lv = localStorage.getItem('lmg.indoor.layers'); if (_lv) Object.assign(indoorLayers.value, JSON.parse(_lv)) } catch (_) {}
// 2026-06-05: 强制图层覆盖 (派单页 device:false). 默认 null → 不改变任何行为.
if (props.layerOverrides && typeof props.layerOverrides === 'object') {
  Object.assign(indoorLayers.value, props.layerOverrides)
}
watch(indoorLayers, (v) => {
  // 强制覆盖键: 持续钳制, 防开关改回 (RTP 无 overrides → 不进此分支)
  if (props.layerOverrides && typeof props.layerOverrides === 'object') {
    let _patched = false
    for (const k in props.layerOverrides) {
      if (v[k] !== props.layerOverrides[k]) { v[k] = props.layerOverrides[k]; _patched = true }
    }
    if (_patched) return   // 钳制写回会再次触发本 watch, 跳过持久化
    return                 // overrides 模式下不写入共享 localStorage, 不污染 RTP 偏好
  }
  try { localStorage.setItem('lmg.indoor.layers', JSON.stringify(v)) } catch (_) {}
}, { deep: true })
// 聚合 layer 关 → 强制不聚合 (不改共享 store, 用只读代理叠加本地开关)
const clusterSettingsForView = reactive({
  get enabled() { return clusterStore.enabled && indoorLayers.value.cluster },
  get radiusM() { return clusterStore.radiusM },
  get minPxPerM() { return clusterStore.minPxPerM },
})
// 当前屏幕 px/m: 楼层 native scale × 当前 zoom (透视模式取中心近似值)
const currentPxPerM = computed(() => {
  const f = currentFloor.value
  if (!f?.scale) return 0
  return f.scale * (zoom.value || 1)
})
const _devCluster = useDeviceClustering({
  items: floorDevices,
  pxPerM: currentPxPerM,
  settings: clusterSettingsForView,
  getPos: (d) => Array.isArray(d.indoorPos) ? d.indoorPos : [d.indoor_pos_x, d.indoor_pos_y],
})
const _personCluster = useDeviceClustering({
  items: floorPersons,
  pxPerM: currentPxPerM,
  settings: clusterSettingsForView,
  getPos: (p) => Array.isArray(p.indoorPos) ? p.indoorPos : [p.indoor_pos_x, p.indoor_pos_y],
})
const devSingles = _devCluster.singles
const devClusters = _devCluster.clusters
const personSingles = _personCluster.singles
const personClusters = _personCluster.clusters
// 2026-06-02 MULTI_PERSON_BEACON: PNR2000 单信标 → 多人共享同一坐标 (完全重合).
//   useDeviceClustering 只在 zoom 拉远到 px/m < 阈值 且 enabled 时才聚合; 默认 enabled=false,
//   所以重合的人会以 N 个完全叠在一起的头像渲染, 永远点不开/数不清. 这里再叠一层"强制重合聚合":
//   把 personSingles 里坐标(优先 nearest_beacon_id, 否则取整到 0.01m)相同的 ≥2 人合成 person cluster,
//   不依赖 zoom/cluster 开关 — 重合永远成 bubble. grid 已聚合出来的真 cluster 原样透传.
const _personDisplay = computed(() => {
  const singles = personSingles.value || []
  const gridClusters = personClusters.value || []
  // 重合 key: 信标 id 优先 (同信标即同点); 无信标回退到取整坐标
  const keyOf = (p) => {
    if (p.nearest_beacon_id != null) return `b:${p.nearest_beacon_id}`
    const ip = Array.isArray(p.indoorPos) ? p.indoorPos : [p.indoor_pos_x, p.indoor_pos_y]
    const rx = Math.round((ip?.[0] ?? 0) * 100) / 100
    const ry = Math.round((ip?.[1] ?? 0) * 100) / 100
    return `xy:${rx},${ry}`
  }
  const groups = new Map()
  for (const p of singles) {
    const k = keyOf(p)
    if (!groups.has(k)) groups.set(k, [])
    groups.get(k).push(p)
  }
  const outSingles = []
  const forced = []
  for (const [k, arr] of groups.entries()) {
    if (arr.length === 1) { outSingles.push(arr[0]); continue }
    // ≥2 人重合 → 合成 cluster, 圆心取首个 (坐标本就相同)
    const ip0 = Array.isArray(arr[0].indoorPos) ? arr[0].indoorPos : [arr[0].indoor_pos_x, arr[0].indoor_pos_y]
    forced.push({
      id: `pco-${k.replace(/:/g, '_')}`,  // 稳定 id (信标/坐标决定); 去掉冒号避免 data-htip 'pcluster:<id>' 解析歧义
      cx: ip0?.[0] ?? 0,
      cy: ip0?.[1] ?? 0,
      items: arr,
      count: arr.length,
      _colocated: true,
    })
  }
  return { singles: outSingles, clusters: [...gridClusters, ...forced] }
})
// item.id -> personDisplay cluster.id (含强制重合), list 点击反查跳动用 (覆盖 composable 的, 因为强制层不在其内)
const personDisplayClusterMap = computed(() => {
  const m = new Map()
  for (const c of _personDisplay.value.clusters) {
    for (const it of (c.items || [])) m.set(it.id, c.id)
  }
  return m
})
// id -> cluster, pcluster hover tip 反查成员名用
const personClusterById = computed(() => {
  const m = new Map()
  for (const c of _personDisplay.value.clusters) m.set(c.id, c)
  return m
})
// 2026-06-02 OCCUPIED_BEACON: 当前楼层上"有人正驻留"的信标设备 id 集合 (person.nearest_beacon_id).
//   这些信标的大头钉被人员 marker 取代渲染 (头像+姓名), 故从设备 singles/clusters 中剔除.
const occupiedBeaconIds = computed(() => {
  const s = new Set()
  for (const p of floorPersons.value) {
    if (p.nearest_beacon_id != null) s.add(p.nearest_beacon_id)
  }
  return s
})
// 2026-06-01: 图层开关过滤 — 设备/人员 layer 关时不渲染对应 marker (含聚合 bubble)
//   2026-06-02: 叠加 occupiedBeaconIds 剔除 — 被人占用的信标不再画设备针.
const shownDevSingles = computed(() =>
  indoorLayers.value.device
    ? devSingles.value.filter(d => !occupiedBeaconIds.value.has(d.id))
    : [])
const shownDevClusters = computed(() => {
  if (!indoorLayers.value.device) return []
  const occ = occupiedBeaconIds.value
  if (!occ.size) return devClusters.value
  // 聚合 bubble: 从成员里剔除被占用信标, count 同步; 成员清零的 cluster 整体丢弃
  return devClusters.value
    .map(c => {
      const items = (c.items || []).filter(it => !occ.has(it.id))
      if (items.length === c.items?.length) return c
      return { ...c, items, count: items.length }
    })
    .filter(c => (c.count ?? (c.items ? c.items.length : 0)) > 0)
})
const shownPersonSingles = computed(() => indoorLayers.value.person ? _personDisplay.value.singles : [])
const shownPersonClusters = computed(() => indoorLayers.value.person ? _personDisplay.value.clusters : [])
const shownLandmarks = computed(() => indoorLayers.value.landmark ? floorLandmarks.value : [])

// 聚合展开状态 (设备 / 人员 互斥, 同一时刻只能展开一个 cluster)
const expandedCluster = ref(null)  // {id, cx, cy, items, count, _kind: 'dev'|'person'}
function onClusterClick(c, kind, e) {
  if (e) e.stopPropagation()
  if (expandedCluster.value && expandedCluster.value.id === c.id) {
    expandedCluster.value = null
    return
  }
  expandedCluster.value = { ...c, _kind: kind }
}
const spiderfyMembers = computed(() => {
  const c = expandedCluster.value
  if (!c) return []
  const offs = spiderfyOffsets(c.items.length, currentPxPerM.value, 70)
  return c.items.map((m, i) => ({
    item: m, kind: c._kind,
    dx: offs[i]?.dx ?? 0,
    dy: offs[i]?.dy ?? 0,
  }))
})
// 5.13: halo 半径 (图纸像素), 略大于最远成员 + member 半径; 没成员时退回 1
const spiderHaloR = computed(() => {
  const c = expandedCluster.value
  const f = currentFloor.value
  if (!c || !f || !f.scale) return 1
  let maxR = 0
  for (const m of spiderfyMembers.value) {
    const r = Math.hypot(m.dx, m.dy)
    if (r > maxR) maxR = r
  }
  // 图纸像素 = (米偏移 × floor.scale) + member 视觉半径 (约 22px screen) / view zoom
  const memberR_imgPx = (24 / Math.max(0.1, zoom.value)) / 1   // 把 screen 24px 反算到图纸像素
  return maxR * f.scale + memberR_imgPx + 8
})
// pan / zoom / 楼层切换 → 收起 (位置漂移避免)
watch([zoom, () => currentFloor.value?.id], () => { expandedCluster.value = null })

// 2026-06-02 MULTI_PERSON_BEACON 反应式: floorPersons 是 live computed (SSE 驱动), 信标上人数随时增减.
//   展开的人员 cluster 需跟随刷新: 用 cluster.id 在最新 _personDisplay 里重查 —
//   - 仍是 cluster (≥2 人): 用最新 items/count/cx/cy 刷新 expandedCluster (spiderfyMembers 随之重算)
//   - 已不存在或退化成单人: 收起 (expandedCluster=null), 避免展示陈旧成员
//   同时若当前 hover 的是该 cluster 的 tip, hideTip() 防止悬浮名单陈旧.
watch(() => _personDisplay.value.clusters, (clusters) => {
  const ec = expandedCluster.value
  if (!ec || ec._kind !== 'person') return
  const fresh = clusters.find(c => c.id === ec.id)
  if (!fresh) {
    expandedCluster.value = null
    if (hoverTip.value && hoverTip.value.kind === 'person') hideTip()
    return
  }
  // 成员数/成员集变化 → 刷新快照 (保 _kind), 让 spider 重排; 否则不动避免无谓重算
  const sameCount = fresh.count === ec.count
  const sameIds = sameCount && (fresh.items || []).every((it, i) => it.id === ec.items?.[i]?.id)
  if (!sameIds) {
    expandedCluster.value = { ...fresh, _kind: 'person' }
    if (hoverTip.value && hoverTip.value.kind === 'person') hideTip()
  }
})

// 蛛网成员点击 → 设备打开详情面板; 人员 focus (高亮列表 + 头像水波纹), 不收 spider 保留同点其他人上下文
function onSpiderMemberClick(m) {
  if (!m || !m.item) return
  if (m.kind === 'dev') {
    onMarkerClick(m.item)
    expandedCluster.value = null
  } else if (m.kind === 'person') {
    // 2026-06-02: 人员成员 focus — 高亮右栏对应行 + spider 头像水波纹 (无人员详情页, 跟点单人 marker 一致)
    highlightedPersonnelId.value = m.item.id
    _pulseMarkerHalo(m.item.bound_device_id)
    if (_hlPersonTimer) clearTimeout(_hlPersonTimer)
    _hlPersonTimer = setTimeout(() => {
      if (highlightedPersonnelId.value === m.item.id) highlightedPersonnelId.value = null
    }, 3000)
  }
}

// list 点击 → 若属于聚合, 让 cluster bubble 跳动提示
const pulsedClusterId = ref(null)
let _pulsedClusterTimer = null
function triggerClusterPulse(itemId, kind) {
  // 人员用 personDisplayClusterMap (含强制重合层); 设备仍用 composable map
  const map = kind === 'person' ? personDisplayClusterMap.value : _devCluster.itemClusterMap.value
  const cid = map.get(itemId)
  if (!cid) return false
  pulsedClusterId.value = cid
  if (_pulsedClusterTimer) clearTimeout(_pulsedClusterTimer)
  // 3000ms: 让 cluster bounce(1.5s) + 定位水波纹(3s) 都跑完再撤 class
  _pulsedClusterTimer = setTimeout(() => { pulsedClusterId.value = null }, 3000)
  return true
}
let _hlPersonTimer = null
function personDeviceCode(p) {
  if (Array.isArray(p.active_devs) && p.active_devs.length) {
    const d = p.active_devs[0]
    return d.device_code || d.device_name
  }
  return null
}
function devKindLabel(k) {
  if (k === 'alarm') return '告警'
  if (k === 'offline') return '离线'
  return '在线'
}

// 2026-06-01: 悬浮信息气泡 — 跟随光标 (clientX/Y, fixed 定位); 设备/人员/标识物
//   3D(preserve-3d+perspective)下浏览器原生 mouseenter/over 命中不可靠 → 不依赖原生命中,
//   改为在地图区域挂单个 mousemove, 用各 marker 的 getBoundingClientRect()(能正确返回 3D 投影后的屏幕框) 反查光标命中谁.
const hoverTip = ref(null)   // { kind, title, status, lines:[], x, y }
function _setDevTip(d, x, y) {
  const k = devKind(d)
  hoverTip.value = {
    kind: 'dev', status: k,
    title: d.name || d.device_type || '设备',
    lines: [
      d.product_type || d.device_category || d.product_name || d.device_type,
      devKindLabel(k),
      d.location_desc,
    ].filter(Boolean),
    x, y,
  }
}
function _setPersonTip(p, x, y) {
  const f = currentFloor.value
  const floorLabel = f ? (f.name || (f.floor_num != null ? `${f.floor_num}F` : null)) : null
  let beaconLabel = null
  if (p.nearest_beacon_id != null) {
    const b = floorDevices.value.find(d => d.id === p.nearest_beacon_id)
    beaconLabel = `信标 ${b?.name || ('#' + p.nearest_beacon_id)}`
  }
  hoverTip.value = {
    kind: 'person', status: 'person',
    title: p.name || '人员',
    lines: [
      [p.department_name || '未分组', p.title].filter(Boolean).join(' · '),
      personDeviceCode(p) ? `对讲机 ${personDeviceCode(p)}` : null,
      floorLabel,
      beaconLabel,
      p.is_stale ? '位置可能已失联' : null,
    ].filter(Boolean),
    x, y,
  }
}
// 2026-06-02 MULTI_PERSON_BEACON: 人员聚合 bubble hover → 标题 "N 人 @ <信标/楼层>" + 成员名(带部门/职务)
function _setPersonClusterTip(cluster, x, y) {
  if (!cluster) return
  const items = cluster.items || []
  const f = currentFloor.value
  const floorLabel = f ? (f.name || (f.floor_num != null ? `${f.floor_num}F` : '本层')) : '本层'
  // 锚点描述: 重合聚合优先信标名, 否则楼层
  let anchor = floorLabel
  const p0 = items[0]
  if (cluster._colocated && p0 && p0.nearest_beacon_id != null) {
    const b = floorDevices.value.find(d => d.id === p0.nearest_beacon_id)
    anchor = `信标 ${b?.name || ('#' + p0.nearest_beacon_id)}`
  }
  const lines = items.slice(0, 12).map(p => {
    const sub = [p.department_name, p.title].filter(Boolean).join(' · ')
    return sub ? `${p.name || '未命名'} · ${sub}` : (p.name || '未命名')
  })
  if (items.length > 12) lines.push(`… 共 ${items.length} 人`)
  hoverTip.value = {
    kind: 'person', status: 'person',
    title: `${cluster.count ?? items.length} 人 @ ${anchor}`,
    lines,
    x, y,
  }
}
function _setLandmarkTip(lm, x, y) {
  hoverTip.value = {
    kind: 'landmark', status: 'landmark',
    title: lm.name || (lm.icon_asset && lm.icon_asset.name) || '标识物',
    lines: [lm.icon_asset?.category?.name, lm.notes].filter(Boolean),
    x, y,
  }
}
function hideTip() { if (hoverTip.value) hoverTip.value = null }

// 委托式命中: getBoundingClientRect 反查光标命中的元素 (2D/3D 通用; 3D 原生 hit-test 不可靠)
function _hitTest(sel, x, y) {
  const root = centerEl.value
  if (!root) return null
  let best = null, bestDist = Infinity
  for (const el of root.querySelectorAll(sel)) {
    const r = el.getBoundingClientRect()
    if (r.width === 0 && r.height === 0) continue
    if (x >= r.left && x <= r.right && y >= r.top && y <= r.bottom) {
      const cx = (r.left + r.right) / 2, cy = (r.top + r.bottom) / 2
      const d = (x - cx) * (x - cx) + (y - cy) * (y - cy)
      if (d < bestDist) { bestDist = d; best = el }
    }
  }
  return best
}
// 委托式 hover (rAF 节流)
let _hoverRaf = 0
function onFloorHover(e) {
  if (isInteracting.value) { hideTip(); return }   // 拖拽/旋转中不弹
  const x = e.clientX, y = e.clientY
  if (_hoverRaf) return
  _hoverRaf = requestAnimationFrame(() => { _hoverRaf = 0; _resolveHover(x, y) })
}
function _resolveHover(x, y) {
  const best = _hitTest('[data-htip]', x, y)
  if (!best) { hideTip(); return }
  const raw = best.getAttribute('data-htip') || ''
  const ci = raw.indexOf(':')                 // 只按首个冒号切, idStr 可含冒号 (聚合 id)
  const kind = ci >= 0 ? raw.slice(0, ci) : raw
  const idStr = ci >= 0 ? raw.slice(ci + 1) : ''
  const id = Number(idStr)
  if (kind === 'dev') { const o = floorDevices.value.find(v => v.id === id); if (o) _setDevTip(o, x, y) }
  else if (kind === 'person') { const o = floorPersons.value.find(v => v.id === id); if (o) _setPersonTip(o, x, y) }
  else if (kind === 'pcluster') { const c = personClusterById.value.get(idStr); if (c) _setPersonClusterTip(c, x, y); else hideTip() }
  else if (kind === 'lm') { const o = floorLandmarks.value.find(v => v.id === id); if (o) _setLandmarkTip(o, x, y) }
}
// 委托式点击: 3D 下跨层角标 / 设备帽 原生点击不可靠 → 用 gBCR 反查 (2D 时原生 @click.stop 已消费, 不会重复)
function onFloorClick(e) {
  if (_dragMoved) { _dragMoved = false; return }   // 刚才是拖拽, 不当点击
  const x = e.clientX, y = e.clientY
  const badge = _hitTest('[data-cfbadge]', x, y)
  if (badge) {
    const o = floorDevices.value.find(v => v.id === Number(badge.getAttribute('data-cfbadge')))
    if (o) openCrossPopover(o)
    return
  }
  const cap = _hitTest('[data-htip^="dev:"]', x, y)
  if (cap) {
    const o = floorDevices.value.find(v => v.id === Number(cap.getAttribute('data-htip').split(':')[1]))
    if (o) onMarkerClick(o)
  }
}
let _hlDevTimer = null
// 2026-06-01: 室内定位 → marker 水波纹 (复用 markerRenderer.css 的 is-locate-halo, 跟户外一致)
function _pulseMarkerHalo(deviceId) {
  if (deviceId == null || deviceId === '') return
  nextTick(() => {
    const el = document.querySelector(`[data-device-id="${deviceId}"]`)
    if (!el) return
    el.classList.add('is-locate-halo')
    setTimeout(() => el.classList.remove('is-locate-halo'), 3000)
  })
}
function jumpToDeviceFromList(d) {
  // 5.13: 设备若属于聚合 → 让 cluster bubble 跳动, 不再高亮 marker (因为 marker 已被聚合)
  if (triggerClusterPulse(d.id, 'dev')) return
  highlightedDeviceId.value = d.id
  _pulseMarkerHalo(d.id)
  if (_hlDevTimer) clearTimeout(_hlDevTimer)
  // 3000ms: 跟水波纹同长, 波纹结束列表选中立即恢复 (不再多等 2s)
  _hlDevTimer = setTimeout(() => {
    if (highlightedDeviceId.value === d.id) highlightedDeviceId.value = null
  }, 3000)
}
function jumpToPerson(p) {
  // 5.13: 人员若属于聚合 → cluster bubble 跳动提示
  if (triggerClusterPulse(p.id, 'person')) return
  highlightedPersonnelId.value = p.id
  _pulseMarkerHalo(p.bound_device_id)   // 人员 marker 的 data-device-id = bound_device_id
  if (_hlPersonTimer) clearTimeout(_hlPersonTimer)
  // 3000ms: 跟水波纹同长, 波纹结束列表选中立即恢复
  _hlPersonTimer = setTimeout(() => {
    if (highlightedPersonnelId.value === p.id) highlightedPersonnelId.value = null
  }, 3000)
}
// T5_SEARCH_DEVICE: 设备搜索状态
const searchKw = ref('')
const searchOpen = ref(false)
const searchResults = ref([])
const searching = ref(false)
const highlightedDeviceId = ref(null)
let _searchTimer = null
let _hlTimer = null
function onSearchInput() {
  if (_searchTimer) clearTimeout(_searchTimer)
  const kw = (searchKw.value || '').trim()
  if (!kw) { searchResults.value = []; return }
  _searchTimer = setTimeout(doSearch, 300)
}
async function doSearch() {
  const kw = (searchKw.value || '').trim()
  if (!projectId.value || !kw) return
  searching.value = true
  try {
    const params = new URLSearchParams({
      project_id: String(projectId.value),
      keyword: kw,
      status: 'indoor',  // 只搜已室内定制的
    })
    const resp = await api.get(`/api/devices/positionable?${params.toString()}`)
    const arr = resp?.items || resp || []
    searchResults.value = arr.slice(0, 20)
  } catch (e) {
    console.warn('[Indoor] search error', e)
    searchResults.value = []
  } finally {
    searching.value = false
  }
}
function clearSearch() { searchKw.value = ''; searchResults.value = [] }
function closeSearchPanel() { searchOpen.value = false }
function statusColor(d) {
  const k = devKind(d)
  if (k === 'alarm') return '#ef4444'
  if (k === 'offline') return '#64748b'
  return '#06b6d4'
}
async function jumpToDevice(d) {
  // 1. 切区域 (用 derived_area_id, area_id 回退, floor.area_id 再回退)
  const tAreaId = d.derived_area_id || d.area_id
  const tArea = areas.value.find(a => a.id === tAreaId)
  if (tArea && tArea.id !== currentArea.value?.id) currentArea.value = tArea
  // 2. 切楼层
  const tFloor = (tArea?.floors || []).find(f => f.id === d.floor_id)
  if (tFloor && tFloor.id !== currentFloor.value?.id) {
    currentFloor.value = tFloor
    await new Promise(r => setTimeout(r, 600))  // 等 watch 拉设备
  }
  // 3. marker 高亮 5s
  highlightedDeviceId.value = d.id
  if (_hlTimer) clearTimeout(_hlTimer)
  _hlTimer = setTimeout(() => {
    if (highlightedDeviceId.value === d.id) highlightedDeviceId.value = null
  }, 5000)
  // 4. 关搜索面板
  closeSearchPanel()
}
// v-click-outside 指令: 点搜索域外关面板
const vClickOutside = {
  mounted(el, binding) {
    el.__co_handler = (ev) => { if (!el.contains(ev.target)) binding.value() }
    document.addEventListener('click', el.__co_handler, true)
  },
  unmounted(el) { document.removeEventListener('click', el.__co_handler, true) },
}

function exit() {
  // Sprint 1.5 embed: 嵌入模式下 emit('exit') 让父组件切回 outdoor; 独立模式仍走原路由
  if (props.embedded) {
    emit('exit')
    return
  }
  router.push(`/overview-screen?project_id=${projectId.value || 1}`)
}

function onKey(e) {
  if (e.key === 'Escape') exit()
}

// P1_LAYOUT_REFLOW: 室外地图 staticmap 背景 URL
const AMAP_KEY = 'dbabe7d0f6436daec6a6a8e398b61432'
const bgMapUrl = computed(() => {
  const a = currentArea.value
  if (!a?.center_lng || !a?.center_lat) return null
  // 大尺寸 PNG + dark style + 18 zoom 给模糊留细节
  const w = Math.min(2048, Math.round((window.innerWidth || 1920) * 0.6))
  const h = Math.min(2048, Math.round((window.innerHeight || 1080) * 0.6))
  return `https://restapi.amap.com/v3/staticmap?key=${AMAP_KEY}&location=${a.center_lng},${a.center_lat}&zoom=17&size=${w}*${h}&style=8&traffic=0`
})

// S7.C 室内集成: 单击 marker 弹设备详情面板 (右栏内容切换)
const selectedDeviceId = ref(null)
const selectedDeviceData = computed(() =>
  selectedDeviceId.value ? floorDevices.value.find(d => d.id === selectedDeviceId.value) || null : null
)
function onMarkerClick(d) {
  selectedDeviceId.value = d.id
  highlightedDeviceId.value = d.id  // 顺便高亮 marker 5s 视觉反馈
  setTimeout(() => {
    if (highlightedDeviceId.value === d.id) highlightedDeviceId.value = null
  }, 5000)
}

// S7.D: URL ?device_id 反查 area+floor 自动切并选中 marker
async function tryFocusDeviceFromQuery() {
  if (!focusDeviceId.value) return
  try {
    const dev = await api.get(`/api/devices/${focusDeviceId.value}`)
    if (dev?.area_id) {
      const area = areas.value.find(a => a.id === dev.area_id)
      if (area && area.id !== currentArea.value?.id) currentArea.value = area
    }
    if (dev?.floor_id) {
      const floor = (currentArea.value?.floors || []).find(f => f.id === dev.floor_id)
      if (floor && floor.id !== currentFloor.value?.id) selectFloor(floor)
    }
    // 等 floorDevices 加载完 (watch currentFloor.id 异步触发 loadFloorDevices)
    for (let i = 0; i < 40; i++) {
      const found = floorDevices.value.find(d => d.id === focusDeviceId.value)
      if (found) {
        onMarkerClick(found)
        return
      }
      await new Promise(r => setTimeout(r, 200))
    }
    console.warn('[Indoor] focus device: device not on any loaded floor', focusDeviceId.value)
  } catch (e) {
    console.warn('[Indoor] focus device failed:', e)
  }
}
function closeDetail() { selectedDeviceId.value = null }

// S6.B 跨层关联设备 (plan §8.5): map of device_id → { cross_count, related[] }
const crossFloorMap = ref({})
const crossPopoverDeviceId = ref(null)
async function loadCrossFloorDevices() {
  if (!currentFloor.value?.id) { crossFloorMap.value = {}; return }
  try {
    const res = await api.get(`/api/floors/${currentFloor.value.id}/cross-floor-devices`)
    const map = {}
    for (const item of res?.items || []) map[item.device_id] = item
    crossFloorMap.value = map
  } catch (e) {
    console.warn('[Indoor] cross-floor-devices error', e)
    crossFloorMap.value = {}
  }
}
function openCrossPopover(d) { crossPopoverDeviceId.value = d.id }
function closeCrossPopover() { crossPopoverDeviceId.value = null }
const crossPopoverData = computed(() =>
  crossPopoverDeviceId.value ? crossFloorMap.value[crossPopoverDeviceId.value] : null
)
const crossPopoverDeviceName = computed(() => {
  const id = crossPopoverDeviceId.value
  if (!id) return ''
  const dev = floorDevices.value.find(d => d.id === id)
  return dev?.name || `设备 #${id}`
})
async function jumpToCrossFloor(item) {
  const targetArea = areas.value.find(a => (a.floors || []).some(f => f.id === item.floor_id))
  if (!targetArea) {
    console.warn('[Indoor] jumpToCrossFloor: area not found for floor', item.floor_id)
    return
  }
  const targetFloor = (targetArea.floors || []).find(f => f.id === item.floor_id)
  if (!targetFloor) return
  if (targetArea.id !== currentArea.value?.id) currentArea.value = targetArea
  selectFloor(targetFloor)
  await new Promise(r => setTimeout(r, 300))
  highlightedDeviceId.value = item.device_id
  setTimeout(() => {
    if (highlightedDeviceId.value === item.device_id) highlightedDeviceId.value = null
  }, 5000)
  closeCrossPopover()
}

// T4B_DEVICES_LAYER: 楼层切换时拉得 floor 图内设备
//   floorPersons 现为 computed (元数据 × 实时位置 × 楼层), 不再随楼层手动重置; 仅人员元数据按需刷新.
watch(() => currentFloor.value?.id, (id) => {
  if (id) { loadFloorDevices(); loadPersonnelMeta(); loadCrossFloorDevices(); loadFloorLandmarks() }
  else { floorDevices.value = []; crossFloorMap.value = {}; floorLandmarks.value = [] }
})

// 2026-06-02 LIVE_SSE: hover 防呆 — 当 floorPersons 成员变化 (有人进/出本楼层) 时, 若不靠鼠标移动,
//   原 hoverTip 可能指向已离开的人 / 已占用或刚空出的信标, 直接清掉避免 stale.
watch(() => floorPersons.value.map(p => p.id).join(','), () => { hideTip() })

// ===== SSE 接入 (与 RealtimePositioning 同一 service, 实时驱动 livePosByDevice) =====
let _sseHandle = null
async function startLiveStream() {
  const pid = projectId.value
  if (!pid) return
  // 先用 snapshot 一次性 seed (避免首帧空)
  try {
    const snap = await positionsService.getSnapshot(pid)
    for (const it of (snap?.items || [])) _ingestLiveItem(it)
  } catch (e) {
    console.warn('[Indoor] positions snapshot failed', e)
  }
  // 再开 SSE 持续合并
  try {
    _sseHandle = positionsService.streamPositions(pid, {
      onUpdate: ({ items }) => {
        for (const it of (items || [])) _ingestLiveItem(it)
      },
      onLost: ({ device_id, last_known }) => {
        // 标记失联: 保留最后位置但 is_stale=true (若有室内位置), 否则移除
        const li = last_known && last_known.indoor
        if (li && last_known.mode === 'indoor' && li.floor_id != null) {
          livePosByDevice[device_id] = {
            area_id: li.area_id ?? null,
            floor_id: li.floor_id,
            indoor_pos_x: li.x ?? null,
            indoor_pos_y: li.y ?? null,
            nearest_beacon_id: li.nearest_beacon_id ?? null,
            accuracy_m: (last_known && last_known.accuracy_m) ?? null,
            mode: 'indoor',
            is_stale: true,
          }
        } else if (livePosByDevice[device_id]) {
          delete livePosByDevice[device_id]
        }
      },
      onError: () => { /* EventSource 自动重连, 不额外处理 */ },
    })
  } catch (e) {
    console.warn('[Indoor] streamPositions failed', e)
  }
}
onMounted(() => {
  document.title = '室内楼层模式 — NETFLEX'
  // P3: 全局 mousemove/mouseup 保证拖拽不闠黑; wheel 挂在 centerEl，同步禁默
  document.addEventListener('mousemove', onMouseMoveGlobal)
  document.addEventListener('mouseup', onMouseUpGlobal)
  watchEffect(_bindWheel)
  // 5.13: 加载该项目的聚合配置 (与 FloorCalibrationView 同步)
  clusterStore.load(projectId.value)
  loadProject()
  loadAreas().then(() => {
    // S7.D: areas 加载完才反查 device.area_id 选 area+floor
    if (focusDeviceId.value) tryFocusDeviceFromQuery()
  })
  // T6_FLOOR_BADGES: 拉楼层角标 + 30s polling
  loadFloorBadges()
  _badgeTimer = setInterval(loadFloorBadges, 30000)
  // 2026-06-02 LIVE_SSE: 人员元数据先拉一次, 位置由 SSE 实时驱动 (替代原 5s 轮询)
  loadPersonnelMeta()
  startLiveStream()
  window.addEventListener('keydown', onKey)
})
// projectId 异步就绪后再开流 (内嵌时 props.projectId 可能稍晚到)
watch(projectId, (pid, old) => {
  if (pid && !_sseHandle) startLiveStream()
})
// 5.13: 项目切换时同步重新加载聚合配置
watch(projectId, (pid) => { clusterStore.load(pid) })
onUnmounted(() => {
  window.removeEventListener('keydown', onKey)
  if (_badgeTimer) clearInterval(_badgeTimer)
  if (_sseHandle) { try { _sseHandle.close() } catch (_) {} _sseHandle = null }
  document.removeEventListener('mousemove', onMouseMoveGlobal)
  document.removeEventListener('mouseup', onMouseUpGlobal)
  if (_wheelTarget) { _wheelTarget.removeEventListener('wheel', onWheel); _wheelTarget = null }
  if (_hoverRaf) cancelAnimationFrame(_hoverRaf)
})
</script>

<style scoped>
/* P1_LAYOUT_REFLOW: 全屏布局 + 室外地图背景 */
.indoor-screen {
  /* Sprint 1.5 embed 改: 原 position:fixed inset:0 + 100vw/100vh 是全屏页设计 (跟 NETFLEX 主侧栏会覆盖);
     嵌入 RealtimePositioning 时改为相对父容器, 占满父容器 (flex:1 让 .realtime-positioning flex column 内填满高度) */
  position: relative;
  width: 100%;
  flex: 1;
  min-height: 0;  /* flex item with overflow 需要 min-height:0 否则可能撑大 */
  color: var(--lmg-text-primary);
  display: flex; flex-direction: column;
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
  overflow: hidden;
  background: #f0f4f8;
}
/* P1_FIX_LEFT_HEADER: 背景明亮化 - 模糊减轻, 亮度提高 */
.bg-map { display: none; }
.bg-overlay { display: none; }
@keyframes bg-map-in {
  from { opacity: 0; transform: scale(1.05); }
  to   { opacity: 1; transform: scale(1); }
}
/* T1.1: 入场动画 (不再需 indoor-topbar) */
.indoor-left { animation: left-slide 0.7s cubic-bezier(0.4, 0, 0.2, 1) 0.15s backwards; }
.indoor-right { animation: right-slide 0.7s cubic-bezier(0.4, 0, 0.2, 1) 0.15s backwards; }
.center-floor, .center-state { animation: floor-enter 0.9s cubic-bezier(0.4, 0, 0.2, 1) 0.3s backwards; }
@keyframes left-slide {
  from { opacity: 0; transform: translateX(-40px); }
  to   { opacity: 1; transform: translateX(0); }
}
@keyframes right-slide {
  from { opacity: 0; transform: translateX(40px); }
  to   { opacity: 1; transform: translateX(0); }
}
@keyframes floor-enter {
  from { opacity: 0; transform: scale(1.04); }
  to   { opacity: 1; transform: scale(1); }
}
/* P1_FIX_LEFT_HEADER: 左栏顶部搜索 + 退出 */
.left-header {
  display: flex; align-items: stretch; gap: 8px;
  margin-bottom: 18px;
  padding-bottom: 14px;
  border-bottom: 1px solid rgba(15, 23, 42, 0.06);
}
.left-header .indoor-search { flex: 1; min-width: 0; }
/* P1_SEARCH_REBUILD: 完整搜索框 + 下拉样式 (从 T5 恢复, 适配左栏环境) */
.indoor-search {
  position: relative;
  display: flex; align-items: center; gap: 8px;
  background: rgba(255, 255, 255, 0.72);
  border: 1px solid rgba(15, 23, 42, 0.08);
  border-radius: 10px;
  padding: 0 12px;
  transition: border-color 0.18s, background 0.18s;
}
.indoor-search.active {
  border-color: rgba(6, 182, 212, 0.55);
  background: rgba(6, 182, 212, 0.08);
}
.search-icon { color: var(--lmg-text-muted); flex-shrink: 0; }
.indoor-search.active .search-icon { color: #67e8f9; }
.indoor-search input {
  flex: 1; min-width: 0;
  padding: 9px 0; font-size: 13px;
  background: transparent !important;
  border: none; outline: none;
  color: var(--lmg-text-primary);
  -webkit-appearance: none; appearance: none;
  box-shadow: none;
}
.indoor-search input::placeholder { color: var(--lmg-text-muted); }
.indoor-search input:focus { outline: none; }
.indoor-search input:-webkit-autofill,
.indoor-search input:-webkit-autofill:hover,
.indoor-search input:-webkit-autofill:focus {
  -webkit-text-fill-color: var(--lmg-text-primary);
  -webkit-box-shadow: 0 0 0 100px rgba(255, 255, 255, 0.85) inset;
  transition: background-color 9999s;
}
.search-clear {
  background: rgba(15, 23, 42, 0.05);
  border: none; padding: 4px;
  border-radius: 6px;
  color: var(--lmg-text-muted); cursor: pointer;
  display: flex; align-items: center; justify-content: center;
  flex-shrink: 0;
}
.search-clear:hover { background: rgba(239, 68, 68, 0.2); color: #fca5a5; }
/* SEARCH_SCROLLBAR_GLASS: 下拉滚动条同分类列表风格 */
.search-dropdown {
  position: absolute; top: calc(100% + 8px); left: 0; right: 0;
  max-height: 380px; overflow-y: auto;
  scrollbar-width: thin;
  scrollbar-color: rgba(6, 182, 212, 0.35) transparent;
  background: rgba(255, 255, 255, 0.92);
  backdrop-filter: blur(24px) saturate(180%);
  -webkit-backdrop-filter: blur(24px) saturate(180%);
  border: 1px solid rgba(15, 23, 42, 0.08);
  border-radius: 12px;
  box-shadow: 0 16px 48px rgba(8, 15, 40, 0.12);
  padding: 6px;
  z-index: 1000;
  animation: search-drop-in 0.18s cubic-bezier(0.4, 0, 0.2, 1);
}
.search-dropdown::-webkit-scrollbar { width: 4px; }
.search-dropdown::-webkit-scrollbar-track { background: transparent; }
.search-dropdown::-webkit-scrollbar-thumb {
  background: rgba(6, 182, 212, 0.32);
  border-radius: 2px;
}
.search-dropdown::-webkit-scrollbar-thumb:hover {
  background: rgba(6, 182, 212, 0.6);
}
@keyframes search-drop-in {
  from { opacity: 0; transform: translateY(-6px); }
  to   { opacity: 1; transform: translateY(0); }
}
.search-item {
  display: flex; align-items: center; gap: 12px;
  padding: 10px 12px; cursor: pointer;
  border-radius: 8px;
  transition: background 0.15s, transform 0.15s;
}
.search-item:hover {
  background: rgba(6, 182, 212, 0.12);
  transform: translateX(3px);
}
.search-item-cap {
  width: 9px; height: 9px; border-radius: 50%;
  background: var(--mk-color);
  box-shadow: 0 0 8px var(--mk-color);
  flex-shrink: 0;
}
.search-item-main { flex: 1; min-width: 0; }
.search-item-name {
  font-size: 13px; color: var(--lmg-text-primary); font-weight: 500;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}
.search-item-meta {
  font-size: 11px; color: var(--lmg-text-muted); margin-top: 2px;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}
.search-item-tag {
  font-size: 10px; padding: 3px 10px;
  border-radius: 999px;
  background: rgba(6, 182, 212, 0.12);
  border: 1px solid rgba(6, 182, 212, 0.3);
  color: #67e8f9; flex-shrink: 0;
}
.search-empty {
  padding: 24px; text-align: center;
  color: var(--lmg-text-muted); font-size: 12px;
}
.lh-exit {
  display: flex; align-items: center; justify-content: center;
  width: 38px; flex-shrink: 0;
  background: rgba(239, 68, 68, 0.12);
  border: 1px solid rgba(239, 68, 68, 0.3);
  border-radius: 10px; color: #fca5a5; cursor: pointer;
  transition: background 0.18s, border-color 0.18s;
}
.lh-exit:hover {
  background: rgba(239, 68, 68, 0.22);
  border-color: rgba(239, 68, 68, 0.5);
}
.indoor-body {
  flex: 1; display: flex; min-height: 0; gap: 14px; padding: 14px;
}
/* T2 + P1_COLLAPSE_SCROLL: 玻璃栏, 左栏 flex column 内分滚, 右栏暂留整滚 */
.indoor-left, .indoor-right {
  width: calc(20% - 7px); min-width: 280px; padding: 18px;
  display: flex; flex-direction: column;
  background: linear-gradient(135deg, rgba(255, 255, 255, 0.72), rgba(255, 255, 255, 0.58));
  backdrop-filter: blur(22px) saturate(160%);
  -webkit-backdrop-filter: blur(22px) saturate(160%);
  border: 1px solid rgba(15, 23, 42, 0.06);
  border-radius: 16px;
  box-shadow:
    inset 0 1px 0 rgba(15, 23, 42, 0.06),
    0 12px 36px rgba(8, 15, 40, 0.08);
  transition: width 0.3s cubic-bezier(0.4, 0, 0.2, 1);
}
/* 5.13: 选中设备进详情态时, 右栏加宽 (20% -> 36%), 给堆叠时序图足够宽度 */
.indoor-right.with-detail {
  width: calc(36% - 7px);
  min-width: 460px;
}

/* S7.C 室内集成 — 详情面板填满右栏 + 顶部返回按钮 */
.ddp-back-bar {
  margin-bottom: 10px;
  flex-shrink: 0;
}
.ddp-back-btn {
  display: inline-flex; align-items: center; gap: 4px;
  padding: 4px 10px;
  background: rgba(15, 23, 42, 0.04);
  border: 1px solid rgba(15, 23, 42, 0.08);
  color: var(--lmg-text-muted);
  font-size: 12px; cursor: pointer;
  border-radius: 6px;
  font-family: inherit;
  transition: all 0.15s;
}
.ddp-back-btn:hover {
  background: rgba(6,182,212,0.12);
  color: #06b6d4;
  border-color: rgba(6,182,212,0.3);
}
.ddp-in-right {
  flex: 1 1 auto;
  min-height: 0;
}
/* P1_COLLAPSE_SCROLL: section 标题折叠指示 + 内容区独立滚 */
.left-section {
  display: flex; flex-direction: column;
  flex-shrink: 0;
  margin-bottom: 14px;
  min-height: 0;
}
.left-section.floors-section {
  flex: 1; min-height: 120px;  /* 楼层占剩余空间 */
  margin-bottom: 0;
}
.left-section.collapsed { flex: 0 0 auto; }
.left-title {
  display: flex; align-items: center; justify-content: space-between;
  cursor: pointer;
  user-select: none;
  transition: color 0.18s;
}
.left-title:hover { color: #67e8f9; }
.sec-toggle {
  color: var(--lmg-text-muted);
  transition: transform 0.2s cubic-bezier(0.4, 0, 0.2, 1), color 0.18s;
}
.left-title:hover .sec-toggle { color: #67e8f9; }
.sec-toggle.rotated { transform: rotate(-90deg); }
.area-tree, .floor-list, .use-type-grid {
  overflow-y: auto; overflow-x: hidden;
  min-height: 0;
  padding-right: 4px;
  scrollbar-width: thin;
  scrollbar-color: rgba(6, 182, 212, 0.35) transparent;
}
.area-tree { max-height: 220px; }
.use-type-grid { max-height: 200px; }
.floor-list { flex: 1; }
.area-tree::-webkit-scrollbar,
.floor-list::-webkit-scrollbar,
.use-type-grid::-webkit-scrollbar { width: 4px; }
.area-tree::-webkit-scrollbar-track,
.floor-list::-webkit-scrollbar-track,
.use-type-grid::-webkit-scrollbar-track { background: transparent; }
.area-tree::-webkit-scrollbar-thumb,
.floor-list::-webkit-scrollbar-thumb,
.use-type-grid::-webkit-scrollbar-thumb {
  background: rgba(6, 182, 212, 0.32);
  border-radius: 2px;
}
.area-tree::-webkit-scrollbar-thumb:hover,
.floor-list::-webkit-scrollbar-thumb:hover,
.use-type-grid::-webkit-scrollbar-thumb:hover {
  background: rgba(6, 182, 212, 0.6);
}
.indoor-center {
  flex: 1; position: relative; overflow: hidden;
  border-radius: 16px;
  background: linear-gradient(135deg, rgba(255, 255, 255, 0.025), rgba(255, 255, 255, 0.005));
  backdrop-filter: blur(10px);
  -webkit-backdrop-filter: blur(10px);
  border: 1px solid rgba(15, 23, 42, 0.05);
  box-shadow: inset 0 1px 0 rgba(15, 23, 42, 0.04);
}

.left-section { margin-bottom: 24px; }
.left-title {
  font-size: 12px; font-weight: 600; color: #06b6d4; text-transform: uppercase;
  letter-spacing: 1px; margin-bottom: 10px;
  padding-bottom: 6px; border-bottom: 1px solid rgba(6,182,212,0.2);
}
.area-tree, .floor-list { display: flex; flex-direction: column; gap: 4px; }
.area-item, .floor-item {
  display: flex; align-items: center; justify-content: space-between;
  padding: 10px 14px; font-size: 13px;
  background: rgba(255, 255, 255, 0.015);
  border: 1px solid rgba(255, 255, 255, 0.04); border-radius: 10px;
  cursor: pointer;
  transition: transform 0.18s cubic-bezier(0.4, 0, 0.2, 1),
              background 0.18s, border-color 0.18s, box-shadow 0.18s;
}
.area-item:hover, .floor-item:hover {
  background: rgba(6, 182, 212, 0.08);
  border-color: rgba(6, 182, 212, 0.3);
  transform: translateX(3px);
}
.area-item.active, .floor-item.active {
  background: linear-gradient(90deg, rgba(6, 182, 212, 0.28), rgba(6, 182, 212, 0.08));
  border-color: rgba(6, 182, 212, 0.6); color: #67e8f9;
  box-shadow:
    0 0 16px rgba(6, 182, 212, 0.25),
    inset 0 1px 0 rgba(15, 23, 42, 0.06);
}
.area-meta { font-size: 11px; color: var(--lmg-text-muted); }
.floor-num { font-weight: 600; }
.floor-badge {
  font-size: 10px; padding: 2px 6px; border-radius: 4px;
  background: rgba(6,182,212,0.2); color: #06b6d4;
}
.placeholder-hint, .placeholder { color: var(--lmg-text-muted); font-size: 12px; padding: 12px; }

/* === S6.A 楼栋迷你视图 (plan §8.3) — 中央左下角浮起版 ===
   普通建筑 (6~30 层): 100×400px 紧凑显示, 显示楼层号
   超高层 (>30 层): 拉满中央高度 (max 70vh), 不显示楼层号 */
.building-mini-floating {
  position: absolute;
  left: 18px;
  bottom: 18px;
  width: 96px;
  max-height: 70vh;
  display: flex; flex-direction: column;
  background: rgba(255, 255, 255, 0.88);
  backdrop-filter: blur(12px);
  border: 1px solid rgba(6,182,212,0.20);
  border-radius: 10px;
  box-shadow: 0 8px 24px rgba(8, 15, 40, 0.12);
  z-index: 30;
  overflow: hidden;
  pointer-events: auto;
}
/* 5.13: 头部改两行 — 标题居中横排 ("楼栋视图" 4 字一行), 下方 "N 层" + 收起按钮 居中并排 */
.bm-head {
  display: flex; flex-direction: column; align-items: center;
  gap: 4px;
  padding: 8px 6px;
  background: rgba(6, 182, 212, 0.08);
  border-bottom: 1px solid rgba(15, 23, 42, 0.05);
  font-size: 11px;
  flex-shrink: 0;
}
.bm-head-title {
  color: var(--lmg-text-primary); font-weight: 600; letter-spacing: 1px;
  font-size: 12px;
  white-space: nowrap;
  text-align: center;
}
.bm-head-bottom {
  display: flex; align-items: center; gap: 6px;
}
.bm-head-count {
  font-size: 10px; color: var(--lmg-text-muted);
  padding: 1px 5px;
  background: rgba(15, 23, 42, 0.04);
  border-radius: 3px;
}
.bm-head-toggle {
  background: none; border: none; color: var(--lmg-text-muted);
  cursor: pointer; padding: 0; line-height: 1;
  display: flex; align-items: center;
  transition: color 0.15s;
}
.bm-head-toggle:hover { color: #67e8f9; }
.bm-head-toggle .rotated { transform: rotate(-90deg); transition: transform 0.2s; }

.bm-stack {
  flex: 1 1 auto;
  display: flex; flex-direction: column;
  gap: 1px;
  padding: 6px 6px;
  min-height: 200px;
  overflow: hidden;
}
.bm-floor {
  position: relative;
  display: flex; align-items: center; justify-content: center;
  min-height: 6px;
  background: rgba(148,163,184,0.16);
  cursor: pointer;
  border-radius: 2px;
  transition: filter 0.15s, transform 0.15s;
  overflow: hidden;
}
.bm-floor:hover {
  filter: brightness(1.4);
  transform: scaleX(1.06);
  z-index: 2;
}
.bm-floor-num {
  font-size: 10px;
  color: rgba(255,255,255,0.92);
  font-weight: 600;
  text-shadow: 0 1px 2px rgba(0,0,0,0.6);
  letter-spacing: 0.3px;
  pointer-events: none;
}
/* 5.13: 底色改用业态色 (inline :style 给出, 见 buildingMiniFloors._useTypeColor)
   alarm 仍用呼吸动画区分, 但不再覆盖底色; empty (无业态) 自动 fallback 中性灰 */
.bm-floor.bm-status-alarm {
  animation: bm-pulse 1.4s ease-in-out infinite;
  box-shadow: 0 0 8px rgba(239,68,68,0.55);
}
.bm-floor.bm-status-empty .bm-floor-num { color: rgba(203,213,225,0.85); text-shadow: none; }
.bm-floor.active {
  box-shadow: inset 0 0 0 1.5px #06b6d4, 0 0 10px rgba(6,182,212,0.55);
  z-index: 3;
}
.bm-floor.active::after {
  content: '';
  position: absolute;
  right: -8px;
  top: 50%;
  width: 0; height: 0;
  transform: translateY(-50%);
  border: 5px solid transparent;
  border-right-color: #06b6d4;
}
@keyframes bm-pulse {
  0%, 100% { opacity: 1; }
  50%      { opacity: 0.55; }
}

/* 2026-06-01 v2 楼栋视图: 业态段竖向堆叠 + hover 弹层. 左下角, 高度自适应段数 */
.bv2 {
  position: absolute;
  bottom: 16px;         /* ② 放左下角; left 由 :style 动态给 (收起 16 / 展开 388) */
  z-index: 40;
  pointer-events: auto;
}
.bv2-rail {
  width: 132px;         /* ① 加宽以容纳完整业态名 (如"大堂/公共区域") */
  display: flex; flex-direction: column;
  gap: 3px;
  padding: 5px;
  background: rgba(255,255,255,0.92);
  backdrop-filter: blur(10px);
  border: 1px solid rgba(15,23,42,0.10);
  border-radius: 8px;
  box-shadow: 0 6px 18px rgba(8,15,40,0.12);
}
/* 业态段条: 横向 + 业态实色 + 白字 + 告警点; 高度固定 (随段数增高) */
.bv2-seg {
  position: relative;
  display: flex; align-items: center; gap: 5px;
  height: 30px; padding: 0 8px;
  border-radius: 5px;
  cursor: pointer;
  background: var(--seg-color);
  transition: filter 0.12s, transform 0.12s;
}
.bv2-seg:hover, .bv2-seg.active { filter: brightness(1.12); transform: translateX(2px); }
.bv2-seg-name { flex: 1; min-width: 0; font-size: 12px; font-weight: 600; color: #fff; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; text-shadow: 0 1px 2px rgba(0,0,0,0.35); }
.bv2-seg-range { flex-shrink: 0; font-size: 9px; color: rgba(255,255,255,0.88); white-space: nowrap; text-shadow: 0 1px 2px rgba(0,0,0,0.3); }
/* 告警固定列: 始终占位 → 各业态条的告警图标垂直对齐 */
.bv2-seg-alarm-slot { width: 10px; flex-shrink: 0; display: flex; align-items: center; justify-content: center; }
.bv2-seg-alarm {
  width: 6px; height: 6px; border-radius: 50%;
  background: #ef4444; box-shadow: 0 0 5px rgba(239,68,68,0.8);
  animation: bv2-alarm 1.2s infinite;
}
@keyframes bv2-alarm { 0%,100%{opacity:1} 50%{opacity:0.4} }

/* 弹层: 绝对定位在 rail 右侧, ③ 底部锚定 rail 底部, 向上长, 最大高到人员列表顶部 (72) */
.bv2-popup {
  position: absolute;
  left: 138px;         /* rail 132 + 6 */
  bottom: 0;           /* 底部与业态条模块对齐 */
  width: 168px;
  max-height: calc(100vh - 88px);   /* ③ 业态条底部(bottom16) 到 人员列表顶(72) */
  display: flex; flex-direction: column;
  background: rgba(255,255,255,0.97);
  backdrop-filter: blur(12px);
  border: 1px solid rgba(15,23,42,0.10);
  border-left: 3px solid var(--seg-color);   /* ④ 关联: 弹层左边框 = 业态色 */
  border-radius: 8px;
  box-shadow: 0 8px 24px rgba(8,15,40,0.16);
  overflow: hidden;
}
.bv2-popup-head {
  display: flex; align-items: center; gap: 6px;
  padding: 0 10px; height: 30px; font-size: 12px; font-weight: 600;
  color: #0f172a;
  border-bottom: 1px solid rgba(15,23,42,0.06);
  flex-shrink: 0;
}
.bv2-popup-dot { width: 8px; height: 8px; border-radius: 50%; background: var(--seg-color); }
.bv2-popup-range { font-size: 9px; color: #94a3b8; margin-left: auto; font-weight: 500; }
.bv2-popup-list { flex: 1 1 auto; overflow-y: auto; padding: 4px 0; }
/* ③ 滚动条样式与卡片一致 (cyan 细条) */
.bv2-popup-list::-webkit-scrollbar { width: 5px; }
.bv2-popup-list::-webkit-scrollbar-track { background: transparent; }
.bv2-popup-list::-webkit-scrollbar-thumb { background: rgba(6,182,212,0.35); border-radius: 3px; }
.bv2-popup-list::-webkit-scrollbar-thumb:hover { background: rgba(6,182,212,0.6); }
.bv2-pf {
  display: flex; align-items: center; gap: 6px;
  height: 30px; padding: 0 10px; cursor: pointer;   /* ③ 行高 = 业态条高 */
  font-size: 11px; color: #0f172a;
}
.bv2-pf:hover { background: rgba(6,182,212,0.08); }
.bv2-pf.active { background: rgba(6,182,212,0.16); font-weight: 600; }
.bv2-pf-num { width: 32px; flex-shrink: 0; }
.bv2-pf-dot { width: 6px; height: 6px; border-radius: 50%; flex-shrink: 0; }
.bv2-pf-dot.st-alarm { background: #ef4444; }
.bv2-pf-dot.st-normal { background: #10b981; }
.bv2-pf-dot.st-empty { background: #cbd5e1; }
.bv2-pf-counts { margin-left: auto; display: flex; gap: 5px; font-size: 10px; color: #64748b; }
.bv2-pf-counts .cnt-person { color: #0891b2; }
.bv2-pf-counts .cnt-alarm { color: #ef4444; font-weight: 600; }

/* ⑦ 右侧人员设备面板: 收起展开球 + 收起按钮 (floating) */
.indoor-screen.indoor-floating .bv-right-fab {
  position: absolute;
  top: 72px; right: 16px;
  width: 44px; height: 44px; border-radius: 50%;
  border: 1px solid var(--lmg-panel-border);
  background: var(--lmg-panel-bg-strong, rgba(255,255,255,0.96));
  backdrop-filter: blur(12px);
  box-shadow: var(--lmg-panel-shadow);
  color: var(--lmg-text-secondary, #475569);
  cursor: pointer; z-index: 62;
  display: flex; align-items: center; justify-content: center;
  transition: color 0.15s, background 0.15s;
}
.indoor-screen.indoor-floating .bv-right-fab:hover { color: #06b6d4; }
.indoor-screen.indoor-floating .bv-right-collapse {
  position: absolute;
  top: 8px; right: 8px; z-index: 5;   /* ④ 收起按钮在右上角 */
  width: 28px; height: 28px; border-radius: 7px;
  border: 0; background: transparent; cursor: pointer;
  color: var(--lmg-text-secondary, #475569);
  display: inline-flex; align-items: center; justify-content: center;
  transition: background 0.15s, color 0.15s;
}
.indoor-screen.indoor-floating .bv-right-collapse:hover {
  background: var(--lmg-hover-bg, rgba(15,23,42,0.05)); color: #06b6d4;
}

/* T3_USETYPE_GRID: 业态 chip 网格 */
.use-type-grid {
  display: grid; grid-template-columns: 1fr 1fr; gap: 6px;
}
.use-chip {
  display: flex; align-items: center; gap: 8px;
  padding: 8px 10px;
  background: rgba(255, 255, 255, 0.02);
  border: 1px solid rgba(15, 23, 42, 0.04);
  border-radius: 10px;
  cursor: pointer;
  transition: transform 0.18s, background 0.18s, border-color 0.18s, box-shadow 0.18s;
}
.use-chip:hover {
  background: rgba(15, 23, 42, 0.04);
  border-color: var(--ut-color);
  transform: translateY(-1px);
}
.use-chip.active {
  background: color-mix(in srgb, var(--ut-color) 22%, transparent);
  border-color: var(--ut-color);
  box-shadow: 0 0 14px color-mix(in srgb, var(--ut-color) 35%, transparent);
}
.use-chip-bar {
  width: 4px; height: 24px; border-radius: 2px;
  background: var(--ut-color);
  box-shadow: 0 0 8px var(--ut-color);
  flex-shrink: 0;
}
.use-chip-info { flex: 1; min-width: 0; }
.use-chip-name {
  font-size: 12px; font-weight: 500; color: var(--lmg-text-primary);
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}
.use-chip-num { font-size: 10px; color: var(--lmg-text-muted); margin-top: 2px; }
/* 楼层项业态小标 */
.floor-ut {
  font-size: 10px; padding: 2px 7px; border-radius: 6px;
  color: var(--ut-color);
  background: color-mix(in srgb, var(--ut-color) 12%, transparent);
  border: 1px solid color-mix(in srgb, var(--ut-color) 35%, transparent);
  white-space: nowrap;
}
/* hover 业态 chip 联动楼层列表高亮 */
.floor-item.ut-highlight {
  background: rgba(6, 182, 212, 0.10);
  border-color: rgba(6, 182, 212, 0.35);
  transform: translateX(2px);
}
/* P2_FLOOR_GRID_ALIGN: 楼层列表 5 列 grid 对齐 */
.floor-item {
  display: grid;
  grid-template-columns: minmax(32px, 1fr) 36px 24px 38px 38px;
  align-items: center;
  column-gap: 5px;
  padding: 8px 10px;
}
.fl-num {
  font-size: 12px; font-weight: 700;
  text-align: left;
  font-variant-numeric: tabular-nums;
}
.fl-cell {
  display: flex; align-items: center; justify-content: flex-end;
  justify-self: end;
  font-size: 10px;
  white-space: nowrap;
  line-height: 1;
}
.fl-ghost {
  width: 100%; height: 1px; opacity: 0;
}
.fl-basis {
  padding: 2px 5px;
  border-radius: 5px;
  background: rgba(6, 182, 212, 0.18);
  color: #67e8f9;
  border: 1px solid rgba(6, 182, 212, 0.45);
  font-size: 10px;
}
.fl-ut {
  width: 22px; height: 18px;
  display: flex; align-items: center; justify-content: center;
  border-radius: 5px;
  font-size: 11px; font-weight: 600;
  color: var(--ut-color);
  background: color-mix(in srgb, var(--ut-color) 16%, transparent);
  border: 1px solid color-mix(in srgb, var(--ut-color) 40%, transparent);
}
.fl-stat {
  gap: 3px;
  font-variant-numeric: tabular-nums;
  font-weight: 600;
}
.fl-stat svg { opacity: 0.7; flex-shrink: 0; }
.fl-dev    { color: #67e8f9; }
.fl-person { color: #fcd34d; }
.floor-item.active .fl-dev    { color: #a5f3fc; }
.floor-item.active .fl-person { color: #fde68a; }
.center-state {
  position: absolute; inset: 0;
  display: flex; flex-direction: column; align-items: center; justify-content: center;
  color: var(--lmg-text-muted); gap: 12px;
}
.state-icon { opacity: 0.5; }
.center-floor { position: absolute; inset: 0; padding: 28px; }
/* T4_FLOORPLAN_3D + T4B_DEVICES_LAYER: 图纸舞台 + 3D + 设备 marker */
.floor-stage {
  position: absolute; inset: 28px 28px 70px 28px;
  display: flex; align-items: center; justify-content: center;
  perspective: 1800px;
  transform-style: preserve-3d;
}
/* P3D_MARKER_PIN: orbit (rotation) + board (pan/zoom), 全部 preserve-3d */
.floor-orbit {
  position: absolute; inset: 0;
  display: flex; align-items: center; justify-content: center;
  transform-origin: center center;
  transform-style: preserve-3d;
  transition: transform 0.5s cubic-bezier(0.4, 0, 0.2, 1);
  /* pointer-events: auto (5.13 修): 透视模式下 3D + preserve-3d hit-test 看到祖先 none 会跳过整个 subtree, 导致 marker / cf-badge click 失效 */
  pointer-events: auto;
}
.floor-orbit.interacting {
  transition: none;
  /* 矢量保真档 2: 仅交互态启用 will-change, 静态展示保留矢量重绘 */
  will-change: transform;
}
.floor-board {
  position: relative;
  max-width: 100%; max-height: 100%;
  display: inline-block;
  transform-origin: center center;
  transform-style: preserve-3d;
  transition: transform 0.5s cubic-bezier(0.4, 0, 0.2, 1);
  pointer-events: auto;
  /* 矢量保真档 1: 不加阴影, 楼层图与背景融合 (drop-shadow 跟内容形状贴合, box-shadow 是硬矩形, 视觉不和谐, 索性去除) */
}
.floor-board.interacting {
  transition: none;
  /* 矢量保真档 2: 仅交互态启用 will-change, 静态展示保留矢量重绘 */
  will-change: transform;
}
/* filter 移到 img: 叶节点, 不破坏 preserve-3d */
.markers-layer { transform-style: preserve-3d; }
.dev-marker { transform-style: preserve-3d; }
.center-floor { cursor: grab; user-select: none; }
.center-floor:active { cursor: grabbing; }
/* hover 到 marker 时光标变指示手型 (3D 下原生 hover 不可靠, 由委托 hover 驱动 .has-marker-hover) */
.indoor-center.has-marker-hover .center-floor { cursor: pointer; }
.floor-img {
  display: block;
  max-width: 100%; max-height: calc(100vh - 240px);
  object-fit: contain;
  user-select: none; pointer-events: none;
  /* 矢量保真档 1: 去 filter:drop-shadow, 阴影改到 .floor-board 的 box-shadow (矩形元素效果近似, 不触发栅格化) */
}
.markers-layer {
  position: absolute; inset: 0;
  pointer-events: none;
}
.dev-marker {
  position: absolute;
  width: 0; height: 0;
  pointer-events: auto;
  cursor: pointer;
  z-index: 1;
  /* 2026-06-01: 反向缩放抵消 board 的 scale(zoom), 让大头针保持固定屏幕尺寸; origin=锚点(针尖) */
  transform: scale(var(--inv-zoom, 1));
  transform-origin: center bottom;
}

/* 2026-06-01: 标识物 marker — 0×0 锚点 + 居中 billboard 内层 (含反向 scale); 纯展示不拦交互 */
.lm-marker {
  position: absolute;
  width: 0; height: 0;
  pointer-events: none;
  z-index: 1;
}
.lm-inner {
  position: absolute;
  left: 0; top: 0;
  display: flex; flex-direction: column; align-items: center;
  gap: 2px;
  pointer-events: auto;   /* 接收 hover 弹气泡 (marker root 仍 none, 不拦地图拖拽) */
  cursor: default;
}
.lm-label {
  font-size: 10px;
  color: #475569;
  background: rgba(255, 255, 255, 0.82);
  padding: 0 5px; border-radius: 6px;
  white-space: nowrap;
  box-shadow: 0 1px 3px rgba(8, 15, 40, 0.12);
  max-width: 96px; overflow: hidden; text-overflow: ellipsis;
}
.lm-fallback {
  width: 30px; height: 30px;
  display: flex; align-items: center; justify-content: center;
  border-radius: 50%;
  background: rgba(148, 163, 184, 0.85); color: #fff;
  font-size: 16px;
}

/* 2026-06-01: 室内 marker 悬浮信息气泡 (Teleport 到 body, fixed 跟随光标) */
.indoor-hover-tip {
  position: fixed;
  z-index: 1200;
  pointer-events: none;
  transform: translate(14px, 14px);
  min-width: 110px; max-width: 240px;
  padding: 8px 11px;
  background: rgba(255, 255, 255, 0.97);
  backdrop-filter: blur(10px); -webkit-backdrop-filter: blur(10px);
  border: 1px solid rgba(15, 23, 42, 0.10);
  border-radius: 9px;
  box-shadow: 0 8px 24px rgba(8, 15, 40, 0.18);
  font-size: 12px; color: #0f172a;
  line-height: 1.4;
}
.indoor-hover-tip .iht-title {
  font-weight: 600;
  display: flex; align-items: center; gap: 6px;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}
.indoor-hover-tip .iht-line { font-size: 11px; color: #64748b; margin-top: 3px; }
.indoor-hover-tip .iht-dot { width: 7px; height: 7px; border-radius: 50%; flex-shrink: 0; }
.indoor-hover-tip .iht-dot.st-online   { background: #06b6d4; box-shadow: 0 0 5px rgba(6,182,212,0.7); }
.indoor-hover-tip .iht-dot.st-alarm    { background: #ef4444; box-shadow: 0 0 5px rgba(239,68,68,0.7); }
.indoor-hover-tip .iht-dot.st-offline  { background: #94a3b8; }
.indoor-hover-tip .iht-dot.st-person   { background: #f59e0b; box-shadow: 0 0 5px rgba(245,158,11,0.7); }
.indoor-hover-tip .iht-dot.st-landmark { background: #10b981; box-shadow: 0 0 5px rgba(16,185,129,0.7); }

/* 5.13: 室内聚合 bubble (设备 cyan, 人员 amber) + 蛛网展开 */
.cluster-bubble {
  position: absolute;
  width: 0; height: 0;
  pointer-events: auto;
  cursor: pointer;
  z-index: 3;
}
.cluster-bubble .cluster-inner {
  position: absolute;
  /* 在父级 0×0 锚点处居中: 左上偏 50%, transform 走 inline clusterBillboard (含 translate(-50%, -50%)) */
  left: 0; top: 0;
  width: 48px; height: 48px;
  border-radius: 50%;
  display: flex; align-items: center; justify-content: center;
  font-weight: 700; font-size: 16px;
  color: #fff;
  border: 3px solid rgba(255,255,255,0.9);
  background: rgba(6,182,212,0.85);
  box-shadow: 0 4px 16px rgba(6,182,212,0.55), 0 0 8px rgba(255,255,255,0.18) inset;
  /* pointer-events 必须 auto 才能点 cluster (父级 .cluster-bubble 是 0×0 拿不到 hit), click 仍冒泡到父级 */
  pointer-events: auto;
}
.cluster-bubble.cluster-person .cluster-inner {
  background: rgba(245,158,11,0.92);
  box-shadow: 0 4px 16px rgba(245,158,11,0.55), 0 0 8px rgba(255,255,255,0.18) inset;
}
.cluster-bubble.cluster-expanded .cluster-inner {
  background: rgba(6,182,212,0.55);
  border-color: rgba(255,255,255,0.55);
  box-shadow: 0 0 22px rgba(6,182,212,0.55);
}
.cluster-bubble.cluster-pulse .cluster-inner {
  animation: cluster-pulse-indoor 0.5s ease-out 3;
}
/* 5.13: pulse 期间用 translate(-50%,-50%) 居中 (跟 clusterBillboard 一致), scale 是动画维度 */
@keyframes cluster-pulse-indoor {
  0%   { transform: translate(-50%, -50%) scale(1); box-shadow: 0 4px 16px rgba(6,182,212,0.55); }
  50%  { transform: translate(-50%, -50%) scale(1.45); box-shadow: 0 0 32px rgba(251,191,36,0.95); }
  100% { transform: translate(-50%, -50%) scale(1); box-shadow: 0 4px 16px rgba(6,182,212,0.55); }
}
/* 2026-06-01: 聚合态快速定位 → 在 bubble 锚点扩散水波纹环 (跟单 marker 的 is-locate-halo 视觉一致).
   ::before/::after 落在 0×0 bubble 锚点居中, scale-only 动画 (合成器属性, 不触发逐帧重绘). */
.cluster-bubble.cluster-pulse::before,
.cluster-bubble.cluster-pulse::after {
  content: '';
  position: absolute;
  top: 0; left: 0;
  width: 52px; height: 52px;
  margin: -26px 0 0 -26px;
  border-radius: 50%;
  border: 2px solid #06b6d4;
  opacity: 0;
  pointer-events: none;
  z-index: 2;
  animation: cluster-locate-ring 1s ease-out 3 forwards;
  will-change: transform, opacity;
}
.cluster-bubble.cluster-pulse::after { animation-delay: 0.35s; }
.cluster-bubble.cluster-person.cluster-pulse::before,
.cluster-bubble.cluster-person.cluster-pulse::after { border-color: #f59e0b; }
@keyframes cluster-locate-ring {
  0%   { transform: scale(0.45); opacity: 1; }
  50%  { opacity: 0.6; }
  100% { transform: scale(3.4); opacity: 0; }
}
.spider-lines-indoor {
  position: absolute; inset: 0;
  width: 100%; height: 100%;
  pointer-events: none;
  z-index: 2;
}
/* 5.13: 蛛网成员 — 圆形 badge, 视觉中心 = 父级 0×0 锚点 (跟 cluster-bubble 同构) */
.spider-member {
  position: absolute;
  width: 0; height: 0;
  pointer-events: auto;
  cursor: pointer;
  z-index: 5;
}
.spider-member .spider-inner {
  position: absolute;
  left: 0; top: 0;
  width: 38px; height: 38px;
  border-radius: 50%;
  display: flex; align-items: center; justify-content: center;
  font-weight: 700; font-size: 14px;
  color: #fff;
  border: 2px solid rgba(255,255,255,0.85);
  background: rgba(6,182,212,0.92);
  box-shadow: 0 3px 12px rgba(0,0,0,0.5), 0 0 6px rgba(6,182,212,0.45);
  pointer-events: auto;
  /* transform 走 inline clusterBillboard */
}
/* 设备成员按 status 染色 (沿用 dev-marker 配色) */
.spider-member.spider-dev.mk-alarm   .spider-inner { background: rgba(239,68,68,0.95);  box-shadow: 0 3px 12px rgba(0,0,0,0.5), 0 0 10px rgba(239,68,68,0.6); }
.spider-member.spider-dev.mk-offline .spider-inner { background: rgba(148,163,184,0.92); }
.spider-member.spider-dev.mk-online  .spider-inner { background: rgba(6,182,212,0.92); }
.spider-member.spider-person .spider-inner {
  background: rgba(245,158,11,0.95);
  box-shadow: 0 3px 12px rgba(0,0,0,0.5), 0 0 8px rgba(245,158,11,0.55);
}
/* 2026-06-02 MULTI_PERSON_BEACON: spider 人员成员 — 头像填满圆 + 缺省首字 glyph + 圆下姓名标 */
.spider-member.spider-person .spider-inner {
  overflow: hidden;
  padding: 0;
}
.spider-person-avatar {
  width: 100%; height: 100%;
  object-fit: cover;
  border-radius: 50%;
  display: block;
}
.spider-person-glyph {
  font-weight: 700; font-size: 14px; color: #fff;
}
.spider-person-name {
  position: absolute;
  left: 0; top: 24px;          /* 圆 (38px, 锚点居中 → 下沿约 +19px) 之下 */
  transform: translateX(-50%);
  font-size: 10px; line-height: 1.3;
  color: #7c5b00;
  background: rgba(255, 251, 235, 0.94);
  padding: 1px 6px; border-radius: 6px;
  white-space: nowrap;
  box-shadow: 0 1px 3px rgba(8, 15, 40, 0.22);
  max-width: 96px; overflow: hidden; text-overflow: ellipsis;
  pointer-events: auto;
  z-index: 6;
}
.spider-member:hover .spider-inner {
  filter: brightness(1.15);
}
/* 5.13: spider 成员的 ↕N 跨层徽标 — spider-inner 圆 (38px, 居中锚点) 的右上角
   比例放大 + padding 加大, 让数字更醒目, hit 区更大方便鼠标点击 */
.spider-member .cf-badge-spider {
  position: absolute;
  top: -22px;        /* 圆顶 = anchor - 19px, 略往上压一点形成"挂在右上"的视觉 */
  left: 10px;        /* 圆心右偏 (anchor + 10), badge 整体在圆右上角 */
  min-width: 30px;
  height: 22px;
  padding: 0 10px;
  font-size: 13px;
  font-weight: 800;
  border-radius: 12px;
  border: 2px solid rgba(255,255,255,0.45);
  z-index: 6;
}
.spider-member .cf-badge-spider:hover {
  transform: scale(1.1);
}
/* 2026-06-01: 针杆容器 — 线+帽一起 billboard 立起 (capBillboard 走 inline), origin 在地面锚点 */
.dev-pin-stem {
  position: absolute;
  left: 50%; bottom: 0;
  width: 0; height: 0;
  transform-origin: center bottom;
}
/* P3D_MARKER_PIN: cap 悬空地图上方 + line 地面长线 + glow 贴地 */
.dev-pin-cap {
  position: absolute;
  left: 50%; bottom: 62px;
  width: 32px; height: 32px;
  display: flex; align-items: center; justify-content: center;
  background: rgba(255, 255, 255, 0.92);
  border: 2px solid var(--mk-color);
  border-radius: 8px;
  box-shadow:
    0 6px 16px rgba(8, 15, 40, 0.12),
    0 0 14px var(--mk-color);
  color: var(--mk-color);
  font-size: 13px; font-weight: 700;
  transform: translateX(-50%);   /* 原靠 inline capBillboard 居中, 移到 stem 后这里补 */
  transform-origin: center bottom;
  transition: box-shadow 0.15s;
  z-index: 3;
}
.dev-marker:hover .dev-pin-cap {
  box-shadow: 0 8px 20px rgba(0,0,0,.7), 0 0 22px var(--mk-color);
}
.dev-pin-line {
  position: absolute;
  left: 50%; bottom: 6px;
  width: 1.5px; height: 56px;
  transform: translateX(-50%);
  background: linear-gradient(to bottom,
    var(--mk-color) 0%, var(--mk-color) 70%, transparent 100%);
  border-radius: 1px;
  z-index: 2;
}
.dev-pin-glow {
  position: absolute;
  left: 50%; bottom: 0;
  width: 14px; height: 7px;
  transform: translateX(-50%);
  border-radius: 50%;
  background: radial-gradient(ellipse, var(--mk-color) 0%, transparent 70%);
  animation: dev-glow-pulse 1.8s ease-in-out infinite;
  z-index: 1;
}
@keyframes dev-glow-pulse {
  0%, 100% { transform: translateX(-50%) scale(1);   opacity: 0.9; }
  50%      { transform: translateX(-50%) scale(1.5); opacity: 0.4; }
}
.mk-online  { --mk-color: #06b6d4; }
.mk-person  { --mk-color: #fcd34d; }
.mk-offline { --mk-color: var(--lmg-text-muted); }

/* 2026-06-02: 聚焦跟踪人员 — 持久波浪纹 (地面锚点 cyan 扩散环) + cap cyan 高亮 + "跟踪中"角标.
   与户外 rt-marker--primary "跟踪中"呼吸环主题色一致 (cyan #06b6d4). 响应式: 取消聚焦自动消失. */
.mk-person.is-tracking-focus { z-index: 50; }
.mk-person.is-tracking-focus .dev-pin-glow {
  width: 30px; height: 15px;
  background: radial-gradient(ellipse, rgba(6,182,212,0.85) 0%, transparent 70%);
  animation: person-track-ripple 1.3s ease-out infinite;
}
@keyframes person-track-ripple {
  0%   { transform: translateX(-50%) scale(0.6); opacity: 1; }
  100% { transform: translateX(-50%) scale(2.8); opacity: 0; }
}
.mk-person.is-tracking-focus .dev-pin-cap-person {
  border-color: #06b6d4;
  box-shadow: 0 6px 16px rgba(8,15,40,0.18), 0 0 16px rgba(6,182,212,0.9);
}
.mk-person.is-tracking-focus .dev-pin-stem::after {
  content: '跟踪中';
  position: absolute;
  left: 50%; bottom: 44px;          /* 帽 (62px) 之下、线身上, 不压姓名标签 (96px) */
  transform: translateX(-50%);
  background: #06b6d4; color: #fff;
  font-size: 9px; line-height: 1; padding: 2px 5px;
  border-radius: 6px; white-space: nowrap;
  box-shadow: 0 2px 6px rgba(0,0,0,0.25);
  z-index: 4;
}
/* 聚合 bubble / spider 成员里有被聚焦的人 → cyan 描边 */
.cluster-bubble.cluster-person.has-tracking-focus {
  outline: 2px solid #06b6d4; outline-offset: 2px;
  box-shadow: 0 0 0 4px rgba(6,182,212,0.25);
}
.spider-member.spider-person.is-tracking-focus .spider-inner {
  outline: 2px solid #06b6d4; outline-offset: 2px;
  box-shadow: 0 3px 12px rgba(0,0,0,0.4), 0 0 12px rgba(6,182,212,0.9);
}

/* 2026-06-02 OCCUPIED_BEACON: 占用信标的人员 marker — 圆形头像 + 姓名标签 */
.dev-pin-cap-person {
  border-radius: 50%;
  width: 30px; height: 30px;
  overflow: hidden;
  padding: 0;
}
.person-avatar {
  width: 100%; height: 100%;
  object-fit: cover;
  border-radius: 50%;
  display: block;
}
.person-name-label {
  position: absolute;
  left: 50%; bottom: 96px;     /* 帽 (bottom:62px) + 头像高度 之上 */
  transform: translateX(-50%);
  font-size: 10px; line-height: 1.4;
  color: #7c5b00;
  background: rgba(255, 251, 235, 0.92);
  padding: 0 5px; border-radius: 6px;
  white-space: nowrap;
  box-shadow: 0 1px 3px rgba(8, 15, 40, 0.18);
  max-width: 88px; overflow: hidden; text-overflow: ellipsis;
  pointer-events: auto;
  z-index: 4;
}
.dev-marker.is-stale .dev-pin-cap-person { opacity: 0.55; filter: grayscale(0.5); }
.mk-alarm   { --mk-color: #ef4444; }
.mk-alarm .dev-pin-cap {
  animation: alarm-cap-blink 1s ease-in-out infinite;
}
/* T5: 搜索命中高亮 - 放大 + 金色边 + 跳动 */
.dev-marker.highlighted { z-index: 50; }
.dev-marker.highlighted .dev-pin-cap {
  transform: translateX(-50%) scale(1.5);
  border-color: #fbbf24;
  box-shadow:
    0 6px 16px rgba(0, 0, 0, 0.7),
    0 0 24px #fbbf24,
    0 0 48px rgba(251, 191, 36, 0.5);
  color: #fbbf24;
  animation: hl-bounce 0.6s cubic-bezier(0.34, 1.56, 0.64, 1) 2;
}
.dev-marker.highlighted .dev-pin-glow {
  background: radial-gradient(ellipse, #fbbf24 0%, transparent 70%);
}
@keyframes hl-bounce {
  0%, 100% { transform: translateX(-50%) scale(1.5) translateY(0); }
  50%      { transform: translateX(-50%) scale(1.5) translateY(-10px); }
}
@keyframes alarm-cap-blink {
  0%, 100% { box-shadow: 0 4px 12px rgba(0,0,0,.6), 0 0 14px #ef4444; }
  50%      { box-shadow: 0 4px 12px rgba(0,0,0,.6), 0 0 30px #ef4444,
                         0 0 10px #fca5a5; }
}
/* === S6.B 跨层关联 ↕N 角标 + popover (plan §8.5) ===
   cf-badge 是 dev-marker 直接子元素 (绕开 cap 的 3D billboard transform)
   marker 自身 0×0, cap 在 (-16, -94)..(16,-62) → cf-badge 落在 cap 右上方凸起 */
.cf-badge {
  position: absolute;
  /* marker (0,0) 为锚点; cap 顶 = bottom:94, 右边 = left:16; 角标 cap 右上方 */
  bottom: 86px;
  left: 12px;
  display: inline-flex; align-items: center; justify-content: center;
  min-width: 22px;
  padding: 2px 7px;
  border-radius: 11px;
  background: linear-gradient(135deg, #06b6d4, #a855f7);
  color: #fff;
  font-size: 11px; font-weight: 800; line-height: 1.2;
  letter-spacing: 0.4px;
  cursor: pointer;
  pointer-events: auto;
  box-shadow: 0 3px 10px rgba(0,0,0,0.55), 0 0 12px rgba(168,85,247,0.5);
  z-index: 100;
  border: 1px solid rgba(255,255,255,0.22);
  font-family: inherit;
  outline: none;
  /* 永远面对相机 (与 capBillboard 同公式), 防 3D 旋转后变窄/反面 */
  transform-origin: center bottom;
}
.cf-badge:hover {
  filter: brightness(1.15);
  box-shadow: 0 4px 14px rgba(0,0,0,0.65), 0 0 18px rgba(168,85,247,0.75);
}
.cf-badge:active { filter: brightness(0.92); }
.cf-overlay {
  position: fixed; inset: 0;
  z-index: 999;
  background: rgba(0,0,0,0.35);
  backdrop-filter: blur(2px);
  cursor: default;
}
.cf-popover {
  /* fixed 居中: 彻底绕开 .center-floor / .floor-stage 嵌套 + 3D transform 影响 */
  position: fixed;
  top: 50%; left: 50%;
  transform: translate(-50%, -50%);
  width: 320px;
  max-height: 60vh;
  background: rgba(255, 255, 255, 0.92);
  backdrop-filter: blur(18px);
  border: 1px solid rgba(168, 85, 247, 0.55);
  border-radius: 12px;
  box-shadow: 0 16px 60px rgba(8, 15, 40, 0.12), 0 0 32px rgba(168,85,247,0.18);
  z-index: 1000;
  pointer-events: auto;
  overflow: hidden;
}
.cf-pop-head {
  display: flex; align-items: center; gap: 6px;
  padding: 8px 12px;
  background: linear-gradient(90deg, rgba(168,85,247,0.18), rgba(6,182,212,0.10));
  border-bottom: 1px solid rgba(15, 23, 42, 0.06);
  font-size: 12px;
}
.cf-pop-title {
  flex: 1;
  color: var(--lmg-text-primary); font-weight: 600;
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}
.cf-pop-count {
  padding: 1px 7px; border-radius: 9px;
  background: rgba(168,85,247,0.25);
  color: #c084fc;
  font-size: 11px; font-weight: 700;
}
.cf-pop-close {
  background: none; border: none; color: var(--lmg-text-muted);
  font-size: 20px; line-height: 1; cursor: pointer;
  padding: 0 2px;
  transition: color 0.15s;
}
.cf-pop-close:hover { color: var(--lmg-text-primary); }
.cf-pop-list {
  max-height: 280px; overflow-y: auto;
}
.cf-pop-item {
  display: flex; align-items: center; gap: 8px;
  padding: 8px 12px;
  font-size: 12px; color: var(--lmg-text-primary);
  cursor: pointer;
  border-bottom: 1px solid rgba(15, 23, 42, 0.04);
  transition: background 0.15s, color 0.15s;
}
.cf-pop-item:last-child { border-bottom: none; }
.cf-pop-item:hover {
  background: rgba(6,182,212,0.12);
  color: var(--lmg-text-primary);
}
.cf-pop-arrow {
  font-size: 16px; min-width: 14px; text-align: center;
  font-weight: 700;
}
.cf-dir-up    .cf-pop-arrow { color: #22c55e; }
.cf-dir-down  .cf-pop-arrow { color: #f59e0b; }
.cf-dir-same  .cf-pop-arrow { color: var(--lmg-text-muted); }
.cf-pop-name { flex: 1; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.cf-pop-floor {
  font-family: monospace;
  font-size: 11px; color: var(--lmg-text-muted);
}
.cf-pop-rel {
  font-size: 9px; padding: 1px 5px; border-radius: 3px;
}
.cf-pop-rel.rel-parent { background: rgba(168,85,247,0.18); color: #c084fc; }
.cf-pop-rel.rel-child  { background: rgba(6,182,212,0.18); color: #06b6d4; }
.cf-pop-enter-active, .cf-pop-leave-active { transition: opacity 0.18s, transform 0.18s; }
.cf-pop-enter-from, .cf-pop-leave-to {
  opacity: 0; transform: translateY(-50%) translateX(8px);
}

/* 图纸顶部 meta: 楼层名 + 尺寸 + 业态 */
.floor-meta {
  position: absolute; top: 18px; left: 50%; transform: translateX(-50%);
  display: flex; align-items: center; gap: 8px;
  padding: 6px 14px; font-size: 12px;
  background: rgba(255, 255, 255, 0.75);
  backdrop-filter: blur(16px); -webkit-backdrop-filter: blur(16px);
  border: 1px solid rgba(15, 23, 42, 0.06);
  border-radius: 999px;
  box-shadow: 0 4px 16px rgba(8, 15, 40, 0.08);
  color: var(--lmg-text-primary);
}
.floor-meta-name { color: #67e8f9; font-weight: 600; }
.floor-meta-sep { color: #475569; }
.floor-meta-info { font-family: monospace; color: var(--lmg-text-muted); font-size: 11px; }
.floor-meta {
  transition: opacity 0.2s ease-out, transform 0.2s ease-out;
}
.floor-meta.meta-faded {
  opacity: 0; transform: translateX(-50%) translateY(-12px);
  pointer-events: none;
}
.floor-meta-ut {
  padding: 1px 8px; border-radius: 999px;
  color: var(--ut-color);
  background: color-mix(in srgb, var(--ut-color) 14%, transparent);
  border: 1px solid color-mix(in srgb, var(--ut-color) 35%, transparent);
  font-size: 11px;
}
/* 底部控制: 平面/透视/深度 */
.floor-controls {
  position: absolute; bottom: 18px; left: 50%; transform: translateX(-50%);
  display: flex; gap: 4px;
  padding: 5px;
  background: rgba(255, 255, 255, 0.82);
  backdrop-filter: blur(20px) saturate(160%);
  -webkit-backdrop-filter: blur(20px) saturate(160%);
  border: 1px solid rgba(15, 23, 42, 0.06);
  border-radius: 12px;
  box-shadow: 0 8px 28px rgba(8, 15, 40, 0.10);
}
.floor-controls button {
  display: flex; align-items: center; gap: 6px;
  padding: 8px 14px; font-size: 12px;
  background: transparent;
  border: 1px solid transparent;
  border-radius: 8px;
  color: var(--lmg-text-primary); cursor: pointer;
  transition: all 0.18s;
}
.floor-controls button:hover {
  background: rgba(6, 182, 212, 0.08);
  border-color: rgba(6, 182, 212, 0.22);
  color: var(--lmg-text-primary);
}
.floor-controls button.active {
  background: linear-gradient(90deg, rgba(6, 182, 212, 0.28), rgba(6, 182, 212, 0.1));
  border-color: rgba(6, 182, 212, 0.55);
  color: #67e8f9;
  box-shadow: 0 0 12px rgba(6, 182, 212, 0.25),
              inset 0 1px 0 rgba(15, 23, 42, 0.06);
}
/* P3_MAP_INTERACTION: 控制条分隔 + 缩放数值显示 */
.ctrl-divider {
  width: 1px; height: 22px;
  background: rgba(15, 23, 42, 0.08);
  margin: 0 4px;
}
.ctrl-icon-btn {
  padding: 8px 10px !important;
}
.ctrl-zoom {
  display: flex; align-items: center;
  padding: 0 10px;
  font-size: 11px; color: var(--lmg-text-muted);
  font-variant-numeric: tabular-nums;
  min-width: 48px; justify-content: center;
}
.state-sub { font-size: 11px; color: #475569; font-family: monospace; }

.right-section { margin-bottom: 20px; }
/* P4_RIGHT_TABS: Tabs + 表格列表 */
.right-tabs {
  display: flex; gap: 4px;
  margin-bottom: 12px;
  padding-bottom: 0;
  border-bottom: 1px solid rgba(15, 23, 42, 0.06);
  flex-shrink: 0;
}
.right-tab {
  display: flex; align-items: center; gap: 6px;
  padding: 9px 12px; font-size: 12px;
  background: transparent;
  border: none;
  color: var(--lmg-text-muted); cursor: pointer;
  position: relative;
  transition: color 0.18s;
}
.right-tab:hover { color: var(--lmg-text-primary); }
.right-tab.active { color: #67e8f9; }
.right-tab.active::after {
  content: ''; position: absolute;
  bottom: -1px; left: 8px; right: 8px;
  height: 2px;
  background: linear-gradient(90deg, transparent, #06b6d4, transparent);
}
.tab-count {
  font-size: 10px;
  padding: 1px 6px;
  background: rgba(6, 182, 212, 0.18);
  border-radius: 999px;
  color: #67e8f9;
  margin-left: 2px;
  font-variant-numeric: tabular-nums;
}
.right-tab.active .tab-count {
  background: rgba(6, 182, 212, 0.32);
  color: #a5f3fc;
}
.right-list-wrap {
  flex: 1; min-height: 0;
  overflow-y: auto; overflow-x: hidden;
  scrollbar-width: thin;
  scrollbar-color: rgba(6, 182, 212, 0.35) transparent;
}
.right-list-wrap::-webkit-scrollbar { width: 4px; }
.right-list-wrap::-webkit-scrollbar-track { background: transparent; }
.right-list-wrap::-webkit-scrollbar-thumb {
  background: rgba(6, 182, 212, 0.32); border-radius: 2px;
}
.right-list-wrap::-webkit-scrollbar-thumb:hover {
  background: rgba(6, 182, 212, 0.6);
}
.right-table {
  width: 100%; border-collapse: collapse;
  font-size: 11px;
}
.right-table th {
  text-align: left; font-weight: 500;
  color: var(--lmg-text-muted);
  padding: 7px 8px;
  border-bottom: 1px solid rgba(15, 23, 42, 0.06);
  background: rgba(255, 255, 255, 0.75);
  position: sticky; top: 0; z-index: 1;
  backdrop-filter: blur(8px);
}
.right-table th:first-child { width: 28px; text-align: center; }
.right-table td {
  padding: 8px;
  color: var(--lmg-text-primary);
  border-bottom: 1px solid rgba(255, 255, 255, 0.03);
  white-space: nowrap;
  overflow: hidden; text-overflow: ellipsis;
  max-width: 80px;
}
.right-table td:first-child {
  text-align: center; color: var(--lmg-text-muted);
  font-variant-numeric: tabular-nums;
  max-width: 28px;
}
.right-table tbody tr {
  cursor: pointer;
  transition: background 0.15s;
}
.right-table tbody tr:hover td {
  background: rgba(6, 182, 212, 0.08);
}
/* 选中行: 白字 + 青色行底 (原黄字在浅底上看不清) */
.right-table tbody tr.active td {
  background: rgba(6, 182, 212, 0.92);
  color: #fff;
}
.right-table tbody tr.active:hover td { background: rgba(6, 182, 212, 0.92); }
.right-table tbody tr.active td .status-dot { box-shadow: 0 0 0 1px rgba(255,255,255,0.6); }
.row-alarm td:nth-child(4) { color: #fca5a5; font-weight: 600; }
.row-offline td:nth-child(4) { color: var(--lmg-text-muted); }
.empty-row {
  text-align: center; color: var(--lmg-text-muted);
  padding: 24px 8px !important;
  white-space: normal;
}
.status-dot {
  display: inline-block;
  width: 6px; height: 6px; border-radius: 50%;
  background: var(--mk-color);
  box-shadow: 0 0 4px var(--mk-color);
  margin-right: 5px;
  vertical-align: middle;
}
.right-title {
  font-size: 12px; font-weight: 600; color: #06b6d4; text-transform: uppercase;
  letter-spacing: 1px; margin-bottom: 10px;
  padding-bottom: 6px; border-bottom: 1px solid rgba(6,182,212,0.2);
}

/* ============================================================
 * Sprint 2.6 (2026-05-28): 浮窗模式 — 仅在 .indoor-floating 时生效
 * 把原 indoor-body 三栏 (左/中/右) 重排为左右浮窗叠在中央楼层图之上
 * 实时定位入口设 floatingLayout=true; 历史轨迹/大屏不设, 保留原三栏
 * ============================================================ */
.indoor-screen.indoor-floating {
  display: block !important;
  position: relative;
}
.indoor-screen.indoor-floating .indoor-body {
  display: block !important;
  position: absolute;
  inset: 0;
}

/* 中央楼层图: 占满整个 overlay 视口 */
.indoor-screen.indoor-floating .indoor-center {
  position: absolute !important;
  inset: 0 !important;
  width: auto !important;
  height: auto !important;
}

/* 2026-06-01: 浮窗(实时定位)模式取消室内自带左栏 (搜索/区域/业态/楼层),
   改由 RealtimePositioning 的 PersonnelListPanel 接管左侧; 楼层切换用中央楼栋迷你视图. */
.indoor-screen.indoor-floating .indoor-left {
  display: none !important;
}

/* 右栏 → 右侧浮窗 (2026-06-01: 宽度 320→300 跟顶部"定位分布"卡片一致) */
.indoor-screen.indoor-floating .indoor-right {
  position: absolute !important;
  top: 72px;
  right: 16px;
  bottom: 16px;
  width: 300px !important;
  max-width: 300px !important;
  background: var(--lmg-panel-bg);
  backdrop-filter: var(--lmg-panel-backdrop);
  -webkit-backdrop-filter: var(--lmg-panel-backdrop);
  border: 1px solid var(--lmg-panel-border);
  border-radius: var(--lmg-panel-radius);
  box-shadow: var(--lmg-panel-shadow);
  z-index: 60;
  overflow-y: auto;
  padding: 0;  /* tabs/table 自带 padding */
  animation: none !important;
}

/* 左栏 header (search + exit) 在浮窗内适配 */
.indoor-screen.indoor-floating .left-header {
  margin-bottom: 12px;
}

/* 退出按钮: 移到右上角 (避免跟左侧浮窗的 search 挤) */
.indoor-screen.indoor-floating .lh-exit {
  position: absolute;
  top: 72px;
  right: 348px;    /* 320 (right-panel width) + 16 gap + 12 button */
  z-index: 70;
  background: var(--lmg-panel-bg-strong);
  backdrop-filter: var(--lmg-panel-backdrop);
  -webkit-backdrop-filter: var(--lmg-panel-backdrop);
  border: 1px solid var(--lmg-panel-border);
  border-radius: 8px;
  padding: 8px 10px;
  color: var(--lmg-text-primary);
  box-shadow: var(--lmg-panel-shadow);
}
.indoor-screen.indoor-floating .lh-exit:hover {
  background: var(--lmg-hover-bg);
}

/* center-floor 入场动画关掉 (跟 cinematic transition 一致, 别两套同时跑) */
.indoor-screen.indoor-floating .center-floor,
.indoor-screen.indoor-floating .center-state {
  animation: none !important;
}

/* 楼栋迷你视图: 浮窗化已经 absolute, 但调整 z-index 不被左右栏盖住 */
.indoor-screen.indoor-floating .building-mini-floating {
  z-index: 55;
}

/* 跨层关联 popover — 必须高于自己的 click-away 遮罩 (.cf-overlay z=999), 否则遮罩盖住列表无法点楼层 */
.indoor-screen.indoor-floating .cf-popover {
  z-index: 1001;
}
.indoor-screen.indoor-floating .cf-overlay {
  z-index: 1000;
}

/* 2026-06-03: 室内定位误差圈 SVG 层 — 贴地, 随 .floor-board 缩放+3D倾斜, 在 marker 之下 */
.acc-overlay {
  position: absolute;
  left: 0; top: 0;
  width: 100%; height: 100%;
  pointer-events: none;
  overflow: visible;
  z-index: 0;
}

</style>
