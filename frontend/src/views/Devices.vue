<template>
  <PageLayout>
    <template #top>
      <NfBreadcrumb :items="[{ label: 'NetFlex', to: '/' }, { label: '设备管理' }]" />

      <!-- 双 tab 头 -->
      <div class="tabs-bar">
        <button class="tab-btn" :class="{ active: activeTab === 'whitelist' }"
                @click="switchTab('whitelist')">
          <ListChecks :size="14" />
          <span>设备白名单</span>
        </button>
        <button class="tab-btn" :class="{ active: activeTab === 'stranger' }"
                @click="switchTab('stranger')">
          <ShieldAlert :size="14" />
          <span>陌生访问</span>
          <span v-if="strangerUnreadCount > 0" class="tab-num tab-num-danger">{{ strangerUnreadCount }}</span>
        </button>
      </div>

      <!-- 历史 pending 黄条 -->
      <div v-if="activeTab === 'whitelist' && historyPendingCount > 0 && filters.status !== 'pending'"
           class="pending-banner">
        <AlertTriangle :size="16" />
        <span>您有 <b>{{ historyPendingCount }}</b> 个历史"待确认"设备 (Sprint H 之前网关老逻辑遗留, 需要您逐个处理)</span>
        <button class="banner-action" @click="filters.status = 'pending'; resetPage()">
          立即处理 <ChevronRight :size="14" />
        </button>
      </div>

      <!-- whitelist tab 工具条 -->
      <template v-if="activeTab === 'whitelist'">
        <div class="toolbar">
          <div class="filters">
            <span class="ctrl-wrap">
              <Search :size="14" class="ctrl-icon" />
              <input v-model="filters.search" class="ctrl ctrl-with-icon"
                     placeholder="搜索名称 / IP / 型号" style="width:240px" />
            </span>
            <NfSelect v-model="filters.type" :options="TYPE_FILTER_OPTIONS"
                      placeholder="全部类型" compact />
            <NfSelect v-model="filters.brand" :options="brandOptions"
                      placeholder="全部品牌" compact />
            <NfSelect v-if="systemOptions.length > 1"
                      v-model="filters.system_id" :options="systemOptions"
                      placeholder="全部系统" compact @change="onSystemFilterChange" />
            <NfSelect v-model="filters.source" :options="SOURCE_OPTIONS"
                      placeholder="全部添加方式" compact />
            <NfSelect v-model="filters.status" :options="STATUS_FILTER_OPTIONS"
                      placeholder="全部状态" compact />
            <div class="cap-wrap">
              <NfMultiSelect v-model="filters.capabilities" :options="capabilityOptions"
                             placeholder="全部能力" :searchable="false" />
            </div>
            <button class="ctrl ctrl-ghost" @click="resetFilters">
              <RotateCcw :size="14" /> 重置
            </button>
          </div>
          <div class="toolbar-actions">
            <button v-if="selectedDeviceIds.length > 0" class="ctrl ctrl-ghost"
                    @click="selectedDeviceIds = []">
              取消选中
            </button>
            <button v-if="selectedDeviceIds.length > 0" class="ctrl ctrl-danger"
                    @click="confirmBatchDelete">
              <Trash2 :size="14" /> 批量删除 ({{ selectedDeviceIds.length }})
            </button>
            <button class="ctrl ctrl-ghost" @click="openOpLog">
              <History :size="14" /> 操作记录
            </button>
            <button class="ctrl ctrl-ghost" @click="exportDevices" :disabled="exporting">
              <Download :size="14" /> {{ exporting ? '导出中…' : '导出' }}
            </button>
            <button class="ctrl ctrl-ghost" @click="downloadImportTemplate">
              <FileDown :size="14" /> 导入模板
            </button>
            <button class="ctrl ctrl-ghost" @click="triggerImport" :disabled="importing">
              <Upload :size="14" /> {{ importing ? '导入中…' : '导入' }}
            </button>
            <input ref="importFileInput" type="file" accept=".xlsx" style="display:none"
                   @change="onImportFileSelected" />
            <button class="ctrl ctrl-primary" @click="openDeviceDialog()">
              <Plus :size="14" /> 新增设备
            </button>
          </div>
        </div>

        <!-- 表格顶部总数 + 各分类数量说明 -->
        <div class="table-summary">
          共 <span class="num">{{ allDevices.length }}</span> 台设备
          <span class="summary-sep">·</span>
          <template v-for="(t, idx) in DEVICE_TYPES_RAW" :key="t">
            <span class="summary-item" v-if="countByType(t) > 0">
              {{ t }} <span class="num">{{ countByType(t) }}</span>
            </span>
          </template>
        </div>
      </template>

      <!-- stranger tab 工具条 -->
      <template v-else>
        <div class="toolbar">
          <div class="filters">
            <span class="ctrl-wrap">
              <Search :size="14" class="ctrl-icon" />
              <input v-model="strangerFilters.search" class="ctrl ctrl-with-icon"
                     placeholder="搜索 IP 或来源" style="width:240px" />
            </span>
            <NfSelect v-model="strangerFilters.statusGroup" :options="STRANGER_STATUS_OPTIONS"
                      placeholder="全部" compact @change="loadRejected" />
            <button class="ctrl ctrl-ghost" @click="loadRejected">
              <RotateCcw :size="14" /> 刷新
            </button>
          </div>
          <div class="toolbar-actions" v-if="selectedRejectedIds.length > 0">
            <button class="ctrl ctrl-ghost" @click="selectedRejectedIds = []">
              取消选中
            </button>
            <button class="ctrl ctrl-ghost" @click="batchMarkViewed">
              <Eye :size="14" /> 批量已阅 ({{ selectedRejectedIds.length }})
            </button>
            <button class="ctrl ctrl-danger" @click="batchDismiss">
              <X :size="14" /> 批量忽略 ({{ selectedRejectedIds.length }})
            </button>
          </div>
        </div>

        <div class="table-summary">
          共 <span class="num">{{ filteredRejected.length }}</span> 条记录
          <span class="summary-sep">·</span>
          未读 <span class="num">{{ strangerUnreadCount }}</span>
        </div>
      </template>
    </template>

    <!-- 主体表格 -->
    <div v-show="activeTab === 'whitelist'" class="table-wrap">
      <table v-data-table="'devices-whitelist'" class="dev-tbl">
        <thead>
          <tr>
            <th class="col-check">
              <input type="checkbox" :checked="allDevicesSelected"
                     @change="toggleSelectAllDevices" />
            </th>
            <th class="col-seq">#</th>
            <th class="col-name">设备别名</th>
            <th class="col-type">类型</th>
            <th class="col-model">产品型号</th>
            <th class="col-brand">品牌</th>
            <th class="col-ip">IP</th>
            <th class="col-source">添加方式</th>
            <th class="col-cap">能力</th>
            <th class="col-status">状态</th>
            <th class="col-last-seen">最新上报时间</th>
            <th class="col-ops">操作</th>
          </tr>
        </thead>
        <tbody>
          <template v-if="loading">
            <tr><td colspan="12" class="state-cell">加载中…</td></tr>
          </template>
          <template v-else-if="!filteredDevices.length">
            <tr><td colspan="12" class="state-cell">
              <HardDrive :size="32" style="opacity:0.4" />
              <p style="margin-top:8px">暂无设备数据</p>
            </td></tr>
          </template>
          <template v-else>
            <tr v-for="(d, i) in pagedDevices" :key="d.id" class="row-main">
              <td class="col-check">
                <input type="checkbox" v-model="selectedDeviceIds" :value="d.id" />
              </td>
              <td class="col-seq num muted">{{ (page - 1) * pageSize + i + 1 }}</td>
              <td class="col-name">
                <strong>{{ d.name }}</strong>
                <span v-if="d.status === 'pending'" class="pending-pill" title="历史待确认设备">待确认</span>
              </td>
              <td class="col-type">{{ d.type }}</td>
              <td class="col-model muted">{{ d.product_model || '—' }}</td>
              <td class="col-brand muted">{{ d.product_brand || '—' }}</td>
              <td class="col-ip mono">{{ d.device_ip || '—' }}</td>
              <td class="col-source">
                <span v-if="d.source === 'driver_managed'" class="src-badge src-driver" title="网关托管">
                  <Cpu :size="12" /> 网关
                </span>
                <span v-else-if="d.source === 'promoted'" class="src-badge src-promoted" title="陌生访问转正">
                  <Sparkles :size="12" /> 转正
                </span>
                <span v-else class="src-badge src-manual" title="手动新增">
                  <Pencil :size="12" /> 手动
                </span>
              </td>
              <td class="col-cap cap-cell">
                <template v-if="getDeviceCaps(d).length">
                  <span v-for="code in getDeviceCaps(d)" :key="code"
                        class="cap-chip" :class="'cap-grp-' + getCapGroup(code)">
                    {{ getCapName(code) }}
                  </span>
                </template>
                <span v-else class="muted">—</span>
              </td>
              <td class="col-status">
                <span class="status-badge" :class="d.status">{{ STATUS_LABELS[d.status] || d.status }}</span>
              </td>
              <td class="col-last-seen mono muted">{{ formatTime(d.last_seen_at) }}</td>
              <td class="col-ops">
                <button class="action-link" @click="openDetail(d)">详情</button>
                <button class="action-link" @click="openDeviceDialog(d)">编辑</button>
                <button class="action-link" @click="openLocationDialog(d)">位置</button>
                
                <button class="action-link danger" @click="confirmDelete(d)">删除</button>
              </td>
            </tr>
          </template>
        </tbody>
      </table>
    </div>

    <!-- 陌生访问表格 -->
    <div v-show="activeTab === 'stranger'" class="table-wrap">
      <table v-data-table="'devices-whitelist'" class="dev-tbl">
        <thead>
          <tr>
            <th class="col-unread"></th>
            <th class="col-check">
              <input type="checkbox" :checked="allRejectedSelected"
                     @change="toggleSelectAllRejected" />
            </th>
            <th class="col-seq">#</th>
            <th class="col-ip-rej">设备 IP</th>
            <th class="col-source-rej">来源</th>
            <th class="col-time">首次尝试</th>
            <th class="col-time">最近尝试</th>
            <th class="col-count">次数</th>
            <th class="col-rej-status">处理状态</th>
            <th class="col-ops">操作</th>
          </tr>
        </thead>
        <tbody>
          <template v-if="rejectedLoading">
            <tr><td colspan="10" class="state-cell">加载中…</td></tr>
          </template>
          <template v-else-if="!filteredRejected.length">
            <tr><td colspan="10" class="state-cell">
              <ShieldCheck :size="32" style="opacity:0.4" />
              <p style="margin-top:8px">暂无陌生访问记录</p>
            </td></tr>
          </template>
          <template v-else>
            <tr v-for="(r, i) in pagedRejected" :key="r.id" class="row-main">
              <td class="col-unread">
                <span v-if="isUnread(r)" class="unread-dot" title="未查看详情" />
              </td>
              <td class="col-check">
                <input type="checkbox" v-model="selectedRejectedIds" :value="r.id"
                       :disabled="r.status !== 'pending'" />
              </td>
              <td class="col-seq num muted">{{ (rejectedPage - 1) * rejectedPageSize + i + 1 }}</td>
              <td class="col-ip-rej mono">{{ r.ip }}</td>
              <td class="col-source-rej">{{ sourceLabel(r) }}</td>
              <td class="col-time">{{ formatTime(r.first_attempt_at) }}</td>
              <td class="col-time">{{ formatTime(r.last_attempt_at) }}</td>
              <td class="col-count num">
                <span class="count-pill">{{ r.count }}</span>
              </td>
              <td class="col-rej-status">
                <span class="rej-status-badge" :class="'rej-' + (r.status || 'pending')">
                  {{ rejectedStatusLabel(r) }}
                </span>
              </td>
              <td class="col-ops">
                <button v-if="r.status === 'pending'" class="action-link" @click="promoteRejected(r)">转正</button>
                <button v-if="r.status === 'pending'" class="action-link danger" @click="dismissRejected(r)">忽略</button>
                <button class="action-link" @click="openRejectedDetail(r)">详情</button>
              </td>
            </tr>
          </template>
        </tbody>
      </table>
    </div>

    <template #bottom>
      <NfPagination v-if="activeTab === 'whitelist' && filteredDevices.length > 0"
                    :total="filteredDevices.length"
                    v-model:page="page" v-model:pageSize="pageSize" />
      <NfPagination v-else-if="activeTab === 'stranger' && filteredRejected.length > 0"
                    :total="filteredRejected.length"
                    v-model:page="rejectedPage" v-model:pageSize="rejectedPageSize" />
    </template>
  </PageLayout>

  <!-- 导入结果 dialog -->
  <Teleport to="body">
    <Transition name="fade">
      <div v-if="importResultVisible" class="dlg-mask" @click="importResultVisible=false" />
    </Transition>
    <Transition name="zoom">
      <div v-if="importResultVisible" class="dlg-panel dlg-import" role="dialog">
        <header class="dlg-header">
          <h3>导入结果</h3>
          <button class="icon-btn" @click="importResultVisible=false"><X :size="18" /></button>
        </header>
        <div class="dlg-body" v-if="importResult">
          <div class="ir-summary">
            <div class="ir-stat ir-stat-ok">
              <div class="ir-num">{{ importResult.created }}</div>
              <div class="ir-label">成功新建</div>
            </div>
            <div class="ir-stat ir-stat-info">
              <div class="ir-num">{{ importResult.restored }}</div>
              <div class="ir-label">恢复软删除</div>
            </div>
            <div class="ir-stat ir-stat-warn">
              <div class="ir-num">{{ importResult.skipped }}</div>
              <div class="ir-label">跳过</div>
            </div>
          </div>
          <div v-if="importResult.errors && importResult.errors.length" class="ir-errors">
            <div class="ir-errors-title">跳过明细</div>
            <table v-data-table="'devices-aux'" class="ir-table">
              <thead>
                <tr><th>Sheet</th><th>行</th><th>别名</th><th>IP</th><th>原因</th></tr>
              </thead>
              <tbody>
                <tr v-for="(er, i) in importResult.errors" :key="i">
                  <td>{{ er.sheet || '-' }}</td>
                  <td class="mono">{{ er.row }}</td>
                  <td>{{ er.alias || '-' }}</td>
                  <td class="mono">{{ er.ip || '-' }}</td>
                  <td class="ir-msg">{{ er.message }}</td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
        <footer class="dlg-footer">
          <button class="ctrl ctrl-ghost" @click="importResultVisible=false">关闭</button>
        </footer>
      </div>
    </Transition>
  </Teleport>

  <!-- 操作记录 dialog -->
  <Teleport to="body">
    <Transition name="fade">
      <div v-if="opLogVisible" class="dlg-mask" @click="opLogVisible=false" />
    </Transition>
    <Transition name="zoom">
      <div v-if="opLogVisible" class="dlg-panel dlg-oplog" role="dialog">
        <header class="dlg-header">
          <h3>设备白名单 · 操作记录</h3>
          <button class="icon-btn" @click="opLogVisible=false"><X :size="18" /></button>
        </header>
        <div class="dlg-body">
          <div v-if="opLogLoading" class="dlg-loading">加载中…</div>
          <table v-data-table="'devices-aux'" v-else-if="opLogList.length" class="ir-table">
            <thead>
              <tr><th>时间</th><th>动作</th><th>对象</th><th>结果</th><th>详情</th><th>操作人</th></tr>
            </thead>
            <tbody>
              <tr v-for="r in opLogList" :key="r.id">
                <td class="mono ts-col">{{ fmtTs(r.created_at) }}</td>
                <td><span class="op-pill" :class="'op-'+r.action">{{ actionLabel(r.action) }}</span></td>
                <td>
                  <div class="alias">{{ r.device_alias || '-' }}</div>
                  <div class="sub mono" v-if="r.device_ip">{{ r.device_ip }}</div>
                </td>
                <td><span class="op-pill" :class="'res-'+r.result">{{ resultLabel(r.result) }}</span></td>
                <td class="ir-msg">{{ r.detail || '-' }}</td>
                <td class="mono sub">{{ r.operator || '-' }}</td>
              </tr>
            </tbody>
          </table>
          <div v-else class="dlg-empty">暂无记录</div>
        </div>
        <footer class="dlg-footer">
          <button class="ctrl ctrl-ghost" @click="openOpLog">刷新</button>
          <button class="ctrl ctrl-ghost" @click="opLogVisible=false">关闭</button>
        </footer>
      </div>
    </Transition>
  </Teleport>

  <DeviceDrawer
    v-model:visible="dialogVisible"
    :editing="editingDevice"
    :cap-dict="capDict"
    :product-types="cachedProductTypes"
    :floors="cachedFloors"
    :type-options="DEVICE_TYPES_RAW"
    :all-devices="allDevices"
    :project-id="projectStore.currentProjectId"
    :prefill="dialogPrefill"
    @saved="onDeviceSaved" />

  <DeviceDetailDrawer
    v-model:visible="detailDrawerVisible"
    :device="detailDevice"
    :areas="cachedAreas"
    :systems="projectStore.systems"
    :product-types="cachedProductTypes"
    @edit="openDeviceDialog" />

  <RejectedAttemptDetailDrawer
    v-model:visible="rejectedDetailVisible"
    :record="rejectedDetailRecord"
    @promote="promoteRejected"
    @dismiss="dismissRejected" />

  <DeviceLocationDialog
    v-model:visible="locationDialogVisible"
    :device="locationDialogDevice"
    :floors="cachedFloors" />

  <NfConfirm
    v-model:visible="deleteConfirmVisible"
    :title="deleteConfirmTitle"
    :message="deleteConfirmMessage"
    confirm-text="确定删除"
    @confirm="doDelete" />

  <!-- Fullscreen Location Modal -->
    <Teleport to="body">
      <div class="location-modal" v-if="locationModalVisible">
        <div class="location-header">
          <button class="location-close" @click="closeLocationModal"><X :size="20" /></button>
          <span class="location-title">设备定位 — {{ locDevice?.name }}</span>
          <div class="location-hint">
            <Crosshair :size="14" />
            <span>点击地图或图纸放置设备位置</span>
          </div>
          <div style="width:32px"></div>
        </div>
        <div class="location-map-wrap">
          <div ref="locationMapEl" class="location-map-container"></div>
          <div ref="locFogEl" class="loc-fog"></div>
          <div ref="locFloorPlanEl" class="loc-floor-plan"></div>
          <div ref="locBoundaryEl" class="loc-boundary"></div>
          <div ref="locMarkerLayerEl" class="loc-marker-layer"></div>

          <!-- Floor selector -->
          <div class="loc-floor-selector" v-show="locIndoorMode">
            <span class="building-name">{{ locActiveArea?.name }}</span>
            <span class="floor-sep">&middot;</span>
            <select class="loc-floor-select" :value="locActiveFloor?.id" @change="onLocFloorChange(Number($event.target.value))">
              <option v-for="f in locActiveArea?.floors || []" :key="f.id" :value="f.id">{{ f.name }}</option>
            </select>
          </div>

          <!-- Confirm bar -->
          <div class="loc-confirm-bar" v-show="placementPos || placementIndoor">
            <div class="loc-coords">{{ locCoordsText }}</div>
            <button class="btn-secondary" @click="clearPlacement">清除</button>
            <button class="btn-primary" @click="confirmLocationSave">
              <Check :size="16" />
              定位位置
            </button>
          </div>
        </div>
      </div>
    </Teleport>
