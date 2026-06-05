<template>
  <div class="wo-list">
    <header class="wo-list__head">
      <div>
        <h2>工单列表</h2>
        <p class="wo-list__sub">即时派发工单台账，点击行查看快递式跟踪详情。</p>
      </div>
      <button class="wo-btn wo-btn--primary" @click="goDispatch">+ 即时派单</button>
    </header>

    <!-- 统计卡 -->
    <section class="wo-stats">
      <div class="wo-stat"><span class="wo-stat__n">{{ stats.total }}</span><span class="wo-stat__l">总工单</span></div>
      <div class="wo-stat"><span class="wo-stat__n" style="color:#06b6d4">{{ stats.active }}</span><span class="wo-stat__l">进行中</span></div>
      <div class="wo-stat"><span class="wo-stat__n" style="color:#22c55e">{{ stats.completed }}</span><span class="wo-stat__l">已完成</span></div>
      <div class="wo-stat"><span class="wo-stat__n" style="color:#ef4444">{{ stats.overdue }}</span><span class="wo-stat__l">已逾期</span></div>
      <div class="wo-stat"><span class="wo-stat__n">{{ stats.rate }}%</span><span class="wo-stat__l">完成率</span></div>
    </section>

    <!-- 筛选 -->
    <section class="wo-filter">
      <div class="wo-tabs">
        <button v-for="t in statusTabs" :key="t.value"
          :class="['wo-tab', { 'wo-tab--on': filterStatus === t.value }]"
          @click="filterStatus = t.value">{{ t.label }}</button>
      </div>
      <select class="wo-input wo-input--sm" v-model="filterCategory">
        <option :value="''">全部类别</option>
        <option v-for="c in categories" :key="c.id" :value="c.id">{{ c.name }}</option>
      </select>
      <input class="wo-input wo-input--sm" v-model="filterKeyword" placeholder="搜索标题 / 编号" />
    </section>

    <!-- 表格 -->
    <section class="wo-card">
      <table class="wo-table">
        <thead>
          <tr><th>编号</th><th>类别</th><th>标题</th><th>状态</th><th>参与人</th><th>时效</th><th>派发时间</th><th></th></tr>
        </thead>
        <tbody>
          <tr v-for="o in pagedRows" :key="o.id" class="wo-row" @click="openDetail(o.id)">
            <td class="wo-mono">{{ o.order_no }}</td>
            <td>{{ catName(o.category_id) }}</td>
            <td class="wo-title">{{ o.title }}</td>
            <td><span class="wo-badge" :style="{ background: STATUS_COLOR[o.status] + '22', color: STATUS_COLOR[o.status] }">{{ STATUS_LABEL[o.status] }}</span></td>
            <td>{{ recipientNames(o.id) }}</td>
            <td>
              <span :class="{ 'wo-overdue': isOverdue(o) }">{{ fmtDeadline(o.deadline_at) }}</span>
              <span v-if="isOverdue(o)" class="wo-overdue-tag">逾期</span>
            </td>
            <td class="wo-dim">{{ fmtTime(o.dispatched_at) }}</td>
            <td><button class="wo-btn wo-btn--sm" @click.stop="openDetail(o.id)">查看</button></td>
          </tr>
          <tr v-if="!filteredRows.length"><td colspan="8" class="wo-empty">暂无工单。点右上「即时派单」创建。</td></tr>
        </tbody>
      </table>
      <NfPagination v-if="filteredRows.length" :total="filteredRows.length" :page="page" :pageSize="pageSize"
        @update:page="page = $event" @update:pageSize="pageSize = $event; page = 1" />
    </section>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, watch } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '../../api'
import { useProjectStore } from '../../stores/project'
import NfPagination from '../../components/NfPagination.vue'
import { STATUS_LABEL, STATUS_COLOR, isOverdue } from './constants'
import { listOrders, listCategories, listRecipients } from './mock/workOrdersMock'
import { seedDictionaryOnce, seedOrdersOnce } from './mock/seed'

const router = useRouter()
const projectStore = useProjectStore()

const allOrders = ref([])
const categories = ref([])
const personnelMap = ref({})   // id -> name

const filterStatus = ref('')
const filterCategory = ref('')
const filterKeyword = ref('')
const page = ref(1)
const pageSize = ref(15)

const statusTabs = [
  { value: '', label: '全部' },
  { value: 'dispatched', label: '已派发' },
  { value: 'in_progress', label: '执行中' },
  { value: 'paused', label: '已暂停' },
  { value: 'completed', label: '已完成' },
  { value: 'cancelled', label: '已取消' },
]

function reload() {
  allOrders.value = listOrders()
  categories.value = listCategories()
}
const filteredRows = computed(() => {
  return allOrders.value.filter(o => {
    if (filterStatus.value && o.status !== filterStatus.value) return false
    if (filterCategory.value && o.category_id !== filterCategory.value) return false
    if (filterKeyword.value) {
      const k = filterKeyword.value.toLowerCase()
      if (!(o.title || '').toLowerCase().includes(k) && !(o.order_no || '').toLowerCase().includes(k)) return false
    }
    return true
  })
})
const pagedRows = computed(() => {
  const start = (page.value - 1) * pageSize.value
  return filteredRows.value.slice(start, start + pageSize.value)
})
const stats = computed(() => {
  const all = allOrders.value
  const total = all.length
  const active = all.filter(o => o.status === 'in_progress' || o.status === 'paused' || o.status === 'dispatched').length
  const completed = all.filter(o => o.status === 'completed').length
  const overdue = all.filter(o => isOverdue(o)).length
  const rate = total ? Math.round(completed / total * 100) : 0
  return { total, active, completed, overdue, rate }
})

