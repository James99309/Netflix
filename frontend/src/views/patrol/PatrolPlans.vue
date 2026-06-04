<!-- src/views/patrol/PatrolPlans.vue — 巡更计划 列表 (Phase 3 Task 3.1) -->
<template>
  <PageLayout>
    <template #top>
      <NfBreadcrumb :items="[{ label: 'NetFlex', to: '/' }, { label: '巡更管理' }, { label: '巡更计划' }]" />

      <div class="tabs-bar">
        <span class="page-title">巡更计划 <span class="tab-num">{{ allPlans.length }}</span></span>
        <div class="tabs-actions">
          <button class="ctrl ctrl-primary" @click="router.push('/patrol/plans/create')">+ 新建计划</button>
        </div>
      </div>

      <div class="toolbar">
        <div class="filters">
          <span class="ctrl-wrap">
            <input v-model="filters.search" class="ctrl" placeholder="搜索计划名称" style="width:200px" @input="page = 1" />
          </span>
          <NfSelect v-model="filters.plan_type" :options="planTypeOptions" placeholder="全部类型" compact />
          <NfSelect v-model="filters.status" :options="statusOptions" placeholder="全部状态" compact />
          <NfSelect v-model="filters.assignee" :options="assigneeOptions" placeholder="全部执行人" compact />
        </div>
      </div>
    </template>

    <div class="table-wrap">
      <table class="loc-tbl">
        <thead>
          <tr>
            <th class="col-seq">#</th>
            <th class="col-pl-name">计划名称</th>
            <th class="col-pl-route">关联路线</th>
            <th class="col-pl-assignee">执行人</th>
            <th class="col-pl-type">类型</th>
            <th class="col-pl-cycle">周期</th>
            <th class="col-pl-time">时段</th>
            <th class="col-status">状态</th>
            <th class="col-ops">操作</th>
          </tr>
        </thead>
        <tbody>
          <template v-if="loading">
            <tr><td colspan="9" class="state-cell">加载中…</td></tr>
          </template>
          <template v-else-if="!filteredPlans.length">
            <tr><td colspan="9" class="state-cell">暂无计划数据</td></tr>
          </template>
          <template v-else>
            <tr v-for="(pl, i) in pagedPlans" :key="pl.id" class="row-main">
              <td class="col-seq muted">{{ (page - 1) * pageSize + i + 1 }}</td>
              <td class="col-pl-name"><strong>{{ pl.name }}</strong><div class="sub muted">{{ pl.description }}</div></td>
              <td class="col-pl-route">{{ routeNames(pl) }}</td>
              <td class="col-pl-assignee">{{ assigneeNames(pl) }}</td>
              <td class="col-pl-type">
                <span class="type-pill" :class="pl.plan_type">{{ pl.plan_type === 'recurring' ? '周期' : '单次' }}</span>
              </td>
              <td class="col-pl-cycle muted">{{ pl.rrule_text || '—' }}</td>
              <td class="col-pl-time muted">{{ pl.time_start }}–{{ pl.time_end }}</td>
              <td class="col-status">
                <span class="status-badge" :class="pl.status">{{ pl.status === 'enabled' ? '启用' : '停用' }}</span>
              </td>
              <td class="col-ops">
                <button class="action-link" @click="router.push('/patrol/plans/' + pl.id)">查看</button>
                <button class="action-link" @click="router.push('/patrol/plans/' + pl.id + '/edit')">编辑</button>
                <button class="action-link" @click="toggleStatus(pl)">{{ pl.status === 'enabled' ? '停用' : '启用' }}</button>
                <button class="action-link accent2" @click="genTask(pl)">生成任务</button>
              </td>
            </tr>
          </template>
        </tbody>
      </table>
    </div>

    <template #bottom>
      <NfPagination v-if="filteredPlans.length > 0" :total="filteredPlans.length"
        v-model:page="page" v-model:page-size="pageSize" />
    </template>
  </PageLayout>

  <NfToast v-model:visible="toast.visible" :message="toast.message" :type="toast.type" />
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import PageLayout from '../../components/PageLayout.vue'
import NfBreadcrumb from '../../components/NfBreadcrumb.vue'
import NfSelect from '../../components/NfSelect.vue'
import NfPagination from '../../components/NfPagination.vue'
import NfToast from '../../components/NfToast.vue'
import { patrolApi } from '../../api/patrol'
import { refData } from '../../services/patrol/refData'

