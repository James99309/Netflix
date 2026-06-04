<!-- src/views/patrol/PatrolLocations.vue -->
<!-- Task 2.1: 点位与路线 — 双 tab 列表页（点位 + 路线） -->
<template>
  <PageLayout>
    <template #top>
      <NfBreadcrumb :items="[
        { label: 'NetFlex', to: '/' },
        { label: '巡更管理' },
        { label: '点位与路线' },
      ]" />

      <!-- Tab 头 + 右侧操作按钮 -->
      <div class="tabs-bar">
        <button class="tab-btn" :class="{ active: activeTab === 'checkpoints' }"
                @click="switchTab('checkpoints')">
          <span>点位</span>
          <span class="tab-num">{{ allCheckpoints.length }}</span>
        </button>
        <button class="tab-btn" :class="{ active: activeTab === 'routes' }"
                @click="switchTab('routes')">
          <span>路线</span>
          <span class="tab-num">{{ allRoutes.length }}</span>
        </button>

        <!-- 点位 tab 操作 -->
        <div v-if="activeTab === 'checkpoints'" class="tabs-actions">
          <button class="ctrl ctrl-secondary" @click="syncDialogVisible = true">
            ⇅ 同步设备
          </button>
          <button class="ctrl ctrl-primary" @click="openCheckpointDrawer(null)">
            + 新建虚拟点
          </button>
        </div>
        <!-- 路线 tab 操作 -->
        <div v-if="activeTab === 'routes'" class="tabs-actions">
          <button class="ctrl ctrl-primary" @click="openRouteEditor(null)">
            + 新建路线
          </button>
        </div>
      </div>

      <!-- 点位过滤栏 -->
      <template v-if="activeTab === 'checkpoints'">
        <div class="toolbar">
          <div class="filters">
            <span class="ctrl-wrap">
              <input v-model="cpFilters.search" class="ctrl"
                     placeholder="搜索名称 / 编码" style="width:200px"
                     @input="resetCpPage" />
            </span>
            <NfSelect v-model="cpFilters.source_type"
                      :options="sourceTypeOptions"
                      placeholder="全部来源" compact
                      @update:model-value="resetCpPage" />
            <NfSelect v-model="cpFilters.region"
                      :options="regionOptions"
                      placeholder="全部区域" compact
                      @update:model-value="resetCpPage" />
            <NfSelect v-model="cpFilters.status"
                      :options="statusOptions"
                      placeholder="全部状态" compact
                      @update:model-value="resetCpPage" />
          </div>
        </div>
      </template>

      <!-- 路线过滤栏 -->
      <template v-if="activeTab === 'routes'">
        <div class="toolbar">
          <div class="filters">
            <span class="ctrl-wrap">
              <input v-model="rtFilters.search" class="ctrl"
                     placeholder="搜索路线名称" style="width:200px"
                     @input="resetRtPage" />
            </span>
            <NfSelect v-model="rtFilters.status"
                      :options="statusOptions"
                      placeholder="全部状态" compact
                      @update:model-value="resetRtPage" />
          </div>
        </div>
      </template>
    </template>

    <!-- 点位表格 -->
    <div v-show="activeTab === 'checkpoints'" class="table-wrap">
      <table class="loc-tbl">
        <thead>
          <tr>
            <th class="col-seq">#</th>
            <th class="col-code">编码</th>
            <th class="col-name">名称</th>
            <th class="col-region">区域</th>
            <th class="col-source">来源</th>
            <th class="col-type">类型</th>
            <th class="col-device">关联设备</th>
            <th class="col-status">状态</th>
            <th class="col-ops">操作</th>
          </tr>
        </thead>
        <tbody>
          <template v-if="cpLoading">
            <tr><td colspan="9" class="state-cell">加载中…</td></tr>
          </template>
          <template v-else-if="!filteredCheckpoints.length">
            <tr><td colspan="9" class="state-cell">暂无点位数据</td></tr>
          </template>
          <template v-else>
            <tr v-for="(cp, i) in pagedCheckpoints" :key="cp.id" class="row-main">
              <td class="col-seq muted">{{ (cpPage - 1) * cpPageSize + i + 1 }}</td>
              <td class="col-code mono">{{ cp.code }}</td>
              <td class="col-name"><strong>{{ cp.name }}</strong></td>
              <td class="col-region muted">{{ cp.region || '—' }}</td>
              <td class="col-source">
                <span v-if="cp.source_type === 'device'" class="src-badge src-device">设备</span>
                <span v-else class="src-badge src-virtual">虚拟</span>
              </td>
              <td class="col-type">{{ cp.point_type === 'indoor' ? '室内' : '室外' }}</td>
              <td class="col-device mono muted">{{ cp.beacon_uuid || '—' }}</td>
              <td class="col-status">
                <span class="status-badge" :class="cp.status">
                  {{ cp.status === 'enabled' ? '启用' : '停用' }}
                </span>
              </td>
              <td class="col-ops">
                <button class="action-link" @click="openCheckpointDrawer(cp)">编辑</button>
                <button class="action-link danger" @click="confirmDeleteCheckpoint(cp)">删除</button>
                <button class="action-link" @click="toggleCheckpointStatus(cp)">
                  {{ cp.status === 'enabled' ? '停用' : '启用' }}
                </button>
              </td>
            </tr>
          </template>
        </tbody>
      </table>
    </div>

    <!-- 路线表格 -->
    <div v-show="activeTab === 'routes'" class="table-wrap">
      <table class="loc-tbl">
        <thead>
          <tr>
            <th class="col-seq">#</th>
            <th class="col-rt-name">名称</th>
            <th class="col-rt-pts">点数</th>
            <th class="col-rt-dur">预计时长</th>
            <th class="col-rt-map">地图类型</th>
            <th class="col-status">状态</th>
            <th class="col-ops">操作</th>
          </tr>
        </thead>
        <tbody>
          <template v-if="rtLoading">
            <tr><td colspan="7" class="state-cell">加载中…</td></tr>
          </template>
          <template v-else-if="!filteredRoutes.length">
            <tr><td colspan="7" class="state-cell">暂无路线数据</td></tr>
          </template>
          <template v-else>
            <tr v-for="(rt, i) in pagedRoutes" :key="rt.id" class="row-main">
              <td class="col-seq muted">{{ (rtPage - 1) * rtPageSize + i + 1 }}</td>
              <td class="col-rt-name"><strong>{{ rt.name }}</strong></td>
              <td class="col-rt-pts muted">{{ (rt.points || []).length }}</td>
              <td class="col-rt-dur muted">{{ rt.estimated_min }} min</td>
              <td class="col-rt-map">{{ mapTypeLabel(rt.map_type) }}</td>
              <td class="col-status">
                <span class="status-badge" :class="rt.status">
                  {{ rt.status === 'enabled' ? '启用' : '停用' }}
                </span>
              </td>
              <td class="col-ops">
                <button class="action-link" @click="openRouteEditor(rt)">编辑</button>
                <button class="action-link danger" @click="confirmDeleteRoute(rt)">删除</button>
                <button class="action-link" @click="toggleRouteStatus(rt)">
                  {{ rt.status === 'enabled' ? '停用' : '启用' }}
                </button>
              </td>
            </tr>
          </template>
        </tbody>
      </table>
    </div>

    <template #bottom>
      <NfPagination
        v-if="activeTab === 'checkpoints' && filteredCheckpoints.length > 0"
        :total="filteredCheckpoints.length"
        v-model:page="cpPage"
        v-model:page-size="cpPageSize" />
      <NfPagination
        v-else-if="activeTab === 'routes' && filteredRoutes.length > 0"
        :total="filteredRoutes.length"
        v-model:page="rtPage"
        v-model:page-size="rtPageSize" />
    </template>
  </PageLayout>

  <!-- 点位编辑抽屉 -->
  <Teleport to="body">
    <Transition name="fade">
      <div v-if="cpDrawerVisible" class="drawer-mask" @click="cpDrawerVisible = false" />
    </Transition>
    <Transition name="drawer-slide">
      <div v-if="cpDrawerVisible" class="drawer-panel" role="dialog" aria-label="编辑点位">
        <header class="drawer-header">
          <h3>{{ editingCheckpoint ? '编辑点位' : '新建点位' }}</h3>
          <button class="icon-btn" @click="cpDrawerVisible = false">✕</button>
        </header>
        <div class="drawer-body">
          <div class="form-row">
            <label class="form-label">名称 <span class="req">*</span></label>
            <input v-model="cpForm.name" class="form-input" placeholder="点位名称" />
          </div>
          <div class="form-row">
            <label class="form-label">编码 <span class="req">*</span></label>
            <input v-model="cpForm.code" class="form-input" placeholder="如 PT001"
                   :disabled="!!editingCheckpoint && editingCheckpoint.source_type === 'device'" />
          </div>
          <div class="form-row">
            <label class="form-label">区域</label>
            <input v-model="cpForm.region" class="form-input" placeholder="如 A区" />
          </div>
          <!-- 设备来源点位: device_id / beacon_uuid 只读 -->
          <template v-if="editingCheckpoint && editingCheckpoint.source_type === 'device'">
            <div class="form-row">
              <label class="form-label">设备 ID</label>
              <input :value="editingCheckpoint.device_id || '—'" class="form-input" disabled />
            </div>
            <div class="form-row">
              <label class="form-label">Beacon UUID</label>
              <input :value="editingCheckpoint.beacon_uuid || '—'" class="form-input" disabled />
            </div>
          </template>
          <!-- 新建点位 / 虚拟点位: 可选类型 -->
          <template v-if="!editingCheckpoint || editingCheckpoint.source_type !== 'device'">
            <div class="form-row">
              <label class="form-label">类型</label>
              <div class="radio-group">
                <label class="radio-label">
                  <input type="radio" v-model="cpForm.point_type" value="outdoor" />
                  室外
                </label>
                <label class="radio-label">
                  <input type="radio" v-model="cpForm.point_type" value="indoor" />
                  室内
                </label>
              </div>
            </div>
          </template>
          <div class="form-row">
            <label class="form-label">打卡半径 (m)</label>
            <input v-model.number="cpForm.radius" type="number" min="1" max="200"
                   class="form-input" style="width:100px" />
          </div>
          <div class="form-row">
            <label class="form-label">状态</label>
            <div class="radio-group">
              <label class="radio-label">
                <input type="radio" v-model="cpForm.status" value="enabled" />
                启用
              </label>
              <label class="radio-label">
                <input type="radio" v-model="cpForm.status" value="disabled" />
                停用
              </label>
            </div>
          </div>
        </div>
        <footer class="drawer-footer">
          <button class="ctrl ctrl-ghost" @click="cpDrawerVisible = false">取消</button>
          <button class="ctrl ctrl-primary" :disabled="cpSaving" @click="saveCheckpoint">
            {{ cpSaving ? '保存中…' : '保存' }}
          </button>
        </footer>
      </div>
    </Transition>
  </Teleport>

  <!-- 删除点位确认 -->
  <NfConfirm
    v-model:visible="cpDeleteVisible"
    title="删除点位"
    :message="cpDeleteTarget ? `确定要删除点位「${cpDeleteTarget.name}」吗？` : ''"
    confirm-text="确定删除"
    @confirm="doDeleteCheckpoint" />

  <!-- 删除路线确认 -->
  <NfConfirm
    v-model:visible="rtDeleteVisible"
    title="删除路线"
    :message="rtDeleteTarget ? `确定要删除路线「${rtDeleteTarget.name}」吗？` : ''"
    confirm-text="确定删除"
    @confirm="doDeleteRoute" />

  <!-- 路线地图编辑器 -->
  <PatrolMapEditor
    v-model:visible="routeEditorVisible"
    :route-id="editingRouteId"
    @saved="onRouteSaved" />

  <!-- 同步设备 dialog -->
  <SyncDevicesDialog
    v-model:visible="syncDialogVisible"
    @synced="onDevicesSynced" />

  <!-- Toast 通知 -->
  <NfToast
    v-model:visible="toast.visible"
    :message="toast.message"
    :type="toast.type" />
