<!--
  PersonnelMultiSelectPanel.vue — 即时派单工作台左栏多选人员面板 (Phase D).
  复用 realtime/personnelRows.js 的纯函数把 raw personnel/devices/departments
  派生成按部门分组的人员行, 每行一个 checkbox 支持多选; 行 hover 回传 personnel_id 供地图联动.

  Props:
    personnel  (Array)  — /api/personnel 原始数组 (含 active_bindings / online / employee_id ...)
    devices    (Array)  — /api/devices 原始数组 (用于判定对讲机 product_type==='对讲机')
    departments(Array)  — /api/org/departments
    positions  (Object) — { device_id: pos } 可空 (本面板不强依赖, 透传给 derivePersonRows)
    modelValue (Set)    — 已选 personnel_id 集合 (v-model)

  Emits:
    update:modelValue (Set)              — 复制后 emit, 保持响应式
    hover-row         (personnel_id|null) — 行 hover 联动地图高亮
-->
<template>
  <div class="pms">
    <header class="pms__head">
      <div class="pms__title">选择参与人</div>
      <div class="pms__count">已选 <b>{{ modelValue.size }}</b> 人</div>
    </header>

    <div class="pms__toolbar">
      <input class="pms__search" v-model="keyword" placeholder="搜索姓名 / 工号 / 部门" />
      <label class="pms__online">
        <input type="checkbox" v-model="onlineOnly" />
        <span>仅在线</span>
      </label>
    </div>

    <div class="pms__body">
      <div v-if="!filteredGroups.length" class="pms__empty">无匹配人员</div>

      <div v-for="g in filteredGroups" :key="g.key" class="pms__group">
        <div class="pms__group-head">
          <span class="pms__group-label">{{ g.label }}</span>
          <span class="pms__group-meta">{{ g.rows.length }} 人</span>
          <button class="pms__group-all" @click="selectGroupOnline(g)">全选本组在线</button>
        </div>

        <div
          v-for="r in g.rows"
          :key="r.key"
          :class="['pms__row', { 'is-checked': modelValue.has(r.person_id), 'is-offline': !r.is_online }]"
          @mouseenter="emit('hover-row', r.person_id)"
          @mouseleave="emit('hover-row', null)"
          @click="toggle(r.person_id)"
        >
          <input
            class="pms__cb"
            type="checkbox"
            :checked="modelValue.has(r.person_id)"
            @click.stop="toggle(r.person_id)"
          />
          <span class="pms__dot" :class="{ on: r.is_online }"></span>
          <span class="pms__name">{{ r.name }}</span>
          <span v-if="r.employee_id" class="pms__emp">{{ r.employee_id }}</span>
          <span class="pms__spacer"></span>
          <span v-if="r.title" class="pms__role">{{ r.title }}</span>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, computed } from 'vue'
import {
  filterTalkieDevices,
  derivePersonRows,
  groupRowsByDepartment,
} from '../../location-map/realtime/personnelRows'

const props = defineProps({
  personnel: { type: Array, default: () => [] },
  devices: { type: Array, default: () => [] },
  departments: { type: Array, default: () => [] },
  positions: { type: Object, default: () => ({}) },
  modelValue: { type: Set, default: () => new Set() },
})
const emit = defineEmits(['update:modelValue', 'hover-row'])

const keyword = ref('')
const onlineOnly = ref(false)

// 派生按部门分组的人员行 (复用 RTP 纯函数)
const groups = computed(() => {
  const talkies = filterTalkieDevices(props.devices)
  const talkieIdSet = new Set(talkies.map(d => d.id ?? d.device_id))
  const personRows = derivePersonRows(props.personnel, talkieIdSet, props.positions || {})
  // 第 3 个参数是 departments (orphan rows 这里不展示, 派单只面向人员)
  return groupRowsByDepartment(personRows, [], props.departments)
})

