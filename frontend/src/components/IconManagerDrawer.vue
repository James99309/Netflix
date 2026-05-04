<!--
  IconManagerDrawer — 图标资源管理 (Sprint 1 Phase 2 / T9)

  入口: 设备地图首页右上角按钮
  3 Tab:
    1. 分类字典 IconCategory CRUD (用户可增减子类)
    2. 图标资源 IconAsset 上传管理 (按字典分组)
    3. 使用情况 (查 IconAsset → ProductType + BuildingMarker 引用数)
-->
<template>
  <Teleport to="body">
    <Transition name="drawer-fade">
      <div v-if="visible" class="drawer-mask" @click.self="close" />
    </Transition>
    <Transition name="drawer-slide">
      <aside v-if="visible" class="drawer-panel" role="dialog">
        <header class="drawer-header">
          <h3 class="drawer-title">🎨 图标资源管理</h3>
          <button class="btn-icon" @click="close" aria-label="关闭">
            <X :size="18" />
          </button>
        </header>

        <div class="drawer-tabs">
          <button :class="{active: activeTab === 'categories'}" @click="activeTab = 'categories'">
            分类字典
          </button>
          <button :class="{active: activeTab === 'assets'}" @click="activeTab = 'assets'">
            图标资源
          </button>
        </div>

        <div class="drawer-body">
          <!-- ============ Tab 1: 分类字典 ============ -->
          <section v-if="activeTab === 'categories'">
            <div class="tab-actions">
              <button class="btn-primary" @click="startNewCategory">
                <Plus :size="14" /> 新增分类
              </button>
            </div>

            <div v-if="showCategoryForm" class="form-card icon-form-modal">
              <div class="form-title">{{ editingCategory.id ? '编辑分类' : '新增分类' }}</div>
              <div class="form-row">
                <label>大类</label>
                <select v-model="editingCategory.category">
                  <option value="device">设备</option>
                  <option value="building_marker">建筑标识物</option>
                </select>
              </div>
              <div class="form-row">
                <label>子类标识</label>
                <input v-model="editingCategory.sub_category" readonly
                       :placeholder="editingCategory.id ? '' : '(根据中文名自动生成)'"
                       class="readonly-field" />
                <span class="hint-readonly">系统生成, 不可修改</span>
              </div>
              <div class="form-row">
                <label>中文名 <span class="required-mark">*</span></label>
                <input v-model="editingCategory.name" placeholder="应急救援" required />
              </div>
              <div class="form-row">
                <label>颜色</label>
                <input type="color" v-model="editingCategory.icon_color" />
                <span class="color-hex">{{ editingCategory.icon_color }}</span>
              </div>
              <div class="form-row">
                <label>排序</label>
                <input type="number" v-model.number="editingCategory.sort_order" placeholder="100" style="width:120px" />
              </div>
              <div class="form-actions">
                <button v-if="editingCategory.id" class="btn-danger-text" @click="deleteFromCategoryForm">删除</button>
                <button class="btn-secondary" @click="cancelCategoryForm">取消</button>
                <button class="btn-primary" @click="saveCategory">保存</button>
              </div>
            </div>

            <div v-if="loading" class="loading-hint">加载中...</div>
            <div v-else-if="loadError" class="error-hint">{{ loadError }}</div>
            <template v-else>
              <div v-for="group in groupedCategories" :key="group.label" class="cat-group">
                <div class="group-label">{{ group.label }} ({{ group.items.length }})</div>
                <div class="cat-list">
                  <div v-for="cat in group.items" :key="cat.id" class="cat-item" :class="{system: cat.is_system}">
                    <div class="cat-color-dot" :style="{background: cat.icon_color}" />
                    <div class="cat-info">
                      <div class="cat-name">{{ cat.name }}</div>
                      <div class="cat-key">{{ cat.sub_category }}</div>
                    </div>
                    <span class="tag-cat" :class="'tag-cat-' + cat.category">{{ catLabel(cat.category) }}</span>
                    <span v-if="cat.is_system" class="tag-lock" title="系统预置, 不可删除">🔒</span>
                    <div class="row-actions">
                      <button class="btn-icon-sm" @click="startEditCategory(cat)" title="编辑">
                        <Pencil :size="14" />
                      </button>
                      <button v-if="!cat.is_system" class="btn-icon-sm" @click="confirmDeleteCategory(cat)" title="删除">
                        <Trash2 :size="14" />
                      </button>
                    </div>
                  </div>
                </div>
              </div>
            </template>
          </section>

          <!-- ============ Tab 2: 图标资源 ============ -->
          <section v-if="activeTab === 'assets'">
            <div class="tab-actions">
              <button class="btn-primary" @click="startNewAsset">
                <Plus :size="14" /> 上传图标
              </button>
            </div>

            <div v-if="showAssetForm" class="form-card icon-form-modal">
              <div class="form-title">{{ editingAsset.id ? '编辑图标' : '上传图标' }}</div>
              <div class="form-row">
                <label>名称</label>
                <input v-model="editingAsset.name" placeholder="AED 急救箱" />
              </div>
              <div class="form-row">
                <label>分类</label>
                <select v-model.number="editingAsset.category_id">
                  <option v-for="cat in allCategories" :key="cat.id" :value="cat.id">
                    {{ catDisplayLabel(cat) }}
                  </option>
                </select>
              </div>
              <div class="form-row">
                <label>{{ editingAsset.id ? '替换文件' : '文件' }}</label>
                <input type="file" accept=".png,.svg,.jpg,.jpeg" @change="onFileChange" />
              </div>
              <div v-if="editingAsset.id && !selectedFile" class="form-row">
                <label></label>
                <span class="file-info" style="color:var(--text-3, #999);">未选则保留原文件</span>
              </div>
              <div v-if="selectedFile" class="form-row">
                <label></label>
                <span class="file-info">{{ selectedFile.name }} · {{ Math.round(selectedFile.size / 1024) }} KB</span>
              </div>
              <div class="form-row">
                <label>显示色</label>
                <input type="color" v-model="editingAsset.display_color" />
                <span class="color-hex">{{ editingAsset.display_color || '默认' }}</span>
              </div>

              <div class="form-row">
                <label>背景透明度</label>
                <input type="range" min="0" max="100" step="5" v-model.number="editingAsset.bg_opacity" class="opacity-slider" />
                <span class="opacity-val">{{ editingAsset.bg_opacity ?? 20 }}%</span>
                <span class="opacity-preview" :style="opacityPreviewStyle"></span>
              </div>

              <div v-if="isDeviceCategory" class="form-row form-row-pt">
                <label>关联产品</label>
                <div class="pt-singleselect">
                  <div class="pt-current">
                    <template v-if="selectedProductType">
                      <span class="pt-current-name">
                        {{ selectedProductType.product_type }} / {{ selectedProductType.name }}
                        <span v-if="selectedProductType.model" class="pt-current-model">({{ selectedProductType.model }})</span>
                      </span>
                      <button type="button" class="pt-clear" @click="selectPT(null)">清除</button>
                    </template>
                    <span v-else class="pt-empty">
                      未关联 (留空 = 此图标不关联产品库, 例如建筑标识)
                    </span>
                  </div>
                  <input v-model="ptSearch" placeholder="搜索产品类型..." class="pt-search" />
                  <div class="pt-options">
                    <div v-for="grp in groupedProductTypes" :key="grp.type" class="pt-group">
                      <div class="pt-group-header" @click="toggleGroup(grp.type)">
                        <span class="pt-group-toggle">{{ isGroupExpanded(grp.type) ? '▼' : '▶' }}</span>
                        <span class="pt-group-name">{{ grp.type }}</span>
                        <span class="pt-group-count">{{ grp.list.length }}</span>
                      </div>
                      <div v-if="isGroupExpanded(grp.type)" class="pt-group-items">
                        <div v-for="pt in grp.list" :key="pt.id"
                             class="pt-option" :class="{selected: editingAsset.product_type_id === pt.id}"
                             @click="selectPT(pt.id)">
                          <span class="pt-radio">{{ editingAsset.product_type_id === pt.id ? '●' : '○' }}</span>
                          <span class="pt-name">{{ pt.name }}</span>
                          <span class="pt-meta">{{ pt.model || '' }}{{ pt.brand ? ' · ' + pt.brand : '' }}</span>
                        </div>
                      </div>
                    </div>
                    <div v-if="groupedProductTypes.length === 0" class="pt-empty-list">
                      {{ ptSearch ? '无匹配' : '加载中...' }}
                    </div>
                  </div>
                </div>
              </div>

              <div class="form-row">
                <label>尺寸</label>
                <input type="number" v-model.number="editingAsset.width_px" style="width:80px" />
                <span style="color:var(--text-3)">×</span>
                <input type="number" v-model.number="editingAsset.height_px" style="width:80px" />
                <span style="color:var(--text-3)">px</span>
              </div>
              <div class="form-actions">
                <button v-if="editingAsset.id" class="btn-danger-text" @click="deleteFromAssetForm">删除</button>
                <button class="btn-secondary" @click="cancelAssetForm">取消</button>
                <button class="btn-primary" @click="saveAsset" :disabled="!editingAsset.id && !selectedFile">
                  {{ editingAsset.id ? '保存' : '上传' }}
                </button>
              </div>
            </div>

            <div v-if="loading" class="loading-hint">加载中...</div>
            <div v-else-if="loadError" class="error-hint">{{ loadError }}</div>
            <template v-else>
              <table class="asset-table">
                <colgroup>
                  <col style="width: 48px" />
                  <col />
                  <col style="width: 56px" />
                  <col style="width: 56px" />
                  <col style="width: 64px" />
                </colgroup>
                <thead>
                  <tr>
                    <th>图标</th>
                    <th @click="sortAssetsBy('name')" class="sortable">
                      名称<span v-if="assetSortBy === 'name'">{{ assetSortDir === 'asc' ? ' ▲' : ' ▼' }}</span>
                    </th>
                    <th @click="sortAssetsBy('file_format')" class="sortable">
                      格式<span v-if="assetSortBy === 'file_format'">{{ assetSortDir === 'asc' ? ' ▲' : ' ▼' }}</span>
                    </th>
                    <th @click="sortAssetsBy('usage')" class="sortable" title="被建筑标识物实例使用的数量">
                      使用<span v-if="assetSortBy === 'usage'">{{ assetSortDir === 'asc' ? ' ▲' : ' ▼' }}</span>
                    </th>
                    <th>操作</th>
                  </tr>
                </thead>
                <tbody>
                  <template v-for="group in groupedAssets" :key="group.cat_id">
                    <tr class="group-header-row">
                      <td colspan="5">
                        <span class="dot" :style="{background: group.icon_color}" />
                        {{ group.label }} <span class="g-count">({{ group.items.length }})</span>
                      </td>
                    </tr>
                    <tr v-for="asset in group.items" :key="asset.id"
                        class="asset-row" :class="{system: asset.is_system, inactive: !asset.is_active}">
                      <td><IconAssetThumb :asset="asset" :size="36" /></td>
                      <td class="td-name">
                        <span>{{ asset.name }}</span>
                        <span v-if="asset.is_system" class="row-badge sys" title="系统预置">🔒</span>
                        <span v-if="!asset.is_active" class="row-badge inact" title="已禁用">禁</span>
                      </td>
                      <td class="td-fmt"><span class="fmt-chip">{{ asset.file_format }}</span></td>
                      <td class="td-usage">
                        <span class="usage-num"
                              :title="`此图标在地图中被添加了 ${usageMap[asset.id]?.building_marker_count || 0} 个`">
                          {{ usageMap[asset.id]?.building_marker_count || 0 }}
                        </span>
                      </td>
                      <td class="td-actions">
                        <button class="btn-icon-sm" @click="startEditAsset(asset)" title="编辑">
                          <Pencil :size="12" />
                        </button>
                      </td>
                    </tr>
                  </template>
                  <tr v-if="groupedAssets.length === 0">
                    <td colspan="5" class="empty-row">暂无图标资源, 点 [上传新图标] 添加</td>
                  </tr>
                </tbody>
              </table>
            </template>
          </section>

        </div>
      </aside>
    </Transition>
  </Teleport>

  <Teleport to="body">
    <div v-if="showCategoryForm || showAssetForm" class="icon-form-mask" @click="closeFormFromMask"></div>
  </Teleport>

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
import { ref, computed, watch } from 'vue'
import { X, Plus, Pencil, Trash2 } from 'lucide-vue-next'
import { api } from '../api'
import IconAssetThumb from './IconAssetThumb.vue'
import NfConfirm from './NfConfirm.vue'
import NfToast from './NfToast.vue'