</template>

<script setup>
import { ref, reactive, computed, onMounted, watch } from 'vue'
import PageLayout from '../../components/PageLayout.vue'
import NfBreadcrumb from '../../components/NfBreadcrumb.vue'
import NfPagination from '../../components/NfPagination.vue'
import NfSelect from '../../components/NfSelect.vue'
import NfConfirm from '../../components/NfConfirm.vue'
import NfToast from '../../components/NfToast.vue'
import PatrolMapEditor from '../../components/patrol/PatrolMapEditor.vue'
import SyncDevicesDialog from '../../components/patrol/SyncDevicesDialog.vue'
import { patrolApi } from '../../api/patrol'

// ─── Toast ───────────────────────────────────────────────────────────────────
const toast = reactive({ visible: false, message: '', type: 'success' })
function showToast(message, type = 'success') {
  toast.message = message
  toast.type = type
  toast.visible = true
}

// ─── Active tab ──────────────────────────────────────────────────────────────
const activeTab = ref('checkpoints')
function switchTab(t) { activeTab.value = t }

// ─── Sync devices dialog ──────────────────────────────────────────────────────
const syncDialogVisible = ref(false)
async function onDevicesSynced() {
  await loadCheckpoints()
  showToast('设备同步完成', 'success')
}

// ─── Data ─────────────────────────────────────────────────────────────────────
const allCheckpoints = ref([])
const allRoutes = ref([])
const routeEditorVisible = ref(false)
const editingRouteId = ref(null)
const cpLoading = ref(false)
const rtLoading = ref(false)

