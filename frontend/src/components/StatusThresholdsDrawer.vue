<!--
  StatusThresholdsDrawer — 配置网关运行状态的 5 态阈值 (基于心跳周期)
  逻辑:
    age = 距离最近一次心跳的秒数
    0 ~ unstable_threshold_periods 周期: 在线
    unstable 周期 ~ offline 周期: 网络不稳
    offline 周期 ~ long_offline 周期: 离线
    long_offline 周期+: 长时间离线
-->
<template>
  <Teleport to="body">
    <Transition name="drawer-fade">
      <div class="drawer-mask" v-if="visible" @click.self="close"></div>
    </Transition>
    <Transition name="drawer-slide">
      <aside class="drawer-panel" v-if="visible" role="dialog">
        <header class="drawer-header">
          <h3 class="drawer-title">运行状态阈值</h3>
          <button class="btn-icon" @click="close"><X :size="18" /></button>
        </header>

        <div class="drawer-body">
          <p class="tip">
            网关每隔 <strong class="num">{{ form.heartbeat_period_sec }} 秒</strong> 向平台发一次心跳。
            下面 3 个阈值以"心跳周期数"为单位,平台会按连续丢失多少个心跳来判定网关状态。
            数字越小越敏感,越大越容错。
          </p>

          <div class="state-diagram">
            <div class="state-item">
              <span class="dot ok"></span>
              <div class="state-txt">
                <strong>在线</strong>
                <span class="hint">心跳正常 (≤ {{ form.unstable_threshold_periods }} 周期内丢失)</span>
              </div>
            </div>
            <div class="state-item">
              <span class="dot warn"></span>
              <div class="state-txt">
                <strong>网络不稳</strong>
                <span class="hint">
                  连续丢失 <span class="num">{{ form.unstable_threshold_periods }}</span> 周期
                  (<span class="num dim">{{ form.unstable_threshold_periods * form.heartbeat_period_sec }}s</span>)
                </span>
              </div>
            </div>
            <div class="state-item">
              <span class="dot warn2"></span>
              <div class="state-txt">
                <strong>离线</strong>
                <span class="hint">
                  连续丢失 <span class="num">{{ form.offline_threshold_periods }}</span> 周期
                  (<span class="num dim">{{ form.offline_threshold_periods * form.heartbeat_period_sec }}s</span>)
                </span>
              </div>
            </div>
            <div class="state-item">
              <span class="dot err"></span>
              <div class="state-txt">
                <strong>长时间离线</strong>
                <span class="hint">
                  连续丢失 <span class="num">{{ form.long_offline_threshold_periods }}</span> 周期
                  (<span class="num dim">{{ fmtDur(form.long_offline_threshold_periods * form.heartbeat_period_sec) }}</span>)
                </span>
              </div>
            </div>
            <div class="state-item">
              <span class="dot muted"></span>
              <div class="state-txt">
                <strong>未激活</strong>
                <span class="hint">从未接入过平台</span>
              </div>
            </div>
          </div>

          <div class="form-row">
            <label>心跳周期 (秒)</label>
            <input v-model.number="form.heartbeat_period_sec" type="number" min="1" max="300"
                   class="ctrl" style="width:120px" />
            <p class="hint-sm">
              边缘每隔此秒数向平台打一次 <code>/api/edge/heartbeat</code>。
              默认 3 秒 = 兼顾时效与网络占用。改小 (如 1 秒) 可更快感知掉线,但占用更多带宽。
              <strong>修改后边缘容器下次 tick 生效</strong>。
            </p>
          </div>

          <div class="form-row">
            <label>网络不稳阈值 (周期数)</label>
            <input v-model.number="form.unstable_threshold_periods" type="number" min="1" max="100000"
                   class="ctrl" style="width:120px" />
            <p class="hint-sm">
              连续丢失多少个心跳判定为"网络不稳"(偶发抖动警示)。默认 3 周期。
              当前 = <span class="num">{{ form.unstable_threshold_periods * form.heartbeat_period_sec }} 秒</span>
            </p>
          </div>

          <div class="form-row">
            <label>离线阈值 (周期数)</label>
            <input v-model.number="form.offline_threshold_periods" type="number" min="1" max="100000"
                   class="ctrl" style="width:120px" />
            <p class="hint-sm">
              连续丢失多少个心跳判定为"离线"。默认 10 周期 = 30 秒。
              当前 = <span class="num">{{ fmtDur(form.offline_threshold_periods * form.heartbeat_period_sec) }}</span>
            </p>
          </div>

          <div class="form-row">
            <label>长时间离线阈值 (周期数)</label>
            <input v-model.number="form.long_offline_threshold_periods" type="number" min="1" max="100000"
                   class="ctrl" style="width:120px" />
            <p class="hint-sm">
              连续丢失多少个心跳判定为"长时间离线"(适合触发电话报警等升级)。默认 60 周期 = 3 分钟。
              当前 = <span class="num">{{ fmtDur(form.long_offline_threshold_periods * form.heartbeat_period_sec) }}</span>
            </p>
          </div>

          <div v-if="err" class="form-error">{{ err }}</div>
          <div v-if="ok" class="form-ok">✓ 已保存</div>
        </div>

        <footer class="drawer-footer">
          <button class="ctrl ctrl-ghost" @click="reset" :disabled="saving">恢复默认</button>
          <div class="spacer"></div>
          <button class="ctrl ctrl-ghost" @click="close" :disabled="saving">取消</button>
          <button class="ctrl ctrl-primary" @click="save" :disabled="saving || !valid">
            {{ saving ? '保存中…' : '保存' }}
          </button>
        </footer>
      </aside>
    </Transition>
  </Teleport>