const props = defineProps({
  visible: { type: Boolean, default: false },
})
const emit = defineEmits(['update:visible', 'changed'])

const activeTab = ref('categories')
const loading = ref(false)
const loadError = ref('')

const allCategories = ref([])
const allAssets = ref([])
const usageMap = ref({})

// Tab 2 list 排序
const assetSortBy = ref('name')        // 'name' | 'file_format' | 'usage'
const assetSortDir = ref('asc')        // 'asc' | 'desc'

const showCategoryForm = ref(false)
const showAssetForm = ref(false)
const editingCategory = ref({})
const editingAsset = ref({})
const selectedFile = ref(null)

// ── Sprint 2.1: 删除 / 提示 dialog 状态 ──
const confirmDialog = ref({ visible: false, title: '', message: '', confirmText: '删除' })
const toast = ref({ visible: false, message: '', type: 'error' })
let _confirmAction = null

function showToast(message, type = 'error') {
  toast.value = { visible: true, message, type }
}

function showConfirmDialog({ title, message, confirmText = '删除', onConfirm }) {
  confirmDialog.value = { visible: true, title, message, confirmText }
  _confirmAction = onConfirm
}

function handleConfirmAction() {
  const fn = _confirmAction
  _confirmAction = null
  if (fn) fn()
}

