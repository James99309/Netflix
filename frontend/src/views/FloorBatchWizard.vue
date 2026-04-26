<!--
  楼层批量添加向导 (P4) — 5 步 workspace, 全屏接管 Tab
  - Step 1 上传图纸 (批量 PDF, 文件名解析楼层号)
  - Step 2 基准比例尺 + 参考点 anchor
  - Step 3 选框 cropPolygon (同尺寸默认套用)
  - Step 4 上下层水平对齐 (anchor 自动 + x/y 微调)
  - Step 5 整 stack 在地图上 layer_transform 校准
-->
<template>
  <div class="floor-wizard">
    <!-- 顶栏 -->
    <header class="wizard-head">
      <button class="ctrl ctrl-ghost" @click="onCancel">
        <ArrowLeft :size="14" /> 退出
      </button>
      <h2 class="wizard-title">
        <Layers :size="16" />
        添加楼层 <span class="muted">→</span>
        <span class="area-name">{{ area?.name || '' }}</span>
      </h2>
      <div class="step-num muted sm">Step {{ step }} / {{ STEPS.length }}</div>
      <div class="head-buttons">
        <button v-if="step > 1" class="ctrl ctrl-ghost" @click="prevStep">
          上一步
        </button>
        <button v-if="step < STEPS.length" class="ctrl ctrl-primary"
                :disabled="!canNext" @click="nextStep">
          下一步 <ChevronRight :size="13" />
        </button>
        <button v-else class="ctrl ctrl-primary" @click="onFinish">
          <Check :size="13" /> 完成
        </button>
      </div>
    </header>

    <!-- 步骤进度条 -->
    <div class="step-bar">
      <template v-for="(s, i) in STEPS" :key="s.key">
        <div class="step"
             :class="{
               active: step === i + 1,
               done: step > i + 1,
               clickable: step > i + 1,
             }"
             @click="step > i + 1 && goToStep(i + 1)">
          <span class="step-dot">
            <component :is="step > i + 1 ? Check : null" :size="13" v-if="step > i + 1" />
            <template v-else>{{ i + 1 }}</template>
          </span>
          <span class="step-label">{{ s.label }}</span>
        </div>
        <div v-if="i < STEPS.length - 1"
             class="step-sep"
             :class="{ done: step > i + 1 }"></div>
      </template>
    </div>

    <!-- 主工作区 -->
    <div class="wizard-body">
      <!-- ── Step 1: 上传图纸 ── -->
      <div v-if="step === 1" class="step-content step-upload">
        <!-- 标题 + 上传按钮 (一行) -->
        <div class="upload-bar">
          <div class="upload-title-row">
            <span class="upload-title-txt">上传图纸</span>
            <span class="muted sm">
              ({{ uploads.length }} 个 · 成功
              <strong class="t-ok">{{ successCount }}</strong> ·
              处理中 <strong>{{ uploadingCount }}</strong> ·
              失败 <strong class="t-err">{{ failedCount }}</strong>)
            </span>
          </div>
          <div class="upload-actions">
            <input ref="fileInput" type="file"
                   accept=".pdf,.png,.jpg,.jpeg"
                   multiple style="display:none"
                   @change="onFileInput" />
            <button class="ctrl ctrl-primary" @click="$refs.fileInput.click()">
              <Upload :size="13" /> 选择文件
            </button>
          </div>
        </div>

        <!-- 表格 (内部滚动) -->
        <div class="table-card scrollable">
          <table class="data-table">
            <colgroup>
              <col style="width:56px" />
              <col style="width:130px" />
              <col style="width:80px" />
              <col style="width:96px" />
              <col />
              <col style="width:70px" />
              <col style="width:90px" />
              <col style="width:130px" />
            </colgroup>
            <thead>
              <tr>
                <th>序号</th><th>楼层名</th><th>层号</th>
                <th>状态</th><th>文件名</th><th>转换类型</th><th>大小</th><th>操作</th>
              </tr>
            </thead>
            <tbody>
              <tr v-if="!uploads.length">
                <td colspan="8" class="muted center" style="padding:30px">
                  还没添加文件 · 点击右上角 <strong>选择文件</strong>
                </td>
              </tr>
              <tr v-for="(u, i) in pagedUploads" :key="u.uid"
                  :class="{ ok: u.status === 'ok', failed: u.status === 'failed', uploading: u.status === 'uploading' }">
                <td class="mono">{{ (pgPage - 1) * pgSize + i + 1 }}</td>
                <!-- 楼层名 -->
                <td>
                  <input v-if="u.status === 'ok'"
                         v-model="u.name" class="ctrl ctrl-input ctrl-cell"
                         placeholder="楼层名" @blur="renameUpload(u)" />
                  <span v-else class="muted sm">{{ u.parsedName }}</span>
                </td>
                <!-- 层号 -->
                <td>
                  <input v-if="u.status === 'ok'"
                         v-model.number="u.floor_num" type="number"
                         class="ctrl ctrl-input ctrl-cell mono"
                         placeholder="层号" @blur="renameUpload(u)" />
                  <span v-else class="muted sm mono">{{ u.parsedNum ?? '—' }}</span>
                </td>
                <!-- 状态 -->
                <td>
                  <span v-if="u.status === 'uploading'" class="status-tag uploading">
                    <Loader2 :size="12" class="spin" /> 处理中
                  </span>
                  <span v-else-if="u.status === 'ok'" class="status-tag ok">
                    <CheckCircle2 :size="12" /> 成功
                  </span>
                  <span v-else class="status-tag failed" :title="u.error">
                    <XCircle :size="12" /> 失败
                  </span>
                </td>
                <!-- 文件名 -->
                <td class="filename-cell" :title="u.file?.name || u.original_filename || u.name">
                  {{ u.file?.name || u.original_filename || '(已上传)' }}
                </td>
                <!-- 转换类型 -->
                <td>
                  <span v-if="u.image_type" class="badge-type" :class="u.image_type">
                    {{ u.image_type.toUpperCase() }}
                  </span>
                  <span v-else class="muted sm">—</span>
                </td>
                <!-- 大小 -->
                <td class="mono sm">{{ fmtBytes(u.file?.size || u.file_size) }}</td>
                <!-- 操作 -->
                <td>
                  <button v-if="u.status === 'ok'" class="btn-icon" @click="openPreview(u)" title="预览">
                    <Eye :size="14" />
                  </button>
                  <button v-if="u.status === 'failed'" class="btn-icon" @click="retryUpload(u)" title="重试">
                    <RotateCcw :size="14" />
                  </button>
                  <button v-if="u.status === 'ok'" class="btn-icon" @click="triggerReupload(u)" title="更新图纸">
                    <RefreshCw :size="14" />
                  </button>
                  <button class="btn-icon danger" @click="removeUpload(u)" title="删除">
                    <Trash2 :size="14" />
                  </button>
                </td>
              </tr>
            </tbody>
          </table>
        </div>

        <!-- 失败原因显示 (在表格下面, 可展开) -->
        <div v-if="failedCount" class="failed-summary">
          <details>
            <summary>展开 {{ failedCount }} 个失败原因</summary>
            <ul>
              <li v-for="u in uploads.filter(x => x.status === 'failed')" :key="u.uid">
                <strong>{{ u.file.name }}</strong>: {{ u.error }}
              </li>
            </ul>
          </details>
        </div>

        <!-- 分页 -->
        <NfPagination class="pg-bar"
                      :total="uploads.length"
                      :page="pgPage"
                      :page-size="pgSize"
                      :page-sizes="[10, 20, 50, 100]"
                      @update:page="pgPage = $event"
                      @update:pageSize="pgSize = $event" />
      </div>

      <!-- ── Step 2: 基准比例尺 + 参考点 ── -->
      <div v-else-if="step === 2" class="step-content step-scale">
        <!-- 楼层选择 -->
        <div class="basis-row">
          <span class="muted sm">基准楼层 (在此设置比例尺与参考点, 其它楼层将以此对齐):</span>
          <div class="floor-chips">
            <button v-for="f in floorsSorted" :key="f.id"
                    class="floor-chip"
                    :class="{ active: basisFloorId === f.id }"
                    @click="setBasis(f.id)">
              <Star v-if="basisFloorId === f.id" :size="11" />
              {{ f.name }}
              <span v-if="f.floor_num != null" class="muted sm mono">({{ f.floor_num }})</span>
            </button>
          </div>
        </div>

        <!-- 主区域: 图纸 + 工具 -->
        <div class="scale-workspace">
          <!-- SVG 视口 -->
          <div ref="scaleViewerEl" class="scale-viewer"
               :class="{ 'mode-scale': scaleMode === 'scale', 'mode-anchor': scaleMode === 'anchor' }"
               @wheel.prevent="onScaleWheel"
               @mousedown="onStageDown"
               @mousemove="onStageMove"
               @mouseup="onStageUp"
               @mouseleave="onStageUp">
            <div class="scale-stage" :style="stageStyle">
              <svg v-if="scaleImgUrl"
                   :width="imgNatW" :height="imgNatH"
                   class="scale-svg"
                   @click="onSvgClick"
                   @mousemove="onSvgMouseMove">
                <image :href="scaleImgUrl" :width="imgNatW" :height="imgNatH" />
                <!-- 比例尺线 -->
                <g v-if="scaleP1">
                  <line :x1="scaleP1.x" :y1="scaleP1.y"
                        :x2="(scaleP2 || hoverPt || scaleP1).x"
                        :y2="(scaleP2 || hoverPt || scaleP1).y"
                        stroke="#ef4444" :stroke-width="3 / stageScale"
                        :stroke-dasharray="!scaleP2 ? `${6 / stageScale},${4 / stageScale}` : 'none'" />
                  <circle :cx="scaleP1.x" :cy="scaleP1.y" :r="6 / stageScale" fill="#ef4444" />
                  <circle v-if="scaleP2" :cx="scaleP2.x" :cy="scaleP2.y" :r="6 / stageScale" fill="#ef4444" />
                  <text v-if="scaleP2 && pixelsPerMeter"
                        :x="(scaleP1.x + scaleP2.x) / 2"
                        :y="(scaleP1.y + scaleP2.y) / 2 - 10 / stageScale"
                        fill="#ef4444"
                        :font-size="14 / stageScale"
                        font-weight="700"
                        text-anchor="middle"
                        :stroke="'white'" :stroke-width="3 / stageScale" paint-order="stroke">
                    {{ scaleMetersInput }}m
                  </text>
                </g>
                <!-- 参考点 -->
                <g v-if="anchorPoint">
                  <circle :cx="anchorPoint.x" :cy="anchorPoint.y" :r="14 / stageScale"
                          fill="rgba(34,197,94,0.25)" stroke="#16a34a" :stroke-width="2 / stageScale" />
                  <circle :cx="anchorPoint.x" :cy="anchorPoint.y" :r="3 / stageScale" fill="#16a34a" />
                  <line :x1="anchorPoint.x - 20 / stageScale" :y1="anchorPoint.y"
                        :x2="anchorPoint.x + 20 / stageScale" :y2="anchorPoint.y"
                        stroke="#16a34a" :stroke-width="1 / stageScale" />
                  <line :x1="anchorPoint.x" :y1="anchorPoint.y - 20 / stageScale"
                        :x2="anchorPoint.x" :y2="anchorPoint.y + 20 / stageScale"
                        stroke="#16a34a" :stroke-width="1 / stageScale" />
                </g>
              </svg>
            </div>
            <div v-if="loadingImg" class="img-overlay muted">加载图纸中...</div>
            <!-- 视口工具按钮 (右下) -->
            <div class="viewer-actions">
              <button class="btn-icon" @click="zoomScale(1.25)" title="放大"><Plus :size="14" /></button>
              <button class="btn-icon" @click="zoomScale(1 / 1.25)" title="缩小"><Minus :size="14" /></button>
              <button class="btn-icon" @click="fitToView" title="适应窗口"><Maximize2 :size="14" /></button>
              <span class="zoom-pct mono sm">{{ Math.round(stageScale * 100) }}%</span>
            </div>
          </div>

          <!-- 工具侧栏 -->
          <aside class="scale-tools">
            <div class="tool-group">
              <h4>工具</h4>
              <button class="tool-btn"
                      :class="{ active: scaleMode === 'scale' }"
                      @click="setScaleMode('scale')">
                <Ruler :size="14" />
                <span>
                  <strong>比例尺</strong>
                  <span class="muted sm">点 2 个点画一条已知距离的线</span>
                </span>
              </button>
              <button class="tool-btn"
                      :class="{ active: scaleMode === 'anchor' }"
                      @click="setScaleMode('anchor')">
                <MapPin :size="14" />
                <span>
                  <strong>参考点</strong>
                  <span class="muted sm">点击对齐用的固定锚点 (电梯井等)</span>
                </span>
              </button>
            </div>

            <div v-if="scaleP1 && scaleP2" class="tool-group">
              <h4>实际距离</h4>
              <div class="meters-row">
                <input ref="metersInputRef" type="number" min="0" step="0.01"
                       class="ctrl ctrl-input" v-model="scaleMetersInput"
                       placeholder="米" @keyup.enter="metersInputRef?.blur()" />
                <span class="muted sm">米</span>
              </div>
              <div v-if="scaleLinePixels" class="muted sm mono">
                像素长度: {{ scaleLinePixels.toFixed(1) }} px
              </div>
            </div>

            <div class="tool-group">
              <h4>当前数据</h4>
              <div class="data-row">
                <span class="muted sm">比例尺</span>
                <strong v-if="pixelsPerMeter" class="mono t-ok">{{ pixelsPerMeter.toFixed(2) }} px/m</strong>
                <span v-else class="muted">未设置</span>
              </div>
              <div class="data-row">
                <span class="muted sm">参考点</span>
                <strong v-if="anchorPoint" class="mono t-ok">
                  ({{ Math.round(anchorPoint.x) }}, {{ Math.round(anchorPoint.y) }})
                </strong>
                <span v-else class="muted">未设置</span>
              </div>
            </div>

            <div class="tool-group">
              <button v-if="scaleP1 || anchorPoint"
                      class="ctrl ctrl-ghost" @click="clearAnnotations">
                <RotateCcw :size="13" /> 清空全部标注
              </button>
              <button v-if="scaleP1 || scaleP2"
                      class="ctrl ctrl-ghost" @click="clearScale">
                <RotateCcw :size="13" /> 仅清空比例尺
              </button>
              <button v-if="anchorPoint"
                      class="ctrl ctrl-ghost" @click="clearAnchor">
                <RotateCcw :size="13" /> 仅清空参考点
              </button>
            </div>
          </aside>
        </div>
      </div>

      <!-- ── Step 3: 选框 cropPolygon (三列布局) ── -->
      <div v-else-if="step === 3" class="step-content step3-three-col">
        <!-- 左: 楼层列表 -->
        <aside class="floor-side">
          <div class="floor-side-head">
            <h4>楼层列表 <span class="muted sm">({{ floorsSorted.length }})</span></h4>
            <div class="side-summary">
              <div class="muted sm">
                <Star :size="11" style="color:#f59e0b" />
                基准: <strong>{{ basisFloorName || '未选' }}</strong>
              </div>
              <div class="muted sm">
                <CheckCircle2 :size="11" :style="{ color: doneCropCount > 0 ? '#16a34a' : 'var(--text-3)' }" />
                已配置: <strong :class="{ 't-ok': doneCropCount > 0 }">{{ doneCropCount }} / {{ floorsSorted.length }}</strong>
              </div>
            </div>
          </div>
          <div class="floor-side-list">
            <div v-for="f in floorsSorted" :key="f.id"
                 class="floor-card"
                 :class="{ active: cropFloorId === f.id, basis: basisFloorId === f.id, done: !!cropMap[f.id]?.length }"
                 @click="setCropFloor(f.id)">
              <div class="card-name-row">
                <span class="card-name">{{ f.name }}</span>
                <span v-if="f.floor_num != null" class="muted sm mono">({{ f.floor_num }})</span>
              </div>
              <div class="card-status">
                <span v-if="basisFloorId === f.id" class="badge basis-badge" title="基准楼层">
                  <Star :size="10" /> 基准
                </span>
                <span v-if="cropFloorId === f.id" class="badge edit-badge">
                  <Pencil :size="10" /> 编辑中
                </span>
                <span v-if="cropMap[f.id]?.length" class="badge done-badge">
                  <CheckCircle2 :size="10" /> 已配置
                </span>
                <span v-else-if="cropFloorId !== f.id" class="badge pending-badge">
                  待配置
                </span>
              </div>
            </div>
          </div>
        </aside>

        <!-- 中 + 右 -->
        <div class="scale-workspace step3-workspace">
          <div ref="cropViewerEl" class="scale-viewer"
               :class="{ 'mode-scale': cropMode !== 'idle' }"
               @wheel.prevent="onCropWheel"
               @mousedown="onCropStageDown"
               @mousemove="onCropStageMove"
               @mouseup="onCropStageUp"
               @mouseleave="onCropStageUp">
            <div class="scale-stage" :style="cropStageStyle">
              <svg v-if="cropImgUrl"
                   :width="cropImgW" :height="cropImgH"
                   class="scale-svg"
                   @click="onCropSvgClick"
                   @mousemove="onCropSvgMouseMove">
                <image :href="cropImgUrl" :width="cropImgW" :height="cropImgH" />
                <!-- 选框 polygon -->
                <g v-if="currentCrop && currentCrop.length">
                  <polygon
                    :points="currentCrop.map(p => `${p.x},${p.y}`).join(' ')"
                    fill="rgba(34, 197, 94, 0.15)"
                    stroke="#16a34a"
                    :stroke-width="2 / cropStageScale"
                    stroke-dasharray="0" />
                  <!-- 顶点 -->
                  <g v-for="(p, i) in currentCrop" :key="`v${i}`">
                    <circle :cx="p.x" :cy="p.y" :r="7 / cropStageScale"
                            fill="#16a34a" stroke="white"
                            :stroke-width="2 / cropStageScale"
                            class="vertex"
                            @mousedown.stop="onVertexDown($event, i)"
                            @click.stop="onVertexClick(i)" />
                  </g>
                  <!-- 中点 (用于插入新顶点) -->
                  <g v-if="cropMode === 'edit'" v-for="(mp, i) in midpoints" :key="`m${i}`">
                    <circle :cx="mp.x" :cy="mp.y" :r="5 / cropStageScale"
                            fill="rgba(34, 197, 94, 0.4)"
                            stroke="#16a34a"
                            :stroke-width="1 / cropStageScale"
                            stroke-dasharray="2,2"
                            class="midpoint"
                            @click.stop="insertVertexAt(i)" />
                  </g>
                </g>
                <!-- 多边形绘制中: 预览线 -->
                <g v-if="cropMode === 'draw' && drawPts.length">
                  <polyline
                    :points="(drawPts.concat(hoverPt2 ? [hoverPt2] : []))
                              .map(p => `${p.x},${p.y}`).join(' ')"
                    fill="none"
                    stroke="#ef4444"
                    :stroke-width="2 / cropStageScale"
                    :stroke-dasharray="`${6 / cropStageScale},${4 / cropStageScale}`" />
                  <circle v-for="(p, i) in drawPts" :key="i"
                          :cx="p.x" :cy="p.y" :r="6 / cropStageScale"
                          :fill="i === 0 ? '#22c55e' : '#ef4444'" />
                </g>
              </svg>
            </div>
            <div v-if="loadingCrop" class="img-overlay muted">加载图纸中...</div>
            <div class="viewer-actions">
              <button class="btn-icon" @click="zoomCrop(1.25)" title="放大"><Plus :size="14" /></button>
              <button class="btn-icon" @click="zoomCrop(1 / 1.25)" title="缩小"><Minus :size="14" /></button>
              <button class="btn-icon" @click="cropFitToView" title="适应窗口"><Maximize2 :size="14" /></button>
              <span class="zoom-pct mono sm">{{ Math.round(cropStageScale * 100) }}%</span>
            </div>
          </div>

          <!-- 工具侧栏 -->
          <aside class="scale-tools">
            <div class="tool-group">
              <h4>选框模式</h4>
              <button class="tool-btn" :class="{ active: cropMode === 'rect' }"
                      @click="setCropMode('rect')">
                <Crop :size="14" />
                <span>
                  <strong>矩形</strong>
                  <span class="muted sm">拖一个矩形 (4 顶点, 可后续编辑)</span>
                </span>
              </button>
              <button class="tool-btn" :class="{ active: cropMode === 'draw' }"
                      @click="setCropMode('draw')">
                <MapPin :size="14" />
                <span>
                  <strong>多边形</strong>
                  <span class="muted sm">逐点画, 点起点闭合; 双击也闭合</span>
                </span>
              </button>
              <button class="tool-btn" :class="{ active: cropMode === 'edit' }"
                      :disabled="!currentCrop || !currentCrop.length"
                      @click="setCropMode('edit')">
                <Eye :size="14" />
                <span>
                  <strong>编辑</strong>
                  <span class="muted sm">拖顶点, 点中点插入, 点顶点删除</span>
                </span>
              </button>
            </div>

            <div class="tool-group">
              <h4>当前楼层操作</h4>
              <button class="ctrl ctrl-ghost" @click="cropResetFull">
                <Maximize2 :size="13" /> 重置为全图矩形
              </button>
              <button v-if="canCopyBasisCrop" class="ctrl ctrl-ghost" @click="copyBasisCrop">
                <Layers :size="13" /> 复制基准选框
              </button>
              <button v-if="currentCrop && currentCrop.length"
                      class="ctrl ctrl-ghost" @click="clearCurrentCrop">
                <RotateCcw :size="13" /> 清空当前楼层选框
              </button>
            </div>

            <!-- 批量同步: 突出显示 -->
            <div class="batch-apply-card">
              <div class="batch-head">
                <Layers :size="16" /> 批量同步
              </div>
              <p class="batch-desc muted sm">把当前楼层的选框一键应用到其它所有楼层</p>
              <button class="ctrl ctrl-primary batch-btn"
                      :disabled="!currentCrop?.length || floorsSorted.length < 2"
                      @click="applyCropToAllSameDim">
                <Layers :size="14" />
                应用到全部其它楼层
                <span v-if="floorsSorted.length > 1" class="batch-count">
                  ({{ floorsSorted.length - 1 }} 层)
                </span>
              </button>
            </div>

            <div class="tool-group">
              <h4>当前数据</h4>
              <div class="data-row">
                <span class="muted sm">顶点数</span>
                <strong v-if="currentCrop && currentCrop.length" class="mono t-ok">
                  {{ currentCrop.length }}
                </strong>
                <span v-else class="muted">未设置</span>
              </div>
            </div>
          </aside>
        </div>
      </div>

      <!-- ── Step 4: 上下层水平对齐 ── -->
      <div v-else-if="step === 4" class="step-content step3-three-col">
        <!-- 左: 楼层列表 -->
        <aside class="floor-side">
          <div class="floor-side-head">
            <h4>楼层列表 <span class="muted sm">({{ floorsSorted.length }})</span></h4>
            <div class="side-summary">
              <div class="muted sm">
                <Star :size="11" style="color:#f59e0b" />
                基准: <strong>{{ basisFloorName || '未选' }}</strong>
              </div>
              <div class="muted sm">
                <CheckCircle2 :size="11" :style="{ color: doneAlignCount > 0 ? '#16a34a' : 'var(--text-3)' }" />
                已对齐: <strong :class="{ 't-ok': doneAlignCount > 0 }">{{ doneAlignCount }} / {{ Math.max(0, floorsSorted.length - 1) }}</strong>
              </div>
              <div class="threshold-row">
                <span class="muted sm">误差阈值</span>
                <input type="number" min="0.05" max="5" step="0.05"
                       v-model.number="alignThresholdM"
                       class="ctrl ctrl-input threshold-input" />
                <span class="muted sm">m</span>
              </div>
            </div>
          </div>
          <div class="floor-side-list">
            <div v-for="f in floorsSorted" :key="f.id"
                 class="floor-card"
                 :class="{
                   active: alignFloorId === f.id,
                   basis: basisFloorId === f.id,
                   done: isFloorAligned(f.id),
                   'is-basis-card': basisFloorId === f.id,
                 }"
                 @click="setAlignFloor(f.id)">
              <div class="card-name-row">
                <span class="card-name">{{ f.name }}</span>
                <span v-if="f.floor_num != null" class="muted sm mono">({{ f.floor_num }})</span>
              </div>
              <div class="card-status">
                <span v-if="basisFloorId === f.id" class="badge basis-badge">
                  <Star :size="10" /> 基准 (已锁定)
                </span>
                <template v-else>
                  <span v-if="alignFloorId === f.id" class="badge edit-badge">
                    <Pencil :size="10" /> 编辑中
                  </span>
                  <span v-if="isFloorAligned(f.id)" class="badge done-badge">
                    <CheckCircle2 :size="10" /> 已对齐
                  </span>
                  <span v-else-if="alignAnchorMap[f.id]" class="badge warn-badge">
                    待确认
                  </span>
                  <span v-else-if="alignFloorId !== f.id" class="badge pending-badge">
                    待对齐
                  </span>
                </template>
              </div>
            </div>
          </div>
        </aside>

        <!-- 中 + 右 -->
        <div class="scale-workspace step3-workspace">
          <!-- SVG 视口 -->
          <div ref="alignViewerEl" class="scale-viewer"
               :class="{
                 'mode-scale': alignMode === 'set-anchor',
                 'mode-drag': alignMode === 'drag-layer',
               }"
               @wheel.prevent="onAlignWheel"
               @mousedown="onAlignStageDown"
               @mousemove="onAlignStageMove"
               @mouseup="onAlignStageUp"
               @mouseleave="onAlignStageUp">
            <div class="scale-stage" :style="alignStageStyle">
              <svg v-if="alignImgUrl"
                   :width="alignCanvasW" :height="alignCanvasH"
                   class="scale-svg svg-overflow-visible"
                   @click="onAlignSvgClick">
                <!-- 基准图 (固定锁死, 不变形) -->
                <image v-if="alignBasisImgUrl && alignFloorId !== basisFloorId"
                       :href="alignBasisImgUrl"
                       :width="alignBasisImgW" :height="alignBasisImgH"
                       :opacity="basisOpacity" />

                <!-- 当前层 (随 anchor + offset 平移) -->
                <g v-if="alignFloorId !== basisFloorId" :transform="currentLayerTransform">
                  <image :href="alignImgUrl"
                         :width="alignImgW" :height="alignImgH"
                         :opacity="currentOpacity" />
                  <!-- 当前层 anchor (在当前层坐标系内, 自动随平移) -->
                  <g v-if="currentAnchor">
                    <circle :cx="currentAnchor.x" :cy="currentAnchor.y"
                            :r="14 / alignStageScale"
                            fill="rgba(34,197,94,0.30)"
                            stroke="#16a34a"
                            :stroke-width="2 / alignStageScale" />
                    <circle :cx="currentAnchor.x" :cy="currentAnchor.y"
                            :r="3 / alignStageScale"
                            fill="#16a34a" />
                    <line :x1="currentAnchor.x - 22 / alignStageScale" :y1="currentAnchor.y"
                          :x2="currentAnchor.x + 22 / alignStageScale" :y2="currentAnchor.y"
                          stroke="#16a34a" :stroke-width="1.5 / alignStageScale" />
                    <line :x1="currentAnchor.x" :y1="currentAnchor.y - 22 / alignStageScale"
                          :x2="currentAnchor.x" :y2="currentAnchor.y + 22 / alignStageScale"
                          stroke="#16a34a" :stroke-width="1.5 / alignStageScale" />
                  </g>
                </g>

                <!-- 基准本身被选中时, 不需 transform -->
                <image v-if="alignFloorId === basisFloorId"
                       :href="alignImgUrl"
                       :width="alignImgW" :height="alignImgH" />

                <!-- 基准 anchor 标记 (始终 100% 不透明, 在最上层, 不受 basisOpacity 影响) -->
                <g v-if="basisAnchorAbs">
                  <circle :cx="basisAnchorAbs.x" :cy="basisAnchorAbs.y"
                          :r="14 / alignStageScale"
                          fill="rgba(245, 158, 11, 0.40)"
                          stroke="#d97706"
                          :stroke-width="2.5 / alignStageScale" />
                  <circle :cx="basisAnchorAbs.x" :cy="basisAnchorAbs.y"
                          :r="3 / alignStageScale"
                          fill="#d97706" />
                  <line :x1="basisAnchorAbs.x - 22 / alignStageScale" :y1="basisAnchorAbs.y"
                        :x2="basisAnchorAbs.x + 22 / alignStageScale" :y2="basisAnchorAbs.y"
                        stroke="#d97706" :stroke-width="2 / alignStageScale" />
                  <line :x1="basisAnchorAbs.x" :y1="basisAnchorAbs.y - 22 / alignStageScale"
                        :x2="basisAnchorAbs.x" :y2="basisAnchorAbs.y + 22 / alignStageScale"
                        stroke="#d97706" :stroke-width="2 / alignStageScale" />
                </g>
              </svg>
            </div>
            <div v-if="loadingAlign" class="img-overlay muted">加载图纸中...</div>
            <div class="viewer-actions">
              <button class="btn-icon" @click="zoomAlign(1.25)" title="放大"><Plus :size="14" /></button>
              <button class="btn-icon" @click="zoomAlign(1 / 1.25)" title="缩小"><Minus :size="14" /></button>
              <button class="btn-icon" @click="alignFitToView" title="适应窗口"><Maximize2 :size="14" /></button>
              <span class="zoom-pct mono sm">{{ Math.round(alignStageScale * 100) }}%</span>
            </div>
          </div>

          <!-- 工具侧栏 -->
          <aside class="scale-tools">
            <!-- 当前楼层是基准时, 提示锁定 -->
            <div v-if="alignFloorId === basisFloorId" class="tool-group">
              <h4>当前楼层</h4>
              <div class="muted sm" style="line-height:1.5">
                <Star :size="13" style="color:#f59e0b; vertical-align:-2px" /> 这是基准楼层。锚点已在 Step 2 中设置, 此步骤无需操作。<br/>
                请从左侧切换到其它楼层进行对齐。
              </div>
              <div class="data-row">
                <span class="muted sm">基准锚点</span>
                <strong v-if="anchorPoint" class="mono t-ok">
                  ({{ Math.round(anchorPoint.x) }}, {{ Math.round(anchorPoint.y) }})
                </strong>
                <span v-else class="muted">未设置</span>
              </div>
            </div>

            <!-- 非基准楼层: 标定 + 拖动 + 微调 + 确认 -->
            <template v-else>
              <div class="tool-group">
                <h4>操作模式</h4>
                <button class="tool-btn"
                        :class="{ active: alignMode === 'set-anchor' }"
                        @click="setAlignModeFn('set-anchor')">
                  <MapPin :size="14" />
                  <span>
                    <strong>{{ currentAnchor ? '重新标定锚点' : '标定锚点' }}</strong>
                    <span class="muted sm">点击图纸 = 设当前层锚点 (与基准同一物理位置)</span>
                  </span>
                </button>
                <button class="tool-btn"
                        :class="{ active: alignMode === 'drag-layer' }"
                        :disabled="!currentAnchor"
                        @click="setAlignModeFn('drag-layer')">
                  <ArrowDownUp :size="14" />
                  <span>
                    <strong>拖动当前层</strong>
                    <span class="muted sm">鼠标拖 = 微调偏移 (锚点已设后可用)</span>
                  </span>
                </button>
              </div>

              <!-- 基准对照 -->
              <div class="tool-group">
                <h4>不透明度</h4>
                <div class="opacity-row">
                  <span class="muted sm">基准</span>
                  <input type="range" min="0.2" max="1" step="0.05" v-model.number="basisOpacity" />
                  <span class="muted sm mono">{{ Math.round(basisOpacity * 100) }}%</span>
                </div>
                <div class="opacity-row">
                  <span class="muted sm">当前</span>
                  <input type="range" min="0.1" max="1" step="0.05" v-model.number="currentOpacity" />
                  <span class="muted sm mono">{{ Math.round(currentOpacity * 100) }}%</span>
                </div>
              </div>

              <!-- 偏移误差 + 阈值 -->
              <div v-if="currentAnchor" class="tool-group">
                <h4>对齐质量</h4>
                <div v-if="pixelsPerMeter" class="offset-meter-panel" :class="errorClass">
                  <div class="offset-row">
                    <span class="muted sm">当前偏移</span>
                    <strong class="mono offset-value">
                      {{ (currentOffsetMeters || 0).toFixed(3) }} m
                    </strong>
                  </div>
                  <div class="offset-row sm muted">
                    {{ Math.round(Math.sqrt(currentOffsetX ** 2 + currentOffsetY ** 2)) }} px
                    · 阈值 {{ alignThresholdM }}m
                  </div>
                </div>
                <div v-else class="muted sm" style="padding:6px 0">
                  ⚠ 基准比例尺未设置, 无法计算米数
                </div>
              </div>

              <!-- 微调按钮 -->
              <div v-if="currentAnchor" class="tool-group">
                <h4>微调按钮 (像素)</h4>
                <div class="nudge-grid">
                  <button class="btn-icon nudge-btn" @click="nudgeOffset(0, -1)" title="↑"><ChevronUp :size="14" /></button>
                  <button class="btn-icon nudge-btn" @click="nudgeOffset(-1, 0)" title="←"><ChevronLeft :size="14" /></button>
                  <button class="btn-icon nudge-btn" @click="nudgeOffset(1, 0)" title="→"><ChevronRight :size="14" /></button>
                  <button class="btn-icon nudge-btn" @click="nudgeOffset(0, 1)" title="↓"><ChevronDown :size="14" /></button>
                </div>
                <div class="nudge-step">
                  <span class="muted sm">步长</span>
                  <select v-model.number="nudgeStep" class="ctrl ctrl-input nudge-step-input">
                    <option :value="1">1 px</option>
                    <option :value="5">5 px</option>
                    <option :value="10">10 px</option>
                    <option :value="50">50 px</option>
                  </select>
                </div>
              </div>

              <!-- 确认对齐 (主操作) -->
              <div class="tool-group">
                <button class="ctrl ctrl-primary confirm-btn"
                        :disabled="!canConfirmAlign"
                        @click="confirmAlignment">
                  <CheckCircle2 :size="14" />
                  {{ confirmedAlignSet.has(alignFloorId) ? '已确认对齐 ✓' : '确认本层对齐' }}
                </button>
                <p class="muted sm" style="margin:6px 0 0; line-height:1.4">
                  必须先标定锚点 + 误差 ≤ {{ alignThresholdM }}m, 才能确认。<br/>
                  仅切换楼层不算对齐。
                </p>
              </div>

              <!-- 数据 + 清空 -->
              <div class="tool-group">
                <h4>数据</h4>
                <div class="data-row">
                  <span class="muted sm">本层锚点</span>
                  <strong v-if="currentAnchor" class="mono t-ok">
                    ({{ Math.round(currentAnchor.x) }}, {{ Math.round(currentAnchor.y) }})
                  </strong>
                  <span v-else class="muted">未设置</span>
                </div>
                <div class="data-row">
                  <span class="muted sm">微调偏移</span>
                  <strong class="mono">
                    ({{ Math.round(currentOffsetX) }}, {{ Math.round(currentOffsetY) }})
                  </strong>
                </div>
              </div>

              <div class="tool-group">
                <button v-if="currentAnchor" class="ctrl ctrl-ghost" @click="clearCurrentAnchor">
                  <RotateCcw :size="13" /> 清空本层锚点
                </button>
                <button v-if="currentOffsetX !== 0 || currentOffsetY !== 0"
                        class="ctrl ctrl-ghost" @click="resetCurrentOffset">
                  <RotateCcw :size="13" /> 复位微调偏移
                </button>
              </div>
            </template>
          </aside>
        </div>
      </div>

      <!-- ── Step 5: 地图位置校准 ── -->
      <div v-else-if="step === 5" class="step-content step5-position">
        <!-- 顶部状态条 -->
        <div class="step5-status">
          <div class="status-item">
            <MapPin :size="13" style="color:#3b82f6" />
            <span>区域中心</span>
            <strong class="mono">{{ posCenter ? `${posCenter[0].toFixed(6)}, ${posCenter[1].toFixed(6)}` : '—' }}</strong>
          </div>
          <div class="status-item">
            <Star :size="13" style="color:#f59e0b" />
            <span>基准</span>
            <strong>{{ basisFloorName || '未选' }}</strong>
            <span v-if="basisFloor && basisFloor.image_width" class="muted sm">
              ({{ basisFloor.image_width }}×{{ basisFloor.image_height }})
            </span>
          </div>
          <div class="status-item">
            <span>对角宽度</span>
            <strong class="mono">{{ posDiagMeters ? posDiagMeters.toFixed(1) + ' m' : '—' }}</strong>
          </div>
          <div class="status-item">
            <span>旋转</span>
            <strong class="mono">{{ posRotate.toFixed(1) }}°</strong>
          </div>
        </div>

        <!-- 主体: 左地图 + 右控制 -->
        <div class="step5-body">
          <!-- 左: 地图容器 + 叠加层 -->
          <div class="step5-map-wrap">
            <div ref="step5MapEl" class="step5-map"></div>
            <!-- 图纸叠加 div (绝对定位在 map 容器之上) -->
            <div v-if="basisFloor && step5MapReady"
                 ref="step5OverlayEl"
                 class="step5-overlay"
                 :class="{ dragging: posDragging }"
                 :style="overlayStyle"
                 @mousedown="onOverlayDown">
              <img :src="posOverlayImgUrl"
                   :style="{ transform: `rotate(${posRotate}deg)` }"
                   class="step5-overlay-img"
                   draggable="false" />
              <!-- 中心十字标 -->
              <div v-if="posShowCenter" class="step5-overlay-cross"></div>
            </div>
            <!-- 区域边界 SVG（叠在图纸之上，始终可见）-->
            <svg v-if="step5MapReady && boundaryPolyScreenPoints.length > 0"
                 class="step5-boundary-svg">
              <polygon
                :points="boundaryPolyScreenPoints.map(p => `${p.x},${p.y}`).join(' ')"
                fill="rgba(239,68,68,0.06)"
                stroke="#ef4444"
                stroke-width="2.5"
                stroke-dasharray="10,5"
                stroke-linejoin="round"
              />
            </svg>
            <!-- 浮层提示 -->
            <div v-if="step5MapReady" class="step5-tip muted sm">
              拖图纸平移 · 滚轮缩放地图 · 右侧控制旋转/透明度
            </div>
          </div>

          <!-- 右: 控制面板 -->
          <aside class="step5-panel">
            <h4 class="panel-title">图纸叠加控制</h4>

            <!-- 透明度 -->
            <div class="ctrl-block">
              <div class="ctrl-head">
                <span>透明度</span>
                <span class="mono">{{ posOpacity }}%</span>
              </div>
              <input type="range" min="10" max="100" step="5"
                     v-model.number="posOpacity" class="slider" />
            </div>

            <!-- 旋转 -->
            <div class="ctrl-block">
              <div class="ctrl-head">
                <span>旋转角度</span>
                <span class="mono">{{ posRotate.toFixed(1) }}°</span>
              </div>
              <input type="range" min="-180" max="180" step="0.5"
                     v-model.number="posRotate" class="slider" />
              <div class="rotate-quick">
                <button class="ctrl ctrl-ghost ctrl-xs" @click="posRotate = 0">0°</button>
                <button class="ctrl ctrl-ghost ctrl-xs" @click="posRotate = (posRotate + 90 + 540) % 360 - 180">+90°</button>
                <button class="ctrl ctrl-ghost ctrl-xs" @click="posRotate = (posRotate - 90 + 540) % 360 - 180">-90°</button>
                <button class="ctrl ctrl-ghost ctrl-xs" @click="posRotate = 180">180°</button>
              </div>
            </div>

            <!-- 缩放 (整 stack) -->
            <div class="ctrl-block">
              <div class="ctrl-head">
                <span>整体缩放</span>
                <span class="mono">{{ Math.round(posScale * 100) }}%</span>
              </div>
              <input type="range" min="0.2" max="3" step="0.01"
                     v-model.number="posScale" class="slider" />
              <div class="rotate-quick">
                <button class="ctrl ctrl-ghost ctrl-xs" @click="posScale = 1">1×</button>
                <button class="ctrl ctrl-ghost ctrl-xs" @click="posScale = Math.max(0.2, posScale - 0.05)">−5%</button>
                <button class="ctrl ctrl-ghost ctrl-xs" @click="posScale = Math.min(3, posScale + 0.05)">+5%</button>
              </div>
              <p class="muted sm panel-note">
                按 Step 2 比例尺 (1 px = {{ pixelsPerMeter ? (1/pixelsPerMeter).toFixed(3) : '—' }} m) 计算图纸物理大小, 再按整体缩放微调
              </p>
            </div>

            <!-- 微调 (键盘步长 = 0.5m, Shift+方向 = 5m) -->
            <div class="ctrl-block">
              <div class="ctrl-head"><span>位置微调</span></div>
              <div class="nudge-grid">
                <span></span>
                <button class="ctrl ctrl-ghost ctrl-xs" @click="nudgePos(0, -1)" title="向北 0.5m">↑</button>
                <span></span>
                <button class="ctrl ctrl-ghost ctrl-xs" @click="nudgePos(-1, 0)" title="向西 0.5m">←</button>
                <button class="ctrl ctrl-ghost ctrl-xs" @click="recenterToArea" title="重置到区域中心">●</button>
                <button class="ctrl ctrl-ghost ctrl-xs" @click="nudgePos(1, 0)" title="向东 0.5m">→</button>
                <span></span>
                <button class="ctrl ctrl-ghost ctrl-xs" @click="nudgePos(0, 1)" title="向南 0.5m">↓</button>
                <span></span>
              </div>
            </div>

            <!-- 显隐 -->
            <div class="ctrl-block">
              <div class="ctrl-head"><span>显示</span></div>
              <label class="ctrl-check">
                <input type="checkbox" v-model="posShowCenter" />
                显示中心十字标
              </label>
              <label class="ctrl-check">
                <input type="checkbox" v-model="posShowBoundary" @change="redrawAreaBoundary" />
                显示区域边界（AMap 底层）
              </label>
            </div>

            <!-- 重置 -->
            <div class="ctrl-block">
              <button class="ctrl ctrl-primary ctrl-sm full" @click="autoFitToBoundary"
                      :disabled="!area?.boundaryPolygon?.length || !basisFloor">
                <Target :size="12" /> 自动贴合边界
              </button>
              <button class="ctrl ctrl-ghost ctrl-sm full" @click="resetPositionFromOriginal">
                <RefreshCw :size="12" /> 重置为初始 (按 Step 2 比例尺)
              </button>
              <button class="ctrl ctrl-ghost ctrl-sm full" @click="recenterToArea">
                <MapPin :size="12" /> 平移到区域中心
              </button>
            </div>
          </aside>
        </div>
      </div>
    </div>

    <!-- 底栏 (仅状态信息, 按钮已迁移到顶栏) -->
    <footer class="wizard-foot">
      <div class="foot-info muted sm">
        <template v-if="floors.length">
          已添加 {{ floors.length }} 个楼层
        </template>
        <template v-else>
          请先在 Step 1 上传图纸
        </template>
      </div>
    </footer>

    <!-- 图纸预览弹窗 (支持滚轮缩放 + 拖拽平移) -->
    <div v-if="previewVisible" class="preview-modal" @click.self="closePreview">
      <div class="preview-box">
        <header class="preview-head">
          <div class="preview-title">
            <span>{{ previewU?.name || '' }}</span>
            <span v-if="previewU?.image_type" class="badge-type" :class="previewU.image_type">
              {{ previewU.image_type.toUpperCase() }}
            </span>
            <span class="muted sm mono">缩放 {{ Math.round(previewScale * 100) }}%</span>
          </div>
          <div class="preview-controls">
            <button class="btn-icon" @click="previewZoom(1 / 1.25)" title="缩小">
              <Minus :size="14" />
            </button>
            <button class="btn-icon" @click="previewZoom(1.25)" title="放大">
              <Plus :size="14" />
            </button>
            <button class="btn-icon" @click="previewReset" title="复位">
              <Maximize2 :size="14" />
            </button>
            <button class="btn-icon" @click="closePreview" title="关闭 (Esc)">
              <X :size="14" />
            </button>
          </div>
        </header>
        <div class="preview-canvas"
             @wheel.prevent="onPreviewWheel"
             @mousedown="onPreviewDown"
             @mousemove="onPreviewMove"
             @mouseup="onPreviewUp"
             @mouseleave="onPreviewUp">
          <img v-if="previewUrl" :src="previewUrl"
               :style="previewImgStyle" draggable="false" />
          <div v-else class="muted preview-loading">加载图纸中...</div>
        </div>
        <footer class="preview-foot muted sm">
          滚轮缩放 · 拖动平移 · Esc 关闭
        </footer>
      </div>
    </div>

    <NfToast v-model:visible="toast.visible" :message="toast.msg" :type="toast.type" />
  </div>