async function loadCheckpoints() {
  cpLoading.value = true
  try { allCheckpoints.value = await patrolApi.checkpoints.list() }
  catch (e) { console.error('[PatrolLocations] loadCheckpoints', e) }
  finally { cpLoading.value = false }
}

async function loadRoutes() {
  rtLoading.value = true
  try { allRoutes.value = await patrolApi.routes.list() }
  catch (e) { console.error('[PatrolLocations] loadRoutes', e) }
  finally { rtLoading.value = false }
}

onMounted(() => {
  loadCheckpoints()
  loadRoutes()
})

// ─── 点位过滤 & 分页 ──────────────────────────────────────────────────────────
const cpFilters = reactive({ search: '', source_type: '', region: '', status: '' })
const cpPage = ref(1)
const cpPageSize = ref(15)
function resetCpPage() { cpPage.value = 1 }

const sourceTypeOptions = [
  { value: '', label: '全部来源' },
  { value: 'device', label: '设备' },
  { value: 'virtual', label: '虚拟' },
]

const regionOptions = computed(() => {
  const set = new Set()
  for (const cp of allCheckpoints.value) { if (cp.region) set.add(cp.region) }
  return [
    { value: '', label: '全部区域' },
    ...[...set].sort().map(r => ({ value: r, label: r })),
  ]
})

