<!-- src/views/patrol/PatrolPlanEditor.vue — 巡更计划 5 步向导 (Phase 3 Task 3.2) -->
<template>
  <PageLayout>
    <template #top>
      <NfBreadcrumb :items="[{ label: 'NetFlex', to: '/' }, { label: '巡更管理' }, { label: '巡更计划', to: '/patrol/plans' }, { label: isEdit ? '编辑计划' : '新建计划' }]" />
      <div class="ed-topbar">
        <button class="ctrl" @click="router.push('/patrol/plans')">← 返回</button>
        <div class="ed-title">{{ isEdit ? '编辑巡更计划' : '新建巡更计划' }}</div>
      </div>
      <!-- 步骤条 -->
      <div class="stepbar">
        <button v-for="(s, i) in steps" :key="i" class="step" :class="{ active: step === i + 1, done: step > i + 1 }" @click="step = i + 1">
          <span class="step-no">{{ step > i + 1 ? '✓' : i + 1 }}</span>
          <span class="step-label">{{ s }}</span>
        </button>
      </div>
    </template>

    <div class="ed-body">
      <!-- ① 基本信息 + 关联路线 -->
      <section v-show="step === 1" class="panel">
        <div class="frow"><label class="flabel">计划名称 <i class="req">*</i></label><input v-model="form.name" class="finput" placeholder="如：日间巡查" /></div>
        <div class="frow"><label class="flabel">描述</label><input v-model="form.description" class="finput" placeholder="选填" /></div>
        <div class="frow"><label class="flabel">计划类型</label>
          <div class="seg">
            <button :class="{ on: form.plan_type === 'recurring' }" @click="form.plan_type = 'recurring'">周期</button>
            <button :class="{ on: form.plan_type === 'single' }" @click="form.plan_type = 'single'">单次</button>
          </div>
        </div>
        <div class="frow"><label class="flabel">执行方式</label>
          <div class="seg">
            <button :class="{ on: form.route_exec_mode === 'sequential' }" @click="form.route_exec_mode = 'sequential'">顺序执行</button>
            <button :class="{ on: form.route_exec_mode === 'parallel' }" @click="form.route_exec_mode = 'parallel'">并行执行</button>
          </div>
          <span class="hint">顺序：一人依次走完各路线；并行：多人各自负责一条路线</span>
        </div>
        <div v-if="form.route_exec_mode === 'sequential'" class="frow">
          <label class="flabel">路线间休息</label>
          <input v-model.number="form.break_interval" type="number" min="0" class="finput sm" /> <span class="unit">分钟</span>
        </div>

        <div class="frow col">
          <label class="flabel">关联路线 <i class="req">*</i></label>
          <div class="route-pick">
            <div v-if="!routes.length" class="empty-mini">暂无可选路线，请先到「点位与路线」创建</div>
            <label v-for="r in routes" :key="r.id" class="route-opt">
              <input type="checkbox" :checked="form.route_ids.includes(r.id)" @change="toggleRoute(r.id)" />
              <span class="ro-name">{{ r.name }}</span>
              <span class="ro-meta muted">{{ (r.points || []).length }} 点 · {{ mapTypeLabel(r.map_type) }}</span>
            </label>
          </div>
        </div>
        <div v-if="form.route_ids.length > 1" class="frow col">
          <label class="flabel">执行顺序</label>
          <div class="order-list">
            <div v-for="(rid, i) in form.route_ids" :key="rid" class="order-row">
              <span class="order-badge">{{ i + 1 }}</span>
              <span class="ro-name">{{ routeName(rid) }}</span>
              <span class="spacer"></span>
              <button class="mini" :disabled="i === 0" @click="moveRoute(i, -1)">↑</button>
              <button class="mini" :disabled="i === form.route_ids.length - 1" @click="moveRoute(i, 1)">↓</button>
            </div>
          </div>
        </div>
      </section>

      <!-- ② 时间 + 周期 -->
      <section v-show="step === 2" class="panel">
        <div class="frow"><label class="flabel">巡更时段 <i class="req">*</i></label>
          <input v-model="form.time_start" type="time" class="finput sm" /> <span class="unit">至</span>
          <input v-model="form.time_end" type="time" class="finput sm" />
        </div>

        <template v-if="form.plan_type === 'recurring'">
          <div class="frow"><label class="flabel">重复周期</label>
            <NfSelect v-model="freq" :options="freqOptions" compact />
          </div>
          <div v-if="freq === 'everyN'" class="frow"><label class="flabel">间隔</label>
            每 <input v-model.number="everyN" type="number" min="1" class="finput xs" /> 天
          </div>
          <div v-if="freq === 'weekly'" class="frow"><label class="flabel">星期</label>
            <div class="wd-pick">
              <button v-for="(w, i) in WD" :key="i" class="wd" :class="{ on: weekdays.includes(i) }" @click="toggleWd(i)">{{ w }}</button>
            </div>
          </div>
          <div v-if="freq === 'monthly'" class="frow"><label class="flabel">每月几号</label>
            <input v-model="monthDays" class="finput sm" placeholder="如 1,15" /> <span class="unit">日</span>
          </div>
          <div class="frow"><label class="flabel">生效区间 <i class="req">*</i></label>
            <input v-model="form.valid_from" type="date" class="finput sm" /> <span class="unit">至</span>
            <input v-model="form.valid_until" type="date" class="finput sm" />
          </div>
          <div class="frow"><label class="flabel">节假日</label>
            <div class="seg">
              <button :class="{ on: form.holiday_policy === 'skip' }" @click="form.holiday_policy = 'skip'">跳过</button>
              <button :class="{ on: form.holiday_policy === 'normal' }" @click="form.holiday_policy = 'normal'">照常</button>
            </div>
          </div>
        </template>
        <template v-else>
          <div class="frow"><label class="flabel">执行日期 <i class="req">*</i></label>
            <input v-model="form.valid_from" type="date" class="finput sm" />
          </div>
        </template>
        <div class="frow"><label class="flabel">周期预览</label><span class="rrule-prev">{{ rruleText || '单次' }}</span></div>
      </section>

      <!-- ③ 人员分配 -->
      <section v-show="step === 3" class="panel">
        <template v-if="form.route_exec_mode === 'sequential'">
          <div class="frow"><label class="flabel">执行人 <i class="req">*</i></label>
            <NfSelect v-model="seqAssignee" :options="personOptions" placeholder="选择执行人" compact />
            <span class="hint">顺序执行：同一人依次走完全部 {{ form.route_ids.length }} 条路线</span>
          </div>
        </template>
        <template v-else>
          <div class="frow col"><label class="flabel">逐路线分配 <i class="req">*</i></label>
            <div v-if="!form.route_ids.length" class="empty-mini">请先在第①步选择路线</div>
            <div v-for="rid in form.route_ids" :key="rid" class="assign-row">
              <span class="ro-name">{{ routeName(rid) }}</span>
              <NfSelect :model-value="form.route_assign[rid] || ''" :options="personOptions" placeholder="选择执行人" compact
                        @update:model-value="v => form.route_assign[rid] = v" />
            </div>
          </div>
        </template>
      </section>

      <!-- ④ 打卡参数 -->
      <section v-show="step === 4" class="panel">
        <div class="frow"><label class="flabel">点位顺序</label>
          <div class="seg">
            <button :class="{ on: form.point_order === 'strict' }" @click="form.point_order = 'strict'">严格顺序</button>
            <button :class="{ on: form.point_order === 'loose' }" @click="form.point_order = 'loose'">不限顺序</button>
          </div>
        </div>
        <div class="frow"><label class="flabel">室外打卡半径</label><input v-model.number="form.check_radius_out" type="number" min="1" class="finput xs" /> <span class="unit">米</span></div>
        <div class="frow"><label class="flabel">室内打卡半径</label><input v-model.number="form.check_radius_in" type="number" min="1" class="finput xs" /> <span class="unit">米</span></div>
        <div class="frow"><label class="flabel">信标 RSSI 阈值</label><input v-model.number="form.beacon_rssi" type="number" class="finput xs" /> <span class="unit">dBm</span></div>
        <div class="frow"><label class="flabel">超时阈值</label><input v-model.number="form.overtime_thr" type="number" min="0" class="finput xs" /> <span class="unit">分钟</span></div>
        <div class="frow"><label class="flabel">双重确认</label>
          <button class="toggle" :class="{ on: form.double_check }" @click="form.double_check = !form.double_check">
            <span class="knob"></span></button>
          <span class="hint">开启后需信标 + 拍照双重确认到点</span>
        </div>
      </section>

      <!-- ⑤ 校验预览 -->
      <section v-show="step === 5" class="panel">
        <div class="prev-grid">
          <div class="pv"><span class="pk">名称</span><span class="pvv">{{ form.name || '—' }}</span></div>
          <div class="pv"><span class="pk">类型</span><span class="pvv">{{ form.plan_type === 'recurring' ? '周期' : '单次' }} · {{ form.route_exec_mode === 'sequential' ? '顺序' : '并行' }}</span></div>
          <div class="pv"><span class="pk">路线</span><span class="pvv">{{ form.route_ids.map(routeName).join(' / ') || '—' }}</span></div>
          <div class="pv"><span class="pk">时段</span><span class="pvv">{{ form.time_start }}–{{ form.time_end }}</span></div>
          <div class="pv"><span class="pk">周期</span><span class="pvv">{{ rruleText || '单次' }}</span></div>
          <div class="pv"><span class="pk">生效</span><span class="pvv">{{ form.valid_from }}{{ form.plan_type === 'recurring' ? ' ~ ' + form.valid_until : '' }}</span></div>
          <div class="pv"><span class="pk">执行人</span><span class="pvv">{{ assigneePreview }}</span></div>
          <div class="pv"><span class="pk">打卡</span><span class="pvv">{{ form.point_order === 'strict' ? '严格顺序' : '不限顺序' }} · 室外{{ form.check_radius_out }}m / 室内{{ form.check_radius_in }}m · RSSI {{ form.beacon_rssi }} · {{ form.double_check ? '双重确认' : '单次确认' }}</span></div>
        </div>

        <div v-if="errors.length" class="check-box err">
          <div class="cb-title">✕ 以下问题需修正后才能保存</div>
          <div v-for="(e, i) in errors" :key="i" class="cb-item">· {{ e }}</div>
        </div>
        <div v-if="warnings.length" class="check-box warn">
          <div class="cb-title">⚠ 预警（不阻止保存）</div>
          <div v-for="(w, i) in warnings" :key="i" class="cb-item">· {{ w }}</div>
        </div>
        <div v-if="!errors.length && !warnings.length" class="check-box okk">✓ 校验通过，可保存</div>
      </section>
    </div>

    <template #bottom>
      <div class="ed-footer">
        <button class="ctrl" v-if="step > 1" @click="step--">上一步</button>
        <span class="spacer"></span>
        <button class="ctrl" v-if="step < 5" @click="step++">下一步</button>
        <button class="ctrl ctrl-primary" v-if="step === 5" :disabled="errors.length > 0 || saving" @click="save">
          {{ saving ? '保存中…' : '保存计划' }}
        </button>
      </div>
    </template>
  </PageLayout>

  <NfToast v-model:visible="toast.visible" :message="toast.message" :type="toast.type" />
