<!--
  SystemSegmented.vue (S1-4, 2026-05-23)
  顶部系统切换 segmented control
  Props: { modelValue: Number|null }  (null = 全部/项目总)
  Emits: 'update:modelValue'
  数据源: GET /api/systems?project_id=<currentProjectId>
-->
<template>
  <div class="sys-seg">
    <button class="seg-item" :class="{ active: modelValue == null }" @click="select(null)">全部</button>
    <button v-for="s in systems" :key="s.id"
            class="seg-item" :class="{ active: modelValue === s.id }"
            @click="select(s.id)">
      {{ s.name }}
    </button>
  </div>
</template>

<script setup>
import { ref, onMounted } from 'vue'
import { storeToRefs } from 'pinia'
import { useProjectStore } from '../stores/project'
import { api } from '../api'

defineProps({ modelValue: { type: [Number, Object], default: null } })
const emit = defineEmits(['update:modelValue'])

const projectStore = useProjectStore()
const { currentProjectId } = storeToRefs(projectStore)
const systems = ref([])

onMounted(async () => {
  if (!currentProjectId.value) return
  try {
    const r = await api.get(`/api/systems?project_id=${currentProjectId.value}`)
    systems.value = r.items || r || []
  } catch (e) { /* ignore - 空数组即可 */ }
})

function select(id) { emit('update:modelValue', id) }
</script>

<style scoped>
.sys-seg { display: flex; gap: 4px; padding: 8px 0; border-bottom: 1px solid var(--border, #e5e7eb); margin-bottom: 12px; flex-wrap: wrap; }
.seg-item { padding: 6px 14px; border: 1px solid transparent; background: transparent; cursor: pointer; border-radius: 4px; color: var(--text-muted, #6b7280); font-size: 13px; }
.seg-item.active { background: var(--primary, #3b82f6); color: white; }
.seg-item:hover:not(.active) { background: var(--bg-hover, #f3f4f6); }
</style>
