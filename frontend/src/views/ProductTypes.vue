<template>
  <PageLayout>
    <!-- fixed top -->
    <template #top>
      <NfBreadcrumb :items="[{ label: 'NetFlex', to: '/' }, { label: '产品库' }]" />

      <!-- toolbar -->
      <div class="toolbar">
        <div class="filters">
          <span class="ctrl-wrap">
            <Search :size="14" class="ctrl-icon" />
            <input
              v-model="filters.search"
              class="ctrl ctrl-with-icon"
              placeholder="搜索产品名称 / 型号 / MN / 品牌"
              style="width:240px"
            />
          </span>

          <select class="ctrl" v-model="filters.product_type" @change="reload">
            <option value="">全部类型</option>
            <option v-for="t in typeOptions" :key="t" :value="t">{{ t }}</option>
          </select>

          <select class="ctrl" v-model="filters.brand" @change="reload">
            <option value="">全部品牌</option>
            <option v-for="b in brandOptions" :key="b" :value="b">{{ b }}</option>
          </select>

          <select class="ctrl" v-model="filters.source" @change="onLocalFilterChange">
            <option value="">全部来源</option>
            <option v-for="cap in capsOfGroup('source')" :key="cap.code" :value="cap.code">{{ cap.name }}</option>
          </select>

          <select class="ctrl" v-model="filters.ble" @change="onLocalFilterChange">
            <option value="">全部蓝牙</option>
            <option v-for="cap in capsOfGroup('ble')" :key="cap.code" :value="cap.code">{{ cap.name }}</option>
          </select>

          <select class="ctrl" v-model="filters.comm" @change="onLocalFilterChange">
            <option value="">全部通信</option>
            <option v-for="cap in capsOfGroup('comm')" :key="cap.code" :value="cap.code">{{ cap.name }}</option>
          </select>

          <select class="ctrl" v-model="filters.binding" @change="onLocalFilterChange">
            <option value="">全部绑定</option>
            <option v-for="cap in capsOfGroup('binding')" :key="cap.code" :value="cap.code">{{ cap.name }}</option>
          </select>

          <input
            v-model="filters.frequency_range"
            class="ctrl"
            placeholder="频率范围"
            style="width:120px"
            @input="debouncedReload"
          />

          <input
            v-model="filters.transmit_power"
            class="ctrl"
            placeholder="发射功率"
            style="width:100px"
            @input="debouncedReload"
          />

          <button class="ctrl ctrl-ghost" @click="resetFilters">
            <RotateCcw :size="14" />
            重置
          </button>
        </div>

        <button class="ctrl" @click="iconDrawerOpen = true" style="margin-right:8px">
          🎨 图标资源管理
        </button>
        <button class="ctrl ctrl-primary" @click="openCreate">
          <Plus :size="14" />
          新增产品
        </button>
      </div>
    </template>

    <!-- scrollable table area -->
    <div class="table-wrap">
      <table v-data-table="'product-types'" class="pt-tbl">
        <thead>
          <tr>
            <th class="col-seq">#</th>
            <th class="col-name">产品名称</th>
            <th class="col-freq">频率范围</th>
            <th class="col-power">发射功率</th>
            <th class="col-type">设备类型</th>
            <th class="col-brand">品牌</th>
            <th class="col-model">型号</th>
            <th class="col-mn">MN</th>
            <th class="col-cap-grp">来源</th>
            <th class="col-cap-grp">位置</th>
            <th class="col-cap-grp">蓝牙</th>
            <th class="col-cap-grp">通信</th>
            <th class="col-cap-grp">绑定</th>
            <th class="col-ops">操作</th>
          </tr>
        </thead>
        <tbody>
          <template v-if="loading">
            <tr><td colspan="14" class="state-cell">加载中…</td></tr>
          </template>
          <template v-else-if="!filteredTotal">
            <tr><td colspan="14" class="state-cell">
              <Package :size="32" style="opacity:0.4" />
              <p style="margin-top:8px">暂无产品数据</p>
            </td></tr>
          </template>
          <template v-else>
            <tr v-for="(p, i) in pagedItems" :key="p.id" class="row-main">
              <td class="col-seq num muted">{{ (page - 1) * pageSize + i + 1 }}</td>
              <td class="col-name"><strong>{{ p.name }}</strong></td>
              <td class="col-freq">{{ p.frequency_range || '—' }}</td>
              <td class="col-power">{{ p.transmit_power || '—' }}</td>
              <td class="col-type"><span class="type-badge">{{ p.product_type }}</span></td>
              <td class="col-brand">{{ p.brand || '—' }}</td>
              <td class="col-model">{{ p.model || '—' }}</td>
              <td class="col-mn num">{{ p.mn || '—' }}</td>
              <td class="col-cap-grp cap-cell">
                <template v-for="code in capsByGroup(p.capabilities, 'source')" :key="'src-'+code">
                  <span class="capability-chip cap-group-source">{{ getCapName(code) }}</span>
                </template>
                <span v-if="!capsByGroup(p.capabilities, 'source').length" class="muted">—</span>
              </td>
              <td class="col-cap-grp cap-cell">
                <template v-for="code in capsByGroup(p.capabilities, 'position')" :key="'pos-'+code">
                  <span class="capability-chip cap-group-position">{{ getCapName(code) }}</span>
                </template>
                <span v-if="!capsByGroup(p.capabilities, 'position').length" class="muted">—</span>
              </td>
              <td class="col-cap-grp cap-cell">
                <template v-for="code in capsByGroup(p.capabilities, 'ble')" :key="'ble-'+code">
                  <span class="capability-chip cap-group-ble">{{ getCapName(code) }}</span>
                </template>
                <span v-if="!capsByGroup(p.capabilities, 'ble').length" class="muted">—</span>
              </td>
              <td class="col-cap-grp cap-cell">
                <template v-for="code in capsByGroup(p.capabilities, 'comm')" :key="'comm-'+code">
                  <span class="capability-chip cap-group-comm">{{ getCapName(code) }}</span>
                </template>
                <span v-if="!capsByGroup(p.capabilities, 'comm').length" class="muted">—</span>
              </td>
              <td class="col-cap-grp cap-cell">
                <template v-for="code in capsByGroup(p.capabilities, 'binding')" :key="'bind-'+code">
                  <span class="capability-chip cap-group-binding">{{ getCapName(code) }}</span>
                </template>
                <span v-if="!capsByGroup(p.capabilities, 'binding').length" class="muted">—</span>
              </td>
              <td class="col-ops">
                <div class="ops-row">
                  <button
                    class="btn-icon-sm"
                    title="产品规格"
                    @click="showPopover(p, 'spec', $event)"
                  ><FileText :size="15" /></button>
                  <button
                    class="btn-icon-sm"
                    title="产品描述"
                    @click="showPopover(p, 'description', $event)"
                  ><Info :size="15" /></button>
                  <button
                    class="btn-icon-sm"
                    title="编辑"
                    @click="openEdit(p)"
                  ><Pencil :size="15" /></button>
                  <button
                    class="btn-icon-sm danger"
                    title="删除"
                    @click="confirmDelete(p)"
                  ><Trash2 :size="15" /></button>
                </div>
              </td>
            </tr>
          </template>
        </tbody>
      </table>
    </div>

    <!-- pagination -->
    <template #bottom>
      <NfPagination
        :total="filteredTotal"
        :page="page"
        :page-size="pageSize"
        @update:page="v => { page = v }"
        @update:page-size="v => { pageSize = v; page = 1 }"
      />
    </template>

    <!-- spec / description popover -->
    <div
      v-if="popover.visible"
      class="popover-wrap"
      :style="{ top: popover.y + 'px', left: popover.x + 'px' }"
      @click.stop
    >
      <div class="popover-header">
        <span>{{ popover.title }}</span>
        <button class="btn-icon-sm" @click="popover.visible = false"><X :size="14" /></button>
      </div>
      <div class="popover-body">{{ popover.text || '（无内容）' }}</div>
    </div>

    <!-- edit / create drawer -->
    <IconManagerDrawer v-model:visible="iconDrawerOpen" @changed="onIconResourceChanged" />
    <ProductTypeDrawer
      v-model:visible="drawerVisible"
      :editing="editingProduct"
      :cap-dict="capDict"
      :type-options="typeOptions"
      @saved="onSaved"
    />

    <!-- delete confirm -->
    <NfConfirm
      v-model:visible="deleteConfirmVisible"
      title="确认删除"
      :message="`确定要删除产品「${deletingProduct?.name}」吗？`"
      confirm-text="确定删除"
      @confirm="doDelete"
    />
  </PageLayout>