</template>

<script setup>
import { ref, reactive, computed, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import PageLayout from '../../components/PageLayout.vue'
import NfBreadcrumb from '../../components/NfBreadcrumb.vue'
import NfSelect from '../../components/NfSelect.vue'
import NfToast from '../../components/NfToast.vue'
import { patrolApi } from '../../api/patrol'
import { refData } from '../../services/patrol/refData'

const route = useRoute()
const router = useRouter()
const editId = computed(() => route.params.id || null)
const isEdit = computed(() => !!editId.value)

const toast = reactive({ visible: false, message: '', type: 'success' })
function showToast(message, type = 'success') { toast.message = message; toast.type = type; toast.visible = true }

const steps = ['基本信息', '时间周期', '人员分配', '打卡参数', '校验预览']
const step = ref(1)
const saving = ref(false)

const routes = ref([])
const persons = ref([])
const checkpointsMap = ref({})   // id -> checkpoint (for device-unbound warn)
const otherPlans = ref([])

const form = reactive({
  name: '', description: '', plan_type: 'recurring',
  route_ids: [], route_exec_mode: 'sequential', break_interval: 0,
  time_start: '09:00', time_end: '12:00', rrule_text: '',
  valid_from: '', valid_until: '', holiday_policy: 'skip',
  route_assign: {},
  point_order: 'strict', check_radius_out: 20, check_radius_in: 10,
  beacon_rssi: -75, double_check: false, overtime_thr: 5,
  status: 'enabled',
})

// rrule builder
const WD = ['一', '二', '三', '四', '五', '六', '日']
const freq = ref('daily')
const everyN = ref(2)
const weekdays = ref([])
const monthDays = ref('')
const freqOptions = [
  { value: 'daily', label: '每天' },
  { value: 'everyN', label: '每 N 天' },
  { value: 'weekly', label: '每周（按星期）' },
  { value: 'monthly', label: '每月（按日）' },
]
function toggleWd(i) { const a = weekdays.value; const k = a.indexOf(i); if (k >= 0) a.splice(k, 1); else { a.push(i); a.sort((x, y) => x - y) } }
const rruleText = computed(() => {
  if (form.plan_type === 'single') return ''
  if (freq.value === 'daily') return '每天'
  if (freq.value === 'everyN') return `每${everyN.value || 2}天`
  if (freq.value === 'weekly') return weekdays.value.length ? ('每周' + weekdays.value.map(i => WD[i]).join('')) : '每周'
  if (freq.value === 'monthly') return monthDays.value ? `每月${monthDays.value}日` : '每月'
  return ''
})
function parseRrule(s) {
  if (!s) { freq.value = 'daily'; return }
  if (s === '每天') { freq.value = 'daily'; return }
  let m = s.match(/^每(\d+)天$/); if (m) { freq.value = 'everyN'; everyN.value = +m[1]; return }
  if (s.startsWith('每周')) { freq.value = 'weekly'; weekdays.value = s.slice(2).split('').map(c => WD.indexOf(c)).filter(i => i >= 0); return }
  m = s.match(/^每月(.+)日$/); if (m) { freq.value = 'monthly'; monthDays.value = m[1]; return }
  freq.value = 'daily'
}

// routes
function mapTypeLabel(t) { return ({ indoor: '室内', outdoor: '室外', indoor_outdoor: '室内外' })[t] || t || '—' }
function routeName(rid) { return routes.value.find(r => r.id === rid)?.name || rid }
function toggleRoute(rid) {
  const a = form.route_ids; const k = a.indexOf(rid)
  if (k >= 0) { a.splice(k, 1); delete form.route_assign[rid] }
  else { a.push(rid) }
}
function moveRoute(i, dir) {
  const a = form.route_ids; const j = i + dir
  if (j < 0 || j >= a.length) return
  ;[a[i], a[j]] = [a[j], a[i]]
}

const personOptions = computed(() => persons.value.map(p => ({ value: p.id, label: p.name })))
function personName(pid) { return persons.value.find(p => p.id === pid)?.name || pid }

// sequential single assignee proxy
const seqAssignee = computed({
  get: () => form.route_ids.length ? (form.route_assign[form.route_ids[0]] || '') : '',
  set: (v) => { form.route_ids.forEach(rid => { form.route_assign[rid] = v }) },
})
const assigneePreview = computed(() => {
  const ids = [...new Set(Object.values(form.route_assign))].filter(Boolean)
  return ids.map(personName).join('、') || '—'
})

// validation
function toMin(t) { const [a, b] = (t || '0:0').split(':').map(Number); return a * 60 + b }
function timeOverlap(s1, e1, s2, e2) {
  if (!s1 || !e1 || !s2 || !e2) return false
  let a = toMin(s1), b = toMin(e1), c = toMin(s2), d = toMin(e2)
  if (b <= a) b += 1440; if (d <= c) d += 1440
  return a < d && c < b
}
const errors = computed(() => {
  const e = []
  if (!form.name.trim()) e.push('计划名称不能为空')
  if (!form.route_ids.length) e.push('请至少选择一条路线')
  if (!form.time_start || !form.time_end) e.push('请设置巡更时段')
  if (!form.valid_from) e.push(form.plan_type === 'single' ? '请设置执行日期' : '请设置生效开始日期')
  for (const rid of form.route_ids) if (!form.route_assign[rid]) e.push(`路线「${routeName(rid)}」未分配执行人`)
  return e
})
const warnings = computed(() => {
  const w = []
  const myIds = [...new Set(Object.values(form.route_assign))].filter(Boolean)
  for (const pid of myIds) {
    for (const op of otherPlans.value) {
      if (op.id === editId.value) continue
      if (op.status !== 'enabled') continue
      if (!Object.values(op.route_assign || {}).includes(pid)) continue
      if (timeOverlap(form.time_start, form.time_end, op.time_start, op.time_end))
        w.push(`${personName(pid)} 与计划「${op.name}」时段重叠（${op.time_start}–${op.time_end}）`)
    }
  }
  for (const rid of form.route_ids) {
    const r = routes.value.find(x => x.id === rid); if (!r) continue
    const hasVirtual = (r.points || []).some(p => checkpointsMap.value[p.checkpoint_id]?.source_type === 'virtual')
    if (hasVirtual) w.push(`路线「${routeName(rid)}」含虚拟点，无设备信标校验`)
  }
  return w
})

async function load() {
  const [rs, ps, cps, pls] = await Promise.all([
    patrolApi.routes.list(), refData.personnel(), patrolApi.checkpoints.list(), patrolApi.plans.list(),
  ])
  routes.value = rs || []
  persons.value = ps || []
  const cm = {}; (cps || []).forEach(c => { cm[c.id] = c }); checkpointsMap.value = cm
  otherPlans.value = pls || []

  if (isEdit.value) {
    const p = await patrolApi.plans.get(editId.value)
    if (p) {
      Object.assign(form, {
        name: p.name || '', description: p.description || '', plan_type: p.plan_type || 'recurring',
        route_ids: [...(p.exec_order && p.exec_order.length ? p.exec_order : (p.route_ids || []))],
        route_exec_mode: p.route_exec_mode || 'sequential', break_interval: p.break_interval ?? 0,
        time_start: p.time_start || '09:00', time_end: p.time_end || '12:00', rrule_text: p.rrule_text || '',
        valid_from: p.valid_from || '', valid_until: p.valid_until || '', holiday_policy: p.holiday_policy || 'skip',
        route_assign: { ...(p.route_assign || {}) },
        point_order: p.point_order || 'strict', check_radius_out: p.check_radius_out ?? 20, check_radius_in: p.check_radius_in ?? 10,
        beacon_rssi: p.beacon_rssi ?? -75, double_check: !!p.double_check, overtime_thr: p.overtime_thr ?? 5,
        status: p.status || 'enabled',
      })
      parseRrule(p.rrule_text)
    }
  }
}

async function save() {
  if (errors.value.length) { showToast('请先修正校验问题', 'error'); return }
  saving.value = true
  const payload = {
    name: form.name.trim(), description: form.description, plan_type: form.plan_type,
    route_ids: [...form.route_ids], exec_order: [...form.route_ids], route_exec_mode: form.route_exec_mode,
    break_interval: form.break_interval || 0,
    time_start: form.time_start, time_end: form.time_end, rrule_text: rruleText.value,
    valid_from: form.valid_from, valid_until: form.plan_type === 'single' ? form.valid_from : form.valid_until,
    holiday_policy: form.holiday_policy,
    route_assign: Object.fromEntries(form.route_ids.map(rid => [rid, form.route_assign[rid]])),
    point_order: form.point_order, check_radius_out: form.check_radius_out, check_radius_in: form.check_radius_in,
    beacon_rssi: form.beacon_rssi, double_check: form.double_check, overtime_thr: form.overtime_thr,
    status: form.status,
  }
  try {
    if (isEdit.value) { await patrolApi.plans.update(editId.value, payload); showToast('计划已更新') }
    else { await patrolApi.plans.create(payload); showToast('计划已创建') }
    setTimeout(() => router.push('/patrol/plans'), 700)
  } catch (e) { console.error('[PlanEditor] save', e); showToast('保存失败', 'error') }
  finally { saving.value = false }
}

onMounted(load)
</script>

<style scoped>
.ed-topbar { display: flex; align-items: center; gap: 12px; padding: 6px 0 10px; }
.ed-title { font-size: 15px; font-weight: 600; color: var(--text); font-family: var(--font-cn); }

.stepbar { display: flex; gap: 4px; border-bottom: 1px solid var(--border-light); padding-bottom: 0; }
.step { display: inline-flex; align-items: center; gap: 8px; padding: 8px 16px; background: none; border: none; cursor: pointer; border-bottom: 2px solid transparent; margin-bottom: -1px; font-family: var(--font-cn); }
.step-no { width: 20px; height: 20px; border-radius: 50%; display: inline-flex; align-items: center; justify-content: center; font-size: 12px; font-weight: 700; background: var(--surface); color: var(--text-3); }
.step-label { font-size: 13px; color: var(--text-3); }
.step.active { border-bottom-color: var(--accent); }
.step.active .step-no { background: var(--accent); color: #fff; }
.step.active .step-label { color: var(--text); font-weight: 600; }
.step.done .step-no { background: var(--success); color: #fff; }

.ed-body { padding: 16px 2px; font-family: var(--font-cn); }
.panel { max-width: 720px; }
.frow { display: flex; align-items: center; gap: 10px; margin-bottom: 16px; }
.frow.col { flex-direction: column; align-items: stretch; gap: 8px; }
.flabel { width: 110px; flex-shrink: 0; font-size: 13px; color: var(--text-2); }
.frow.col .flabel { width: auto; }
.req { color: var(--accent); font-style: normal; }
.hint { font-size: 12px; color: var(--text-3); }
.unit { font-size: 12px; color: var(--text-3); }

.finput { height: 32px; padding: 0 10px; border: 1px solid var(--border); border-radius: var(--radius-sm); background: var(--white); color: var(--text); font-size: 13px; outline: none; flex: 1; min-width: 0; font-family: var(--font-cn); }
.finput:focus { border-color: var(--accent); }
.finput.sm { flex: none; width: 150px; }
.finput.xs { flex: none; width: 90px; }

.seg { display: inline-flex; border: 1px solid var(--border); border-radius: var(--radius-sm); overflow: hidden; }
.seg button { padding: 6px 16px; background: var(--white); border: none; border-right: 1px solid var(--border); font-size: 13px; color: var(--text-2); cursor: pointer; font-family: var(--font-cn); }
.seg button:last-child { border-right: none; }
.seg button.on { background: var(--accent); color: #fff; }

.toggle { width: 40px; height: 22px; border-radius: 11px; background: var(--border); border: none; position: relative; cursor: pointer; transition: background .15s; }
.toggle.on { background: var(--success); }
.toggle .knob { position: absolute; top: 2px; left: 2px; width: 18px; height: 18px; border-radius: 50%; background: #fff; transition: left .15s; }
.toggle.on .knob { left: 20px; }

.route-pick { border: 1px solid var(--border-light); border-radius: var(--radius-sm); max-height: 220px; overflow-y: auto; }
.route-opt { display: flex; align-items: center; gap: 10px; padding: 9px 12px; border-bottom: 1px solid var(--border-light); cursor: pointer; }
.route-opt:last-child { border-bottom: none; }
.route-opt:hover { background: var(--surface-hover); }
.ro-name { font-size: 13px; color: var(--text); }
.ro-meta { font-size: 11.5px; margin-left: auto; }
.empty-mini { padding: 16px; text-align: center; color: var(--text-3); font-size: 12.5px; }

.order-list { border: 1px solid var(--border-light); border-radius: var(--radius-sm); }
.order-row { display: flex; align-items: center; gap: 10px; padding: 8px 12px; border-bottom: 1px solid var(--border-light); }
.order-row:last-child { border-bottom: none; }
.order-badge { width: 20px; height: 20px; border-radius: 50%; background: var(--accent); color: #fff; font-size: 11px; font-weight: 700; display: inline-flex; align-items: center; justify-content: center; }
.spacer { flex: 1; }
.mini { width: 26px; height: 26px; border: 1px solid var(--border); background: var(--white); border-radius: 6px; cursor: pointer; color: var(--text-2); }
.mini:disabled { opacity: .4; cursor: not-allowed; }

.wd-pick { display: inline-flex; gap: 6px; }
.wd { width: 32px; height: 32px; border: 1px solid var(--border); background: var(--white); border-radius: 6px; cursor: pointer; font-size: 13px; color: var(--text-2); font-family: var(--font-cn); }
.wd.on { background: var(--accent); color: #fff; border-color: var(--accent); }
.rrule-prev { font-size: 13px; color: var(--text); font-weight: 600; }

.assign-row { display: flex; align-items: center; gap: 12px; padding: 8px 0; border-bottom: 1px solid var(--border-light); }
.assign-row .ro-name { width: 200px; }

.prev-grid { display: grid; grid-template-columns: 1fr; gap: 0; border: 1px solid var(--border-light); border-radius: var(--radius-sm); margin-bottom: 16px; }
.pv { display: flex; gap: 12px; padding: 9px 14px; border-bottom: 1px solid var(--border-light); font-size: 13px; }
.pv:last-child { border-bottom: none; }
.pk { width: 70px; flex-shrink: 0; color: var(--text-3); }
.pvv { color: var(--text); }

.check-box { border-radius: var(--radius-sm); padding: 12px 14px; margin-bottom: 12px; font-size: 13px; }
.cb-title { font-weight: 600; margin-bottom: 6px; }
.cb-item { line-height: 1.7; }
.check-box.err { background: #fef2f2; color: #b91c1c; border: 1px solid #fecaca; }
.check-box.warn { background: #fffbeb; color: #b45309; border: 1px solid #fde68a; }
.check-box.okk { background: var(--success-bg); color: var(--success); border: 1px solid transparent; }

.ed-footer { display: flex; align-items: center; gap: 8px; padding: 8px 0; }
.ed-footer .spacer { flex: 1; }
.ctrl { display: inline-flex; align-items: center; gap: 6px; height: 32px; padding: 0 16px; border-radius: var(--radius-sm); border: 1px solid var(--border); background: var(--white); color: var(--text); font-size: 13px; font-family: var(--font-cn); cursor: pointer; }
.ctrl:hover { background: var(--surface); }
.ctrl-primary { background: var(--black); color: var(--bg); border-color: var(--black); font-weight: 600; }
.ctrl-primary:disabled { opacity: .5; cursor: not-allowed; }
</style>
