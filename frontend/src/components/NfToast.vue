<template>
  <Teleport to="body">
    <Transition name="toast">
      <div v-if="visible" class="toast-wrap">
        <div class="toast" :class="type">
          <component :is="iconMap[type]" :size="18" />
          <span class="toast-msg">{{ message }}</span>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<script setup>
import { watch } from 'vue'
import { CheckCircle, AlertTriangle, XCircle, Info } from 'lucide-vue-next'

const props = defineProps({
  visible: { type: Boolean, default: false },
  message: { type: String, default: '' },
  type: { type: String, default: 'error' }, // success | error | warning | info
  duration: { type: Number, default: 2500 },
})

const emit = defineEmits(['update:visible'])

const iconMap = { success: CheckCircle, error: XCircle, warning: AlertTriangle, info: Info }

let timer = null
watch(() => props.visible, (v) => {
  clearTimeout(timer)
  if (v) timer = setTimeout(() => emit('update:visible', false), props.duration)
})
</script>

<style scoped>
.toast-wrap {
  position: fixed;
  top: 24px;
  left: 50%;
  transform: translateX(-50%);
  z-index: 700;
  pointer-events: none;
}

.toast {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 12px 22px;
  border-radius: var(--radius-md);
  font-size: 14px;
  font-family: var(--font-cn);
  box-shadow: var(--shadow-dropdown);
  pointer-events: auto;
  white-space: nowrap;
}

.toast.error   { background: var(--danger-bg);  color: var(--danger);  border: 1px solid var(--danger); }
.toast.success { background: var(--success-bg); color: var(--success); border: 1px solid var(--success); }
.toast.warning { background: var(--warning-bg); color: var(--warning); border: 1px solid var(--warning); }
.toast.info    { background: var(--surface);     color: var(--text-2); border: 1px solid var(--border); }

.toast-enter-active { transition: all 0.25s var(--ease); }
.toast-leave-active { transition: all 0.2s var(--ease); }
.toast-enter-from, .toast-leave-to { opacity: 0; transform: translateY(-12px); }
</style>
