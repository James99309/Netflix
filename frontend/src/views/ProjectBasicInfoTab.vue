<!--
  项目信息 / 基本信息 Tab
  - 本地单项目: 从 /api/projects 取第一个项目, PATCH /api/projects/:id 保存
  - 地址通过高德 AMap.PlaceSearch 检索, 地图 marker 可拖动修正坐标
  - 三方单位 (建设/工程/运营) 用下拉选现有 WorkUnit, 支持内联"新建"弹窗
-->
<template>
  <div class="basic-tab">
    <div v-if="loading" class="muted center" style="padding:40px">加载中…</div>
    <div v-else-if="!project" class="muted center" style="padding:40px">
      尚未初始化项目 — 请先完成系统初始化
    </div>

    <template v-else>
      <!-- 概要行 -->
      <div class="info-banner">
        <Info :size="14" />
        本地部署, 系统只维护一个项目。基本信息与三方单位变更保存后立即生效。
      </div>

      <div class="layout">
        <!-- 左: 表单 -->
        <section class="panel panel-form">
          <div class="panel-title">项目基本信息</div>
          <div class="form-grid-2">
            <div class="form-row">
              <label>项目名称 <span class="req">*</span></label>
              <input v-model="form.name" class="ctrl ctrl-input" />
            </div>
            <div class="form-row">
              <label>项目编号</label>
              <input :value="form.code" class="ctrl ctrl-input" disabled />
            </div>
            <div class="form-row">
              <label>项目类型</label>
              <NfSelect v-model="form.type" :options="typeOptions" placeholder="请选择" />
            </div>
            <div class="form-row">
              <label>状态</label>
              <NfSelect v-model="form.status" :options="statusOptions" />
            </div>
          </div>
          <div class="form-row">
            <label>概况描述</label>
            <textarea v-model="form.description" class="ctrl ctrl-textarea" rows="3"
                      placeholder="项目概况, 建设规模, 服务范围等"></textarea>
          </div>

          <div class="panel-title sub">三方单位</div>
          <div class="unit-row" v-for="col in UNIT_COLUMNS" :key="col.key">
            <div class="unit-label">{{ col.label }}</div>
            <div class="unit-picker">
              <NfSelect v-model="form[col.key]" :options="unitOptions" placeholder="— 请选择 —" />
              <button class="ctrl ctrl-ghost" @click="openCreateUnit(col)">
                <Plus :size="13" /> 新建
              </button>
            </div>
            <div class="unit-detail" v-if="unitById(form[col.key])">
              <span><User :size="11" /> {{ unitById(form[col.key]).leader || '—' }}</span>
              <span><Phone :size="11" /> {{ unitById(form[col.key]).contact || '—' }}</span>
            </div>
          </div>

          <div class="panel-title sub">项目地址</div>
          <div class="addr-row">
            <input v-model="form.address" class="ctrl ctrl-input"
                   placeholder="输入关键字搜索地址, 如 上海虹桥会展中心"
                   @keyup.enter="searchAddress" />
            <button class="ctrl ctrl-primary" @click="searchAddress" :disabled="mapSearching">
              <Search :size="13" /> {{ mapSearching ? '搜索中…' : '定位' }}
            </button>
          </div>
          <div class="addr-coord">
            <span class="muted sm">经度</span>
            <input :value="form.location?.[0] || ''" class="ctrl ctrl-input"
                   @change="onLngChange" style="max-width:140px" />
            <span class="muted sm">纬度</span>
            <input :value="form.location?.[1] || ''" class="ctrl ctrl-input"
                   @change="onLatChange" style="max-width:140px" />
            <span class="muted sm" v-if="form.location">可拖动地图红色标记修正位置</span>
          </div>

          <div v-if="saveError" class="error-box">{{ saveError }}</div>
          <div class="actions">
            <button class="ctrl ctrl-ghost" @click="reload">重置</button>
            <button class="ctrl ctrl-primary" :disabled="saving" @click="save">
              <Save :size="13" /> {{ saving ? '保存中…' : '保存修改' }}
            </button>
          </div>
        </section>

        <!-- 右: 地图 -->
        <section class="panel panel-map">
          <div class="panel-title">地图位置</div>
          <div class="map-hint muted sm" v-if="!form.location">
            在左侧输入地址后点<strong>定位</strong>, 或手动填写经纬度
          </div>
          <div ref="mapEl" class="map-canvas"></div>
          <div class="panel-title sub">地址检索结果</div>
          <div v-if="!searchResults.length" class="muted sm">—</div>
          <ul v-else class="search-results">
            <li v-for="(r, i) in searchResults" :key="i" @click="pickResult(r)">
              <div class="sr-name">{{ r.name }}</div>
              <div class="sr-addr muted sm">{{ r.address || r.district || '' }}</div>
            </li>
          </ul>
        </section>
      </div>
    </template>

    <!-- 新建 WorkUnit 弹窗 -->
    <Teleport to="body">
      <div class="dialog-mask" v-if="unitDialog.visible" @click.self="unitDialog.visible = false">
        <div class="dialog">
          <div class="dialog-header">
            <h3>新建{{ unitDialog.label }}</h3>
            <button class="btn-icon" @click="unitDialog.visible = false"><X :size="16" /></button>
          </div>
          <div class="dialog-body">
            <div class="form-row">
              <label>单位名称 <span class="req">*</span></label>
              <input v-model="unitDialog.name" class="ctrl ctrl-input" />
            </div>
            <div class="form-row">
              <label>负责人</label>
              <input v-model="unitDialog.leader" class="ctrl ctrl-input" />
            </div>
            <div class="form-row">
              <label>联系方式</label>
              <input v-model="unitDialog.contact" class="ctrl ctrl-input" placeholder="手机 / 固话" />
            </div>
            <div class="form-row">
              <label>地址</label>
              <input v-model="unitDialog.address" class="ctrl ctrl-input" />
            </div>
            <div v-if="unitDialog.error" class="error-box">{{ unitDialog.error }}</div>
            <div class="actions">
              <button class="ctrl ctrl-ghost" @click="unitDialog.visible = false">取消</button>
              <button class="ctrl ctrl-primary" :disabled="unitDialog.saving" @click="createUnit">
                {{ unitDialog.saving ? '保存中…' : '保存' }}
              </button>
            </div>
          </div>
        </div>
      </div>
    </Teleport>

    <NfToast v-model:visible="toast.visible" :message="toast.msg" :type="toast.type" />
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, onBeforeUnmount, watch, nextTick } from 'vue'
import { Info, Plus, Search, X, Save, Phone, User } from 'lucide-vue-next'
import { api } from '../api'
import NfSelect from '../components/NfSelect.vue'
import NfToast from '../components/NfToast.vue'