</template>

<script setup>
import { ref, reactive, computed, watch, onMounted, onUnmounted, nextTick } from 'vue'
import {
  ArrowLeft, Layers, Check, ChevronRight, ChevronLeft, ChevronUp, ChevronDown,
  Upload, Ruler, Crop, ArrowDownUp, MapPin,
  CheckCircle2, XCircle, Loader2, RotateCcw, X,
  RefreshCw, Trash2,
  Eye, Plus, Minus, Maximize2, Star, Pencil, Target,
} from 'lucide-vue-next'
import { api } from '../api'
import NfToast from '../components/NfToast.vue'
import NfPagination from '../components/NfPagination.vue'

const props = defineProps({
  area: { type: Object, required: true },     // { id, name, ... }
  // 主地图 instance, Step 5 需要; 其它 step 用各自的 canvas
  map: { type: Object, default: null },
})
const emit = defineEmits(['done', 'cancel'])

const STEPS = [
  { key: 'upload',   label: '上传图纸' },
  { key: 'scale',    label: '基准比例 + 参考点' },
  { key: 'crop',     label: '选框' },
  { key: 'align',    label: '上下层对齐' },
  { key: 'position', label: '地图位置' },
]

const step = ref(1)
const floors = ref([])  // 已上传成功的楼层数据 [{id, name, floor_num, image_path, ...}, ...]

