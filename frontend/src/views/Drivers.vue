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

        <button class="ctrl ctrl-primary" @click="openUploadDialog()">
          <Plus :size="14" />
          上传驱动
        </button>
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
      <table class="drv-tbl">
        <thead>
          <tr>
            <th class="col-toggle"></th>
            <th class="col-name">驱动名</th>
            <th class="col-latest">最新版本</th>
            <th class="col-num">版本数</th>
            <th class="col-model">设备型号</th>
            <th class="col-port">端口</th>
            <th class="col-time">最新上传</th>
            <th class="col-targets">派发/运行</th>
          </tr>
        </thead>
        <tbody>
          <template v-if="loading">
            <tr><td colspan="9" class="state-cell">加载中…</td></tr>
          </template>
          <template v-else-if="!items.length">
            <tr><td colspan="9" class="state-cell">
              <HardDrive :size="32" style="opacity:0.4" />
              <p style="margin-top:8px">暂无数据</p>
            </td></tr>
          </template>
          <template v-else>
            <template v-for="row in items" :key="row.name">
              <tr class="row-main" :class="{ expanded: expanded[row.name] }">
                <td class="col-toggle">
                  <button class="toggle-btn" @click="toggleRow(row.name)">
                    <ChevronRight :size="14" :class="{ 'rot-90': expanded[row.name] }" />
                  </button>
                </td>
                <td class="col-name"><strong>{{ row.name }}</strong></td>
                <td class="col-latest num">v{{ row.latest_version }}</td>
                <td class="col-num num">{{ row.version_count }}</td>
                <td class="col-model">
                  <span v-if="row.device_models?.length" class="pill">{{ row.device_models.join(', ') }}</span>
                  <span v-else class="muted">—</span>
                </td>
                <td class="col-port num">{{ row.spring_port || '—' }}</td>
                <td class="col-time num muted">{{ formatTime(row.latest_uploaded_at) }}</td>
                <td class="col-targets">
                  <span v-if="!row.assigned" class="pill muted">未分配</span>
                  <template v-else>
                    <span class="pill">{{ row.targets_count }} 网关</span>
                    <span class="pill pill-ok" v-if="row.targets_running">{{ row.targets_running }} 运行</span>
                    <span class="pill pill-warn" v-if="row.targets_stopped">{{ row.targets_stopped }} 异常</span>
                  </template>
                </td>
              </tr>

              <!-- 展开区:每个版本一行,与主行列对齐,无子表头 -->
              <template v-if="expanded[row.name]">
                <tr v-if="!detail[row.name]" class="row-version">
                  <td class="col-toggle"></td>
                  <td colspan="7" class="exp-loading">加载中…</td>
                </tr>
                <template v-else>
                  <tr v-if="!detail[row.name].versions.length" class="row-version">
                    <td class="col-toggle"></td>
                    <td colspan="7" class="muted">暂无版本</td>
                  </tr>
                  <tr v-for="v in detail[row.name].versions" :key="v.id" class="row-version">
                    <td class="col-toggle"></td>
                    <td class="col-name">{{ row.name }}</td>
                    <td class="col-latest num">v{{ v.version }}</td>
                    <td class="col-num num">{{ targetsOfVersion(row.name, v.version).length }}</td>
                    <td class="col-model">
                      <span v-if="row.device_models?.length" class="pill">{{ row.device_models.join(', ') }}</span>
                      <span v-else class="muted">—</span>
                    </td>
                    <td class="col-port num">{{ v.spring_port || row.spring_port || '—' }}</td>
                    <td class="col-time num muted">{{ formatTime(v.uploaded_at) }}</td>
                    <td class="col-targets">
                      <div class="targets-with-ops">
                        <span class="gateway-list">
                          <template v-if="targetsOfVersion(row.name, v.version).length">
                            <span v-for="(t, i) in targetsOfVersion(row.name, v.version)"
                                  :key="t.id" class="gw-item">
                              <span class="status-dot" :class="statusClass(t.status)"
                                    :title="statusLabel(t.status)"></span>
                              {{ t.edge_name || '—' }}<span v-if="i < targetsOfVersion(row.name, v.version).length - 1">, </span>
                            </span>
                          </template>
                          <span v-else class="muted">—</span>
                        </span>
                        <span class="row-actions">
                          <button class="action-link" @click="viewDetailById(v.id)">详情</button>
                          <button class="action-link" @click="downloadById(v.id)">下载</button>
                          <button class="action-link danger" @click="confirmDelete(v, row.name)">删除</button>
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

    <!-- 上传对话框 -->
    <div class="dialog-mask" v-if="uploadDialogVisible" @click.self="uploadDialogVisible = false">
      <div class="dialog">
        <div class="dialog-header">
          <h3>上传驱动</h3>
          <button class="btn-icon" @click="uploadDialogVisible = false"><X :size="18" /></button>
        </div>
        <form @submit.prevent="doUpload" class="dialog-body">
          <div class="form-row">
            <label>驱动名称 <span class="required">*</span></label>
            <input v-model="upload.name" class="ctrl" style="width:100%; height:36px"
                   placeholder="如 channel_machine" :disabled="!!upload.lockedName" />
            <p class="hint-sm">同名驱动新版本会并存,不覆盖。</p>
          </div>
          <div class="form-row">
            <label>版本号 <span class="required">*</span></label>
            <input v-model="upload.version" class="ctrl" style="width:100%; height:36px" placeholder="如 1.0.0" />
          </div>
          <div class="form-row">
            <label>描述</label>
            <input v-model="upload.description" class="ctrl" style="width:100%; height:36px" placeholder="可选" />
          </div>
          <div class="form-row">
            <label>.driver ZIP <span class="required">*</span></label>
            <input ref="fileInput" type="file" accept=".zip,.driver"
                   @change="onFile" class="ctrl" style="width:100%; height:36px; padding-top:6px" />
            <p class="hint-sm" v-if="upload.fileName">已选: {{ upload.fileName }}</p>
          </div>
          <div class="dialog-footer">
            <button type="button" class="ctrl ctrl-ghost" @click="uploadDialogVisible = false">取消</button>
            <button type="submit" class="ctrl ctrl-primary" :disabled="uploading">
              {{ uploading ? '上传中…' : '上传' }}
            </button>
          </div>
          <div class="form-error" v-if="formError">{{ formError }}</div>
        </form>
      </div>
    </div>

    <!-- 详情对话框 -->
    <div class="dialog-mask" v-if="detailVisible" @click.self="detailVisible = false">
      <div class="dialog dialog-wide">
        <div class="dialog-header">
          <h3>{{ detailData?.name }} <span class="num muted">v{{ detailData?.version }}</span></h3>
          <button class="btn-icon" @click="detailVisible = false"><X :size="18" /></button>
        </div>
        <div class="dialog-body">
          <div class="meta-grid">
            <div><label>SHA256</label><div class="num mono">{{ detailData?.sha256 }}</div></div>
            <div>
              <label>Spring Port</label>
              <div class="num">{{ detailData?.spring_port || '—' }}</div>
              <div class="hint-sm">驱动声明值;以边缘实际监听为准</div>
            </div>
            <div><label>App Name</label><div class="mono">{{ detailData?.application_name || '—' }}</div></div>
            <div><label>文件大小</label><div class="num">{{ formatBytes(detailData?.file_size) }}</div></div>
          </div>

          <h4 class="section-title">告警码 ({{ detailData?.alarms?.length || 0 }})</h4>
          <div class="sub-table" v-if="detailData?.alarms?.length">
            <div class="sub-row sub-head"><span>code</span><span>name</span></div>
            <div v-for="a in detailData.alarms" :key="a.id" class="sub-row">
              <span class="mono">{{ a.code }}</span>
              <span>{{ a.name }}</span>
            </div>
          </div>
          <div v-else class="hint-sm">无</div>

          <h4 class="section-title">参数 ({{ detailData?.params?.length || 0 }})</h4>
          <div class="sub-table" v-if="detailData?.params?.length">
            <div class="sub-row sub-head sub-row-5">
              <span>code</span><span>name</span><span>type</span><span>r/w</span><span>unit</span>
            </div>
            <div v-for="p in detailData.params" :key="p.id" class="sub-row sub-row-5">
              <span class="mono">{{ p.param_code }}</span>
              <span>{{ p.param_name || '—' }}</span>
              <span>{{ p.val_type || '—' }}</span>
              <span>{{ p.power_rw || '—' }}</span>
              <span>{{ p.unit || '—' }}</span>
            </div>
          </div>
          <div v-else class="hint-sm">无</div>
        </div>
      </div>
    </div>

    <NfConfirm
      v-model:visible="deleteConfirmVisible"
      title="确认删除驱动"
      :message="`确定删除 ${deletingDriver?.name} v${deletingDriver?.version}？已被任何边缘指派则会拒绝。`"
      confirm-text="删除"
      @confirm="doDelete"
    />
  </PageLayout>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { api, download } from '../api'
