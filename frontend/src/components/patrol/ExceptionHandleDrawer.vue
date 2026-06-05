<!--
  ExceptionHandleDrawer.vue -- 异常处置右滑抽屉 (Phase 5).
  props: visible(Boolean), exception(Object|null)
  emits: update:visible, handled
-->
<template>
  <Teleport to="body">
    <Transition name="ehd-fade">
      <div v-if="visible" class="ehd-mask" @click.self="close" />
    </Transition>
    <Transition name="ehd-slide">
      <aside v-if="visible && ex" class="ehd-panel" role="dialog">
        <header class="ehd-header">
          <h3 class="ehd-title">异常处置</h3>
          <button class="ehd-close" type="button" @click="close"><X :size="18" /></button>
        </header>

        <div class="ehd-body">
          <!-- 异常信息 -->
          <section class="ehd-sec">
            <div class="ehd-sec-h">异常信息</div>
            <div class="ehd-badges">
              <span class="ex-type">{{ exTypeLabel(ex.type) }}</span>
              <span class="sev" :class="ex.severity">{{ sevLabel(ex.severity) }}级</span>
              <span class="ehd-status" :class="ex.status">{{ exStatusLabel(ex.status) }}</span>
            </div>
            <div class="ehd-kv"><span class="k">点位</span><span class="v">{{ ex.checkpoint_name || '—' }}</span></div>
            <div class="ehd-kv"><span class="k">所属计划</span><span class="v">{{ ex.plan_name || '—' }}</span></div>
            <div class="ehd-kv"><span class="k">巡更员</span><span class="v">{{ ex.staff_name || '—' }}</span></div>
            <div class="ehd-kv"><span class="k">发生时间</span><span class="v">{{ fmt(ex.created_at) }}</span></div>
            <div class="ehd-kv"><span class="k">描述</span><span class="v">{{ ex.description || '—' }}</span></div>
          </section>

          <!-- 现场照片 -->
          <section v-if="ex.photo_url" class="ehd-sec">
            <div class="ehd-sec-h">现场照片</div>
            <img :src="ex.photo_url" class="ehd-photo" alt="现场照片" />
          </section>

          <!-- 上下文：关联任务打卡情况 -->
          <section class="ehd-sec">
            <div class="ehd-sec-h">关联任务上下文</div>
            <div v-if="ctxLoading" class="ehd-mini">加载中…</div>
            <template v-else-if="ctxTask">
              <div class="ehd-kv"><span class="k">任务</span><span class="v">{{ ctxTask.plan_name }} · {{ ctxTask.task_date }}</span></div>
              <div class="ehd-kv"><span class="k">时段</span><span class="v">{{ ctxTask.time_start }}–{{ ctxTask.time_end }}</span></div>
              <div class="ehd-kv"><span class="k">进度</span><span class="v">已完成 {{ ctxTask.checked_points }} / {{ ctxTask.total_points }} 点</span></div>
              <div class="ehd-ctx-row">
                <span class="ctx-chip ok">已打卡 {{ ctxDone }}</span>
                <span class="ctx-chip err">异常 {{ ctxErr }}</span>
                <span class="ctx-chip miss">未打卡 {{ ctxMiss }}</span>
              </div>
            </template>
            <div v-else class="ehd-mini">无关联任务信息</div>
          </section>

          <!-- 异常点落图 -->
          <section class="ehd-sec">
            <div class="ehd-sec-h">异常点位置</div>
            <PatrolRouteMap :focus-checkpoint-id="ex.checkpoint_id" height="220px" />
          </section>

          <!-- 申诉记录 -->
          <section v-if="ex.appeal_content" class="ehd-sec">
            <div class="ehd-sec-h">申诉记录</div>
            <div class="ehd-appeal">
              <div class="ap-txt">{{ ex.appeal_content }}</div>
              <div class="ap-time">{{ fmt(ex.appeal_time) }}</div>
            </div>
          </section>

          <!-- 已处置结果 -->
          <section v-if="ex.status !== 'pending' && ex.handle_result" class="ehd-sec">
            <div class="ehd-sec-h">处置结果</div>
            <div class="ehd-kv"><span class="k">结果</span><span class="v">{{ ex.handle_result }}</span></div>
            <div class="ehd-kv"><span class="k">处置时间</span><span class="v">{{ fmt(ex.handle_time) }}</span></div>
          </section>

          <!-- 处置操作 -->
          <section class="ehd-sec">
            <div class="ehd-sec-h">处置</div>
            <div class="ehd-opts">
              <label v-for="o in HANDLE_OPTIONS" :key="o.value" class="ehd-opt" :class="{ on: result === o.value }">
                <input type="radio" :value="o.value" v-model="result" />
                <span class="opt-dot" :class="o.tone"></span>
                <span class="opt-label">{{ o.label }}</span>
              </label>
            </div>
            <textarea v-model="remark" class="ehd-remark" rows="3" placeholder="处置备注（选填）"></textarea>
          </section>
        </div>

        <footer class="ehd-footer">
          <button class="ctrl" @click="close">取消</button>
          <button class="ctrl ctrl-primary" :disabled="!result || submitting" @click="submit">
            {{ submitting ? '提交中…' : '提交处置' }}
          </button>
        </footer>
      </aside>
    </Transition>
  </Teleport>

  <NfToast v-model:visible="toast.visible" :message="toast.message" :type="toast.type" />