const loading = ref(true)
const project = ref(null)
const saving = ref(false)
const saveError = ref('')
const toast = reactive({ visible: false, msg: '', type: 'success' })
function showToast(msg, type = 'success') { toast.msg = msg; toast.type = type; toast.visible = true }

// ── 枚举 ──
const typeOptions = [
  { value: 0, label: '未分类' },
  { value: 1, label: '会展中心' },
  { value: 2, label: '交通枢纽' },
  { value: 3, label: '酒店/商业' },
  { value: 4, label: '文化/展览' },
  { value: 5, label: '工业/园区' },
  { value: 6, label: '市政/民用' },
]
const statusOptions = [
  { value: 1, label: '启用' },
  { value: 0, label: '停用' },
]

const UNIT_COLUMNS = [
  { key: 'construction_unit_id', label: '建设单位' },
  { key: 'engineering_unit_id', label: '工程单位' },
  { key: 'operating_unit_id', label: '运营单位' },
]

// ── 数据 ──
const form = reactive({
  name: '', code: '', type: 0, status: 1, description: '',
  address: '', location: null,
  construction_unit_id: null, engineering_unit_id: null, operating_unit_id: null,
})
const workUnits = ref([])

const unitOptions = computed(() => [
  { value: null, label: '— 未指定 —' },
  ...workUnits.value.map(u => ({ value: u.id, label: u.name })),
])

function unitById(id) {
  if (!id) return null
  return workUnits.value.find(u => u.id === id) || null
}

// location 容错: 接受 [lng,lat] 或 [[lng,lat],...] (多边形)
function _coerceLocation(loc) {
  if (!Array.isArray(loc) || loc.length === 0) return null
  const first = loc[0]
  if (Array.isArray(first)) {
    // 多边形: 用顶点均值作为中心
    const n = loc.length
    const sum = loc.reduce((acc, p) => [acc[0] + (p[0] || 0), acc[1] + (p[1] || 0)], [0, 0])
    return [sum[0] / n, sum[1] / n]
  }
  return [Number(loc[0]) || 0, Number(loc[1]) || 0]
}

async function reload() {
  loading.value = true
  try {
    const res = await api.get('/api/projects')
    const list = Array.isArray(res) ? res : (res.items || [])
    project.value = list[0] || null
    if (project.value) {
      const p = project.value
      form.name = p.name || ''
      form.code = p.code || ''
      form.type = p.type || 0
      form.status = p.status ?? 1
      form.description = p.description || ''
      form.address = p.address || ''
      // location 历史上可能是: null / [lng,lat] (单点) / [[lng,lat],...] (多边形)
      // 新世界只维护单点, 老数据取第一个点作为中心
      form.location = _coerceLocation(p.location)
      form.construction_unit_id = p.construction_unit_id || null
      form.engineering_unit_id = p.engineering_unit_id || null
      form.operating_unit_id = p.operating_unit_id || null
    }
    workUnits.value = await api.get('/api/work_units')
    await nextTick()
    renderMap()
  } catch (e) {
    showToast(e.message || '加载失败', 'error')
  } finally {
    loading.value = false
  }
}