import {
  Plus, Search, X, HardDrive, SlidersHorizontal,
  ChevronDown, ChevronRight, RotateCcw,
} from 'lucide-vue-next'
import PageLayout from '../components/PageLayout.vue'
import NfBreadcrumb from '../components/NfBreadcrumb.vue'
import NfPagination from '../components/NfPagination.vue'
import NfConfirm from '../components/NfConfirm.vue'

// ─── state ───
const items = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(20)
const loading = ref(false)

const moreOpen = ref(false)
const filters = reactive({
  search: '',
  edge_id: '',
  version: '',
  device_model: '',
  uploader_id: '',
  assign_status: '',
  running_status: '',
  date_from: '',
  date_to: '',
})

const options = ref({ edges: [], versions: [], device_models: [], uploaders: [] })

// 主行展开 & 子详情缓存
const expanded = reactive({})
const detail = reactive({})  // name → { versions, targets }

// 上传对话框
const uploadDialogVisible = ref(false)
const uploading = ref(false)
const formError = ref('')
const fileInput = ref(null)
const upload = ref({ name: '', lockedName: false, version: '', description: '', file: null, fileName: '' })

// 详情对话框
const detailVisible = ref(false)
const detailData = ref(null)

// 删除确认
const deleteConfirmVisible = ref(false)
const deletingDriver = ref(null)
const deletingContext = ref(null)  // 记录所属 driver_name,便于删除后局部刷新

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