</template>

<script setup>
import { ref, reactive, computed, watch } from 'vue'
import { X } from 'lucide-vue-next'
import NfToast from '../NfToast.vue'
import { patrolApi } from '../../api/patrol'
import PatrolRouteMap from './PatrolRouteMap.vue'

const props = defineProps({
  visible: { type: Boolean, default: false },
  exception: { type: Object, default: null },
})
const emit = defineEmits(['update:visible', 'handled'])

const toast = reactive({ visible: false, message: '', type: 'success' })
function showToast(message, type = 'success') { toast.message = message; toast.type = type; toast.visible = true }

const ex = computed(() => props.exception)

const EX_TYPE = { missed: '漏检', delayed: '迟到', skip: '跳点', overtime: '超时', suspicious: '轨迹异常', report: '上报', duplicate: '重复打卡' }
function exTypeLabel(t) { return EX_TYPE[t] || t }
function sevLabel(s) { return ({ high: '高', medium: '中', low: '低' })[s] || s }
function exStatusLabel(s) { return ({ pending: '待处理', handled: '已处理', closed: '已关闭' })[s] || s }
function fmt(t) { if (!t) return '—'; const d = new Date(t); return isNaN(d) ? t : d.toLocaleString('zh-CN', { hour12: false }) }

const HANDLE_OPTIONS = [
  { value: '核查通过', label: '核查通过', tone: 'ok' },
  { value: '确认异常', label: '确认异常', tone: 'err' },
  { value: '补签', label: '补签', tone: 'info' },
]
const result = ref('')
const remark = ref('')
const submitting = ref(false)

// context
const ctxTask = ref(null)
const ctxRecords = ref([])
const ctxLoading = ref(false)
const ctxDone = computed(() => ctxRecords.value.filter(r => r.status === 'normal').length)
const ctxErr = computed(() => ctxRecords.value.filter(r => r.status === 'exception').length)
const ctxMiss = computed(() => {
  if (!ctxTask.value) return 0
  return Math.max(0, (ctxTask.value.total_points || 0) - ctxRecords.value.length)
})

async function loadContext() {
  if (!ex.value?.task_id) { ctxTask.value = null; ctxRecords.value = []; return }
  ctxLoading.value = true
  try {
    const [t, recs] = await Promise.all([patrolApi.tasks.get(ex.value.task_id), patrolApi.tasks.records(ex.value.task_id)])
    ctxTask.value = t; ctxRecords.value = recs || []
  } catch { ctxTask.value = null; ctxRecords.value = [] }
  finally { ctxLoading.value = false }
}

watch(() => props.visible, (v) => {
  if (v) { result.value = ''; remark.value = ''; loadContext() }
})

async function submit() {
  if (!result.value) { showToast('请选择处置结果', 'error'); return }
  submitting.value = true
  try {
    await patrolApi.exceptions.handle(ex.value.id, result.value, remark.value)
    showToast('处置已提交')
    emit('handled')
    setTimeout(close, 500)
  } catch { showToast('提交失败', 'error') }
  finally { submitting.value = false }
}
function close() { emit('update:visible', false) }
</script>