async function save() {
  if (!project.value) return
  saveError.value = ''
  saving.value = true
  try {
    const body = {
      name: form.name.trim(),
      type: form.type,
      status: form.status,
      description: form.description,
      address: form.address,
      location: form.location,
      construction_unit_id: form.construction_unit_id,
      engineering_unit_id: form.engineering_unit_id,
      operating_unit_id: form.operating_unit_id,
    }
    await api.put(`/api/projects/${project.value.id}`, body)
    showToast('已保存', 'success')
  } catch (e) {
    saveError.value = e.message || '保存失败'
  } finally {
    saving.value = false
  }
}

// ── 新建 WorkUnit 弹窗 ──
const unitDialog = reactive({
  visible: false, field: '', label: '', name: '', leader: '', contact: '', address: '',
  saving: false, error: '',
})
function openCreateUnit(col) {
  Object.assign(unitDialog, {
    visible: true, field: col.key, label: col.label,
    name: '', leader: '', contact: '', address: '',
    saving: false, error: '',
  })
}
async function createUnit() {
  unitDialog.error = ''
  unitDialog.saving = true
  try {
    if (!unitDialog.name.trim()) { unitDialog.error = '单位名称不能为空'; unitDialog.saving = false; return }
    // WorkUnit.type 枚举: 1 服务/工程 2 消防 3 运营, 建设单位不限制默认 0
    const typeMap = {
      construction_unit_id: 0,
      engineering_unit_id: 1,
      operating_unit_id: 3,
    }
    const body = {
      name: unitDialog.name.trim(),
      type: typeMap[unitDialog.field] ?? 0,
      leader: unitDialog.leader,
      contact: unitDialog.contact,
      address: unitDialog.address,
    }
    const unit = await api.post('/api/work_units', body)
    workUnits.value.push(unit)
    form[unitDialog.field] = unit.id
    unitDialog.visible = false
    showToast('单位已创建并关联', 'success')
  } catch (e) {
    unitDialog.error = e.message || '保存失败'
  } finally {
    unitDialog.saving = false
  }
}

// ── 高德地图 ──
const mapEl = ref(null)
let amap = null
let marker = null
const mapSearching = ref(false)
const searchResults = ref([])

function renderMap() {
  if (!mapEl.value || !window.AMap) return
  if (!amap) {
    amap = new window.AMap.Map(mapEl.value, {
      zoom: 12, center: form.location || [121.473701, 31.230416],
      viewMode: '2D',
    })
  }
  if (form.location) {
    if (!marker) {
      marker = new window.AMap.Marker({
        position: form.location,
        draggable: true,
        map: amap,
        icon: new window.AMap.Icon({
          size: new window.AMap.Size(28, 36),
          image: 'https://webapi.amap.com/theme/v1.3/markers/n/mark_r.png',
          imageSize: new window.AMap.Size(28, 36),
        }),
      })
      marker.on('dragend', (e) => {
        const lnglat = e.lnglat || marker.getPosition()
        form.location = [lnglat.getLng(), lnglat.getLat()]
      })
    } else {
      marker.setPosition(form.location)
    }
    amap.setCenter(form.location)
  } else if (marker) {
    marker.setMap(null)
    marker = null
  }
}

watch(() => form.location, () => renderMap())

async function searchAddress() {
  if (!form.address.trim()) { showToast('请先输入地址', 'error'); return }
  if (!window.AMap) { showToast('高德地图未加载', 'error'); return }
  mapSearching.value = true
  try {
    await new Promise((resolve) => {
      window.AMap.plugin('AMap.PlaceSearch', () => {
        const ps = new window.AMap.PlaceSearch({ city: '全国', pageSize: 8 })
        ps.search(form.address.trim(), (status, result) => {
          if (status === 'complete' && result && result.poiList && result.poiList.pois.length) {
            searchResults.value = result.poiList.pois
            pickResult(result.poiList.pois[0])  // 默认取第一个
          } else {
            searchResults.value = []
            showToast('未找到匹配地址', 'error')
          }
          resolve()
        })
      })
    })
  } finally {
    mapSearching.value = false
  }
}

function pickResult(poi) {
  if (!poi || !poi.location) return
  form.location = [poi.location.lng, poi.location.lat]
  // 保留用户输入的 address 字段 (让用户自主决定是否替换)
  if (poi.address || poi.district || poi.name) {
    const full = (poi.pname || '') + (poi.cityname || '') + (poi.adname || '') + (poi.address || '') + ' ' + poi.name
    if (!form.address || form.address.length < 6) form.address = full.trim()
  }
}

