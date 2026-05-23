<!--
  DashboardTabs.vue (Sprint S3-3, 2026-05-23)
  设备中心 / 实时看板 — 顶部 Tab 栏 + 新建/改名/删除

  Props:
    dashboards: Array<{id, name, cards: Array}>
    activeId: Number|null
  Emits:
    select(id)
    create(name)
    rename(id, name)
    remove(id)
-->
<template>
  <div class="dash-tabs">
    <div v-for="d in dashboards" :key="d.id"
         class="tab"
         :class="{ active: d.id === activeId }"
         @click="$emit('select', d.id)"
         @dblclick="startRename(d)">
      <input v-if="renamingId === d.id"
             v-model="renamingName"
             class="tab-input"
             @blur="commitRename(d)"
             @keyup.enter="commitRename(d)"
             @keyup.esc="renamingId = null"
             ref="renameInput" />
      <template v-else>
        <Gauge :size="13" class="tab-ico" />
        <span class="tab-name">{{ d.name }}</span>
        <span class="tab-cnt">{{ (d.cards || []).length }}/16</span>
        <X v-if="d.id === activeId" :size="12" class="tab-close"
           title="删除当前看板"
           @click.stop="confirmRemove(d)" />
      </template>
    </div>
    <button class="tab-new" title="新建看板" @click="onCreate">
      <Plus :size="14" /> 新建
    </button>
    <div class="tab-hint" v-if="!dashboards.length">点击「新建」开始创建第一个看板</div>
  </div>
</template>

<script setup>
import { ref, nextTick } from 'vue'
import { X, Plus, Gauge } from 'lucide-vue-next'

defineProps({
  dashboards: { type: Array, default: () => [] },
  activeId: { type: Number, default: null },
})
const emit = defineEmits(['select', 'create', 'rename', 'remove'])

const renamingId = ref(null)
const renamingName = ref('')
const renameInput = ref(null)

function onCreate() {
  const name = prompt('新看板名称?', '我的看板')
  if (name && name.trim()) emit('create', name.trim().slice(0, 64))
}

function startRename(d) {
  renamingId.value = d.id
  renamingName.value = d.name
  nextTick(() => renameInput.value?.focus?.())
}

function commitRename(d) {
  const n = (renamingName.value || '').trim()
  if (n && n !== d.name) emit('rename', d.id, n.slice(0, 64))
  renamingId.value = null
}

function confirmRemove(d) {
  // TODO: NfConfirm 替换 (跟踪 [[ui_confirm_dialog_todo]])
  if (confirm(`确定删除看板「${d.name}」? 该看板内的 ${(d.cards || []).length} 张卡片也会一并删除。`)) {
    emit('remove', d.id)
  }
}
</script>

<style scoped>
.dash-tabs {
  display: flex;
  gap: 4px;
  border-bottom: 1px solid var(--border, #e5e7eb);
  padding: 6px 0 0 0;
  align-items: flex-end;
  flex-wrap: wrap;
  min-height: 38px;
}
.tab {
  padding: 6px 12px;
  cursor: pointer;
  border-radius: 6px 6px 0 0;
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 13px;
  color: var(--text-muted, #6b7280);
  background: transparent;
  border: 1px solid transparent;
  border-bottom: none;
  user-select: none;
}
.tab.active {
  background: var(--card-bg, #fff);
  color: var(--text, #111827);
  font-weight: 600;
  border-color: var(--border, #e5e7eb);
  border-bottom: 2px solid var(--primary, #3b82f6);
  margin-bottom: -1px;
}
.tab:hover:not(.active) { background: var(--bg-hover, #f3f4f6); }
.tab-ico { opacity: 0.7; }
.tab-cnt { font-size: 10px; color: var(--text-muted, #9ca3af); font-weight: 500; padding: 1px 6px; background: var(--bg-hover, #f3f4f6); border-radius: 8px; }
.tab.active .tab-cnt { background: rgba(59, 130, 246, 0.1); color: var(--primary, #3b82f6); }
.tab-close {
  opacity: 0.5;
  cursor: pointer;
  border-radius: 50%;
  padding: 1px;
}
.tab-close:hover { opacity: 1; color: #ef4444; background: rgba(239, 68, 68, 0.1); }
.tab-input {
  padding: 2px 4px; border: 1px solid var(--primary, #3b82f6);
  border-radius: 3px; background: white;
  font-size: 13px; font-weight: 600;
  width: 120px; outline: none;
}
.tab-new {
  padding: 5px 10px;
  background: transparent;
  border: 1px dashed var(--border, #d1d5db);
  color: var(--text-muted, #6b7280);
  border-radius: 4px;
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 12px;
  margin-left: 4px;
}
.tab-new:hover {
  background: var(--bg-hover, #f3f4f6);
  border-style: solid;
  color: var(--primary, #3b82f6);
  border-color: var(--primary, #3b82f6);
}
.tab-hint {
  margin-left: 12px;
  font-size: 12px;
  color: var(--text-muted, #9ca3af);
  font-style: italic;
  align-self: center;
}
</style>