// ── Step 1 状态 ──
const uploads = ref([])     // [{ uid, file, status: 'uploading'|'ok'|'failed', error, parsedName, parsedNum, id, name, floor_num, image_type }]
let _uidSeq = 0
const fileInput = ref(null)
const pgPage = ref(1)
const pgSize = ref(10)

const successCount = computed(() => uploads.value.filter(u => u.status === 'ok').length)
const failedCount = computed(() => uploads.value.filter(u => u.status === 'failed').length)
const uploadingCount = computed(() => uploads.value.filter(u => u.status === 'uploading').length)

// 按 floor_num 升序; 没有 floor_num 的项放到末尾. 允许重复值.
const sortedUploads = computed(() => {
  return uploads.value.slice().sort((a, b) => {
    const an = a.floor_num
    const bn = b.floor_num
    if (an == null && bn == null) return a.uid - b.uid
    if (an == null) return 1
    if (bn == null) return -1
    return an - bn || a.uid - b.uid
  })
})
const pagedUploads = computed(() => {
  const s = (pgPage.value - 1) * pgSize.value
  return sortedUploads.value.slice(s, s + pgSize.value)
})
watch(pgSize, () => { pgPage.value = 1 })
// uploads 数量变化时, 如果当前页超出 → 回到最后一页
watch(() => uploads.value.length, (n) => {
  const totalPages = Math.max(1, Math.ceil(n / pgSize.value))
  if (pgPage.value > totalPages) pgPage.value = totalPages
})
const toast = reactive({ visible: false, msg: '', type: 'success' })
function showToast(msg, type = 'success') {
  toast.msg = msg; toast.type = type; toast.visible = true
}

// 下一步是否可用 (各 step 的前置条件)
const canNext = computed(() => {
  if (step.value === 1) return successCount.value > 0
  if (step.value === 2) return pixelsPerMeter.value != null && anchorPoint.value != null
  // Step 3: 选框可选 (不设 = 用全图), 但绘制中不允许跳走
  if (step.value === 3) return cropMode.value !== 'draw' || drawPts.value.length === 0
  if (step.value === 4) return true   // 占位, P4.5
  return false
})

// ── Step 1: 上传 ──
function fmtBytes(n) {
  if (!n) return '—'
  const u = ['B', 'KB', 'MB', 'GB']
  let i = 0
  while (n >= 1024 && i < u.length - 1) { n /= 1024; i++ }
  return `${n.toFixed(n >= 10 ? 0 : 1)} ${u[i]}`
}

// 从文件名解析楼层名 + floor_num: "1F.pdf" / "B1.pdf" / "F12.pdf" / "basement-1.pdf" / "L3.pdf"
function parseFilename(name) {
  const stem = name.replace(/\.[^.]+$/, '').trim()
  // 试模式 (按优先级):
  // 1. F12 / 12F / L12 / 12L  (上层)
  // 2. B1 / -1F (地下)
  // 3. G / GF / G/F (一层)
  // 4. 纯数字 12 → 12F
  let m
  m = stem.match(/^(?:F|L)(\d+)$/i)
  if (m) return { name: `${m[1]}F`, num: parseInt(m[1]) }
  m = stem.match(/^(\d+)(?:F|L)$/i)
  if (m) return { name: `${m[1]}F`, num: parseInt(m[1]) }
  m = stem.match(/^B(\d+)$/i)
  if (m) return { name: `B${m[1]}`, num: -parseInt(m[1]) }
  m = stem.match(/^-(\d+)F?$/i)
  if (m) return { name: `B${m[1]}`, num: -parseInt(m[1]) }
  if (/^G(F)?$/i.test(stem)) return { name: '1F', num: 1 }
  m = stem.match(/^\d+$/)
  if (m) return { name: `${stem}F`, num: parseInt(stem) }
  // 兜底: 用 stem 作楼层名, 不解析号
  return { name: stem, num: null }
}

function onFileInput(e) {
  const files = Array.from(e.target.files || [])
  e.target.value = ''  // 允许同名文件再次选择
  addFiles(files)
}
function addFiles(files) {
  for (const f of files) {
    const ext = f.name.split('.').pop().toLowerCase()
    if (!['pdf', 'png', 'jpg', 'jpeg'].includes(ext)) {
      showToast(`跳过不支持的格式: ${f.name}`, 'error')
      continue
    }
    const parsed = parseFilename(f.name)
    const u = reactive({
      uid: ++_uidSeq,
      file: f,
      status: 'uploading',
      error: '',
      parsedName: parsed.name,
      parsedNum: parsed.num,
      id: null,
      name: parsed.name,
      floor_num: parsed.num,
      image_type: null,
    })
    uploads.value.push(u)
    doUpload(u)
  }
}

async function doUpload(u) {
  u.status = 'uploading'
  u.error = ''
  const fd = new FormData()
  fd.append('image', u.file)
  fd.append('name', u.name || u.parsedName)
  if (u.floor_num != null && u.floor_num !== '') fd.append('floor_num', String(u.floor_num))
  try {
    const created = await api.upload(`/api/areas/${props.area.id}/floors`, fd)
    u.status = 'ok'
    u.id = created.id
    u.name = created.name
    u.floor_num = created.floor_num
    u.image_type = created.image_type
    u.original_filename = created.original_filename
    u.file_size = created.file_size
    // 同步加入 floors 集合
    if (!floors.value.find(f => f.id === created.id)) floors.value.push(created)
  } catch (e) {
    u.status = 'failed'
    u.error = e.message || '上传失败'
  }
}

function retryUpload(u) { doUpload(u) }

// 已成功上传的楼层 → 选新文件覆盖原图纸 (PUT /api/floors/:id/image)
function triggerReupload(u) {
  if (u.status !== 'ok' || !u.id) return
  const fi = document.createElement('input')
  fi.type = 'file'
  fi.accept = '.pdf,.png,.jpg,.jpeg'
  fi.onchange = async (e) => {
    const f = e.target.files?.[0]
    if (!f) return
    u.status = 'uploading'
    u.error = ''
    const fd = new FormData()
    fd.append('image', f)
    try {
      const updated = await api.uploadPut(`/api/floors/${u.id}/image`, fd)
      u.file = f
      u.image_type = updated.image_type
      u.status = 'ok'
      const idx = floors.value.findIndex(f2 => f2.id === u.id)
      if (idx >= 0) floors.value[idx] = updated
      showToast('图纸已更新', 'success')
    } catch (err) {
      u.status = 'failed'
      u.error = err.message || '更新失败'
    }
  }
  fi.click()
}

async function removeUpload(u) {
  // 已上传成功 → 调 DELETE
  if (u.status === 'ok' && u.id) {
    try {
      await api.delete(`/api/floors/${u.id}`)
      floors.value = floors.value.filter(f => f.id !== u.id)
    } catch (e) {
      showToast(e.message || '删除失败', 'error')
      return
    }
  }
  uploads.value = uploads.value.filter(x => x.uid !== u.uid)
}

