<template>
  <div class="nf-multi" :class="{ open }" ref="root">
    <button type="button" class="nf-multi-trigger" @click="toggleOpen">
      <span class="nf-multi-value">
        <template v-if="selectedOptions.length === 0">{{ placeholder }}</template>
        <template v-else>
          <span class="nf-multi-chip" v-for="opt in selectedOptions.slice(0, maxChips)" :key="opt.value">
            {{ opt.label }}
            <X :size="12" class="chip-remove" @click.stop="remove(opt.value)" />
          </span>
          <span class="nf-multi-more" v-if="selectedOptions.length > maxChips">
            +{{ selectedOptions.length - maxChips }}
          </span>
        </template>
      </span>
      <ChevronDown :size="16" class="nf-multi-arrow" />
    </button>
    <Transition name="dropdown">
      <div class="nf-multi-dropdown" v-show="open">
        <div class="nf-multi-search" v-if="searchable">
          <input
            ref="searchInput"
            v-model="keyword"
            type="text"
            placeholder="搜索..."
            @click.stop
          />
        </div>
        <div class="nf-multi-list">
          <div
            v-for="opt in filteredOptions"
            :key="opt.value"
            class="nf-multi-option"
            :class="{ selected: isSelected(opt.value) }"
            @click="toggle(opt.value)"
          >
            <span class="checkbox">
              <Check :size="12" v-if="isSelected(opt.value)" />
            </span>
            <span class="label">{{ opt.label }}</span>
            <span class="desc" v-if="opt.desc">{{ opt.desc }}</span>
          </div>
          <div v-if="filteredOptions.length === 0" class="nf-multi-empty">
            {{ options.length === 0 ? emptyText : '无匹配项' }}
          </div>
        </div>
      </div>
    </Transition>
  </div>
</template>

<script setup>
import { ref, computed, nextTick, onMounted, onBeforeUnmount } from 'vue'
import { ChevronDown, Check, X } from 'lucide-vue-next'

const props = defineProps({
  modelValue: { type: Array, default: () => [] },
  options: { type: Array, default: () => [] },
  placeholder: { type: String, default: '请选择' },
  searchable: { type: Boolean, default: true },
  emptyText: { type: String, default: '暂无选项' },
  maxChips: { type: Number, default: 3 },
})

const emit = defineEmits(['update:modelValue'])

const open = ref(false)
const keyword = ref('')
const root = ref(null)
const searchInput = ref(null)

const selectedSet = computed(() => new Set(props.modelValue))

const selectedOptions = computed(() =>
  props.options.filter(o => selectedSet.value.has(o.value))
)

const filteredOptions = computed(() => {
  const kw = keyword.value.trim().toLowerCase()
  if (!kw) return props.options
  return props.options.filter(o =>
    String(o.label).toLowerCase().includes(kw) ||
    (o.desc && String(o.desc).toLowerCase().includes(kw))
  )
})

function isSelected(value) {
  return selectedSet.value.has(value)
}

function toggleOpen() {
  open.value = !open.value
  if (open.value && props.searchable) {
    nextTick(() => searchInput.value?.focus())
  }
}

function toggle(value) {
  const next = new Set(props.modelValue)
  if (next.has(value)) next.delete(value)
  else next.add(value)
  emit('update:modelValue', Array.from(next))
}

function remove(value) {
  emit('update:modelValue', props.modelValue.filter(v => v !== value))
}

function onClickOutside(e) {
  if (root.value && !root.value.contains(e.target)) {
    open.value = false
    keyword.value = ''
  }
}

onMounted(() => document.addEventListener('click', onClickOutside))
onBeforeUnmount(() => document.removeEventListener('click', onClickOutside))
</script>

<style scoped>
.nf-multi {
  position: relative;
  width: 100%;
}

.nf-multi-trigger {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  width: 100%;
  min-height: 42px;
  padding: 6px 14px;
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

.nf-multi-trigger:hover {
  border-color: var(--text-3);
}

.nf-multi.open .nf-multi-trigger {
  border-color: var(--accent);
  box-shadow: 0 0 0 3px var(--accent-bg);
}

.nf-multi-value {
  display: flex;
  flex-wrap: wrap;
  gap: 4px;
  flex: 1;
  min-height: 28px;
  align-items: center;
  color: var(--text-3);
}

.nf-multi-chip {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 2px 8px;
  background: var(--accent-bg);
  color: var(--accent);
  border-radius: var(--radius-sm);
  font-size: 13px;
}

.chip-remove {
  cursor: pointer;
  opacity: 0.7;
}

.chip-remove:hover {
  opacity: 1;
}

.nf-multi-more {
  font-size: 12px;
  color: var(--text-3);
  padding: 2px 6px;
}

.nf-multi-arrow {
  color: var(--text-3);
  transition: transform var(--duration) var(--ease);
  flex-shrink: 0;
}

.nf-multi.open .nf-multi-arrow {
  transform: rotate(180deg);
}

.nf-multi-dropdown {
  position: absolute;
  top: calc(100% + 6px);
  left: 0;
  right: 0;
  background: var(--black);
  border-radius: var(--radius-md);
  box-shadow: var(--shadow-dropdown);
  z-index: 300;
  max-height: 320px;
  display: flex;
  flex-direction: column;
  overflow: hidden;
}

.nf-multi-search {
  padding: 8px;
  border-bottom: 1px solid rgba(255,255,255,0.08);
}

.nf-multi-search input {
  width: 100%;
  height: 32px;
  padding: 0 10px;
  background: rgba(255,255,255,0.08);
  border: none;
  border-radius: var(--radius-sm);
  color: #fff;
  font-size: 13px;
  outline: none;
}

.nf-multi-search input::placeholder {
  color: rgba(255,255,255,0.4);
}

.nf-multi-list {
  flex: 1;
  overflow-y: auto;
  padding: 6px;
}

.nf-multi-option {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 8px 10px;
  border-radius: var(--radius-sm);
  font-size: 14px;
  color: rgba(255,255,255,0.7);
  cursor: pointer;
  transition: all var(--duration) var(--ease);
}

.nf-multi-option:hover {
  background: rgba(255,255,255,0.08);
  color: #fff;
}

.nf-multi-option.selected {
  color: #fff;
}

.nf-multi-option .checkbox {
  width: 16px;
  height: 16px;
  border: 1px solid rgba(255,255,255,0.3);
  border-radius: 3px;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  color: #fff;
}

.nf-multi-option.selected .checkbox {
  background: var(--accent);
  border-color: var(--accent);
}

.nf-multi-option .label {
  flex: 1;
}

.nf-multi-option .desc {
  font-size: 12px;
  color: rgba(255,255,255,0.4);
}

.nf-multi-empty {
  padding: 16px;
  text-align: center;
  color: rgba(255,255,255,0.4);
  font-size: 13px;
}

html.dark .nf-multi-dropdown {
  background: #333;
}

.dropdown-enter-active { transition: all 0.15s var(--ease); }
.dropdown-leave-active { transition: all 0.1s var(--ease); }
.dropdown-enter-from, .dropdown-leave-to {
  opacity: 0;
  transform: translateY(-4px);
}
</style>
