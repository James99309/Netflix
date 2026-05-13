<!--
  FloorCalibrationView — T11 模式 A 楼层标定 (Phase A: 静态渲染骨架)

  Phase A+B+C 范围 (T11 完成):
    ✓ 楼层选择 + scale=NULL 挡门 + 楼层图加载 (Phase A)
    ✓ 已标定 markers 静态渲染 + Footer 统计 (Phase A)
    ✓ 拖拽: pending → canvas (新标定) (Phase B)
    ✓ 拖拽: 已标定 marker 微调 (二次标定) (Phase B)
    ✓ 落点确认卡 + PUT API + 本地乐观更新 (Phase B)
    ✓ 滚轮缩放 (鼠标位置作为锚点) (Phase C)
    ✓ 拖空白画布平移 view (Phase C)
-->
<template>
  <div class="cal-view">
    <!-- 顶部工具栏 -->
    <div class="cal-toolbar">
      <div class="tb-group">
        <label class="tb-label">楼层:</label>
        <div class="floor-tree-select" ref="floorTreeRef" tabindex="0" @blur="closeFloorTreeAfterDelay">
          <button class="fts-trigger" @click="floorTreeOpen = !floorTreeOpen" type="button">
            <span class="fts-label">{{ floorTriggerLabel }}</span>
            <ChevronDown :size="14" class="fts-chev" :class="{ open: floorTreeOpen }" />
          </button>
          <div v-if="floorTreeOpen" class="fts-pop">
            <div v-if="!areas.length" class="fts-empty">暂无区域</div>
            <div v-for="a in areas" :key="a.id" class="fts-area-block">
              <div class="fts-area-row" @click="toggleAreaExpand(a.id)">
                <span class="fts-chev-mini" :class="{ open: expandedAreas.has(a.id) }">
                  <ChevronDown :size="13" />
                </span>
                <Building2 :size="14" class="fts-area-icon" />
                <span class="fts-area-name">{{ a.name }}</span>
                <span class="fts-count">{{ (a.floors || []).length }}</span>
              </div>
              <div v-if="expandedAreas.has(a.id)" class="fts-floor-list">
                <div v-if="!(a.floors || []).length" class="fts-floor-empty">暂无楼层</div>
                <div v-for="f in (a.floors || [])" :key="f.id"
                     class="fts-floor-row"
                     :class="{ disabled: !f.scale, active: selectedFloorId === f.id }"
                     @click="onFloorPick(a, f)">
                  <Layers :size="12" class="fts-floor-icon" />
                  <span class="fts-floor-name">{{ f.name }}</span>
                  <span v-if="!f.scale" class="fts-floor-warn">未配比例</span>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      <!-- 图层显隐 (设备 + 标识物 同图层显示, 复选框控制) -->
      <div class="tb-group" v-if="floor && floor.scale">
        <span class="tb-label">显示:</span>
        <label class="tb-checkbox">
          <input type="checkbox" v-model="showDevicesLayer" />
          设备 ({{ calibrated.length }})
        </label>
        <label class="tb-checkbox">
          <input type="checkbox" v-model="showBuildingMarkersLayer" />
          建筑标识物 ({{ buildingMarkers.length }})
        </label>
      </div>

      <button v-if="floor && floor.scale" class="tb-btn" @click="resetView">复位视图</button>

      <button v-if="showMapModeToggle"
              class="tb-btn map-mode-btn"
              :class="{ 'mode-raster': mapMode === 'raster', 'mode-vector': mapMode === 'vector' }"
              @click="cycleMapMode"
              :title="mapModeBadge.title">
        底图: {{ mapModeBadge.label }}
      </button>

      <div class="tb-spacer"></div>

      <!-- 5.13: 聚合设置 (项目全局) — 用 tb-divider 跟前面楼层相关项明显分开, 不再受 floor 选中与否限制 -->
      <div class="tb-divider" title="↓ 项目级全局设置"></div>
      <div class="tb-group tb-group-global">
        <label class="tb-label tb-label-global" title="此设置项目级全局, 同步生效到大屏室内模式">
          <input type="checkbox" v-model="clusterEnabled" />
          聚合显示
        </label>
        <template v-if="clusterEnabled">
          <span class="cluster-info muted sm">
            阈值:
            <input type="number" v-model.number="clusterMinPxPerM" min="1" max="50" step="1" class="cluster-input" />
            px/m, 范围:
            <input type="number" v-model.number="clusterRadiusM" min="1" max="200" step="5" class="cluster-input" />
            m
          </span>
          <!-- 当前 px/m + 状态 chip 跟 floor 视图有关, floor 没选时不显示 -->
          <span v-if="floor && floor.scale" class="cluster-info muted sm">
            , 当前 <span class="mono">{{ currentPxPerM.toFixed(1) }}</span> px/m
            <span :class="['cluster-state', shouldCluster ? 'on' : 'off']">
              {{ shouldCluster ? '聚合中' : '展开' }}
            </span>
          </span>
        </template>
      </div>

      <div class="tb-info" v-if="floor && floor.scale">
        比例尺: <span class="mono">{{ floor.scale.toFixed(2) }} px/m</span>,
        尺寸: <span class="mono">{{ floor.image_width }}×{{ floor.image_height }}</span>
        <span v-if="floor.image_type === 'svg'" class="badge-svg">SVG</span>
        <span v-else class="badge-png">PNG</span>
      </div>
    </div>

    <!-- 主体: 左侧未标定 + 右侧画布 -->
    <div class="cal-body">
      <!-- 左侧: T12 双模式 (设备 / 建筑标识物模板池) -->
      <aside class="pending-pane">
      <!-- 三 Tab — 本楼层 / 未分配 / 建筑标识物 (设备 + 标识物 同图层显示, mode 概念已废) -->
      <div v-if="!floor" class="pane-empty">先选择楼层</div>
      <template v-else>
        <div class="pane-tabs">
          <button class="pane-tab" :class="{ active: activeListTab === 'floor' }"
                  @click="activeListTab = 'floor'" type="button">
            本楼层 <span class="count-badge">{{ floorListItems.length }}</span>
          </button>
          <button class="pane-tab" :class="{ active: activeListTab === 'unassigned' }"
                  @click="activeListTab = 'unassigned'" type="button">
            未分配 <span class="count-badge">{{ unassignedListItems.length }}</span>
          </button>
          <button class="pane-tab" :class="{ active: activeListTab === 'building_marker' }"
                  @click="activeListTab = 'building_marker'" type="button">
            标识物 <span class="count-badge">{{ tplTotal }}</span>
          </button>
        </div>

        <!-- Tab 1: 本楼层 -->
        <template v-if="activeListTab === 'floor'">
          <div v-if="floorListItems.length === 0" class="pane-empty">本楼层暂无设备</div>
          <ul v-else class="pending-list">
            <li
              v-for="d in floorListItems" :key="d.id"
              class="pending-item"
              :class="{
                'is-dragging': drag.mode === 'list-to-canvas' && drag.device?.id === d.id,
                'is-calibrated': d._calibrated,
              }"
              :title="d._calibrated ? '单击地图定位 / 右键编辑' : '双击启动标定'"
              @click="onListItemClick(d, $event)"
              @dblclick="onListItemDblClick(d, $event)"
            >
              <IconAssetThumb v-if="d.icon_asset" :asset="d.icon_asset" :size="22" />
              <span v-else class="pending-icon-empty">📍</span>
              <div class="pending-info">
                <div class="pending-name">{{ d.name }}</div>
                <div class="pending-meta">
                  {{ d.type || d.device_type || '—' }}
                  <span class="status-chip" :class="d._calibrated ? 'chip-ok' : 'chip-warn'">
                    {{ d._calibrated ? '✓ 已标定' : '未标定' }}
                  </span>
                </div>
                <div v-if="d.location_desc" class="pending-loc-desc">📍 {{ d.location_desc }}</div>
              </div>
            </li>
          </ul>
        </template>

        <!-- Tab 2: 未分配楼层 -->
        <template v-else-if="activeListTab === 'unassigned'">
          <div v-if="unassignedListItems.length === 0" class="pane-empty">无未分配设备</div>
          <ul v-else class="pending-list">
            <li
              v-for="d in unassignedListItems" :key="d.id"
              class="pending-item"
              :class="{ 'is-dragging': drag.mode === 'list-to-canvas' && drag.device?.id === d.id }"
              title="双击启动标定"
              @click="onListItemClick(d, $event)"
              @dblclick="onListItemDblClick(d, $event)"
            >
              <IconAssetThumb v-if="d.icon_asset" :asset="d.icon_asset" :size="22" />
              <span v-else class="pending-icon-empty">📍</span>
              <div class="pending-info">
                <div class="pending-name">{{ d.name }}</div>
                <div class="pending-meta">
                  {{ d.type || d.device_type || '—' }}
                  <span class="status-chip chip-warn">未分配楼层</span>
                </div>
                <div v-if="d.location_desc" class="pending-loc-desc">📍 {{ d.location_desc }}</div>
              </div>
            </li>
          </ul>
        </template>

        <!-- Tab 3: 建筑标识物模板池 -->
        <template v-else>
          <div v-if="templateGroups.length === 0" class="pane-empty">
            暂无标识物模板<br/>
            <small>请到 [图标资源管理] 添加 building_marker 类图标</small>
          </div>
          <ul v-else class="pending-list">
            <template v-for="g in templateGroups" :key="g.id">
              <li class="bm-group-header" @click="toggleGroup(g.id)">
                <ChevronDown :size="14" class="bm-chev" :class="{ collapsed: collapsedGroups[g.id] }" />
                <span class="bm-group-dot" :style="{ background: g.icon_color || '#94a3b8' }"></span>
                <span class="bm-group-name">{{ g.name }}</span>
                <span class="bm-group-count">({{ g.items.length }})</span>
              </li>
              <template v-if="!collapsedGroups[g.id]">
                <li v-for="a in g.items" :key="a.id"
                    class="pending-item bm-item"
                    :class="{ 'is-dragging': drag.kind === 'bm-template' && drag.asset && drag.asset.id === a.id }"
                    :title="a.name + ' (双击启动添加)'"
                    @click="onAssetItemClick(a, $event)"
                    @dblclick="onAssetItemDblClick(a, $event)">
                  <IconAssetThumb :asset="a" :size="22" />
                  <div class="pending-info">
                    <div class="pending-name">{{ a.name }}</div>
                  </div>
                </li>
              </template>
            </template>
          </ul>
        </template>
      </template>
      </aside>

      <!-- 右侧: 画布 -->
      <div
        class="canvas-container" ref="canvasRef"
        @wheel.prevent="onCanvasWheel"
        @pointerdown="onCanvasPointerDown"
      >
        <!-- scale=NULL 拦截卡 -->
        <div v-if="floor && !floor.scale" class="canvas-block">
          <div class="block-card">
            <div class="block-icon">⚠️</div>
            <h3>该楼层未配置比例尺</h3>
            <p>设备坐标存储为<strong>米制</strong>, 必须先在楼层管理为该楼层配置比例尺 (px/m), 才能进行标定.</p>
            <p class="block-hint">楼层: <strong>{{ floor.name }}</strong> ({{ floor.image_width }}×{{ floor.image_height }} {{ floor.image_type }})</p>
            <button class="ctrl-primary" @click="goToFloorMgmt">前往楼层管理 →</button>
          </div>
        </div>

        <!-- 无楼层选中提示 -->
        <div v-else-if="!floor" class="canvas-block">
          <div class="block-card light">
            <div class="block-icon">📍</div>
            <h3>请先选择楼层</h3>
            <p>从顶部选择要标定的楼层, 比例尺已配置的楼层即可拖拽设备落图.</p>
          </div>
        </div>

        <!-- 楼层图 + markers -->
        <div v-else class="stage-wrap" :style="stageStyle">
          <img
            :src="imageUrl"
            class="stage-img"
            :style="stageClipStyle"
            :width="floor.image_width"
            :height="floor.image_height"
            @load="onImageLoad"
            @dragstart.prevent
          />
          <!-- 已标定 markers + 聚合 bubbles (设备图层) -->
          <template v-if="showDevicesLayer">
            <!-- 单点 marker -->
            <div
              v-for="m in clustersData.singles"
              :key="'cal-' + m.id"
              class="marker calibrated"
              :class="{
                'is-editing': editingId === m.id,
                'is-following': editingId === m.id && following,
                'highlight-pulse': highlightId === m.id,
              }"
              :style="markerImagePxStyle(m)"
              :title="markerTitle(m)"
              @click.stop="onMarkerClick(m, $event)"
              @contextmenu.prevent.stop="onMarkerContextMenu(m, $event)"
              @pointerdown.stop="onMarkerPointerDown(m, $event)"
            >
              <div class="marker-inner" :style="markerInnerStyle">
                <IconAssetThumb v-if="m.icon_asset" :asset="m.icon_asset" :size="38" />
                <span v-else class="marker-fallback">●</span>
              </div>
            </div>
            <!-- 位置描述: 单独 absolute (脱离 .marker 父级, 避免 clip-path:circle 裁切) -->
            <template v-for="m in clustersData.singles" :key="'note-' + m.id">
              <div
                v-if="m.location_desc"
                class="marker-note"
                :style="markerNoteOuterStyle(m)"
              >{{ m.location_desc }}</div>
            </template>
            <!-- Layer C: 聚合 bubbles (点击 = 蜘蛛式展开) -->
            <div
              v-for="(c, ci) in clustersData.clusters"
              :key="'cluster-' + c.id"
              class="cluster-bubble"
              :class="{
                'cluster-expanded': expandedCluster && expandedCluster.id === c.id,
                'cluster-pulse': pulsedClusterId === c.id,
              }"
              :style="clusterStyle(c)"
              :title="'聚合 ' + c.count + ' 个设备 — 点击展开'"
              @click.stop="onClusterClick(c, $event)"
              @pointerdown.stop
              @contextmenu.prevent.stop
            >
              <div class="cluster-inner" :style="clusterInnerStyle">{{ c.count }}</div>
            </div>
            <!-- 5.13 蜘蛛式展开层: halo 底色 + 引线 + 偏移 marker -->
            <template v-if="expandedCluster">
              <svg class="spider-lines" :width="floor && floor.image_width || 0"
                   :height="floor && floor.image_height || 0">
                <!-- halo: 整体可识别底色 (跟 IndoorView 一致) -->
                <circle :cx="expandedCluster.cx * (floor.scale || 1)"
                        :cy="expandedCluster.cy * (floor.scale || 1)"
                        :r="spiderHaloR"
                        fill="rgba(6,182,212,0.18)"
                        stroke="rgba(6,182,212,0.6)"
                        :stroke-width="2 / view.scale"
                        :stroke-dasharray="`${6 / view.scale} ${4 / view.scale}`" />
                <line v-for="(m, mi) in spiderfyMembers" :key="'sl-' + mi"
                      v-bind="spiderLineProps(m)"
                      stroke="rgba(6,182,212,0.85)" :stroke-width="2 / view.scale" />
              </svg>
              <div v-for="(m, mi) in spiderfyMembers"
                   :key="'sm-' + m.device.id"
                   class="marker calibrated marker-spider"
                   :class="{ 'highlight-pulse': highlightId === m.device.id }"
                   :style="spiderMemberStyle(m)"
                   :title="markerTitle(m.device)"
                   @click.stop="onMarkerClick(m.device, $event)"
                   @contextmenu.prevent.stop="onMarkerContextMenu(m.device, $event)">
                <div class="marker-inner" :style="markerInnerStyle">
                  <IconAssetThumb v-if="m.device.icon_asset" :asset="m.device.icon_asset" :size="38" />
                  <span v-else class="marker-fallback">●</span>
                </div>
              </div>
            </template>
          </template>
          <!-- 建筑标识物 markers (与设备同图层) -->
          <div
            v-if="showBuildingMarkersLayer"
            v-for="bm in buildingMarkers"
            :key="'bm-' + bm.id"
            class="bm-marker"
            :class="{
              'is-editing': editingBmId === bm.id,
              'is-following': editingBmId === bm.id && bmFollowing,
            }"
            :style="bmImagePxStyle(bm)"
            :title="(bm.name || (bm.icon_asset && bm.icon_asset.name) || '标识物')"
            @click.stop="onBmClick(bm, $event)"
            @contextmenu.prevent.stop="onBmContextMenu(bm, $event)"
            @pointerdown.stop="onBmPointerDown(bm, $event)"
          >
            <div class="bm-inner" :style="bmInnerStyle">
              <IconAssetThumb v-if="bm.icon_asset" :asset="bm.icon_asset" :size="32" />
              <span v-else class="bm-fallback">◆</span>
            </div>
            <div v-if="bm.notes" class="bm-note" :style="bmNoteStyle">{{ bm.notes }}</div>
          </div>
        </div>

        <!-- Phase B: 拖拽影子 (跟手) -->
        <Teleport to="body">
          <div
            v-if="drag.mode !== 'idle' && (drag.device || drag.asset)"
            class="drag-ghost"
            :style="{ left: drag.ghost.x + 'px', top: drag.ghost.y + 'px' }"
          >
            <template v-if="drag.kind === 'bm-template' && drag.asset">
              <IconAssetThumb :asset="drag.asset" :size="28" />
              <span class="ghost-name">{{ drag.asset.name }}</span>
            </template>
            <template v-else-if="drag.device">
              <IconAssetThumb v-if="drag.device.icon_asset" :asset="drag.device.icon_asset" :size="28" />
              <span v-else class="ghost-fallback">📍</span>
              <span class="ghost-name">{{ drag.device.name }}</span>
            </template>
          </div>
        </Teleport>

        <!-- Layer B-3: 信息卡 (左键单击 marker) + 右键菜单 -->
        <Teleport to="body">
          <!-- 信息卡 -->
          <div
            v-if="infoCard"
            class="marker-info-card"
            :style="infoCardStyle()"
            @click.stop
          >
            <div class="ic-row">
              <IconAssetThumb v-if="infoCard.device.icon_asset" :asset="infoCard.device.icon_asset" :size="32" />
              <strong>{{ infoCard.device.name }}</strong>
            </div>
            <div class="ic-row muted sm">楼层: {{ floor?.name || '—' }}</div>
            <div class="ic-row muted sm">
              坐标: ({{ (infoCard.device.indoorPos?.[0] ?? infoCard.device.indoor_pos_x)?.toFixed(2) ?? '?' }}m,
              {{ (infoCard.device.indoorPos?.[1] ?? infoCard.device.indoor_pos_y)?.toFixed(2) ?? '?' }}m)
            </div>
            <div class="ic-row muted sm" v-if="infoCard.device.product_type">
              型号: {{ infoCard.device.product_type }}
            </div>
            <div class="ic-row muted sm" v-if="infoCard.device.location_desc">
              位置描述: {{ infoCard.device.location_desc }}
            </div>
            <button class="ic-close" @click="closeInfoCard">×</button>
          </div>

          <!-- 右键菜单 (Layer B-3 v2 + T12 bm 分流) -->
          <div
            v-if="ctxMenu"
            class="marker-ctx-menu"
            :style="ctxMenuStyle()"
            @click.stop
          >
            <template v-if="ctxMenu.device && ctxMenu.device._bm">
              <div v-if="editingBmId !== ctxMenu.device._bm.id" class="ctx-item" @click="onCtxBmEdit">
                <span>✏️</span> 编辑位置
              </div>
              <div v-else class="ctx-item" @click="onCtxBmLock">
                <span>🔒</span> 锁定位置
              </div>
              <div class="ctx-item" @click="onCtxBmEditNotes">
                <span>📝</span> 修改位置描述
              </div>
              <div class="ctx-item ctx-danger" @click="onCtxBmCancel">
                <span>↩️</span> 取消标定
              </div>
            </template>
            <template v-else>
              <div v-if="editingId !== ctxMenu.device.id" class="ctx-item" @click="onCtxEdit">
                <span>✏️</span> 编辑位置
              </div>
              <div v-else class="ctx-item" @click="onCtxLock">
                <span>🔒</span> 锁定位置
              </div>
              <div class="ctx-item" @click="onCtxDeviceEditRemark">
                <span>📝</span> 位置描述
              </div>
              <div class="ctx-item ctx-danger" @click="onCtxCancelDevice">
                <span>↩️</span> 取消标定
              </div>
            </template>
          </div>
        </Teleport>

        <!-- Phase B: 落点确认卡 -->
        <Teleport to="body">
          <!-- T12: bm-template 确认卡 -->
          <div
            v-if="confirm && confirm.kind === 'bm'"
            class="confirm-card"
            :style="confirmCardStyle"
            @pointerdown.stop
          >
            <h4 class="cc-title">添加建筑标识物</h4>
            <div class="cc-row">
              <span class="cc-label">类型</span>
              <strong>{{ confirm.asset && confirm.asset.name }}</strong>
            </div>
            <div class="cc-row">
              <span class="cc-label">位置</span>
              <span class="mono">X={{ confirm.mx.toFixed(2) }}m, Y={{ confirm.my.toFixed(2) }}m</span>
            </div>
            <div class="cc-row">
              <span class="cc-label">名称</span>
              <input v-model="confirm.name" class="cc-input" placeholder="选填, 默认用类型名" maxlength="64" />
            </div>
            <div class="cc-row">
              <span class="cc-label">位置描述</span>
              <input v-model="confirm.notes" class="cc-input" placeholder="选填" maxlength="200" />
            </div>
            <div class="cc-actions">
              <button class="cc-btn" @click="cancelConfirm" :disabled="confirmSaving">取消</button>
              <button class="cc-btn primary" @click="saveConfirm" :disabled="confirmSaving">
                {{ confirmSaving ? '保存中…' : '保存' }}
              </button>
            </div>
          </div>
          <!-- 设备确认卡 (与 bm 一致: 名称 + 备注) -->
          <div
            v-else-if="confirm"
            class="confirm-card"
            :style="confirmCardStyle"
            @pointerdown.stop
          >
            <h4 class="cc-title">
              {{ confirm.action === 'create' ? '确认标定' : confirm.action === 'edit-desc' ? '位置描述' : '更新标定' }}
            </h4>
            <div class="cc-row">
              <span class="cc-label">位置</span>
              <span class="mono">X={{ confirm.mx.toFixed(2) }}m, Y={{ confirm.my.toFixed(2) }}m</span>
            </div>
            <div class="cc-row">
              <span class="cc-label">楼层</span>
              <span>{{ floor?.name }}</span>
            </div>
            <div class="cc-row">
              <span class="cc-label">名称</span>
              <span>{{ confirm.name || (confirm.device && confirm.device.name) || '-' }}</span>
            </div>
            <div class="cc-row">
              <span class="cc-label">位置描述</span>
              <input v-model="confirm.location_desc" class="cc-input" placeholder="选填" maxlength="200" autofocus />
            </div>
            <div class="cc-actions">
              <button class="cc-btn" @click="cancelConfirm" :disabled="confirmSaving">取消</button>
              <button class="cc-btn primary" @click="saveConfirm" :disabled="confirmSaving">
                {{ confirmSaving ? '保存中…' : '保存' }}
              </button>
            </div>
          </div>
        </Teleport>

        <!-- Loading -->
        <div v-if="loading" class="canvas-loading">加载中…</div>
      </div>
    </div>

    <!-- Footer 统计 -->
    <footer class="cal-footer" v-if="floor && floor.scale">
      已标定 <strong>{{ stats.tagged }}</strong> /
      应落图 <strong>{{ stats.total }}</strong>,
      标定率 <strong>{{ ratePct }}%</strong>
      <span class="footer-hint">(本楼层 {{ calibrated.length }} 已标 / {{ pending.length }} 未标)</span>
    </footer>
  </div>

  <NfConfirm
    v-model:visible="confirmDialog.visible"
    :title="confirmDialog.title"
    :message="confirmDialog.message"
    :confirm-text="confirmDialog.confirmText"
    @confirm="handleConfirmAction"
  />
  <NfToast
    v-model:visible="toast.visible"
    :message="toast.message"
    :type="toast.type"
  />