// ─── 展开子行 ───
async function toggleRow(name) {
  if (expanded[name]) {
    expanded[name] = false
    return
  }
  expanded[name] = true
  if (!detail[name]) {
    try {
      detail[name] = await api.get(`/api/drivers/name/${encodeURIComponent(name)}/targets`)
    } catch (e) {
      alert(e.message || '加载派发明细失败')
      expanded[name] = false
    }
  }
}

// ─── 上传 ───
function openUploadDialog(presetName = '') {
  formError.value = ''
  upload.value = { name: presetName, lockedName: !!presetName, version: '', description: '', file: null, fileName: '' }
  uploadDialogVisible.value = true
}
function onFile(e) {
  const f = e.target.files?.[0]
  if (!f) return
  upload.value.file = f
  upload.value.fileName = f.name
}
async function doUpload() {
  formError.value = ''
  if (!upload.value.name.trim()) { formError.value = '请填写驱动名称'; return }
  if (!upload.value.version.trim()) { formError.value = '请填写版本号'; return }
  if (!upload.value.file) { formError.value = '请选择 ZIP 文件'; return }
  uploading.value = true
  try {
    const fd = new FormData()
    fd.append('name', upload.value.name.trim())
    fd.append('version', upload.value.version.trim())
    if (upload.value.description) fd.append('description', upload.value.description.trim())
    fd.append('file', upload.value.file)
    await api.upload('/api/drivers', fd)
    uploadDialogVisible.value = false
    delete detail[upload.value.name.trim()]  // 让展开区下次重新拉
    await Promise.all([loadOptions(), reload()])
  } catch (e) {
    formError.value = e.message || '上传失败'
  } finally {
    uploading.value = false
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
function confirmDelete(v, parentName) {
  deletingDriver.value = v
  deletingContext.value = parentName
  deleteConfirmVisible.value = true
}
async function doDelete() {
  try {
    await api.delete(`/api/drivers/${deletingDriver.value.id}`)
    if (deletingContext.value) delete detail[deletingContext.value]
    await reload()
  } catch (e) {
    alert(e.message || '删除失败')
  }
  deletingDriver.value = null
}

// ─── 展开区聚合:某版本派发到哪些网关 ───
function targetsOfVersion(name, version) {
  const d = detail[name]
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
function statusClass(s) {
  if (['running', 'active', 'installed'].includes(s)) return 'ok'
  if (['failed', 'port_conflict', 'rolled_back'].includes(s)) return 'err'
  if (['pending', 'starting', 'downloading', 'installing'].includes(s)) return 'warn'
  return 'muted'
}

// ─── 渲染辅助 ───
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
  table-layout: fixed;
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
.col-name { width: 220px; }
.col-latest { width: 90px; }
.col-num { width: 70px; }
.col-model { width: 170px; }
.col-port { width: 80px; }
.col-time { width: 170px; }
.col-targets { width: 340px; }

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

.num { font-family: var(--font-num); }
.mono { font-family: var(--font-num); font-size: 12px; }
.muted { color: var(--text-3); }

.action-link {
  font-size: 13px; color: var(--accent);
  cursor: pointer; padding: 2px 6px; border-radius: 4px;
  background: none; border: none; font-family: var(--font-cn);
  margin-left: 2px;
}
.action-link:hover { background: var(--accent-bg); }
.action-link.danger { color: var(--danger); }
.action-link.danger:hover { background: var(--danger-bg); }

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
</style>