</template>

<script setup>
import { ref, reactive, computed, onMounted, nextTick, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api, download } from '../api'
import {
  Plus, X, HardDrive, Crosshair, Check, Cpu, Pencil,
  Search, RotateCcw, ListChecks, ShieldAlert, ShieldCheck,
  AlertTriangle, ChevronRight, Eye, Trash2, Sparkles,
  Download, Upload, FileDown, History,
} from 'lucide-vue-next'
import PageLayout from '../components/PageLayout.vue'
import NfBreadcrumb from '../components/NfBreadcrumb.vue'
import NfPagination from '../components/NfPagination.vue'
import NfSelect from '../components/NfSelect.vue'
import NfMultiSelect from '../components/NfMultiSelect.vue'
import NfConfirm from '../components/NfConfirm.vue'
import DeviceDetailDrawer from '../components/DeviceDetailDrawer.vue'
import DeviceDrawer from '../components/DeviceDrawer.vue'
import RejectedAttemptDetailDrawer from '../components/RejectedAttemptDetailDrawer.vue'
import DeviceLocationDialog from '../components/DeviceLocationDialog.vue'
import { useProjectStore } from '../stores/project'
import { metersPointToImgPct } from '../utils/coords'

const route = useRoute()
const router = useRouter()
const projectStore = useProjectStore()

