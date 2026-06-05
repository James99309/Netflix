<!-- src/views/patrol/PatrolPlanDetail.vue — 巡更计划 详情 (Phase 3 Task 3.3) -->
<template>
  <PageLayout>
    <template #top>
      <NfBreadcrumb :items="[{ label: 'NetFlex', to: '/' }, { label: '巡更管理' }, { label: '巡更计划', to: '/patrol/plans' }, { label: plan ? plan.name : '计划详情' }]" />
      <div class="dt-topbar">
        <button class="ctrl" @click="router.push('/patrol/plans')">← 返回</button>
        <div class="dt-title">{{ plan ? plan.name : '—' }}
          <span v-if="plan" class="status-badge" :class="plan.status">{{ plan.status === 'enabled' ? '启用' : '停用' }}</span>
        </div>
        <span class="spacer"></span>
        <button class="ctrl" v-if="plan" @click="router.push('/patrol/plans/' + plan.id + '/edit')">编辑</button>
        <button class="ctrl" v-if="plan" @click="toggleStatus">{{ plan.status === 'enabled' ? '停用' : '启用' }}</button>
        <button class="ctrl ctrl-primary" v-if="plan" @click="genTask">生成任务</button>
      </div>
    </template>

    <div v-if="!plan" class="state-cell">{{ loading ? '加载中…' : '未找到计划' }}</div>
    <div v-else class="dt-body">
      <!-- 执行统计 -->
      <div class="stat-row">
        <div class="stat"><div class="sv">{{ stats.total }}</div><div class="sl">关联任务</div></div>
        <div class="stat"><div class="sv">{{ stats.completed }}</div><div class="sl">已完成</div></div>
        <div class="stat"><div class="sv warn">{{ stats.missed }}</div><div class="sl">漏巡</div></div>
        <div class="stat"><div class="sv ok">{{ stats.rate }}%</div><div class="sl">完成率</div></div>
      </div>

      <div class="card">
        <div class="card-h">基本信息</div>
        <div class="kv-grid">
          <div class="kv"><span class="k">描述</span><span class="v">{{ plan.description || '—' }}</span></div>
          <div class="kv"><span class="k">类型</span><span class="v">{{ plan.plan_type === 'recurring' ? '周期' : '单次' }}</span></div>
          <div class="kv"><span class="k">执行方式</span><span class="v">{{ plan.route_exec_mode === 'sequential' ? '顺序执行' : '并行执行' }}</span></div>
          <div class="kv"><span class="k">时段</span><span class="v">{{ plan.time_start }}–{{ plan.time_end }}</span></div>
          <div class="kv"><span class="k">周期</span><span class="v">{{ plan.rrule_text || '单次' }}</span></div>
          <div class="kv"><span class="k">生效区间</span><span class="v">{{ plan.valid_from }}{{ plan.plan_type === 'recurring' ? ' ~ ' + plan.valid_until : '' }}</span></div>
          <div class="kv"><span class="k">节假日</span><span class="v">{{ plan.holiday_policy === 'skip' ? '跳过' : '照常' }}</span></div>
          <div class="kv" v-if="plan.route_exec_mode === 'sequential'"><span class="k">路线间休息</span><span class="v">{{ plan.break_interval || 0 }} 分钟</span></div>
        </div>
      </div>

      <div class="card">
        <div class="card-h">路线与执行人</div>
        <table class="mini-tbl">
          <thead><tr><th>#</th><th>路线</th><th>点数</th><th>地图类型</th><th>执行人</th></tr></thead>
          <tbody>
            <tr v-for="(rid, i) in (plan.exec_order && plan.exec_order.length ? plan.exec_order : plan.route_ids)" :key="rid">
              <td class="muted">{{ i + 1 }}</td>
              <td><strong>{{ routeName(rid) }}</strong></td>
              <td class="muted">{{ routePoints(rid) }}</td>
              <td>{{ mapTypeLabel(routeMap[rid]?.map_type) }}</td>
              <td>{{ personName(plan.route_assign?.[rid]) }}</td>
            </tr>
          </tbody>
        </table>
      </div>

      <div class="card">
        <div class="card-h">覆盖范围预览</div>
        <PatrolRouteMap :routes="plannedRoutes" />
      </div>

      <div class="card">
        <div class="card-h">打卡参数</div>
        <div class="kv-grid">
          <div class="kv"><span class="k">点位顺序</span><span class="v">{{ plan.point_order === 'strict' ? '严格顺序' : '不限顺序' }}</span></div>
          <div class="kv"><span class="k">室外半径</span><span class="v">{{ plan.check_radius_out }} 米</span></div>
          <div class="kv"><span class="k">室内半径</span><span class="v">{{ plan.check_radius_in }} 米</span></div>
          <div class="kv"><span class="k">信标 RSSI</span><span class="v">{{ plan.beacon_rssi }} dBm</span></div>
          <div class="kv"><span class="k">超时阈值</span><span class="v">{{ plan.overtime_thr }} 分钟</span></div>
          <div class="kv"><span class="k">双重确认</span><span class="v">{{ plan.double_check ? '开启' : '关闭' }}</span></div>
        </div>
      </div>
    </div>
  </PageLayout>

  <NfToast v-model:visible="toast.visible" :message="toast.message" :type="toast.type" />
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import PageLayout from '../../components/PageLayout.vue'
import NfBreadcrumb from '../../components/NfBreadcrumb.vue'
import NfToast from '../../components/NfToast.vue'
import { patrolApi } from '../../api/patrol'
import { refData } from '../../services/patrol/refData'
import PatrolRouteMap from '../../components/patrol/PatrolRouteMap.vue'