// 子类标识 拼音预览 (debounced 300ms, create mode only)
let _slugPreviewTimer = null

// ── Computed ──
const groupedCategories = computed(() => {
  const groups = {
    device: { label: '设备类', items: [] },
    building_marker: { label: '建筑标识物', items: [] },
  }
  for (const c of allCategories.value) {
    if (groups[c.category]) groups[c.category].items.push(c)
  }
  return Object.values(groups).filter(g => g.items.length > 0)
})

const groupedAssets = computed(() => {
  const _sortKey = _assetSortKey
  const _dir = assetSortDir.value === 'desc' ? -1 : 1
  const map = {}
  for (const a of allAssets.value) {
    const cid = a.category_id
    if (!map[cid]) {
      const cat = allCategories.value.find(c => c.id === cid)
      map[cid] = {
        cat_id: cid,
        label: cat ? cat.name : `分类 ${cid}`,
        icon_color: cat?.icon_color || '#999',
        sort_order: cat?.sort_order || 999,
        items: [],
      }
    }
    map[cid].items.push(a)
  }
  return Object.values(map)
    .map(g => ({ ...g, items: [...g.items].sort((a, b) => {
      const ka = _sortKey(a); const kb = _sortKey(b)
      if (ka < kb) return -1 * _dir
      if (ka > kb) return 1 * _dir
      return 0
    })}))
    .sort((a, b) => a.sort_order - b.sort_order)
})

// ── Methods ──
async function loadAll() {
  loading.value = true
  loadError.value = ''
  try {
    const [cr, ar] = await Promise.all([
      api.get('/api/icon-categories'),
      api.get('/api/icon-assets'),
    ])
    // 项目 api.get() 直接返回 data, 不是 axios 的 response.data
    allCategories.value = (cr && cr.items) || []
    allAssets.value = (ar && ar.items) || []
  } catch (e) {
    loadError.value = '加载失败: ' + (e.message || '未知错误')
    allCategories.value = []
    allAssets.value = []
  } finally {
    loading.value = false
  }
}

function catDisplayLabel(c) {
  const labels = { device: '设备', building_marker: '标识' }
  return `${labels[c.category] || c.category} / ${c.name}`
}

function catLabel(category) {
  const labels = { device: '设备', building_marker: '标识' }
  return labels[category] || category
}