</template>

<script setup>
import { ref, computed, reactive, onMounted, onBeforeUnmount, watch, nextTick } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '../api'
import { useProjectStore } from '../stores/project'
import { useClusterSettings } from '../stores/clusterSettings'
import { useDeviceClustering, spiderfyOffsets } from '../composables/useDeviceClustering'
import IconAssetThumb from '../components/IconAssetThumb.vue'
import NfConfirm from '../components/NfConfirm.vue'
import NfToast from '../components/NfToast.vue'
import { ChevronDown, Building2, Layers } from 'lucide-vue-next'
import { fitTransform, screenToMeters, screenToContainer, zoomAtPoint } from '../utils/floor-coords.js'

const router = useRouter()
const props = defineProps({
  // T13: doCalibrate 跳来时的目标楼层 + 高亮设备 (可选)
  targetFloorId: { type: [Number, null], default: null },
  highlightDeviceId: { type: [Number, null], default: null },
  // 图标资源变更触发: 父组件 bump 此值 → 子组件重拉 devices + icon assets, 不重置当前楼层选择
  iconReloadKey: { type: Number, default: 0 },
})

const emit = defineEmits(['calibrated'])
const projectStore = useProjectStore()

// ── 状态 ──────────────────────────────────────────
const areas = ref([])               // [{id, name, floors: [...]}]
const selectedFloorId = ref(null)   // 当前楼层 id

// Floor tree-select state (取代 NfSelect, 提供层级折叠 UX)
const floorTreeRef = ref(null)
const floorTreeOpen = ref(false)
const expandedAreas = ref(new Set())

// 触发按钮显示文本: 当前选中楼层 = '区域名 · 楼层名', 否则 '— 选择楼层 —'
const floorTriggerLabel = computed(() => {
  if (!selectedFloorId.value) return '— 选择楼层 —'
  for (const a of (areas.value || [])) {
    const f = (a.floors || []).find(x => x.id === selectedFloorId.value)
    if (f) return `${a.name} · ${f.name}`
  }
  return '— 选择楼层 —'
})

function toggleAreaExpand(areaId) {
  const s = new Set(expandedAreas.value)
  if (s.has(areaId)) s.delete(areaId); else s.add(areaId)
  expandedAreas.value = s
}

function onFloorPick(area, floor) {
  if (!floor.scale) return  // 未配比例尺楼层不可选
  selectedFloorId.value = floor.id
  floorTreeOpen.value = false
}

