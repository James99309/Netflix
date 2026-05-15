<!--
  驱动仓库 — 面包屑 / 固定工具栏 / 真 table 吸顶 / 分页吸底
  主行按驱动名聚合,点击 ▸ 展开看版本历史 + 派发明细
-->
<template>
  <PageLayout>
    <!-- ═══ 固定区 ═══ -->
    <template #top>
      <NfBreadcrumb :items="[{ label: 'NetFlex', to: '/' }, { label: '驱动仓库' }]" />

      <!-- 工具栏:第一行 -->
      <div class="toolbar">
        <div class="filters">
          <span class="ctrl-wrap">
            <Search :size="14" class="ctrl-icon" />
            <input
              v-model="filters.search"
              class="ctrl ctrl-with-icon"
              placeholder="搜索驱动名称 / 设备型号 / 网关名称"
              style="width: 300px"
              @input="debouncedReload"
            />
          </span>

          <select class="ctrl" v-model="filters.type_id" @change="reload">
            <option :value="''">全部类型</option>
            <option v-for="t in options.types" :key="t.id" :value="t.id">{{ t.name }}</option>
          </select>

          <select class="ctrl" v-model="filters.edge_id" @change="reload">
            <option :value="''">全部网关</option>
            <option v-for="e in options.edges" :key="e.id" :value="e.id">{{ e.name }}</option>
          </select>

          <select class="ctrl" v-model="filters.version" @change="reload">
            <option :value="''">全部版本</option>
            <option v-for="v in options.versions" :key="v" :value="v">v{{ v }}</option>
          </select>

          <select class="ctrl" v-model="filters.device_model" @change="reload">
            <option :value="''">全部设备型号</option>
            <option v-for="m in options.device_models" :key="m" :value="m">{{ m }}</option>
          </select>

          <select class="ctrl" v-model="filters.assign_status" @change="reload">
            <option :value="''">全部分配状态</option>
            <option value="assigned">已分配</option>
            <option value="unassigned">未分配</option>
          </select>

          <button class="ctrl ctrl-ghost" @click="moreOpen = !moreOpen">
            <SlidersHorizontal :size="14" />
            更多筛选
            <ChevronDown :size="14" :class="{ 'rot-180': moreOpen }" />
          </button>
        </div>

        <div style="display:flex; gap:8px">
          <button class="ctrl ctrl-ghost" @click="typesDialogVisible = true">
            <SlidersHorizontal :size="14" />
            类型管理
          </button>
          <button class="ctrl ctrl-primary" @click="openUploadDialog()">
            <Plus :size="14" />
            上传驱动
          </button>
        </div>
      </div>

      <!-- 工具栏:第二行(可折叠) -->
      <div class="toolbar" v-if="moreOpen">
        <div class="filters">
          <select class="ctrl" v-model="filters.uploader_id" @change="reload">
            <option :value="''">全部上传人</option>
            <option v-for="u in options.uploaders" :key="u.id" :value="u.id">{{ u.label }}</option>
          </select>

          <select class="ctrl" v-model="filters.running_status" @change="reload">
            <option :value="''">全部运行状态</option>
            <option value="running">全部运行中</option>
            <option value="stopped">含停用/异常</option>
          </select>

          <input
            type="date"
            class="ctrl"
            v-model="filters.date_from"
            placeholder="起始日期"
            @change="reload"
          />
          <span class="date-sep">至</span>
          <input
            type="date"
            class="ctrl"
            v-model="filters.date_to"
            placeholder="结束日期"
            @change="reload"
          />

          <button class="ctrl ctrl-ghost" @click="resetFilters">
            <RotateCcw :size="14" />
            重置
          </button>
        </div>
      </div>
    </template>

    <!-- ═══ 滚动区: table ═══ -->
    <div class="table-wrap">
      <table v-data-table="'drivers'" class="drv-tbl">
        <thead>
          <tr>
            <th class="col-toggle"></th>
            <th class="col-type">类型</th>
            <th class="col-name">驱动名</th>
            <th class="col-eff">生效状态</th>
            <th class="col-latest">最新版本</th>
            <th class="col-num">版本数</th>
            <th class="col-model">设备型号</th>
            <th class="col-time">最新上传</th>
          </tr>
        </thead>
        <tbody>
          <template v-if="loading">
            <tr><td colspan="8" class="state-cell">加载中…</td></tr>
          </template>
          <template v-else-if="!items.length">
            <tr><td colspan="8" class="state-cell">
              <HardDrive :size="32" style="opacity:0.4" />
              <p style="margin-top:8px">暂无数据</p>
            </td></tr>
          </template>
          <!-- G-021: 列数 11→8: 去掉 desc/port/targets, 生效状态前移 (合并派发计数) -->
          <template v-else>
            <template v-for="row in items" :key="row.name">
              <tr class="row-main" :class="{ expanded: expanded[row.driver_id] }">
                <td class="col-toggle">
                  <button class="toggle-btn" @click="toggleRow(row.driver_id)">
                    <ChevronRight :size="14" :class="{ 'rot-90': expanded[row.driver_id] }" />
                  </button>
                </td>
                <td class="col-type">
                  <span class="pill">{{ row.type_name || '—' }}</span>
                </td>
                <td class="col-name">
                  <!-- G-021: slug 移到 tooltip, 主显中文名 -->
                  <strong :title="`slug: ${row.type_slug || '—'}`">{{ row.name }}</strong>
                </td>
                <td class="col-eff">
                  <!-- G-021: 生效状态徽章 (前移 + 合并派发计数) -->
                  <span class="eff-badge" :class="'eff-' + (row.effective_status || 'unassigned')"
                        :title="effectiveTooltip(row)">
                    {{ effectiveLabel(row.effective_status) }}
                    <span v-if="row.targets_count" class="eff-count">{{ row.targets_count }}</span>
                  </span>
                </td>
                <td class="col-latest num">v{{ fmtVer(row.latest_version) }}</td>
                <td class="col-num num">{{ row.version_count }}</td>
                <td class="col-model">
                  <span v-if="row.device_models?.length" class="pill">{{ row.device_models.join(', ') }}</span>
                  <span v-else class="muted">—</span>
                </td>
                <td class="col-time num muted">{{ formatTime(row.latest_uploaded_at) }}</td>
              </tr>

              <!-- 展开区:每个版本一行,与主行列对齐,无子表头 -->
              <template v-if="expanded[row.driver_id]">
                <tr v-if="!detail[row.driver_id]" class="row-version">
                  <td class="col-toggle"></td>
                  <td colspan="7" class="exp-loading">加载中…</td>
                </tr>
                <template v-else>
                  <tr v-if="!detail[row.driver_id].versions.length" class="row-version">
                    <td class="col-toggle"></td>
                    <td colspan="7" class="muted">暂无版本</td>
                  </tr>
                  <!-- G-021: 子行简化, 重复字段不再显示, 改为 colspan 平铺版本明细 + 操作 -->
                  <tr v-for="v in detail[row.driver_id].versions" :key="v.id" class="row-version">
                    <td class="col-toggle"></td>
                    <td colspan="7" class="version-row-content">
                      <div class="vr-line">
                        <span class="vr-ver num">v{{ fmtVer(v.version) }}</span>
                        <span class="vr-desc">
                          <span v-if="v.description">{{ v.description }}</span>
                          <span v-else class="muted">—</span>
                        </span>
                        <span class="vr-time muted">{{ formatTime(v.uploaded_at) }}</span>
                        <span class="vr-gateways">
                          <template v-if="targetsOfVersion(row.driver_id, v.version).length">
                            <span class="vr-gw-label">激活于:</span>
                            <span v-for="(t, i) in targetsOfVersion(row.driver_id, v.version)"
                                  :key="t.id" class="gw-item">
                              <span class="status-dot" :class="statusClass(t.status)"
                                    :title="statusLabel(t.status)"></span>
                              {{ t.edge_name || '—' }}<span v-if="i < targetsOfVersion(row.driver_id, v.version).length - 1">, </span>
                            </span>
                          </template>
                          <span v-else class="muted vr-gw-empty">未激活</span>
                        </span>
                        <span class="vr-actions">
                          <button class="action-link" @click="viewDetailById(v.id)">详情</button>
                          <button class="action-link" @click="downloadById(v.id)">下载</button>
                          <!-- G-021: active 引用时禁删 + tooltip 引导先暂停 -->
                          <button class="action-link danger"
                                  :disabled="targetsOfVersion(row.driver_id, v.version).length > 0"
                                  :title="versionDeleteTitle(row.driver_id, v.version)"
                                  @click="confirmDelete(v, row.driver_id)">删除</button>
                        </span>
                      </div>
                    </td>
                  </tr>
                </template>
              </template>
            </template>
          </template>
        </tbody>
      </table>
    </div>

    <!-- ═══ 分页吸底 ═══ -->
    <template #bottom>
      <NfPagination
        :total="total"
        :page="page"
        :page-size="pageSize"
        @update:page="v => { page = v; reload() }"
        @update:page-size="v => { pageSize = v; reload() }"
      />
    </template>

    <!-- 驱动版本详情抽屉 -->
    <DriverDetailDrawer
      v-model:visible="detailVisible"
      :data="detailData"
      @download="downloadById"
    />

    <!-- 严格删除对话框 -->
    <div class="dialog-mask" v-if="deleteConfirmVisible" @click.self="closeDelete()">
      <div class="dialog">
        <div class="dialog-header">
          <h3>删除驱动版本</h3>
          <button class="btn-icon" @click="closeDelete()"><X :size="18" /></button>
        </div>
        <div class="dialog-body">
          <div class="del-head">
            <span class="del-name">{{ deletingDriver?.name }}</span>
            <span class="num del-ver">v{{ deletingDriver?.version }}</span>
          </div>

          <div v-if="deletePreviewLoading" class="hint-sm" style="padding:16px 0">
            正在加载影响范围…
          </div>

          <template v-else-if="deletePreview">
            <div class="del-stat" :class="{ clean: deletePreview.affected_count === 0 }">
              <template v-if="deletePreview.affected_count === 0">
                <span class="dot ok"></span> 该版本当前未被任何网关指派,可直接删除。
              </template>
              <template v-else>
                <span class="dot warn"></span>
                该版本正被
                <strong>{{ deletePreview.affected_count }}</strong>
                个网关引用,强制删除将同步取消下列指派。
              </template>
            </div>

            <div v-if="deletePreview.is_only_version" class="del-stat" style="margin-top:8px">
              <span class="dot warn"></span> 这是 <strong>{{ deletePreview.name }}</strong> 的唯一版本,删除后该驱动将整体不可用。
            </div>

            <div v-if="deletePreview.affected.length" class="del-list">
              <div class="del-list-head">受影响网关</div>
              <div v-for="a in deletePreview.affected" :key="a.target_id" class="del-list-row">
                <span class="status-dot" :class="statusClass(a.status)"></span>
                <span class="del-edge">{{ a.edge_name }}</span>
                <span class="num muted">#{{ a.edge_sa_id }}</span>
                <span class="pill">{{ statusLabel(a.status) }}</span>
              </div>
            </div>

            <div v-if="deletePreview.affected_count > 0" class="del-confirm">
              <label class="del-check">
                <input type="checkbox" v-model="deleteAck" />
                我已知悉并将同步取消上述网关上的指派
              </label>
              <div class="form-row" style="margin-bottom:0">
                <label>请输入驱动名 <span class="mono">{{ deletePreview.name }}</span> 以确认</label>
                <input v-model="deleteNameEcho" class="ctrl" style="width:100%; height:36px"
                       :placeholder="deletePreview.name" />
              </div>
            </div>
          </template>

          <div v-if="deleteError" class="form-error" style="margin-top:12px">{{ deleteError }}</div>

          <div class="dialog-footer">
            <button type="button" class="ctrl ctrl-ghost" :disabled="deleting" @click="closeDelete()">取消</button>
            <button v-if="deletePreview?.affected_count === 0"
                    type="button" class="ctrl ctrl-danger"
                    :disabled="deleting || !deletePreview"
                    @click="doDelete(false)">
              {{ deleting ? '删除中…' : '删除' }}
            </button>
            <button v-else
                    type="button" class="ctrl ctrl-danger"
                    :disabled="deleting || !canForceDelete"
                    @click="doDelete(true)">
              {{ deleting ? '执行中…' : '强制删除并级联取消指派' }}
            </button>
          </div>
        </div>
      </div>
    </div>

    <!-- 驱动类型管理抽屉 -->
    <DriverTypesDrawer
      :visible="typesDialogVisible"
      @update:visible="onTypesVisibleChange"
      @changed="onTypesChanged"
    />

    <!-- 上传驱动抽屉 -->
    <UploadDriverDrawer
      v-model:visible="uploadDialogVisible"
      :types="options.types"
      @uploaded="onUploaded"
      @open-types="onOpenTypesFromUpload"
    />
  </PageLayout>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { api, download } from '../api'
