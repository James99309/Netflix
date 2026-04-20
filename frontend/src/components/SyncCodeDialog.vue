<template>
  <Teleport to="body">
    <Transition name="dialog">
      <div class="dialog-mask" v-if="visible" @click.self="close">
        <div class="sync-dialog">
          <div class="dialog-header">
            <h3>{{ projectName }} 同步码</h3>
            <button class="icon-btn" @click="close">
              <X :size="18" />
            </button>
          </div>
          <div class="dialog-body">
            <div class="state loading" v-if="loading">
              <Loader2 :size="20" class="spin" />
              <span>获取中...</span>
            </div>
            <div class="state error" v-else-if="errorMsg">
              <AlertCircle :size="20" />
              <span>{{ errorMsg }}</span>
            </div>
            <template v-else-if="code">
              <div class="code-display">{{ code }}</div>
              <div class="timer" v-if="remaining > 0">
                剩余 <span class="time">{{ formattedTime }}</span>
              </div>
              <div class="timer expired" v-else>
                已过期，请重新获取
              </div>
              <p class="hint">请在设备端或小程序输入此同步码完成项目绑定</p>
            </template>
          </div>
          <div class="dialog-footer">
            <button class="btn-secondary" @click="close">关闭</button>
            <button class="btn-primary" :disabled="loading" @click="fetchCode">
              重新获取
            </button>
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<script setup>
import { ref, computed, watch, onBeforeUnmount } from 'vue'
import { X, Loader2, AlertCircle } from 'lucide-vue-next'
import { api } from '../api'

const props = defineProps({
  visible: { type: Boolean, default: false },
  projectId: { type: [Number, String, null], default: null },
  projectName: { type: String, default: '' },
})

const emit = defineEmits(['update:visible'])

const code = ref('')
const remaining = ref(0)
const loading = ref(false)
const errorMsg = ref('')
let timer = null

const formattedTime = computed(() => {
  const m = Math.floor(remaining.value / 60)
  const s = remaining.value % 60
  return `${String(m).padStart(2, '0')}:${String(s).padStart(2, '0')}`
})

function startCountdown() {
  clearCountdown()
  timer = setInterval(() => {
    if (remaining.value > 0) remaining.value -= 1
    else clearCountdown()
  }, 1000)
}

function clearCountdown() {
  if (timer) {
    clearInterval(timer)
    timer = null
  }
}

function reset() {
  code.value = ''
  remaining.value = 0
  errorMsg.value = ''
  clearCountdown()
}

async function fetchCode() {
  if (!props.projectId) return
  loading.value = true
  errorMsg.value = ''
  try {
    const resp = await api.get(`/api/projects/${props.projectId}/sync-code`)
    code.value = resp.code || ''
    remaining.value = Number(resp.ttl || 0)
    if (remaining.value > 0) startCountdown()
  } catch (e) {
    errorMsg.value = e?.message || '获取失败'
    code.value = ''
    remaining.value = 0
  } finally {
    loading.value = false
  }
}

function close() {
  emit('update:visible', false)
}

watch(() => props.visible, (v) => {
  if (v) {
    reset()
    fetchCode()
  } else {
    reset()
  }
})

onBeforeUnmount(clearCountdown)
</script>

<style scoped>
.dialog-mask {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.3);
  backdrop-filter: blur(4px);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 600;
}

.sync-dialog {
  background: var(--white);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-dropdown);
  width: 420px;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}

.dialog-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 18px 24px;
  border-bottom: 1px solid var(--border);
}

.dialog-header h3 {
  font-size: 16px;
  font-weight: 600;
  margin: 0;
}

.icon-btn {
  background: none;
  border: none;
  cursor: pointer;
  color: var(--text-3);
  padding: 4px;
  display: flex;
  align-items: center;
}

.icon-btn:hover {
  color: var(--text);
}

.dialog-body {
  padding: 32px 24px 24px;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 16px;
  min-height: 180px;
  justify-content: center;
}

.state {
  display: flex;
  align-items: center;
  gap: 8px;
  color: var(--text-2);
  font-size: 14px;
}

.state.error {
  color: var(--danger);
}

.spin {
  animation: spin 0.9s linear infinite;
}

@keyframes spin {
  to { transform: rotate(360deg); }
}

.code-display {
  font-family: 'SFMono-Regular', 'Consolas', monospace;
  font-size: 56px;
  font-weight: 700;
  letter-spacing: 12px;
  color: var(--text);
  padding: 8px 24px 8px 36px;
  background: var(--surface);
  border-radius: var(--radius-md);
  border: 2px dashed var(--accent);
}

.timer {
  font-size: 14px;
  color: var(--text-2);
}

.timer .time {
  font-weight: 600;
  color: var(--accent);
  font-family: 'SFMono-Regular', 'Consolas', monospace;
  font-size: 16px;
  margin-left: 4px;
}

.timer.expired {
  color: var(--danger);
}

.hint {
  font-size: 13px;
  color: var(--text-3);
  margin: 0;
  text-align: center;
}

.dialog-footer {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
  padding: 16px 24px;
  border-top: 1px solid var(--border);
  background: var(--surface);
}

.btn-secondary,
.btn-primary {
  padding: 9px 20px;
  border-radius: var(--radius-btn);
  font-size: 14px;
  font-family: var(--font-cn);
  cursor: pointer;
  transition: all var(--duration) var(--ease);
  border: 1px solid transparent;
}

.btn-secondary {
  background: var(--white);
  color: var(--text);
  border-color: var(--border);
}

.btn-secondary:hover {
  background: var(--surface);
}

.btn-primary {
  background: var(--text);
  color: var(--white);
  font-weight: 600;
}

.btn-primary:hover:not(:disabled) {
  opacity: 0.85;
}

.btn-primary:disabled {
  opacity: 0.5;
  cursor: not-allowed;
}

.dialog-enter-active { transition: all 0.2s var(--ease); }
.dialog-leave-active { transition: all 0.15s var(--ease); }
.dialog-enter-from, .dialog-leave-to { opacity: 0; }
.dialog-enter-from .sync-dialog { transform: scale(0.95); }
.dialog-leave-to .sync-dialog { transform: scale(0.95); }
</style>