// I2: floor_id → area_id 反推 (PUT 时搭配写入)
function getAreaIdByFloorId(fid) {
  if (!fid) return null
  for (const a of (areas.value || [])) {
    if ((a.floors || []).some(f => f.id === fid)) return a.id
  }
  return null
}

// 切楼层时触发 onFloorChange (替原 NfSelect @change)
watch(selectedFloorId, async (newVal) => {
  if (newVal) await onFloorChange()
})

// 选中楼层后, 自动展开该楼层所属区域 (UX 友好)
watch(selectedFloorId, (fid) => {
  if (!fid) return
  for (const a of (areas.value || [])) {
    if ((a.floors || []).some(f => f.id === fid)) {
      const s = new Set(expandedAreas.value)
      s.add(a.id)
      expandedAreas.value = s
      break
    }
  }
}, { immediate: true })

// click-outside: 点 popover 外关闭 (tabindex + blur 简化版)
function closeFloorTreeAfterDelay() {
  // 延迟关闭, 让 popover 内 click 先触发
  setTimeout(() => { floorTreeOpen.value = false }, 200)
}

// 点 ESC 关闭
function _onFtsEsc(e) {
  if (e.key === 'Escape' && floorTreeOpen.value) floorTreeOpen.value = false
}
if (typeof window !== 'undefined') {
  window.addEventListener('keydown', _onFtsEsc)
}
const floor = ref(null)             // 当前楼层完整对象

// 底图渲染模式 (B+A+A+C 决策)
const mapMode = ref('auto')
const SVG_LARGE_THRESHOLD = 10 * 1024 * 1024
const SVG_HAS_TOGGLE_THRESHOLD = 2 * 1024 * 1024

function _effectiveMode(f) {
  if (!f) return 'vector'
  if (mapMode.value !== 'auto') return mapMode.value
  if (f.image_type === 'png') return 'raster'
  if (f.svg_size && f.svg_size > SVG_LARGE_THRESHOLD) return 'raster'
  return 'vector'
}
function _floorImgUrl(f) {
  if (!f || !f.id) return ''
  const mode = _effectiveMode(f)
  return mode === 'raster'
    ? `/api/floors/${f.id}/preview`
    : `/api/floors/${f.id}/image`
}
const showMapModeToggle = computed(() =>
  !!(floor.value && floor.value.svg_size && floor.value.svg_size > SVG_HAS_TOGGLE_THRESHOLD)
)
const mapModeBadge = computed(() => {
  if (mapMode.value === 'auto') return { label: '智能', title: '智能 (按图纸大小自动选)' }
  if (mapMode.value === 'vector') return { label: '矢量', title: '矢量 (清晰可缩放, 大图卡)' }
  return { label: '位图', title: '位图 (流畅, 放大有像素化)' }
})
function cycleMapMode() {
  mapMode.value = mapMode.value === 'auto' ? 'vector'
    : mapMode.value === 'vector' ? 'raster' : 'auto'
}

async function _reloadFloorImage() {
  if (!floor.value || !floor.value.id || !floor.value.hasFloorPlan) return
  if (imageUrl.value) {
    URL.revokeObjectURL(imageUrl.value)
    imageUrl.value = null
  }
  try {
    const r = await fetch(_floorImgUrl(floor.value), { credentials: 'include' })
    if (!r.ok) return
    const blob = await r.blob()
    imageUrl.value = URL.createObjectURL(blob)
  } catch (e) { console.error('reload floor image fail', e) }
}
watch(mapMode, _reloadFloorImage)
const imageUrl = ref(null)          // Blob object URL
const loading = ref(false)
// 图层显隐 (替代旧 mode + showCalibrated)
const showDevicesLayer = ref(true)
const showBuildingMarkersLayer = ref(true)

// Layer C: 聚合显示
// 5.13 改: 配置从 useClusterSettings store 读 (项目级全局 + localStorage 持久化),
//         弃用本地 ref. 算法用 useDeviceClustering composable.
const clusterStore = useClusterSettings()
// 把 store 的 ref 暴露成本组件 alias, template 里 v-model 简洁 (写法跟 useProjectStore 一致)
const clusterEnabled = computed({
  get: () => clusterStore.enabled,
  set: (v) => { clusterStore.enabled = v },
})
const clusterRadiusM = computed({
  get: () => clusterStore.radiusM,
  set: (v) => { clusterStore.radiusM = v },
})
const clusterMinPxPerM = computed({
  get: () => clusterStore.minPxPerM,
  set: (v) => { clusterStore.minPxPerM = v },
})
const canvasRef = ref(null)
// spiderfy 展开状态: 持有当前被展开 cluster (null = 没展开)
const expandedCluster = ref(null)

// T12: 建筑标识物 + 模板池 (mode 已废, 改用 activeListTab + 图层显隐 ref)
const iconCategories = ref([])              // 全部 IconCategory (含 device/system)
const iconAssets = ref([])                  // 全部 IconAsset (单一事实源, 与 IconResource 管理页同源)
const buildingMarkers = ref([])             // 当前楼层已落 markers
const collapsedGroups = ref({})             // {[catId]: true} 折叠状态

// T13: 高亮 marker (从 doCalibrate 跳来时点亮 2s 引导用户)
const highlightId = ref(null)
let highlightTimer = null

const pending = ref([])             // 未标定 (本楼层未标定 + 项目内未分楼层)
const calibrated = ref([])          // 本楼层已标定

// Tab 切换 + 数据分发
const activeListTab = ref('floor')  // 'floor' | 'unassigned'

// Tab 1: 本楼层 = 本楼层未标定 (来自 pending) + 本楼层已标定 (来自 calibrated)
const floorListItems = computed(() => {
  if (!floor.value) return []
  const fid = floor.value.id
  const untagged = (pending.value || []).filter(d => d.floor_id === fid).map(d => ({ ...d, _calibrated: false }))
  const tagged = (calibrated.value || []).map(d => ({ ...d, _calibrated: true }))
  return [...untagged, ...tagged]  // 未标定排前
})

// Tab 2: 未分配楼层 (floor_id == null)
const unassignedListItems = computed(() => {
  return (pending.value || []).filter(d => d.floor_id == null)
})
const stats = ref({ total: 0, tagged: 0, untagged: 0, rate: 0 })

const view = reactive({ scale: 1, tx: 0, ty: 0 })

// Phase B: 拖拽 + 确认卡状态
const drag = reactive({
  mode: 'idle',          // 'idle' | 'list-to-canvas' | 'pan'
  kind: 'device',        // T12: 'device' | 'bm-template'
  device: null,
  asset: null,           // T12: 拖建筑标识物时的 IconAsset
  ghost: { x: 0, y: 0 }, // 屏幕坐标
  panStart: null,        // {clientX, clientY, viewSnapshot} pan 起点快照
})
const confirm = ref(null)         // { device, mx, my, action, screenX, screenY }
const confirmSaving = ref(false)

// ── computed ──────────────────────────────────────
const ratePct = computed(() => Math.round((stats.value.rate || 0) * 100))

const stageStyle = computed(() => ({
  transform: `translate(${view.tx}px, ${view.ty}px) scale(${view.scale})`,
  transformOrigin: '0 0',
  width: floor.value ? floor.value.image_width + 'px' : '0',
  height: floor.value ? floor.value.image_height + 'px' : '0',
}))

// Layer C: 视口当前 px/m (1 米在屏幕上多少 px)
//   image space scale = floor.scale (px/m)
//   stage transform scale = view.scale
//   合并 = floor.scale × view.scale (screen px / m)
const currentPxPerM = computed(() => {
  if (!floor.value || !floor.value.scale) return 0
  return floor.value.scale * view.scale
})

// 5.13: 用 useDeviceClustering composable 替代内嵌算法
//   showDevicesLayer 关时, 把 items 传空数组 (composable 返回 singles=[] clusters=[])
const _clusterItems = computed(() => showDevicesLayer.value ? calibrated.value : [])
const { shouldCluster, singles: _clusterSingles, clusters: _clusters, itemClusterMap }
  = useDeviceClustering({
    items: _clusterItems,
    pxPerM: currentPxPerM,
    settings: clusterStore,
    getPos: (m) => Array.isArray(m.indoorPos) ? m.indoorPos : [m.indoor_pos_x, m.indoor_pos_y],
  })
// 保持原 clustersData 形状供 template 不动
const clustersData = computed(() => ({
  singles: _clusterSingles.value,
  clusters: _clusters.value,
}))

function clusterStyle(c) {
  // cluster bubble 用 imagePx 定位 (在 stage 内, 父级 transform 应用)
  const px = (c.cx || 0) * floor.value.scale
  const py = (c.cy || 0) * floor.value.scale
  return { left: px + 'px', top: py + 'px' }
}

const clusterInnerStyle = computed(() => {
  const inv = view.scale > 0 ? (1 / view.scale) : 1
  return {
    transform: `scale(${inv})`,
    transformOrigin: '50% 50%',
    width: '44px', height: '44px',
  }
})

// 5.13: 点击 cluster bubble → 蜘蛛式展开 (替代原来的 zoom-in 解聚合)
//   - 设 expandedCluster 让 template 渲染成员 marker 于偏移位置 + 引线
//   - 同一个 cluster 再点 = 收起
//   - 切换楼层 / pan / zoom 时由 watcher 自动收起 (避免错位)
function onClusterClick(c, e) {
  if (e) e.stopPropagation()
  if (!floor.value) return
  if (expandedCluster.value && expandedCluster.value.id === c.id) {
    expandedCluster.value = null
    return
  }
  expandedCluster.value = c
}

// 展开成员的米偏移 + 屏幕角度, 用于渲染 marker + 引线
const spiderfyMembers = computed(() => {
  const c = expandedCluster.value
  if (!c || !floor.value) return []
  const pm = currentPxPerM.value
  const offs = spiderfyOffsets(c.items.length, pm, 70)
  return c.items.map((m, i) => ({
    device: m,
    dx: offs[i]?.dx ?? 0,
    dy: offs[i]?.dy ?? 0,
    angle: offs[i]?.angle ?? 0,
  }))
})
// halo 半径 (图纸像素): 最远成员偏移 + marker 半径 (~ 24/view.scale screen px)
const spiderHaloR = computed(() => {
  const c = expandedCluster.value
  if (!c || !floor.value) return 1
  let maxR = 0
  for (const m of spiderfyMembers.value) {
    const r = Math.hypot(m.dx, m.dy)
    if (r > maxR) maxR = r
  }
  return maxR * floor.value.scale + 24 / Math.max(0.1, view.scale) + 8
})

// 蜘蛛展开后单个成员的样式 (cluster center + 偏移, 米单位 → px)
function spiderMemberStyle(member) {
  const c = expandedCluster.value
  if (!c || !floor.value) return {}
  const px = (c.cx + member.dx) * floor.value.scale
  const py = (c.cy + member.dy) * floor.value.scale
  return { left: px + 'px', top: py + 'px' }
}

// SVG 引线: cluster center → 成员
function spiderLineProps(member) {
  const c = expandedCluster.value
  if (!c || !floor.value) return { x1: 0, y1: 0, x2: 0, y2: 0 }
  return {
    x1: c.cx * floor.value.scale,
    y1: c.cy * floor.value.scale,
    x2: (c.cx + member.dx) * floor.value.scale,
    y2: (c.cy + member.dy) * floor.value.scale,
  }
}

// pan / zoom / 楼层切换 → 自动收起 spiderfy (位置会跟随但锚点已脱离视觉)
watch([() => view.scale, () => floor.value?.id], () => {
  expandedCluster.value = null
})

// 列表点击设备 → 若该设备属于聚合, 触发 cluster 跳动提示 (复用 highlight-pulse 视觉)
const pulsedClusterId = ref(null)
let pulsedClusterTimer = null
function triggerClusterPulse(deviceId) {
  if (!deviceId) return false
  const cid = itemClusterMap.value.get(deviceId)
  if (!cid) return false
  pulsedClusterId.value = cid
  if (pulsedClusterTimer) clearTimeout(pulsedClusterTimer)
  pulsedClusterTimer = setTimeout(() => {
    pulsedClusterId.value = null
    pulsedClusterTimer = null
  }, 1800)
  return true
}

// T12: 模板池分组 (镜像 IconAssetPicker.filteredGroups, 单一事实源)
const templateGroups = computed(() => {
  const cats = (iconCategories.value || []).filter(c => c.category === 'building_marker' && c.is_active !== false)
  return cats
    .slice()
    .sort((a, b) => (a.sort_order || 100) - (b.sort_order || 100))
    .map(cat => ({
      id: cat.id,
      name: cat.name,
      icon_color: cat.icon_color,
      items: (iconAssets.value || []).filter(a => a.category_id === cat.id && a.is_active !== false),
    }))
    .filter(g => g.items.length > 0)
})
const tplTotal = computed(() => templateGroups.value.reduce((s, g) => s + g.items.length, 0))

// T12: building_marker 米 → 像素 样式 (镜像 markerImagePxStyle)
function bmImagePxStyle(bm) {
  if (!floor.value || !floor.value.scale) return {}
  const px = (bm.indoor_pos_x || 0) * floor.value.scale
  const py = (bm.indoor_pos_y || 0) * floor.value.scale
  return { left: px + 'px', top: py + 'px' }
}
const bmInnerStyle = computed(() => {
  const inv = view.scale > 0 ? (1 / view.scale) : 1
  return {
    transform: `scale(${inv})`,
    transformOrigin: '50% 50%',
    width: '38px', height: '38px',
  }
})

