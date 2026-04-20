<template>
  <Teleport to="body">
    <Transition name="confirm">
      <div class="confirm-mask" v-if="visible" @click.self="handleCancel" @keydown.esc="handleCancel" tabindex="-1" ref="maskEl">
        <div class="confirm-dialog">
          <div class="confirm-icon">
            <AlertTriangle :size="24" />
          </div>
          <div class="confirm-body">
            <h3 class="confirm-title">{{ title }}</h3>
            <p class="confirm-message">{{ message }}</p>
          </div>
          <div class="confirm-footer">
            <button class="btn-cancel" @click="handleCancel">取消</button>
            <button class="btn-danger" @click="handleConfirm" ref="confirmBtn">{{ confirmText }}</button>
          </div>
        </div>
      </div>
    </Transition>
  </Teleport>
</template>

<script setup>
import { ref, nextTick, watch } from 'vue'
import { AlertTriangle } from 'lucide-vue-next'

const props = defineProps({
  visible: { type: Boolean, default: false },
  title: { type: String, default: '确认操作' },
  message: { type: String, default: '' },
  confirmText: { type: String, default: '删除' },
})

const emit = defineEmits(['confirm', 'cancel', 'update:visible'])
const confirmBtn = ref(null)
const maskEl = ref(null)

function handleConfirm() {
  emit('confirm')
  emit('update:visible', false)
}

function handleCancel() {
  emit('cancel')
  emit('update:visible', false)
}

watch(() => props.visible, (v) => {
  if (v) nextTick(() => { maskEl.value?.focus(); confirmBtn.value?.focus() })
})
</script>

<style scoped>
.confirm-mask {
  position: fixed;
  inset: 0;
  background: rgba(0, 0, 0, 0.3);
  backdrop-filter: blur(4px);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 600;
}

.confirm-dialog {
  background: var(--white);
  border-radius: var(--radius-lg);
  box-shadow: var(--shadow-dropdown);
  width: 400px;
  padding: 28px;
}

.confirm-icon {
  width: 44px;
  height: 44px;
  border-radius: var(--radius-md);
  background: var(--danger-bg);
  color: var(--danger);
  display: flex;
  align-items: center;
  justify-content: center;
  margin-bottom: 16px;
}

.confirm-title {
  font-size: 17px;
  font-weight: 600;
  margin-bottom: 8px;
}

.confirm-message {
  font-size: 14px;
  color: var(--text-2);
  line-height: 1.6;
}

.confirm-footer {
  display: flex;
  justify-content: flex-end;
  gap: 12px;
  margin-top: 24px;
}

.btn-cancel {
  padding: 9px 20px;
  border: 1px solid var(--border);
  border-radius: var(--radius-btn);
  background: var(--white);
  color: var(--text);
  font-size: 14px;
  font-family: var(--font-cn);
  cursor: pointer;
  transition: all var(--duration) var(--ease);
}

.btn-cancel:hover {
  background: var(--surface);
}

.btn-danger {
  padding: 9px 20px;
  border: none;
  border-radius: var(--radius-btn);
  background: var(--danger);
  color: #fff;
  font-size: 14px;
  font-weight: 600;
  font-family: var(--font-cn);
  cursor: pointer;
  transition: all var(--duration) var(--ease);
}

.btn-danger:hover {
  opacity: 0.85;
}

/* Transition */
.confirm-enter-active { transition: all 0.2s var(--ease); }
.confirm-leave-active { transition: all 0.15s var(--ease); }
.confirm-enter-from, .confirm-leave-to { opacity: 0; }
.confirm-enter-from .confirm-dialog { transform: scale(0.95); }
.confirm-leave-to .confirm-dialog { transform: scale(0.95); }
</style>