// === 类型枚举 (Sprint H.5+H.6) ===
// H.7+: DEVICE_TYPES_RAW 派生自产品库 distinct product_type, 顺序对齐数据
const DEVICE_TYPES_RAW = computed(() => {
  const set = new Set()
  for (const p of (cachedProductTypes.value || [])) {
    if (p && p.product_type) set.add(p.product_type)
  }
  return Array.from(set).sort()
})

// H.7+: 类型筛选只展示白名单实际存在的类型 (空白名单时只剩"全部类型")
const TYPE_FILTER_OPTIONS = computed(() => {
  const set = new Set()
  for (const d of allDevices.value) {
    if (d && d.type) set.add(d.type)
  }
  const opts = [{ value: '', label: '全部类型' }]
  for (const t of Array.from(set).sort()) {
    opts.push({ value: t, label: t })
  }
  return opts
})

const STATUS_LABELS = { online: '在线', offline: '离线', alert: '告警', pending: '待确认' }
const STATUS_FILTER_OPTIONS = [
  { value: '', label: '全部状态' },
  { value: 'online', label: '在线' },
  { value: 'offline', label: '离线' },
  { value: 'alert', label: '告警' },
  { value: 'pending', label: '历史待确认' },
]
const SOURCE_OPTIONS = [
  { value: '', label: '全部添加方式' },
  { value: 'manual_managed', label: '手动新增' },
  { value: 'promoted', label: '设备转正' },
  { value: 'driver_managed', label: '网关托管' },
]

// 陌生访问 Sprint H.6: 默认全部, 选项 4 个
// statusGroup 是前端的虚拟枚举: '' (全部) / 'unread' (status=pending && viewed_at=null) / 'promoted' / 'dismissed'
const STRANGER_STATUS_OPTIONS = [
  { value: '',          label: '全部' },
  { value: 'unread',    label: '未读' },
  { value: 'promoted',  label: '已转正' },
  { value: 'dismissed', label: '已忽略' },
]

// device_type 英文代号 → 中文驱动名 (用于"来源"列展示)
const DEVICE_TYPE_CN = {
  channel_machine:    '信道机驱动',
  near_end_machine:   '近端机驱动',
  far_end_machine:    '远端机驱动',
  walkie_talkie:      '对讲机驱动',
  bluetooth_tag:      '蓝牙标签驱动',
  rf_antenna:         'RF天线驱动',
  location_antenna:   '定位天线驱动',
}

const activeTab = ref('whitelist')

function switchTab(t) {
  activeTab.value = t
  if (t === 'stranger' && rejected.value.length === 0) loadRejected()
}

// === 白名单数据 ===
const allDevices = ref([])
const capDict = ref([])
const cachedAreas = ref([])
const cachedProductTypes = ref([])
const cachedFloors = ref([])
const loading = ref(false)
const selectedDeviceIds = ref([])

const filters = reactive({
  search:       '',
  type:         '',
  brand:        '',
  system_id:    '',
  source:       '',
  status:       '',
  capabilities: [],
})
const page = ref(1)
const pageSize = ref(15)

function resetPage() { page.value = 1 }
function resetFilters() {
  filters.search = ''
  filters.type = ''
  filters.brand = ''
  filters.system_id = ''
  filters.source = ''
  filters.status = ''
  filters.capabilities = []
  page.value = 1
}

const systemOptions = computed(() => [
  { value: '', label: '全部系统' },
  ...projectStore.systems.map(s => ({ value: s.id, label: s.name })),
])

// 品牌选项: 从设备的 product_brand 字段去重
const brandOptions = computed(() => {
  const set = new Set()
  for (const d of allDevices.value) {
    if (d.product_brand) set.add(d.product_brand)
  }
  return [
    { value: '', label: '全部品牌' },
    ...[...set].sort().map(b => ({ value: b, label: b })),
  ]
})

// 能力复选选项 (来自 capDict)
const capabilityOptions = computed(() =>
  capDict.value.map(c => ({ value: c.code, label: c.name, desc: c.group }))
)

function onSystemFilterChange() { loadDevices() }

function getCapName(code) {
  const c = capDict.value.find(x => x.code === code)
  return c ? c.name : code
}
function getCapGroup(code) {
  const c = capDict.value.find(x => x.code === code)
  return c ? c.group : 'source'
}
function getDeviceCaps(d) {
  if (!d.product_type_id) return []
  const pt = (cachedProductTypes.value || []).find(p => p.id === d.product_type_id)
  return (pt && Array.isArray(pt.capabilities)) ? pt.capabilities : []
}

function countByType(t) {
  return allDevices.value.filter(d => d.type === t).length
}

const historyPendingCount = computed(() =>
  allDevices.value.filter(d => d.status === 'pending').length
)

const filteredDevices = computed(() => {
  let list = allDevices.value
  if (filters.type) list = list.filter(d => d.type === filters.type)
  if (filters.brand) list = list.filter(d => d.product_brand === filters.brand)
  if (filters.source) list = list.filter(d => d.source === filters.source)
  if (filters.status) list = list.filter(d => d.status === filters.status)
  if (filters.capabilities.length) {
    list = list.filter(d => {
      const caps = getDeviceCaps(d)
      return filters.capabilities.every(c => caps.includes(c))
    })
  }
  const kw = filters.search.trim().toLowerCase()
  if (kw) {
    list = list.filter(d =>
      (d.name || '').toLowerCase().includes(kw) ||
      (d.device_ip || '').toLowerCase().includes(kw) ||
      (d.product_model || '').toLowerCase().includes(kw)
    )
  }
  return list
})

const pagedDevices = computed(() => {
  const start = (page.value - 1) * pageSize.value
  return filteredDevices.value.slice(start, start + pageSize.value)
})

watch(filteredDevices, () => {
  const maxPage = Math.max(1, Math.ceil(filteredDevices.value.length / pageSize.value))
  if (page.value > maxPage) page.value = 1
})

const allDevicesSelected = computed({
  get() {
    const ids = pagedDevices.value.map(d => d.id)
    return ids.length > 0 && ids.every(id => selectedDeviceIds.value.includes(id))
  },
  set(_) {},
})

function toggleSelectAllDevices(e) {
  const ids = pagedDevices.value.map(d => d.id)
  if (e.target.checked) {
    selectedDeviceIds.value = [...new Set([...selectedDeviceIds.value, ...ids])]
  } else {
    selectedDeviceIds.value = selectedDeviceIds.value.filter(id => !ids.includes(id))
  }
}

async function loadDevices() {
  loading.value = true
  try {
    const params = new URLSearchParams()
    if (projectStore.currentProjectId) params.append('project_id', projectStore.currentProjectId)
    if (filters.system_id) params.append('system_id', filters.system_id)
    const qs = params.toString()
    allDevices.value = await api.get('/api/devices' + (qs ? '?' + qs : ''))
    selectedDeviceIds.value = []
  } finally { loading.value = false }
}

watch(() => projectStore.currentProjectId, () => {
  filters.system_id = ''
  loadDevices()
})

async function loadAreas() {
  const qs = projectStore.currentProjectId ? '?project_id=' + projectStore.currentProjectId : ''
  cachedAreas.value = await api.get('/api/areas' + qs)
}
async function loadProductTypes() {
  cachedProductTypes.value = await api.get('/api/product-types')
}
async function loadFloors() {
  try {
    const areas = await api.get('/api/areas')
    cachedFloors.value = (areas || []).flatMap(a => (a.floors || []))
  } catch { cachedFloors.value = [] }
}

// === 抽屉: 新增/编辑 ===
const dialogVisible = ref(false)
const editingDevice = ref(null)
const dialogPrefill = ref(null)
const cameFromStranger = ref(false)   // 跟踪是否从陌生访问转正过来的

function openDeviceDialog(device = null, prefill = null) {
  editingDevice.value = device
  dialogPrefill.value = prefill
  dialogVisible.value = true
}

async function onDeviceSaved() {
  // 在第一个 await 前 capture — watch(dialogVisible) 会在 loadDevices() 期间清掉 pendingPromoteRecord
  const promoteRec = pendingPromoteRecord.value
  await loadDevices()
  if (promoteRec) {
    try {
      await api.patch(`/api/edge-rejected-attempts/${promoteRec.id}/status`,
                      { status: 'promoted' })
      const rec = rejected.value.find(x => x.id === promoteRec.id)
      if (rec) rec.status = 'promoted'
    } catch (e) { console.error('mark promoted failed', e) }
  }
}

// 抽屉关闭后, 如果是从陌生访问来的, 切回 stranger tab (无论保存与否)
watch(dialogVisible, (v) => {
  if (!v && cameFromStranger.value) {
    // Sprint H.7: 转正抽屉不切 tab, 这里只清 flag (无论保存与否)
    cameFromStranger.value = false
    pendingPromoteRecord.value = null
  }
})

// === 详情抽屉 ===
const detailDrawerVisible = ref(false)
const detailDevice = ref(null)
function openDetail(d) { detailDevice.value = d; detailDrawerVisible.value = true }

// === 位置 dialog (查看模式) ===
const locationDialogVisible = ref(false)
const locationDialogDevice = ref(null)
function openLocationDialog(d) {
  locationDialogDevice.value = d
  locationDialogVisible.value = true
}

// === 删除确认 (单条 + 批量) ===
const deleteConfirmVisible = ref(false)
const deletingDevice = ref(null)
const deletingBatch = ref(false)
const deleteConfirmTitle = computed(() => deletingBatch.value ? '批量删除' : '确认删除')
const deleteConfirmMessage = computed(() => {
  if (deletingBatch.value) return `确定要删除选中的 ${selectedDeviceIds.value.length} 台设备吗？(不可恢复)`
  return deletingDevice.value ? `确定要删除设备「${deletingDevice.value.name}」吗？` : ''
})

function confirmDelete(d) {
  deletingDevice.value = d
  deletingBatch.value = false
  deleteConfirmVisible.value = true
}
function confirmBatchDelete() {
  if (!selectedDeviceIds.value.length) return
  deletingBatch.value = true
  deletingDevice.value = null
  deleteConfirmVisible.value = true
}
async function doDelete() {
  if (deletingBatch.value) {
    for (const id of selectedDeviceIds.value) {
      try { await api.delete(`/api/devices/${id}`) }
      catch (e) { console.error(`delete ${id} failed`, e) }
    }
    selectedDeviceIds.value = []
  } else if (deletingDevice.value) {
    try { await api.delete(`/api/devices/${deletingDevice.value.id}`) }
    catch (e) { console.error(e) }
  }
  deletingDevice.value = null
  deletingBatch.value = false
  await loadDevices()
}