async function renameUpload(u) {
  if (u.status !== 'ok' || !u.id) return
  const body = {}
  if (u.name) body.name = u.name
  if (u.floor_num !== '' && u.floor_num != null) body.floor_num = parseInt(u.floor_num)
  try {
    const updated = await api.put(`/api/floors/${u.id}`, body)
    const idx = floors.value.findIndex(f => f.id === u.id)
    if (idx >= 0) floors.value[idx] = updated
  } catch (e) {
    showToast('改名失败: ' + (e.message || ''), 'error')
  }
}

// ── Step 2: 基准比例尺 + 参考点 ──
const basisFloorId = ref(null)
const scaleImgUrl = ref('')
const imgNatW = ref(1000)
const imgNatH = ref(1000)
const loadingImg = ref(false)
const scaleViewerEl = ref(null)
const metersInputRef = ref(null)

// SVG 视口的 zoom/pan
const stageScale = ref(1)
const stageTx = ref(0)
const stageTy = ref(0)
const stageStyle = computed(() => ({
  transform: `translate(${stageTx.value}px, ${stageTy.value}px) scale(${stageScale.value})`,
  transformOrigin: 'top left',
}))

// 比例尺 / 参考点 标注
const scaleMode = ref('idle')   // 'idle' | 'scale' | 'anchor'
const scaleP1 = ref(null)
const scaleP2 = ref(null)
const hoverPt = ref(null)
const scaleMetersInput = ref('')
const anchorPoint = ref(null)

const floorsSorted = computed(() => {
  return uploads.value
    .filter(u => u.status === 'ok')
    .slice()
    .sort((a, b) => {
      if (a.floor_num == null && b.floor_num == null) return a.uid - b.uid
      if (a.floor_num == null) return 1
      if (b.floor_num == null) return -1
      return a.floor_num - b.floor_num
    })
})

const scaleLinePixels = computed(() => {
  if (!scaleP1.value || !scaleP2.value) return null
  const dx = scaleP2.value.x - scaleP1.value.x
  const dy = scaleP2.value.y - scaleP1.value.y
  return Math.sqrt(dx * dx + dy * dy)
})
const pixelsPerMeter = computed(() => {
  const px = scaleLinePixels.value
  const m = Number(scaleMetersInput.value)
  if (!px || !m || m <= 0) return null
  return px / m
})

// 进入 Step 2 时初始化
watch(step, async (n) => {
  if (n === 2) {
    if (!basisFloorId.value && floorsSorted.value.length) {
      // 默认: 优先选 floor_num=1 (一层); 否则取排序后第一项
      const lvl1 = floorsSorted.value.find(f => f.floor_num === 1)
      basisFloorId.value = lvl1 ? lvl1.id : floorsSorted.value[0].id
    }
    if (basisFloorId.value) await loadBasisImage()
    // 恢复已保存的比例尺标注 (重新编辑时 scaleP1/P2 为空，从 ruler_data 补回)
    const bf = floors.value.find(f => f.id === basisFloorId.value)
    if (bf?.ruler_data && !scaleP1.value) {
      const rd = bf.ruler_data
      if (rd.p1 && rd.p2) {
        scaleP1.value = rd.p1
        scaleP2.value = rd.p2
        scaleMetersInput.value = String(rd.meters ?? '')
      }
    }
  } else {
    // 离开 Step 2: 不释放 url, 用户回来还要看
  }
})

async function loadBasisImage() {
  if (!basisFloorId.value) return
  loadingImg.value = true
  try {
    const token = localStorage.getItem('netflex_token')
    const resp = await fetch(`/api/floors/${basisFloorId.value}/image`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {}
    })
    if (!resp.ok) throw new Error('加载图纸失败')
    const blob = await resp.blob()
    if (scaleImgUrl.value) URL.revokeObjectURL(scaleImgUrl.value)
    scaleImgUrl.value = URL.createObjectURL(blob)
    // 取自然尺寸
    const img = new Image()
    await new Promise((res, rej) => {
      img.onload = res; img.onerror = rej; img.src = scaleImgUrl.value
    })
    imgNatW.value = img.naturalWidth || 1000
    imgNatH.value = img.naturalHeight || 1000
    await nextTick()
    fitToView()
  } catch (e) {
    showToast(e.message || '加载图纸失败', 'error')
  } finally {
    loadingImg.value = false
  }
}

function fitToView() {
  if (!scaleViewerEl.value) return
  const rect = scaleViewerEl.value.getBoundingClientRect()
  if (!rect.width || !rect.height) return
  const sx = rect.width / imgNatW.value
  const sy = rect.height / imgNatH.value
  const s = Math.min(sx, sy) * 0.92
  stageScale.value = s
  stageTx.value = (rect.width - imgNatW.value * s) / 2
  stageTy.value = (rect.height - imgNatH.value * s) / 2
}

function setBasis(id) {
  if (basisFloorId.value === id) return
  if (scaleP1.value || anchorPoint.value) {
    showToast('切换基准已清空之前的标注', 'info')
    clearAnnotations()
  }
  basisFloorId.value = id
  loadBasisImage()
}

function setScaleMode(m) {
  scaleMode.value = scaleMode.value === m ? 'idle' : m
}

function clearAnnotations() {
  scaleP1.value = null; scaleP2.value = null
  scaleMetersInput.value = ''
  anchorPoint.value = null
  scaleMode.value = 'idle'
}
function clearScale() {
  scaleP1.value = null; scaleP2.value = null
  scaleMetersInput.value = ''
}
function clearAnchor() { anchorPoint.value = null }

// SVG 点击 → 取图纸像素坐标
function svgPointFromEvent(e) {
  const svg = e.currentTarget
  const pt = svg.createSVGPoint()
  pt.x = e.clientX; pt.y = e.clientY
  return pt.matrixTransform(svg.getScreenCTM().inverse())
}

function onSvgClick(e) {
  if (scaleMode.value === 'idle') return
  if (_panMoved) { _panMoved = false; return }   // 拖动结束的 click 不计数
  const p = svgPointFromEvent(e)
  if (scaleMode.value === 'scale') {
    if (!scaleP1.value) {
      scaleP1.value = { x: p.x, y: p.y }
    } else if (!scaleP2.value) {
      scaleP2.value = { x: p.x, y: p.y }
      hoverPt.value = null
      nextTick(() => metersInputRef.value?.focus())
    } else {
      // 已有线 → 重画
      scaleP1.value = { x: p.x, y: p.y }
      scaleP2.value = null
      scaleMetersInput.value = ''
    }
  } else if (scaleMode.value === 'anchor') {
    anchorPoint.value = { x: p.x, y: p.y }
    scaleMode.value = 'idle'
  }
}

function onSvgMouseMove(e) {
  if (scaleMode.value === 'scale' && scaleP1.value && !scaleP2.value) {
    const p = svgPointFromEvent(e)
    hoverPt.value = { x: p.x, y: p.y }
  }
}

// 视口缩放 (鼠标位置为锚)
function zoomScale(factor) {
  if (!scaleViewerEl.value) return
  const rect = scaleViewerEl.value.getBoundingClientRect()
  const cx = rect.width / 2, cy = rect.height / 2
  zoomAt(factor, cx, cy)
}
function zoomAt(factor, cx, cy) {
  const ns = Math.max(0.05, Math.min(40, stageScale.value * factor))
  const ratio = ns / stageScale.value
  stageTx.value = cx - (cx - stageTx.value) * ratio
  stageTy.value = cy - (cy - stageTy.value) * ratio
  stageScale.value = ns
}
function onScaleWheel(e) {
  if (!scaleViewerEl.value) return
  const rect = scaleViewerEl.value.getBoundingClientRect()
  const cx = e.clientX - rect.left
  const cy = e.clientY - rect.top
  zoomAt(e.deltaY < 0 ? 1.15 : 1 / 1.15, cx, cy)
}

// 视口拖动平移 (在 idle 模式 OR 鼠标中键 OR 按住 Space — 这里简单用空模式拖)
let _panStart3 = null
let _panMoved = false
function onStageDown(e) {
  // 只在 idle 模式接受拖动 (避免与点击冲突)
  if (scaleMode.value !== 'idle') return
  _panStart3 = { x: e.clientX - stageTx.value, y: e.clientY - stageTy.value }
  _panMoved = false
}
function onStageMove(e) {
  if (!_panStart3) return
  const nx = e.clientX - _panStart3.x
  const ny = e.clientY - _panStart3.y
  if (Math.abs(nx - stageTx.value) > 1 || Math.abs(ny - stageTy.value) > 1) {
    _panMoved = true
  }
  stageTx.value = nx; stageTy.value = ny
}
function onStageUp() { _panStart3 = null }

// ── Step 3: 选框 cropPolygon ──
const cropFloorId = ref(null)
const cropImgUrl = ref('')
const cropImgW = ref(1000)
const cropImgH = ref(1000)
const loadingCrop = ref(false)
const cropViewerEl = ref(null)
const cropStageScale = ref(1)
const cropStageTx = ref(0)
const cropStageTy = ref(0)
const cropStageStyle = computed(() => ({
  transform: `translate(${cropStageTx.value}px, ${cropStageTy.value}px) scale(${cropStageScale.value})`,
  transformOrigin: 'top left',
}))

// 每层独立的 crop polygon: { floorId: [{x,y},...] }
const cropMap = reactive({})
const originalCropHad = new Set()   // 进入 Step 3 时 DB 已有 crop 的楼层 ID
const cropMode = ref('idle')   // 'idle' | 'rect' | 'draw' | 'edit'
const drawPts = ref([])        // 多边形绘制中的点
const hoverPt2 = ref(null)
let _rectStart = null

const currentCrop = computed({
  get() { return cropMap[cropFloorId.value] || null },
  set(v) {
    if (cropFloorId.value == null) return
    if (v == null) delete cropMap[cropFloorId.value]
    else cropMap[cropFloorId.value] = v
  },
})

const doneCropCount = computed(() => {
  return floorsSorted.value.filter(f => cropMap[f.id]?.length).length
})

const basisFloorName = computed(() => {
  const f = floorsSorted.value.find(f => f.id === basisFloorId.value)
  return f ? f.name + (f.floor_num != null ? ` (${f.floor_num})` : '') : ''
})

const currentFloorName = computed(() => {
  const f = floorsSorted.value.find(f => f.id === cropFloorId.value)
  return f ? f.name + (f.floor_num != null ? ` (${f.floor_num})` : '') : ''
})

const canCopyBasisCrop = computed(() => {
  if (!basisFloorId.value || basisFloorId.value === cropFloorId.value) return false
  if (!cropMap[basisFloorId.value]?.length) return false
  // 同尺寸才允许
  const cur = uploads.value.find(u => u.id === cropFloorId.value)
  const basis = uploads.value.find(u => u.id === basisFloorId.value)
  if (!cur || !basis) return false
  // 没存图纸尺寸, 不严格判断, 简单允许
  return true
})

const midpoints = computed(() => {
  if (!currentCrop.value || currentCrop.value.length < 2) return []
  const pts = currentCrop.value
  const result = []
  for (let i = 0; i < pts.length; i++) {
    const a = pts[i]
    const b = pts[(i + 1) % pts.length]
    result.push({ x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 })
  }
  return result
})

watch(step, async (n) => {
  if (n === 3) {
    if (!cropFloorId.value && floorsSorted.value.length) {
      cropFloorId.value = floorsSorted.value[0].id
    }
    if (cropFloorId.value) await loadCropImage()
    // 记录哪些楼层 DB 已有 crop_polygon，用于 persistAllCrops 清空持久化
    originalCropHad.clear()
    for (const f of floorsSorted.value) {
      if (Array.isArray(f.crop_polygon) && f.crop_polygon.length >= 3) {
        originalCropHad.add(f.id)
        if (!cropMap[f.id]) cropMap[f.id] = f.crop_polygon.map(p => ({ x: p.x ?? p[0], y: p.y ?? p[1] }))
      } else if (!cropMap[f.id]) {
        cropMap[f.id] = null  // 留空, 用户主动设置
      }
    }
  }
})

async function loadCropImage() {
  if (!cropFloorId.value) return
  loadingCrop.value = true
  try {
    const token = localStorage.getItem('netflex_token')
    const resp = await fetch(`/api/floors/${cropFloorId.value}/image`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {}
    })
    if (!resp.ok) throw new Error('加载失败')
    const blob = await resp.blob()
    if (cropImgUrl.value) URL.revokeObjectURL(cropImgUrl.value)
    cropImgUrl.value = URL.createObjectURL(blob)
    const img = new Image()
    await new Promise((res, rej) => {
      img.onload = res; img.onerror = rej; img.src = cropImgUrl.value
    })
    cropImgW.value = img.naturalWidth || 1000
    cropImgH.value = img.naturalHeight || 1000
    await nextTick()
    cropFitToView()
  } catch (e) {
    showToast(e.message || '加载失败', 'error')
  } finally {
    loadingCrop.value = false
  }
}

function cropFitToView() {
  if (!cropViewerEl.value) return
  const rect = cropViewerEl.value.getBoundingClientRect()
  if (!rect.width || !rect.height) return
  const sx = rect.width / cropImgW.value
  const sy = rect.height / cropImgH.value
  const s = Math.min(sx, sy) * 0.92
  cropStageScale.value = s
  cropStageTx.value = (rect.width - cropImgW.value * s) / 2
  cropStageTy.value = (rect.height - cropImgH.value * s) / 2
}

function setCropFloor(id) {
  if (cropFloorId.value === id) return
  cropFloorId.value = id
  cropMode.value = 'idle'
  drawPts.value = []
  loadCropImage()
}

function setCropMode(m) {
  if (m === 'edit' && (!currentCrop.value || !currentCrop.value.length)) return
  const newMode = cropMode.value === m ? 'idle' : m
  // 切到 rect 或 draw 时, 清空当前楼层旧选框 (避免与新画的混淆)
  if ((newMode === 'rect' || newMode === 'draw') && currentCrop.value && currentCrop.value.length) {
    delete cropMap[cropFloorId.value]
    showToast('已清空当前楼层旧选框, 准备重画', 'info')
  }
  cropMode.value = newMode
  if (cropMode.value !== 'draw') drawPts.value = []
  hoverPt2.value = null
}

function cropResetFull() {
  if (!cropFloorId.value) return
  currentCrop.value = [
    { x: 0, y: 0 },
    { x: cropImgW.value, y: 0 },
    { x: cropImgW.value, y: cropImgH.value },
    { x: 0, y: cropImgH.value },
  ]
  cropMode.value = 'edit'
}

function clearCurrentCrop() {
  if (!cropFloorId.value) return
  delete cropMap[cropFloorId.value]
  cropMode.value = 'idle'
}

function copyBasisCrop() {
  if (!basisFloorId.value || !cropFloorId.value) return
  const src = cropMap[basisFloorId.value]
  if (!src) return
  cropMap[cropFloorId.value] = src.map(p => ({ x: p.x, y: p.y }))
  cropMode.value = 'edit'
}

function applyCropToAllSameDim() {
  const src = cropMap[cropFloorId.value]
  if (!src) return
  let count = 0
  for (const f of floorsSorted.value) {
    if (f.id === cropFloorId.value) continue
    cropMap[f.id] = src.map(p => ({ x: p.x, y: p.y }))
    count++
  }
  showToast(`已应用到 ${count} 个其它楼层`, 'success')
}

// SVG 点击 → 取像素坐标
function svgPointFromEventCrop(e) {
  const svg = e.currentTarget
  const pt = svg.createSVGPoint()
  pt.x = e.clientX; pt.y = e.clientY
  return pt.matrixTransform(svg.getScreenCTM().inverse())
}

function onCropSvgClick(e) {
  if (cropMode.value === 'idle' || cropMode.value === 'edit' || cropMode.value === 'rect') return
  if (_cropPanMoved) { _cropPanMoved = false; return }
  if (cropMode.value === 'draw') {
    const p = svgPointFromEventCrop(e)
    // 检查是否点击起点闭合
    if (drawPts.value.length >= 3) {
      const start = drawPts.value[0]
      const dx = (p.x - start.x) * cropStageScale.value
      const dy = (p.y - start.y) * cropStageScale.value
      if (Math.sqrt(dx * dx + dy * dy) < 14) {
        // 闭合
        currentCrop.value = drawPts.value.slice()
        drawPts.value = []
        cropMode.value = 'edit'
        return
      }
    }
    drawPts.value.push({ x: p.x, y: p.y })
  }
}

function onCropSvgMouseMove(e) {
  if (cropMode.value === 'draw' && drawPts.value.length) {
    const p = svgPointFromEventCrop(e)
    hoverPt2.value = { x: p.x, y: p.y }
  } else if (cropMode.value === 'rect' && _rectStart) {
    const p = svgPointFromEventCrop(e)
    // 实时更新矩形
    currentCrop.value = [
      { x: _rectStart.x, y: _rectStart.y },
      { x: p.x, y: _rectStart.y },
      { x: p.x, y: p.y },
      { x: _rectStart.x, y: p.y },
    ]
  }
}

// 顶点拖动
let _dragVertexIdx = -1
function onVertexDown(e, idx) {
  if (cropMode.value !== 'edit') return
  _dragVertexIdx = idx
  e.stopPropagation()
}
function onVertexClick(idx) {
  if (cropMode.value !== 'edit') return
  if (!currentCrop.value || currentCrop.value.length <= 3) {
    showToast('至少保留 3 个顶点', 'error')
    return
  }
  if (_vertexJustDragged) { _vertexJustDragged = false; return }
  // 删除顶点
  const next = currentCrop.value.slice()
  next.splice(idx, 1)
  currentCrop.value = next
}
function insertVertexAt(midIdx) {
  if (!currentCrop.value) return
  const a = currentCrop.value[midIdx]
  const b = currentCrop.value[(midIdx + 1) % currentCrop.value.length]
  const next = currentCrop.value.slice()
  next.splice(midIdx + 1, 0, { x: (a.x + b.x) / 2, y: (a.y + b.y) / 2 })
  currentCrop.value = next
}

