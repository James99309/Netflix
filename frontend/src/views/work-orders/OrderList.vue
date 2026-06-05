<template>
  <PageLayout>
    <template #top>
      <NfBreadcrumb :items="[{ label: 'NetFlex', to: '/' }, { label: '服务工单' }, { label: '工单列表' }]" />

      <!-- 状态 tab + 即时派单 -->
      <div class="wo-tabs">
        <button v-for="t in statusTabs" :key="t.value"
          :class="['wo-tab', { active: filterStatus === t.value }]"
          @click="filterStatus = t.value">{{ t.label }}</button>
        <div class="wo-list-spacer"></div>
        <button class="ctrl ctrl-primary sm" @click="goDispatch">+ 即时派单</button>
      </div>

      <!-- 筛选 -->
      <div class="wo-toolbar">
        <div class="wo-filters">
          <NfSelect v-model="filterCategory" :options="categoryOptions" placeholder="全部类别" compact />
          <input class="ctrl sm" v-model="filterKeyword" placeholder="搜索标题 / 编号" />
        </div>
      </div>
    </template>

    <!-- 统计卡 -->
    <div class="wo-kpi-row">
      <div class="wo-kpi"><div class="wo-kv">{{ stats.total }}</div><div class="wo-kl">总工单</div></div>
      <div class="wo-kpi"><div class="wo-kv accent">{{ stats.active }}</div><div class="wo-kl">进行中</div></div>
      <div class="wo-kpi"><div class="wo-kv ok">{{ stats.completed }}</div><div class="wo-kl">已完成</div></div>
      <div class="wo-kpi"><div class="wo-kv bad">{{ stats.overdue }}</div><div class="wo-kl">已逾期</div></div>
      <div class="wo-kpi"><div class="wo-kv">{{ stats.rate }}%</div><div class="wo-kl">完成率</div></div>
    </div>

    <!-- 表格 -->
    <div class="wo-card">
      <table class="wo-tbl">
        <thead>
          <tr><th>编号</th><th>类别</th><th>标题</th><th>状态</th><th>参与人</th><th>时效</th><th>派发时间</th><th></th></tr>
        </thead>
        <tbody>
          <tr v-for="o in pagedRows" :key="o.id" class="wo-row" @click="openDetail(o.id)">
            <td class="wo-tbl-mono">{{ o.order_no }}</td>
            <td>{{ catName(o.category_id) }}</td>
            <td>{{ o.title }}</td>
            <td><span :class="['wo-badge', 'st-' + o.status]">{{ STATUS_LABEL[o.status] }}</span></td>
            <td class="dim">{{ recipientNames(o.id) }}</td>
            <td>
              <span :class="{ 'wo-overdue': isOverdue(o) }">{{ fmtDeadline(o.deadline_at) }}</span>
              <span v-if="isOverdue(o)" class="wo-overdue-tag">逾期</span>
            </td>
            <td class="dim">{{ fmtTime(o.dispatched_at) }}</td>
            <td><button class="ctrl sm" @click.stop="openDetail(o.id)">查看</button></td>
          </tr>
          <tr v-if="!filteredRows.length"><td colspan="8" class="wo-empty">暂无工单。点右上「即时派单」创建。</td></tr>
        </tbody>
      </table>
    </div>

    <template #bottom>
      <NfPagination v-if="filteredRows.length" :total="filteredRows.length" :page="page" :pageSize="pageSize"
        :pageSizes="[10, 15, 30, 50]"
        @update:page="page = $event" @update:pageSize="pageSize = $event; page = 1" />
    </template>
  </PageLayout>
</template>

<script setup>
import './wo-skin.css'
import { ref, computed, onMounted, watch } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '../../api'
import { useProjectStore } from '../../stores/project'
import PageLayout from '../../components/PageLayout.vue'
import NfBreadcrumb from '../../components/NfBreadcrumb.vue'
import NfSelect from '../../components/NfSelect.vue'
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

const categoryOptions = computed(() => [
  { value: '', label: '全部类别' },
  ...categories.value.map(c => ({ value: c.id, label: c.name })),
])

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
/* 页面专属布局(仅排版，颜色全走 tokens / wo-skin) */
.wo-list-spacer { flex: 1; }
.wo-tabs .ctrl { margin-bottom: 6px; }
</style>