// bm-note (建筑标识物气泡): bm-marker 的 outer 没 inverse-scale, 子元素需要自己 scale 抵消
const bmNoteStyle = computed(() => {
  const inv = view.scale > 0 ? (1 / view.scale) : 1
  return {
    top: `${19 + 23 * inv}px`,
    transform: `translate(-50%, 0) scale(${inv})`,
    transformOrigin: 'top center',
  }
})

// marker-note (设备气泡) — 单独 absolute, 不在 .marker 父级 (避免 clip-path 裁切)
// 视觉位置: marker 中心下方 (19+4)px gap, 自身 inverse-scale 抵消 stage 缩放
function markerNoteOuterStyle(m) {
  if (!floor.value || !floor.value.scale) return {}
  const ip = Array.isArray(m.indoorPos) ? m.indoorPos : [m.indoor_pos_x, m.indoor_pos_y]
  const px = (Number(ip[0]) || 0) * floor.value.scale
  const py = (Number(ip[1]) || 0) * floor.value.scale
  const inv = view.scale > 0 ? (1 / view.scale) : 1
  return {
    position: 'absolute',
    left: `${px}px`,
    top: `${py + (19 + 4) * inv}px`,
    transform: `translate(-50%, 0) scale(${inv})`,
    transformOrigin: 'top center',
    pointerEvents: 'none',
  }
}

// 确认卡定位: 落点屏幕坐标 + 偏移, 但靠近右/下边缘时翻转
const confirmCardStyle = computed(() => {
  if (!confirm.value) return {}
  const cardW = 280
  const cardH = 200
  const margin = 16
  let left = confirm.value.screenX + 16
  let top = confirm.value.screenY + 16
  if (left + cardW > window.innerWidth - margin) {
    left = confirm.value.screenX - cardW - 16
  }
  if (top + cardH > window.innerHeight - margin) {
    top = confirm.value.screenY - cardH - 16
  }
  return { left: left + 'px', top: top + 'px' }
})

// ── 方法 ──────────────────────────────────────────
async function loadAreas() {
  const pid = projectStore.currentProjectId
  if (!pid) { areas.value = []; return }
  try {
    areas.value = await api.get(`/api/areas?project_id=${pid}`)
  } catch (e) {
    console.error('areas load error', e)
    areas.value = []
  }
}

async function onFloorChange() {
  // 切换楼层: 释放旧 imageUrl, 重置 view, 加载新 floor
  releaseImageUrl()
  floor.value = null
  pending.value = []
  calibrated.value = []
  buildingMarkers.value = []
  if (!selectedFloorId.value) return

  // 找楼层对象
  for (const a of areas.value) {
    const f = (a.floors || []).find(x => x.id === selectedFloorId.value)
    if (f) { floor.value = f; break }
  }
  if (!floor.value) return

  if (!floor.value.scale) return  // scale=NULL 不加载图
  if (!floor.value.hasFloorPlan) return // 没图也不加载

  loading.value = true
  try {
    // 加载图片 (PNG/SVG 同路径)
    const r = await fetch(`/api/floors/${floor.value.id}/image`, {
      credentials: 'include',
    })
    if (!r.ok) throw new Error('image fetch failed: ' + r.status)
    const blob = await r.blob()
    imageUrl.value = URL.createObjectURL(blob)
    // 加载设备
    await loadDevices()
    await loadStats()
    // T12: 同步拉本楼层 building markers
    await loadBuildingMarkers()
  } catch (e) {
    console.error('floor load error', e)
  } finally {
    loading.value = false
  }
}

// 图标资源变更: 重拉设备 + icon 资源, 保留 selectedFloorId 避免地图重置
watch(() => props.iconReloadKey, async (n, o) => {
  if (n === o || n === 0) return
  await loadIconResources()
  if (selectedFloorId.value) await loadDevices()
})

async function loadDevices() {
  const pid = projectStore.currentProjectId
  if (!pid) return
  try {
    const r = await api.get(`/api/devices/positionable?project_id=${pid}&mode=indoor`)
    const all = r.items || []
    const fid = floor.value.id
    // 真值看 indoor_pos 而非 calibration_status (后者 outdoor 状态会让 floor_id 匹配的设备两边都不收)
    const hasIndoor = (d) => Array.isArray(d.indoorPos) && d.indoorPos[0] != null
    calibrated.value = all.filter(d => d.floor_id === fid && hasIndoor(d))
    pending.value = all.filter(d =>
      (d.floor_id === fid && !hasIndoor(d)) ||
      d.floor_id == null
    )
  } catch (e) {
    console.error('devices load error', e)
  }
}

async function loadStats() {
  const pid = projectStore.currentProjectId
  if (!pid || !floor.value) return
  try {
    const r = await api.get(`/api/devices/positionable/stats?project_id=${pid}&floor_id=${floor.value.id}`)
    stats.value = {
      total: r.total ?? 0,
      tagged: r.tagged ?? 0,
      untagged: r.untagged ?? 0,
      rate: r.rate ?? 0,
    }
  } catch (e) {
    console.error('stats load error', e)
  }
}

function onImageLoad() {
  resetView()
}

function resetView() {
  if (!canvasRef.value || !floor.value) return
  const rect = canvasRef.value.getBoundingClientRect()
  const t = fitTransform(rect.width, rect.height, floor.value.image_width, floor.value.image_height)
  view.scale = t.scale
  view.tx = t.tx
  view.ty = t.ty
}

function markerTitle(m) {
  const ip = Array.isArray(m.indoorPos) ? m.indoorPos : [m.indoor_pos_x, m.indoor_pos_y]
  const x = ip[0]?.toFixed(2) ?? '?'
  const y = ip[1]?.toFixed(2) ?? '?'
  return `${m.name} (${x}m, ${y}m) — 可拖动微调`
}

function markerImagePxStyle(m) {
  // marker 中心定位 imagePx + 反向缩放抵消 stage scale (hit area 视觉一致 38px)
  const ip = Array.isArray(m.indoorPos) ? m.indoorPos : [m.indoor_pos_x, m.indoor_pos_y]
  const px = (ip[0] || 0) * floor.value.scale
  const py = (ip[1] || 0) * floor.value.scale
  const inv = view.scale > 0 ? (1 / view.scale) : 1
  // 复合 transform: 先反向缩放(以左上为原点), 再 -50%,-50% 居中 (顺序: 后写先应用 — translate 先, scale 后)
  return {
    left: px + 'px',
    top: py + 'px',
    transform: `translate(-50%, -50%) scale(${inv})`,
    '--inv-scale': inv,
  }
}

// inner element 跟随父 marker (父已 inverse-scale), 自己不再缩放
const markerInnerStyle = computed(() => {
  return {
    width: '38px', height: '38px',
    display: 'flex', alignItems: 'center', justifyContent: 'center',
  }
})

// Layer B-2: stage-img clip-path 套用 (跟 MapManagement 视图一致, 防越界标定的视觉提示)
const stageClipStyle = computed(() => {
  if (!floor.value || !Array.isArray(floor.value.crop_polygon) || floor.value.crop_polygon.length < 3) {
    return {}
  }
  const W = floor.value.image_width || 1
  const H = floor.value.image_height || 1
  const pts = floor.value.crop_polygon.map(p => {
    const x = (p.x ?? p[0]) ?? 0
    const y = (p.y ?? p[1]) ?? 0
    return `${(x / W * 100).toFixed(3)}% ${(y / H * 100).toFixed(3)}%`
  })
  return { clipPath: `polygon(${pts.join(', ')})` }
})

// Layer B-3: marker 交互 — editingId 控制是否可拖, infoCard/ctxMenu 双卡浮窗
const editingId = ref(null)        // 编辑的 marker.id, null = 锁定状态
const following = ref(false)       // editing 中是否跟随鼠标 (左键 toggle)
const infoCard = ref(null)         // {device, screenX, screenY}
const ctxMenu = ref(null)          // {device, screenX, screenY}

// Phase 4: bm-marker 编辑状态机 (镜像 device 的 editingId/following)
const editingBmId = ref(null)
const bmFollowing = ref(false)

function infoCardStyle() {
  if (!infoCard.value) return {}
  const cardW = 240, cardH = 130, margin = 16
  let left = infoCard.value.screenX + 16
  let top = infoCard.value.screenY + 16
  if (left + cardW > window.innerWidth - margin) left = infoCard.value.screenX - cardW - 16
  if (top + cardH > window.innerHeight - margin) top = infoCard.value.screenY - cardH - 16
  return { left: left + 'px', top: top + 'px' }
}

function ctxMenuStyle() {
  if (!ctxMenu.value) return {}
  const w = 160, h = 80, margin = 8
  let left = ctxMenu.value.screenX
  let top = ctxMenu.value.screenY
  if (left + w > window.innerWidth - margin) left = ctxMenu.value.screenX - w
  if (top + h > window.innerHeight - margin) top = ctxMenu.value.screenY - h
  return { left: left + 'px', top: top + 'px' }
}

function onMarkerClick(m, e) {
  // editing 中: 左键 toggle 跟随状态 (start/stop follow)
  if (editingId.value === m.id) {
    following.value = !following.value
    infoCard.value = null
    ctxMenu.value = null
    return
  }
  // 编辑别的 marker 时, 当前 marker 点击无效 (防误操作)
  if (editingId.value !== null) return
  // 默认锁定: 弹信息卡
  infoCard.value = { device: m, screenX: e.clientX, screenY: e.clientY }
  ctxMenu.value = null
}

function onMarkerContextMenu(m, e) {
  // 编辑中只能对当前 editing 的 marker 弹菜单 (其它 marker 右键无响应)
  if (editingId.value && editingId.value !== m.id) return
  // ★ 关键: 右键时立刻停跟随, 防 mousemove 漂移选点
  if (editingId.value === m.id && following.value) {
    following.value = false
  }
  ctxMenu.value = { device: m, screenX: e.clientX, screenY: e.clientY }
  infoCard.value = null
}

// Layer B-3 v2 状态机: 右键编辑 → 鼠标 follow → 右键锁定 (入库)
function onEditFollowMove(e) {
  if (!editingId.value || !following.value || !floor.value || !floor.value.scale || !canvasRef.value) return
  const m = calibrated.value.find(d => d.id === editingId.value)
  if (!m) return
  const rect = canvasRef.value.getBoundingClientRect()
  const result = screenToMeters(e.clientX, e.clientY, rect, view, floor.value)
  if (!result) return
  // 边界 clamp: 米坐标 必须 ∈ [0, image_w/scale] × [0, image_h/scale]
  const maxMx = floor.value.image_width / floor.value.scale
  const maxMy = floor.value.image_height / floor.value.scale
  const mx = Math.max(0, Math.min(maxMx, result.mx))
  const my = Math.max(0, Math.min(maxMy, result.my))
  // 实时改 marker 坐标 (本地状态, 未入库; reactive 数组直接 splice 触发更新)
  const idx = calibrated.value.findIndex(d => d.id === editingId.value)
  if (idx >= 0) {
    const updated = { ...calibrated.value[idx], indoorPos: [mx, my], indoor_pos_x: mx, indoor_pos_y: my }
    calibrated.value.splice(idx, 1, updated)
  }
}

function onCtxEdit() {
  if (!ctxMenu.value) return
  editingId.value = ctxMenu.value.device.id
  following.value = false  // 进入编辑·静止, 等用户左键 marker 才开始 follow
  ctxMenu.value = null
  document.addEventListener('mousemove', onEditFollowMove)
}

async function onCtxLock() {
  if (!ctxMenu.value) return
  const eid = editingId.value
  ctxMenu.value = null
  document.removeEventListener('mousemove', onEditFollowMove)
  following.value = false
  if (!eid) { return }
  const m = calibrated.value.find(d => d.id === eid)
  if (!m) { editingId.value = null; return }
  try {
    const ip = Array.isArray(m.indoorPos) ? m.indoorPos : [m.indoor_pos_x, m.indoor_pos_y]
    await api.put(`/api/devices/${m.id}`, {
      indoorPos: [ip[0], ip[1]],
      floor_id: floor.value.id,
      area_id: getAreaIdByFloorId(floor.value.id),
    })
    emit('calibrated')
  } catch (e) {
    alert('保存位置失败: ' + (e.message || ''))
    await loadDevices()
  }
  editingId.value = null
}

function closeInfoCard() { infoCard.value = null }
function closeCtxMenu() { ctxMenu.value = null }
function closeAllPopups() { infoCard.value = null; ctxMenu.value = null }

// ============================================================
// Phase 2/4: 取消标定 + bm-marker 编辑/锁定状态机
// ============================================================

// 设备 右键 [位置描述] — 弹"确认标定"对话框, 只有位置描述可编辑
function onCtxDeviceEditRemark() {
  if (!ctxMenu.value || !ctxMenu.value.device) return
  const dev = ctxMenu.value.device
  const screenX = ctxMenu.value.screenX
  const screenY = ctxMenu.value.screenY
  ctxMenu.value = null
  const ip = Array.isArray(dev.indoorPos) ? dev.indoorPos : [dev.indoor_pos_x, dev.indoor_pos_y]
  confirm.value = {
    kind: 'device',
    device: dev,
    mx: Number(ip[0]) || 0,
    my: Number(ip[1]) || 0,
    action: 'edit-desc',  // 仅可改位置描述
    name: dev.name || '',
    location_desc: dev.location_desc || '',
    screenX: screenX || (window.innerWidth / 2),
    screenY: screenY || (window.innerHeight / 2),
  }
}