const statusOptions = [
  { value: '', label: '全部状态' },
  { value: 'enabled', label: '启用' },
  { value: 'disabled', label: '停用' },
]

const filteredCheckpoints = computed(() => {
  let list = allCheckpoints.value
  if (cpFilters.source_type) list = list.filter(cp => cp.source_type === cpFilters.source_type)
  if (cpFilters.region) list = list.filter(cp => cp.region === cpFilters.region)
  if (cpFilters.status) list = list.filter(cp => cp.status === cpFilters.status)
  const kw = cpFilters.search.trim().toLowerCase()
  if (kw) {
    list = list.filter(cp =>
      (cp.name || '').toLowerCase().includes(kw) ||
      (cp.code || '').toLowerCase().includes(kw)
    )
  }
  return list
})

const pagedCheckpoints = computed(() => {
  const start = (cpPage.value - 1) * cpPageSize.value
  return filteredCheckpoints.value.slice(start, start + cpPageSize.value)
})

watch(filteredCheckpoints, () => {
  const maxPage = Math.max(1, Math.ceil(filteredCheckpoints.value.length / cpPageSize.value))
  if (cpPage.value > maxPage) cpPage.value = 1
})

// ─── 路线过滤 & 分页 ──────────────────────────────────────────────────────────
const rtFilters = reactive({ search: '', status: '' })
const rtPage = ref(1)
const rtPageSize = ref(15)
function resetRtPage() { rtPage.value = 1 }