// 视口缩放
function zoomCrop(factor) {
  if (!cropViewerEl.value) return
  const rect = cropViewerEl.value.getBoundingClientRect()
  zoomCropAt(factor, rect.width / 2, rect.height / 2)
}
function zoomCropAt(factor, cx, cy) {
  const ns = Math.max(0.05, Math.min(40, cropStageScale.value * factor))
  const ratio = ns / cropStageScale.value
  cropStageTx.value = cx - (cx - cropStageTx.value) * ratio
  cropStageTy.value = cy - (cy - cropStageTy.value) * ratio
  cropStageScale.value = ns
}
function onCropWheel(e) {
  if (!cropViewerEl.value) return
  const rect = cropViewerEl.value.getBoundingClientRect()
  const cx = e.clientX - rect.left
  const cy = e.clientY - rect.top
  zoomCropAt(e.deltaY < 0 ? 1.15 : 1 / 1.15, cx, cy)
}

// 视口平移 / 矩形拖画 / 顶点拖动
let _cropPanStart = null
let _cropPanMoved = false
let _vertexJustDragged = false
function onCropStageDown(e) {
  if (_dragVertexIdx >= 0) return  // 顶点拖动正在进行
  if (cropMode.value === 'rect') {
    // 开始矩形拖画
    const svg = cropViewerEl.value.querySelector('svg.scale-svg')
    if (!svg) return
    const pt = svg.createSVGPoint()
    pt.x = e.clientX; pt.y = e.clientY
    const p = pt.matrixTransform(svg.getScreenCTM().inverse())
    _rectStart = { x: p.x, y: p.y }
    return
  }
  if (cropMode.value === 'idle' || cropMode.value === 'draw' || cropMode.value === 'edit') {
    _cropPanStart = { x: e.clientX - cropStageTx.value, y: e.clientY - cropStageTy.value }
    _cropPanMoved = false
  }
}
function onCropStageMove(e) {
  if (_dragVertexIdx >= 0) {
    // 顶点跟随移动
    const svg = cropViewerEl.value.querySelector('svg.scale-svg')
    if (!svg) return
    const pt = svg.createSVGPoint()
    pt.x = e.clientX; pt.y = e.clientY
    const p = pt.matrixTransform(svg.getScreenCTM().inverse())
    const next = currentCrop.value.slice()
    next[_dragVertexIdx] = { x: p.x, y: p.y }
    currentCrop.value = next
    _vertexJustDragged = true
    return
  }
  if (cropMode.value === 'rect' && _rectStart) return  // 矩形跟踪在 SVG mousemove 处理
  if (!_cropPanStart) return
  const nx = e.clientX - _cropPanStart.x
  const ny = e.clientY - _cropPanStart.y
  if (Math.abs(nx - cropStageTx.value) > 1 || Math.abs(ny - cropStageTy.value) > 1) {
    _cropPanMoved = true
  }
  cropStageTx.value = nx; cropStageTy.value = ny
}
function onCropStageUp() {
  _dragVertexIdx = -1
  _cropPanStart = null
  if (_rectStart && cropMode.value === 'rect') {
    // 完成矩形拖画 (currentCrop 已经更新), 切到 edit
    _rectStart = null
    if (currentCrop.value && currentCrop.value.length === 4) {
      // 正常化矩形 (右下角小于左上角时翻转)
      const xs = currentCrop.value.map(p => p.x)
      const ys = currentCrop.value.map(p => p.y)
      const minX = Math.min(...xs), maxX = Math.max(...xs)
      const minY = Math.min(...ys), maxY = Math.max(...ys)
      // 太小, 取消
      if (maxX - minX < 5 || maxY - minY < 5) {
        delete cropMap[cropFloorId.value]
        cropMode.value = 'idle'
        return
      }
      currentCrop.value = [
        { x: minX, y: minY },
        { x: maxX, y: minY },
        { x: maxX, y: maxY },
        { x: minX, y: maxY },
      ]
      cropMode.value = 'edit'
    }
  }
}

// SVG 点击外: 双击在 draw 模式下闭合
function onCropDoubleClick() {
  if (cropMode.value === 'draw' && drawPts.value.length >= 3) {
    currentCrop.value = drawPts.value.slice()
    drawPts.value = []
    cropMode.value = 'edit'
  }
}

// ── Step 4: 上下层水平对齐 ──
const alignFloorId = ref(null)
const alignImgUrl = ref('')
const alignImgW = ref(1000)
const alignImgH = ref(1000)
const alignBasisImgUrl = ref('')
const alignBasisImgW = ref(0)
const alignBasisImgH = ref(0)
const loadingAlign = ref(false)
const alignViewerEl = ref(null)
const alignStageScale = ref(1)
const alignStageTx = ref(0)
const alignStageTy = ref(0)
const alignStageStyle = computed(() => ({
  transform: `translate(${alignStageTx.value}px, ${alignStageTy.value}px) scale(${alignStageScale.value})`,
  transformOrigin: 'top left',
}))

// 每楼层的 anchor (含基准, 通过 alignAnchorMap[basisId] = anchorPoint 同步)
const alignAnchorMap = reactive({})
// 每楼层的 offset (微调 x/y)
const alignOffsetMap = reactive({})

const alignMode = ref('idle')   // 'idle' | 'set-anchor' | 'drag-layer'
const basisOpacity = ref(1.0)        // 基准默认完全不透明
const currentOpacity = ref(0.5)      // 当前默认 50% 不透明
const nudgeStep = ref(1)

// 误差阈值 (米): 全局可调
const alignThresholdM = ref(0.5)

// 已确认对齐的楼层 ID 集合 (用户必须显式点 [确认对齐])
const confirmedAlignSet = reactive(new Set())

const currentAnchor = computed(() => alignAnchorMap[alignFloorId.value] || null)
const currentOffsetX = computed(() => alignOffsetMap[alignFloorId.value]?.x || 0)
const currentOffsetY = computed(() => alignOffsetMap[alignFloorId.value]?.y || 0)

// 基准 anchor (基准图自身像素空间, 始终 100% 显示)
const basisAnchorAbs = computed(() => {
  return anchorPoint.value || alignAnchorMap[basisFloorId.value] || null
})

// 当前层 transform: 平移使 current_anchor + offset 落到 basis_anchor 位置
const currentLayerTransform = computed(() => {
  if (!currentAnchor.value || !basisAnchorAbs.value) return 'translate(0, 0)'
  // 让 (current_anchor + offset) 在世界坐标里 == basis_anchor
  // ⇒ tx = basis_anchor.x - current_anchor.x - offsetX (offset 表示残余偏移, 不参与对齐)
  // 让 offset 表现为视觉偏移: tx = basis_anchor.x - current_anchor.x + offsetX
  const tx = basisAnchorAbs.value.x - currentAnchor.value.x + currentOffsetX.value
  const ty = basisAnchorAbs.value.y - currentAnchor.value.y + currentOffsetY.value
  return `translate(${tx}, ${ty})`
})

// SVG canvas 尺寸: 取两图最大值, 适当放大以容纳平移
const alignCanvasW = computed(() =>
  Math.max(alignImgW.value, alignBasisImgW.value || 0)
)
const alignCanvasH = computed(() =>
  Math.max(alignImgH.value, alignBasisImgH.value || 0)
)

// 计算某楼层的偏移误差 (米)
function offsetMetersForFloor(fid) {
  if (!pixelsPerMeter.value) return null
  const off = alignOffsetMap[fid] || { x: 0, y: 0 }
  const px = Math.sqrt(off.x * off.x + off.y * off.y)
  return px / pixelsPerMeter.value
}

const currentOffsetMeters = computed(() => offsetMetersForFloor(alignFloorId.value))

const errorClass = computed(() => {
  const m = currentOffsetMeters.value
  if (m == null) return ''
  if (m <= alignThresholdM.value * 0.5) return 'good'
  if (m <= alignThresholdM.value) return 'ok'
  return 'bad'
})

function isFloorAligned(fid) {
  if (fid === basisFloorId.value) return false  // 基准不参与对齐计数
  if (!alignAnchorMap[fid]) return false
  if (!confirmedAlignSet.has(fid)) return false
  const m = offsetMetersForFloor(fid)
  if (m == null) return false   // 没基准比例尺无法验证
  return m <= alignThresholdM.value
}

const canConfirmAlign = computed(() => {
  if (alignFloorId.value === basisFloorId.value) return false
  if (!currentAnchor.value) return false
  if (!pixelsPerMeter.value) return false
  return currentOffsetMeters.value <= alignThresholdM.value
})

function confirmAlignment() {
  const fid = alignFloorId.value
  if (!fid || fid === basisFloorId.value) return
  if (!currentAnchor.value) {
    showToast('请先标定锚点', 'error'); return
  }
  if (!pixelsPerMeter.value) {
    showToast('未设置基准比例尺, 无法验证', 'error'); return
  }
  const m = currentOffsetMeters.value
  if (m > alignThresholdM.value) {
    showToast(`偏移误差 ${m.toFixed(3)}m 超过阈值 ${alignThresholdM.value}m`, 'error'); return
  }
  confirmedAlignSet.add(fid)
  showToast(`楼层「${currentFloorAlignName.value}」已确认对齐`, 'success')
}

// 当前编辑楼层名 (用于 toast)
const currentFloorAlignName = computed(() => {
  const f = floorsSorted.value.find(x => x.id === alignFloorId.value)
  return f ? f.name : ''
})

// 阈值变化时, 重新校验已确认的楼层是否仍达标
watch(alignThresholdM, () => {
  const invalidated = []
  for (const fid of Array.from(confirmedAlignSet)) {
    const m = offsetMetersForFloor(fid)
    if (m == null || m > alignThresholdM.value) {
      confirmedAlignSet.delete(fid)
      const f = floorsSorted.value.find(x => x.id === fid)
      if (f) invalidated.push(f.name)
    }
  }
  if (invalidated.length) {
    showToast(`阈值变化，以下楼层确认失效：${invalidated.join('、')}`, 'error')
  }
})

const doneAlignCount = computed(() => {
  return floorsSorted.value.filter(f => f.id !== basisFloorId.value && isFloorAligned(f.id)).length
})

watch(step, async (n) => {
  if (n === 4) {
    // 同步基准锚点到 alignAnchorMap (Step 2 设的)
    if (basisFloorId.value && anchorPoint.value && !alignAnchorMap[basisFloorId.value]) {
      alignAnchorMap[basisFloorId.value] = { x: anchorPoint.value.x, y: anchorPoint.value.y }
    }
    if (!alignFloorId.value) {
      const first = floorsSorted.value.find(f => f.id !== basisFloorId.value)
      alignFloorId.value = first ? first.id : (basisFloorId.value || floorsSorted.value[0]?.id)
    }
    await loadAlignImages()
  }
})

watch(alignFloorId, async (n) => {
  if (step.value === 4 && n) await loadAlignImages()
})

async function loadAlignImages() {
  if (!alignFloorId.value) return
  loadingAlign.value = true
  try {
    const token = localStorage.getItem('netflex_token')
    const headers = token ? { Authorization: `Bearer ${token}` } : {}
    // 当前楼层
    const r1 = await fetch(`/api/floors/${alignFloorId.value}/image`, { headers })
    if (!r1.ok) throw new Error('加载当前楼层图纸失败')
    const blob1 = await r1.blob()
    if (alignImgUrl.value) URL.revokeObjectURL(alignImgUrl.value)
    alignImgUrl.value = URL.createObjectURL(blob1)
    const img1 = new Image()
    await new Promise((res, rej) => { img1.onload = res; img1.onerror = rej; img1.src = alignImgUrl.value })
    alignImgW.value = img1.naturalWidth || 1000
    alignImgH.value = img1.naturalHeight || 1000

    // 基准楼层 (复用已加载的, 否则拉一次)
    if (basisFloorId.value && basisFloorId.value !== alignFloorId.value && !alignBasisImgUrl.value) {
      const r2 = await fetch(`/api/floors/${basisFloorId.value}/image`, { headers })
      if (r2.ok) {
        const blob2 = await r2.blob()
        alignBasisImgUrl.value = URL.createObjectURL(blob2)
        const img2 = new Image()
        await new Promise((res, rej) => { img2.onload = res; img2.onerror = rej; img2.src = alignBasisImgUrl.value })
        alignBasisImgW.value = img2.naturalWidth || alignImgW.value
        alignBasisImgH.value = img2.naturalHeight || alignImgH.value
      }
    }
    await nextTick()
    alignFitToView()
  } catch (e) {
    showToast(e.message || '加载图纸失败', 'error')
  } finally {
    loadingAlign.value = false
  }
}

function alignFitToView() {
  if (!alignViewerEl.value) return
  const rect = alignViewerEl.value.getBoundingClientRect()
  if (!rect.width || !rect.height) return
  const W = Math.max(alignImgW.value, alignBasisImgW.value || 0)
  const H = Math.max(alignImgH.value, alignBasisImgH.value || 0)
  const sx = rect.width / W
  const sy = rect.height / H
  const s = Math.min(sx, sy) * 0.92
  alignStageScale.value = s
  alignStageTx.value = (rect.width - W * s) / 2
  alignStageTy.value = (rect.height - H * s) / 2
}

function setAlignFloor(id) {
  if (alignFloorId.value === id) return
  alignFloorId.value = id
  alignMode.value = 'idle'
}

function setAlignModeFn(m) {
  if (alignFloorId.value === basisFloorId.value) return
  alignMode.value = alignMode.value === m ? 'idle' : m
}

function svgPointFromEventAlign(e) {
  const svg = e.currentTarget
  const pt = svg.createSVGPoint()
  pt.x = e.clientX; pt.y = e.clientY
  return pt.matrixTransform(svg.getScreenCTM().inverse())
}

function onAlignSvgClick(e) {
  if (alignMode.value !== 'set-anchor') return
  if (alignFloorId.value === basisFloorId.value) return
  if (_alignPanMoved || _layerDragMoved) { _alignPanMoved = false; _layerDragMoved = false; return }
  const p = svgPointFromEventAlign(e)
  alignAnchorMap[alignFloorId.value] = { x: p.x, y: p.y }
  alignMode.value = 'idle'
  // 设锚后清零微调 + 失效已确认状态
  if (alignOffsetMap[alignFloorId.value]) delete alignOffsetMap[alignFloorId.value]
  confirmedAlignSet.delete(alignFloorId.value)
}

function clearCurrentAnchor() {
  if (!alignFloorId.value || alignFloorId.value === basisFloorId.value) return
  delete alignAnchorMap[alignFloorId.value]
  delete alignOffsetMap[alignFloorId.value]
  confirmedAlignSet.delete(alignFloorId.value)
  alignMode.value = 'idle'
}

function nudgeOffset(dx, dy) {
  if (!alignFloorId.value || alignFloorId.value === basisFloorId.value) return
  const cur = alignOffsetMap[alignFloorId.value] || { x: 0, y: 0 }
  alignOffsetMap[alignFloorId.value] = {
    x: cur.x + dx * nudgeStep.value,
    y: cur.y + dy * nudgeStep.value,
  }
  confirmedAlignSet.delete(alignFloorId.value)
}

function resetCurrentOffset() {
  if (!alignFloorId.value) return
  delete alignOffsetMap[alignFloorId.value]
  confirmedAlignSet.delete(alignFloorId.value)
}

function zoomAlign(factor) {
  if (!alignViewerEl.value) return
  const rect = alignViewerEl.value.getBoundingClientRect()
  zoomAlignAt(factor, rect.width / 2, rect.height / 2)
}
function zoomAlignAt(factor, cx, cy) {
  const ns = Math.max(0.05, Math.min(40, alignStageScale.value * factor))
  const ratio = ns / alignStageScale.value
  alignStageTx.value = cx - (cx - alignStageTx.value) * ratio
  alignStageTy.value = cy - (cy - alignStageTy.value) * ratio
  alignStageScale.value = ns
}
function onAlignWheel(e) {
  if (!alignViewerEl.value) return
  const rect = alignViewerEl.value.getBoundingClientRect()
  zoomAlignAt(e.deltaY < 0 ? 1.15 : 1 / 1.15,
              e.clientX - rect.left, e.clientY - rect.top)
}

let _alignPanStart = null
let _alignPanMoved = false
let _layerDragStart = null
let _layerDragMoved = false
function onAlignStageDown(e) {
  if (alignMode.value === 'drag-layer'
      && currentAnchor.value
      && alignFloorId.value !== basisFloorId.value) {
    _layerDragStart = {
      x: e.clientX, y: e.clientY,
      ox: currentOffsetX.value, oy: currentOffsetY.value,
    }
    _layerDragMoved = false
    return
  }
  if (alignMode.value === 'idle') {
    _alignPanStart = { x: e.clientX - alignStageTx.value, y: e.clientY - alignStageTy.value }
    _alignPanMoved = false
  }
}
function onAlignStageMove(e) {
  if (_layerDragStart) {
    const dxs = (e.clientX - _layerDragStart.x) / alignStageScale.value
    const dys = (e.clientY - _layerDragStart.y) / alignStageScale.value
    if (Math.abs(dxs) > 0.5 || Math.abs(dys) > 0.5) _layerDragMoved = true
    alignOffsetMap[alignFloorId.value] = {
      x: _layerDragStart.ox + dxs,
      y: _layerDragStart.oy + dys,
    }
    return
  }
  if (!_alignPanStart) return
  const nx = e.clientX - _alignPanStart.x
  const ny = e.clientY - _alignPanStart.y
  if (Math.abs(nx - alignStageTx.value) > 1 || Math.abs(ny - alignStageTy.value) > 1) {
    _alignPanMoved = true
  }
  alignStageTx.value = nx; alignStageTy.value = ny
}
function onAlignStageUp() {
  if (_layerDragStart && _layerDragMoved) {
    confirmedAlignSet.delete(alignFloorId.value)   // 拖动后失效已确认
  }
  _alignPanStart = null
  _layerDragStart = null
}

