<template>
  <div class="nf-select" :class="{ open, compact, disabled }" ref="root">
    <button type="button" class="nf-select-trigger" :disabled="disabled" @click="onToggle">
      <span class="nf-select-value">{{ displayLabel }}</span>
      <ChevronDown :size="16" class="nf-select-arrow" />
    </button>
    <Transition name="dropdown">
      <div class="nf-select-dropdown" v-show="open">
        <div
          v-for="opt in options"
          :key="opt.value"
          class="nf-select-option"
          :class="{ selected: modelValue === opt.value }"
          @click="select(opt)"
        >
          <Check :size="16" class="check-icon" v-if="modelValue === opt.value" />
          <span>{{ opt.label }}</span>
        </div>
      </div>
    </Transition>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onBeforeUnmount } from 'vue'
import { ChevronDown, Check } from 'lucide-vue-next'

const props = defineProps({
  modelValue: { type: [String, Number], default: '' },
  options: { type: Array, required: true }, // [{ value, label }]
  placeholder: { type: String, default: '请选择' },
  compact: { type: Boolean, default: false },
  disabled: { type: Boolean, default: false },
})

const emit = defineEmits(['update:modelValue'])

const open = ref(false)
const root = ref(null)

const displayLabel = computed(() => {
  const opt = props.options.find(o => o.value === props.modelValue)
  return opt ? opt.label : props.placeholder
})

function onToggle() {
  if (props.disabled) return
  open.value = !open.value
}

function select(opt) {
  if (props.disabled) return
  emit('update:modelValue', opt.value)
  open.value = false
}

function onClickOutside(e) {
  if (root.value && !root.value.contains(e.target)) open.value = false
}

onMounted(() => document.addEventListener('click', onClickOutside))
onBeforeUnmount(() => document.removeEventListener('click', onClickOutside))
</script>

<style scoped>
.nf-select {
  position: relative;
  display: inline-block;
}

.nf-select:not(.compact) {
  width: 100%;
}

.nf-select-trigger {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  width: 100%;
  height: 42px;
  padding: 0 14px;
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  background: var(--white);
  color: var(--text);
  font-size: 14px;
  font-family: var(--font-cn);
  cursor: pointer;
  transition: all var(--duration) var(--ease);
  text-align: left;
}

.compact .nf-select-trigger {
  height: 40px;
  width: auto;
  min-width: 120px;
}

.nf-select-trigger:hover {
  border-color: var(--text-3);
}

.nf-select.open .nf-select-trigger {
  border-color: var(--accent);
  box-shadow: 0 0 0 3px var(--accent-bg);
}

.nf-select-arrow {
  color: var(--text-3);
  transition: transform var(--duration) var(--ease);
  flex-shrink: 0;
}

.nf-select.open .nf-select-arrow {
  transform: rotate(180deg);
}

/* Dropdown panel */
.nf-select-dropdown {
  position: absolute;
  top: calc(100% + 6px);
  left: 0;
  right: 0;
  min-width: 100%;
  background: var(--black);
  border-radius: var(--radius-md);
  box-shadow: var(--shadow-dropdown);
  padding: 6px;
  z-index: 300;
  max-height: 240px;
  overflow-y: auto;
}

.compact .nf-select-dropdown {
  min-width: 160px;
}

.nf-select-option {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 14px;
  border-radius: var(--radius-sm);
  font-size: 14px;
  color: rgba(255,255,255,0.7);
  cursor: pointer;
  transition: all var(--duration) var(--ease);
  white-space: nowrap;
}

.nf-select-option:hover {
  background: rgba(255,255,255,0.08);
  color: #fff;
}

.nf-select-option.selected {
  color: #fff;
  font-weight: 500;
}

.check-icon {
  flex-shrink: 0;
  color: var(--accent);
}

/* Dark mode adjustments */
html.dark .nf-select-dropdown {
  background: #333;
}

/* Transition */
.dropdown-enter-active {
  transition: all 0.15s var(--ease);
}
.dropdown-leave-active {
  transition: all 0.1s var(--ease);
}
.dropdown-enter-from,
.dropdown-leave-to {
  opacity: 0;
  transform: translateY(-4px);
}
/* H.7+: disabled 状态 */
.nf-select.disabled .nf-select-trigger {
  background: #f3f4f6;
  color: #9ca3af;
  cursor: not-allowed;
  border-color: #e5e7eb;
}
.nf-select.disabled .nf-select-trigger:hover {
  border-color: #e5e7eb;
}
.nf-select.disabled .nf-select-arrow { opacity: 0.4; }
</style>