// Tab 2: 排序 + 批量选中 helpers
function sortAssetsBy(field) {
  if (assetSortBy.value === field) {
    assetSortDir.value = assetSortDir.value === 'asc' ? 'desc' : 'asc'
  } else {
    assetSortBy.value = field
    assetSortDir.value = 'asc'
  }
}

function _assetSortKey(a) {
  if (assetSortBy.value === 'usage') return usageMap.value[a.id]?.building_marker_count || 0
  if (assetSortBy.value === 'file_format') return (a.file_format || '').toLowerCase()
  return (a.name || '').toLowerCase()
}

// Categories
function startNewCategory() {
  editingCategory.value = {
    category: 'device',
    sub_category: '',
    name: '',
    icon_color: '#1976D2',
    sort_order: 100,
  }
  showCategoryForm.value = true
}
function startEditCategory(cat) {
  editingCategory.value = { ...cat }
  showCategoryForm.value = true
}

// Sprint 2.1: 中文名变化时 debounced 拉拼音 preview (仅 create mode)
watch(() => editingCategory.value.name, (name) => {
  if (editingCategory.value.id) return  // edit mode 锁死 sub_category
  if (!name) {
    editingCategory.value.sub_category = ''
    return
  }
  clearTimeout(_slugPreviewTimer)
  _slugPreviewTimer = setTimeout(async () => {
    try {
      const r = await api.get(`/api/icon-categories/preview-slug?name=${encodeURIComponent(name)}`)
      // 仅在 create mode + 仍然 anchor 当前 name 时才更新
      if (!editingCategory.value.id && editingCategory.value.name === name) {
        editingCategory.value.sub_category = r.sub_category || ''
      }
    } catch { /* silent */ }
  }, 300)
})
function cancelCategoryForm() {
  showCategoryForm.value = false
  editingCategory.value = {}
}

function closeFormFromMask() {
  // 点 mask = 取消当前打开的 form
  if (showCategoryForm.value) cancelCategoryForm()
  if (showAssetForm.value) cancelAssetForm()
}
async function saveCategory() {
  const c = editingCategory.value
  if (!c.category || !c.name) {
    showToast('请填写大类和中文名', 'error')
    return
  }
  try {
    if (c.id) {
      // edit: 后端锁死 sub_category, 传不传都不影响
      await api.put(`/api/icon-categories/${c.id}`, c)
    } else {
      // create: 后端按 name 自动生成 sub_category, 不必前端传
      await api.post('/api/icon-categories', { ...c, sub_category: undefined })
    }
    await loadAll()
    cancelCategoryForm()
    emit('changed')
    showToast('保存成功', 'success')
  } catch (e) {
    showToast('保存失败: ' + (e.message || e), 'error')
  }
}
async function confirmDeleteCategory(cat) {
  // 先查 usage — 有关联图标则仅提示, 不允许删
  let usage = { icon_asset_count: 0 }
  try {
    usage = await api.get(`/api/icon-categories/${cat.id}/usage`)
  } catch { /* fallback to delete-time check */ }

  if (usage.icon_asset_count > 0) {
    showConfirmDialog({
      title: '无法删除',
      message: `分类「${cat.name}」下有 ${usage.icon_asset_count} 个图标资源, 删除前请先迁移或删除这些图标.`,
      confirmText: '知道了',
      onConfirm: () => {},
    })
    return
  }

  showConfirmDialog({
    title: '确认删除分类',
    message: `确定删除分类「${cat.name}」吗?`,
    confirmText: '删除',
    onConfirm: async () => {
      try {
        await api.delete(`/api/icon-categories/${cat.id}`)
        await loadAll()
        emit('changed')
        showToast('已删除', 'success')
      } catch (e) {
        // 服务端兜底 (并发场景: 查 usage 时为空, 删时刚加了 asset)
        const msg = (e && e.data && e.data.message) || (e.message || e)
        showToast('删除失败: ' + msg, 'error')
      }
    },
  })
}

// Assets
function startNewAsset() {
  editingAsset.value = {
    name: '',
    category_id: allCategories.value[0]?.id || null,
    display_color: '',
    width_px: 32,
    height_px: 32,
    bg_opacity: 20,
    product_type_id: null,
  }
  selectedFile.value = null
  ptSearch.value = ''
  showAssetForm.value = true
  if (allProductTypes.value.length === 0) loadProductTypes()
}
function startEditAsset(asset) {
  editingAsset.value = { ...asset, product_type_id: null }
  selectedFile.value = null
  ptSearch.value = ''
  showAssetForm.value = true
  if (allProductTypes.value.length === 0) loadProductTypes()
  loadAssetLinkedPT(asset.id)
}
function cancelAssetForm() {
  showAssetForm.value = false
  editingAsset.value = {}
  selectedFile.value = null
}
function onFileChange(e) {
  selectedFile.value = e.target.files[0] || null
}
async function saveAsset() {
  const a = editingAsset.value
  if (!a.name || !a.category_id) {
    alert('名称和分类必填')
    return
  }
  try {
    if (a.id) {
      // 编辑模式: 如果选了新文件, 先替换文件 (PUT /replace-file)
      if (selectedFile.value) {
        const fd = new FormData()
        fd.append('file', selectedFile.value)
        await api.uploadPut(`/api/icon-assets/${a.id}/replace-file`, fd)
      }
      // 然后更新 metadata
      await api.put(`/api/icon-assets/${a.id}`, {
        name: a.name,
        category_id: a.category_id,
        display_color: a.display_color,
        width_px: a.width_px,
        height_px: a.height_px,
        bg_opacity: a.bg_opacity ?? 20,
        product_type_id: a.product_type_id ?? null,
      })
    } else {
      // 新建模式: multipart 一次提交
      if (!selectedFile.value) {
        alert('请选择文件')
        return
      }
      const fd = new FormData()
      fd.append('file', selectedFile.value)
      fd.append('name', a.name)
      fd.append('category_id', a.category_id)
      if (a.display_color) fd.append('display_color', a.display_color)
      fd.append('width_px', a.width_px || 32)
      fd.append('height_px', a.height_px || 32)
      fd.append('bg_opacity', a.bg_opacity ?? 20)
      if (a.product_type_id) {
        fd.append('product_type_id', String(a.product_type_id))
      }
      await api.upload('/api/icon-assets', fd)
    }
    await loadAll()
    cancelAssetForm()
    emit('changed')
  } catch (e) {
    alert('保存失败: ' + (e.message || e))
  }
}
async function confirmDeleteAsset(asset) {
  showConfirmDialog({
    title: '确认删除图标',
    message: `确定删除图标「${asset.name}」吗?\n注意: 若被产品类型或建筑标识物引用, 后端会拦截.`,
    confirmText: '删除',
    onConfirm: async () => {
      try {
        await api.delete(`/api/icon-assets/${asset.id}`)
        await loadAll()
        emit('changed')
        showToast('已删除', 'success')
      } catch (e) {
        const msg = (e && e.data && e.data.message) || (e.message || e)
        showToast('删除失败: ' + msg, 'error')
      }
    },
  })
}