const filteredRoutes = computed(() => {
  let list = allRoutes.value
  if (rtFilters.status) list = list.filter(rt => rt.status === rtFilters.status)
  const kw = rtFilters.search.trim().toLowerCase()
  if (kw) list = list.filter(rt => (rt.name || '').toLowerCase().includes(kw))
  return list
})

const pagedRoutes = computed(() => {
  const start = (rtPage.value - 1) * rtPageSize.value
  return filteredRoutes.value.slice(start, start + rtPageSize.value)
})

watch(filteredRoutes, () => {
  const maxPage = Math.max(1, Math.ceil(filteredRoutes.value.length / rtPageSize.value))
  if (rtPage.value > maxPage) rtPage.value = 1
})

// ─── Map type label ───────────────────────────────────────────────────────────
function mapTypeLabel(t) {
  return { outdoor: '室外', indoor: '室内', indoor_outdoor: '室内外' }[t] || t || '—'
}

// ─── 点位抽屉 (新建 / 编辑) ───────────────────────────────────────────────────
const cpDrawerVisible = ref(false)
const editingCheckpoint = ref(null)
const cpSaving = ref(false)
const cpForm = reactive({
  name: '', code: '', region: '', point_type: 'outdoor', radius: 20, status: 'enabled',
})

function openCheckpointDrawer(cp) {
  editingCheckpoint.value = cp
  if (cp) {
    cpForm.name = cp.name || ''
    cpForm.code = cp.code || ''
    cpForm.region = cp.region || ''
    cpForm.point_type = cp.point_type || 'outdoor'
    cpForm.radius = cp.radius ?? 20
    cpForm.status = cp.status || 'enabled'
  } else {
    cpForm.name = ''
    cpForm.code = ''
    cpForm.region = ''
    cpForm.point_type = 'outdoor'
    cpForm.radius = 20
    cpForm.status = 'enabled'
  }
  cpDrawerVisible.value = true
}

async function saveCheckpoint() {
  if (!cpForm.name.trim()) { showToast('请填写名称', 'error'); return }
  if (!cpForm.code.trim()) { showToast('请填写编码', 'error'); return }
  cpSaving.value = true
  try {
    if (editingCheckpoint.value) {
      const patch = {
        name: cpForm.name,
        region: cpForm.region,
        radius: cpForm.radius,
        status: cpForm.status,
      }
      if (editingCheckpoint.value.source_type !== 'device') {
        patch.code = cpForm.code
        patch.point_type = cpForm.point_type
      }
      await patrolApi.checkpoints.update(editingCheckpoint.value.id, patch)
      showToast('点位已更新', 'success')
    } else {
      await patrolApi.checkpoints.create({
        name: cpForm.name,
        code: cpForm.code,
        region: cpForm.region,
        point_type: cpForm.point_type,
        source_type: 'virtual',
        map_type: cpForm.point_type === 'indoor' ? 'indoor_positioning' : 'outdoor_gps',
        radius: cpForm.radius,
        status: cpForm.status,
        device_id: null,
        beacon_uuid: '',
        latitude: null,
        longitude: null,
        floor_name: '',
        indoor_pos_x: null,
        indoor_pos_y: null,
      })
      showToast('点位已创建', 'success')
    }
    cpDrawerVisible.value = false
    await loadCheckpoints()
  } catch (e) {
    console.error('[PatrolLocations] saveCheckpoint', e)
    showToast('保存失败', 'error')
  } finally {
    cpSaving.value = false
  }
}