import {
  Plus, Search, X, HardDrive, SlidersHorizontal,
  ChevronDown, ChevronRight, RotateCcw,
} from 'lucide-vue-next'
import PageLayout from '../components/PageLayout.vue'
import NfBreadcrumb from '../components/NfBreadcrumb.vue'
import NfPagination from '../components/NfPagination.vue'
import DriverTypesDrawer from '../components/DriverTypesDrawer.vue'
import UploadDriverDrawer from '../components/UploadDriverDrawer.vue'
import DriverDetailDrawer from '../components/DriverDetailDrawer.vue'

// ─── state ───
const items = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(15)
const loading = ref(false)

const moreOpen = ref(false)
const filters = reactive({
  search: '',
  type_id: '',
  edge_id: '',
  version: '',
  device_model: '',
  uploader_id: '',
  assign_status: '',
  running_status: '',
  date_from: '',
  date_to: '',
})

const options = ref({ types: [], edges: [], versions: [], device_models: [], uploaders: [] })

// 类型管理抽屉
const typesDialogVisible = ref(false)
// 从上传抽屉跳到类型管理后,类型抽屉关闭时是否自动恢复上传抽屉
const resumeUploadAfterTypes = ref(false)

// 主行展开 & 子详情缓存 (key = type_slug)
const expanded = reactive({})
const detail = reactive({})  // type_slug → { versions, targets }