const router = useRouter()
const toast = reactive({ visible: false, message: '', type: 'success' })
function showToast(message, type = 'success') { toast.message = message; toast.type = type; toast.visible = true }

const allPlans = ref([])
const routeMap = ref({})     // id -> route
const personMap = ref({})    // id -> name
const loading = ref(false)

const filters = reactive({ search: '', plan_type: '', status: '', assignee: '' })
const page = ref(1)
const pageSize = ref(10)

const planTypeOptions = [
  { value: '', label: '全部类型' },
  { value: 'recurring', label: '周期' },
  { value: 'single', label: '单次' },
]
const statusOptions = [
  { value: '', label: '全部状态' },
  { value: 'enabled', label: '启用' },
  { value: 'disabled', label: '停用' },
]
const assigneeOptions = computed(() => [
  { value: '', label: '全部执行人' },
  ...Object.entries(personMap.value).map(([id, name]) => ({ value: id, label: name })),
])

function routeNames(pl) {
  return (pl.route_ids || []).map(id => routeMap.value[id]?.name || id).join(' / ') || '—'
}
function assigneeNames(pl) {
  const ids = [...new Set(Object.values(pl.route_assign || {}))]
  return ids.map(id => personMap.value[id] || id).join('、') || '—'
}

const filteredPlans = computed(() => {
  const kw = filters.search.trim().toLowerCase()
  return allPlans.value.filter(pl => {
    if (kw && !((pl.name || '').toLowerCase().includes(kw) || (pl.description || '').toLowerCase().includes(kw))) return false
    if (filters.plan_type && pl.plan_type !== filters.plan_type) return false
    if (filters.status && pl.status !== filters.status) return false
    if (filters.assignee && !Object.values(pl.route_assign || {}).includes(filters.assignee)) return false
    return true
  })
})
const pagedPlans = computed(() => {
  const s = (page.value - 1) * pageSize.value
  return filteredPlans.value.slice(s, s + pageSize.value)
})

async function load() {
  loading.value = true
  try {
    const [plans, routes, persons] = await Promise.all([
      patrolApi.plans.list(), patrolApi.routes.list(), refData.personnel(),
    ])
    allPlans.value = plans || []
    const rm = {}; (routes || []).forEach(r => { rm[r.id] = r }); routeMap.value = rm
    const pm = {}; (persons || []).forEach(p => { pm[p.id] = p.name }); personMap.value = pm
  } catch (e) { console.error('[PatrolPlans] load', e) }
  finally { loading.value = false }
}

async function toggleStatus(pl) {
  const next = pl.status === 'enabled' ? 'disabled' : 'enabled'
  try { await patrolApi.plans.update(pl.id, { status: next }); pl.status = next; showToast(next === 'enabled' ? '已启用' : '已停用') }
  catch (e) { showToast('操作失败', 'error') }
}
async function genTask(pl) {
  try { await patrolApi.plans.generateTask(pl.id); showToast('已生成今日任务，可在「巡更任务」查看') }
  catch (e) { showToast('生成失败', 'error') }
}

onMounted(load)
</script>