// ─── 删除点位 ─────────────────────────────────────────────────────────────────
const cpDeleteVisible = ref(false)
const cpDeleteTarget = ref(null)

function confirmDeleteCheckpoint(cp) {
  cpDeleteTarget.value = cp
  cpDeleteVisible.value = true
}

async function doDeleteCheckpoint() {
  const cp = cpDeleteTarget.value
  if (!cp) return
  try {
    const routes = await patrolApi.routes.list()
    const referenced = routes.some(rt =>
      (rt.points || []).some(p => p.checkpoint_id === cp.id)
    )
    if (referenced) {
      showToast('该点位已被路线引用，无法删除', 'error')
      cpDeleteTarget.value = null
      return
    }
    await patrolApi.checkpoints.remove(cp.id)
    showToast('点位已删除', 'success')
    cpDeleteTarget.value = null
    await loadCheckpoints()
  } catch (e) {
    console.error('[PatrolLocations] doDeleteCheckpoint', e)
    showToast('删除失败', 'error')
  }
}

// ─── 启停点位 ─────────────────────────────────────────────────────────────────
async function toggleCheckpointStatus(cp) {
  const next = cp.status === 'enabled' ? 'disabled' : 'enabled'
  try {
    await patrolApi.checkpoints.update(cp.id, { status: next })
    showToast(next === 'enabled' ? '已启用' : '已停用', 'success')
    await loadCheckpoints()
  } catch (e) {
    console.error('[PatrolLocations] toggleCheckpointStatus', e)
    showToast('操作失败', 'error')
  }
}

// ─── 路线编辑器 ───────────────────────────────────────────────────────────────
function openRouteEditor(route) {
  editingRouteId.value = route ? route.id : null
  routeEditorVisible.value = true
}

async function onRouteSaved() {
  showToast('路线已保存', 'success')
  routeEditorVisible.value = false
  await loadRoutes()
}

// ─── 删除路线 ─────────────────────────────────────────────────────────────────
const rtDeleteVisible = ref(false)
const rtDeleteTarget = ref(null)

function confirmDeleteRoute(rt) {
  rtDeleteTarget.value = rt
  rtDeleteVisible.value = true
}

async function doDeleteRoute() {
  const rt = rtDeleteTarget.value
  if (!rt) return
  try {
    const plans = await patrolApi.plans.list()
    const referenced = plans.some(pl => (pl.route_ids || []).includes(rt.id))
    if (referenced) {
      showToast('该路线已被计划引用，无法删除', 'error')
      rtDeleteTarget.value = null
      return
    }
    await patrolApi.routes.remove(rt.id)
    showToast('路线已删除', 'success')
    rtDeleteTarget.value = null
    await loadRoutes()
  } catch (e) {
    console.error('[PatrolLocations] doDeleteRoute', e)
    showToast('删除失败', 'error')
  }
}

// ─── 启停路线 ─────────────────────────────────────────────────────────────────
async function toggleRouteStatus(rt) {
  const next = rt.status === 'enabled' ? 'disabled' : 'enabled'
  try {
    await patrolApi.routes.update(rt.id, { status: next })
    showToast(next === 'enabled' ? '已启用' : '已停用', 'success')
    await loadRoutes()
  } catch (e) {
    console.error('[PatrolLocations] toggleRouteStatus', e)
    showToast('操作失败', 'error')
  }
}
</script>