// 上传抽屉
const uploadDialogVisible = ref(false)

// 详情对话框
const detailVisible = ref(false)
const detailData = ref(null)

// 删除确认(多步严格流程)
const deleteConfirmVisible = ref(false)
const deletingDriver = ref(null)
const deletingContext = ref(null)  // driver_id,删除后清缓存
const deletePreview = ref(null)
const deletePreviewLoading = ref(false)
const deleteAck = ref(false)
const deleteNameEcho = ref('')
const deleteError = ref('')
const deleting = ref(false)
const canForceDelete = computed(() => {
  if (!deletePreview.value) return false
  return deleteAck.value && deleteNameEcho.value.trim() === deletePreview.value.name
})

// ─── 加载 ───
async function reload() {
  loading.value = true
  try {
    const params = new URLSearchParams()
    for (const [k, v] of Object.entries(filters)) {
      if (v !== '' && v != null) params.append(k, v)
    }
    params.append('page', page.value)
    params.append('page_size', pageSize.value)
    const data = await api.get(`/api/drivers?${params.toString()}`)
    items.value = data.items || []
    total.value = data.total || 0
  } catch (e) {
    console.error(e)
    items.value = []
  } finally {
    loading.value = false
  }
}

async function loadOptions() {
  try {
    options.value = await api.get('/api/drivers/filter-options')
  } catch (e) { /* ignore */ }
}

