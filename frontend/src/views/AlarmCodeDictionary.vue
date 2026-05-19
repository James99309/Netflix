<!--
  AlarmCodeDictionary.vue — 告警码字典 (G-027 2026-05-19).
  管理 driver_alarm_codes.category, 按驱动版本独立配置.
  入库时 alarms.category 的 fallback 链: 模板 item > 此字典 > 全局 alarm_codes > 'fault'.
-->
<template>
  <div class="alarm-code-dict">
    <div class="page-header">
      <div>
        <h1 class="page-title">告警码字典</h1>
        <p class="page-desc">
          按驱动版本独立配置告警业务类别 (故障 / 性能 / 连通 / 环境). 告警入库时若模板未匹配,会按此处配置打类别.
        </p>
      </div>
    </div>

    <div class="layout">
      <!-- 左: 驱动版本列表 -->
      <aside class="ver-list">
        <input
          v-model="searchKw" placeholder="搜索驱动 / 版本 / 类型"
          class="form-input form-input-sm"
        />
        <div class="ver-list-body">
          <div v-if="loading" class="muted center pad">加载中…</div>
          <div v-else-if="!filteredGroups.length" class="muted center pad">暂无驱动版本</div>
          <div
            v-else v-for="g in filteredGroups" :key="g.version_id"
            class="ver-item" :class="{ active: selectedVid === g.version_id }"
            @click="selectVersion(g)"
          >
            <div class="ver-driver">{{ g.driver_name }}</div>
            <div class="ver-meta">
              <span class="ver-type">{{ g.driver_type }}</span>
              <span class="ver-version">v{{ g.version }}</span>
            </div>
            <div class="ver-stat">
              <span class="muted">{{ g.codes.length }} 条</span>
              <span v-if="categoryCoveragePct(g) < 100" class="cat-stat">
                {{ categoryCoveragePct(g) }}% 已配
              </span>
              <span v-else class="cat-stat all-done">✓ 全已配</span>
            </div>
          </div>
        </div>
      </aside>

      <!-- 右: 选中版本的 codes -->
      <section class="codes-detail">
        <template v-if="selected">
          <div class="detail-header">
            <div>
              <h2 class="detail-title">
                {{ selected.driver_name }}
                <span class="tag tag-gray">{{ selected.driver_type }}</span>
                <span class="tag tag-accent">v{{ selected.version }}</span>
              </h2>
              <p class="muted">
                共 {{ selected.codes.length }} 条告警码,
                {{ filledCount }} 条已配类别 ({{ categoryCoveragePct(selected) }}%).
              </p>
            </div>
            <div v-if="auth.isAdmin" class="header-actions">
              <NfSelect
                v-model="batchCategory" :options="categoriesOnlyOptions"
                placeholder="选类别" compact
                style="min-width: 120px;"
              />
              <button
                class="btn-primary" :disabled="!selectedIds.length || !batchCategory"
                @click="applyBatch"
              >
                批量赋值 ({{ selectedIds.length }})
              </button>
              <button class="btn-secondary" @click="toggleSelectAll">
                {{ allSelected ? '取消全选' : '全选' }}
              </button>
            </div>
          </div>

          <table class="code-table">
            <thead>
              <tr>
                <th class="ck">
                  <input
                    type="checkbox" :checked="allSelected"
                    @change="toggleSelectAll" :disabled="!auth.isAdmin"
                  />
                </th>
                <th>告警码</th>
                <th>名称</th>
                <th>级别</th>
                <th>业务类别</th>
                <th>描述</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="c in selected.codes" :key="c.id">
                <td class="ck">
                  <input
                    type="checkbox" :checked="selectedIds.includes(c.id)"
                    @change="toggleOne(c.id)" :disabled="!auth.isAdmin"
                  />
                </td>
                <td><code class="code-chip">{{ c.code }}</code></td>
                <td>{{ c.name }}</td>
                <td>
                  <span :class="['level-chip', 'level-' + (c.level || 'medium')]">
                    {{ levelLabel(c.level) }}
                  </span>
                </td>
                <td class="cat-cell">
                  <NfSelect
                    :modelValue="c.category || ''" :options="categoriesWithEmpty"
                    placeholder="未配" compact
                    :disabled="!auth.isAdmin"
                    @update:modelValue="(v) => patchOne(c, v)"
                  />
                </td>
                <td class="muted desc-cell">{{ c.description || '—' }}</td>
              </tr>
              <tr v-if="!selected.codes.length">
                <td colspan="6" class="empty-row">此驱动版本暂无 alarm_code</td>
              </tr>
            </tbody>
          </table>
        </template>
        <div v-else class="empty-state">
          请从左侧选择驱动版本查看告警码字典
        </div>
      </section>
    </div>

    <div v-if="toastMsg" class="toast" :class="toastErr ? 'toast-err' : 'toast-ok'">
      {{ toastMsg }}
    </div>
  </div>