// 编辑表单内 [删除] 按钮 handler — 复用 confirmDeleteAsset, 成功后关闭表单
async function deleteFromAssetForm() {
  const asset = editingAsset.value
  if (!asset || !asset.id) return
  showConfirmDialog({
    title: '确认删除图标',
    message: `确定删除图标「${asset.name}」吗?\n注意: 若被产品类型或建筑标识物引用, 后端会拦截.`,
    confirmText: '删除',
    onConfirm: async () => {
      try {
        await api.delete(`/api/icon-assets/${asset.id}`)
        await loadAll()
        cancelAssetForm()
        emit('changed')
        showToast('已删除', 'success')
      } catch (e) {
        const msg = (e && e.data && e.data.message) || (e.message || e)
        showToast('删除失败: ' + msg, 'error')
      }
    },
  })
}

// 编辑分类 表单内 [删除] handler
async function deleteFromCategoryForm() {
  const cat = editingCategory.value
  if (!cat || !cat.id) return
  // 复用现有 usage 检查
  let usage = { icon_asset_count: 0 }
  try {
    usage = await api.get(`/api/icon-categories/${cat.id}/usage`)
  } catch { /* fallback */ }
  if (usage.icon_asset_count > 0) {
    showConfirmDialog({
      title: '无法删除',
      message: `分类「${cat.name}」下有 ${usage.icon_asset_count} 个图标资源, 删除前请先迁移或删除这些图标.`,
      confirmText: '知道了',
      onConfirm: () => {},
    })
    return
  }
  showConfirmDialog({
    title: '确认删除分类',
    message: `确定删除分类「${cat.name}」吗?`,
    confirmText: '删除',
    onConfirm: async () => {
      try {
        await api.delete(`/api/icon-categories/${cat.id}`)
        await loadAll()
        cancelCategoryForm()
        emit('changed')
        showToast('已删除', 'success')
      } catch (e) {
        const msg = (e && e.data && e.data.message) || (e.message || e)
        showToast('删除失败: ' + msg, 'error')
      }
    },
  })
}

async function loadUsage(asset) {
  if (usageMap.value[asset.id]) return
  try {
    const r = await api.get(`/api/icon-assets/${asset.id}/usage`)
    usageMap.value = { ...usageMap.value, [asset.id]: r }
  } catch (e) {
    console.error('load usage failed:', e)
  }
}

function close() {
  emit('update:visible', false)
}

async function loadAllUsage() {
  // 进入 Tab 3 时批量并行拉取所有 IconAsset 的 usage
  const pending = allAssets.value.filter(a => !usageMap.value[a.id])
  if (pending.length === 0) return
  await Promise.all(pending.map(async (asset) => {
    try {
      const r = await api.get(`/api/icon-assets/${asset.id}/usage`)
      usageMap.value = { ...usageMap.value, [asset.id]: r }
    } catch (e) {
      // 单个失败不阻断, 静默
    }
  }))
}

// ── Lifecycle ──
watch(() => props.visible, async (v) => {
  if (v) {
    activeTab.value = 'categories'
    showCategoryForm.value = false
    showAssetForm.value = false
    editingCategory.value = {}
    editingAsset.value = {}
    selectedFile.value = null
    usageMap.value = {}
    await loadAll()
    // Tab 3 已合并入 Tab 2, usage 进抽屉就预拉
    if (allAssets.value.length > 0) loadAllUsage()
  }
})

// 切到 图标资源 Tab 时, 兜底拉缺失的 usage
watch(activeTab, async (newTab) => {
  if (newTab === 'assets' && allAssets.value.length > 0) {
    const need = allAssets.value.filter(a => !usageMap.value[a.id])
    if (need.length > 0) await loadAllUsage()
  }
})

// ── 关联产品类型 (单选) ──
const allProductTypes = ref([])
const ptSearch = ref('')

async function loadProductTypes() {
  try {
    const r = await api.get('/api/product-types')
    const items = Array.isArray(r) ? r : (r?.items || [])
    allProductTypes.value = items
  } catch (e) {
    allProductTypes.value = []
  }
}