// ── Step 5: 地图位置校准 ──
const step5MapEl = ref(null)
const step5OverlayEl = ref(null)
const step5MapReady = ref(false)
let step5Map = null
let step5BoundaryPoly = null
const posOverlayImgUrl = ref('')
const posSw = ref(null)         // [lng, lat] 西南
const posNe = ref(null)         // [lng, lat] 东北
const posRotate = ref(0)        // -180 ~ 180
const posOpacity = ref(75)      // 10 ~ 100
const posScale = ref(1)         // 0.2 ~ 3 (slider, watch 应用到 sw/ne)
const posShowCenter = ref(true)
const posShowBoundary = ref(true)
const posDragging = ref(false)

// 强制 overlayStyle 在地图 move/zoom 时重算的 tick
const _step5Tick = ref(0)
function _bumpTick() { _step5Tick.value++ }

// 基准楼层对象 (优先 is_basis=true, 退到 basisFloorId; basisFloorName 已在前面 Step 3 处声明, 此处不重复)
const basisFloor = computed(() => {
  return floors.value.find(f => f.is_basis) ||
         floors.value.find(f => f.id === basisFloorId.value) ||
         floors.value[0] || null
})

// 中心 (从 sw/ne 算)
const posCenter = computed(() => {
  if (!posSw.value || !posNe.value) return null
  return [(posSw.value[0] + posNe.value[0]) / 2, (posSw.value[1] + posNe.value[1]) / 2]
})

// 对角宽度 (米), Haversine
const posDiagMeters = computed(() => {
  if (!posSw.value || !posNe.value) return null
  const R = 6371000
  const toRad = d => d * Math.PI / 180
  const dLat = toRad(posNe.value[1] - posSw.value[1])
  const dLng = toRad(posNe.value[0] - posSw.value[0])
  const a = Math.sin(dLat/2) ** 2 +
            Math.cos(toRad(posSw.value[1])) * Math.cos(toRad(posNe.value[1])) *
            Math.sin(dLng/2) ** 2
  return R * 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a))
})

// 叠加 div CSS (依赖 _step5Tick 在 map move 时重算)
const overlayStyle = computed(() => {
  void _step5Tick.value
  if (!step5Map || !posSw.value || !posNe.value || !window.AMap) {
    return { display: 'none' }
  }
  const sw = step5Map.lngLatToContainer(new window.AMap.LngLat(posSw.value[0], posSw.value[1]))
  const ne = step5Map.lngLatToContainer(new window.AMap.LngLat(posNe.value[0], posNe.value[1]))
  const left = Math.min(sw.x, ne.x)
  const top  = Math.min(sw.y, ne.y)
  const w    = Math.abs(ne.x - sw.x)
  const h    = Math.abs(ne.y - sw.y)
  return {
    left: left + 'px',
    top: top + 'px',
    width: w + 'px',
    height: h + 'px',
    opacity: posOpacity.value / 100,
  }
})

// 区域边界多边形的屏幕像素坐标（依赖 _step5Tick 随地图移动/缩放重算）
const boundaryPolyScreenPoints = computed(() => {
  void _step5Tick.value
  if (!step5Map || !window.AMap) return []
  const bp = props.area?.boundaryPolygon
  if (!Array.isArray(bp) || bp.length < 3) return []
  return bp.map(p => {
    const px = step5Map.lngLatToContainer(new window.AMap.LngLat(p[0], p[1]))
    return { x: px.x, y: px.y }
  })
})

// 米 ↔ 经纬度 (近似, 球面投影 in metric)
function metersToLat(m) { return m / 111319.5 }
function metersToLng(m, lat) { return m / (111319.5 * Math.cos(lat * Math.PI / 180)) }

function computeInitialBoundsFromBasis() {
  const center = props.area?.center
  if (!Array.isArray(center) || center.length < 2) return
  const basis = basisFloor.value
  let halfWm = 50, halfHm = 50
  // 优先用当前 wizard 实测的 pixelsPerMeter，回退到 DB 存储的 basis.scale
  const _ppm = pixelsPerMeter.value || basis?.scale || null
  const _poly = basis?.crop_polygon
  if (_poly?.length && _ppm) {
    // crop_polygon [{x,y},...] bounding box → 图纸物理尺寸
    const xs = _poly.map(p => (p.x ?? p[0]) || 0)
    const ys = _poly.map(p => (p.y ?? p[1]) || 0)
    const bboxW = Math.max(...xs) - Math.min(...xs)
    const bboxH = Math.max(...ys) - Math.min(...ys)
    if (bboxW > 0 && bboxH > 0) {
      halfWm = (bboxW / _ppm) / 2
      halfHm = (bboxH / _ppm) / 2
    }
  } else if (basis?.image_width && basis?.image_height && _ppm) {
    halfWm = (basis.image_width / _ppm) / 2
    halfHm = (basis.image_height / _ppm) / 2
  }
  const dLat = metersToLat(halfHm)
  const dLng = metersToLng(halfWm, center[1])
  posSw.value = [center[0] - dLng, center[1] - dLat]
  posNe.value = [center[0] + dLng, center[1] + dLat]
}

function loadPositionFromArea() {
  // 叠加层 sw/ne 存在 layerTransform 中 (area.bounds 是区域地理范围，不能混用)
  const lt = props.area?.layerTransform || {}
  if (Array.isArray(lt.sw) && lt.sw.length === 2 && Array.isArray(lt.ne) && lt.ne.length === 2) {
    posSw.value = lt.sw
    posNe.value = lt.ne
  } else {
    computeInitialBoundsFromBasis()
  }
  if (typeof lt.opacity === 'number') posOpacity.value = lt.opacity
  if (typeof lt.rotate  === 'number') posRotate.value  = lt.rotate
  posScale.value = 1
  _scaleApplied = 1
}

// 拉取基准楼层图纸 (blob URL, 满足后端鉴权)
async function loadOverlayImage() {
  const basis = basisFloor.value
  if (!basis?.id) return
  try {
    const token = localStorage.getItem('netflex_token')
    const headers = token ? { Authorization: `Bearer ${token}` } : {}
    const r = await fetch(`/api/floors/${basis.id}/image`, { headers })
    if (!r.ok) throw new Error('加载基准楼层图纸失败')
    const blob = await r.blob()
    if (posOverlayImgUrl.value) URL.revokeObjectURL(posOverlayImgUrl.value)
    posOverlayImgUrl.value = URL.createObjectURL(blob)
  } catch (e) {
    showToast(e.message || '加载图纸失败', 'error')
  }
}

// 初始化 Step 5 地图
async function initStep5Map() {
  if (!step5MapEl.value || !window.AMap || step5Map) return
  step5Map = new window.AMap.Map(step5MapEl.value, {
    zoom: 18,
    center: posCenter.value || props.area?.center || [121.473701, 31.230416],
    viewMode: '2D',
  })
  // 监听 move/zoom 触发 overlayStyle 重算
  step5Map.on('mapmove', _bumpTick)
  step5Map.on('zoomchange', _bumpTick)
  step5Map.on('resize', _bumpTick)
  step5Map.on('movestart', _bumpTick)
  step5Map.on('moveend', _bumpTick)
  step5Map.on('zoomend', _bumpTick)
  // fitBounds 到 area
  await nextTick()
  fitMapToArea()
  drawAreaBoundary()
  step5MapReady.value = true
}

function fitMapToArea() {
  if (!step5Map) return
  // 优先 boundaryPolygon，次选 area.bounds（区域地理范围），fallback 叠加层坐标
  const bp = props.area?.boundaryPolygon
  const ab = props.area?.bounds
  if (Array.isArray(bp) && bp.length >= 3) {
    const lngs = bp.map(p => p[0]), lats = bp.map(p => p[1])
    const sw = new window.AMap.LngLat(Math.min(...lngs), Math.min(...lats))
    const ne = new window.AMap.LngLat(Math.max(...lngs), Math.max(...lats))
    step5Map.setBounds(new window.AMap.Bounds(sw, ne), false, [80, 60, 80, 60])
  } else if (ab?.sw && ab?.ne) {
    const sw = new window.AMap.LngLat(ab.sw[0], ab.sw[1])
    const ne = new window.AMap.LngLat(ab.ne[0], ab.ne[1])
    step5Map.setBounds(new window.AMap.Bounds(sw, ne), false, [80, 60, 80, 60])
  } else if (posSw.value && posNe.value) {
    const sw = new window.AMap.LngLat(posSw.value[0], posSw.value[1])
    const ne = new window.AMap.LngLat(posNe.value[0], posNe.value[1])
    step5Map.setBounds(new window.AMap.Bounds(sw, ne), false, [80, 60, 80, 60])
  }
}

function drawAreaBoundary() {
  if (!step5Map) return
  if (step5BoundaryPoly) { step5Map.remove(step5BoundaryPoly); step5BoundaryPoly = null }
  if (!posShowBoundary.value) return
  const bp = props.area?.boundaryPolygon
  if (!Array.isArray(bp) || bp.length < 3) return
  step5BoundaryPoly = new window.AMap.Polygon({
    path: bp.map(p => new window.AMap.LngLat(p[0], p[1])),
    strokeColor: '#f59e0b', strokeWeight: 2, strokeOpacity: 0.85,
    fillColor: '#f59e0b', fillOpacity: 0.06,
    strokeStyle: 'dashed',
  })
  step5Map.add(step5BoundaryPoly)
}
function redrawAreaBoundary() { drawAreaBoundary() }

function autoFitToBoundary() {
  const bp = props.area?.boundaryPolygon
  if (!Array.isArray(bp) || bp.length < 3) return
  const basis = basisFloor.value
  if (!basis) return

  const lngs = bp.map(p => p[0]), lats = bp.map(p => p[1])
  const bLng = (Math.min(...lngs) + Math.max(...lngs)) / 2
  const bLat = (Math.min(...lats) + Math.max(...lats)) / 2
  const bHalfWm = ((Math.max(...lngs) - Math.min(...lngs)) / 2) * 111319.5 * Math.cos(bLat * Math.PI / 180)
  const bHalfHm = ((Math.max(...lats) - Math.min(...lats)) / 2) * 111319.5

  const _ppm = pixelsPerMeter.value || basis.scale || null
  const _poly = basis.crop_polygon
  let halfWm = 50, halfHm = 50
  if (_poly?.length && _ppm) {
    const xs = _poly.map(p => (p.x ?? p[0]) || 0)
    const ys = _poly.map(p => (p.y ?? p[1]) || 0)
    const bboxW = Math.max(...xs) - Math.min(...xs)
    const bboxH = Math.max(...ys) - Math.min(...ys)
    if (bboxW > 0 && bboxH > 0) { halfWm = (bboxW / _ppm) / 2; halfHm = (bboxH / _ppm) / 2 }
  } else if (basis.image_width && basis.image_height && _ppm) {
    halfWm = (basis.image_width / _ppm) / 2
    halfHm = (basis.image_height / _ppm) / 2
  }

  const scaleFactor = Math.min(bHalfWm / halfWm, bHalfHm / halfHm) * 0.95
  const dLng = metersToLng(halfWm * scaleFactor, bLat)
  const dLat = metersToLat(halfHm * scaleFactor)
  posSw.value = [bLng - dLng, bLat - dLat]
  posNe.value = [bLng + dLng, bLat + dLat]
  _skipScaleWatch = true
  posScale.value = 1
  _scaleApplied = 1
}

function destroyStep5Map() {
  if (step5BoundaryPoly && step5Map) { step5Map.remove(step5BoundaryPoly); step5BoundaryPoly = null }
  if (step5Map) { step5Map.destroy(); step5Map = null }
  step5MapReady.value = false
  if (posOverlayImgUrl.value) {
    URL.revokeObjectURL(posOverlayImgUrl.value)
    posOverlayImgUrl.value = ''
  }
}

// 拖动 (整体平移 sw/ne)
let _posDragOrigin = null
function onOverlayDown(e) {
  if (!step5Map || !posSw.value || !posNe.value) return
  e.preventDefault()
  e.stopPropagation()
  posDragging.value = true
  _posDragOrigin = {
    mx: e.clientX, my: e.clientY,
    sw: [posSw.value[0], posSw.value[1]],
    ne: [posNe.value[0], posNe.value[1]],
  }
  step5Map.setStatus({ dragEnable: false, doubleClickZoom: false })
  window.addEventListener('mousemove', onOverlayMove)
  window.addEventListener('mouseup', onOverlayUp)
}
function onOverlayMove(e) {
  if (!_posDragOrigin || !step5Map) return
  const dxPx = e.clientX - _posDragOrigin.mx
  const dyPx = e.clientY - _posDragOrigin.my
  // 把屏幕像素差 → lngLat 差: 通过 area center 投影前后反算
  const center = step5Map.getCenter()
  const cPx = step5Map.lngLatToContainer(center)
  const newCenter = step5Map.containerToLngLat(
    new window.AMap.Pixel(cPx.x + dxPx, cPx.y + dyPx)
  )
  const dLng = newCenter.lng - center.lng
  const dLat = newCenter.lat - center.lat
  posSw.value = [_posDragOrigin.sw[0] + dLng, _posDragOrigin.sw[1] + dLat]
  posNe.value = [_posDragOrigin.ne[0] + dLng, _posDragOrigin.ne[1] + dLat]
  _bumpTick()
}
function onOverlayUp() {
  posDragging.value = false
  _posDragOrigin = null
  if (step5Map) step5Map.setStatus({ dragEnable: true, doubleClickZoom: true })
  window.removeEventListener('mousemove', onOverlayMove)
  window.removeEventListener('mouseup', onOverlayUp)
}

// 缩放 (slider): watch 应用到 sw/ne, 以中心为锚
let _scaleApplied = 1
let _skipScaleWatch = false
watch(posScale, (n, o) => {
  if (_skipScaleWatch) { _skipScaleWatch = false; _scaleApplied = n; return }
  if (!posSw.value || !posNe.value) return
  if (n === o) return
  const center = posCenter.value
  if (!center) return
  const factor = n / _scaleApplied
  _scaleApplied = n
  posSw.value = [
    center[0] - (center[0] - posSw.value[0]) * factor,
    center[1] - (center[1] - posSw.value[1]) * factor,
  ]
  posNe.value = [
    center[0] + (posNe.value[0] - center[0]) * factor,
    center[1] + (posNe.value[1] - center[1]) * factor,
  ]
  _bumpTick()
})

// 微调 (方向键模拟): dx/dy ∈ {-1, 0, 1}, 单步 0.5m
function nudgePos(dx, dy) {
  if (!posSw.value || !posNe.value) return
  const stepM = 0.5
  const center = posCenter.value
  const dLng = metersToLng(stepM * dx, center[1])
  const dLat = metersToLat(stepM * (-dy))   // 屏幕向下=负, 但 dy=1 表示向南, lat 减小
  posSw.value = [posSw.value[0] + dLng, posSw.value[1] + dLat]
  posNe.value = [posNe.value[0] + dLng, posNe.value[1] + dLat]
  _bumpTick()
}

function recenterToArea() {
  const center = props.area?.center
  if (!center || !posSw.value || !posNe.value) return
  const cur = posCenter.value
  if (!cur) return
  const dLng = center[0] - cur[0]
  const dLat = center[1] - cur[1]
  posSw.value = [posSw.value[0] + dLng, posSw.value[1] + dLat]
  posNe.value = [posNe.value[0] + dLng, posNe.value[1] + dLat]
  _bumpTick()
}

function resetPositionFromOriginal() {
  _skipScaleWatch = true
  posScale.value = 1
  _scaleApplied = 1
  posRotate.value = 0
  posOpacity.value = 75
  computeInitialBoundsFromBasis()
  fitMapToArea()
  _bumpTick()
}

// Step 5 → 完成 持久化
async function persistAreaPosition() {
  if (!posSw.value || !posNe.value) {
    showToast('地图位置未初始化, 跳过保存', 'warning')
    return
  }
  try {
    await api.put(`/api/areas/${props.area.id}`, {
      layerTransform: {
        sw:      posSw.value,
        ne:      posNe.value,
        opacity: posOpacity.value,
        rotate:  posRotate.value,
      },
    })
  } catch (e) {
    showToast('保存地图位置失败: ' + (e.message || ''), 'error')
    throw e
  }
}

// 进入 Step 5 时初始化 + 离开时销毁
watch(step, async (n, o) => {
  if (n === 5) {
    loadPositionFromArea()
    await nextTick()
    await initStep5Map()
    await loadOverlayImage()
  } else if (o === 5) {
    destroyStep5Map()
  }
})

// posShowBoundary 切换时重画
watch(posShowBoundary, () => {
  if (step.value === 5 && step5Map) drawAreaBoundary()
})

// Step 4 → 5 转换前持久化每楼层的 align_anchor + align_offset
async function persistAllAlignments() {
  const tasks = []
  for (const f of floorsSorted.value) {
    if (f.id === basisFloorId.value) continue   // 基准已在 Step 2 持久化
    const anchor = alignAnchorMap[f.id]
    const offset = alignOffsetMap[f.id] || null
    const body = {}
    if (anchor) body.align_anchor = { x: anchor.x, y: anchor.y }
    if (offset) body.align_offset = { x: offset.x, y: offset.y }
    if (Object.keys(body).length) tasks.push(api.put(`/api/floors/${f.id}`, body))
  }
  if (tasks.length === 0) return
  try {
    await Promise.all(tasks)
  } catch (e) {
    showToast('保存对齐数据失败: ' + (e.message || ''), 'error')
    throw e
  }
}

// Step 3 → 4 转换前持久化所有楼层 crop
async function persistAllCrops() {
  const tasks = []
  for (const f of floorsSorted.value) {
    const poly = cropMap[f.id]
    if (poly && poly.length >= 3) {
      tasks.push(api.put(`/api/floors/${f.id}`, { crop_polygon: poly }))
    } else if ((!poly || poly.length < 3) && originalCropHad.has(f.id)) {
      // 原来有 crop，现在被清空 → 显式写 null
      tasks.push(api.put(`/api/floors/${f.id}`, { crop_polygon: null }))
    }
  }
  if (tasks.length === 0) return
  try {
    await Promise.all(tasks)
  } catch (e) {
    showToast('保存选框失败: ' + (e.message || ''), 'error')
    throw e
  }
}