const route = useRoute()
const router = useRouter()
const planId = computed(() => route.params.id)

const toast = reactive({ visible: false, message: '', type: 'success' })
function showToast(message, type = 'success') { toast.message = message; toast.type = type; toast.visible = true }

const plan = ref(null)
const routeMap = ref({})
const personMap = ref({})
const tasks = ref([])
const loading = ref(false)

function mapTypeLabel(t) { return ({ indoor: '室内', outdoor: '室外', indoor_outdoor: '室内外' })[t] || t || '—' }
function routeName(rid) { return routeMap.value[rid]?.name || rid }
function routePoints(rid) { return (routeMap.value[rid]?.points || []).length }
function personName(pid) { return personMap.value[pid] || (pid || '—') }

const stats = computed(() => {
  const ts = tasks.value
  const total = ts.length
  const completed = ts.filter(t => ['completed', 'exception'].includes(t.status)).length
  const missed = ts.filter(t => t.status === 'missed').length
  return { total, completed, missed, rate: total ? Math.round(completed / total * 1000) / 10 : 0 }
})

const plannedRoutes = computed(() => {
  if (!plan.value) return []
  const ids = plan.value.exec_order && plan.value.exec_order.length ? plan.value.exec_order : (plan.value.route_ids || [])
  return ids.map(id => routeMap.value[id]).filter(Boolean)
})
async function load() {
  loading.value = true
  try {
    const [p, routes, persons, allTasks] = await Promise.all([
      patrolApi.plans.get(planId.value), patrolApi.routes.list(), refData.personnel(), patrolApi.tasks.list(),
    ])
    plan.value = p
    const rm = {}; (routes || []).forEach(r => { rm[r.id] = r }); routeMap.value = rm
    const pm = {}; (persons || []).forEach(x => { pm[x.id] = x.name }); personMap.value = pm
    tasks.value = (allTasks || []).filter(t => t.plan_id === planId.value)
  } catch (e) { console.error('[PlanDetail] load', e) }
  finally { loading.value = false }
}
async function toggleStatus() {
  const next = plan.value.status === 'enabled' ? 'disabled' : 'enabled'
  try { await patrolApi.plans.update(plan.value.id, { status: next }); plan.value.status = next; showToast(next === 'enabled' ? '已启用' : '已停用') }
  catch { showToast('操作失败', 'error') }
}
async function genTask() {
  try { await patrolApi.plans.generateTask(plan.value.id); showToast('已生成今日任务'); load() }
  catch { showToast('生成失败', 'error') }
}
onMounted(load)
</script>

<style scoped>
.dt-topbar { display: flex; align-items: center; gap: 10px; padding: 6px 0 10px; }
.dt-title { font-size: 16px; font-weight: 600; color: var(--text); display: inline-flex; align-items: center; gap: 10px; font-family: var(--font-cn); }
.spacer { flex: 1; }
.ctrl { display: inline-flex; align-items: center; height: 32px; padding: 0 14px; border-radius: var(--radius-sm); border: 1px solid var(--border); background: var(--white); color: var(--text); font-size: 13px; font-family: var(--font-cn); cursor: pointer; }
.ctrl:hover { background: var(--surface); }
.ctrl-primary { background: var(--black); color: var(--bg); border-color: var(--black); font-weight: 600; }
.state-cell { text-align: center; padding: 60px; color: var(--text-3); }

.dt-body { font-family: var(--font-cn); display: flex; flex-direction: column; gap: 16px; padding-bottom: 24px; }
.stat-row { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; }
.stat { background: var(--white); border: 1px solid var(--border-light); border-radius: var(--radius); padding: 16px; text-align: center; }
.sv { font-size: 24px; font-weight: 700; color: var(--text); font-family: var(--font-num); }
.sv.ok { color: var(--success); }
.sv.warn { color: #b45309; }
.sl { font-size: 12px; color: var(--text-3); margin-top: 4px; }

.card { background: var(--white); border: 1px solid var(--border-light); border-radius: var(--radius); overflow: hidden; }
.card-h { padding: 12px 16px; font-size: 13px; font-weight: 600; color: var(--text); border-bottom: 1px solid var(--border-light); background: var(--surface); }
.kv-grid { display: grid; grid-template-columns: repeat(2, 1fr); }
.kv { display: flex; gap: 12px; padding: 11px 16px; border-bottom: 1px solid var(--border-light); font-size: 13px; }
.kv .k { width: 90px; flex-shrink: 0; color: var(--text-3); }
.kv .v { color: var(--text); }

.mini-tbl { width: 100%; border-collapse: separate; border-spacing: 0; font-size: 13px; }
.mini-tbl thead th { text-align: left; font-size: 12px; color: var(--text-3); font-weight: 600; padding: 9px 16px; background: var(--white); border-bottom: 1px solid var(--border-light); }
.mini-tbl tbody td { padding: 9px 16px; border-bottom: 1px solid var(--border-light); color: var(--text); }
.mini-tbl tbody tr:last-child td { border-bottom: none; }
.muted { color: var(--text-3); }

.status-badge { display: inline-flex; align-items: center; gap: 5px; padding: 2px 9px; border-radius: 12px; font-size: 11.5px; font-weight: 550; }
.status-badge::before { content: ''; width: 6px; height: 6px; border-radius: 50%; }
.status-badge.enabled { background: var(--success-bg); color: var(--success); }
.status-badge.enabled::before { background: var(--success); }
.status-badge.disabled { background: var(--surface); color: var(--text-3); }
.status-badge.disabled::before { background: var(--text-3); }
</style>