// 设备模式 — 取消标定 (只清 indoor_pos, 保留 floor_id 归属)
async function onCtxCancelDevice() {
  if (!ctxMenu.value || !ctxMenu.value.device) return
  const did = ctxMenu.value.device.id
  ctxMenu.value = null
  if (editingId.value === did) editingId.value = null
  showConfirmDialog({
    title: '确认取消标定',
    message: '取消后设备从画布消失, 状态变为 [未标定], 仍在本楼层列表中.',
    confirmText: '取消标定',
    onConfirm: async () => {
      try {
        await api.put(`/api/devices/${did}`, { indoorPos: null })  // 不清 floor_id
        await loadDevices()
        emit('calibrated')
        showToast('已取消标定 (设备保留在本楼层)', 'success')
      } catch (e) {
        const code = e && e.status ? `[HTTP ${e.status}] ` : ''
        const msg = (e && e.data && (e.data.message || e.data.error)) || (e && e.message) || String(e)
        console.error('[cancel-calib]', e)
        showToast(`取消标定失败: ${code}${msg}`, 'error')
      }
    },
  })
}

// bm-marker click — 模仿 onMarkerClick (左键 toggle follow)
function onBmClick(bm, e) {
  if (!showBuildingMarkersLayer.value) return  // 图层隐藏时不响应
  if (editingBmId.value === bm.id) {
    bmFollowing.value = !bmFollowing.value
    ctxMenu.value = null
    return
  }
  if (editingBmId.value !== null) return
  // P4: 默认锁定 → 弹 infoCard (适配 device 卡模板, 加 _bm 字段)
  infoCard.value = {
    device: {
      id: 'bm-' + bm.id,
      _bm: bm,
      name: bm.name || (bm.icon_asset && bm.icon_asset.name) || '标识物',
      icon_asset: bm.icon_asset,
      indoorPos: [bm.indoor_pos_x, bm.indoor_pos_y],
      indoor_pos_x: bm.indoor_pos_x,
      indoor_pos_y: bm.indoor_pos_y,
      product_type: bm.icon_asset && bm.icon_asset.category && bm.icon_asset.category.name,
      notes: bm.notes,
    },
    screenX: e.clientX,
    screenY: e.clientY,
  }
  ctxMenu.value = null
}

// bm-marker pointerdown — 防 canvas pan, 不直接拖
function onBmPointerDown(bm, e) {
  if (e.button !== 0) return
  e.preventDefault()
}

// bm-marker editing follow — 鼠标 move 时更新坐标
function onBmEditFollowMove(e) {
  if (!editingBmId.value || !bmFollowing.value || !floor.value || !floor.value.scale || !canvasRef.value) return
  const bm = buildingMarkers.value.find(x => x.id === editingBmId.value)
  if (!bm) return
  const rect = canvasRef.value.getBoundingClientRect()
  const result = screenToMeters(e.clientX, e.clientY, rect, view, floor.value)
  if (!result) return
  const maxMx = floor.value.image_width / floor.value.scale
  const maxMy = floor.value.image_height / floor.value.scale
  const mx = Math.max(0, Math.min(maxMx, result.mx))
  const my = Math.max(0, Math.min(maxMy, result.my))
  const idx = buildingMarkers.value.findIndex(x => x.id === editingBmId.value)
  if (idx >= 0) {
    const updated = { ...buildingMarkers.value[idx], indoor_pos_x: mx, indoor_pos_y: my }
    buildingMarkers.value.splice(idx, 1, updated)
  }
}

// bm 右键 [编辑位置] — 进入 editing 静止 (等左键 toggle follow)
function onCtxBmEdit() {
  if (!ctxMenu.value || !ctxMenu.value.device || !ctxMenu.value.device._bm) return
  editingBmId.value = ctxMenu.value.device._bm.id
  bmFollowing.value = false
  ctxMenu.value = null
  document.addEventListener('mousemove', onBmEditFollowMove)
}

// bm 右键 [锁定位置] — PUT /api/building-markers/{id} 入库
async function onCtxBmLock() {
  if (!ctxMenu.value || !ctxMenu.value.device || !ctxMenu.value.device._bm) return
  const bid = editingBmId.value
  ctxMenu.value = null
  document.removeEventListener('mousemove', onBmEditFollowMove)
  bmFollowing.value = false
  if (!bid) return
  const bm = buildingMarkers.value.find(x => x.id === bid)
  if (!bm) { editingBmId.value = null; return }
  try {
    const upd = await api.put(`/api/building-markers/${bm.id}`, {
      indoor_pos_x: bm.indoor_pos_x,
      indoor_pos_y: bm.indoor_pos_y,
    })
    const idx = buildingMarkers.value.findIndex(x => x.id === bm.id)
    if (idx >= 0) buildingMarkers.value[idx] = upd
    showToast('位置已锁定', 'success')
  } catch (e) {
    showToast('保存位置失败: ' + (e.message || e), 'error')
    await loadBuildingMarkers()
  }
  editingBmId.value = null
}

// bm 右键 [修改备注] — prompt 编辑 notes 字段
function onCtxBmEditNotes() {
  if (!ctxMenu.value || !ctxMenu.value.device || !ctxMenu.value.device._bm) return
  const bm = ctxMenu.value.device._bm
  ctxMenu.value = null
  onBmEditNotes(bm)
}

async function onBmEditNotes(bm) {
  const newNotes = window.prompt('修改位置描述', bm.notes || '')
  if (newNotes === null) return
  try {
    const upd = await api.put(`/api/building-markers/${bm.id}`, {
      notes: newNotes.trim() || null,
    })
    const idx = buildingMarkers.value.findIndex(x => x.id === bm.id)
    if (idx >= 0) buildingMarkers.value[idx] = upd
    showToast('备注已更新', 'success')
  } catch (e) {
    const code = e && e.status ? `[HTTP ${e.status}] ` : ''
    const msg = (e && e.data && (e.data.message || e.data.error)) || (e && e.message) || String(e)
    showToast(`修改失败: ${code}${msg}`, 'error')
  }
}

// bm 右键 [取消标定] — DELETE /api/building-markers/{id}
function onCtxBmCancel() {
  if (!ctxMenu.value || !ctxMenu.value.device || !ctxMenu.value.device._bm) return
  const bm = ctxMenu.value.device._bm
  ctxMenu.value = null
  if (editingBmId.value === bm.id) {
    editingBmId.value = null
    bmFollowing.value = false
    document.removeEventListener('mousemove', onBmEditFollowMove)
  }
  showConfirmDialog({
    title: '确认取消标定',
    message: `取消后该建筑标识物 "${bm.name || (bm.icon_asset && bm.icon_asset.name) || ''}" 从画布消失.`,
    confirmText: '取消标定',
    onConfirm: async () => {
      try {
        // 用 api.delete 替 fetch — 走 wrapper 自动加 token + 处理 204
        if (typeof api.delete === 'function') {
          await api.delete(`/api/building-markers/${bm.id}`)
        } else {
          const token = localStorage.getItem('netflex_token')
          const headers = token ? { Authorization: 'Bearer ' + token } : {}
          const r = await fetch(`/api/building-markers/${bm.id}`, { method: 'DELETE', credentials: 'include', headers })
          if (!r.ok && r.status !== 204) throw new Error('delete failed: ' + r.status)
        }
        buildingMarkers.value = buildingMarkers.value.filter(x => x.id !== bm.id)
        showToast('已取消标定', 'success')
      } catch (e) {
        const code = e && e.status ? `[HTTP ${e.status}] ` : ''
        const msg = (e && e.data && (e.data.message || e.data.error)) || (e && e.message) || String(e)
        console.error('[bm-cancel]', e)
        showToast(`取消标定失败: ${code}${msg}`, 'error')
      }
    },
  })
}

// ============================================================
// Phase 5: NfConfirm/NfToast 状态
// ============================================================
const confirmDialog = ref({ visible: false, title: '', message: '', confirmText: '确认' })
const toast = ref({ visible: false, message: '', type: 'error' })
let _confirmAction = null

function showToast(message, type = 'error') {
  toast.value = { visible: true, message, type }
}

function showConfirmDialog({ title, message, confirmText = '确认', onConfirm }) {
  confirmDialog.value = { visible: true, title, message, confirmText }
  _confirmAction = onConfirm
}

function handleConfirmAction() {
  const fn = _confirmAction
  _confirmAction = null
  if (fn) fn()
}

// Sprint 2.4: 单/双击区分 + tap-drag 模式
let pendingClickTimer = null

function onListItemClick(d, e) {
  if (pendingClickTimer) {
    clearTimeout(pendingClickTimer)
    pendingClickTimer = null
    return
  }
  pendingClickTimer = setTimeout(() => {
    pendingClickTimer = null
    if (d._calibrated) {
      centerOnDevice(d)
      // 5.13: 该设备若属于聚合 → 让对应 cluster bubble 跳动 (用户视觉发现自己点的设备被包到哪个 cluster 里); 否则按原逻辑高亮 marker
      if (!triggerClusterPulse(d.id)) {
        triggerHighlight(d.id)
      }
    } else {
      showToast('双击设备启动标定 (拖到地图位置)', 'info')
    }
  }, 250)
}

function onListItemDblClick(d, e) {
  if (pendingClickTimer) { clearTimeout(pendingClickTimer); pendingClickTimer = null }
  if (d && d._calibrated) {
    showToast('该设备已标定, 如需修改请右键 marker (编辑位置/取消标定)', 'info')
    return
  }
  startListTapDrag(d, e)
}

function onAssetItemClick(a, e) {
  if (pendingClickTimer) {
    clearTimeout(pendingClickTimer)
    pendingClickTimer = null
    return
  }
  pendingClickTimer = setTimeout(() => {
    pendingClickTimer = null
    showToast('双击模板启动添加 (拖到地图位置)', 'info')
  }, 250)
}

function onAssetItemDblClick(a, e) {
  if (pendingClickTimer) { clearTimeout(pendingClickTimer); pendingClickTimer = null }
  startAssetTapDrag(a, e)
}

function centerOnDevice(d) {
  const x = d.indoorPos ? d.indoorPos[0] : d.indoor_pos_x
  const y = d.indoorPos ? d.indoorPos[1] : d.indoor_pos_y
  if (x == null || !floor.value || !canvasRef.value) return
  const px = x * floor.value.scale
  const py = y * floor.value.scale
  const rect = canvasRef.value.getBoundingClientRect()
  view.tx = rect.width / 2 - px * view.scale
  view.ty = rect.height / 2 - py * view.scale
}

// ESC 监听: 落图过程中取消 (避免必须先落图再取消的尴尬流程)
function _onTapDragEsc(e) {
  if (e.key === 'Escape' && drag.mode === 'list-to-canvas') {
    cancelTapDrag()
    showToast('已取消标定', 'info')
  }
}
function cancelTapDrag() {
  if (drag.mode !== 'list-to-canvas') return
  drag.mode = 'idle'
  drag.kind = 'device'
  drag.device = null
  drag.asset = null
  window.removeEventListener('pointermove', onGlobalPointerMove)
  window.removeEventListener('click', onTapDropOnce, { capture: true })
  window.removeEventListener('keydown', _onTapDragEsc)
}

function startListTapDrag(d, e) {
  if (activeListTab.value === 'building_marker') return
  if (!floor.value || !floor.value.scale) return
  drag.mode = 'list-to-canvas'
  drag.kind = 'device'
  drag.asset = null
  drag.device = d
  drag.ghost = { x: e.clientX, y: e.clientY }
  window.addEventListener('pointermove', onGlobalPointerMove)
  window.addEventListener('keydown', _onTapDragEsc)
  setTimeout(() => {
    window.addEventListener('click', onTapDropOnce, { capture: true, once: true })
  }, 100)
}

function startAssetTapDrag(asset, e) {
  if (!floor.value || !floor.value.scale) return
  drag.mode = 'list-to-canvas'
  drag.kind = 'bm-template'
  drag.device = null
  drag.asset = asset
  drag.ghost = { x: e.clientX, y: e.clientY }
  window.addEventListener('pointermove', onGlobalPointerMove)
  window.addEventListener('keydown', _onTapDragEsc)
  setTimeout(() => {
    window.addEventListener('click', onTapDropOnce, { capture: true, once: true })
  }, 100)
}

function onTapDropOnce(e) {
  window.removeEventListener('pointermove', onGlobalPointerMove)
  window.removeEventListener('keydown', _onTapDragEsc)
  onGlobalPointerUp(e)
}

// ── Phase B: 拖拽事件 ─────────────────────────
function onPendingPointerDown(d, e) {
  if (e.button !== 0) return        // 仅左键
  if (activeListTab.value === 'building_marker') return  // 标识物 Tab 不响应设备拖拽
  if (!floor.value || !floor.value.scale) return
  e.preventDefault()
  drag.mode = 'list-to-canvas'
  drag.kind = 'device'
  drag.asset = null
  drag.device = d
  drag.ghost = { x: e.clientX, y: e.clientY }
  window.addEventListener('pointermove', onGlobalPointerMove)
  window.addEventListener('pointerup', onGlobalPointerUp)
}