const isDeviceCategory = computed(() => {
  if (!editingAsset.value.category_id) return false
  const cat = allCategories.value.find(c => c.id === editingAsset.value.category_id)
  return cat && cat.category === 'device'
})

const selectedProductType = computed(() => {
  const id = editingAsset.value.product_type_id
  if (!id) return null
  return allProductTypes.value.find(p => p.id === id) || null
})

const filteredProductTypes = computed(() => {
  const kw = ptSearch.value.trim().toLowerCase()
  if (!kw) return allProductTypes.value
  return allProductTypes.value.filter(pt => {
    const blob = (pt.name + ' ' + pt.product_type + ' ' + (pt.model||'') + ' ' + (pt.brand||'')).toLowerCase()
    return blob.includes(kw)
  })
})

// ── 按 product_type 分组 (默认折叠) ──
const groupedProductTypes = computed(() => {
  const groups = {}
  for (const pt of filteredProductTypes.value) {
    const key = pt.product_type || '其他'
    if (!groups[key]) groups[key] = []
    groups[key].push(pt)
  }
  return Object.entries(groups)
    .map(([type, list]) => ({ type, list }))
    .sort((a, b) => a.type.localeCompare(b.type, 'zh-CN'))
})

const expandedGroups = ref(new Set())
function toggleGroup(type) {
  const set = new Set(expandedGroups.value)
  if (set.has(type)) set.delete(type)
  else set.add(type)
  expandedGroups.value = set
}
function isGroupExpanded(type) {
  if (ptSearch.value.trim()) return true
  if (selectedProductType.value && selectedProductType.value.product_type === type) return true
  return expandedGroups.value.has(type)
}

function selectPT(ptId) {
  editingAsset.value.product_type_id = ptId
}

const opacityPreviewStyle = computed(() => {
  const op = editingAsset.value.bg_opacity ?? 20
  const v = Math.max(0, Math.min(100, Number(op)))
  const hex = Math.round((v / 100) * 255).toString(16).padStart(2, '0')
  const baseColor = editingAsset.value.display_color || '#1976D2'
  return {
    background: baseColor + hex,
    border: `1px solid ${baseColor}88`,
  }
})

async function loadAssetLinkedPT(assetId) {
  try {
    const r = await api.get(`/api/icon-assets/${assetId}/product-types`)
    const items = r?.items || []
    editingAsset.value.product_type_id = items.length > 0 ? items[0].id : null
  } catch (e) {
    editingAsset.value.product_type_id = null
  }
}
</script>