</template>

<script setup>
import { ref, reactive, computed, onMounted, onBeforeUnmount } from 'vue'
import { api } from '../api'
import {
  Plus, Search, X, Package,
  FileText, Info, Pencil, Trash2, RotateCcw,
} from 'lucide-vue-next'
import PageLayout from '../components/PageLayout.vue'
import NfBreadcrumb from '../components/NfBreadcrumb.vue'
import NfPagination from '../components/NfPagination.vue'
import NfConfirm from '../components/NfConfirm.vue'
import ProductTypeDrawer from '../components/ProductTypeDrawer.vue'
import IconManagerDrawer from '../components/IconManagerDrawer.vue'  // Sprint 0 R2: relocated from DeviceMapView

// state
const allItems = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(15)
const loading = ref(false)
const capDict = ref([])
// typeOptions / brandOptions 派生自 allItems (始终全量, 不被 filter 影响)
const typeOptions = computed(() =>
  [...new Set(allItems.value.map(p => p.product_type).filter(Boolean))].sort()
)
const brandOptions = computed(() =>
  [...new Set(allItems.value.map(p => p.brand).filter(Boolean))].sort()
)

// Sprint 0 R2: icon resource manager moved here from DeviceMapView
const iconDrawerOpen = ref(false)
async function onIconResourceChanged() {
  // reload product list so icon thumbnails refresh
  await reload()
}

