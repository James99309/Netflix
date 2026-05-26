<!--
  DriverAlarmCodeDict.vue — 标准化映射 (2026-05-22)

  作用: 维护 driver_alarm_codes.standard_code 与平台 30 条 alarm_codes.code 的软引用映射.
  入口: AlarmRuleTemplates.vue 第 3 个 topTab "驱动告警码字典".

  布局:
    顶部 [管理平台标准码 →] admin 按钮 → AlarmStandardCodesDrawer
    一级 Tab: device_type 大类
    二级 Tab: driver_version (该大类下 active version, ≥2 才显示)
    表格: code | name | level | category | 平台标准码 (下拉) | 操作
-->
<template>
  <div class="dac-dict">
    <div class="head-bar">
      <p class="hint muted">
        把驱动私码 (V_GJZT_WDGJ 等) 映射到平台 30 条标准码, 跨驱动统计才能归类切片.
        未映射 = Analytics 归"未分类", 黄色标注提示运维补.
      </p>
      <button v-if="auth.isAdmin" class="btn-secondary" @click="openStdDrawer">
        管理平台标准码 →
      </button>
    </div>

    <div v-if="loading" class="muted center pad">加载中…</div>
    <div v-else-if="!groups.length" class="muted center pad">暂无可维护的驱动告警码</div>

    <template v-else>
      <!-- 一级: device_type tabs -->
      <div class="tabs">
        <button v-for="g in groups" :key="g.device_type_slug"
                class="tab" :class="{ active: currentSlug === g.device_type_slug }"
                @click="onSwitchType(g)">
          {{ g.device_type }}
          <span class="tab-count" v-if="g.versions.length > 1">{{ g.versions.length }} 版本</span>
        </button>
      </div>

      <!-- 二级: driver_version sub-tabs (≥2 个才显示) -->
      <div v-if="currentGroup && currentGroup.versions.length > 1" class="sub-tabs">
        <button v-for="v in currentGroup.versions" :key="v.id"
                class="sub-tab" :class="{ active: currentVid === v.id }"
                @click="currentVid = v.id">
          v{{ v.version }}
          <span class="sub-tab-models muted">{{ v.driver_name || '—' }}</span>
        </button>
      </div>

      <!-- 表格 -->
      <div v-if="!currentVersion" class="muted center pad">请选驱动版本</div>
      <div v-else-if="!pagedCodes.length" class="muted center pad">该驱动版本下无告警码</div>
      <table v-else class="item-table">
        <thead>
          <tr>
            <th class="col-code">驱动码</th>
            <th>名称</th>
            <th class="col-lv">等级</th>
            <th class="col-cat">类别</th>
            <th class="col-std">平台标准码</th>
            <th class="col-status">状态</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="row in pagedCodes" :key="row.id"
              :class="{ unmapped: !row.standard_code }">
            <td class="col-code"><code class="code-chip">{{ row.code }}</code></td>
            <td>{{ row.name || '—' }}</td>
            <td class="col-lv">
              <select :value="row.level || ''"
                      :disabled="!auth.isAdmin"
                      class="inline-select"
                      @change="onFieldChange(row, 'level', $event.target.value)">
                <option value="">—</option>
                <option v-for="lv in LEVELS" :key="lv" :value="lv">{{ levelLabel(lv) }}</option>
              </select>
            </td>
            <td class="col-cat">
              <select :value="row.category || ''"
                      :disabled="!auth.isAdmin"
                      class="inline-select"
                      @change="onFieldChange(row, 'category', $event.target.value)">
                <option value="">—</option>
                <option v-for="c in CATEGORIES" :key="c" :value="c">{{ categoryLabel(c) }}</option>
              </select>
            </td>
            <td class="col-std">
              <select :value="row.standard_code || ''"
                      :disabled="!auth.isAdmin"
                      class="inline-select"
                      @change="onMapChange(row, $event.target.value)">
                <option value="">— 未映射 —</option>
                <option v-for="ac in stdCodes" :key="ac.id" :value="ac.code">
                  {{ ac.code }} · {{ ac.name }}
                </option>
              </select>
            </td>
            <td class="col-status">
              <span v-if="row.standard_code" class="tag tag-green">已映射</span>
              <span v-else class="tag tag-warn">待映射</span>
            </td>
          </tr>
        </tbody>
      </table>

      <!-- 分页 (≤20 不显示) -->
      <NfPagination v-if="totalCodes > pageSize"
                    :total="totalCodes"
                    v-model:page="page"
                    v-model:page-size="pageSize"
                    :page-sizes="[20, 50, 100]" />
    </template>

    <AlarmStandardCodesDrawer v-model:visible="stdDrawerOpen"
                              :std-codes="stdCodes"
                              @changed="reloadStdCodes" />
    <NfToast v-model:visible="toast.visible" :message="toast.msg" :type="toast.type" />
  </div>
