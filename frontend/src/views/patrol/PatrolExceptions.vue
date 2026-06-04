<!-- src/views/patrol/PatrolExceptions.vue — 异常处置 列表 (Phase 5 Task 5.1) -->
<template>
  <PageLayout>
    <template #top>
      <NfBreadcrumb :items="[{ label: 'NetFlex', to: '/' }, { label: '巡更管理' }, { label: '异常处置' }]" />
      <div class="tabs-bar">
        <span class="page-title">异常处置 <span class="tab-num">{{ pendingCount }} 待处理</span></span>
      </div>
      <div class="toolbar">
        <div class="filters">
          <NfSelect v-model="filters.type" :options="typeOptions" placeholder="全部类型" compact />
          <NfSelect v-model="filters.severity" :options="severityOptions" placeholder="全部级别" compact />
          <NfSelect v-model="filters.status" :options="statusOptions" placeholder="全部状态" compact />
          <input v-model="filters.from" type="date" class="ctrl" />
          <span class="unit">至</span>
          <input v-model="filters.to" type="date" class="ctrl" />
        </div>
      </div>
    </template>

    <div class="table-wrap">
      <table class="loc-tbl">
        <thead><tr>
          <th class="col-seq">#</th><th>类型</th><th>所属计划</th><th>点位</th><th>巡更员</th><th class="col-sev">严重</th><th>发生时间</th><th class="col-status">状态</th><th class="col-ops">操作</th>
        </tr></thead>
        <tbody>
          <template v-if="loading"><tr><td colspan="9" class="state-cell">加载中…</td></tr></template>
          <template v-else-if="!filteredEx.length"><tr><td colspan="9" class="state-cell">暂无异常</td></tr></template>
          <template v-else>
            <tr v-for="(ex, i) in pagedEx" :key="ex.id" class="row-main">
              <td class="col-seq muted">{{ (page - 1) * pageSize + i + 1 }}</td>
              <td><span class="ex-type">{{ exTypeLabel(ex.type) }}</span></td>
              <td>{{ ex.plan_name || '—' }}</td>
              <td><strong>{{ ex.checkpoint_name || '—' }}</strong></td>
              <td>{{ ex.staff_name || '—' }}</td>
              <td class="col-sev"><span class="sev" :class="ex.severity">{{ sevLabel(ex.severity) }}</span></td>
              <td class="muted">{{ fmt(ex.created_at) }}</td>
              <td class="col-status"><span class="ehd-status" :class="ex.status">{{ exStatusLabel(ex.status) }}</span></td>
              <td class="col-ops">
                <button v-if="ex.status === 'pending'" class="action-link" @click="openDrawer(ex)">处理</button>
                <button v-else class="action-link" @click="openDrawer(ex)">查看</button>
              </td>
            </tr>
          </template>
        </tbody>
      </table>
    </div>

    <template #bottom>
      <NfPagination v-if="filteredEx.length > 0" :total="filteredEx.length" v-model:page="page" v-model:page-size="pageSize" />
    </template>
  </PageLayout>

  <ExceptionHandleDrawer v-model:visible="drawerVisible" :exception="activeEx" @handled="onHandled" />
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import PageLayout from '../../components/PageLayout.vue'
import NfBreadcrumb from '../../components/NfBreadcrumb.vue'
import NfSelect from '../../components/NfSelect.vue'
import NfPagination from '../../components/NfPagination.vue'
import ExceptionHandleDrawer from '../../components/patrol/ExceptionHandleDrawer.vue'
import { patrolApi } from '../../api/patrol'

const route = useRoute()
const allEx = ref([])
const loading = ref(false)
const filters = reactive({ type: '', severity: '', status: '', from: '', to: '' })
const page = ref(1)
const pageSize = ref(10)

const EX_TYPE = { missed: '漏检', delayed: '迟到', skip: '跳点', overtime: '超时', suspicious: '轨迹异常', report: '上报', duplicate: '重复打卡' }
function exTypeLabel(t) { return EX_TYPE[t] || t }
function sevLabel(s) { return ({ high: '高', medium: '中', low: '低' })[s] || s }
function exStatusLabel(s) { return ({ pending: '待处理', handled: '已处理', closed: '已关闭' })[s] || s }
function fmt(t) { if (!t) return '—'; const d = new Date(t); return isNaN(d) ? t : d.toLocaleString('zh-CN', { hour12: false, year: '2-digit', month: '2-digit', day: '2-digit', hour: '2-digit', minute: '2-digit' }) }

