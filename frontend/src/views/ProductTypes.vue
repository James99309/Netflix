<template>
  <div class="product-types-page">
    <div class="page-header">
      <h1 class="page-title">产品列表</h1>
      <button class="btn-primary" @click="openDialog()">
        <Plus :size="16" />
        新增产品
      </button>
    </div>

    <!-- Search Bar -->
    <div class="search-bar">
      <div class="search-input-wrap">
        <Search :size="16" class="search-icon" />
        <input
          v-model="searchQuery"
          type="text"
          class="search-input"
          placeholder="搜索产品名称/产品MN号/产品型号/产品品牌"
          @input="onSearch"
        />
      </div>
    </div>

    <!-- Type Tabs -->
    <div class="type-tabs">
      <button
        v-for="type in PRODUCT_TYPE_CATEGORIES"
        :key="type"
        class="type-tab"
        :class="{ active: activeTypeFilter === type }"
        @click="filterByType(type)"
      >
        {{ type }}<span class="tab-count num">{{ getTypeCount(type) }}</span>
      </button>
    </div>

    <!-- Data Table -->
    <div>
      <div class="table-header">
        <span>序号</span>
        <span>产品名称</span>
        <span>产品型号</span>
        <span>产品品牌</span>
        <span>产品MN</span>
        <span>设备类型</span>
        <span>能力</span>
        <span style="text-align:right">操作</span>
      </div>
      <div v-if="allProducts.length === 0" class="empty-state">
        <Package :size="48" style="opacity:0.4;margin-bottom:16px" />
        <p>暂无产品数据</p>
      </div>
      <div v-else>
        <div
          v-for="(p, i) in allProducts"
          :key="p.id"
          class="table-row"
        >
          <div class="table-cell num-col">{{ i + 1 }}</div>
          <div class="table-cell" style="font-weight:500">{{ p.name }}</div>
          <div class="table-cell">{{ p.model || '—' }}</div>
          <div class="table-cell">{{ p.brand || '—' }}</div>
          <div class="table-cell" style="font-family:var(--font-num)">{{ p.mn || '—' }}</div>
          <div class="table-cell"><span class="type-badge">{{ p.product_type }}</span></div>
          <div class="table-cell cap-cell">
            <template v-if="p.capabilities && p.capabilities.length">
              <span
                v-for="code in p.capabilities"
                :key="code"
                class="capability-chip"
                :class="'cap-group-' + getCapGroup(code)"
              >{{ getCapName(code) }}</span>
            </template>
            <span v-else class="text-muted">—</span>
          </div>
          <div class="table-cell table-actions">
            <button class="action-link" @click="openDialog(p)">编辑产品</button>
            <button class="action-link danger" @click="confirmDelete(p)">删除数据</button>
          </div>
        </div>
      </div>
    </div>

    <!-- Pagination -->
    <div class="pagination" v-if="allProducts.length > 0">
      <span class="pagination-info">共计 <span class="num">{{ allProducts.length }}</span> 条</span>
    </div>

    <!-- Dialog: Create/Edit Product -->
    <div class="dialog-mask" v-if="dialogVisible" @click.self="dialogVisible = false">
      <div class="dialog">
        <div class="dialog-header">
          <h3>{{ editingProduct ? '编辑产品' : '新增产品' }}</h3>
          <button class="btn-icon" @click="dialogVisible = false"><X :size="18" /></button>
        </div>
        <form @submit.prevent="handleSave" class="dialog-body">
          <div class="form-row">
            <label>产品类型</label>
            <NfSelect v-model="form.product_type" :options="productTypeOptions" />
          </div>
          <div class="form-row">
            <label>产品名称 <span class="required">*</span></label>
            <input v-model="form.name" class="form-input" placeholder="输入产品名称" />
          </div>
          <div class="form-row">
            <label>产品型号</label>
            <input v-model="form.model" class="form-input" placeholder="输入产品型号" />
          </div>
          <div class="form-row">
            <label>产品品牌</label>
            <input v-model="form.brand" class="form-input" placeholder="输入产品品牌" />
          </div>
          <div class="form-row">
            <label>产品MN</label>
            <input v-model="form.mn" class="form-input" placeholder="输入产品MN号" />
          </div>
          <div class="form-row">
            <label>产品规格</label>
            <textarea v-model="form.spec" class="form-textarea" rows="3" placeholder="输入产品规格"></textarea>
          </div>
          <div class="form-row">
            <label>产品描述</label>
            <textarea v-model="form.description" class="form-textarea" rows="3" placeholder="输入产品描述"></textarea>
          </div>

          <!-- Capabilities multi-select -->
          <div class="form-row" v-if="capDict.length">
            <label>能力 (capabilities)</label>
            <div class="cap-groups">
              <div
                v-for="group in capGroups"
                :key="group.key"
                class="cap-group-section"
              >
                <div class="cap-group-label">{{ group.label }}</div>
                <div class="cap-chips-row">
                  <span
                    v-for="cap in group.items"
                    :key="cap.code"
                    class="capability-chip cap-toggle"
                    :class="['cap-group-' + group.key, { 'cap-selected': form.capabilities.includes(cap.code) }]"
                    @click="toggleCap(cap.code)"
                  >{{ cap.name }}</span>
                </div>
              </div>
            </div>
          </div>

          <div class="dialog-footer">
            <button type="button" class="btn-secondary" @click="dialogVisible = false">取消</button>
            <button type="submit" class="btn-primary" :disabled="saving">{{ saving ? '提交中...' : '提交' }}</button>
          </div>
          <div class="form-error" v-if="formError">{{ formError }}</div>
        </form>
      </div>
    </div>

    <!-- Delete Confirm -->
    <NfConfirm
      v-model:visible="deleteConfirmVisible"
      title="确认删除"
      :message="`确定要删除产品「${deletingProduct?.name}」吗？`"
      confirm-text="确定删除"
      @confirm="doDelete"
    />
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { api } from '../api'
import { Plus, Search, X, Package } from 'lucide-vue-next'
import NfSelect from '../components/NfSelect.vue'
import NfConfirm from '../components/NfConfirm.vue'