<style scoped>
/* 整体抽屉 ─ 对齐 ProductTypeDrawer 风格 */
.drawer-mask {
  position: fixed; inset: 0; background: rgba(0,0,0,0.3);
  backdrop-filter: blur(3px); z-index: 500;
}
.drawer-panel {
  position: fixed; top: 0; right: 0; bottom: 0;
  width: 540px; max-width: 100vw;
  background: var(--white); box-shadow: -2px 0 20px rgba(0,0,0,0.15);
  display: flex; flex-direction: column; z-index: 501;
}
.drawer-header {
  padding: 16px 20px; border-bottom: 1px solid var(--border-light);
  display: flex; justify-content: space-between; align-items: center;
  gap: 12px; flex-shrink: 0;
}
.drawer-title { font-size: 16px; font-weight: 600; margin: 0; }
.btn-icon {
  width: 32px; height: 32px; border: none; border-radius: var(--radius-sm);
  background: transparent; color: var(--text-3); cursor: pointer;
  display: flex; align-items: center; justify-content: center;
}
.btn-icon:hover { background: var(--surface); color: var(--text); }
.btn-icon-sm {
  width: 26px; height: 26px; border: none; border-radius: var(--radius-sm);
  background: transparent; color: var(--text-3); cursor: pointer;
  display: flex; align-items: center; justify-content: center;
}
.btn-icon-sm:hover { background: var(--surface); color: var(--primary, #1976D2); }

/* Tabs */
.drawer-tabs {
  display: flex; border-bottom: 1px solid var(--border-light); flex-shrink: 0;
}
.drawer-tabs button {
  flex: 1; padding: 12px; background: transparent; border: none;
  border-bottom: 2px solid transparent; cursor: pointer;
  color: var(--text-3); font-size: 14px;
}
.drawer-tabs button.active {
  color: var(--primary, #1976D2);
  border-bottom-color: var(--primary, #1976D2); font-weight: 500;
}

/* Body 滚动 */
.drawer-body {
  flex: 1; overflow-y: auto; padding: 16px 20px;
}

.tab-actions { margin-bottom: 14px; }

/* Buttons */
.btn-primary {
  display: inline-flex; align-items: center; gap: 6px;
  background: var(--primary, #1976D2); color: #fff; border: none;
  padding: 7px 14px; border-radius: var(--radius-sm); cursor: pointer;
  font-size: 13px;
}
.btn-primary:hover:not(:disabled) { background: var(--primary-dark, #1565C0); }
.btn-primary:disabled { opacity: 0.5; cursor: not-allowed; }
.btn-secondary {
  background: var(--surface, #f5f5f5); color: var(--text, #333);
  border: 1px solid var(--border-light, #ddd);
  padding: 7px 14px; border-radius: var(--radius-sm); cursor: pointer;
  font-size: 13px;
}
.btn-secondary:hover { background: var(--border-light, #eee); }

/* Form card */
.form-card {
  background: var(--surface, #fafafa); border: 1px solid var(--border-light, #e8e8e8);
  border-radius: var(--radius-md, 6px); padding: 14px; margin-bottom: 16px;
}
.form-title { font-weight: 500; margin-bottom: 12px; color: var(--text, #333); }
.form-row {
  display: flex; align-items: center; gap: 8px; margin-bottom: 10px;
}
.form-row label {
  width: 80px; flex-shrink: 0; color: var(--text-3, #666); font-size: 13px;
}
.form-row input:not([type=color]):not([type=file]):not([type=number]),
.form-row select {
  flex: 1; padding: 6px 10px;
  border: 1px solid var(--border-light, #ddd); border-radius: var(--radius-sm, 4px);
  font-size: 13px; background: #fff;
}
.form-row input[type=number] { padding: 6px 10px; border: 1px solid var(--border-light, #ddd); border-radius: var(--radius-sm, 4px); }
.color-hex { color: var(--text-3, #999); font-size: 12px; font-family: monospace; }
.file-info { color: var(--text-3, #666); font-size: 12px; }
.form-actions {
  display: flex; justify-content: flex-end; gap: 8px; margin-top: 14px;
}

/* Loading / error */
.loading-hint { color: var(--text-3, #999); font-size: 13px; padding: 20px 0; text-align: center; }
.error-hint { color: var(--danger, #c62828); font-size: 13px; padding: 12px; background: #ffebee; border-radius: 4px; }

/* Categories list */
.cat-group { margin-bottom: 16px; }
.group-label {
  font-weight: 500; color: var(--text-2, #555);
  margin-bottom: 8px; font-size: 13px;
  display: flex; align-items: center; gap: 6px;
}
.group-label .dot { width: 8px; height: 8px; border-radius: 50%; flex-shrink: 0; }
.cat-list { display: flex; flex-direction: column; gap: 6px; }
.cat-item {
  display: flex; align-items: center; gap: 10px;
  padding: 8px 12px; background: #fff;
  border: 1px solid var(--border-light, #e8e8e8); border-radius: var(--radius-sm, 4px);
}
.cat-item.system { background: var(--surface, #f8f8f8); }
.cat-color-dot {
  width: 14px; height: 14px; border-radius: 3px; flex-shrink: 0;
}
.cat-info { flex: 1; min-width: 0; }
.cat-name { font-size: 13px; color: var(--text, #333); }
.cat-key { font-size: 11px; color: var(--text-3, #999); font-family: monospace; }
.tag-cat {
  font-size: 10px; padding: 2px 8px; border-radius: 3px; flex-shrink: 0;
  font-weight: 500;
}
.tag-cat-device { background: rgba(25, 118, 210, 0.12); color: #1565C0; }
.tag-cat-building_marker { background: rgba(56, 142, 60, 0.12); color: #2E7D32; }
.tag-cat-system { background: rgba(97, 97, 97, 0.12); color: #616161; }
.tag-lock {
  font-size: 12px; flex-shrink: 0; cursor: help;
  filter: grayscale(0.4); opacity: 0.7;
}
.row-actions { display: flex; gap: 2px; }

/* Asset grid */
.asset-group { margin-bottom: 18px; }

/* Sprint 2.1+: Tab 2 list table */
.asset-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 12px;
  table-layout: fixed;
}
.asset-table thead th {
  font-weight: 600; color: var(--text-2, #555);
  font-size: 11px; text-align: left;
  padding: 6px 6px;
  border-bottom: 2px solid var(--border-light, #e0e0e0);
  background: var(--surface, #fafafa);
  user-select: none;
}
.asset-table thead th.sortable { cursor: pointer; }
.asset-table thead th.sortable:hover { background: var(--border-light, #f0f0f0); }
.asset-table tbody td { padding: 6px 6px; border-bottom: 1px solid var(--border-light, #f0f0f0); vertical-align: middle; }

.group-header-row td {
  background: var(--surface, #f7f7f7); font-weight: 500; color: var(--text-2, #555);
  font-size: 11px; padding: 6px 8px;
}
.group-header-row .dot {
  display: inline-block; width: 8px; height: 8px; border-radius: 50%;
  margin-right: 6px; vertical-align: middle;
}
.group-header-row .g-count { color: var(--text-3, #999); font-weight: normal; margin-left: 4px; }

.asset-row { transition: background 0.1s; }
.asset-row:hover { background: rgba(25, 118, 210, 0.04); }
.asset-row.system { background: var(--surface, #fafafa); }
.asset-row.inactive { opacity: 0.5; }

.td-name {
  color: var(--text, #333); font-weight: 500;
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
}
.td-name span:first-child { vertical-align: middle; }
.row-badge {
  display: inline-block; margin-left: 6px;
  font-size: 10px; padding: 1px 5px; border-radius: 8px;
  vertical-align: middle;
}
.row-badge.sys { background: var(--border-light, #e0e0e0); color: var(--text-3, #666); }
.row-badge.inact { background: var(--warning-bg, #fff3e0); color: var(--warning, #e65100); }

.fmt-chip {
  display: inline-block; padding: 1px 6px; border-radius: 3px;
  background: var(--border-light, #e0e0e0); color: var(--text-3, #666);
  font-size: 10px; text-transform: uppercase; font-weight: 500;
}
.td-fmt, .td-usage { text-align: center; }
.usage-num {
  font-size: 12px; color: var(--text, #333);
  font-variant-numeric: tabular-nums; cursor: help;
}
.td-actions { white-space: nowrap; }
.td-actions .btn-icon-sm { padding: 2px 4px; }

.empty-row {
  text-align: center; padding: 24px; color: var(--text-3, #999); font-size: 12px;
}


/* Transitions */
.drawer-fade-enter-active, .drawer-fade-leave-active { transition: opacity 0.2s; }
.drawer-fade-enter-from, .drawer-fade-leave-to { opacity: 0; }
.drawer-slide-enter-active, .drawer-slide-leave-active { transition: transform 0.25s ease; }
.drawer-slide-enter-from, .drawer-slide-leave-to { transform: translateX(100%); }

.form-row-pt { align-items: flex-start; }
.form-row-pt > label { padding-top: 6px; }
.pt-singleselect {
  flex: 1; border: 1px solid var(--border-light, #ddd); border-radius: 4px;
  background: #fff; overflow: hidden;
}
.pt-current {
  padding: 6px 10px; min-height: 36px;
  display: flex; align-items: center; gap: 6px;
  border-bottom: 1px solid var(--border-light, #eee); background: var(--surface, #fafafa);
}
.pt-current-name { font-size: 12px; color: var(--text, #333); flex: 1; }
.pt-current-model { color: var(--text-3, #999); font-size: 11px; margin-left: 4px; }
.pt-empty { color: var(--text-3, #999); font-size: 12px; flex: 1; }
.pt-clear {
  background: transparent; border: 1px solid var(--border-light, #ddd);
  color: var(--text-3, #666); padding: 2px 8px; border-radius: 3px;
  cursor: pointer; font-size: 11px; flex-shrink: 0;
}
.pt-clear:hover { color: var(--danger, #d32f2f); border-color: #d32f2f; }
.pt-search {
  width: 100%; padding: 5px 10px; font-size: 12px;
  border: none; border-bottom: 1px solid var(--border-light, #eee); background: #fff;
}
.pt-search:focus { outline: none; background: var(--surface, #fafafa); }
.pt-options { max-height: 180px; overflow-y: auto; padding: 4px 0; }
.pt-option {
  padding: 5px 10px; cursor: pointer; font-size: 12px;
  display: flex; align-items: center; gap: 6px;
}
.pt-option:hover { background: var(--surface, #f5f5f5); }
.pt-option.selected { background: rgba(25, 118, 210, 0.08); }
.pt-radio { width: 14px; color: var(--primary, #1976D2); font-size: 14px; line-height: 1; }
.pt-name { flex: 1; color: var(--text, #333); }
.pt-meta { color: var(--text-3, #999); font-size: 11px; }
.pt-empty-list { padding: 14px; text-align: center; color: var(--text-3, #999); font-size: 12px; }


.opacity-slider { flex: 1; max-width: 220px; accent-color: var(--primary, #1976D2); }
.opacity-val { color: var(--text-3, #666); font-size: 12px; font-variant-numeric: tabular-nums; min-width: 40px; }
.opacity-preview { width: 28px; height: 28px; border-radius: 50%; flex-shrink: 0; }

/* Issue 4: 产品分组折叠 */
.pt-group { border-bottom: 1px solid var(--border-1); }
.pt-group:last-child { border-bottom: none; }
.pt-group-header {
  display: flex; align-items: center; gap: 8px;
  padding: 8px 10px; cursor: pointer; user-select: none;
  background: var(--bg-2); font-size: 13px; font-weight: 500;
}
.pt-group-header:hover { background: var(--bg-3); }
.pt-group-toggle { width: 12px; color: var(--text-3); }
.pt-group-name { flex: 1; color: var(--text-1); }
.pt-group-count {
  font-size: 11px; color: var(--text-3);
  background: var(--bg-3); padding: 1px 6px; border-radius: 8px;
}
.pt-group-items { background: var(--bg-1); }

/* Sprint 2.1: 必填指示 + readonly field + hint */
.required-mark {
  color: var(--danger, #e53935);
  font-weight: 600;
  margin-left: 2px;
}
.readonly-field {
  background: var(--surface, #f5f5f5);
  color: var(--text-3, #888);
  cursor: not-allowed;
}
.hint-readonly {
  font-size: 11px;
  color: var(--text-3, #999);
  margin-left: 8px;
}


/* 编辑表单内 [删除] 文本红色按钮 (区别于主操作 btn-primary) */
.btn-danger-text {
  padding: 6px 14px;
  background: transparent;
  border: 1px solid var(--danger, #e53935);
  color: var(--danger, #e53935);
  border-radius: var(--radius-sm, 4px);
  cursor: pointer;
  font-size: 12px;
  margin-right: auto;
  transition: all 0.15s;
}
.btn-danger-text:hover {
  background: var(--danger, #e53935);
  color: #fff;
}


/* form-card → modal 浮窗 + mask backdrop (UX: 列表长时编辑表单始终可见) */
.icon-form-modal {
  position: fixed !important;
  top: 50% !important;
  left: 50% !important;
  transform: translate(-50%, -50%);
  z-index: 590;
  width: 460px;
  max-width: 92vw;
  max-height: 85vh;
  overflow-y: auto;
  background: var(--white, #fff);
  border: 1px solid var(--border, #ddd);
  border-radius: var(--radius-md, 6px);
  box-shadow: 0 12px 40px rgba(0, 0, 0, 0.18);
  padding: 18px 22px;
  margin: 0;
}
.icon-form-mask {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.3);
  backdrop-filter: blur(2px);
  z-index: 580;
}

</style>