</template>

<script setup>
import { ref, computed, onMounted, reactive, watch } from 'vue'
import { api } from '../../api'
import { useAuthStore } from '../../stores/auth'
import NfPagination from '../NfPagination.vue'
import NfToast from '../NfToast.vue'
import AlarmStandardCodesDrawer from './AlarmStandardCodesDrawer.vue'

const auth = useAuthStore()

const groups = ref([])           // [{device_type, device_type_slug, versions:[{id, driver_id, driver_name, version, codes:[...]}]}]
const stdCodes = ref([])         // 30 条平台标准码
const loading = ref(false)
const currentSlug = ref('')
const currentVid = ref(null)

const stdDrawerOpen = ref(false)
const page = ref(1)
const pageSize = ref(20)

const toast = reactive({ visible: false, msg: '', type: 'success' })
function showToast(msg, type = 'success') { toast.msg = msg; toast.type = type; toast.visible = true }
const LEVELS = ['critical', 'high', 'medium', 'low']
const CATEGORIES = ['fault', 'performance', 'connectivity', 'environment']

async function onFieldChange(row, field, newVal) {
  if (!auth.isAdmin) return
  const old = row[field]
  row[field] = newVal || null
  try {
    await api.patch(`/api/driver_alarm_codes/${row.id}`, { [field]: newVal || null })
    showToast(`已更新 ${field}`, 'success')
  } catch (e) {
    row[field] = old
    showToast(e?.message || '保存失败', 'error')
  }
}

function levelLabel(lv) { return { critical: '严重', high: '高', medium: '中', low: '低' }[lv] || (lv || '—') }
function categoryLabel(c) { return { fault: '故障', performance: '性能', connectivity: '连通', environment: '环境' }[c] || (c || '—') }

const currentGroup = computed(() => groups.value.find(g => g.device_type_slug === currentSlug.value) || null)
const currentVersion = computed(() => currentGroup.value?.versions.find(v => v.id === currentVid.value) || null)
const codes = computed(() => currentVersion.value?.codes || [])
const totalCodes = computed(() => codes.value.length)
const pagedCodes = computed(() => {
  const start = (page.value - 1) * pageSize.value
  return codes.value.slice(start, start + pageSize.value)
})

watch(currentVid, () => { page.value = 1 })

function onSwitchType(g) {
  currentSlug.value = g.device_type_slug
  currentVid.value = g.versions[0]?.id || null
}

async function fetchGroups() {
  loading.value = true
  try {
    groups.value = await api.get('/api/driver_alarm_codes/groups')
    if (groups.value.length) {
      const g = groups.value[0]
      currentSlug.value = g.device_type_slug
      currentVid.value = g.versions[0]?.id || null
    }
  } catch (e) {
    showToast(e?.message || '加载失败', 'error')
    groups.value = []
  } finally { loading.value = false }
}

async function reloadStdCodes() {
  try {
    stdCodes.value = await api.get('/api/alarm_codes')
  } catch (e) { stdCodes.value = [] }
}