<style scoped>
.ehd-mask { position: fixed; inset: 0; background: rgba(15,23,42,0.4); z-index: 900; }
.ehd-panel {
  position: fixed; top: 0; right: 0; height: 100%; width: 560px; max-width: 96vw;
  display: flex; flex-direction: column; background: #fff; border-left: 1px solid #e2e8f0;
  box-shadow: -6px 0 32px rgba(15,23,42,0.16); z-index: 901; overflow: hidden; font-family: var(--font-cn);
}
.ehd-header { display: flex; align-items: center; justify-content: space-between; padding: 16px 20px; border-bottom: 1px solid #e2e8f0; flex-shrink: 0; }
.ehd-title { font-size: 16px; font-weight: 700; color: #0f172a; margin: 0; }
.ehd-close { background: none; border: none; color: #94a3b8; cursor: pointer; padding: 4px; border-radius: 4px; display: flex; }
.ehd-close:hover { color: #475569; background: #f1f5f9; }
.ehd-body { flex: 1; overflow-y: auto; padding: 16px 20px; display: flex; flex-direction: column; gap: 18px; }

.ehd-sec-h { font-size: 12px; font-weight: 700; color: #0f172a; margin-bottom: 10px; padding-bottom: 6px; border-bottom: 1px solid #f1f5f9; }
.ehd-badges { display: flex; gap: 8px; margin-bottom: 10px; }
.ehd-kv { display: flex; gap: 10px; font-size: 13px; padding: 4px 0; }
.ehd-kv .k { width: 70px; flex-shrink: 0; color: #94a3b8; }
.ehd-kv .v { color: #1e293b; flex: 1; }
.ehd-mini { font-size: 12.5px; color: #94a3b8; padding: 6px 0; }

.ex-type { display: inline-flex; padding: 2px 9px; border-radius: 10px; font-size: 11.5px; background: #eef2ff; color: #4338ca; }
.sev { display: inline-flex; padding: 2px 9px; border-radius: 10px; font-size: 11.5px; }
.sev.high { background: #fef2f2; color: #b91c1c; } .sev.medium { background: #fffbeb; color: #b45309; } .sev.low { background: #f1f5f9; color: #64748b; }
.ehd-status { display: inline-flex; padding: 2px 9px; border-radius: 10px; font-size: 11.5px; }
.ehd-status.pending { background: #fffbeb; color: #b45309; } .ehd-status.handled { background: #ecfdf5; color: #047857; } .ehd-status.closed { background: #f1f5f9; color: #64748b; }

.ehd-ctx-row { display: flex; gap: 8px; margin-top: 8px; }
.ctx-chip { display: inline-flex; padding: 3px 10px; border-radius: 10px; font-size: 11.5px; font-weight: 550; }
.ctx-chip.ok { background: #ecfdf5; color: #047857; } .ctx-chip.err { background: #fef2f2; color: #b91c1c; } .ctx-chip.miss { background: #f1f5f9; color: #64748b; }

.ehd-photo { width: 100%; max-height: 220px; object-fit: cover; border-radius: 8px; border: 1px solid #e2e8f0; display: block; }
.ehd-appeal { background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 8px; padding: 10px 12px; }
.ap-txt { font-size: 13px; color: #334155; } .ap-time { font-size: 11px; color: #94a3b8; margin-top: 6px; }

.ehd-opts { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; margin-bottom: 12px; }
.ehd-opt { display: flex; align-items: center; gap: 8px; padding: 9px 12px; border: 1px solid #e2e8f0; border-radius: 8px; cursor: pointer; font-size: 13px; color: #334155; transition: all .12s; }
.ehd-opt:hover { border-color: #cbd5e1; }
.ehd-opt.on { border-color: #06b6d4; background: rgba(6,182,212,0.06); color: #0e7490; font-weight: 600; }
.ehd-opt input { display: none; }
.opt-dot { width: 9px; height: 9px; border-radius: 50%; }
.opt-dot.ok { background: #10b981; } .opt-dot.err { background: #ef4444; } .opt-dot.info { background: #3b82f6; } .opt-dot.warn { background: #f59e0b; }
.ehd-remark { width: 100%; box-sizing: border-box; border: 1px solid #cbd5e1; border-radius: 6px; padding: 8px 10px; font-size: 13px; font-family: var(--font-cn); resize: vertical; outline: none; }
.ehd-remark:focus { border-color: #06b6d4; box-shadow: 0 0 0 3px rgba(6,182,212,0.1); }

.ehd-footer { display: flex; gap: 10px; justify-content: flex-end; padding: 14px 20px; border-top: 1px solid #e2e8f0; flex-shrink: 0; }
.ctrl { display: inline-flex; align-items: center; height: 34px; padding: 0 16px; border-radius: 6px; border: 1px solid #cbd5e1; background: #fff; color: #334155; font-size: 13px; font-family: var(--font-cn); cursor: pointer; }
.ctrl:hover { background: #f8fafc; }
.ctrl-primary { background: #0f172a; color: #fff; border-color: #0f172a; font-weight: 600; }
.ctrl-primary:disabled { opacity: .5; cursor: not-allowed; }

.ehd-fade-enter-active, .ehd-fade-leave-active { transition: opacity .2s; }
.ehd-fade-enter-from, .ehd-fade-leave-to { opacity: 0; }
.ehd-slide-enter-active, .ehd-slide-leave-active { transition: transform .22s ease; }
.ehd-slide-enter-from, .ehd-slide-leave-to { transform: translateX(100%); }
</style>