// === 陌生访问 ===
const rejected = ref([])
const rejectedLoading = ref(false)
const rejectedPage = ref(1)
const rejectedPageSize = ref(15)
const strangerFilters = reactive({
  search:      '',
  statusGroup: '',   // '' | 'unread' | 'promoted' | 'dismissed'
})
const selectedRejectedIds = ref([])

function isUnread(r) {
  return r && r.status === 'pending' && !r.viewed_at
}

// IPs that are already in the device whitelist
const whitelistIPs = computed(() => new Set(allDevices.value.map(d => d.device_ip)))

const filteredRejected = computed(() => {
  let list = rejected.value
  // 已转正且白名单中已有对应设备 → 隐藏; 设备删除后 allDevices 更新则自动重现
  list = list.filter(r => !(r.status === 'promoted' && whitelistIPs.value.has(r.ip)))
  if (strangerFilters.statusGroup === 'unread') list = list.filter(isUnread)
  // 'promoted' / 'dismissed' 已经在后端过滤 (loadRejected 时按 status 拉)
  const kw = strangerFilters.search.trim().toLowerCase()
  if (kw) {
    list = list.filter(r =>
      (r.ip || '').toLowerCase().includes(kw) ||
      sourceLabel(r).toLowerCase().includes(kw)
    )
  }
  return list
})

const pagedRejected = computed(() => {
  const start = (rejectedPage.value - 1) * rejectedPageSize.value
  return filteredRejected.value.slice(start, start + rejectedPageSize.value)
})

const allRejectedSelected = computed({
  get() {
    const pendings = pagedRejected.value.filter(r => r.status === 'pending').map(r => r.id)
    return pendings.length > 0 && pendings.every(id => selectedRejectedIds.value.includes(id))
  },
  set(_) {},
})

function toggleSelectAllRejected(e) {
  const ids = pagedRejected.value.filter(r => r.status === 'pending').map(r => r.id)
  if (e.target.checked) {
    selectedRejectedIds.value = [...new Set([...selectedRejectedIds.value, ...ids])]
  } else {
    selectedRejectedIds.value = selectedRejectedIds.value.filter(id => !ids.includes(id))
  }
}

const strangerUnreadCount = computed(() =>
  rejected.value.filter(isUnread).length
)

function sourceLabel(r) {
  // Sprint H.7: 用后端真值 (网关写入时填的 gateway_name + driver_name)
  const gw = r.gateway_name || 'edge-gateway'
  const dr = r.driver_name || DEVICE_TYPE_CN[r.device_type] || r.device_type
  return `${gw} · ${dr}`
}

function rejectedStatusLabel(r) {
  if (r.status === 'promoted') return '已转正'
  if (r.status === 'dismissed') return '已忽略'
  return r.viewed_at ? '已读·待处理' : '未读'
}

async function loadRejected() {
  rejectedLoading.value = true
  selectedRejectedIds.value = []
  try {
    let serverStatus = 'all'  // 默认拉全部, 前端过滤
    if (strangerFilters.statusGroup === 'promoted') serverStatus = 'promoted'
    else if (strangerFilters.statusGroup === 'dismissed') serverStatus = 'dismissed'
    else if (strangerFilters.statusGroup === 'unread') serverStatus = 'pending'  // 拉 pending 后前端过 unread
    rejected.value = await api.get(`/api/edge-rejected-attempts?status=${serverStatus}`)
  } catch (e) {
    console.error(e); rejected.value = []
  } finally { rejectedLoading.value = false }
}

watch(() => strangerFilters.statusGroup, loadRejected)

// === 转正事件流 ===
const pendingPromoteRecord = ref(null)

function promoteRejected(r) {
  pendingPromoteRecord.value = r
  cameFromStranger.value = true
  const typeMap = {
    channel_machine: '信道机', near_end_machine: '近端机',
    far_end_machine: '远端机', walkie_talkie: '对讲机',
    bluetooth_tag: '蓝牙标签', rf_antenna: 'RF天线', location_antenna: '定位天线',
  }
  const cnType = typeMap[r.device_type] || '信道机'
  // Sprint H.7: prefill 带 source='promoted' (区分于 manual_managed)
  openDeviceDialog(null, { device_ip: r.ip, type: cnType, source: 'promoted' })
}

async function dismissRejected(r) {
  try {
    await api.patch(`/api/edge-rejected-attempts/${r.id}/status`, { status: 'dismissed' })
    r.status = 'dismissed'
    selectedRejectedIds.value = selectedRejectedIds.value.filter(id => id !== r.id)
  } catch (e) { console.error('dismiss failed', e) }
}

async function batchDismiss() {
  if (!selectedRejectedIds.value.length) return
  if (!confirm(`确定批量忽略 ${selectedRejectedIds.value.length} 条记录吗？`)) return
  for (const id of selectedRejectedIds.value) {
    try {
      await api.patch(`/api/edge-rejected-attempts/${id}/status`, { status: 'dismissed' })
      const r = rejected.value.find(x => x.id === id)
      if (r) r.status = 'dismissed'
    } catch (e) { console.error('batch dismiss failed', id, e) }
  }
  selectedRejectedIds.value = []
}

async function batchMarkViewed() {
  if (!selectedRejectedIds.value.length) return
  try {
    await api.post('/api/edge-rejected-attempts/batch-viewed', { ids: selectedRejectedIds.value })
    const now = new Date().toISOString()
    selectedRejectedIds.value.forEach(id => {
      const r = rejected.value.find(x => x.id === id)
      if (r && !r.viewed_at) r.viewed_at = now
    })
    selectedRejectedIds.value = []
  } catch (e) { console.error('batch viewed failed', e) }
}

// === 详情抽屉 (打开时自动 mark viewed) ===
const rejectedDetailVisible = ref(false)
const rejectedDetailRecord = ref(null)
async function openRejectedDetail(r) {
  rejectedDetailRecord.value = r
  rejectedDetailVisible.value = true
  if (isUnread(r)) {
    try {
      await api.patch(`/api/edge-rejected-attempts/${r.id}/viewed`)
      r.viewed_at = new Date().toISOString()
    } catch (e) { console.error('mark viewed failed', e) }
  }
}

