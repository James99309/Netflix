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
  <div class="tabs-bar">
    <div v-for="d in dashboards" :key="d.id"
         class="tab-btn"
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
    <button class="ctrl sm" title="新建看板" @click="onCreate">
      <Plus :size="13" /> 新建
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
/* 巡更范式 tab 栏 */
.tabs-bar { display:flex; gap:4px; align-items:center; border-bottom:1px solid var(--border-light, #e5e7eb); flex-wrap:wrap; padding:4px 0 0 0; min-height:38px; }

.tab-btn { display:inline-flex; align-items:center; gap:6px; padding:10px 16px; border:none; background:transparent; font-size:13px; color:var(--text-3, #6b7280); cursor:pointer; border-bottom:2px solid transparent; margin-bottom:-1px; font-family:var(--font-cn); user-select:none; }
.tab-btn.active { color:var(--text, #111827); font-weight:600; border-bottom-color:var(--accent, #06b6d4); }
.tab-btn:hover:not(.active) { color:var(--text, #111827); background:var(--surface, #f3f4f6); border-radius:4px 4px 0 0; }

.tab-ico { opacity: 0.6; }
.tab-cnt { font-size:10px; color:var(--text-3, #9ca3af); font-weight:500; padding:1px 6px; background:var(--surface, #f3f4f6); border-radius:8px; }
.tab-btn.active .tab-cnt { background:rgba(6,182,212,0.1); color:var(--accent, #06b6d4); }

.tab-close { opacity:0.45; cursor:pointer; border-radius:50%; padding:1px; }
.tab-close:hover { opacity:1; color:#ef4444; background:rgba(239,68,68,0.1); }

.tab-input {
  padding:2px 4px; border:1px solid var(--accent, #06b6d4);
  border-radius:3px; background:white;
  font-size:13px; font-weight:600;
  width:120px; outline:none;
}

/* 新建按钮 — 复用巡更 .ctrl.sm */
.ctrl { display:inline-flex; align-items:center; gap:6px; height:32px; padding:0 12px; border-radius:var(--radius-sm, 4px); border:1px solid var(--border, #e5e7eb); background:var(--white, #fff); color:var(--text, #111827); font-size:13px; font-family:var(--font-cn); cursor:pointer; margin-left:4px; }
.ctrl:hover { background:var(--surface, #f3f4f6); }
.ctrl.sm { height:28px; padding:0 10px; font-size:12px; }

.tab-hint {
  margin-left: 12px;
  font-size: 12px;
  color: var(--text-muted, #9ca3af);
  font-style: italic;
  align-self: center;
}
</style>
