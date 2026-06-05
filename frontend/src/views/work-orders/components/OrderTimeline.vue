<!--
  OrderTimeline.vue — 工单事件竖向时间轴 (Phase F)
  按 ts 升序渲染每个事件节点; 与右侧地图通过 activeEventId 双向联动高亮.
  props: events / personnelMap(id->{name}) / activeEventId(可空)
  emits: hover-event(eventId|null)
-->
<template>
  <div class="ot">
    <div v-if="!sortedEvents.length" class="ot__empty">暂无事件记录。</div>
    <ol v-else class="ot__list">
      <li
        v-for="e in sortedEvents"
        :key="e.id"
        :class="['ot__node', { 'ot__node--active': activeEventId === e.id }]"
        @mouseenter="$emit('hover-event', e.id)"
        @mouseleave="$emit('hover-event', null)"
      >
        <span class="ot__dot" :style="{ background: actionColor(e.action), borderColor: actionColor(e.action) }"></span>
        <div class="ot__body">
          <div class="ot__line1">
            <span class="ot__action" :style="{ color: actionColor(e.action) }">{{ actionLabel(e.action) }}</span>
            <span class="ot__time wo-num">{{ fmtTime(e.ts) }}</span>
          </div>
          <div class="ot__line2">
            <span class="ot__actor">{{ actorName(e) }}</span>
            <span v-if="locText(e)" class="ot__loc">· {{ locText(e) }}</span>
          </div>
          <div v-if="e.note" class="ot__note">{{ e.note }}</div>
        </div>
      </li>
    </ol>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { ACTION_LABEL } from '../constants'
import '../wo-skin.css'

const props = defineProps({
  events: { type: Array, default: () => [] },
  personnelMap: { type: Object, default: () => ({}) },
  activeEventId: { type: [Number, String, null], default: null },
})
defineEmits(['hover-event'])

const sortedEvents = computed(() =>
  props.events.slice().sort((a, b) => new Date(a.ts) - new Date(b.ts))
)

// 动作配色(对齐 tokens 语义色): complete 绿 / cancel 灰 / start|resume 强调褐红 / pause 橙 / delivered|read|dispatched 蓝
const ACTION_COLOR = {
  dispatched: '#3b82f6', delivered: '#3b82f6', read: '#3b82f6',
  start: 'var(--accent)', resume: 'var(--accent)', pause: 'var(--warning)',
  complete: 'var(--success)', cancel: 'var(--text-3)',
}
function actionColor(a) { return ACTION_COLOR[a] || 'var(--accent)' }
function actionLabel(a) { return ACTION_LABEL[a] || a }

function actorName(e) {
  if (e.actor_type === 'admin') return '管理员'
  return props.personnelMap[e.actor_id]?.name || ('#' + e.actor_id)
}

function locText(e) {
  if (e.loc_area_id != null || e.loc_floor_id != null) {
    const parts = []
    if (e.loc_area_id != null) parts.push('区域#' + e.loc_area_id)
    if (e.loc_floor_id != null) parts.push('楼层#' + e.loc_floor_id)
    return parts.join(' ')
  }
  if (e.loc_lng != null && e.loc_lat != null) {
    return `${Number(e.loc_lng).toFixed(5)}, ${Number(e.loc_lat).toFixed(5)}`
  }
  return ''
}

function fmtTime(iso) {
  if (!iso) return ''
  const d = new Date(iso)
  const p = n => String(n).padStart(2, '0')
  return `${p(d.getMonth() + 1)}/${p(d.getDate())} ${p(d.getHours())}:${p(d.getMinutes())}`
}
</script>

<style scoped>
.ot { padding: 4px 2px; }
.ot__empty { color: var(--text-3); font-size: 13px; padding: 20px 0; text-align: center; }
.ot__list { list-style: none; margin: 0; padding: 0; position: relative; }
.ot__list::before {
  content: ''; position: absolute; left: 6px; top: 6px; bottom: 6px;
  width: 2px; background: var(--border);
}
.ot__node {
  position: relative; padding: 8px 8px 8px 24px; border-radius: var(--radius-sm, 8px);
  transition: background .12s; cursor: default;
}
.ot__node:hover { background: var(--surface-hover); }
.ot__node--active { background: var(--accent-bg); box-shadow: inset 0 0 0 1px var(--accent); }
.ot__dot {
  position: absolute; left: 0; top: 13px; width: 14px; height: 14px;
  border-radius: 50%; border: 2px solid; box-shadow: 0 0 0 3px var(--white);
}
.ot__body { min-width: 0; }
.ot__line1 { display: flex; align-items: baseline; gap: 8px; }
.ot__action { font-size: 13px; font-weight: 600; }
.ot__time { font-size: 12px; color: var(--text-3); }
.ot__line2 { font-size: 12px; color: var(--text-3); margin-top: 2px; }
.ot__actor { color: var(--text); }
.ot__loc { color: var(--text-3); }
.ot__note { font-size: 12px; color: var(--text-2); margin-top: 4px; background: var(--surface); border-radius: var(--ctrl-radius, 6px); padding: 5px 8px; }
</style>
