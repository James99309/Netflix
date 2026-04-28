<!--
  PendingDevices.vue — 待确认设备 (Sprint C.2)
  - 列出 source=edge_pending 设备
  - 拉 /api/devices/<id>/match-suggestions 渲染推荐 chip
  - 点击推荐 → 选定 → 转正
  - 拒收按钮: 软删除
-->
<template>
  <PageLayout>
    <template #top>
      <NfBreadcrumb :items="[{ label: 'NetFlex', to: '/' }, { label: '待确认设备' }]" />
      <div class="toolbar">
        <div class="left">
          <span class="count-badge">
            <Inbox :size="16" />
            <span>待确认 <span class="num">{{ items.length }}</span> 台</span>
          </span>
        </div>
        <div class="right">
          <button class="ctrl ctrl-ghost" @click="reload">
            <RotateCcw :size="14" /> 刷新
          </button>
        </div>
      </div>
    </template>

    <div v-if="loading" class="state-empty">
      <p>加载中…</p>
    </div>
    <div v-else-if="!items.length" class="state-empty">
      <Inbox :size="48" style="opacity:0.4" />
      <p>暂无待确认设备</p>
      <p class="hint">网关上报的陌生设备会自动出现在这里, 等你做产品型号匹配后转正.</p>
    </div>

    <div v-else class="pending-list">
      <div v-for="d in items" :key="d.id" class="pending-card">
        <div class="card-row card-info">
          <div class="info-col main">
            <div class="info-label">设备名称</div>
            <div class="info-val main-val">{{ d.name }}</div>
          </div>
          <div class="info-col">
            <div class="info-label">设备类型</div>
            <div class="info-val">{{ d.type }}</div>
          </div>
          <div class="info-col">
            <div class="info-label">网关下发编码</div>
            <div class="info-val mono">{{ d.device_code || '—' }}</div>
          </div>
          <div class="info-col">
            <div class="info-label">MAC</div>
            <div class="info-val mono">{{ d.mac_address || '—' }}</div>
          </div>
          <div class="info-col">
            <div class="info-label">上报时间</div>
            <div class="info-val">{{ formatTime(d.last_seen_at) || '—' }}</div>
          </div>
        </div>

        <div class="card-row card-match">
          <div class="match-label">
            <Sparkles :size="14" />
            <span>智能推荐型号</span>
          </div>
          <div class="match-chips">
            <template v-if="matches[d.id]?.loading">
              <span class="muted">推荐中…</span>
            </template>
            <template v-else-if="matches[d.id]?.suggestions?.length">
              <button
                v-for="pt in matches[d.id].suggestions"
                :key="pt.id"
                class="suggest-chip"
                :class="{ active: selected[d.id] === pt.id }"
                @click="selected[d.id] = pt.id"
                :title="pt.spec || ''"
              >
                <Check v-if="selected[d.id] === pt.id" :size="12" />
                {{ pt.name }}<span class="model-suf" v-if="pt.model">·{{ pt.model }}</span>
              </button>
              <button
                class="suggest-chip more"
                @click="openManualPicker(d)"
                title="从全部产品中手动选择"
              >
                <Search :size="12" /> 手选其他
              </button>
            </template>
            <template v-else>
              <span class="muted">无匹配建议, 请</span>
              <button class="suggest-chip" @click="openManualPicker(d)">
                <Search :size="12" /> 手选型号
              </button>
            </template>
          </div>
        </div>

        <div class="card-row card-actions">
          <span v-if="errors[d.id]" class="row-error">{{ errors[d.id] }}</span>
          <button
            class="ctrl ctrl-primary"
            :disabled="!selected[d.id] || saving[d.id]"
            @click="doConfirm(d)"
          >
            <Check :size="14" />
            {{ saving[d.id] ? '转正中…' : '转正' }}
          </button>
          <button
            class="ctrl ctrl-danger"
            :disabled="saving[d.id]"
            @click="doReject(d)"
          >
            <X :size="14" /> 拒收
          </button>
        </div>
      </div>
    </div>

    <!-- 手选型号 simple modal -->
    <Teleport to="body">
      <Transition name="drawer-fade">
        <div v-if="manualPicker.visible" class="picker-mask" @click.self="closeManualPicker">
          <div class="picker-panel">
            <div class="picker-header">
              <h3>手选产品型号 — {{ manualPicker.device?.name }}</h3>
              <button class="btn-icon" @click="closeManualPicker"><X :size="18" /></button>
            </div>
            <div class="picker-search">
              <Search :size="14" />
              <input v-model="manualPicker.kw" placeholder="搜索 名称 / 型号 / 品牌" />
            </div>
            <div class="picker-list">
              <div
                v-for="pt in manualPickerFiltered"
                :key="pt.id"
                class="pick-item"
                :class="{ active: manualPicker.selectedId === pt.id }"
                @click="manualPicker.selectedId = pt.id"
              >
                <div class="pick-main">{{ pt.name }}</div>
                <div class="pick-meta">
                  <span>{{ pt.product_type }}</span>
                  <span v-if="pt.model">{{ pt.model }}</span>
                  <span v-if="pt.brand">{{ pt.brand }}</span>
                </div>
              </div>
            </div>
            <div class="picker-footer">
              <button class="ctrl ctrl-ghost" @click="closeManualPicker">取消</button>
              <button
                class="ctrl ctrl-primary"
                :disabled="!manualPicker.selectedId"
                @click="applyManualPick"
              >确认选择</button>
            </div>
          </div>
        </div>
      </Transition>
    </Teleport>
  </PageLayout>
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { Inbox, Sparkles, Check, X, RotateCcw, Search } from 'lucide-vue-next'
import { api } from '../api'
import PageLayout from '../components/PageLayout.vue'
import NfBreadcrumb from '../components/NfBreadcrumb.vue'