const filters = reactive({
  product_type: '',
  brand: '',
  search: '',
  source: '',
  ble: '',
  comm: '',
  binding: '',
  frequency_range: '',
  transmit_power: '',
})

// drawer
const drawerVisible = ref(false)
const editingProduct = ref(null)

// delete
const deleteConfirmVisible = ref(false)
const deletingProduct = ref(null)

// popover
const popover = reactive({ visible: false, x: 0, y: 0, title: '', text: '' })

// front-end filter for frequency_range / transmit_power (backend does not support)
const displayItems = computed(() => {
  let items = allItems.value
  if (filters.product_type) items = items.filter(p => p.product_type === filters.product_type)
  if (filters.brand)        items = items.filter(p => p.brand === filters.brand)
  const kw = filters.search.trim().toLowerCase()
  if (kw) {
    items = items.filter(p =>
      (p.name || '').toLowerCase().includes(kw) ||
      (p.model || '').toLowerCase().includes(kw) ||
      (p.mn || '').toLowerCase().includes(kw) ||
      (p.brand || '').toLowerCase().includes(kw)
    )
  }
  const fr = filters.frequency_range.trim().toLowerCase()
  const tp = filters.transmit_power.trim().toLowerCase()
  if (fr) items = items.filter(p => (p.frequency_range || '').toLowerCase().includes(fr))
  if (tp) items = items.filter(p => (p.transmit_power || '').toLowerCase().includes(tp))
  // 4 维 capability 筛选 (前端过滤)
  for (const fkey of ['source', 'ble', 'comm', 'binding']) {
    const v = filters[fkey]
    if (v) items = items.filter(p => Array.isArray(p.capabilities) && p.capabilities.includes(v))
  }
  return items
})

// 真实分页 total (基于过滤后)
const filteredTotal = computed(() => displayItems.value.length)

// 当前页切片
const pagedItems = computed(() => {
  const start = (page.value - 1) * pageSize.value
  return displayItems.value.slice(start, start + pageSize.value)
})

// 工具: 按 group 取 capability 列表 (从 capDict)
function capsOfGroup(group) {
  return capDict.value.filter(c => c.group === group)
}
// 工具: 把某产品的 capability 数组按 group 过滤 (用于 4 列单独显示)
function capsByGroup(caps, group) {
  if (!Array.isArray(caps)) return []
  return caps.filter(c => getCapGroup(c) === group)
}
function onLocalFilterChange() {
  // 4 个 capability group + freq + power 都是前端过滤, 不需要 reload
  // displayItems computed 自动反应
}