function onMarkerPointerDown(m, e) {
  // marker 不再支持 pointerdown 拖动 — 编辑走右键菜单状态机. 这里仅吞事件防 canvas pan.
  if (e.button !== 0) return
  e.preventDefault()
}

function onGlobalPointerMove(e) {
  if (drag.mode === 'idle') return
  drag.ghost = { x: e.clientX, y: e.clientY }
}

function onGlobalPointerUp(e) {
  window.removeEventListener('pointermove', onGlobalPointerMove)
  window.removeEventListener('pointerup', onGlobalPointerUp)
  if (drag.mode === 'idle') return

  const wasMode = drag.mode
  const wasDevice = drag.device
  drag.mode = 'idle'
  drag.device = null

  // drop 检查在画布内
  if (!canvasRef.value || !floor.value || !floor.value.scale) return
  const rect = canvasRef.value.getBoundingClientRect()
  const inCanvas = e.clientX >= rect.left && e.clientX <= rect.right &&
                   e.clientY >= rect.top  && e.clientY <= rect.bottom
  if (!inCanvas) return

  // 屏幕 → 米 (用 floor-coords.js 工具)
  const m = screenToMeters(e.clientX, e.clientY, rect, view, floor.value)
  if (!m) return
  // 边界检查: 米坐标在图纸范围内
  const maxMx = floor.value.image_width / floor.value.scale
  const maxMy = floor.value.image_height / floor.value.scale
  if (m.mx < 0 || m.mx > maxMx || m.my < 0 || m.my > maxMy) {
    // 落到图外, 静默取消
    return
  }

  // T12: 分流 device vs bm-template
  const wasKind = drag.kind
  const wasAsset = drag.asset
  drag.kind = 'device'
  drag.asset = null
  if (wasKind === 'bm-template' && wasAsset) {
    confirm.value = {
      kind: 'bm',
      asset: wasAsset,
      mx: m.mx,
      my: m.my,
      action: 'create',
      name: wasAsset.name || '',
      notes: '',
      screenX: e.clientX,
      screenY: e.clientY,
    }
    return
  }
  confirm.value = {
    kind: 'device',
    device: wasDevice,
    mx: m.mx,
    my: m.my,
    action: wasMode === 'list-to-canvas' ? 'create' : 'update',
    name: wasDevice.name || '',
    location_desc: wasDevice.location_desc || '',
    screenX: e.clientX,
    screenY: e.clientY,
  }
}

async function saveConfirm() {
  if (!confirm.value || confirmSaving.value) return
  confirmSaving.value = true
  const c = confirm.value

  // T12: 建筑标识物分流
  if (c.kind === 'bm') {
    try {
      const created = await api.post('/api/building-markers', {
        floor_id: floor.value.id,
        icon_asset_id: c.asset.id,
        indoor_pos_x: c.mx,
        indoor_pos_y: c.my,
        name: (c.name || '').trim() || c.asset.name,
        notes: (c.notes || '').trim() || null,
      })
      buildingMarkers.value.push(created)
      confirm.value = null
    } catch (e) {
      console.error('save building marker failed', e)
      alert('保存标识物失败: ' + (e?.message || e))
    } finally {
      confirmSaving.value = false
    }
    return
  }

  try {
    const newName = (c.name || '').trim()
    const newDesc = (c.location_desc || '').trim()
    let payload
    if (c.action === 'edit-desc') {
      // 仅更新位置描述, 不动坐标和楼层
      payload = { location_desc: newDesc || null }
    } else {
      payload = {
        indoorPos: [c.mx, c.my],
        floor_id: floor.value.id,
        area_id: getAreaIdByFloorId(floor.value.id),
      }
      if (newName && newName !== c.device.name) payload.name = newName
      if (newDesc !== (c.device.location_desc || '')) payload.location_desc = newDesc || null
    }
    await api.put(`/api/devices/${c.device.id}`, payload)
    // 本地乐观更新
    if (c.action === 'edit-desc') {
      const idx = calibrated.value.findIndex(d => d.id === c.device.id)
      if (idx >= 0) {
        calibrated.value[idx] = { ...calibrated.value[idx], location_desc: newDesc || null }
      }
      confirm.value = null
      showToast('位置描述已更新', 'success')
      confirmSaving.value = false
      return
    }
    if (c.action === 'create') {
      pending.value = pending.value.filter(d => d.id !== c.device.id)
      const updated = {
        ...c.device,
        name: (c.name || '').trim() || c.device.name,
        location_desc: (c.location_desc || '').trim() || null,
        indoorPos: [c.mx, c.my],
        indoor_pos_x: c.mx,  // 兼容老字段
        indoor_pos_y: c.my,
        floor_id: floor.value.id,
        area_id: getAreaIdByFloorId(floor.value.id),
        calibration_status: 'indoor',
      }
      calibrated.value.push(updated)
    } else {
      const idx = calibrated.value.findIndex(d => d.id === c.device.id)
      if (idx >= 0) {
        calibrated.value[idx] = {
          ...calibrated.value[idx],
          name: (c.name || '').trim() || calibrated.value[idx].name,
          location_desc: (c.location_desc || '').trim() || null,
          indoorPos: [c.mx, c.my],
          indoor_pos_x: c.mx,
          indoor_pos_y: c.my,
        }
      }
    }
    confirm.value = null
    await loadStats()
    emit('calibrated', { device_id: c.device.id, action: c.action })
  } catch (e) {
    console.error('save calibration failed', e)
    alert('保存失败: ' + (e?.message || e))
  } finally {
    confirmSaving.value = false
  }
}

function cancelConfirm() {
  confirm.value = null
}

// ── T12: 建筑标识物 ──
async function loadIconResources() {
  try {
    const [cr, ar] = await Promise.all([
      api.get('/api/icon-categories'),
      api.get('/api/icon-assets'),
    ])
    iconCategories.value = (cr && cr.items) || []
    iconAssets.value = (ar && ar.items) || []
  } catch (e) {
    console.error('icon resources load error', e)
    iconCategories.value = []
    iconAssets.value = []
  }
}

async function loadBuildingMarkers() {
  if (!floor.value || !floor.value.id) {
    buildingMarkers.value = []
    return
  }
  const fid = floor.value.id
  try {
    const r = await api.get(`/api/floors/${fid}/building-markers`)
    if (floor.value && floor.value.id === fid) {
      buildingMarkers.value = (r && r.items) || []
    }
  } catch (e) {
    console.error('building markers load error', e)
    buildingMarkers.value = []
  }
}

function onAssetPointerDown(asset, e) {
  if (e.button !== 0) return
  if (activeListTab.value !== 'building_marker') return
  if (!floor.value || !floor.value.scale) return
  e.preventDefault()
  drag.mode = 'list-to-canvas'
  drag.kind = 'bm-template'
  drag.device = null
  drag.asset = asset
  drag.ghost = { x: e.clientX, y: e.clientY }
  window.addEventListener('pointermove', onGlobalPointerMove)
  window.addEventListener('pointerup', onGlobalPointerUp)
}

function toggleGroup(catId) {
  collapsedGroups.value = {
    ...collapsedGroups.value,
    [catId]: !collapsedGroups.value[catId],
  }
}

function onBmContextMenu(bm, e) {
  if (!showBuildingMarkersLayer.value) return
  ctxMenu.value = {
    device: {
      id: 'bm-' + bm.id,
      _bm: bm,
      name: bm.name || (bm.icon_asset && bm.icon_asset.name) || '标识物',
    },
    screenX: e.clientX,
    screenY: e.clientY,
  }
}

async function onBmEdit(bm) {
  const newName = window.prompt('修改名称', bm.name || '')
  if (newName === null) return
  try {
    const upd = await api.put(`/api/building-markers/${bm.id}`, {
      name: newName.trim() || null,
    })
    const idx = buildingMarkers.value.findIndex(x => x.id === bm.id)
    if (idx >= 0) buildingMarkers.value[idx] = upd
  } catch (e) {
    alert('修改失败: ' + (e?.message || e))
  }
}

async function onBmDelete(bm) {
  if (!window.confirm(`删除标识物（${bm.name || (bm.icon_asset && bm.icon_asset.name) || bm.id}）？`)) return
  try {
    if (typeof api.del === 'function') {
      await api.del(`/api/building-markers/${bm.id}`)
    } else {
      const r = await fetch(`/api/building-markers/${bm.id}`, { method: 'DELETE', credentials: 'include' })
      if (!r.ok) throw new Error('delete failed: ' + r.status)
    }
    buildingMarkers.value = buildingMarkers.value.filter(x => x.id !== bm.id)
  } catch (e) {
    alert('删除失败: ' + (e?.message || e))
  }
}

// ── Phase C: 滚轮缩放 (鼠标位置作为锚点) ──
function onCanvasWheel(e) {
  if (!floor.value || !floor.value.scale || !canvasRef.value) return
  const rect = canvasRef.value.getBoundingClientRect()
  const { cx, cy } = screenToContainer(e.clientX, e.clientY, rect)
  const factor = e.deltaY < 0 ? 1.15 : (1 / 1.15)
  const newView = zoomAtPoint(view, cx, cy, factor, 0.1, 8.0)
  view.scale = newView.scale
  view.tx = newView.tx
  view.ty = newView.ty
}

// ── Phase C: 画布空白拖拽 → 平移 ──
function onCanvasPointerDown(e) {
  if (e.button !== 0) return
  if (!floor.value || !floor.value.scale) return
  // 已处于 list-to-canvas 拖拽 (双击设备/标识物 等待落点), 不要起 pan, 让 click 走 onTapDropOnce
  if (drag.mode === 'list-to-canvas') return
  // 仅在 container 自身或 stage-wrap 直接子元素 (即图本体) 触发, 不响应 marker
  // marker pointerdown 已 stop, 这里 e.target 不会是 marker
  if (e.target.closest('.marker') || e.target.closest('.confirm-card')) return
  e.preventDefault()
  drag.mode = 'pan'
  drag.panStart = {
    clientX: e.clientX,
    clientY: e.clientY,
    viewTx: view.tx,
    viewTy: view.ty,
  }
  document.body.style.cursor = 'grabbing'
  window.addEventListener('pointermove', onPanMove)
  window.addEventListener('pointerup', onPanUp)
}

function onPanMove(e) {
  if (drag.mode !== 'pan' || !drag.panStart) return
  view.tx = drag.panStart.viewTx + (e.clientX - drag.panStart.clientX)
  view.ty = drag.panStart.viewTy + (e.clientY - drag.panStart.clientY)
}

function onPanUp() {
  window.removeEventListener('pointermove', onPanMove)
  window.removeEventListener('pointerup', onPanUp)
  if (drag.mode === 'pan') {
    drag.mode = 'idle'
    drag.panStart = null
    document.body.style.cursor = ''
  }
}

function releaseImageUrl() {
  if (imageUrl.value) {
    URL.revokeObjectURL(imageUrl.value)
    imageUrl.value = null
  }
}

function goToFloorMgmt() {
  // 楼层管理在 /map (MapManagement)
  router.push('/map')
}

// ── 生命周期 ──────────────────────────────────────
onMounted(async () => {
  if (projectStore.projects.length === 0) {
    await projectStore.fetchProjects()
  }
  // 5.13: 加载该项目的聚合配置 (localStorage)
  clusterStore.load(projectStore.currentProjectId)
  await loadAreas()
  // T12: 预加载图标资源 (与 IconAssetPicker / IconResource 管理页同源)
  await loadIconResources()
})

function onDocClickClosePopups(e) {
  // 点 marker / popup 内部不关 (各自 click.stop)
  if (e.target.closest && (e.target.closest('.marker') || e.target.closest('.marker-info-card') || e.target.closest('.marker-ctx-menu'))) return
  closeAllPopups()
}

onMounted(() => {
  document.addEventListener('click', onDocClickClosePopups)
  document.addEventListener('contextmenu', onDocClickClosePopups)
})

onBeforeUnmount(() => {
  releaseImageUrl()
  // Phase B: 防漏 listener
  window.removeEventListener('pointermove', onGlobalPointerMove)
  window.removeEventListener('pointerup', onGlobalPointerUp)
  // Phase C: pan listener 清理
  window.removeEventListener('pointermove', onPanMove)
  window.removeEventListener('pointerup', onPanUp)
  document.body.style.cursor = ''
  // Layer B-3: popup 全局 close listener
  document.removeEventListener('click', onDocClickClosePopups)
  document.removeEventListener('contextmenu', onDocClickClosePopups)
  // Layer B-3 v2: editing follow listener 清理
  document.removeEventListener('mousemove', onEditFollowMove)
})

// T13: props.targetFloorId / areas 任一就绪 → 自动选该楼层 + 高亮设备 (race-safe)
function triggerHighlight(did) {
  if (!did) return
  highlightId.value = did
  if (highlightTimer) clearTimeout(highlightTimer)
  highlightTimer = setTimeout(() => {
    highlightId.value = null
    highlightTimer = null
  }, 2400)
}