const PRODUCT_TYPE_CATEGORIES = ['全部', '信道机', '近端机', '远端机', '对讲机', '智能座充']

const productTypeOptions = [
  { value: '信道机', label: '信道机' },
  { value: '近端机', label: '近端机' },
  { value: '远端机', label: '远端机' },
  { value: '对讲机', label: '对讲机' },
  { value: '智能座充', label: '智能座充' },
]

const CAP_GROUP_LABELS = {
  source: '数据来源',
  position: '位置',
  ble: '蓝牙',
  comm: '通信',
  binding: '绑定',
}

const allProducts = ref([])
const activeTypeFilter = ref('全部')
const searchQuery = ref('')
const dialogVisible = ref(false)
const editingProduct = ref(null)
const saving = ref(false)
const formError = ref('')
const capDict = ref([])

const form = ref({
  product_type: '信道机',
  name: '',
  model: '',
  brand: '',
  mn: '',
  spec: '',
  description: '',
  capabilities: [],
})

// Computed: group capDict by group key
const capGroups = computed(() => {
  const order = ['source', 'position', 'ble', 'comm', 'binding']
  return order
    .map(key => ({
      key,
      label: CAP_GROUP_LABELS[key] || key,
      items: capDict.value.filter(c => c.group === key),
    }))
    .filter(g => g.items.length > 0)
})

// Helpers: look up cap name / group from capDict
function getCapName(code) {
  const cap = capDict.value.find(c => c.code === code)
  return cap ? cap.name : code
}

function getCapGroup(code) {
  const cap = capDict.value.find(c => c.code === code)
  return cap ? cap.group : 'source'
}