</template>

<script setup>
import { ref, computed, onMounted } from 'vue'
import { api } from '../api'
import { useAuthStore } from '../stores/auth'
import NfSelect from '../components/NfSelect.vue'

const auth = useAuthStore()

const groups = ref([])
const loading = ref(false)
const searchKw = ref('')
const selectedVid = ref(null)
const selectedIds = ref([])
const batchCategory = ref('')
const toastMsg = ref('')
const toastErr = ref(false)

const CATEGORIES = [
  { value: 'fault',        label: '故障 (fault)' },
  { value: 'performance',  label: '性能 (performance)' },
  { value: 'connectivity', label: '连通 (connectivity)' },
  { value: 'environment',  label: '环境 (environment)' },
]
const categoriesOnlyOptions = computed(() => CATEGORIES)
const categoriesWithEmpty = computed(() => [
  { value: '', label: '— 未配 —' },
  ...CATEGORIES,
])

const filteredGroups = computed(() => {
  const kw = searchKw.value.trim().toLowerCase()
  if (!kw) return groups.value
  return groups.value.filter(g =>
    (g.driver_name || '').toLowerCase().includes(kw)
    || (g.version || '').toLowerCase().includes(kw)
    || (g.driver_type || '').toLowerCase().includes(kw),
  )
})

const selected = computed(
  () => groups.value.find(g => g.version_id === selectedVid.value) || null,
)
const allSelected = computed(() =>
  selected.value
    && selected.value.codes.length > 0
    && selected.value.codes.every(c => selectedIds.value.includes(c.id)),
)
const filledCount = computed(() =>
  selected.value ? selected.value.codes.filter(c => c.category).length : 0,
)

function categoryCoveragePct(g) {
  if (!g.codes.length) return 0
  const filled = g.codes.filter(c => c.category).length
  return Math.round((filled / g.codes.length) * 100)
}

function levelLabel(lv) {
  return ({ critical: '严重', high: '高', medium: '中', low: '低' })[lv] || '中'
}

function selectVersion(g) {
  selectedVid.value = g.version_id
  selectedIds.value = []
  batchCategory.value = ''
}

function toggleOne(id) {
  const i = selectedIds.value.indexOf(id)
  if (i >= 0) selectedIds.value.splice(i, 1)
  else selectedIds.value.push(id)
}

function toggleSelectAll() {
  if (!selected.value) return
  if (allSelected.value) {
    selectedIds.value = []
  } else {
    selectedIds.value = selected.value.codes.map(c => c.id)
  }
}

function showToast(msg, err = false) {
  toastMsg.value = msg
  toastErr.value = err
  setTimeout(() => { toastMsg.value = '' }, 2200)
}

async function patchOne(c, newCat) {
  const oldCat = c.category
  c.category = newCat || null
  try {
    await api.patch(`/api/driver-alarm-codes/${c.id}`, { category: newCat || null })
  } catch (e) {
    c.category = oldCat
    showToast(e?.message || '保存失败', true)
  }
}

async function applyBatch() {
  if (!selectedIds.value.length || !batchCategory.value) return
  const ids = [...selectedIds.value]
  const cat = batchCategory.value
  try {
    const res = await api.post('/api/driver-alarm-codes/batch', { ids, category: cat })
    if (selected.value) {
      selected.value.codes.forEach(c => {
        if (ids.includes(c.id)) c.category = cat
      })
    }
    selectedIds.value = []
    batchCategory.value = ''
    showToast(`已更新 ${res.updated} 条`)
  } catch (e) {
    showToast(e?.message || '批量更新失败', true)
  }
}

async function loadAll() {
  loading.value = true
  try {
    groups.value = await api.get('/api/driver-alarm-codes')
    if (!selectedVid.value && groups.value.length) {
      selectVersion(groups.value[0])
    }
  } catch (e) {
    showToast(e?.message || '加载失败', true)
  } finally {
    loading.value = false
  }
}

onMounted(loadAll)
</script>