<style scoped>
/* ─── Tab 头 ─────────────────────────────────────────────────────────────── */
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
.tab-btn.active .tab-num {
  background: var(--accent-soft, rgba(220, 38, 38, 0.1));
  color: var(--accent);
}
.tabs-actions {
  display: inline-flex; align-items: center; gap: 8px;
  margin-left: auto; padding: 4px 0 6px;
}

/* ─── 工具条 ─────────────────────────────────────────────────────────────── */
.toolbar {
  display: flex; align-items: flex-start; gap: 12px;
  flex-wrap: nowrap; margin-bottom: 8px;
}
.filters {
  flex: 1 1 auto; min-width: 0;
  display: flex; align-items: center; gap: 8px; flex-wrap: wrap;
}
.ctrl-wrap { position: relative; display: inline-flex; align-items: center; }

/* ─── Buttons ─────────────────────────────────────────────────────────────── */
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
.ctrl-ghost { background: transparent; }
.ctrl-secondary {
  background: var(--white); color: var(--text);
  border-color: var(--border); font-weight: 500;
}
.ctrl-secondary:hover { background: var(--surface); }
.ctrl-primary {
  background: var(--black); color: var(--bg);
  border-color: var(--black); font-weight: 600;
}
.ctrl-primary:hover { opacity: 0.85; background: var(--black); }
.ctrl:disabled { opacity: 0.5; cursor: not-allowed; }

/* ─── Table ───────────────────────────────────────────────────────────────── */
.table-wrap { width: 100%; }
.loc-tbl {
  width: 100%; border-collapse: separate; border-spacing: 0;
  font-size: 13px; font-family: var(--font-cn);
  background: var(--white);
}
.loc-tbl thead th {
  position: sticky; top: 0; z-index: 1;
  background: var(--surface);
  text-align: left; font-weight: 600;
  font-size: 12px; color: var(--text-3);
  letter-spacing: 0.3px;
  padding: 10px 10px;
  border-bottom: 1px solid var(--border-light);
  white-space: nowrap;
}
.loc-tbl tbody td {
  padding: 10px 10px;
  border-bottom: 1px solid var(--border-light);
  vertical-align: middle; color: var(--text);
  background: var(--white);
  white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}
.loc-tbl tbody tr.row-main:hover td { background: var(--surface-hover); }
.loc-tbl .state-cell {
  text-align: center; padding: 60px 10px;
  color: var(--text-3); font-size: 14px;
  background: var(--white);
}
.loc-tbl .col-ops { white-space: nowrap; overflow: visible; }

/* Column widths — checkpoints */
.col-seq    { width: 4%; }
.col-code   { width: 8%; }
.col-name   { width: 16%; }
.col-region { width: 8%; }
.col-source { width: 8%; }
.col-type   { width: 7%; }
.col-device { width: 14%; }
.col-status { width: 7%; }
.col-ops    { width: 14%; }

/* Column widths — routes */
.col-rt-name { width: 22%; }
.col-rt-pts  { width: 7%; }
.col-rt-dur  { width: 10%; }
.col-rt-map  { width: 10%; }