async function onMapChange(row, newCode) {
  if (!auth.isAdmin) return
  const old = row.standard_code
  const oldLevel = row.level
  const oldCat = row.category
  row.standard_code = newCode || null

  // DDP-S1: 联动继承 — 选了 standard_code 且本行 level/category NULL 时, 从 alarm_codes 自动继承
  const body = { standard_code: newCode || null }
  if (newCode) {
    const ac = stdCodes.value.find(x => x.code === newCode)
    if (ac) {
      if (!row.level && ac.level) { body.level = ac.level; row.level = ac.level }
      if (!row.category && ac.category) { body.category = ac.category; row.category = ac.category }
    }
  }

  try {
    await api.patch(`/api/driver_alarm_codes/${row.id}`, body)
    showToast(newCode ? `已映射到 ${newCode}${body.level || body.category ? ' (含等级/类别)' : ''}` : '已清除映射', 'success')
    await reloadStdCodes()
  } catch (e) {
    row.standard_code = old
    row.level = oldLevel
    row.category = oldCat
    showToast(e?.message || '保存失败', 'error')
  }
}

function openStdDrawer() { stdDrawerOpen.value = true }

onMounted(async () => {
  await Promise.all([fetchGroups(), reloadStdCodes()])
})
</script>

<style scoped>
.dac-dict { padding: 16px 0 0; display: flex; flex-direction: column; gap: 12px; }
.head-bar { display: flex; justify-content: space-between; align-items: flex-start; padding: 0 20px; gap: 16px; }
.head-bar .hint { font-size: 13px; max-width: 50em; line-height: 1.6; margin: 0; }

.tabs { display: flex; gap: 4px; padding: 0 20px; border-bottom: 1px solid var(--border-light); overflow-x: auto; }
.tab { background: transparent; border: 0; padding: 10px 14px; cursor: pointer; font-size: 13px; color: var(--text-2); border-bottom: 2px solid transparent; white-space: nowrap; display: flex; align-items: center; gap: 6px; }
.tab.active { color: var(--accent); border-bottom-color: var(--accent); font-weight: 600; }
.tab-count { font-size: 11px; color: var(--text-3); background: var(--surface); padding: 1px 6px; border-radius: 8px; }

.sub-tabs { padding: 8px 20px 0; display: flex; gap: 6px; flex-wrap: wrap; }
.sub-tab { background: var(--surface); border: 1px solid var(--border-light); padding: 6px 12px; border-radius: 6px; cursor: pointer; font-size: 12px; display: flex; flex-direction: column; align-items: flex-start; gap: 2px; min-width: 100px; }
.sub-tab.active { border-color: var(--accent); background: var(--accent-bg); }
.sub-tab-models { font-size: 10px; }

.item-table { width: calc(100% - 40px); margin: 8px 20px; border-collapse: collapse; font-size: 13px; }
.item-table th, .item-table td { padding: 8px 10px; text-align: left; border-bottom: 1px solid var(--border-light); }
.item-table th { background: var(--surface); font-weight: 600; color: var(--text-2); font-size: 12px; }
.item-table tr.unmapped { background: rgba(255, 200, 0, 0.04); }
.item-table tr.unmapped td.col-std select { border-color: #d4a017; }

.col-code { width: 200px; }
.col-lv { width: 70px; }
.col-cat { width: 100px; }
.col-std { width: 280px; }
.col-status { width: 90px; }

.code-chip { font-family: var(--font-num); font-size: 12px; background: var(--surface); padding: 2px 6px; border-radius: 4px; color: var(--accent); }
.inline-select { width: 100%; padding: 4px 6px; font-size: 12px; border: 1px solid var(--border-light); border-radius: 4px; background: var(--bg); color: var(--text); }
.inline-select:disabled { background: var(--surface); cursor: not-allowed; }

.tag { font-size: 11px; padding: 2px 8px; border-radius: 10px; display: inline-block; }
.tag-green { background: rgba(16, 185, 129, 0.12); color: #10b981; }
.tag-warn { background: rgba(212, 160, 23, 0.14); color: #d4a017; }

.muted { color: var(--text-3); }
.center { text-align: center; }
.pad { padding: 24px; }
.btn-secondary { background: var(--surface); border: 1px solid var(--border-light); color: var(--text); padding: 6px 12px; border-radius: 6px; cursor: pointer; font-size: 13px; }
.btn-secondary:hover { background: var(--bg-3); }
</style>