<style scoped>
.tabs-bar { display: flex; align-items: center; border-bottom: 1px solid var(--border-light); margin: 0 0 12px; }
.page-title { display: inline-flex; align-items: center; gap: 8px; padding: 10px 0; font-size: 15px; font-weight: 600; color: var(--text); font-family: var(--font-cn); }
.tab-num {
  display: inline-flex; align-items: center; justify-content: center; min-width: 18px; height: 18px; padding: 0 6px;
  border-radius: 9px; background: var(--surface); font-size: 11px; font-family: var(--font-num); color: var(--text-3);
}
.tabs-actions { display: inline-flex; align-items: center; gap: 8px; margin-left: auto; padding: 4px 0 6px; }

.toolbar { display: flex; align-items: flex-start; gap: 12px; flex-wrap: nowrap; margin-bottom: 8px; }
.filters { flex: 1 1 auto; min-width: 0; display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.ctrl-wrap { position: relative; display: inline-flex; align-items: center; }
.ctrl {
  display: inline-flex; align-items: center; gap: 6px; height: 32px; padding: 0 12px;
  border-radius: var(--radius-sm); border: 1px solid var(--border); background: var(--white); color: var(--text);
  font-size: 13px; font-family: var(--font-cn); cursor: pointer; outline: none; transition: all var(--duration) var(--ease);
}
.ctrl:hover { background: var(--surface); }
.ctrl-primary { background: var(--black); color: var(--bg); border-color: var(--black); font-weight: 600; }
.ctrl-primary:hover { opacity: 0.85; background: var(--black); }

.table-wrap { width: 100%; }
.loc-tbl { width: 100%; border-collapse: separate; border-spacing: 0; font-size: 13px; font-family: var(--font-cn); background: var(--white); }
.loc-tbl thead th {
  position: sticky; top: 0; z-index: 1; background: var(--surface); text-align: left; font-weight: 600;
  font-size: 12px; color: var(--text-3); letter-spacing: 0.3px; padding: 10px 10px;
  border-bottom: 1px solid var(--border-light); white-space: nowrap;
}
.loc-tbl tbody td {
  padding: 10px 10px; border-bottom: 1px solid var(--border-light); vertical-align: middle; color: var(--text);
  background: var(--white); white-space: nowrap; overflow: hidden; text-overflow: ellipsis;
}
.loc-tbl tbody tr.row-main:hover td { background: var(--surface-hover); }
.loc-tbl .state-cell { text-align: center; padding: 60px 10px; color: var(--text-3); font-size: 14px; background: var(--white); }
.loc-tbl .col-ops { white-space: nowrap; overflow: visible; }
.muted { color: var(--text-3); }
.sub { font-size: 11px; margin-top: 2px; }

.col-seq { width: 4%; }
.col-pl-name { width: 18%; }
.col-pl-route { width: 16%; }
.col-pl-assignee { width: 12%; }
.col-pl-type { width: 7%; }
.col-pl-cycle { width: 10%; }
.col-pl-time { width: 11%; }
.col-status { width: 7%; }
.col-ops { width: 15%; }

.type-pill { display: inline-flex; padding: 2px 8px; border-radius: 12px; font-size: 11.5px; font-weight: 500; }
.type-pill.recurring { background: #e0f2fe; color: #0369a1; }
.type-pill.single { background: #fef3c7; color: #b45309; }

.status-badge { display: inline-flex; align-items: center; gap: 5px; padding: 2px 9px; border-radius: 12px; font-size: 11.5px; font-weight: 550; white-space: nowrap; }
.status-badge::before { content: ''; width: 6px; height: 6px; border-radius: 50%; }
.status-badge.enabled { background: var(--success-bg); color: var(--success); }
.status-badge.enabled::before { background: var(--success); }
.status-badge.disabled { background: var(--surface); color: var(--text-3); }
.status-badge.disabled::before { background: var(--text-3); }

.action-link { font-size: 12.5px; font-weight: 500; color: var(--accent); cursor: pointer; padding: 4px 8px; border-radius: 4px; background: none; border: none; font-family: var(--font-cn); transition: all var(--duration) var(--ease); }
.action-link:hover { background: var(--surface); }
.action-link.accent2 { color: #0369a1; }
</style>