// 切换 step 离开时, PUT 保存到基准 floor
// 后端 update_floor 会自动清除同 area 内其它 floor 的 is_basis
async function persistBasisData() {
  if (!basisFloorId.value || !pixelsPerMeter.value || !anchorPoint.value) return
  try {
    await api.put(`/api/floors/${basisFloorId.value}`, {
      scale: pixelsPerMeter.value,
      rulerData: {
        p1: scaleP1.value, p2: scaleP2.value,
        meters: Number(scaleMetersInput.value),
      },
      align_anchor: anchorPoint.value,
      is_basis: true,
    })
  } catch (e) {
    showToast('保存基准数据失败: ' + (e.message || ''), 'error')
    throw e
  }
}

// ── Step 1 校验 (查重 + 查缺) ──
function validateStep1() {
  const oks = uploads.value.filter(u => u.status === 'ok')
  if (oks.length === 0) {
    showToast('请先成功上传至少一个图纸', 'error')
    return false
  }

  const missingName = []
  const missingNum = []
  const nameMap = new Map()    // name → [u, ...]
  const numMap = new Map()     // floor_num → [u, ...]

  for (const u of oks) {
    const nm = (u.name == null) ? '' : String(u.name).trim()
    const fn = (u.floor_num === '' || u.floor_num == null) ? null : Number(u.floor_num)

    if (!nm) {
      missingName.push(u.file?.name || `#${u.uid}`)
    } else {
      if (!nameMap.has(nm)) nameMap.set(nm, [])
      nameMap.get(nm).push(u)
    }
    if (fn == null || Number.isNaN(fn)) {
      missingNum.push(nm || u.file?.name || `#${u.uid}`)
    } else {
      if (!numMap.has(fn)) numMap.set(fn, [])
      numMap.get(fn).push(u)
    }
  }

  const errs = []
  if (missingName.length) errs.push(`缺楼层名: ${missingName.slice(0, 5).join('、')}${missingName.length > 5 ? ' 等' : ''}`)
  if (missingNum.length)  errs.push(`缺层号: ${missingNum.slice(0, 5).join('、')}${missingNum.length > 5 ? ' 等' : ''}`)
  for (const [k, arr] of nameMap) {
    if (arr.length > 1) errs.push(`楼层名重复 "${k}" (${arr.length} 处)`)
  }
  for (const [k, arr] of numMap) {
    if (arr.length > 1) errs.push(`层号重复 ${k} (${arr.length} 处)`)
  }

  if (errs.length) {
    showToast(errs.join('；'), 'error')
    return false
  }
  return true
}

// ── Step 切换 ──
async function nextStep() {
  if (!canNext.value) return
  if (step.value === 1 && !validateStep1()) return
  if (step.value === 2) {
    try { await persistBasisData() } catch { return }
  }
  if (step.value === 3) {
    try { await persistAllCrops() } catch { return }
  }
  if (step.value === 4) {
    try { await persistAllAlignments() } catch { return }
  }
  if (step.value < STEPS.length) step.value += 1
}
function prevStep() { if (step.value > 1) step.value -= 1 }
function goToStep(target) {
  if (target < step.value) step.value = target
}

// ── 预览弹窗 (滚轮缩放 + 拖动平移) ──
const previewVisible = ref(false)
const previewU = ref(null)
const previewUrl = ref('')
const previewScale = ref(1)
const previewTx = ref(0)
const previewTy = ref(0)
let _panStart = null

const previewImgStyle = computed(() => ({
  position: 'absolute',
  left: '50%',
  top: '50%',
  maxWidth: 'none',
  maxHeight: 'none',
  transformOrigin: 'center center',
  transform: `translate(calc(-50% + ${previewTx.value}px), calc(-50% + ${previewTy.value}px)) scale(${previewScale.value})`,
  userSelect: 'none',
  pointerEvents: 'none',
}))

async function openPreview(u) {
  if (u.status !== 'ok' || !u.id) return
  previewU.value = u
  previewScale.value = 1
  previewTx.value = 0
  previewTy.value = 0
  previewVisible.value = true
  // 用 fetch 带 Bearer 拉, 转 blob URL (满足后端 auth)
  try {
    const token = localStorage.getItem('netflex_token')
    const resp = await fetch(`/api/floors/${u.id}/image`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {}
    })
    if (!resp.ok) throw new Error('加载图纸失败')
    const blob = await resp.blob()
    if (previewUrl.value) URL.revokeObjectURL(previewUrl.value)
    previewUrl.value = URL.createObjectURL(blob)
  } catch (e) {
    showToast(e.message || '预览失败', 'error')
    closePreview()
  }
}

function closePreview() {
  previewVisible.value = false
  previewU.value = null
  if (previewUrl.value) {
    URL.revokeObjectURL(previewUrl.value)
    previewUrl.value = ''
  }
}

function previewZoom(factor) {
  previewScale.value = Math.max(0.1, Math.min(20, previewScale.value * factor))
}

function previewReset() {
  previewScale.value = 1
  previewTx.value = 0
  previewTy.value = 0
}

function onPreviewWheel(e) {
  const factor = e.deltaY < 0 ? 1.1 : 1 / 1.1
  previewZoom(factor)
}
function onPreviewDown(e) {
  _panStart = { x: e.clientX - previewTx.value, y: e.clientY - previewTy.value }
}
function onPreviewMove(e) {
  if (!_panStart) return
  previewTx.value = e.clientX - _panStart.x
  previewTy.value = e.clientY - _panStart.y
}
function onPreviewUp() { _panStart = null }

function _onKeyDown(e) {
  if (e.key === 'Escape' && previewVisible.value) closePreview()
}
onMounted(() => {
  window.addEventListener('keydown', _onKeyDown)
  // 编辑模式: 区域已有楼层 → 把现有数据填进各 step
  if (props.area?.floors?.length) {
    loadExistingFloors(props.area.floors)
  }
})
onUnmounted(() => {
  window.removeEventListener('keydown', _onKeyDown)
  window.removeEventListener('mousemove', onOverlayMove)
  window.removeEventListener('mouseup', onOverlayUp)
  if (previewUrl.value) URL.revokeObjectURL(previewUrl.value)
  if (scaleImgUrl.value) URL.revokeObjectURL(scaleImgUrl.value)
  if (cropImgUrl.value) URL.revokeObjectURL(cropImgUrl.value)
  if (alignImgUrl.value) URL.revokeObjectURL(alignImgUrl.value)
  if (alignBasisImgUrl.value) URL.revokeObjectURL(alignBasisImgUrl.value)
  destroyStep5Map()
})

// 把已有 floor 数据加载进 Step 1-3 状态
function loadExistingFloors(existingFloors) {
  for (const f of existingFloors) {
    const u = reactive({
      uid: ++_uidSeq,
      file: null,
      status: 'ok',
      error: '',
      parsedName: f.name,
      parsedNum: f.floor_num,
      id: f.id,
      name: f.name,
      floor_num: f.floor_num,
      image_type: f.image_type,
      original_filename: f.original_filename,
      file_size: f.file_size,
    })
    uploads.value.push(u)
    if (!floors.value.find(x => x.id === f.id)) floors.value.push(f)
    // Step 3: 加载该楼层的 crop_polygon
    if (f.crop_polygon && f.crop_polygon.length) {
      cropMap[f.id] = f.crop_polygon.map(p => ({ x: p.x, y: p.y }))
    }
    // Step 4: 加载该楼层的 align_anchor + align_offset
    if (f.align_anchor) {
      alignAnchorMap[f.id] = { x: f.align_anchor.x, y: f.align_anchor.y }
    }
    if (f.align_offset && (f.align_offset.x !== 0 || f.align_offset.y !== 0)) {
      alignOffsetMap[f.id] = { x: f.align_offset.x, y: f.align_offset.y }
    }
  }
  // Step 2: 找基准楼层 (is_basis=true), 加载比例尺 + 锚点
  const basis = existingFloors.find(f => f.is_basis)
  if (basis) {
    basisFloorId.value = basis.id
    if (basis.rulerData?.p1) scaleP1.value = { x: basis.rulerData.p1.x, y: basis.rulerData.p1.y }
    if (basis.rulerData?.p2) scaleP2.value = { x: basis.rulerData.p2.x, y: basis.rulerData.p2.y }
    if (basis.rulerData?.meters != null) scaleMetersInput.value = String(basis.rulerData.meters)
    if (basis.align_anchor) anchorPoint.value = { x: basis.align_anchor.x, y: basis.align_anchor.y }
  }
}

// ── 退出 / 完成 ──
function onCancel() {
  if (floors.value.length) {
    if (!confirm(`已添加 ${floors.value.length} 个楼层. 退出会保留它们 (但可能未完成全部配置). 确定退出?`)) return
  }
  emit('cancel')
}
async function onFinish() {
  // Step 5 完成时持久化 area 位置 (bounds + layerTransform)
  if (step.value === 5) {
    try { await persistAreaPosition() } catch { return }
  }
  emit('done', floors.value)
}
</script>

<style scoped>
.floor-wizard {
  display: flex; flex-direction: column;
  flex: 1; min-height: 0;
  background: var(--white);
  border: 1px solid var(--border-light);
  border-radius: var(--radius-md);
  overflow: hidden;
}

/* 顶栏 */
.wizard-head {
  display: flex; align-items: center; gap: 16px;
  padding: 10px 20px;
  border-bottom: 1px solid var(--border-light);
  background: var(--surface);
  flex-shrink: 0;
  height: 52px;
}
.wizard-title {
  display: flex; align-items: center; gap: 8px;
  font-size: 15px; font-weight: 600;
  flex: 1; min-width: 0;
}
.area-name { color: var(--accent); }
.step-num { font-family: var(--font-num); }

.head-buttons {
  display: flex; gap: 8px; align-items: center;
  flex-shrink: 0;
}
.head-buttons .ctrl {
  display: inline-flex; align-items: center; gap: 4px;
}