function formatTime(iso) {
  if (!iso) return '—'
  const d = new Date(iso)
  if (isNaN(d.getTime())) return '—'
  const pad = n => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth()+1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`
}

// ===================================================================
// DEVICE LOCATION MODAL — AMap + Indoor Floor Plan Positioning
// ===================================================================

const locationModalVisible = ref(false)
const locationMapEl = ref(null)
const locFogEl = ref(null)
const locFloorPlanEl = ref(null)
const locBoundaryEl = ref(null)
const locMarkerLayerEl = ref(null)

const locDevice = ref(null)
const locIndoorMode = ref(false)
const locActiveArea = ref(null)
const locActiveFloor = ref(null)
let locIndoorClickExit = false

// Placement state
const placementPos = ref(null)      // { lng, lat } for outdoor
const placementIndoor = ref(null)   // { areaId, floorId, x, y } for indoor
let placementMarker = null           // AMap.Marker for outdoor
let indoorPlacementEl = null         // DOM element for indoor marker
let locMap = null

const locCoordsText = computed(() => {
  if (placementIndoor.value) {
    const area = cachedAreas.value.find(a => a.id === placementIndoor.value.areaId)
    const floor = area?.floors?.find(f => f.id === placementIndoor.value.floorId)
    return `${area?.name || ''} \u00b7 ${floor?.name || ''} (${placementIndoor.value.x.toFixed(1)}%, ${placementIndoor.value.y.toFixed(1)}%)`
  } else if (placementPos.value) {
    return `${placementPos.value.lng.toFixed(6)}, ${placementPos.value.lat.toFixed(6)}`
  }
  return ''
})

function escHtml(s) {
  if (!s) return ''
  return s.replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;')
}

function openLocationModal(deviceId) {
  const device = allDevices.value.find(d => d.id === deviceId)
  if (!device) return
  locDevice.value = device

  // Reset state
  locIndoorMode.value = false
  locActiveArea.value = null
  locActiveFloor.value = null
  placementPos.value = null
  placementIndoor.value = null

  locationModalVisible.value = true

  // Init map after DOM is visible
  nextTick(() => {
    setTimeout(() => initLocationMap(), 50)
  })
}

function closeLocationModal() {
  locationModalVisible.value = false
  // Cleanup
  if (placementMarker) { placementMarker.setMap(null); placementMarker = null }
  if (indoorPlacementEl) { indoorPlacementEl.remove(); indoorPlacementEl = null }
  if (locFloorPlanEl.value) {
    locFloorPlanEl.value.classList.remove('visible')
    locFloorPlanEl.value.style.clipPath = ''
  }
  if (locBoundaryEl.value) {
    locBoundaryEl.value.classList.remove('visible', 'has-polygon')
    locBoundaryEl.value.innerHTML = ''
  }
  if (locFogEl.value) locFogEl.value.classList.remove('visible')
  if (locMarkerLayerEl.value) locMarkerLayerEl.value.innerHTML = ''
  if (locMap) { locMap.destroy(); locMap = null }
}

function initLocationMap() {
  const device = locDevice.value
  let center = [121.3775, 31.2785]
  let zoom = 15

  if (device.pos) {
    center = device.pos
    zoom = device.area_id ? 18 : 16
  } else if (cachedAreas.value.length > 0 && cachedAreas.value[0].center) {
    center = cachedAreas.value[0].center
  }

  locMap = new AMap.Map(locationMapEl.value, {
    center, zoom,
    viewMode: '2D',
    resizeEnable: true,
    zooms: [3, 26],
  })

  // Show boundary polygons for all areas
  cachedAreas.value.forEach(area => {
    if (area.boundaryPolygon && area.boundaryPolygon.length >= 3) {
      new AMap.Polygon({
        path: area.boundaryPolygon.map(p => new AMap.LngLat(p[0], p[1])),
        fillColor: '#508CFF', fillOpacity: 0.08,
        strokeColor: '#508CFF', strokeWeight: 2, strokeOpacity: 0.5,
        map: locMap, zIndex: 30, bubble: true,
      })
      new AMap.Text({
        text: area.name,
        position: new AMap.LngLat(area.center[0], area.center[1]),
        style: {
          'font-size': '12px', 'font-weight': '500', color: '#508CFF',
          background: 'rgba(255,255,255,0.85)', padding: '2px 8px',
          'border-radius': '4px', border: 'none',
          'box-shadow': '0 1px 3px rgba(0,0,0,0.1)',
        },
        map: locMap, zIndex: 31,
      })
    }
  })

  // If device has existing outdoor position (but no indoor), show outdoor marker
  if (device.pos && !device.area_id) {
    placementPos.value = { lng: device.pos[0], lat: device.pos[1] }
    addOutdoorMarker(device.pos[0], device.pos[1])
  }

  // Map click -> placement (outdoor or indoor)
  locMap.on('click', (e) => {
    if (locIndoorMode.value) {
      if (handleIndoorMapClick(e)) return
      // Click was outside indoor area -> exit indoor, place outdoor marker
      locIndoorClickExit = true
      exitLocIndoor()
      setTimeout(() => { locIndoorClickExit = false }, 500)
    }
    clearPlacement()
    placementPos.value = { lng: e.lnglat.getLng(), lat: e.lnglat.getLat() }
    placementIndoor.value = null
    addOutdoorMarker(placementPos.value.lng, placementPos.value.lat)
  })

  // Auto indoor detection on zoom
  locMap.on('zoomchange', checkLocIndoor)
  locMap.on('mapmove', () => {
    syncLocOverlays()
    checkLocIndoor()
  })
  locMap.on('zoomchange', syncLocOverlays)

  // If device already has indoor position, enter indoor
  if (device.area_id && device.indoorPos) {
    const area = cachedAreas.value.find(a => a.id === device.area_id)
    if (area) {
      setTimeout(() => {
        enterLocIndoor(area, device.floor_id)
        placementIndoor.value = {
          areaId: device.area_id,
          floorId: device.floor_id,
          x: device.indoorPos[0],
          y: device.indoorPos[1],
        }
        showIndoorPlacementMarker()
      }, 300)
    }
  }
}

// Outdoor marker
function addOutdoorMarker(lng, lat) {
  if (placementMarker) placementMarker.setMap(null)
  placementMarker = new AMap.Marker({
    position: new AMap.LngLat(lng, lat),
    map: locMap,
    anchor: 'bottom-center',
    content: `<div style="filter:drop-shadow(0 2px 4px rgba(0,0,0,0.25))">
      <svg width="36" height="48" viewBox="0 0 36 48">
        <path d="M18 0C8.06 0 0 8.06 0 18c0 13.5 18 30 18 30s18-16.5 18-30C36 8.06 27.94 0 18 0z" fill="#3b82f6"/>
        <circle cx="18" cy="18" r="8" fill="#fff"/>
      </svg>
    </div>`,
  })
}

// Indoor logic
function checkLocIndoor() {
  if (!locMap || locIndoorClickExit) return
  const zoom = locMap.getZoom()
  const center = locMap.getCenter()

  if (zoom >= 17) {
    const area = cachedAreas.value.find(a => {
      if (!a.bounds) return false
      const { sw, ne } = a.bounds
      return center.getLng() >= sw[0] && center.getLng() <= ne[0] &&
             center.getLat() >= sw[1] && center.getLat() <= ne[1]
    })
    if (area && (!locIndoorMode.value || locActiveArea.value?.id !== area.id)) {
      enterLocIndoor(area)
    }
  } else if (locIndoorMode.value) {
    exitLocIndoor()
  }
}

function enterLocIndoor(area, targetFloorId) {
  locIndoorMode.value = true
  locActiveArea.value = area

  const floors = area.floors || []
  if (floors.length === 0) return

  let floor
  if (targetFloorId) {
    floor = floors.find(f => f.id === targetFloorId) || floors[0]
  } else {
    floor = floors[0]
  }
  locActiveFloor.value = floor

  // Show fog
  locFogEl.value.classList.add('visible')

  // Load floor plan image
  if (floor.hasFloorPlan) {
    locFloorPlanEl.value.style.backgroundImage = `url("/api/floors/${floor.id}/image")`

    const poly = floor.rulerData?.cropPolygon
    const iw = floor.rulerData?._imgW
    const ih = floor.rulerData?._imgH
    if (poly && poly.length >= 3 && iw && ih) {
      const clipPts = poly.map(p => `${(p.x / iw * 100).toFixed(2)}% ${(p.y / ih * 100).toFixed(2)}%`).join(', ')
      locFloorPlanEl.value.style.clipPath = `polygon(${clipPts})`
      locFloorPlanEl.value.classList.add('has-polygon')
      locBoundaryEl.value.classList.add('has-polygon')
      const pts = poly.map(p => `${p.x},${p.y}`).join(' ')
      locBoundaryEl.value.innerHTML = `<svg viewBox="0 0 ${iw} ${ih}" preserveAspectRatio="none"><polygon points="${pts}" fill="none" stroke="rgba(80,140,255,0.6)" stroke-width="${Math.max(iw, ih) * 0.006}" stroke-linejoin="round"/></svg>`
    } else {
      locFloorPlanEl.value.style.clipPath = ''
      locFloorPlanEl.value.classList.remove('has-polygon')
      locBoundaryEl.value.classList.remove('has-polygon')
      locBoundaryEl.value.innerHTML = ''
    }
  } else {
    locFloorPlanEl.value.style.backgroundImage = ''
    locFloorPlanEl.value.style.clipPath = ''
    locBoundaryEl.value.classList.remove('has-polygon')
    locBoundaryEl.value.innerHTML = ''
  }

  positionLocFloorPlan()
  locFloorPlanEl.value.classList.add('visible')
  locBoundaryEl.value.classList.add('visible')

  // Crosshair cursor on map when in indoor mode
  locationMapEl.value.style.cursor = 'crosshair'

  // Show existing indoor marker if matches this area
  if (placementIndoor.value && placementIndoor.value.areaId === area.id && placementIndoor.value.floorId === floor.id) {
    showIndoorPlacementMarker()
  }
}

function exitLocIndoor() {
  locIndoorMode.value = false
  locActiveArea.value = null
  locActiveFloor.value = null

  locFogEl.value.classList.remove('visible')
  locFloorPlanEl.value.classList.remove('visible')
  locFloorPlanEl.value.style.clipPath = ''
  locBoundaryEl.value.classList.remove('visible', 'has-polygon')
  locationMapEl.value.style.cursor = ''
  locBoundaryEl.value.innerHTML = ''
  locMarkerLayerEl.value.innerHTML = ''

  if (indoorPlacementEl) { indoorPlacementEl.remove(); indoorPlacementEl = null }
}

function onLocFloorChange(floorId) {
  if (!locActiveArea.value) return
  if (indoorPlacementEl) { indoorPlacementEl.remove(); indoorPlacementEl = null }

  const floor = locActiveArea.value.floors.find(f => f.id === floorId)
  if (!floor) return
  locActiveFloor.value = floor

  // Update floor plan
  if (floor.hasFloorPlan) {
    locFloorPlanEl.value.style.backgroundImage = `url("/api/floors/${floor.id}/image")`
    const poly = floor.rulerData?.cropPolygon
    const iw = floor.rulerData?._imgW
    const ih = floor.rulerData?._imgH
    if (poly && poly.length >= 3 && iw && ih) {
      const clipPts = poly.map(p => `${(p.x / iw * 100).toFixed(2)}% ${(p.y / ih * 100).toFixed(2)}%`).join(', ')
      locFloorPlanEl.value.style.clipPath = `polygon(${clipPts})`
      locFloorPlanEl.value.classList.add('has-polygon')
      locBoundaryEl.value.classList.add('has-polygon')
      const pts = poly.map(p => `${p.x},${p.y}`).join(' ')
      locBoundaryEl.value.innerHTML = `<svg viewBox="0 0 ${iw} ${ih}" preserveAspectRatio="none"><polygon points="${pts}" fill="none" stroke="rgba(80,140,255,0.6)" stroke-width="${Math.max(iw, ih) * 0.006}" stroke-linejoin="round"/></svg>`
    } else {
      locFloorPlanEl.value.style.clipPath = ''
      locFloorPlanEl.value.classList.remove('has-polygon')
      locBoundaryEl.value.classList.remove('has-polygon')
      locBoundaryEl.value.innerHTML = ''
    }
  } else {
    locFloorPlanEl.value.style.backgroundImage = ''
    locFloorPlanEl.value.style.clipPath = ''
    locBoundaryEl.value.classList.remove('has-polygon')
    locBoundaryEl.value.innerHTML = ''
  }

  positionLocFloorPlan()

  // Show existing placement if on this floor
  if (placementIndoor.value && placementIndoor.value.areaId === locActiveArea.value.id && placementIndoor.value.floorId === floorId) {
    showIndoorPlacementMarker()
  }
}

// Floor plan positioning
function positionLocFloorPlan() {
  if (!locActiveArea.value || !locMap) return
  const { sw, ne } = locActiveArea.value.bounds
  const swPx = locMap.lngLatToContainer(new AMap.LngLat(sw[0], sw[1]))
  const nePx = locMap.lngLatToContainer(new AMap.LngLat(ne[0], ne[1]))
  const left = Math.min(swPx.x, nePx.x) + 'px'
  const top = Math.min(swPx.y, nePx.y) + 'px'
  const w = Math.abs(nePx.x - swPx.x) + 'px'
  const h = Math.abs(nePx.y - swPx.y) + 'px'
  const rotate = locActiveArea.value.layerTransform?.rotate || 0
  const tf = rotate ? `rotate(${rotate}deg)` : ''

  ;[locFloorPlanEl.value, locBoundaryEl.value, locMarkerLayerEl.value].forEach(el => {
    if (!el) return
    el.style.left = left; el.style.top = top
    el.style.width = w; el.style.height = h
    el.style.transform = tf; el.style.transformOrigin = 'center center'
  })
}

function syncLocOverlays() {
  if (locIndoorMode.value) positionLocFloorPlan()
}

// Map click -> indoor placement
function handleIndoorMapClick(e) {
  if (!locActiveArea.value || !locActiveFloor.value) return false

  const { sw, ne } = locActiveArea.value.bounds

  const clickPx = locMap.lngLatToContainer(e.lnglat)
  const swPx = locMap.lngLatToContainer(new AMap.LngLat(sw[0], sw[1]))
  const nePx = locMap.lngLatToContainer(new AMap.LngLat(ne[0], ne[1]))

  const divLeft = Math.min(swPx.x, nePx.x)
  const divTop = Math.min(swPx.y, nePx.y)
  const divW = Math.abs(nePx.x - swPx.x)
  const divH = Math.abs(nePx.y - swPx.y)

  const rotate = locActiveArea.value.layerTransform?.rotate || 0
  const divCenterX = divLeft + divW / 2
  const divCenterY = divTop + divH / 2
  let clickX, clickY

  if (rotate) {
    const rotRad = -rotate * Math.PI / 180
    const dx = clickPx.x - divCenterX
    const dy = clickPx.y - divCenterY
    const localDx = dx * Math.cos(rotRad) - dy * Math.sin(rotRad)
    const localDy = dx * Math.sin(rotRad) + dy * Math.cos(rotRad)
    clickX = (localDx / divW + 0.5) * 100
    clickY = (localDy / divH + 0.5) * 100
  } else {
    clickX = (clickPx.x - divLeft) / divW * 100
    clickY = (clickPx.y - divTop) / divH * 100
  }

  if (clickX < 0 || clickX > 100 || clickY < 0 || clickY > 100) return false

  // Clear outdoor placement
  if (placementMarker) { placementMarker.setMap(null); placementMarker = null }
  placementPos.value = null

  // 契约 v1: 存米点 (米 = floor div % × image_dim / scale)
  const fl = locActiveFloor.value
  if (!fl?.scale || !fl.image_width || !fl.image_height) {
    alert('该楼层未标定比例尺 (scale), 无法定位设备. 请先在地图区域→楼层向导中标定.')
    return false
  }
  const storeX = (clickX / 100) * fl.image_width / fl.scale
  const storeY = (clickY / 100) * fl.image_height / fl.scale

  placementIndoor.value = {
    areaId: locActiveArea.value.id,
    floorId: locActiveFloor.value.id,
    x: Math.round(storeX * 1000) / 1000,  // 米, 毫米精度
    y: Math.round(storeY * 1000) / 1000,
    _divX: clickX,
    _divY: clickY,
  }

  showIndoorPlacementMarker()
  placementPos.value = { lng: e.lnglat.getLng(), lat: e.lnglat.getLat() }
  return true
}

function showIndoorPlacementMarker() {
  if (!placementIndoor.value || !locActiveFloor.value) return

  if (indoorPlacementEl) { indoorPlacementEl.remove(); indoorPlacementEl = null }

  let leftPct, topPct
  if (placementIndoor.value._divX != null) {
    leftPct = placementIndoor.value._divX
    topPct = placementIndoor.value._divY
  } else {
    // 米点 → floor div % (= 图纸 %, 因为 div=floor 投影范围)
    const pct = metersPointToImgPct(
      [placementIndoor.value.x, placementIndoor.value.y],
      locActiveFloor.value
    )
    if (pct) { leftPct = pct.left; topPct = pct.top }
    else { leftPct = 0; topPct = 0 }
  }

  const el = document.createElement('div')
  el.className = 'indoor-placement-marker'
  el.style.left = leftPct + '%'
  el.style.top = topPct + '%'
  el.innerHTML = `<div class="pin-circle"><svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round"><path d="M21 10c0 7-9 13-9 13s-9-6-9-13a9 9 0 0 1 18 0z"/><circle cx="12" cy="10" r="3"/></svg></div><div class="pin-label">${escHtml(locDevice.value?.name)}</div>`
  locMarkerLayerEl.value.appendChild(el)
  indoorPlacementEl = el
}