function toggleCap(code) {
  const idx = form.value.capabilities.indexOf(code)
  if (idx === -1) {
    form.value.capabilities = [...form.value.capabilities, code]
  } else {
    form.value.capabilities = form.value.capabilities.filter(c => c !== code)
  }
}

// Search with debounce
let _searchTimer = null
function onSearch() {
  clearTimeout(_searchTimer)
  _searchTimer = setTimeout(() => {
    loadProducts()
  }, 300)
}

function getTypeCount(type) {
  if (type === '全部') return allProducts.value.length
  return allProducts.value.filter(p => p.product_type === type).length
}

function filterByType(type) {
  activeTypeFilter.value = type
  loadProducts()
}

async function loadProducts() {
  const params = new URLSearchParams()
  if (activeTypeFilter.value !== '全部') params.set('product_type', activeTypeFilter.value)
  if (searchQuery.value) params.set('q', searchQuery.value)
  const qs = params.toString()
  allProducts.value = await api.get(`/api/product-types${qs ? '?' + qs : ''}`)
}

function openDialog(product = null) {
  editingProduct.value = product
  formError.value = ''
  if (product) {
    form.value = {
      product_type: product.product_type,
      name: product.name,
      model: product.model || '',
      brand: product.brand || '',
      mn: product.mn || '',
      spec: product.spec || '',
      description: product.description || '',
      capabilities: Array.isArray(product.capabilities) ? [...product.capabilities] : [],
    }
  } else {
    form.value = {
      product_type: '信道机',
      name: '',
      model: '',
      brand: '',
      mn: '',
      spec: '',
      description: '',
      capabilities: [],
    }
  }
  dialogVisible.value = true
}

async function handleSave() {
  formError.value = ''
  const name = form.value.name.trim()
  if (!name) {
    formError.value = '请输入产品名称'
    return
  }

  saving.value = true
  try {
    const payload = {
      product_type: form.value.product_type,
      name,
      model: form.value.model.trim() || null,
      brand: form.value.brand.trim() || null,
      mn: form.value.mn.trim() || null,
      spec: form.value.spec.trim() || null,
      description: form.value.description.trim() || null,
      capabilities: form.value.capabilities,
    }

    if (editingProduct.value) {
      await api.put(`/api/product-types/${editingProduct.value.id}`, payload)
    } else {
      await api.post('/api/product-types', payload)
    }
    dialogVisible.value = false
    loadProducts()
  } catch (e) {
    formError.value = e.message || '操作失败'
  } finally {
    saving.value = false
  }
}

const deleteConfirmVisible = ref(false)
const deletingProduct = ref(null)

function confirmDelete(product) {
  deletingProduct.value = product
  deleteConfirmVisible.value = true
}

async function doDelete() {
  if (!deletingProduct.value) return
  try {
    await api.delete(`/api/product-types/${deletingProduct.value.id}`)
    loadProducts()
  } catch (e) {
    formError.value = e.message || '删除失败'
  }
  deletingProduct.value = null
}

onMounted(async () => {
  await loadProducts()
  try {
    capDict.value = await api.get('/api/capabilities')
  } catch (e) {
    capDict.value = []
  }
})
</script>

<style scoped>
.page-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 24px; }
.page-title { font-size: 28px; font-weight: 700; }

.btn-primary {
  display: flex; align-items: center; gap: 8px;
  padding: 10px 20px; border: none;
  border-radius: var(--radius-btn);
  background: var(--black); color: var(--bg);
  font-size: 14px; font-weight: 600; cursor: pointer;
  font-family: var(--font-cn);
  transition: all var(--duration) var(--ease);
}
.btn-primary:hover { opacity: 0.85; }
.btn-primary:disabled { opacity: 0.5; cursor: not-allowed; }

