<!--
  CheckpointDetailCard.vue -- 巡更点地图详情浮卡.
  props:
    visible     Boolean
    checkpoint  Object|null
    anchorStyle Object  -- { top, left } 或 { top, right } 等 CSS 位置, 由父组件按地图坐标算
    mode        String  -- 'checkpoint' | 'device' (default 'checkpoint')
    device      Object|null  -- 未关联设备对象 (mode==='device' 时使用)
  emits: edit, delete, disable, close, associate
-->
<template>
  <Teleport to="body">
    <Transition name="card-pop">
      <div v-if="visible && (mode === 'checkpoint' ? !!checkpoint : !!device)"
           class="cdc-card" :style="anchorStyle" role="dialog">

        <!-- Close -->
        <button class="cdc-close" type="button" @click="$emit('close')">
          <X :size="14" />
        </button>

        <!-- ===== CHECKPOINT MODE ===== -->
        <template v-if="mode === 'checkpoint'">
          <!-- Title row -->
          <div class="cdc-head">
            <span class="cdc-name">{{ checkpoint.name || '—' }}</span>
            <span class="cdc-badge" :class="badgeClass">{{ badgeText }}</span>
          </div>

          <!-- Info rows -->
          <div class="cdc-rows">
            <div v-if="checkpoint.code" class="cdc-row">
              <span class="cdc-key">编号</span>
              <span class="cdc-val mono">{{ checkpoint.code }}</span>
            </div>
            <div v-if="checkpoint.region" class="cdc-row">
              <span class="cdc-key">区域</span>
              <span class="cdc-val">{{ checkpoint.region }}</span>
            </div>
            <div class="cdc-row">
              <span class="cdc-key">来源</span>
              <span class="cdc-val">{{ checkpoint.source_type === 'device' ? '设备信标' : '虚拟点' }}</span>
            </div>
            <div class="cdc-row">
              <span class="cdc-key">类型</span>
              <span class="cdc-val">{{ checkpoint.point_type === 'indoor' ? '室内' : '室外' }}</span>
            </div>
            <div v-if="checkpoint.floor_name" class="cdc-row">
              <span class="cdc-key">楼层</span>
              <span class="cdc-val">{{ checkpoint.floor_name }}</span>
            </div>
            <div class="cdc-row">
              <span class="cdc-key">状态</span>
              <span class="cdc-val" :class="checkpoint.status === 'enabled' ? 'cdc-enabled' : 'cdc-disabled'">
                {{ checkpoint.status === 'enabled' ? '启用' : '停用' }}
              </span>
            </div>
          </div>

          <!-- Action buttons -->
          <div class="cdc-actions">
            <button class="cdc-btn cdc-btn-edit" type="button" @click="$emit('edit', checkpoint)">
              <Pencil :size="13" /> 编辑
            </button>
            <button class="cdc-btn cdc-btn-disable" type="button" @click="$emit('disable', checkpoint)">
              <PowerOff :size="13" /> {{ checkpoint.status === 'enabled' ? '停用' : '启用' }}
            </button>
            <button class="cdc-btn cdc-btn-delete" type="button" @click="$emit('delete', checkpoint)">
              <Trash2 :size="13" /> 删除
            </button>
          </div>
        </template>

        <!-- ===== DEVICE MODE ===== -->
        <template v-else-if="mode === 'device'">
          <!-- Title row -->
          <div class="cdc-head">
            <span class="cdc-name">{{ device.name || '—' }}</span>
            <span class="cdc-badge badge-unassoc">未关联</span>
          </div>

          <!-- Info rows -->
          <div class="cdc-rows">
            <div class="cdc-row">
              <span class="cdc-key">类型</span>
              <span class="cdc-val">{{ deviceTypeLabel }}</span>
            </div>
            <div class="cdc-row">
              <span class="cdc-key">编号</span>
              <span class="cdc-val mono">{{ device.beacon_uuid || ('#' + device.id) }}</span>
            </div>
            <div v-if="device.floor_name" class="cdc-row">
              <span class="cdc-key">楼层</span>
              <span class="cdc-val">{{ device.floor_name }}</span>
            </div>
            <div class="cdc-row">
              <span class="cdc-key">状态</span>
              <span class="cdc-val cdc-unassoc">未关联巡更点</span>
            </div>
          </div>

          <!-- Associate button -->
          <div class="cdc-actions">
            <button class="cdc-btn cdc-btn-assoc" type="button" @click="$emit('associate')">
              <Plus :size="13" /> 新增为巡更点
            </button>
          </div>
        </template>

      </div>
    </Transition>
  </Teleport>
</template>

<script setup>
import { computed } from 'vue'
import { X, Pencil, PowerOff, Trash2, Plus } from 'lucide-vue-next'