function clearPlacement() {
  if (placementMarker) { placementMarker.setMap(null); placementMarker = null }
  if (indoorPlacementEl) { indoorPlacementEl.remove(); indoorPlacementEl = null }
  placementPos.value = null
  placementIndoor.value = null
}

// Point in polygon (ray casting)
function pointInPolygon(lng, lat, polygon) {
  let inside = false
  for (let i = 0, j = polygon.length - 1; i < polygon.length; j = i++) {
    const xi = polygon[i][0], yi = polygon[i][1]
    const xj = polygon[j][0], yj = polygon[j][1]
    if ((yi > lat) !== (yj > lat) && lng < (xj - xi) * (lat - yi) / (yj - yi) + xi) {
      inside = !inside
    }
  }
  return inside
}

// Reverse geocode
function reverseGeocode(lng, lat) {
  return new Promise(resolve => {
    const geocoder = new AMap.Geocoder()
    geocoder.getAddress(new AMap.LngLat(lng, lat), (status, result) => {
      if (status === 'complete' && result.regeocode) {
        const addr = result.regeocode.formattedAddress || ''
        const poi = result.regeocode.pois?.[0]?.name
        const road = result.regeocode.addressComponent?.street
        const streetNum = result.regeocode.addressComponent?.streetNumber
        resolve(poi || (road ? road + (streetNum || '') : '') || addr || `${lng.toFixed(4)}, ${lat.toFixed(4)}`)
      } else {
        resolve(`${lng.toFixed(4)}, ${lat.toFixed(4)}`)
      }
    })
  })
}

async function confirmLocationSave() {
  if (!locDevice.value) return

  const payload = {}

  if (placementIndoor.value) {
    const area = cachedAreas.value.find(a => a.id === placementIndoor.value.areaId)
    const floor = area?.floors?.find(f => f.id === placementIndoor.value.floorId)
    payload.area_id = placementIndoor.value.areaId
    payload.floor_id = placementIndoor.value.floorId
    payload.indoorPos = [placementIndoor.value.x, placementIndoor.value.y]
    payload.location_desc = `${area?.name || ''} \u00b7 ${floor?.name || ''}`
    if (placementPos.value) {
      payload.pos = [placementPos.value.lng, placementPos.value.lat]
    }
  } else if (placementPos.value) {
    payload.pos = [placementPos.value.lng, placementPos.value.lat]
    payload.area_id = null
    payload.floor_id = null
    payload.indoorPos = null

    // Check if position falls within a boundary polygon area
    const boundaryArea = cachedAreas.value.find(a => {
      if (!a.boundaryPolygon || a.boundaryPolygon.length < 3) return false
      return pointInPolygon(placementPos.value.lng, placementPos.value.lat, a.boundaryPolygon)
    })
    if (boundaryArea) {
      payload.location_desc = boundaryArea.name
    } else {
      payload.location_desc = await reverseGeocode(placementPos.value.lng, placementPos.value.lat)
    }
  }

  try {
    await api.put(`/api/devices/${locDevice.value.id}`, payload)
    closeLocationModal()
    loadDevices()
  } catch (e) {
    // Error handling — could show toast or formError
    console.error('保存位置失败', e)
  }
}
// === 白名单 导入/导出/模板下载 + 操作记录 ===
const importResultVisible = ref(false)
const importResult = ref(null)
const opLogVisible = ref(false)
const opLogList = ref([])
const opLogLoading = ref(false)

async function openOpLog() {
  opLogVisible.value = true
  opLogLoading.value = true
  try {
    const pid = projectStore.currentProjectId
    const qs = pid ? `?project_id=${pid}&limit=200` : '?limit=200'
    opLogList.value = await api.get('/api/device-op-logs' + qs)
  } catch (e) {
    opLogList.value = []
  } finally { opLogLoading.value = false }
}

function fmtTs(s) {
  if (!s) return ''
  return new Date(s).toLocaleString('zh-CN', { hour12: false })
}

function actionLabel(a) {
  return ({
    create: '新增', update: '编辑', delete: '删除', restore: '恢复',
    'import': '导入', import_skip: '导入跳过',
  })[a] || a
}

function resultLabel(r) {
  return ({ success: '成功', conflict: '冲突', failed: '失败' })[r] || r
}

const exporting = ref(false)
const importing = ref(false)
const importFileInput = ref(null)

async function exportDevices() {
  if (exporting.value) return
  exporting.value = true
  try {
    const params = new URLSearchParams()
    if (projectStore.currentProjectId) params.append('project_id', projectStore.currentProjectId)
    if (filters.type) params.append('type', filters.type)
    if (filters.status) params.append('status', filters.status)
    await download('/api/devices/export' + (params.toString() ? '?' + params : ''))
  } catch (e) {
    alert(e.message || '导出失败')
  } finally { exporting.value = false }
}

async function downloadImportTemplate() {
  try {
    await download('/api/devices/import-template')
  } catch (e) {
    alert(e.message || '模板下载失败')
  }
}

function triggerImport() {
  if (importing.value) return
  if (!projectStore.currentProjectId) {
    alert('请先选择项目再导入')
    return
  }
  importFileInput.value && importFileInput.value.click()
}

async function onImportFileSelected(e) {
  const file = e.target.files && e.target.files[0]
  e.target.value = ''  // 允许重复导入同一文件
  if (!file) return
  importing.value = true
  try {
    const fd = new FormData()
    fd.append('file', file)
    const url = '/api/devices/import?project_id=' + projectStore.currentProjectId
    const result = await api.upload(url, fd)
    showImportResult(result)
    await loadDevices()
  } catch (err) {
    alert('导入失败: ' + (err.message || ''))
  } finally { importing.value = false }
}

function showImportResult(r) {
  importResult.value = r
  importResultVisible.value = true
}

onMounted(async () => {
  try { capDict.value = await api.get('/api/capabilities') } catch { capDict.value = [] }
  loadFloors()
  await Promise.all([loadDevices(), loadAreas(), loadProductTypes()])

  if (route.query.tab === 'stranger') {
    activeTab.value = 'stranger'
    loadRejected()
  } else if (route.query.new === '1') {
    const ip = route.query.device_ip || ''
    const type = route.query.device_type || ''
    const typeMap = {
      channel_machine: '信道机', near_end_machine: '近端机',
      far_end_machine: '远端机', walkie_talkie: '对讲机',
      bluetooth_tag: '蓝牙标签', rf_antenna: 'RF天线', location_antenna: '定位天线',
    }
    openDeviceDialog(null, { device_ip: ip, type: typeMap[type] || '信道机' })
  }
})
</script>