let _debounceTimer = null
function debouncedReload() {
  clearTimeout(_debounceTimer)
  _debounceTimer = setTimeout(() => { page.value = 1; reload() }, 300)
}

function resetFilters() {
  for (const k of Object.keys(filters)) filters[k] = ''
  page.value = 1
  reload()
}

// ─── 展开子行 (按 driver_id 聚合,不再按 type.slug) ───
async function toggleRow(driverId) {
  if (expanded[driverId]) {
    expanded[driverId] = false
    return
  }
  expanded[driverId] = true
  if (!detail[driverId]) {
    try {
      detail[driverId] = await api.get(`/api/drivers/by-id/${driverId}/versions`)
    } catch (e) {
      alert(e.message || '加载版本明细失败')
      expanded[driverId] = false
    }
  }
}

// ─── 打开上传抽屉 ───
function openUploadDialog() {
  uploadDialogVisible.value = true
}

// 抽屉上传完成后:清空展开缓存 + 刷新
async function onUploaded() {
  for (const k of Object.keys(detail)) delete detail[k]
  await Promise.all([loadOptions(), reload()])
}

// 类型管理变更后:同步更新筛选选项 + 主列表
async function onTypesChanged() {
  for (const k of Object.keys(detail)) delete detail[k]
  await Promise.all([loadOptions(), reload()])
}