.btn-secondary {
  padding: 10px 20px; border: 1px solid var(--border);
  border-radius: var(--radius-btn);
  background: var(--white); color: var(--text);
  font-size: 14px; cursor: pointer;
  font-family: var(--font-cn);
  transition: all var(--duration) var(--ease);
}
.btn-secondary:hover { background: var(--surface); }

.btn-icon {
  width: 32px; height: 32px; border: none;
  border-radius: var(--radius-sm); background: transparent;
  color: var(--text-3); cursor: pointer;
  display: flex; align-items: center; justify-content: center;
  transition: all var(--duration) var(--ease);
}
.btn-icon:hover { background: var(--surface); color: var(--text); }

/* Search */
.search-bar { display: flex; align-items: center; gap: 12px; margin-bottom: 16px; }
.search-input-wrap { position: relative; flex: 1; max-width: 480px; }
.search-icon { position: absolute; left: 12px; top: 50%; transform: translateY(-50%); color: var(--text-3); }
.search-input {
  width: 100%; padding: 8px 12px 8px 36px; border: 1px solid var(--border);
  border-radius: var(--radius-sm); background: var(--bg); color: var(--text);
  font-size: 14px; outline: none; transition: border-color 0.2s;
  font-family: var(--font-cn);
}
.search-input:focus { border-color: var(--accent); }

/* Tabs */
.type-tabs {
  display: flex; gap: 4px; margin-bottom: 20px;
  border-bottom: 1px solid var(--border-light);
  padding-bottom: 0;
}
.type-tab {
  padding: 8px 18px; font-size: 14px; font-weight: 450;
  color: var(--text-3); background: none; border: none;
  cursor: pointer; position: relative; font-family: var(--font-cn);
  transition: color var(--duration) var(--ease);
  border-bottom: 2px solid transparent;
  margin-bottom: -1px;
}
.type-tab:hover { color: var(--text-2); }
.type-tab.active {
  color: var(--text); font-weight: 600;
  border-bottom-color: var(--accent);
}
.tab-count {
  font-size: 12px; font-family: var(--font-num);
  color: var(--text-3); margin-left: 4px;
}
.type-tab.active .tab-count { color: var(--accent); }

/* Table */
.table-header {
  display: grid;
  grid-template-columns: 60px 1.5fr 1fr 1fr 1fr 100px 1.2fr 140px;
  padding: 12px 16px;
  font-size: 12px; font-weight: 600;
  color: var(--text-3);
  letter-spacing: 0.3px;
  border-bottom: 1px solid var(--border);
}
.table-row {
  display: grid;
  grid-template-columns: 60px 1.5fr 1fr 1fr 1fr 100px 1.2fr 140px;
  align-items: center;
  padding: 14px 16px;
  border-bottom: 1px solid var(--border-light);
  transition: background var(--duration) var(--ease);
}
.table-row:hover { background: var(--surface-hover); }
.table-cell {
  font-size: 14px; color: var(--text);
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
}
.table-cell.num-col { font-family: var(--font-num); color: var(--text-3); }
.table-cell.cap-cell { white-space: normal; display: flex; flex-wrap: wrap; gap: 4px; align-items: center; }
.num { font-family: var(--font-num); }
.text-muted { color: var(--text-3); }

/* Type badge */
.type-badge {
  display: inline-block; padding: 2px 10px; border-radius: 20px;
  font-size: 12px; font-weight: 500;
  background: var(--accent-bg); color: var(--accent);
}