<style scoped>
.alarm-code-dict { padding: 16px 20px; }
.page-header { margin-bottom: 16px; }
.page-title { margin: 0 0 4px; font-size: 22px; color: #e2e8f0; }
.page-desc { margin: 0; color: #94a3b8; font-size: 13px; max-width: 760px; }

.layout {
  display: grid; grid-template-columns: 280px 1fr; gap: 16px;
  height: calc(100vh - 160px); min-height: 480px;
}

.ver-list {
  background: #0f172a; border: 1px solid #1e293b; border-radius: 8px;
  padding: 12px; display: flex; flex-direction: column; overflow: hidden;
}
.form-input-sm {
  background: #1e293b; border: 1px solid #334155; border-radius: 6px;
  padding: 6px 10px; color: #e2e8f0; font-size: 13px; outline: none;
  width: 100%; box-sizing: border-box;
}
.form-input-sm:focus { border-color: #3b82f6; }
.ver-list-body { margin-top: 10px; overflow-y: auto; flex: 1; min-height: 0; }
.center.pad { padding: 24px 0; text-align: center; }

.ver-item {
  padding: 10px 12px; border-radius: 6px; cursor: pointer; margin-bottom: 4px;
  transition: background 0.15s; border: 1px solid transparent;
}
.ver-item:hover { background: #1e293b; }
.ver-item.active { background: #1e3a5f; border-color: #3b82f6; }
.ver-driver { font-weight: 600; color: #e2e8f0; font-size: 14px; }
.ver-meta { font-size: 11px; color: #94a3b8; margin-top: 2px; display: flex; gap: 10px; }
.ver-stat { font-size: 11px; margin-top: 4px; display: flex; gap: 10px; align-items: center; }
.ver-stat .cat-stat { color: #f59e0b; }
.ver-stat .cat-stat.all-done { color: #22c55e; }
.muted { color: #94a3b8; }

.codes-detail {
  background: #0f172a; border: 1px solid #1e293b; border-radius: 8px;
  padding: 16px; overflow-y: auto;
}
.detail-header {
  display: flex; justify-content: space-between; align-items: flex-start;
  margin-bottom: 16px; gap: 16px; flex-wrap: wrap;
}
.detail-title { margin: 0 0 4px; color: #e2e8f0; font-size: 18px;
  display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.tag { padding: 2px 8px; border-radius: 4px; font-size: 11px; font-weight: 500; }
.tag-gray { background: #334155; color: #cbd5e1; }
.tag-accent { background: #1e40af; color: #bfdbfe; }
.header-actions { display: flex; gap: 8px; align-items: center; flex-shrink: 0; }

.btn-primary, .btn-secondary {
  padding: 6px 12px; border-radius: 6px; cursor: pointer; font-size: 13px;
  border: 1px solid #334155; transition: background 0.15s;
}
.btn-primary { background: #2563eb; color: #fff; border-color: #2563eb; }
.btn-primary:hover:not(:disabled) { background: #1d4ed8; }
.btn-primary:disabled { background: #334155; border-color: #334155; opacity: 0.5; cursor: not-allowed; }
.btn-secondary { background: #1e293b; color: #e2e8f0; }
.btn-secondary:hover { background: #334155; }

.code-table { width: 100%; border-collapse: collapse; }
.code-table th {
  text-align: left; padding: 8px 10px; font-size: 12px; color: #94a3b8;
  border-bottom: 1px solid #1e293b; font-weight: 500;
  position: sticky; top: 0; background: #0f172a;
}
.code-table td {
  padding: 8px 10px; font-size: 13px; color: #e2e8f0;
  border-bottom: 1px solid #1e293b;
}
.code-table tr:hover td { background: #111c30; }
.ck { width: 36px; text-align: center; }
.code-chip {
  background: #1e293b; padding: 2px 8px; border-radius: 4px;
  font-family: monospace; color: #93c5fd; font-size: 12px;
}
.level-chip { padding: 2px 8px; border-radius: 4px; font-size: 11px; font-weight: 500; }
.level-critical { background: #7f1d1d; color: #fecaca; }
.level-high     { background: #92400e; color: #fed7aa; }
.level-medium   { background: #1e40af; color: #bfdbfe; }
.level-low      { background: #14532d; color: #bbf7d0; }
.cat-cell { min-width: 140px; }
.desc-cell { max-width: 280px; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.empty-row { text-align: center; padding: 30px 0; color: #64748b; }
.empty-state { text-align: center; padding: 60px 20px; color: #64748b; }

.toast {
  position: fixed; bottom: 24px; right: 24px;
  padding: 10px 16px; border-radius: 8px; font-size: 13px;
  background: #0f172a; border: 1px solid #334155; color: #e2e8f0;
  box-shadow: 0 4px 12px rgba(0,0,0,0.4); z-index: 1000;
}
.toast-ok { border-color: #22c55e; }
.toast-err { border-color: #ef4444; color: #fecaca; }
</style>