const props = defineProps({
  visible:     { type: Boolean, default: false },
  checkpoint:  { type: Object,  default: null  },
  anchorStyle: { type: Object,  default: () => ({}) },
  mode:        { type: String,  default: 'checkpoint' }, // 'checkpoint' | 'device'
  device:      { type: Object,  default: null  },
})

defineEmits(['edit', 'delete', 'disable', 'close', 'associate'])

const badgeClass = computed(() => {
  if (!props.checkpoint) return ''
  return props.checkpoint.source_type === 'device' ? 'badge-device' : 'badge-virtual'
})

const badgeText = computed(() => {
  if (!props.checkpoint) return ''
  return props.checkpoint.source_type === 'device' ? '设备' : '虚拟'
})

const DEVICE_TYPE_MAP = {
  beacon:   '蓝牙信标',
  antenna:  '蓝牙天线',
  tag:      '蓝牙定位标签',
  gateway:  '网关设备',
}
const deviceTypeLabel = computed(() => {
  if (!props.device) return '—'
  const t = props.device.device_type || props.device.type || ''
  return DEVICE_TYPE_MAP[t] || t || '蓝牙设备'
})
</script>

<style scoped>
.cdc-card {
  position: fixed;
  z-index: 1000;
  min-width: 210px;
  max-width: 260px;
  background: rgba(13, 19, 35, 0.97);
  border: 1px solid rgba(6,182,212,0.28);
  border-radius: 10px;
  box-shadow: 0 8px 32px rgba(0,0,0,0.45), 0 0 0 1px rgba(6,182,212,0.08);
  color: #e5e7eb;
  font-size: 13px;
  padding: 14px 14px 10px;
  pointer-events: auto;
}

.cdc-close {
  position: absolute;
  top: 8px; right: 8px;
  background: none; border: none;
  color: #64748b; cursor: pointer;
  padding: 3px; border-radius: 4px; display: flex; align-items: center;
}
.cdc-close:hover { color: #94a3b8; }

.cdc-head {
  display: flex; align-items: center; gap: 8px;
  margin-bottom: 10px; padding-right: 18px;
}
.cdc-name {
  font-size: 14px; font-weight: 600; color: #f0f4f8;
  flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
}
.cdc-badge {
  font-size: 10px; font-weight: 600;
  padding: 1px 7px; border-radius: 10px;
  flex-shrink: 0;
}
.badge-device  { background: rgba(6,182,212,0.15); color: #67e8f9; border: 1px solid rgba(6,182,212,0.3); }
.badge-virtual { background: rgba(139,92,246,0.15); color: #c4b5fd; border: 1px solid rgba(139,92,246,0.3); }
.badge-unassoc { background: rgba(245,158,11,0.15); color: #fbbf24; border: 1px solid rgba(245,158,11,0.3); }

.cdc-rows { display: flex; flex-direction: column; gap: 4px; margin-bottom: 12px; }
.cdc-row { display: flex; align-items: baseline; gap: 6px; }
.cdc-key { font-size: 11px; color: #64748b; min-width: 36px; flex-shrink: 0; }
.cdc-val { font-size: 12px; color: #94a3b8; }
.cdc-val.mono { font-family: monospace; }
.cdc-enabled  { color: #4ade80; }
.cdc-disabled { color: #f87171; }
.cdc-unassoc  { color: #fbbf24; }

.cdc-actions { display: flex; gap: 6px; flex-wrap: wrap; }
.cdc-btn {
  display: flex; align-items: center; gap: 4px;
  padding: 5px 10px; border-radius: 5px;
  font-size: 12px; font-weight: 500; cursor: pointer;
  border: 1px solid transparent; transition: all 0.15s;
}
.cdc-btn-edit    { background: rgba(6,182,212,0.1);  color: #67e8f9; border-color: rgba(6,182,212,0.2); }
.cdc-btn-edit:hover    { background: rgba(6,182,212,0.2); }
.cdc-btn-disable { background: rgba(245,158,11,0.1); color: #fbbf24; border-color: rgba(245,158,11,0.2); }
.cdc-btn-disable:hover { background: rgba(245,158,11,0.2); }
.cdc-btn-delete  { background: rgba(239,68,68,0.1);  color: #f87171; border-color: rgba(239,68,68,0.2); }
.cdc-btn-delete:hover  { background: rgba(239,68,68,0.2); }
.cdc-btn-assoc   { background: rgba(6,182,212,0.15); color: #67e8f9; border-color: rgba(6,182,212,0.35); font-weight: 600; }
.cdc-btn-assoc:hover   { background: rgba(6,182,212,0.28); }

.card-pop-enter-active { transition: opacity 0.18s ease, transform 0.18s ease; }
.card-pop-leave-active { transition: opacity 0.14s ease, transform 0.14s ease; }
.card-pop-enter-from { opacity: 0; transform: scale(0.92) translateY(-4px); }
.card-pop-leave-to   { opacity: 0; transform: scale(0.92) translateY(-4px); }
</style>