async function applyTargetFloor() {
  const fid = props.targetFloorId
  const did = props.highlightDeviceId
  if (!fid || areas.value.length === 0) return
  // 已经是该楼层 + 已加载 floor → 仅触发 highlight
  if (selectedFloorId.value === fid && floor.value && floor.value.id === fid) {
    triggerHighlight(did)
    return
  }
  selectedFloorId.value = fid
  await onFloorChange()
  // floor 加载完 + marker 渲染后再 trigger highlight (确保 class 挂上)
  triggerHighlight(did)
}

watch(() => props.targetFloorId, applyTargetFloor, { immediate: true })
watch(() => props.highlightDeviceId, applyTargetFloor)
watch(() => areas.value.length, applyTargetFloor)

// 项目切换 → 重新拉 areas, 清空当前楼层, 重新加载聚合配置
watch(() => projectStore.currentProjectId, async (pid) => {
  selectedFloorId.value = null
  floor.value = null
  releaseImageUrl()
  pending.value = []
  calibrated.value = []
  clusterStore.load(pid)
  await loadAreas()
})
</script>

<style scoped>
.cal-view {
  display: flex; flex-direction: column;
  height: calc(100vh - 240px);  /* 留出 header + stats + tabs */
  min-height: 480px;
  background: var(--white, #fff);
  border: 1px solid var(--border-light, #e0e0e0);
  border-radius: var(--radius-md, 6px);
  overflow: hidden;
}

/* ── Toolbar ────────────────────────── */
.cal-toolbar {
  display: flex; align-items: center; gap: 16px;
  padding: 10px 14px;
  background: var(--bg-2, #f5f7fa);
  border-bottom: 1px solid var(--border-light, #e0e0e0);
  font-size: 13px;
}
.tb-group { display: flex; align-items: center; gap: 6px; }
.tb-label { color: var(--text-2, #555); white-space: nowrap; flex-shrink: 0; }
.tb-select {
  padding: 5px 10px; border: 1px solid var(--border, #ccd); border-radius: 4px;
  background: #fff; min-width: 220px;
}
.tb-btn {
  padding: 5px 12px; border: 1px solid var(--border, #ccd);
  border-radius: 4px; background: #fff; cursor: pointer;
}
.map-mode-btn.mode-raster { background: #dbeafe; border-color: #2563eb; color: #1e40af; }
.map-mode-btn.mode-vector { background: #d1fae5; border-color: #16a34a; color: #14532d; }
.tb-btn:hover { background: var(--bg-3, #eef2f7); }
.tb-spacer { flex: 1; }
/* 5.13: 全局设置组的视觉分隔条 — 把聚合配置跟前面楼层相关项明显分开 */
.tb-divider {
  width: 1px;
  align-self: stretch;
  margin: 4px 4px;
  background: linear-gradient(to bottom, transparent, var(--border, #ccd) 25%, var(--border, #ccd) 75%, transparent);
}
.tb-group-global { padding: 2px 8px; background: rgba(168, 85, 247, 0.06); border-radius: 6px; }
.tb-label-global { color: #7c3aed; font-weight: 500; }
.tb-info { color: var(--text-3, #888); font-size: 12px; }
.tb-info .mono { font-family: ui-monospace, Menlo, monospace; }
.badge-svg, .badge-png {
  display: inline-block; padding: 1px 6px; margin-left: 6px;
  font-size: 10px; border-radius: 8px;
}
.badge-svg { background: #fef3c7; color: #92400e; }
.badge-png { background: #dbeafe; color: #1e40af; }

/* ── 主体 ──────────────────────────── */
.cal-body { display: flex; flex: 1; min-height: 0; }
.pending-pane {
  width: 320px; flex-shrink: 0;
  border-right: 1px solid var(--border-light, #e0e0e0);
  display: flex; flex-direction: column;
  background: #fafbfc;
}
.pane-title {
  margin: 0; padding: 10px 14px;
  font-size: 13px; font-weight: 600; color: var(--text, #222);
  border-bottom: 1px solid var(--border-light, #e0e0e0);
  display: flex; justify-content: space-between; align-items: center;
}
.count-badge {
  background: var(--primary, #1976D2); color: #fff;
  font-size: 11px; padding: 1px 8px; border-radius: 10px;
}
.pane-empty {
  padding: 32px 16px; text-align: center;
  color: var(--text-3, #888); font-size: 12px;
}
.pending-list { list-style: none; padding: 6px 0; margin: 0; overflow-y: auto; flex: 1; }
.pending-item {
  display: flex; align-items: center; gap: 10px;
  padding: 8px 14px; cursor: grab;
  border-left: 3px solid transparent;
  transition: background 0.15s, border-left-color 0.15s;
}
.pending-item:hover {
  background: #fff;
  border-left-color: var(--primary, #1976D2);
}
.pending-icon-empty {
  width: 22px; height: 22px;
  display: inline-flex; align-items: center; justify-content: center;
  font-size: 14px;
}
.pending-info { flex: 1; min-width: 0; }
.pending-name {
  font-size: 13px; color: var(--text, #222);
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}
.pending-meta {
  font-size: 11px; color: var(--text-3, #888); margin-top: 2px;
}
.meta-flag {
  margin-left: 6px; padding: 0 6px;
  background: #fef3c7; color: #92400e; border-radius: 8px; font-size: 10px;
}

/* ── 画布 ──────────────────────────── */
.canvas-container {
  flex: 1; position: relative; overflow: hidden;
  /* 白底 = 专业纸图感 */
  background: #ffffff;
  cursor: grab;
  touch-action: none;
}
.canvas-container:active { cursor: grabbing; }
.stage-wrap {
  position: absolute; top: 0; left: 0;
  user-select: none;
}
.stage-img {
  display: block; pointer-events: none;
  user-select: none; -webkit-user-drag: none;
}
.marker {
  position: absolute;
  width: 38px; height: 38px;
  /* transform 由 markerImagePxStyle inline 提供 (含 translate -50%,-50% + 反向缩放) */
  pointer-events: auto;
  cursor: pointer;
  /* hit 区 = 圆形 (跟视觉 IconAssetThumb 圆形一致), 矩形角落透传到下层 marker */
  clip-path: circle(50%);
}
.marker-inner {
  width: 100%; height: 100%;
  pointer-events: none;  /* hit 区只在外层, inner 不拦截 */
}
.marker.calibrated {
  /* 已标定 marker 半透明边圈, 视觉区分待标定 */
  filter: drop-shadow(0 1px 3px rgba(0,0,0,0.3));
}
.marker-fallback {
  display: inline-block; width: 24px; height: 24px;
  font-size: 18px; line-height: 24px; text-align: center;
  background: var(--primary, #1976D2); color: #fff; border-radius: 50%;
}

/* ── 拦截/空状态卡 ───────────────── */
.canvas-block {
  position: absolute; inset: 0;
  display: flex; align-items: center; justify-content: center;
  padding: 20px;
}
.block-card {
  background: #fff;
  border: 1px solid var(--border-light, #e0e0e0);
  border-radius: 12px;
  padding: 32px 40px;
  max-width: 480px;
  text-align: center;
  box-shadow: 0 4px 16px rgba(0,0,0,0.06);
}
.block-card.light { border-style: dashed; }
.block-icon { font-size: 40px; margin-bottom: 12px; }
.block-card h3 { margin: 0 0 12px; font-size: 16px; color: var(--text, #222); }
.block-card p { margin: 6px 0; color: var(--text-2, #555); font-size: 13px; line-height: 1.6; }
.block-hint { font-size: 12px; color: var(--text-3, #888); }
.ctrl-primary {
  margin-top: 16px;
  padding: 8px 20px;
  background: var(--primary, #1976D2); color: #fff;
  border: none; border-radius: 4px; cursor: pointer;
  font-size: 13px;
}
.ctrl-primary:hover { background: #1565C0; }

.canvas-loading {
  position: absolute; top: 12px; right: 12px;
  background: rgba(0,0,0,0.7); color: #fff;
  padding: 6px 12px; border-radius: 4px; font-size: 12px;
}

/* ── Footer ───────────────────────── */
.cal-footer {
  padding: 8px 14px;
  background: var(--bg-2, #f5f7fa);
  border-top: 1px solid var(--border-light, #e0e0e0);
  font-size: 12px; color: var(--text-2, #555);
}
.cal-footer strong { color: var(--text, #222); }
.footer-hint { margin-left: 16px; color: var(--text-3, #888); }

/* ── Phase B: 拖拽 + 确认卡 ──────────── */
.pending-item.is-dragging {
  opacity: 0.4;
  background: #e3f2fd;
  border-left-color: var(--primary, #1976D2);
}
.marker.is-dragging { opacity: 0.5; }

.drag-ghost {
  position: fixed;
  pointer-events: none;
  transform: translate(-50%, -50%);
  z-index: 9999;
  display: flex; align-items: center; gap: 8px;
  padding: 6px 10px;
  background: rgba(255, 255, 255, 0.95);
  border: 1px solid var(--primary, #1976D2);
  border-radius: 20px;
  box-shadow: 0 4px 12px rgba(25, 118, 210, 0.3);
  font-size: 12px;
  white-space: nowrap;
}
.ghost-fallback { font-size: 18px; }
.ghost-name { color: var(--primary, #1976D2); font-weight: 500; }

.confirm-card {
  position: fixed;
  z-index: 10000;
  width: 280px;
  background: #fff;
  border: 1px solid var(--border, #ccd);
  border-radius: 8px;
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.15);
  padding: 16px;
  font-size: 13px;
  user-select: none;
}
.cc-title {
  margin: 0 0 12px;
  font-size: 14px;
  font-weight: 600;
  color: var(--text, #222);
}
.cc-row {
  display: flex; align-items: center; gap: 8px;
  margin-bottom: 8px;
}
.cc-label {
  display: inline-block; min-width: 40px;
  color: var(--text-3, #888); font-size: 12px;
}
.cc-row .mono {
  font-family: ui-monospace, Menlo, monospace;
  font-size: 12px;
  background: #f5f7fa;
  padding: 2px 6px;
  border-radius: 3px;
}
.cc-actions {
  display: flex; justify-content: flex-end; gap: 8px;
  margin-top: 14px;
}
.cc-btn {
  padding: 6px 16px;
  border: 1px solid var(--border, #ccd);
  background: #fff;
  border-radius: 4px;
  cursor: pointer;
  font-size: 13px;
}
.cc-btn:hover:not(:disabled) { background: var(--bg-3, #eef2f7); }
.cc-btn.primary {
  background: var(--primary, #1976D2);
  color: #fff;
  border-color: var(--primary, #1976D2);
}
.cc-btn.primary:hover:not(:disabled) { background: #1565C0; }
.cc-btn:disabled { opacity: 0.5; cursor: not-allowed; }

/* 拖拽时 cursor 全局变 */
body.dragging-floor-cal { cursor: grabbing !important; }
/* Layer B-3: marker editing 状态 + 信息卡 + 右键菜单 */
.marker.is-editing {
  outline: 2px dashed var(--primary, #1976D2);
  outline-offset: 2px;
  cursor: pointer;
}
.marker.is-following {
  outline: 3px solid var(--primary, #1976D2);
  cursor: move;
}
/* 编辑徽章 ::before 已移除: clip-path:circle 会裁掉角落, outline 已提供视觉提示 */
.marker-info-card {
  position: fixed;
  z-index: 10000;
  background: #fff;
  border: 1px solid var(--border-light, #e0e0e0);
  border-radius: 8px;
  padding: 12px 16px 12px 14px;
  min-width: 220px;
  max-width: 300px;
  box-shadow: 0 4px 16px rgba(0,0,0,0.18);
  font-size: 13px;
  color: var(--text, #222);
  user-select: none;
}
.marker-info-card .ic-row {
  display: flex; align-items: center; gap: 8px;
  margin: 4px 0;
  line-height: 1.5;
}
.marker-info-card .ic-row.muted {
  color: var(--text-2, #666);
  font-size: 12px;
}
.marker-info-card .ic-close {
  position: absolute; top: 4px; right: 6px;
  width: 22px; height: 22px;
  border: none; background: transparent;
  font-size: 18px; line-height: 1;
  cursor: pointer;
  color: var(--text-3, #999);
}
.marker-info-card .ic-close:hover { color: var(--text, #222); }

.marker-ctx-menu {
  position: fixed;
  z-index: 10001;
  background: #fff;
  border: 1px solid var(--border-light, #ccc);
  border-radius: 6px;
  padding: 4px 0;
  min-width: 150px;
  box-shadow: 0 4px 12px rgba(0,0,0,0.2);
  user-select: none;
  font-size: 13px;
}
.marker-ctx-menu .ctx-item {
  display: flex; align-items: center; gap: 8px;
  padding: 8px 14px;
  cursor: pointer;
  color: var(--text, #222);
}
.marker-ctx-menu .ctx-item:hover {
  background: #f0f7ff;
}
.marker-ctx-menu .ctx-item.disabled {
  color: var(--text-3, #ccc);
  cursor: not-allowed;
  pointer-events: none;
}

/* Layer C: 聚合 bubble + toolbar 阈值 */
.cluster-bubble {
  position: absolute;
  width: 44px; height: 44px;
  transform: translate(-50%, -50%);
  pointer-events: auto;
  cursor: zoom-in;
}
.cluster-inner {
  width: 100%; height: 100%;
  pointer-events: none;
  background: var(--primary, #1976D2);
  color: #fff;
  border: 3px solid #fff;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 16px;
  font-weight: 700;
  box-shadow: 0 2px 8px rgba(25, 118, 210, 0.4);
}
.cluster-bubble:hover .cluster-inner {
  background: #1565C0;
  transform: scale(1.05);
  transition: transform 0.15s, background 0.15s;
}

/* 5.13: 蜘蛛展开时让 cluster bubble 稍微淡一下, 作为锚点提示 */
.cluster-bubble.cluster-expanded .cluster-inner {
  background: rgba(6,182,212,0.85);
  border-color: rgba(255,255,255,0.6);
  box-shadow: 0 0 20px rgba(6,182,212,0.55);
}
/* 5.13: 列表点击设备 → 跳动提示 (复用 highlight-pulse-anim 节奏) */
.cluster-bubble.cluster-pulse .cluster-inner {
  animation: cluster-pulse-anim 0.5s ease-out 3;
}
@keyframes cluster-pulse-anim {
  0%   { transform: scale(1); box-shadow: 0 2px 8px rgba(25,118,210,0.4); }
  50%  { transform: scale(1.35); box-shadow: 0 0 28px rgba(251,191,36,0.95); }
  100% { transform: scale(1); box-shadow: 0 2px 8px rgba(25,118,210,0.4); }
}
/* 5.13: 蜘蛛 SVG 引线层 (在 stage 内, 跟 stage 一起 transform) */
.spider-lines {
  position: absolute; left: 0; top: 0;
  pointer-events: none;
  z-index: 1;
  overflow: visible;
}
.marker.marker-spider {
  z-index: 5;  /* 高于 cluster bubble 让蛛网成员可点 */
}

.cluster-info {
  display: flex; align-items: center; gap: 4px;
  font-size: 12px; color: var(--text-2, #666);
}
.cluster-input {
  width: 50px;
  padding: 2px 4px;
  font-size: 12px;
  border: 1px solid var(--border-light, #ddd);
  border-radius: 3px;
  text-align: center;
}
.cluster-state {
  padding: 2px 6px;
  border-radius: 3px;
  font-size: 11px;
  font-weight: 600;
}
.cluster-state.on {
  background: rgba(25, 118, 210, 0.1);
  color: var(--primary, #1976D2);
}
.cluster-state.off {
  background: rgba(0, 0, 0, 0.05);
  color: var(--text-3, #999);
}

/* T12: 模式切换 + 模板池 + 建筑标识物 */
.tb-radio {
  display: inline-flex; align-items: center; gap: 4px;
  margin-right: 8px;
  font-size: 13px; cursor: pointer;
  user-select: none;
}
.tb-radio input[type=radio] { margin: 0; cursor: pointer; }


/* T12: 建筑标识物 marker */
.bm-marker {
  position: absolute;
  width: 38px; height: 38px;
  transform: translate(-50%, -50%);
  pointer-events: auto;
  cursor: pointer;
  z-index: 5;
  /* hit 区 = 圆形, 矩形角落不拦截相邻 marker */
  clip-path: circle(50%);
}
.bm-inner {
  width: 100%; height: 100%;
  pointer-events: none;
  background: rgba(255, 255, 255, 0.92);
  border: 2px solid #f59e0b;
  border-radius: 6px;
  display: flex;
  align-items: center;
  justify-content: center;
  box-shadow: 0 2px 6px rgba(0, 0, 0, 0.15);
}
.bm-marker:hover .bm-inner {
  border-color: #d97706;
  box-shadow: 0 3px 10px rgba(217, 119, 6, 0.35);
}
.bm-fallback { font-size: 18px; color: #f59e0b; }

/* T12: 另一类 marker 变半透明 */
.marker.inactive,
.bm-marker.inactive {
  opacity: 0.4;
  pointer-events: none;
}

/* T12: 确认卡 input */
.cc-input {
  flex: 1;
  height: 26px;
  padding: 2px 6px;
  border: 1px solid var(--border-light, #ddd);
  border-radius: 4px;
  font-size: 12px;
  outline: none;
}
.cc-input:focus { border-color: #1976D2; }

/* T12: 右键菜单 危险项 */
.ctx-item.ctx-danger { color: #dc2626; }
.ctx-item.ctx-danger:hover { background: #fef2f2; }

/* T13: 高亮脉冲动画 (doCalibrate 跳来时点亮 marker 2.4s) */
@keyframes highlight-pulse-anim {
  0%, 100% {
    box-shadow: 0 0 0 0 rgba(220, 38, 38, 0);
    transform: translate(-50%, -50%) scale(1);
  }
  20% {
    box-shadow: 0 0 0 14px rgba(220, 38, 38, 0.55);
    transform: translate(-50%, -50%) scale(1.18);
  }
  60% {
    box-shadow: 0 0 0 22px rgba(220, 38, 38, 0);
    transform: translate(-50%, -50%) scale(1.08);
  }
}
.marker.highlight-pulse {
  z-index: 50;
  animation: highlight-pulse-anim 1.2s ease-out 2;
}
.marker.highlight-pulse .marker-inner {
  border-color: #dc2626 !important;
  box-shadow: 0 0 12px rgba(220, 38, 38, 0.8);
}

/* Phase 3: 标识物模板 list 化 (保留 chevron 折叠) */
.bm-group-header {
  display: flex; align-items: center; gap: 6px;
  padding: 8px 10px; cursor: pointer;
  font-weight: 500; color: var(--text-2, #555);
  font-size: 12px;
  background: var(--surface, #f7f7f7);
  border-radius: 4px; margin: 4px 6px 2px;
  user-select: none;
}
.bm-group-header:hover { background: var(--border-light, #f0f0f0); }
.bm-chev {
  transition: transform 0.15s; flex-shrink: 0;
}
.bm-chev.collapsed { transform: rotate(-90deg); }
.bm-group-dot {
  width: 8px; height: 8px; border-radius: 50%;
  flex-shrink: 0;
}
.bm-group-name { flex: 1; }
.bm-group-count { color: var(--text-3, #999); font-size: 11px; }
.pending-item.bm-item { padding-left: 24px; }

/* Phase 4: bm-marker 编辑/锁定 状态视觉 (镜像 device .marker.is-editing) */
.bm-marker.is-editing {
  outline: 2px dashed #d97757;
  outline-offset: 2px;
}
.bm-marker.is-following {
  cursor: crosshair;
  outline-color: #f59e0b;
}



/* P3: bm-marker 备注气泡 (跟随 marker) */
.bm-note {
  position: absolute;
  /* top 走 :style="bmNoteStyle" inverse-scale 计算 */
  left: 50%;
  /* transform 走 :style="bmNoteStyle" 计算 inverse-scale */
  background: rgba(255, 255, 255, 0.95);
  border: 1px solid var(--border-light, #e0e0e0);
  border-radius: 4px;
  padding: 2px 8px;
  font-size: 11px;
  color: var(--text, #333);
  white-space: nowrap;
  pointer-events: none;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
  z-index: 12;
  max-width: 200px;
  overflow: hidden;
  text-overflow: ellipsis;
}


/* 设备 marker 备注气泡 (复用 .bm-note 视觉, 与标识物一致) */
.marker-note {
  position: absolute;
  /* top 走 :style="bmNoteStyle" inverse-scale 计算 */
  left: 50%;
  background: rgba(255, 255, 255, 0.95);
  border: 1px solid var(--border-light, #e0e0e0);
  border-radius: 4px;
  padding: 2px 8px;
  font-size: 11px;
  color: var(--text, #333);
  white-space: nowrap;
  pointer-events: none;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.1);
  z-index: 12;
  max-width: 200px;
  overflow: hidden;
  text-overflow: ellipsis;
}


/* 楼层 tree-select (替 NfSelect 提供层级折叠 UX) */
.floor-tree-select {
  position: relative;
  width: 230px;
  flex-shrink: 0;
  outline: none;
}
.fts-trigger {
  width: 100%;
  display: flex; align-items: center; justify-content: space-between;
  padding: 6px 10px;
  background: var(--white, #fff);
  border: 1px solid var(--border, #ddd);
  border-radius: 4px;
  cursor: pointer;
  font-size: 13px;
  color: var(--text, #333);
  transition: border-color 0.15s;
}
.fts-trigger:hover { border-color: var(--primary, #d97757); }
.fts-label {
  flex: 1; text-align: left;
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
}
.fts-chev { transition: transform 0.15s; flex-shrink: 0; color: var(--text-3, #999); }
.fts-chev.open { transform: rotate(180deg); }

.fts-pop {
  position: absolute;
  top: calc(100% + 4px);
  left: 0;
  width: 100%;
  min-width: 240px;
  max-height: 360px;
  overflow-y: auto;
  background: #1f2937;
  color: #f3f4f6;
  border-radius: 6px;
  box-shadow: 0 8px 24px rgba(0, 0, 0, 0.25);
  z-index: 800;
  padding: 4px 0;
}
.fts-empty {
  padding: 14px; text-align: center; color: #9ca3af; font-size: 12px;
}
.fts-area-block { padding: 0; }
.fts-area-row {
  display: flex; align-items: center; gap: 6px;
  padding: 8px 12px;
  cursor: pointer;
  font-size: 13px;
  transition: background 0.1s;
  user-select: none;
}
.fts-area-row:hover { background: rgba(255, 255, 255, 0.06); }
.fts-chev-mini {
  display: inline-flex; align-items: center; justify-content: center;
  width: 14px; height: 14px;
  transition: transform 0.15s;
  color: #9ca3af;
  transform: rotate(-90deg);
}
.fts-chev-mini.open { transform: rotate(0deg); }
.fts-area-icon { color: #fbbf24; flex-shrink: 0; }
.fts-area-name { flex: 1; font-weight: 500; }
.fts-count {
  background: rgba(255, 255, 255, 0.1);
  color: #d1d5db;
  padding: 1px 8px;
  border-radius: 10px;
  font-size: 11px;
}

.fts-floor-list { padding: 0 0 4px; }
.fts-floor-empty {
  padding: 8px 14px 8px 36px;
  color: #9ca3af; font-size: 12px; font-style: italic;
}
.fts-floor-row {
  display: flex; align-items: center; gap: 6px;
  padding: 7px 12px 7px 36px;
  cursor: pointer;
  font-size: 13px;
  transition: background 0.1s;
}
.fts-floor-row:hover { background: rgba(255, 255, 255, 0.08); }
.fts-floor-row.active {
  background: rgba(217, 119, 87, 0.18);
  color: #fbbf24;
}
.fts-floor-row.active::before {
  content: '✓'; color: #fbbf24; font-weight: 700; margin-right: 2px;
}
.fts-floor-row.disabled {
  color: #6b7280; cursor: not-allowed;
}
.fts-floor-row.disabled:hover { background: transparent; }
.fts-floor-icon { color: #60a5fa; flex-shrink: 0; }
.fts-floor-name { flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.fts-floor-warn {
  color: #fb923c; font-size: 11px;
}


/* Sprint 2.4: pending pane 双 Tab + 状态 chip */
.pane-tabs {
  display: flex;
  gap: 4px;
  padding: 0 6px 8px;
  border-bottom: 1px solid var(--border-light, #e8e8e8);
  margin-bottom: 8px;
}
.pane-tab {
  flex: 1;
  padding: 6px 8px;
  white-space: nowrap;
  background: transparent;
  border: none;
  border-bottom: 2px solid transparent;
  color: var(--text-2, #666);
  font-size: 13px;
  cursor: pointer;
  display: flex; align-items: center; justify-content: center; gap: 6px;
  transition: color 0.15s, border-color 0.15s;
}
.pane-tab:hover { color: var(--text, #333); }
.pane-tab.active {
  color: var(--primary, #d97757);
  border-bottom-color: var(--primary, #d97757);
  font-weight: 500;
}
.pane-tab .count-badge {
  background: rgba(217, 119, 87, 0.12);
  color: var(--primary, #d97757);
  padding: 1px 6px;
  border-radius: 8px;
  font-size: 11px;
}
.pane-tab:not(.active) .count-badge {
  background: var(--surface-hover, #f0f0f0);
  color: var(--text-3, #999);
}

.status-chip {
  display: inline-block;
  padding: 1px 6px;
  border-radius: 8px;
  font-size: 10px;
  font-weight: 500;
  margin-left: 6px;
}
.chip-ok {
  background: rgba(76, 175, 80, 0.15);
  color: #2e7d32;
}
.chip-warn {
  background: rgba(255, 152, 0, 0.15);
  color: #e65100;
}

.pending-item.is-calibrated {
  background: rgba(76, 175, 80, 0.04);
}
.pending-item.is-calibrated:hover {
  background: rgba(76, 175, 80, 0.08);
}

/* Sprint 2.4 v2: tb-checkbox 样式 (复用 tb-radio 视觉) */
.tb-checkbox {
  display: inline-flex; align-items: center; gap: 4px;
  cursor: pointer;
  font-size: 13px;
  color: var(--text, #333);
  margin-right: 8px;
}
.tb-checkbox input[type="checkbox"] {
  cursor: pointer;
}

/* Sprint 2.4: 列表项位置描述 */
.pending-loc-desc {
  font-size: 11px;
  color: var(--text-2, #888);
  margin-top: 2px;
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
}
</style>