</template>

<script setup>
import { ref, reactive, computed, watch } from 'vue'
import { X } from 'lucide-vue-next'
import { api } from '../api'

const props = defineProps({ visible: Boolean })
const emit = defineEmits(['update:visible', 'saved'])

const DEFAULTS = {
  heartbeat_period_sec: 3,
  unstable_threshold_periods: 3,
  offline_threshold_periods: 10,
  long_offline_threshold_periods: 60,
}

const form = reactive({ ...DEFAULTS })
const saving = ref(false)
const err = ref('')
const ok = ref(false)

const valid = computed(() =>
  form.heartbeat_period_sec >= 1
  && form.unstable_threshold_periods >= 1
  && form.offline_threshold_periods > form.unstable_threshold_periods
  && form.long_offline_threshold_periods > form.offline_threshold_periods
)

watch(() => props.visible, (v) => {
  if (v) {
    err.value = ''
    ok.value = false
    load()
  }
})

async function load() {
  try {
    const cfg = await api.get('/api/admin/gateway-status-config')
    form.heartbeat_period_sec = cfg.heartbeat_period_sec
    form.unstable_threshold_periods = cfg.unstable_threshold_periods
    form.offline_threshold_periods = cfg.offline_threshold_periods
    form.long_offline_threshold_periods = cfg.long_offline_threshold_periods
  } catch (e) { err.value = e.message || '加载失败' }
}

function reset() {
  Object.assign(form, DEFAULTS)
}

async function save() {
  err.value = ''
  ok.value = false
  if (!valid.value) { err.value = '阈值必须严格递增: 网络不稳 < 离线 < 长时间离线'; return }
  saving.value = true
  try {
    await api.patch('/api/admin/gateway-status-config', form)
    ok.value = true
    emit('saved')
    setTimeout(() => { ok.value = false }, 1500)
  } catch (e) { err.value = e.message || '保存失败' }
  finally { saving.value = false }
}

function close() {
  if (saving.value) return
  emit('update:visible', false)
}