const typeOptions = [{ value: '', label: '全部类型' }, ...Object.entries(EX_TYPE).map(([v, l]) => ({ value: v, label: l }))]
const severityOptions = [{ value: '', label: '全部级别' }, { value: 'high', label: '高' }, { value: 'medium', label: '中' }, { value: 'low', label: '低' }]
const statusOptions = [{ value: '', label: '全部状态' }, { value: 'pending', label: '待处理' }, { value: 'handled', label: '已处理' }, { value: 'closed', label: '已关闭' }]

function dateOf(ex) { return (ex.created_at || '').slice(0, 10) }
const filteredEx = computed(() => allEx.value.filter(ex => {
  if (filters.type && ex.type !== filters.type) return false
  if (filters.severity && ex.severity !== filters.severity) return false
  if (filters.status && ex.status !== filters.status) return false
  if (filters.from && dateOf(ex) < filters.from) return false
  if (filters.to && dateOf(ex) > filters.to) return false
  return true
}).sort((a, b) => (b.created_at || '').localeCompare(a.created_at || '')))
const pagedEx = computed(() => { const s = (page.value - 1) * pageSize.value; return filteredEx.value.slice(s, s + pageSize.value) })
const pendingCount = computed(() => allEx.value.filter(e => e.status === 'pending').length)

const drawerVisible = ref(false)
const activeEx = ref(null)
function openDrawer(ex) { activeEx.value = ex; drawerVisible.value = true }
async function onHandled() { await load() }

async function load() {
  loading.value = true
  try { allEx.value = await patrolApi.exceptions.list() || [] }
  catch (e) { console.error('[PatrolExceptions] load', e) }
  finally { loading.value = false }
}
onMounted(async () => {
  await load()
  const openId = route.query.open
  if (openId) { const ex = allEx.value.find(e => String(e.id) === String(openId)); if (ex) openDrawer(ex) }
})
</script>

<style scoped>
.tabs-bar { display: flex; align-items: center; border-bottom: 1px solid var(--border-light); margin: 0 0 12px; }
.page-title { display: inline-flex; align-items: center; gap: 8px; padding: 10px 0; font-size: 15px; font-weight: 600; color: var(--text); font-family: var(--font-cn); }
.tab-num { display: inline-flex; align-items: center; justify-content: center; min-width: 18px; height: 18px; padding: 0 8px; border-radius: 9px; background: #fffbeb; color: #b45309; font-size: 11px; }
.toolbar { display: flex; gap: 12px; margin-bottom: 8px; }
.filters { display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.unit { font-size: 12px; color: var(--text-3); }
.ctrl { display: inline-flex; align-items: center; height: 32px; padding: 0 12px; border-radius: var(--radius-sm); border: 1px solid var(--border); background: var(--white); color: var(--text); font-size: 13px; font-family: var(--font-cn); cursor: pointer; }

.table-wrap { width: 100%; }
.loc-tbl { width: 100%; border-collapse: separate; border-spacing: 0; font-size: 13px; font-family: var(--font-cn); background: var(--white); }
.loc-tbl thead th { position: sticky; top: 0; z-index: 1; background: var(--surface); text-align: left; font-weight: 600; font-size: 12px; color: var(--text-3); padding: 10px; border-bottom: 1px solid var(--border-light); white-space: nowrap; }
.loc-tbl tbody td { padding: 10px; border-bottom: 1px solid var(--border-light); color: var(--text); background: var(--white); white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
.loc-tbl tbody tr.row-main:hover td { background: var(--surface-hover); }
.loc-tbl .state-cell { text-align: center; padding: 60px 10px; color: var(--text-3); }
.col-seq { width: 4%; } .col-sev { width: 7%; } .col-status { width: 9%; } .col-ops { width: 9%; white-space: nowrap; }
.muted { color: var(--text-3); }
.action-link { font-size: 12.5px; font-weight: 500; color: var(--accent); cursor: pointer; padding: 4px 8px; border-radius: 4px; background: none; border: none; font-family: var(--font-cn); }
.action-link:hover { background: var(--surface); }

.ex-type { display: inline-flex; padding: 2px 9px; border-radius: 10px; font-size: 11.5px; background: #eef2ff; color: #4338ca; }
.sev { display: inline-flex; padding: 2px 9px; border-radius: 10px; font-size: 11.5px; }
.sev.high { background: #fef2f2; color: #b91c1c; } .sev.medium { background: #fffbeb; color: #b45309; } .sev.low { background: var(--surface); color: var(--text-3); }
.ehd-status { display: inline-flex; padding: 2px 9px; border-radius: 10px; font-size: 11.5px; }
.ehd-status.pending { background: #fffbeb; color: #b45309; } .ehd-status.handled { background: #ecfdf5; color: #047857; } .ehd-status.closed { background: var(--surface); color: var(--text-3); }
</style>
