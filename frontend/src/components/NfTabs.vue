<template>
  <div class="nf-tabs">
    <div class="nf-tabs-header" role="tablist">
      <button
        v-for="t in tabs"
        :key="t.key"
        type="button"
        role="tab"
        :aria-selected="modelValue === t.key"
        :class="['nf-tab', { active: modelValue === t.key }]"
        @click="$emit('update:modelValue', t.key)"
      >
        <span class="nf-tab-label">{{ t.label }}</span>
        <span v-if="t.badge != null && t.badge !== '' && t.badge !== 0" class="nf-tab-badge num">{{ t.badge }}</span>
      </button>
    </div>

    <div class="nf-tabs-body">
      <template v-for="t in tabs" :key="t.key">
        <div v-show="modelValue === t.key" :class="['nf-tab-pane', { active: modelValue === t.key }]" role="tabpanel">
          <slot :name="t.key" />
        </div>
      </template>
    </div>
  </div>
</template>

<script setup>
defineProps({
  modelValue: { type: [String, Number], required: true },
  tabs: {
    type: Array,
    required: true,
    // [{ key, label, badge? }]
  },
})
defineEmits(['update:modelValue'])
</script>

<style scoped>
.nf-tabs {
  display: flex;
  flex-direction: column;
  min-height: 0;
}

.nf-tabs-header {
  display: flex;
  gap: 2px;
  border-bottom: 1px solid var(--border-light);
  padding: 0 0 0 2px;
  flex-shrink: 0;
  overflow-x: auto;
  overflow-y: hidden;
  scrollbar-width: thin;
}

.nf-tab {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 10px 16px;
  font-size: 13px;
  font-weight: 450;
  color: var(--text-3);
  background: none;
  border: none;
  cursor: pointer;
  position: relative;
  font-family: var(--font-cn);
  transition: color var(--duration) var(--ease);
  border-bottom: 2px solid transparent;
  margin-bottom: -1px;
  white-space: nowrap;
}
.nf-tab:hover { color: var(--text-2); }
.nf-tab.active {
  color: var(--text);
  font-weight: 600;
  border-bottom-color: var(--accent);
}

.nf-tab-badge {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  min-width: 18px;
  height: 18px;
  padding: 0 6px;
  font-size: 11px;
  border-radius: 9px;
  background: var(--surface);
  color: var(--text-3);
}
.nf-tab.active .nf-tab-badge {
  background: var(--accent-bg);
  color: var(--accent);
}

.nf-tabs-body {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
}

.nf-tab-pane {
  display: none;
  flex: 1;
  min-height: 0;
}
.nf-tab-pane.active {
  display: flex;
  flex-direction: column;
}
</style>