// 上传抽屉里点"去类型管理新建" → 先关闭上传抽屉(保留状态)再打开类型抽屉
function onOpenTypesFromUpload() {
  resumeUploadAfterTypes.value = true
  uploadDialogVisible.value = false
  typesDialogVisible.value = true
}

// 类型抽屉关闭 → 如果之前是从上传抽屉跳来的,恢复上传抽屉
function onTypesVisibleChange(v) {
  typesDialogVisible.value = v
  if (!v && resumeUploadAfterTypes.value) {
    resumeUploadAfterTypes.value = false
    // onTypesChanged 已同步刷新过 options.types, 此时下拉里能看到新建的类型
    uploadDialogVisible.value = true
  }
}

// ─── 详情 ───
async function viewDetailById(id) {
  try {
    detailData.value = await api.get(`/api/drivers/${id}`)
    detailVisible.value = true
  } catch (e) { alert(e.message || '加载详情失败') }
}
function viewLatestDetail(row) { viewDetailById(row.latest_id) }

function downloadById(id) {
  download(`/api/drivers/${id}/download`).catch(e => alert(e.message))
}

// ─── 删除 ───
async function confirmDelete(v, parentDriverId) {
  // G-021: 守护 active 引用 (跟 :disabled 双保险, 防程序化绕开)
  const activeTgts = targetsOfVersion(parentDriverId, v.version)
  if (activeTgts.length > 0) {
    const names = activeTgts.map(t => t.edge_name).filter(Boolean).join(', ')
    alert(`无法删除: 该版本正在 ${activeTgts.length} 个网关激活 (${names})\n\n请先到「系统与网关」暂停所有引用再删除`)
    return
  }
  deletingDriver.value = v
  deletingContext.value = parentDriverId
  deletePreview.value = null
  deleteAck.value = false
  deleteNameEcho.value = ''
  deleteError.value = ''
  deleting.value = false
  deleteConfirmVisible.value = true
  deletePreviewLoading.value = true
  try {
    deletePreview.value = await api.get(`/api/drivers/${v.id}/delete-preview`)
  } catch (e) {
    deleteError.value = e.message || '加载影响范围失败'
  } finally {
    deletePreviewLoading.value = false
  }
}
function closeDelete() {
  if (deleting.value) return
  deleteConfirmVisible.value = false
  deletingDriver.value = null
  deletePreview.value = null
}
async function doDelete(force) {
  deleteError.value = ''
  deleting.value = true
  const ctxId = deletingContext.value   // G-021 修 bug: 保留删除后重新加载子行用
  try {
    const url = force
      ? `/api/drivers/${deletingDriver.value.id}?force=true`
      : `/api/drivers/${deletingDriver.value.id}`
    await api.delete(url)
    if (ctxId) delete detail[ctxId]
    deleteConfirmVisible.value = false
    deletingDriver.value = null
    deletePreview.value = null
    await reload()
    // G-021 修 bug: 主列表 reload 后, 如果该 driver 还在 (未删除整个驱动) 且仍展开
    // → 重新拉 detail, 否则子行卡在"加载中..."
    if (ctxId && expanded[ctxId] && items.value.some(r => r.driver_id === ctxId)) {
      try {
        detail[ctxId] = await api.get(`/api/drivers/by-id/${ctxId}/versions`)
      } catch (e) {
        // 拉失败就 collapse 子行 (避免卡死)
        expanded[ctxId] = false
      }
    }
  } catch (e) {
    deleteError.value = e.message || '删除失败'
  } finally {
    deleting.value = false
  }
}

// ─── 展开区聚合:某版本派发到哪些网关 (按 driver_id 索引 detail 缓存) ───
function targetsOfVersion(driverId, version) {
  const d = detail[driverId]
  if (!d) return []
  return d.targets.filter(t => t.desired_version === version)
}
function statusLabel(s) {
  return ({
    pending: '待装', installed: '已安装', running: '运行中', active: '运行中',
    starting: '启动中', downloading: '下载中', installing: '安装中',
    failed: '失败', port_conflict: '端口冲突', rolled_back: '已回滚',
    stopped: '已停用',
  })[s] || s || '未知'
}

// G-021: 版本删除按钮 tooltip 文案 (active 引用时禁删, 引导先暂停)
function versionDeleteTitle(driverId, version) {
  const tgts = targetsOfVersion(driverId, version)
  if (tgts.length > 0) {
    const names = tgts.map(t => t.edge_name).filter(Boolean).join(', ')
    return `该版本正在 ${tgts.length} 个网关激活 (${names}), 请先到「系统与网关」暂停所有引用再删除`
  }
  return '删除该版本'
}