const filteredGroups = computed(() => {
  const k = keyword.value.trim().toLowerCase()
  const out = []
  for (const g of groups.value) {
    const rows = g.rows.filter(r => {
      if (onlineOnly.value && !r.is_online) return false
      if (!k) return true
      return (
        (r.name || '').toLowerCase().includes(k) ||
        String(r.employee_id || '').toLowerCase().includes(k) ||
        (g.label || '').toLowerCase().includes(k)
      )
    })
    if (rows.length) out.push({ ...g, rows })
  }
  return out
})

function toggle(id) {
  if (id == null) return
  const s = new Set(props.modelValue)
  s.has(id) ? s.delete(id) : s.add(id)
  emit('update:modelValue', s)
}

function selectGroupOnline(g) {
  const s = new Set(props.modelValue)
  for (const r of g.rows) {
    if (r.is_online) s.add(r.person_id)
  }
  emit('update:modelValue', s)
}
</script>

<style scoped>
.pms {
  display: flex; flex-direction: column; height: 100%;
  background: var(--card-bg, #1e293b);
  border: 1px solid var(--border-color, #334155);
  border-radius: 12px; overflow: hidden;
  color: var(--text-primary, #e2e8f0);
}
.pms__head {
  display: flex; align-items: center; justify-content: space-between;
  padding: 14px 16px 10px;
  border-bottom: 1px solid var(--border-color, #334155);
}
.pms__title { font-size: 15px; font-weight: 600; }
.pms__count { font-size: 12px; color: var(--text-secondary, #94a3b8); }
.pms__count b { color: #06b6d4; font-size: 14px; }

.pms__toolbar { display: flex; align-items: center; gap: 10px; padding: 10px 14px; }
.pms__search {
  flex: 1; background: var(--input-bg, #0f172a);
  border: 1px solid var(--border-color, #334155);
  color: var(--text-primary, #e2e8f0);
  border-radius: 6px; padding: 7px 10px; font-size: 13px;
}
.pms__search:focus { outline: none; border-color: #06b6d4; }
.pms__online { display: inline-flex; align-items: center; gap: 5px; font-size: 12px; color: var(--text-secondary, #94a3b8); cursor: pointer; white-space: nowrap; }
.pms__online input { accent-color: #06b6d4; }

.pms__body { flex: 1; overflow-y: auto; padding: 6px 8px 12px; }
.pms__empty { text-align: center; color: var(--text-secondary, #94a3b8); padding: 26px 0; font-size: 13px; }

.pms__group { margin-bottom: 8px; }
.pms__group-head {
  display: flex; align-items: center; gap: 8px;
  padding: 7px 8px; position: sticky; top: 0;
  background: var(--card-bg, #1e293b); z-index: 1;
}
.pms__group-label { font-size: 12px; font-weight: 600; color: #67e8f9; }
.pms__group-meta { font-size: 11px; color: var(--text-secondary, #94a3b8); }
.pms__group-all {
  margin-left: auto; background: transparent;
  border: 1px solid var(--border-color, #334155);
  color: var(--text-secondary, #94a3b8);
  border-radius: 6px; padding: 3px 8px; font-size: 11px; cursor: pointer;
}
.pms__group-all:hover { border-color: #06b6d4; color: #06b6d4; }

.pms__row {
  display: flex; align-items: center; gap: 8px;
  padding: 7px 8px; border-radius: 7px; cursor: pointer;
  transition: background .12s;
}
.pms__row:hover { background: var(--hover-bg, #243044); }
.pms__row.is-checked { background: rgba(6, 182, 212, 0.12); }
.pms__row.is-offline { opacity: 0.6; }
.pms__cb { accent-color: #06b6d4; cursor: pointer; }
.pms__dot { width: 8px; height: 8px; border-radius: 50%; background: #64748b; flex: 0 0 auto; }
.pms__dot.on { background: #22c55e; box-shadow: 0 0 6px rgba(34,197,94,0.6); }
.pms__name { font-size: 13px; font-weight: 500; }
.pms__emp { font-size: 11px; color: var(--text-secondary, #94a3b8); font-family: ui-monospace, monospace; }
.pms__spacer { flex: 1; }
.pms__role { font-size: 11px; color: var(--text-secondary, #94a3b8); }
</style>