<style scoped>
/* === Tab 头 === */
.tabs-bar {
  display: flex; gap: 4px; align-items: center;
  border-bottom: 1px solid var(--border-light);
  margin: 0 0 12px;
}
.tab-btn {
  display: inline-flex; align-items: center; gap: 6px;
  padding: 10px 16px; border: none; background: transparent;
  font-size: 13px; color: var(--text-3); cursor: pointer;
  border-bottom: 2px solid transparent; margin-bottom: -1px;
  transition: color var(--duration) var(--ease);
  font-family: var(--font-cn);
}
.tab-btn:hover { color: var(--text-2); }
.tab-btn.active {
  color: var(--text); font-weight: 600;
  border-bottom-color: var(--accent);
}
.tab-num {
  display: inline-flex; align-items: center; justify-content: center;
  min-width: 18px; height: 18px; padding: 0 6px;
  border-radius: 9px; background: var(--surface);
  font-size: 11px; font-family: var(--font-num);
  color: var(--text-3);
}
.tab-num-danger { background: #fbbf24 !important; color: #fff !important; }

/* === 历史 pending 黄条 === */
.pending-banner {
  display: flex; align-items: center; gap: 8px;
  padding: 8px 14px; margin: 0 0 12px;
  background: #fffbeb; border: 1px solid #fde68a;
  border-radius: var(--radius-sm);
  color: #92400e; font-size: 13px;
}
.pending-banner b { font-weight: 700; }
.pending-banner .banner-action {
  display: inline-flex; align-items: center; gap: 2px;
  margin-left: auto;
  background: #fbbf24; color: #fff;
  border: none; padding: 5px 12px;
  border-radius: var(--radius-sm); font-size: 12px;
  font-weight: 600; cursor: pointer;
  font-family: var(--font-cn);
}
.pending-banner .banner-action:hover { background: #d97706; }

/* === 工具条 === */
.toolbar {
  display: flex; align-items: flex-start; justify-content: space-between;
  gap: 12px; flex-wrap: nowrap;
  margin-bottom: 8px;
}
.filters {
  flex: 1 1 auto;
  min-width: 0;
  display: flex; align-items: center; gap: 8px; flex-wrap: wrap;
}
.toolbar-right { display: flex; gap: 8px; flex-shrink: 0; }
.cap-wrap {
  flex: 0 0 300px;
  width: 300px;
  display: inline-flex;
}
.cap-wrap > * { width: 100%; }
/* 强制 NfMultiSelect trigger 高度 32px (覆盖默认 min-height 42px) */
.cap-wrap :deep(.nf-multi-trigger) {
  min-height: 32px !important;
  height: 32px;
  padding: 0 12px;
  font-size: 13px;
}
.cap-wrap :deep(.nf-multi-value) { gap: 3px; }
.cap-wrap :deep(.nf-multi-chip) {
  font-size: 11.5px;
  padding: 1px 6px;
}
.toolbar-actions {
  display: inline-flex;
  gap: 8px;
  margin-left: auto;
  flex-shrink: 0;
}
.ml-auto { margin-left: auto; }
.ctrl-wrap { position: relative; display: inline-flex; align-items: center; }
.ctrl-icon {
  position: absolute; left: 10px;
  color: var(--text-3); pointer-events: none;
}
.ctrl {
  display: inline-flex; align-items: center; gap: 6px;
  height: 32px; padding: 0 12px;
  border-radius: var(--radius-sm);
  border: 1px solid var(--border);
  background: var(--white); color: var(--text);
  font-size: 13px; font-family: var(--font-cn);
  cursor: pointer; outline: none;
  transition: all var(--duration) var(--ease);
}
.ctrl:hover { background: var(--surface); }
.ctrl:focus-visible { border-color: var(--accent); box-shadow: 0 0 0 3px var(--accent-bg); }
.ctrl-with-icon { padding-left: 30px; }
.ctrl-ghost { background: transparent; }
.ctrl-primary {
  background: var(--black); color: var(--bg);
  border-color: var(--black);
  font-weight: 600;
}
.ctrl-primary:hover { opacity: 0.85; background: var(--black); }
.ctrl-danger {
  background: #fef2f2; color: #b91c1c; border-color: #fecaca;
}
.ctrl-danger:hover { background: #fee2e2; }
/* .cap-multi removed in H.7 toolbar fix, now using .cap-wrap wrapper */

/* 表头总数说明 */
.table-summary {
  font-size: 12.5px; color: var(--text-3);
  margin: 4px 0 8px;
  display: flex; align-items: center; gap: 8px; flex-wrap: wrap;
}
.table-summary .num { color: var(--text-2); font-weight: 600; }
.table-summary .summary-sep { opacity: 0.3; }
.table-summary .summary-item {
  display: inline-flex; align-items: center; gap: 4px;
}

/* === 表格 (跟 ProductTypes pt-tbl 对齐: thead var(--surface) + tbody 透明默认底色 var(--white)) === */
.table-wrap { width: 100%; }
.dev-tbl {
  width: 100%; border-collapse: separate; border-spacing: 0;
  font-size: 13px; font-family: var(--font-cn);
  background: var(--white);
}
.dev-tbl thead th {
  position: sticky; top: 0; z-index: 1;
  background: var(--surface);
  text-align: left; font-weight: 600;
  font-size: 12px; color: var(--text-3);
  letter-spacing: 0.3px;
  padding: 10px 10px;
  border-bottom: 1px solid var(--border-light);
  white-space: nowrap;
}
.dev-tbl tbody td {
  padding: 10px 10px;
  border-bottom: 1px solid var(--border-light);
  vertical-align: middle;
  color: var(--text);
  background: var(--white);
}
.dev-tbl tbody tr.row-main:hover td { background: var(--surface-hover); }
.dev-tbl { table-layout: auto; width: max-content; min-width: 100%; }
/* 白名单 12 列百分比 (合计 100%) */
.dev-tbl .col-check     { width: 3%;  }
.dev-tbl .col-seq       { width: 3%;  }
.dev-tbl .col-name      { width: 12%; }
.dev-tbl .col-type      { width: 6%;  }
.dev-tbl .col-model     { width: 8%;  }
.dev-tbl .col-brand     { width: 6%;  }
.dev-tbl .col-ip        { width: 9%;  }
.dev-tbl .col-source    { width: 6%;  }
.dev-tbl .col-cap       { width: 16%; }
.dev-tbl .col-status    { width: 6%;  }
.dev-tbl .col-last-seen { width: 10%; }
.dev-tbl .col-ops       { width: 15%; text-align: right; }
/* 陌生访问 10 列百分比 (合计 100%) */
.dev-tbl .col-unread       { width: 3%;  }
.dev-tbl .col-ip-rej       { width: 11%; }
.dev-tbl .col-source-rej   { width: 22%; }
.dev-tbl .col-time         { width: 13%; }
.dev-tbl .col-count        { width: 6%;  }
.dev-tbl .col-rej-status   { width: 9%;  }
/* 默认 td: nowrap + ellipsis 防换行 */
.dev-tbl tbody td {
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.dev-tbl tbody td.cap-cell {
  white-space: normal;
  overflow: visible;
}
.dev-tbl tbody td.cap-cell .cap-chip { white-space: nowrap; }
.dev-tbl tbody td.col-name strong {
  display: inline-block;
  max-width: calc(100% - 50px);
  overflow: hidden;
  text-overflow: ellipsis;
  vertical-align: middle;
}
/* 操作按钮组不换行 */
.dev-tbl .col-ops { white-space: nowrap; overflow: visible; }
.dev-tbl .col-ops .action-link { white-space: nowrap; padding: 4px 6px; }
/* 徽章不换行 */
.pending-pill, .src-badge, .status-badge, .rej-status-badge, .count-pill {
  white-space: nowrap;
}
.dev-tbl .state-cell {
  text-align: center; padding: 60px 10px;
  color: var(--text-3); font-size: 14px;
  background: var(--white);
}
.muted { color: var(--text-3); }
.num { font-family: var(--font-num); }
.mono { font-family: var(--font-num, monospace); font-size: 12.5px; }

.cap-cell { padding: 10px; vertical-align: top !important; white-space: normal !important; }
.cap-cell .cap-chip {
  display: inline-block; padding: 1px 6px; margin: 1px 2px 1px 0;
  border-radius: 8px; font-size: 11px; font-weight: 500; line-height: 1.5;
}
.cap-grp-source   { background: #fef3c7; color: #92400e; }
.cap-grp-position { background: #dcfce7; color: #15803d; }
.cap-grp-ble      { background: #dbeafe; color: #1d4ed8; }
.cap-grp-comm     { background: #fce7f3; color: #be185d; }
.cap-grp-binding  { background: #e0e7ff; color: #4338ca; }

.src-badge {
  display: inline-flex; align-items: center; gap: 4px;
  padding: 2px 8px; border-radius: 12px;
  font-size: 11.5px; font-weight: 500;
}
.src-driver { background: #e0f2fe; color: #0369a1; }
.src-manual { background: #f3f4f6; color: #6b7280; }
.src-promoted { background: #f3e8fd; color: #7e22ce; }

.status-badge {
  display: inline-flex; align-items: center; gap: 5px;
  padding: 2px 9px; border-radius: 12px;
  font-size: 11.5px; font-weight: 550;
  white-space: nowrap;
}
.status-badge::before { content: ''; width: 6px; height: 6px; border-radius: 50%; }
.status-badge.online { background: var(--success-bg); color: var(--success); }
.status-badge.online::before { background: var(--success); }
.status-badge.offline { background: var(--surface); color: var(--text-3); }
.status-badge.offline::before { background: var(--text-3); }
.status-badge.alert { background: var(--danger-bg); color: var(--danger); }
.status-badge.alert::before { background: var(--danger); }
.status-badge.pending { background: #fef3c7; color: #92400e; }
.status-badge.pending::before { background: #f59e0b; }

.pending-pill {
  margin-left: 6px;
  display: inline-block;
  padding: 1px 6px; border-radius: 8px;
  background: #fef3c7; color: #92400e;
  font-size: 10.5px; font-weight: 600;
}

.action-link {
  font-size: 12.5px; font-weight: 500; color: var(--accent);
  cursor: pointer; padding: 4px 8px; border-radius: 4px;
  background: none; border: none; font-family: var(--font-cn);
  transition: all var(--duration) var(--ease);
}
.action-link:hover { background: var(--accent-bg); }
.action-link.danger { color: var(--danger); }
.action-link.danger:hover { background: var(--danger-bg); }

/* === 陌生访问表格特殊 === */
.unread-dot {
  display: inline-block;
  width: 8px; height: 8px; border-radius: 50%;
  background: #ef4444;
  box-shadow: 0 0 0 0 rgba(239,68,68,0.4);
  animation: dot-pulse 1.6s ease-in-out infinite;
}
@keyframes dot-pulse {
  0%, 100% { box-shadow: 0 0 0 0 rgba(239,68,68,0.4); }
  50% { box-shadow: 0 0 0 5px rgba(239,68,68,0); }
}
.count-pill {
  display: inline-block; padding: 1px 8px; border-radius: 10px;
  background: #fef3c7; color: #92400e;
  font-size: 11.5px;
  font-weight: 400;
}
.rej-status-badge {
  display: inline-block; padding: 2px 9px; border-radius: 12px;
  font-size: 11.5px;
  font-weight: 400;
  white-space: nowrap;
}
.rej-status-badge.rej-pending   { background: #fef3c7; color: #92400e; }
.rej-status-badge.rej-promoted  { background: #dcfce7; color: #15803d; }
.rej-status-badge.rej-dismissed { background: #f3f4f6; color: #6b7280; }

/* === NfSelect compact 高度对齐 32px === */
:deep(.nf-select.compact .nf-select-trigger) { height: 32px; }
:deep(.nf-multi-trigger) { min-height: 32px; }


/* ============================================
   FULLSCREEN LOCATION MODAL
   ============================================ */
.location-modal {
  position: fixed; inset: 0;
  z-index: 3000;
  display: flex; flex-direction: column;
  background: var(--bg);
}

.location-header {
  height: 56px; flex-shrink: 0;
  background: var(--nav-bg); backdrop-filter: blur(20px);
  display: flex; align-items: center;
  padding: 0 24px; border-bottom: 1px solid var(--border-light);
  gap: 16px;
}
.location-title { font-size: 18px; font-weight: 600; }
.location-hint {
  font-size: 13px; color: var(--accent); font-weight: 500;
  display: flex; align-items: center; gap: 6px;
  background: var(--accent-bg); padding: 6px 14px; border-radius: 20px;
  margin-left: auto; margin-right: auto;
}
.location-close {
  width: 32px; height: 32px; border-radius: 50%;
  border: none; background: none;
  display: flex; align-items: center; justify-content: center;
  cursor: pointer; color: var(--text-3);
  transition: all var(--duration) var(--ease);
}
.location-close:hover { background: var(--surface); color: var(--text); }

.location-map-wrap {
  flex: 1; position: relative; overflow: hidden;
}
.location-map-container { width: 100%; height: 100%; }

/* Floor plan overlay */
.loc-floor-plan {
  position: absolute;
  z-index: 210;
  pointer-events: none;
  background-size: contain;
  background-repeat: no-repeat;
  background-position: center;
  border: none;
  image-rendering: auto;
  border-radius: 6px;
  opacity: 0;
  transition: opacity 0.4s ease;
}
.loc-floor-plan.visible { opacity: 1; }

.loc-boundary {
  position: absolute;
  z-index: 215;
  pointer-events: none;
  overflow: visible;
  opacity: 0;
  transition: opacity 0.4s ease;
}
.loc-boundary.visible { opacity: 1; }
.loc-boundary:not(.has-polygon) {
  border: 2.5px solid rgba(80, 140, 255, 0.55);
  border-radius: 4px;
}
.loc-boundary :deep(svg) {
  position: absolute;
  top: 0; left: 0;
  width: 100%; height: 100%;
  overflow: visible;
}

.loc-marker-layer {
  position: absolute;
  z-index: 220;
  pointer-events: none;
}

.loc-fog {
  position: absolute; inset: 0;
  background: rgba(250,249,240,0.3);
  z-index: 200;
  opacity: 0; pointer-events: none;
  transition: opacity 0.5s ease;
}
.loc-fog.visible { opacity: 1; }

/* Indoor placement marker */
.loc-marker-layer :deep(.indoor-placement-marker) {
  position: absolute;
  transform: translate(-50%, -50%);
  z-index: 10;
  pointer-events: none;
}
.loc-marker-layer :deep(.indoor-placement-marker .pin-circle) {
  width: 36px; height: 36px;
  border-radius: 50%;
  background: #3b82f6;
  color: #fff;
  display: flex; align-items: center; justify-content: center;
  box-shadow: 0 2px 8px rgba(59,130,246,0.4);
  animation: pin-pulse 2s ease-in-out infinite;
}
@keyframes pin-pulse {
  0%, 100% { box-shadow: 0 0 0 0 rgba(59,130,246,0.3); }
  50% { box-shadow: 0 0 0 10px rgba(59,130,246,0); }
}
.loc-marker-layer :deep(.indoor-placement-marker .pin-label) {
  position: absolute; top: calc(100% + 4px); left: 50%;
  transform: translateX(-50%);
  font-size: 12px; font-weight: 550; color: #3b82f6;
  background: var(--white); padding: 2px 8px; border-radius: 6px;
  box-shadow: 0 1px 4px rgba(0,0,0,0.1);
  white-space: nowrap;
}

/* Floor selector in location modal */
.loc-floor-selector {
  position: absolute; top: 16px; left: 50%; transform: translateX(-50%);
  background: var(--white); border-radius: 20px;
  padding: 6px 18px; box-shadow: var(--shadow-panel);
  font-size: 13px; font-weight: 550;
  display: flex; align-items: center; gap: 12px;
  z-index: 500;
}
.building-name { color: var(--text); }
.floor-sep { color: var(--text-3); }

.loc-floor-select {
  height: 30px; padding: 0 28px 0 10px;
  border: 1px solid var(--border); border-radius: 8px;
  font-size: 13px; font-family: var(--font-cn); font-weight: 550;
  color: var(--accent); background: var(--bg);
  cursor: pointer; -webkit-appearance: none; appearance: none;
  background-image: url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='12' height='12' viewBox='0 0 24 24' fill='none' stroke='%23d97757' stroke-width='2.5'%3E%3Cpolyline points='6 9 12 15 18 9'/%3E%3C/svg%3E");
  background-repeat: no-repeat; background-position: right 8px center;
  outline: none;
}

/* Confirm bar in location modal */
.loc-confirm-bar {
  position: absolute; bottom: 24px; left: 50%; transform: translateX(-50%);
  z-index: 500;
  display: flex; align-items: center; gap: 12px;
}
.loc-confirm-bar .btn-primary {
  height: 44px; padding: 0 32px;
  box-shadow: var(--shadow-panel);
  font-size: 15px;
}
.loc-confirm-bar .btn-secondary {
  height: 44px; padding: 0 24px;
  box-shadow: var(--shadow-panel);
}
.loc-coords {
  background: var(--white); border-radius: var(--radius-md);
  padding: 8px 16px; box-shadow: var(--shadow-panel);
  font-size: 12px; font-family: var(--font-num); color: var(--text-2);
}
/* H.7+ #4: 导入结果 + 操作记录 dialog */
.dlg-mask {
  position: fixed; inset: 0; background: rgba(0,0,0,0.4);
  backdrop-filter: blur(4px); z-index: 600;
}
.dlg-panel {
  position: fixed; top: 50%; left: 50%;
  transform: translate(-50%, -50%);
  background: #fff; border-radius: 8px;
  box-shadow: 0 8px 32px rgba(0,0,0,0.18);
  display: flex; flex-direction: column;
  z-index: 601; overflow: hidden;
  width: 920px; max-width: 94vw; max-height: 90vh;
}
.dlg-import { width: 880px; }
.dlg-oplog { width: 1100px; max-width: 96vw; }
.dlg-header {
  flex-shrink: 0;
  padding: 14px 20px; border-bottom: 1px solid #e5e7eb;
  display: flex; justify-content: space-between; align-items: center;
}
.dlg-header h3 { font-size: 15px; font-weight: 600; }
.icon-btn {
  width: 28px; height: 28px; border: none; background: none;
  border-radius: 4px; cursor: pointer;
  display: flex; align-items: center; justify-content: center;
}
.icon-btn:hover { background: #f3f4f6; }
.dlg-body { flex: 1; overflow-y: auto; padding: 20px; }
.dlg-footer {
  flex-shrink: 0; padding: 12px 20px;
  border-top: 1px solid #e5e7eb;
  display: flex; justify-content: flex-end; gap: 8px;
  background: #fff;
}
.dlg-loading, .dlg-empty {
  padding: 60px 0; text-align: center; color: #9ca3af;
}

/* 导入结果统计 */
.ir-summary {
  display: grid; grid-template-columns: repeat(3, 1fr);
  gap: 12px; margin-bottom: 16px;
}
.ir-stat {
  padding: 14px 16px; border-radius: 6px;
  border: 1px solid #e5e7eb;
}
.ir-stat-ok   { background: #ecfdf5; border-color: #a7f3d0; }
.ir-stat-info { background: #eff6ff; border-color: #bfdbfe; }
.ir-stat-warn { background: #fffbeb; border-color: #fde68a; }
.ir-num { font-size: 24px; font-weight: 600; color: #111827; }
.ir-label { font-size: 12px; color: #6b7280; margin-top: 2px; }
.ir-errors-title { font-size: 13px; font-weight: 600; margin-bottom: 8px; }

.ir-table {
  width: 100%; border-collapse: collapse; font-size: 13px;
}
.ir-table th {
  text-align: left; padding: 8px 10px;
  background: #f9fafb; border-bottom: 1px solid #e5e7eb;
  font-weight: 500; color: #6b7280;
  position: sticky; top: 0;
}
.ir-table td {
  padding: 8px 10px; border-bottom: 1px solid #f3f4f6;
  vertical-align: top;
}
.ir-msg { color: #b91c1c; }
.alias { font-weight: 500; }
.sub { color: #9ca3af; font-size: 12px; }
.ts-col { white-space: nowrap; }

.op-pill {
  display: inline-block; padding: 2px 8px;
  border-radius: 10px; font-size: 11px; font-weight: 500;
}
.op-create   { background: #ecfdf5; color: #047857; }
.op-update   { background: #eff6ff; color: #1d4ed8; }
.op-delete   { background: #fef2f2; color: #b91c1c; }
.op-restore  { background: #f5f3ff; color: #6d28d9; }
.op-import       { background: #ecfdf5; color: #047857; }
.op-import_skip  { background: #fffbeb; color: #b45309; }
.res-success  { background: #ecfdf5; color: #047857; }
.res-conflict { background: #fffbeb; color: #b45309; }
.res-failed   { background: #fef2f2; color: #b91c1c; }
</style>