// G-021 阶段 3: 驱动生效状态 (effective_status) 标签 + tooltip
const EFFECTIVE_LABELS = {
  running: '🟢 运行中',
  failed: '🔴 异常',
  archived: '⚪ 历史归档',
  unassigned: '🟡 未指派',
}
function effectiveLabel(s) {
  return EFFECTIVE_LABELS[s] || '🟡 未指派'
}
function effectiveTooltip(row) {
  const s = row.effective_status || 'unassigned'
  if (s === 'running' && row.running_gateways?.length) {
    return `运行中网关 (${row.running_gateways.length}):\n` + row.running_gateways.join('\n')
  }
  if (s === 'failed') return '指派了网关, 但所有 JVM 都未运行 (failed/stopped/port_conflict)'
  if (s === 'archived') return '历史上曾指派过, 当前已全部暂停 (可删除)'
  if (s === 'unassigned') return '从未指派给任何网关'
  return ''
}
function statusClass(s) {
  if (['running', 'active', 'installed'].includes(s)) return 'ok'
  if (['failed', 'port_conflict', 'rolled_back'].includes(s)) return 'err'
  if (['pending', 'starting', 'downloading', 'installing'].includes(s)) return 'warn'
  return 'muted'
}

// ─── 渲染辅助 ───
function fmtVer(v) {
  if (!v) return '—'
  return String(v).replace(/^[vV]/, '')
}
function formatTime(iso) {
  if (!iso) return '—'
  return new Date(iso).toLocaleString('zh-CN', { hour12: false })
}
function formatBytes(n) {
  if (!n) return '—'
  if (n < 1024) return `${n} B`
  if (n < 1024 * 1024) return `${(n / 1024).toFixed(1)} KB`
  return `${(n / 1024 / 1024).toFixed(2)} MB`
}

onMounted(() => {
  loadOptions()
  reload()
})
</script>

<style scoped>
/* ─── 工具栏 ─── */
.toolbar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 12px;
  margin-top: 8px;
  flex-wrap: wrap;
}
.filters {
  display: flex;
  align-items: center;
  gap: 8px;
  flex: 1;
  flex-wrap: wrap;
}
.date-sep { font-size: 13px; color: var(--text-3); }
.rot-180 { transform: rotate(180deg); transition: transform 150ms; }