/* ─── Badges ──────────────────────────────────────────────────────────────── */
.src-badge {
  display: inline-flex; align-items: center; gap: 4px;
  padding: 2px 8px; border-radius: 12px;
  font-size: 11.5px; font-weight: 500;
}
.src-device  { background: #e0f2fe; color: #0369a1; }
.src-virtual { background: #f3e8fd; color: #7e22ce; }

.status-badge {
  display: inline-flex; align-items: center; gap: 5px;
  padding: 2px 9px; border-radius: 12px;
  font-size: 11.5px; font-weight: 550; white-space: nowrap;
}
.status-badge::before {
  content: ''; width: 6px; height: 6px; border-radius: 50%;
}
.status-badge.enabled  { background: var(--success-bg); color: var(--success); }
.status-badge.enabled::before  { background: var(--success); }
.status-badge.disabled { background: var(--surface); color: var(--text-3); }
.status-badge.disabled::before { background: var(--text-3); }

/* ─── Action links ────────────────────────────────────────────────────────── */
.action-link {
  font-size: 12.5px; font-weight: 500; color: var(--accent);
  cursor: pointer; padding: 4px 8px; border-radius: 4px;
  background: none; border: none; font-family: var(--font-cn);
  transition: all var(--duration) var(--ease);
}
.action-link:hover { background: var(--accent-bg); }
.action-link.danger { color: var(--danger); }
.action-link.danger:hover { background: var(--danger-bg); }
.muted { color: var(--text-3); }
.mono { font-family: var(--font-num, monospace); font-size: 12.5px; }

/* ─── NfSelect compact height 32px ───────────────────────────────────────── */
:deep(.nf-select.compact .nf-select-trigger) { height: 32px; }

/* ─── Right-slide drawer ──────────────────────────────────────────────────── */
.drawer-mask {
  position: fixed; inset: 0; background: rgba(0,0,0,0.35);
  backdrop-filter: blur(4px); z-index: 600;
}
.drawer-panel {
  position: fixed; top: 0; right: 0; bottom: 0;
  width: 400px; max-width: 92vw;
  background: var(--white);
  box-shadow: -4px 0 24px rgba(0,0,0,0.12);
  display: flex; flex-direction: column;
  z-index: 601; overflow: hidden;
}
.drawer-header {
  flex-shrink: 0;
  padding: 14px 20px; border-bottom: 1px solid var(--border-light);
  display: flex; justify-content: space-between; align-items: center;
}
.drawer-header h3 { font-size: 15px; font-weight: 600; }
.icon-btn {
  width: 28px; height: 28px; border: none; background: none;
  border-radius: 4px; cursor: pointer; font-size: 14px;
  display: flex; align-items: center; justify-content: center;
  color: var(--text-3);
}
.icon-btn:hover { background: var(--surface); }
.drawer-body { flex: 1; overflow-y: auto; padding: 20px; }
.drawer-footer {
  flex-shrink: 0; padding: 12px 20px;
  border-top: 1px solid var(--border-light);
  display: flex; justify-content: flex-end; gap: 8px;
  background: var(--white);
}

/* ─── Form ────────────────────────────────────────────────────────────────── */
.form-row { margin-bottom: 16px; }
.form-label {
  display: block; font-size: 12.5px; font-weight: 500;
  color: var(--text-3); margin-bottom: 6px;
}
.req { color: var(--danger); }
.form-input {
  width: 100%; height: 34px; padding: 0 10px;
  border: 1px solid var(--border); border-radius: var(--radius-sm);
  background: var(--white); color: var(--text);
  font-size: 13px; font-family: var(--font-cn);
  outline: none; box-sizing: border-box;
  transition: border-color var(--duration) var(--ease);
}
.form-input:focus { border-color: var(--accent); }
.form-input:disabled {
  background: var(--surface); color: var(--text-3); cursor: not-allowed;
}
.radio-group { display: flex; gap: 16px; }
.radio-label {
  display: inline-flex; align-items: center; gap: 6px;
  font-size: 13px; color: var(--text); cursor: pointer;
}

/* ─── Transitions ─────────────────────────────────────────────────────────── */
.fade-enter-active, .fade-leave-active { transition: opacity 0.2s ease; }
.fade-enter-from, .fade-leave-to { opacity: 0; }
.drawer-slide-enter-active, .drawer-slide-leave-active {
  transition: transform 0.25s ease;
}
.drawer-slide-enter-from, .drawer-slide-leave-to {
  transform: translateX(100%);
}
</style>