function onLngChange(e) {
  const v = parseFloat(e.target.value)
  if (!isNaN(v)) form.location = [v, form.location?.[1] || 0]
}
function onLatChange(e) {
  const v = parseFloat(e.target.value)
  if (!isNaN(v)) form.location = [form.location?.[0] || 0, v]
}

onMounted(reload)
onBeforeUnmount(() => {
  if (amap) { amap.destroy(); amap = null; marker = null }
})
</script>

<style scoped>
.basic-tab { padding: 0; }
.info-banner {
  display: flex; align-items: center; gap: 6px;
  padding: 9px 12px; margin-bottom: 14px;
  background: var(--accent-bg); color: var(--accent);
  font-size: 12px; border-radius: var(--radius-sm); line-height: 1.5;
}

.layout { display: grid; grid-template-columns: 1.1fr 1fr; gap: 16px; }
@media (max-width: 1100px) { .layout { grid-template-columns: 1fr; } }

.panel {
  background: var(--white); border: 1px solid var(--border-light);
  border-radius: var(--radius-md); padding: 16px 18px;
}
.panel-title {
  font-size: 13px; font-weight: 600; color: var(--text-2);
  margin-bottom: 14px; padding-bottom: 8px;
  border-bottom: 1px solid var(--border-light);
}
.panel-title.sub { margin-top: 14px; font-size: 12px; color: var(--text-3); }

.form-grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 10px 14px; }
.form-row { display: flex; flex-direction: column; gap: 5px; margin-bottom: 12px; }
.form-row label { font-size: 12px; font-weight: 500; color: var(--text-2); }
.req { color: var(--danger); }
.ctrl-input { width: 100%; }
.ctrl-textarea { height: auto; padding: 8px 10px; resize: vertical; width: 100%; min-height: 60px; }
:deep(.nf-select .nf-select-trigger) { height: 32px; }

.unit-row {
  display: grid; grid-template-columns: 80px 1fr; gap: 6px 12px;
  margin-bottom: 10px; align-items: center;
}
.unit-label { font-size: 12px; color: var(--text-2); font-weight: 500; }
.unit-picker { display: grid; grid-template-columns: 1fr auto; gap: 6px; align-items: center; }
.unit-detail {
  grid-column: 2; display: flex; gap: 14px; font-size: 11px; color: var(--text-3);
  padding-left: 2px; margin-top: -2px;
}
.unit-detail span { display: inline-flex; align-items: center; gap: 4px; }

.addr-row { display: grid; grid-template-columns: 1fr auto; gap: 8px; margin-bottom: 10px; }
.addr-coord { display: flex; gap: 8px; align-items: center; flex-wrap: wrap; margin-bottom: 10px; }

.actions { display: flex; gap: 10px; justify-content: flex-end; margin-top: 14px; }
.error-box {
  padding: 8px 12px; background: var(--danger-bg); color: var(--danger);
  font-size: 12px; border-radius: var(--radius-sm); margin-top: 8px;
}

.panel-map { display: flex; flex-direction: column; }
.map-hint { margin-bottom: 8px; }
.map-canvas {
  flex: 1; min-height: 320px; border-radius: var(--radius-sm);
  border: 1px solid var(--border-light); overflow: hidden;
}
.search-results {
  list-style: none; padding: 0; margin: 0;
  max-height: 160px; overflow-y: auto; border: 1px solid var(--border-light);
  border-radius: var(--radius-sm);
}
.search-results li {
  padding: 8px 10px; border-bottom: 1px solid var(--border-light);
  cursor: pointer; transition: background var(--duration) var(--ease);
}
.search-results li:last-child { border-bottom: none; }
.search-results li:hover { background: var(--surface); }
.sr-name { font-size: 13px; color: var(--text); }
.sr-addr { margin-top: 2px; }

.muted { color: var(--text-3); }
.sm { font-size: 11px; }
.center { text-align: center; }

/* Dialog */
.dialog-mask {
  position: fixed; inset: 0; background: rgba(0,0,0,0.3); backdrop-filter: blur(3px);
  display: flex; align-items: center; justify-content: center; z-index: 500;
}
.dialog {
  background: var(--white); border-radius: var(--radius-md);
  box-shadow: var(--shadow-dropdown); width: 440px; max-width: 92vw;
}
.dialog-header {
  display: flex; justify-content: space-between; align-items: center;
  padding: 14px 18px; border-bottom: 1px solid var(--border-light);
}
.dialog-header h3 { font-size: 15px; font-weight: 600; }
.dialog-body { padding: 16px 18px; }
.btn-icon {
  width: 28px; height: 28px; border: none; background: transparent;
  color: var(--text-3); cursor: pointer;
  border-radius: var(--radius-sm);
  display: inline-flex; align-items: center; justify-content: center;
}
.btn-icon:hover { background: var(--surface); color: var(--text); }
</style>