/* ─── 表格容器 ─── */
.table-wrap {
  background: var(--white);
  border: 1px solid var(--border-light);
  border-radius: var(--radius-md);
  overflow: auto;
  min-height: 100%;
}
.drv-tbl {
  width: 100%;
  border-collapse: separate;
  border-spacing: 0;
  font-size: 13px;
}
.drv-tbl thead th {
  position: sticky;
  top: 0;
  z-index: 2;
  background: var(--surface);
  color: var(--text-3);
  font-weight: 600;
  font-size: 12px;
  letter-spacing: 0.3px;
  text-align: left;
  padding: 10px 12px;
  border-bottom: 1px solid var(--border-light);
  white-space: nowrap;
}
.drv-tbl tbody td {
  padding: 10px 12px;
  border-bottom: 1px solid var(--border-light);
  vertical-align: middle;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.drv-tbl tbody tr.row-main:hover { background: var(--surface-hover); }
.drv-tbl tbody tr.row-main.expanded { background: var(--surface); }

.col-toggle { width: 36px; padding-left: 12px; padding-right: 0; }
.col-name { width: 180px; }
.col-type { width: 130px; }
.col-latest { width: 90px; }
.col-desc { width: 200px; }
.col-num { width: 70px; }
.col-model { width: 130px; }
.col-port { width: 80px; }
.col-time { width: 150px; }
.col-targets { width: 280px; }
.desc-text {
  display: inline-block; max-width: 100%;
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
  color: var(--text-2);
}

.toggle-btn {
  background: none; border: none; cursor: pointer;
  width: 22px; height: 22px; display: flex; align-items: center; justify-content: center;
  color: var(--text-3); border-radius: 4px;
}
.toggle-btn:hover { background: var(--surface-hover); color: var(--text); }
.rot-90 { transform: rotate(90deg); transition: transform 150ms; }

.pill {
  display: inline-block; padding: 2px 8px;
  background: var(--surface); color: var(--text-2);
  border-radius: 10px; font-size: 12px; margin-right: 4px;
}
.pill.pill-ok { background: var(--success-bg); color: var(--success); }
.pill.pill-warn { background: var(--warning-bg); color: var(--warning); }
.pill.muted { color: var(--text-3); }

/* G-021 阶段 3: 生效状态徽章 */
.eff-badge {
  display: inline-block;
  padding: 3px 10px;
  border-radius: 12px;
  font-size: 12px;
  font-weight: 500;
  cursor: default;
  white-space: nowrap;
}
.eff-running   { background: rgba(34, 197, 94, 0.12); color: #16a34a; }
.eff-failed    { background: rgba(239, 68, 68, 0.12); color: #dc2626; }
.eff-archived  { background: var(--surface);           color: var(--text-3); }
.eff-unassigned { background: rgba(245, 158, 11, 0.12); color: #d97706; }
.eff-count { opacity: 0.75; margin-left: 2px; }

.num { font-family: var(--font-num); }
.mono { font-family: var(--font-num); font-size: 12px; }
.muted { color: var(--text-3); }

.action-link {
  font-size: 13px; color: var(--accent);
  cursor: pointer; padding: 2px 6px; border-radius: 4px;
  background: none; border: none; font-family: var(--font-cn);
  margin-left: 2px;
}
.action-link:hover:not(:disabled) { background: var(--accent-bg); }
.action-link.danger { color: var(--danger); }
.action-link.danger:hover:not(:disabled) { background: var(--danger-bg); }
.action-link:disabled {
  opacity: 0.4; cursor: not-allowed; background: transparent;
}

.state-cell {
  text-align: center !important;
  padding: 60px 20px !important;
  color: var(--text-3);
}

/* ─── 展开子行:复用主行列宽,视觉上与父行融合 ─── */
.drv-tbl tbody tr.row-version {
  background: var(--surface);
}
.drv-tbl tbody tr.row-version:hover { background: var(--surface-hover); }
.drv-tbl tbody tr.row-version td {
  color: var(--text-2);
}
.exp-loading { text-align: center; color: var(--text-3); padding: 10px; }

.targets-with-ops {
  display: flex; align-items: center; justify-content: space-between; gap: 8px;
  white-space: nowrap; overflow: hidden;
}
.targets-with-ops > span:first-child {
  overflow: hidden; text-overflow: ellipsis; min-width: 0;
}
.row-actions { flex-shrink: 0; white-space: nowrap; }
.gateway-list { display: inline; }
.gw-item { display: inline; }

/* G-021: 子行简化布局 — colspan 整行平铺 (版本号 / 描述 / 时间 / 激活网关 / 操作) */
.version-row-content { padding: 8px 12px !important; }
.vr-line {
  display: flex; align-items: center; gap: 16px;
  font-size: 13px;
}
.vr-ver { font-weight: 600; color: var(--text-1); min-width: 60px; }
.vr-desc {
  flex: 1; min-width: 0;
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
  color: var(--text-2);
}
.vr-time { font-size: 12px; flex-shrink: 0; }
.vr-gateways {
  font-size: 12px; flex-shrink: 0;
  max-width: 320px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
}
.vr-gw-label { color: var(--text-3); margin-right: 4px; }
.vr-gw-empty { font-size: 12px; }
.vr-actions { flex-shrink: 0; white-space: nowrap; }
.status-dot {
  display: inline-block; width: 8px; height: 8px; border-radius: 50%;
  margin-right: 6px; vertical-align: middle; background: var(--text-3);
}
.status-dot.ok   { background: #22c55e; }
.status-dot.warn { background: #f59e0b; }
.status-dot.err  { background: #ef4444; }
.status-dot.muted{ background: var(--text-3); }

/* ─── 对话框(保留原样式) ─── */
.dialog-mask {
  position: fixed; inset: 0; background: rgba(0,0,0,0.3); backdrop-filter: blur(4px);
  display: flex; align-items: center; justify-content: center; z-index: 500;
}
.dialog {
  background: var(--white); border-radius: var(--radius-lg);
  box-shadow: var(--shadow-dropdown);
  width: 520px; max-height: 90vh;
  display: flex; flex-direction: column; overflow: hidden;
}
.dialog-wide { width: 720px; }
.dialog-header {
  display: flex; justify-content: space-between; align-items: center;
  padding: 20px 24px; flex-shrink: 0;
}
.dialog-header h3 { font-size: 18px; font-weight: 600; }
.dialog-body { padding: 0 24px 24px; overflow-y: auto; flex: 1; }
.dialog-footer { display: flex; justify-content: flex-end; gap: 12px; margin-top: 24px; }
.form-row { margin-bottom: 20px; }
.form-row label { display: block; font-size: 14px; font-weight: 500; color: var(--text-2); margin-bottom: 8px; }
.required { color: var(--danger); }
.form-error { margin-top: 12px; padding: 10px 14px; background: var(--danger-bg); color: var(--danger); font-size: 14px; border-radius: var(--radius-sm); }
.hint-sm { font-size: 12px; color: var(--text-3); margin-top: 4px; }

.btn-icon {
  width: 32px; height: 32px; border: none; border-radius: var(--radius-sm);
  background: transparent; color: var(--text-3); cursor: pointer;
  display: flex; align-items: center; justify-content: center;
}
.btn-icon:hover { background: var(--surface); color: var(--text); }

.meta-grid {
  display: grid; grid-template-columns: 1fr 1fr; gap: 16px;
  margin-bottom: 20px; padding: 16px; background: var(--surface); border-radius: var(--radius-md);
}
.meta-grid label { display: block; font-size: 12px; color: var(--text-3); margin-bottom: 4px; }
.section-title { font-size: 14px; font-weight: 600; margin: 16px 0 8px; color: var(--text-2); }
.sub-table { border: 1px solid var(--border-light); border-radius: var(--radius-md); overflow: hidden; }
.sub-row { display: grid; grid-template-columns: 1.4fr 2fr; padding: 8px 12px; border-bottom: 1px solid var(--border-light); font-size: 13px; gap: 12px; }
.sub-row.sub-row-5 { grid-template-columns: 1.4fr 1.6fr 0.6fr 0.6fr 0.6fr; }
.sub-row:last-child { border-bottom: none; }
.sub-row.sub-head { background: var(--surface); font-weight: 600; color: var(--text-3); font-size: 12px; }

/* ─── 严格删除对话框 ─── */
.del-head {
  display: flex; align-items: baseline; gap: 10px;
  padding-bottom: 12px; margin-bottom: 12px;
  border-bottom: 1px solid var(--border-light);
}
.del-name { font-size: 16px; font-weight: 600; color: var(--text); }
.del-ver { font-size: 14px; color: var(--text-2); }

.del-stat {
  display: flex; align-items: center; gap: 8px;
  padding: 10px 12px; border-radius: var(--radius-sm);
  background: var(--warning-bg); color: var(--warning);
  font-size: 13px;
}
.del-stat.clean { background: var(--success-bg); color: var(--success); }
.del-stat .dot {
  width: 8px; height: 8px; border-radius: 50%; flex-shrink: 0;
}
.del-stat .dot.ok { background: var(--success); }
.del-stat .dot.warn { background: var(--warning); }
.del-stat strong { font-weight: 600; }

.del-list {
  margin-top: 12px;
  border: 1px solid var(--border-light);
  border-radius: var(--radius-sm);
  max-height: 200px; overflow-y: auto;
}
.del-list-head {
  padding: 8px 12px; font-size: 12px; font-weight: 600;
  color: var(--text-3); background: var(--surface);
  border-bottom: 1px solid var(--border-light);
}
.del-list-row {
  display: flex; align-items: center; gap: 8px;
  padding: 8px 12px; font-size: 13px;
  border-bottom: 1px solid var(--border-light);
}
.del-list-row:last-child { border-bottom: none; }
.del-edge { flex: 1; color: var(--text); font-weight: 500; }

.del-confirm { margin-top: 16px; }
.del-check {
  display: flex; align-items: center; gap: 8px;
  font-size: 13px; color: var(--text-2); cursor: pointer;
  margin-bottom: 12px;
}
.del-check input[type="checkbox"] { cursor: pointer; }

.ctrl-danger {
  background: var(--danger); color: #fff; border: none;
  padding: 0 16px;
}
.ctrl-danger:hover:not(:disabled) { background: #dc2626; }
.ctrl-danger:disabled { background: var(--text-3); cursor: not-allowed; opacity: 0.7; }
</style>