// load
async function reload() {
  loading.value = true
  try {
    const params = new URLSearchParams()
    // product_type / brand 改前端过滤 (allItems 保持全量, 下拉选项才稳定)
    // Sprint A.9: 拉全量, 前端独立分页 + 筛选 (不跟后端 page 走)
    params.set('page_size', '9999')
    const data = await api.get('/api/product-types?' + params.toString())
    if (Array.isArray(data)) {
      allItems.value = data
    } else {
      allItems.value = data.items || []
    }
    total.value = allItems.value.length
  } catch (e) {
    console.error(e)
    allItems.value = []
  } finally {
    loading.value = false
  }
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

// drawer actions
function openCreate() {
  editingProduct.value = null
  drawerVisible.value = true
}

function openEdit(p) {
  editingProduct.value = p
  drawerVisible.value = true
}

function onSaved() {
  drawerVisible.value = false
  reload()
}

// delete
function confirmDelete(p) {
  deletingProduct.value = p
  deleteConfirmVisible.value = true
}

async function doDelete() {
  if (!deletingProduct.value) return
  try {
    await api.delete(`/api/product-types/${deletingProduct.value.id}`)
    reload()
  } catch (e) {
    alert(e.message || '删除失败')
  }
  deletingProduct.value = null
}

// popover
function showPopover(p, field, event) {
  const btn = event.currentTarget
  const rect = btn.getBoundingClientRect()
  popover.title = field === 'spec' ? '产品规格' : '产品描述'
  popover.text  = p[field] || ''
  popover.x = Math.min(rect.left + window.scrollX, window.innerWidth - 340)
  popover.y = rect.bottom + window.scrollY + 4
  popover.visible = true
  event.stopPropagation()
}

function closePopoverOnClick() { popover.visible = false }

// cap helpers
function getCapName(code) {
  const cap = capDict.value.find(c => c.code === code)
  return cap ? cap.name : code
}

function getCapGroup(code) {
  const cap = capDict.value.find(c => c.code === code)
  return cap ? cap.group : 'source'
}

onMounted(async () => {
  document.addEventListener('click', closePopoverOnClick)
  await reload()
  try { capDict.value = await api.get('/api/capabilities') }
  catch (e) { capDict.value = [] }
})

onBeforeUnmount(() => {
  document.removeEventListener('click', closePopoverOnClick)
})
</script>

<style scoped>
/* toolbar */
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

/* table */
.table-wrap {
  background: var(--white);
  border: 1px solid var(--border-light);
  border-radius: var(--radius-md);
  overflow: auto;
  min-height: 100%;
}
.pt-tbl {
  width: 100%;
  border-collapse: separate;
  border-spacing: 0;
  font-size: 13px;
}
.pt-tbl thead th {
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
.pt-tbl tbody td {
  padding: 10px 12px;
  border-bottom: 1px solid var(--border-light);
  vertical-align: middle;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.row-main:hover { background: var(--surface-hover); }

/* column widths */
.col-seq   { width: 46px; }
.col-name  { width: 180px; }
.col-freq  { width: 130px; }
.col-power { width: 90px; }
.col-type  { width: 90px; }
.col-brand { width: 90px; }
.col-model { width: 100px; }
.col-mn    { width: 100px; }
.col-cap   { width: 220px; white-space: normal !important; }
.col-cap-grp { width: 110px; white-space: normal !important; vertical-align: top; padding: 6px 8px !important; }
.col-cap-grp .capability-chip { display: inline-block; margin: 2px 4px 2px 0; max-width: 100%; }
.col-ops   { width: 120px; }

.num   { font-family: var(--font-num); }
.muted { color: var(--text-3); }

/* type badge */
.type-badge {
  display: inline-block; padding: 2px 8px; border-radius: 20px;
  font-size: 12px; font-weight: 500;
  background: var(--accent-bg); color: var(--accent);
}

/* capability chips */
.cap-cell { vertical-align: top; }
.capability-chip {
  display: inline-flex; align-items: center;
  padding: 3px 8px; border-radius: 12px;
  font-size: 11px; font-weight: 500; line-height: 1.2; white-space: nowrap;
}
.cap-group-source   { background: #f0f0f0; color: #555; }
.cap-group-position { background: #e8f0fe; color: #1a73e8; }
.cap-group-ble      { background: #f3e8fd; color: #8b22d9; }
.cap-group-comm     { background: #e6f4ea; color: #1e8e3e; }
.cap-group-binding  { background: #fef3e2; color: #e07b00; }

/* ops column */
.ops-row {
  display: flex; align-items: center; gap: 2px; justify-content: flex-end;
}
.btn-icon-sm {
  width: 28px; height: 28px; border: none; border-radius: var(--radius-sm);
  background: transparent; color: var(--text-3); cursor: pointer;
  display: flex; align-items: center; justify-content: center;
  transition: all var(--duration) var(--ease);
}
.btn-icon-sm:hover { background: var(--surface); color: var(--text); }
.btn-icon-sm.danger:hover { background: var(--danger-bg); color: var(--danger); }

/* popover */
.popover-wrap {
  position: fixed;
  z-index: 600;
  background: var(--white);
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  box-shadow: var(--shadow-dropdown);
  width: 320px;
  max-height: 240px;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}
.popover-header {
  display: flex; justify-content: space-between; align-items: center;
  padding: 10px 14px 8px;
  font-size: 13px; font-weight: 600; color: var(--text-2);
  border-bottom: 1px solid var(--border-light);
  flex-shrink: 0;
}
.popover-body {
  padding: 10px 14px;
  font-size: 13px; color: var(--text); line-height: 1.6;
  overflow-y: auto; white-space: pre-wrap; word-break: break-word;
}

/* empty state */
.state-cell {
  text-align: center !important;
  padding: 60px 20px !important;
  color: var(--text-3);
}
</style>