/* Capability chips */
.capability-chip {
  display: inline-flex; align-items: center;
  padding: 4px 10px; border-radius: 12px;
  font-size: 12px; font-weight: 500;
  line-height: 1.2; white-space: nowrap;
}
/* Group color palette */
.cap-group-source   { background: #f0f0f0; color: #555; }
.cap-group-position { background: #e8f0fe; color: #1a73e8; }
.cap-group-ble      { background: #f3e8fd; color: #8b22d9; }
.cap-group-comm     { background: #e6f4ea; color: #1e8e3e; }
.cap-group-binding  { background: #fef3e2; color: #e07b00; }

/* Toggle chip in form */
.cap-toggle {
  cursor: pointer;
  border: 1.5px solid transparent;
  transition: all 0.15s ease;
  user-select: none;
}
.cap-toggle:hover { filter: brightness(0.95); }
.cap-toggle.cap-selected {
  border-color: currentColor;
  box-shadow: 0 0 0 2px rgba(0,0,0,0.08);
  font-weight: 700;
}

/* Capability group sections in form */
.cap-groups { display: flex; flex-direction: column; gap: 12px; }
.cap-group-section { }
.cap-group-label {
  font-size: 12px; color: var(--text-3); font-weight: 600;
  margin-bottom: 6px; letter-spacing: 0.3px;
}
.cap-chips-row { display: flex; flex-wrap: wrap; gap: 6px; }

/* Table actions */
.table-actions {
  display: flex; align-items: center; gap: 4px;
  justify-content: flex-end;
  white-space: nowrap;
}
.action-link {
  font-size: 13px; font-weight: 500; color: var(--accent);
  cursor: pointer; padding: 4px 10px; border-radius: 6px;
  transition: all var(--duration) var(--ease);
  background: none; border: none; font-family: var(--font-cn);
}
.action-link:hover { background: var(--accent-bg); }
.action-link.danger { color: var(--danger); }
.action-link.danger:hover { background: var(--danger-bg); }

/* Empty state */
.empty-state {
  padding: 80px 20px; text-align: center;
  color: var(--text-3);
}
.empty-state p { font-size: 14px; }

/* Pagination */
.pagination {
  display: flex; align-items: center; justify-content: space-between;
  padding: 20px 16px 0;
}
.pagination-info { font-size: 13px; color: var(--text-3); }

/* Dialog */
.dialog-mask {
  position: fixed; inset: 0;
  background: rgba(0,0,0,0.3); backdrop-filter: blur(4px);
  display: flex; align-items: center; justify-content: center;
  z-index: 500;
}
.dialog {
  background: var(--white); border-radius: var(--radius-lg);
  box-shadow: var(--shadow-dropdown);
  width: 520px; max-height: 90vh; overflow-y: auto;
}
.dialog-header {
  display: flex; justify-content: space-between; align-items: center;
  padding: 20px 24px; border-bottom: 1px solid var(--border-light);
}
.dialog-header h3 { font-size: 18px; font-weight: 600; }
.dialog-body { padding: 24px; }
.dialog-footer { display: flex; justify-content: flex-end; gap: 12px; margin-top: 24px; }
.form-row { margin-bottom: 20px; }
.form-row label { display: block; font-size: 14px; font-weight: 500; color: var(--text-2); margin-bottom: 8px; }
.required { color: var(--danger); }
.form-row .form-input {
  width: 100%; height: 42px; padding: 0 14px;
  border: 1px solid var(--border); border-radius: var(--radius-md);
  background: var(--white); color: var(--text);
  font-size: 14px; font-family: var(--font-cn); outline: none;
  transition: border-color var(--duration) var(--ease);
}
.form-row .form-input:focus { border-color: var(--accent); box-shadow: 0 0 0 3px var(--accent-bg); }
.form-textarea {
  width: 100%; padding: 10px 14px;
  border: 1px solid var(--border); border-radius: var(--radius-md);
  font-size: 14px; font-family: var(--font-cn);
  color: var(--text); background: var(--white); outline: none;
  transition: border-color var(--duration) var(--ease);
  resize: vertical; line-height: 1.5;
}
.form-textarea:focus { border-color: var(--accent); box-shadow: 0 0 0 3px var(--accent-bg); }
.form-textarea::placeholder { color: var(--text-3); }
.form-error { margin-top: 12px; padding: 10px 14px; background: var(--danger-bg); color: var(--danger); font-size: 14px; border-radius: var(--radius-sm); }
</style>