const items   = ref([])
const matches = reactive({})  // { devId: { loading, suggestions } }
const selected = reactive({}) // { devId: pt_id }
const saving   = reactive({}) // { devId: bool }
const errors   = reactive({}) // { devId: string }
const loading  = ref(false)
const allProductTypes = ref([])

async function reload() {
  loading.value = true
  try {
    const data = await api.get('/api/devices/pending')
    items.value = Array.isArray(data) ? data : (data.items || [])
    // 并发拉取每台的推荐
    items.value.forEach(d => loadMatch(d.id))
  } catch (e) {
    console.error(e)
    items.value = []
  } finally {
    loading.value = false
  }
}

async function loadMatch(did) {
  matches[did] = { loading: true, suggestions: [] }
  try {
    const r = await api.get(`/api/devices/${did}/match-suggestions`)
    matches[did] = { loading: false, suggestions: r.suggestions || [] }
    // 自动预选第一个
    if (!selected[did] && r.suggestions?.length) {
      selected[did] = r.suggestions[0].id
    }
  } catch (e) {
    matches[did] = { loading: false, suggestions: [] }
  }
}

async function doConfirm(d) {
  errors[d.id] = ''
  if (!selected[d.id]) {
    errors[d.id] = '请先选择产品型号'
    return
  }
  saving[d.id] = true
  try {
    await api.post(`/api/devices/${d.id}/confirm`, {
      product_type_id: selected[d.id],
    })
    items.value = items.value.filter(x => x.id !== d.id)
    delete matches[d.id]
    delete selected[d.id]
  } catch (e) {
    errors[d.id] = e.message || '转正失败'
  } finally {
    saving[d.id] = false
  }
}

async function doReject(d) {
  if (!confirm(`确定拒收"${d.name}"? 该设备会被软删除`)) return
  saving[d.id] = true
  try {
    await api.post(`/api/devices/${d.id}/reject`)
    items.value = items.value.filter(x => x.id !== d.id)
  } catch (e) {
    errors[d.id] = e.message || '拒收失败'
  } finally {
    saving[d.id] = false
  }
}