watch([filterStatus, filterCategory, filterKeyword], () => { page.value = 1 })

function catName(id) { const c = categories.value.find(x => x.id === id); return c ? c.name : '—' }
function recipientNames(orderId) {
  const rs = listRecipients(orderId)
  const names = rs.map(r => personnelMap.value[r.personnel_id] || ('#' + r.personnel_id))
  if (names.length <= 2) return names.join('、')
  return names.slice(0, 2).join('、') + ` 等 ${names.length} 人`
}
function fmtTime(iso) { if (!iso) return '—'; const d = new Date(iso); return `${d.getMonth() + 1}/${d.getDate()} ${String(d.getHours()).padStart(2, '0')}:${String(d.getMinutes()).padStart(2, '0')}` }
function fmtDeadline(iso) { if (!iso) return '无'; return fmtTime(iso) }
function openDetail(id) { router.push('/work-orders/' + id) }
function goDispatch() { router.push('/work-orders/dispatch') }

async function loadPersonnel() {
  try {
    const res = await api.get('/api/personnel' + (projectStore.currentProjectId ? '?project_id=' + projectStore.currentProjectId : ''))
    const list = Array.isArray(res) ? res : (res.items || [])
    const map = {}
    list.forEach(p => { map[p.id] = p.name })
    personnelMap.value = map
    return list
  } catch { return [] }
}

onMounted(async () => {
  const personnel = await loadPersonnel()
  seedDictionaryOnce()
  seedOrdersOnce(personnel, 0)
  reload()
})
</script>

<style scoped>
.wo-list { padding: 24px 28px; color: var(--text-primary, #e2e8f0); }
.wo-list__head { display: flex; align-items: flex-start; justify-content: space-between; margin-bottom: 18px; }
.wo-list__head h2 { margin: 0 0 4px; font-size: 20px; }
.wo-list__sub { margin: 0; color: var(--text-secondary, #94a3b8); font-size: 13px; }

.wo-stats { display: grid; grid-template-columns: repeat(5, 1fr); gap: 12px; margin-bottom: 16px; }
.wo-stat { background: var(--card-bg, #1e293b); border: 1px solid var(--border-color, #334155); border-radius: 10px; padding: 14px 16px; display: flex; flex-direction: column; gap: 4px; }
.wo-stat__n { font-size: 24px; font-weight: 700; }
.wo-stat__l { font-size: 12px; color: var(--text-secondary, #94a3b8); }

.wo-filter { display: flex; align-items: center; gap: 12px; margin-bottom: 14px; flex-wrap: wrap; }
.wo-tabs { display: inline-flex; gap: 4px; background: var(--card-bg, #1e293b); border: 1px solid var(--border-color, #334155); border-radius: 8px; padding: 3px; }
.wo-tab { background: transparent; border: none; color: var(--text-secondary, #94a3b8); padding: 6px 14px; border-radius: 6px; font-size: 13px; cursor: pointer; }
.wo-tab--on { background: #06b6d4; color: #0f172a; font-weight: 600; }

.wo-card { background: var(--card-bg, #1e293b); border: 1px solid var(--border-color, #334155); border-radius: 12px; padding: 8px 12px 12px; }
.wo-table { width: 100%; border-collapse: collapse; font-size: 13px; }
.wo-table th { text-align: left; color: var(--text-secondary, #94a3b8); font-weight: 500; padding: 10px; border-bottom: 1px solid var(--border-color, #334155); }
.wo-table td { padding: 10px; border-bottom: 1px solid var(--border-color-soft, #2a3a4f); }
.wo-row { cursor: pointer; transition: background .12s; }
.wo-row:hover { background: var(--hover-bg, #243044); }
.wo-mono { font-family: ui-monospace, monospace; color: var(--text-secondary, #94a3b8); }
.wo-title { font-weight: 500; }
.wo-dim { color: var(--text-secondary, #94a3b8); }
.wo-empty { text-align: center; color: var(--text-secondary, #94a3b8); padding: 22px 0; }
.wo-badge { padding: 3px 10px; border-radius: 12px; font-size: 12px; font-weight: 600; }
.wo-overdue { color: #ef4444; }
.wo-overdue-tag { margin-left: 6px; font-size: 11px; color: #ef4444; border: 1px solid #ef4444; border-radius: 4px; padding: 0 4px; }

.wo-input { background: var(--input-bg, #0f172a); border: 1px solid var(--border-color, #334155); color: var(--text-primary, #e2e8f0); border-radius: 6px; padding: 7px 10px; font-size: 13px; }
.wo-input--sm { min-width: 140px; }
.wo-btn { background: var(--input-bg, #0f172a); border: 1px solid var(--border-color, #334155); color: var(--text-primary, #e2e8f0); border-radius: 6px; padding: 7px 14px; font-size: 13px; cursor: pointer; transition: all .15s; }
.wo-btn:hover { border-color: #06b6d4; }
.wo-btn--sm { padding: 4px 10px; font-size: 12px; }
.wo-btn--primary { background: #06b6d4; border-color: #06b6d4; color: #0f172a; font-weight: 600; }
.wo-btn--primary:hover { background: #0891b2; }
</style>