function fmtDur(s) {
  if (s < 60) return `${s} 秒`
  if (s < 3600) return `${Math.round(s / 60 * 10) / 10} 分`
  return `${(s / 3600).toFixed(1)} 小时`
}
</script>

<style scoped>
.drawer-mask {
  position: fixed; inset: 0; background: rgba(0,0,0,0.3);
  backdrop-filter: blur(3px); z-index: 500;
}
.drawer-panel {
  position: fixed; top: 0; right: 0; bottom: 0;
  width: 520px; max-width: 100vw;
  background: var(--white); box-shadow: -2px 0 20px rgba(0,0,0,0.15);
  display: flex; flex-direction: column; z-index: 501;
}
.drawer-header {
  padding: 16px 20px; border-bottom: 1px solid var(--border-light);
  display: flex; justify-content: space-between; align-items: center; flex-shrink: 0;
}
.drawer-title { font-size: 16px; font-weight: 600; }
.btn-icon {
  width: 32px; height: 32px; border: none; border-radius: var(--radius-sm);
  background: transparent; color: var(--text-3); cursor: pointer;
  display: flex; align-items: center; justify-content: center;
}
.btn-icon:hover { background: var(--surface); color: var(--text); }

.drawer-body { flex: 1; overflow-y: auto; padding: 18px 20px;
  display: flex; flex-direction: column; gap: 14px; }

.tip {
  padding: 10px 12px; background: var(--accent-bg); color: var(--accent);
  font-size: 12px; border-radius: var(--radius-sm); line-height: 1.6; margin: 0;
}
.tip strong { font-family: var(--font-num); }

.state-diagram {
  padding: 12px 14px; background: var(--surface);
  border: 1px solid var(--border-light); border-radius: var(--radius-sm);
  display: flex; flex-direction: column; gap: 8px;
}
.state-item { display: flex; align-items: center; gap: 10px; font-size: 13px; }
.state-item .dot {
  width: 10px; height: 10px; border-radius: 50%; flex-shrink: 0;
}
.state-item .dot.ok { background: #22c55e; }
.state-item .dot.warn { background: #eab308; }
.state-item .dot.warn2 { background: #f97316; }
.state-item .dot.err { background: #ef4444; }
.state-item .dot.muted { background: var(--text-3); }
.state-txt { display: flex; align-items: baseline; gap: 8px; flex: 1; }
.state-txt strong { color: var(--text); }
.state-txt .hint { color: var(--text-3); font-size: 12px; }

.form-row { display: flex; flex-direction: column; gap: 6px; }
.form-row > label { font-size: 13px; font-weight: 500; color: var(--text-2); }
.ctrl { height: 36px; }
.hint-sm { font-size: 12px; color: var(--text-3); margin: 0; line-height: 1.6; }
.hint-sm code {
  padding: 1px 4px; background: var(--surface);
  border-radius: 3px; font-family: var(--font-num); font-size: 11px;
}
.form-error {
  padding: 10px 12px; background: var(--danger-bg); color: var(--danger);
  font-size: 13px; border-radius: var(--radius-sm);
}
.form-ok {
  padding: 10px 12px; background: var(--success-bg); color: var(--success);
  font-size: 13px; border-radius: var(--radius-sm);
}

.num { font-family: var(--font-num); }
.num.dim { color: var(--text-3); }

.drawer-footer {
  padding: 12px 20px; border-top: 1px solid var(--border-light);
  display: flex; align-items: center; gap: 8px; flex-shrink: 0;
}
.drawer-footer .spacer { flex: 1; }

.drawer-fade-enter-active,.drawer-fade-leave-active { transition: opacity .18s ease; }
.drawer-fade-enter-from,.drawer-fade-leave-to { opacity: 0; }
.drawer-slide-enter-active,.drawer-slide-leave-active { transition: transform .22s cubic-bezier(.22,.61,.36,1); }
.drawer-slide-enter-from,.drawer-slide-leave-to { transform: translateX(100%); }
</style>