function formatTime(iso) {
  if (!iso) return ''
  const d = new Date(iso)
  if (isNaN(d.getTime())) return ''
  const pad = n => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth()+1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`
}

// === 手选 picker ===
const manualPicker = reactive({
  visible: false,
  device: null,
  kw: '',
  selectedId: null,
})

const manualPickerFiltered = computed(() => {
  const kw = (manualPicker.kw || '').trim().toLowerCase()
  let list = allProductTypes.value
  // 优先同类型
  if (manualPicker.device?.type) {
    const sameType = list.filter(p => p.product_type === manualPicker.device.type)
    list = [...sameType, ...list.filter(p => p.product_type !== manualPicker.device.type)]
  }
  if (kw) {
    list = list.filter(p =>
      (p.name || '').toLowerCase().includes(kw) ||
      (p.model || '').toLowerCase().includes(kw) ||
      (p.brand || '').toLowerCase().includes(kw)
    )
  }
  return list.slice(0, 50)  // 防止单次渲染过多
})

async function openManualPicker(d) {
  manualPicker.device = d
  manualPicker.kw = ''
  manualPicker.selectedId = selected[d.id] || null
  manualPicker.visible = true
  if (!allProductTypes.value.length) {
    try {
      const data = await api.get('/api/product-types?page_size=9999')
      allProductTypes.value = Array.isArray(data) ? data : (data.items || [])
    } catch { allProductTypes.value = [] }
  }
}

function closeManualPicker() {
  manualPicker.visible = false
  manualPicker.device = null
}

function applyManualPick() {
  if (manualPicker.device && manualPicker.selectedId) {
    selected[manualPicker.device.id] = manualPicker.selectedId
    // 把所选放到 suggestions 头部, 让用户能看到选中态
    const pt = allProductTypes.value.find(p => p.id === manualPicker.selectedId)
    if (pt && matches[manualPicker.device.id]) {
      const sugg = matches[manualPicker.device.id].suggestions || []
      if (!sugg.find(x => x.id === pt.id)) {
        matches[manualPicker.device.id].suggestions = [pt, ...sugg]
      }
    }
  }
  closeManualPicker()
}

onMounted(reload)
</script>

<style scoped>
.toolbar {
  display: flex; justify-content: space-between; align-items: center;
  padding: 8px 0;
}
.toolbar .left, .toolbar .right { display: flex; gap: 8px; align-items: center; }
.count-badge {
  display: inline-flex; align-items: center; gap: 6px;
  padding: 6px 12px; background: var(--surface); border-radius: var(--radius-sm);
  font-size: 14px; font-weight: 500;
}
.count-badge .num { color: var(--primary); font-weight: 600; }

.state-empty {
  padding: 80px 20px; text-align: center; color: var(--text-3);
  display: flex; flex-direction: column; align-items: center; gap: 12px;
}
.state-empty .hint { font-size: 13px; max-width: 400px; }

.pending-list {
  display: flex; flex-direction: column; gap: 12px;
  padding: 12px 0;
}
.pending-card {
  background: var(--white); border: 1px solid var(--border-light);
  border-radius: var(--radius); padding: 16px;
  display: flex; flex-direction: column; gap: 12px;
  box-shadow: 0 1px 2px rgba(0,0,0,0.03);
}

.card-row { display: flex; gap: 16px; align-items: flex-start; flex-wrap: wrap; }

.card-info { padding-bottom: 12px; border-bottom: 1px dashed var(--border-light); }
.info-col { min-width: 120px; }
.info-col.main { min-width: 200px; flex: 1; }
.info-label { font-size: 11px; color: var(--text-3); margin-bottom: 4px; }
.info-val { font-size: 14px; color: var(--text); }
.main-val { font-weight: 600; font-size: 16px; }
.mono { font-family: var(--font-num, monospace); font-size: 13px; }

.card-match { align-items: center; }
.match-label {
  display: flex; align-items: center; gap: 4px;
  font-size: 13px; color: var(--text-2); font-weight: 500;
}
.match-chips { display: flex; flex-wrap: wrap; gap: 6px; flex: 1; }

.suggest-chip {
  display: inline-flex; align-items: center; gap: 4px;
  padding: 6px 12px; border-radius: 16px;
  border: 1px solid var(--border); background: var(--white);
  cursor: pointer; font-size: 13px; color: var(--text);
  transition: all 0.15s;
}
.suggest-chip:hover { border-color: var(--primary); color: var(--primary); }
.suggest-chip.active {
  background: var(--primary); color: var(--white); border-color: var(--primary);
}
.suggest-chip.more { background: var(--surface); border-style: dashed; }
.model-suf { color: var(--text-3); font-size: 11px; }
.suggest-chip.active .model-suf { color: rgba(255,255,255,0.85); }
.muted { color: var(--text-3); font-size: 13px; }

.card-actions { justify-content: flex-end; gap: 8px; }
.row-error { color: #b91c1c; font-size: 13px; margin-right: auto; }

.ctrl {
  display: inline-flex; align-items: center; gap: 4px;
  height: 32px; padding: 0 14px; border-radius: var(--radius-sm);
  font-size: 13px; cursor: pointer; border: 1px solid var(--border);
  background: var(--white); color: var(--text);
}
.ctrl:disabled { opacity: 0.5; cursor: not-allowed; }
.ctrl-ghost:hover { background: var(--surface); }
.ctrl-primary {
  background: var(--primary); color: var(--white); border-color: var(--primary);
}
.ctrl-danger {
  border-color: #fecaca; color: #b91c1c; background: #fef2f2;
}
.ctrl-danger:hover { background: #fee2e2; }

/* picker modal */
.picker-mask {
  position: fixed; inset: 0; background: rgba(0,0,0,0.4);
  display: flex; align-items: center; justify-content: center; z-index: 600;
}
.picker-panel {
  width: 520px; max-height: 80vh; background: var(--white);
  border-radius: var(--radius); display: flex; flex-direction: column;
  box-shadow: 0 8px 32px rgba(0,0,0,0.2);
}
.picker-header {
  display: flex; justify-content: space-between; align-items: center;
  padding: 14px 16px; border-bottom: 1px solid var(--border-light);
}
.picker-header h3 { font-size: 15px; margin: 0; }
.btn-icon {
  width: 28px; height: 28px; border: none; background: transparent;
  cursor: pointer; border-radius: var(--radius-sm); color: var(--text-3);
}
.btn-icon:hover { background: var(--surface); color: var(--text); }
.picker-search {
  display: flex; align-items: center; gap: 6px;
  padding: 10px 16px; border-bottom: 1px solid var(--border-light);
}
.picker-search input {
  flex: 1; height: 32px; border: 1px solid var(--border);
  border-radius: var(--radius-sm); padding: 0 10px; font-size: 13px; outline: none;
}
.picker-list { flex: 1; overflow-y: auto; padding: 8px 0; }
.pick-item {
  padding: 8px 16px; cursor: pointer;
  display: flex; flex-direction: column; gap: 2px;
  border-left: 3px solid transparent;
}
.pick-item:hover { background: var(--surface); }
.pick-item.active { background: #eff6ff; border-left-color: var(--primary); }
.pick-main { font-size: 14px; font-weight: 500; }
.pick-meta {
  display: flex; gap: 8px; font-size: 12px; color: var(--text-3);
}
.picker-footer {
  display: flex; justify-content: flex-end; gap: 8px;
  padding: 12px 16px; border-top: 1px solid var(--border-light);
}

.drawer-fade-enter-active, .drawer-fade-leave-active { transition: opacity 0.2s; }
.drawer-fade-enter-from, .drawer-fade-leave-to { opacity: 0; }
</style>