/* 进度条 */
.step-bar {
  display: flex; align-items: center;
  padding: 14px 24px;
  background: var(--surface);
  border-bottom: 1px solid var(--border-light);
  flex-shrink: 0;
}
.step {
  display: flex; align-items: center; gap: 6px;
  color: var(--text-3); font-size: 12px;
  padding: 2px 4px; border-radius: 3px;
  user-select: none;
  white-space: nowrap;
}
.step.clickable { cursor: pointer; }
.step.clickable:hover { background: rgba(34, 197, 94, 0.10); }
.step-dot {
  width: 22px; height: 22px;
  display: inline-flex; align-items: center; justify-content: center;
  border-radius: 50%;
  background: var(--border-light); color: var(--text-3);
  font-weight: 600; font-size: 11px;
  font-family: var(--font-num);
}
.step.active .step-dot { background: var(--accent); color: white; }
.step.done .step-dot { background: #16a34a; color: white; }
.step.active .step-label { color: var(--accent); font-weight: 500; }
.step.done .step-label { color: #16a34a; }
.step-sep {
  flex: 1; height: 1px;
  background: var(--border-light);
  margin: 0 10px;
  max-width: 60px;
}
.step-sep.done { background: #16a34a; }

/* 主工作区 (步骤内容) */
.wizard-body {
  flex: 1; min-height: 0;
  overflow: auto;
  background: var(--white);
}
.step-content {
  height: 100%;
  display: flex; flex-direction: column;
  padding: 16px 24px;
}
.ph {
  flex: 1;
  display: flex; flex-direction: column; align-items: center; justify-content: center;
  gap: 12px; color: var(--text-3);
}

/* 底栏 */
.wizard-foot {
  display: flex; justify-content: space-between; align-items: center;
  padding: 10px 20px;
  border-top: 1px solid var(--border-light);
  background: var(--surface);
  flex-shrink: 0;
  height: 52px;
}
/* ── Step 1 上传 ── */
.step-upload {
  display: flex; flex-direction: column;
  flex: 1; min-height: 0;
}
.upload-bar {
  display: flex; align-items: center; gap: 16px;
  margin-bottom: 12px;
  flex-shrink: 0;
}
.upload-title-row {
  display: flex; align-items: baseline; gap: 8px;
  flex: 1; min-width: 0;
}
.upload-title-txt { font-size: 14px; font-weight: 600; color: var(--text); }
.t-ok { color: #16a34a; }
.t-err { color: var(--danger); }
.upload-actions { display: flex; gap: 8px; flex-shrink: 0; }
.upload-actions .ctrl { display: inline-flex; align-items: center; gap: 4px; }

.spin { animation: spin 1s linear infinite; }
@keyframes spin { to { transform: rotate(360deg); } }

/* 表格 */
.table-card {
  background: var(--white); border: 1px solid var(--border-light);
  border-radius: var(--radius-md);
  flex: 1; min-height: 0;
  overflow: auto;
}
.data-table { width: 100%; border-collapse: collapse; table-layout: fixed; }
.data-table th, .data-table td {
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
  padding: 8px 12px; text-align: left; font-size: 13px;
  border-bottom: 1px solid var(--border-light);
}
.data-table thead th {
  position: sticky; top: 0; z-index: 1;
  font-size: 12px; font-weight: 500; color: var(--text-3);
  background: var(--surface);
}
.data-table tbody tr.ok { background: rgba(34, 197, 94, 0.04); }
.data-table tbody tr.failed { background: rgba(239, 68, 68, 0.05); }
.data-table tbody tr.uploading { background: rgba(59, 130, 246, 0.04); }
.data-table tbody tr:hover td { background: rgba(0,0,0,0.025); }
.mono { font-family: var(--font-num); }
.filename-cell {
  font-family: var(--font-num);
  color: var(--text-2);
}

.ctrl-cell {
  height: 28px; padding: 2px 8px; font-size: 12px;
  width: 100%;
}

/* 状态 tag */
.status-tag {
  display: inline-flex; align-items: center; gap: 4px;
  padding: 2px 8px; font-size: 11px; font-weight: 500;
  border-radius: 10px;
}
.status-tag.uploading { background: rgba(59, 130, 246, 0.15); color: var(--accent); }
.status-tag.ok { background: rgba(34, 197, 94, 0.15); color: #16a34a; }
.status-tag.failed { background: var(--danger-bg); color: var(--danger); }

/* 类型 badge */
.badge-type {
  display: inline-block;
  padding: 1px 7px; font-size: 10px; font-weight: 600;
  border-radius: 3px; font-family: var(--font-num);
}
.badge-type.svg { background: rgba(34, 197, 94, 0.15); color: #16a34a; }
.badge-type.png { background: rgba(148, 163, 184, 0.18); color: var(--text-3); }

/* 操作按钮 */
.btn-icon {
  width: 28px; height: 28px; border: none; background: transparent;
  color: var(--text-3); cursor: pointer; border-radius: var(--radius-sm);
  display: inline-flex; align-items: center; justify-content: center;
}
.btn-icon:hover { background: var(--surface); color: var(--text); }
.btn-icon.danger:hover { background: var(--danger-bg); color: var(--danger); }

/* 失败摘要 */
.failed-summary {
  margin-top: 8px;
  padding: 8px 12px;
  background: var(--danger-bg);
  border-radius: var(--radius-sm);
  font-size: 12px;
  flex-shrink: 0;
}
.failed-summary summary { cursor: pointer; color: var(--danger); font-weight: 500; }
.failed-summary ul { margin: 8px 0 0; padding-left: 20px; }
.failed-summary li { margin-bottom: 4px; color: var(--text-2); }

/* 分页吸底 */
.pg-bar {
  flex-shrink: 0;
  border-top: 1px solid var(--border-light);
  padding: 8px 0 4px;
  margin-top: 8px;
}

.muted { color: var(--text-3); }
.sm { font-size: 11px; }
.center { text-align: center; }

/* ── Step 2 比例尺 + 参考点 ── */
.step-scale {
  display: flex; flex-direction: column;
  flex: 1; min-height: 0;
  padding: 12px 20px;
}
.basis-row {
  display: flex; align-items: center; gap: 12px;
  margin-bottom: 10px; flex-shrink: 0;
  flex-wrap: wrap;
}
.floor-chips { display: flex; flex-wrap: wrap; gap: 6px; }
.floor-chip {
  display: inline-flex; align-items: center; gap: 6px;
  padding: 5px 12px; border-radius: 14px;
  background: var(--surface);
  border: 1px solid var(--border-light);
  font-size: 12px; cursor: pointer;
  color: var(--text-2);
  transition: all 0.15s;
}
.floor-chip:hover { background: rgba(34, 197, 94, 0.08); }
.floor-chip.active {
  background: var(--accent); color: white;
  border-color: var(--accent);
}
.floor-chip.active .muted { color: rgba(255,255,255,0.7); }

.scale-workspace {
  flex: 1; min-height: 0;
  display: grid; grid-template-columns: 1fr 280px;
  gap: 12px;
}
.scale-viewer {
  position: relative; overflow: hidden;
  background:
    linear-gradient(45deg, #e2e8f0 25%, transparent 25%) 0 0/16px 16px,
    linear-gradient(-45deg, #e2e8f0 25%, transparent 25%) 0 8px/16px 16px,
    linear-gradient(45deg, transparent 75%, #e2e8f0 75%) 8px -8px/16px 16px,
    linear-gradient(-45deg, transparent 75%, #e2e8f0 75%) -8px 0/16px 16px,
    #f8fafc;
  border: 1px solid var(--border-light);
  border-radius: var(--radius-md);
  cursor: grab;
}
.scale-viewer.mode-scale,
.scale-viewer.mode-anchor { cursor: crosshair; }
.scale-viewer:active { cursor: grabbing; }
.scale-viewer.mode-scale:active,
.scale-viewer.mode-anchor:active { cursor: crosshair; }

.scale-stage {
  position: absolute; left: 0; top: 0;
  pointer-events: auto;
}
.scale-svg {
  display: block;
  user-select: none;
}
.img-overlay {
  position: absolute; inset: 0;
  display: flex; align-items: center; justify-content: center;
  background: rgba(255,255,255,0.7);
  font-size: 13px;
  pointer-events: none;
}
.viewer-actions {
  position: absolute; bottom: 12px; right: 12px;
  display: flex; align-items: center; gap: 4px;
  background: rgba(255,255,255,0.95);
  padding: 4px 8px; border-radius: var(--radius-sm);
  box-shadow: 0 2px 8px rgba(0,0,0,0.1);
}
.zoom-pct {
  padding: 0 6px;
  color: var(--text-3);
  min-width: 38px; text-align: right;
}

.scale-tools {
  background: var(--surface);
  border: 1px solid var(--border-light);
  border-radius: var(--radius-md);
  padding: 14px;
  display: flex; flex-direction: column;
  gap: 16px;
  overflow-y: auto;
}
.scale-tools h4 {
  margin: 0 0 8px;
  font-size: 12px; font-weight: 600;
  color: var(--text-3);
  text-transform: uppercase;
  letter-spacing: 0.5px;
}
.tool-group { display: flex; flex-direction: column; gap: 8px; }
.tool-btn {
  display: flex; align-items: flex-start; gap: 10px;
  width: 100%; padding: 10px 12px;
  background: var(--white);
  border: 1px solid var(--border-light);
  border-radius: var(--radius-sm);
  cursor: pointer; text-align: left;
  font-size: 13px; color: var(--text);
  transition: all 0.15s;
}
.tool-btn:hover { background: rgba(34, 197, 94, 0.06); border-color: var(--accent); }
.tool-btn.active {
  background: var(--accent); color: white;
  border-color: var(--accent);
}
.tool-btn.active .muted { color: rgba(255,255,255,0.85); }
.tool-btn span { display: flex; flex-direction: column; gap: 2px; }
.tool-btn strong { font-size: 13px; font-weight: 600; }

.meters-row { display: flex; align-items: center; gap: 6px; }
.meters-row .ctrl-input { flex: 1; }

.data-row {
  display: flex; justify-content: space-between; align-items: center;
  padding: 6px 0;
  border-bottom: 1px dashed var(--border-light);
}
.data-row:last-child { border-bottom: none; }
.data-row .t-ok { color: #16a34a; }
.basis-star { color: white; }

/* chip 完成度小点 */
.dot {
  display: inline-block;
  width: 8px; height: 8px;
  border-radius: 50%;
  background: var(--border-light);
  border: 1px solid var(--border);
}
.dot.done-dot {
  background: #16a34a; border-color: #16a34a;
}
.floor-chip.active .dot { background: white; border-color: white; }
.floor-chip.active .dot.done-dot { background: white; border-color: white; }
.floor-chip.done .dot { background: #16a34a; border-color: #16a34a; }

/* 顶点 / 中点交互 */
.vertex { cursor: move; }
.vertex:hover { fill: #ef4444; }
.midpoint { cursor: pointer; }
.midpoint:hover { fill: rgba(34, 197, 94, 0.7); }

.tool-btn:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

/* ── Step 3 三列布局 ── */
.step3-three-col {
  display: grid;
  grid-template-columns: 220px 1fr;
  gap: 12px;
  flex: 1; min-height: 0;
  padding: 12px 20px;
}
.step3-workspace {
  /* 复用 .scale-workspace 的 1fr 280px 网格 (在 step3 里就是 中 + 右) */
}

/* 左侧楼层面板 */
.floor-side {
  background: var(--surface);
  border: 1px solid var(--border-light);
  border-radius: var(--radius-md);
  display: flex; flex-direction: column;
  overflow: hidden;
}
.floor-side-head {
  padding: 12px 14px 10px;
  border-bottom: 1px solid var(--border-light);
  flex-shrink: 0;
}
.floor-side-head h4 {
  margin: 0 0 8px;
  font-size: 12px; font-weight: 600;
  color: var(--text-3);
  text-transform: uppercase;
  letter-spacing: 0.5px;
}
.side-summary {
  display: flex; flex-direction: column; gap: 3px;
}
.side-summary > div {
  display: flex; align-items: center; gap: 5px;
  font-size: 11px;
}
.side-summary strong { color: var(--text); }
.side-summary .t-ok { color: #16a34a; }
.floor-side-list {
  flex: 1; min-height: 0;
  overflow-y: auto;
  padding: 8px;
  display: flex; flex-direction: column; gap: 6px;
}
.floor-side-list::-webkit-scrollbar { width: 6px; }
.floor-side-list::-webkit-scrollbar-thumb { background: var(--border); border-radius: 3px; }

.floor-card {
  flex-shrink: 0;
  width: 100%;
  padding: 8px 10px;
  background: var(--white);
  border: 1px solid var(--border-light);
  border-radius: var(--radius-sm);
  cursor: pointer;
  transition: all 0.15s;
  display: flex; flex-direction: column; gap: 5px;
}
.floor-card:hover {
  background: rgba(34, 197, 94, 0.04);
  border-color: var(--accent);
}
.floor-card.active {
  background: rgba(34, 197, 94, 0.10);
  border-color: var(--accent);
  box-shadow: 0 0 0 2px rgba(34, 197, 94, 0.15);
}
.floor-card.basis {
  border-left: 3px solid #f59e0b;
}
.card-name-row {
  display: flex; align-items: baseline; gap: 4px;
  font-size: 13px; font-weight: 600;
}
.card-name { color: var(--text); }
.card-status {
  display: flex; flex-wrap: wrap; gap: 4px;
}
.badge {
  display: inline-flex; align-items: center; gap: 3px;
  padding: 2px 6px;
  font-size: 10px;
  border-radius: 8px;
  font-weight: 500;
}
.basis-badge { background: rgba(245, 158, 11, 0.15); color: #d97706; }
.done-badge { background: rgba(34, 197, 94, 0.15); color: #16a34a; }
.edit-badge { background: rgba(59, 130, 246, 0.15); color: var(--accent); }
.pending-badge { background: var(--surface); color: var(--text-3); border: 1px dashed var(--border); }

/* ── 批量同步卡片 (突出) ── */
.batch-apply-card {
  background: linear-gradient(135deg, rgba(34, 197, 94, 0.08), rgba(59, 130, 246, 0.06));
  border: 1px solid var(--accent);
  border-radius: var(--radius-md);
  padding: 12px 14px;
  display: flex; flex-direction: column; gap: 8px;
  position: relative;
}
.batch-head {
  display: flex; align-items: center; gap: 6px;
  font-size: 13px; font-weight: 600;
  color: var(--accent);
}
.batch-desc { line-height: 1.4; margin: 0; }
.batch-btn {
  display: inline-flex; align-items: center; justify-content: center; gap: 6px;
  width: 100%;
  padding: 9px 12px;
  font-size: 13px; font-weight: 600;
}
.batch-btn:disabled {
  opacity: 0.45;
  cursor: not-allowed;
}
.batch-count {
  font-family: var(--font-num);
  font-weight: 500;
  opacity: 0.85;
}

/* ── Step 4 对齐工具 ── */
.overlay-toggle {
  display: flex; align-items: center; gap: 8px;
  font-size: 12px; color: var(--text-2);
  cursor: pointer;
  padding: 6px 0;
}
.overlay-toggle input { cursor: pointer; }
.opacity-row {
  display: flex; align-items: center; gap: 6px;
  padding: 4px 0;
  font-size: 11px;
}
.opacity-row input[type='range'] {
  flex: 1;
  accent-color: var(--accent);
}
.opacity-row .mono { min-width: 36px; text-align: right; }

.nudge-grid {
  display: grid;
  grid-template-columns: repeat(3, 36px);
  grid-template-rows: repeat(3, 36px);
  gap: 4px;
  justify-content: center;
}
.nudge-grid .nudge-btn:nth-child(1) { grid-column: 2; grid-row: 1; }
.nudge-grid .nudge-btn:nth-child(2) { grid-column: 1; grid-row: 2; }
.nudge-grid .nudge-btn:nth-child(3) { grid-column: 3; grid-row: 2; }
.nudge-grid .nudge-btn:nth-child(4) { grid-column: 2; grid-row: 3; }
.nudge-btn {
  width: 36px; height: 36px;
  background: var(--white);
  border: 1px solid var(--border-light);
  border-radius: var(--radius-sm);
}
.nudge-btn:hover {
  background: rgba(34, 197, 94, 0.08);
  border-color: var(--accent);
  color: var(--accent);
}
.nudge-step {
  display: flex; align-items: center; gap: 8px;
  margin-top: 6px;
}
.nudge-step-input {
  flex: 1;
  height: 28px;
  font-size: 12px;
}
.is-basis-card {
  cursor: default;
  opacity: 0.92;
}
.is-basis-card:hover {
  background: var(--white);
  border-color: var(--border-light);
}

/* SVG 容器溢出可见, 让平移后的当前层不被裁剪 */
.svg-overflow-visible { overflow: visible; }

/* 拖动当前层 cursor */
.scale-viewer.mode-drag { cursor: move; }
.scale-viewer.mode-drag:active { cursor: grabbing; }

/* 阈值输入 */
.threshold-row {
  display: flex; align-items: center; gap: 4px;
  margin-top: 4px;
}
.threshold-input {
  width: 56px; height: 24px;
  padding: 0 6px;
  font-size: 11px;
  font-family: var(--font-num);
  text-align: right;
}

/* 偏移误差面板 */
.offset-meter-panel {
  padding: 8px 10px;
  background: var(--surface);
  border-radius: var(--radius-sm);
  border-left: 3px solid var(--border);
  display: flex; flex-direction: column; gap: 2px;
}
.offset-meter-panel.good {
  border-left-color: #16a34a;
  background: rgba(34, 197, 94, 0.08);
}
.offset-meter-panel.ok {
  border-left-color: #f59e0b;
  background: rgba(245, 158, 11, 0.08);
}
.offset-meter-panel.bad {
  border-left-color: var(--danger);
  background: var(--danger-bg);
}
.offset-row {
  display: flex; justify-content: space-between; align-items: center;
}
.offset-value {
  font-size: 16px; font-weight: 700;
}
.offset-meter-panel.good .offset-value { color: #16a34a; }
.offset-meter-panel.ok .offset-value { color: #d97706; }
.offset-meter-panel.bad .offset-value { color: var(--danger); }

/* 确认对齐按钮 */
.confirm-btn {
  width: 100%;
  padding: 10px 12px;
  font-size: 13px; font-weight: 600;
  display: inline-flex; align-items: center; justify-content: center; gap: 6px;
}
.confirm-btn:disabled {
  opacity: 0.45;
  cursor: not-allowed;
}

/* 待确认徽章 */
.warn-badge {
  background: rgba(245, 158, 11, 0.15);
  color: #d97706;
}

/* ── 预览弹窗 ── */
.preview-modal {
  position: fixed; inset: 0;
  background: rgba(0, 0, 0, 0.65);
  z-index: 2000;
  display: flex; align-items: center; justify-content: center;
  padding: 24px;
}
.preview-box {
  width: 90vw; max-width: 1280px;
  height: 88vh;
  background: var(--white);
  border-radius: var(--radius-md);
  display: flex; flex-direction: column;
  overflow: hidden;
  box-shadow: 0 20px 60px rgba(0, 0, 0, 0.4);
}
.preview-head {
  display: flex; justify-content: space-between; align-items: center;
  padding: 10px 16px;
  background: var(--surface);
  border-bottom: 1px solid var(--border-light);
  flex-shrink: 0;
}
.preview-title {
  display: flex; align-items: center; gap: 10px;
  font-size: 14px; font-weight: 600;
  min-width: 0;
}
.preview-controls { display: flex; gap: 4px; align-items: center; }
.preview-canvas {
  flex: 1; min-height: 0;
  position: relative; overflow: hidden;
  background:
    linear-gradient(45deg, #e2e8f0 25%, transparent 25%) 0 0/20px 20px,
    linear-gradient(-45deg, #e2e8f0 25%, transparent 25%) 0 10px/20px 20px,
    linear-gradient(45deg, transparent 75%, #e2e8f0 75%) 10px -10px/20px 20px,
    linear-gradient(-45deg, transparent 75%, #e2e8f0 75%) -10px 0/20px 20px,
    #f8fafc;
  cursor: grab;
}
.preview-canvas:active { cursor: grabbing; }
.preview-loading {
  position: absolute; left: 50%; top: 50%;
  transform: translate(-50%, -50%);
  font-size: 13px;
}
.preview-foot {
  padding: 6px 16px;
  text-align: center;
  border-top: 1px solid var(--border-light);
  background: var(--surface);
  flex-shrink: 0;
}

/* ── Step 5 地图位置校准 ── */
.step5-position {
  display: flex; flex-direction: column;
  flex: 1; min-height: 0;
  overflow: hidden;
}
.step5-status {
  display: flex; gap: 18px; align-items: center;
  padding: 8px 16px;
  background: var(--surface);
  border-bottom: 1px solid var(--border-light);
  flex-shrink: 0;
  flex-wrap: wrap;
  font-size: 12px;
}
.step5-status .status-item {
  display: inline-flex; align-items: center; gap: 6px;
  color: var(--text-2);
}
.step5-status strong { color: var(--text); font-weight: 600; }
.step5-status .mono {
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-size: 11.5px;
}
.step5-body {
  display: grid; grid-template-columns: 1fr 320px;
  gap: 0;
  flex: 1; min-height: 0;
  overflow: hidden;
}
.step5-map-wrap {
  position: relative;
  background: #e5e7eb;
  overflow: hidden;
  min-height: 0;
}
.step5-map { position: absolute; inset: 0; }
.step5-boundary-svg {
  position: absolute; inset: 0;
  width: 100%; height: 100%;
  z-index: 60;
  pointer-events: none;
  overflow: visible;
}
.step5-overlay {
  position: absolute;
  cursor: grab;
  z-index: 50;
  pointer-events: auto;
  transition: opacity 0.1s;
}
.step5-overlay.dragging { cursor: grabbing; }
.step5-overlay-img {
  width: 100%; height: 100%;
  display: block;
  user-select: none;
  pointer-events: none;
  transform-origin: center center;
  background: rgba(255,255,255,0.4);
  border: 1px solid rgba(59, 130, 246, 0.6);
  box-shadow: 0 0 0 1px rgba(255,255,255,0.5);
}
.step5-overlay-cross {
  position: absolute;
  left: 50%; top: 50%;
  width: 24px; height: 24px;
  margin: -12px 0 0 -12px;
  pointer-events: none;
  z-index: 2;
}
.step5-overlay-cross::before,
.step5-overlay-cross::after {
  content: '';
  position: absolute;
  background: #ef4444;
  box-shadow: 0 0 0 1px rgba(255,255,255,0.8);
}
.step5-overlay-cross::before {
  left: 50%; top: 0; bottom: 0; width: 2px; margin-left: -1px;
}
.step5-overlay-cross::after {
  top: 50%; left: 0; right: 0; height: 2px; margin-top: -1px;
}
.step5-tip {
  position: absolute;
  left: 50%; bottom: 12px;
  transform: translateX(-50%);
  background: rgba(255,255,255,0.92);
  padding: 4px 12px;
  border-radius: 12px;
  border: 1px solid var(--border-light);
  font-size: 11px;
  pointer-events: none;
  z-index: 100;
}

.step5-panel {
  border-left: 1px solid var(--border-light);
  background: var(--white);
  display: flex; flex-direction: column;
  padding: 12px 14px;
  gap: 14px;
  overflow-y: auto;
  min-height: 0;
}
.step5-panel .panel-title {
  margin: 0 0 4px;
  font-size: 13px; font-weight: 600;
  color: var(--text);
  padding-bottom: 6px;
  border-bottom: 1px solid var(--border-light);
}
.step5-panel .ctrl-block {
  display: flex; flex-direction: column;
  gap: 6px;
}
.step5-panel .ctrl-head {
  display: flex; justify-content: space-between; align-items: center;
  font-size: 11.5px;
  color: var(--text-2);
}
.step5-panel .ctrl-head .mono {
  font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace;
  font-weight: 600;
  color: var(--text);
}
.step5-panel .slider {
  -webkit-appearance: none;
  width: 100%; height: 4px;
  border-radius: 2px;
  background: var(--border);
  outline: none;
}
.step5-panel .slider::-webkit-slider-thumb {
  -webkit-appearance: none; appearance: none;
  width: 14px; height: 14px;
  border-radius: 50%;
  background: var(--accent);
  cursor: pointer;
  border: 2px solid var(--white);
  box-shadow: 0 1px 3px rgba(0,0,0,0.2);
}
.step5-panel .slider::-moz-range-thumb {
  width: 14px; height: 14px;
  border-radius: 50%;
  background: var(--accent);
  cursor: pointer;
  border: 2px solid var(--white);
}
.step5-panel .rotate-quick {
  display: flex; gap: 4px;
  flex-wrap: wrap;
}
.step5-panel .ctrl-xs {
  padding: 2px 8px;
  font-size: 11px;
  height: 22px;
}
.step5-panel .ctrl-sm.full { width: 100%; justify-content: center; }
.step5-panel .ctrl-check {
  display: flex; align-items: center; gap: 6px;
  font-size: 11.5px;
  color: var(--text-2);
  cursor: pointer;
}
.step5-panel .panel-note {
  margin: 4px 0 0;
  font-size: 10.5px;
  line-height: 1.4;
  padding: 4px 8px;
  background: var(--surface);
  border-radius: 4px;
}
.step5-panel .nudge-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 4px;
}
.step5-panel .nudge-grid button {
  height: 26px;
  font-weight: 600;
}

@media (max-width: 1100px) {
  .step5-body { grid-template-columns: 1fr 270px; }
}
</style>
