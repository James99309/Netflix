<!--
  SimulateDevicePanel.vue — 模拟员工端 (Phase F, mock 阶段)
  接入真实对讲机/设备链路后整体移除。
  以某参与人身份对工单触发状态流转动作 + 模拟送达/已阅, 便于演示走通快递式跟踪。
  props: order / recipients / personnelMap
  emits: acted (任意动作落地后通知父刷新)
-->
<template>
  <div class="sdp wo-card">
    <div class="wo-card-h sdp__head">
      <span class="sdp__flag">🧪 模拟员工端</span>
      <span class="sdp__hint">接真实设备后移除</span>
    </div>

    <div class="sdp__body">
      <div v-if="!recipients.length" class="sdp__empty">该工单暂无参与人。</div>

      <template v-else>
        <label class="wo-field">
          <span class="wo-label">以谁的身份</span>
          <select class="ctrl" v-model="actorId">
            <option v-for="r in recipients" :key="r.personnel_id" :value="r.personnel_id">
              {{ nameOf(r.personnel_id) }}
            </option>
          </select>
        </label>

        <div class="sdp__group">
          <span class="wo-label">状态动作</span>
          <div class="sdp__btns">
            <button
              v-for="a in allowedActions"
              :key="a"
              :class="['ctrl', 'sm', a === 'cancel' ? 'ctrl-danger' : '']"
              @click="doAction(a)"
            >{{ actionLabel(a) }}</button>
            <span v-if="!allowedActions.length" class="sdp__none">当前状态（{{ statusLabel }}）无可执行动作</span>
          </div>
        </div>

        <div class="sdp__group">
          <span class="wo-label">设备回执</span>
          <div class="sdp__btns">
            <button class="ctrl sm" @click="doDelivered">模拟送达</button>
            <button class="ctrl sm" @click="doRead">模拟已阅</button>
          </div>
        </div>

        <div v-if="errMsg" class="sdp__err">{{ errMsg }}</div>
      </template>
    </div>
  </div>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import { ACTION_LABEL, ALLOWED_ACTIONS, STATUS_LABEL } from '../constants'
import { applyAction, markDelivered, markRead } from '../mock/workOrdersMock'
import '../wo-skin.css'

const props = defineProps({
  order: { type: Object, default: null },
  recipients: { type: Array, default: () => [] },
  personnelMap: { type: Object, default: () => ({}) },
})
const emit = defineEmits(['acted'])

const actorId = ref(null)
const errMsg = ref('')

// 默认选中首位参与人; 参与人变化时若当前选中失效则回退首位
watch(
  () => props.recipients,
  (rs) => {
    if (!rs || !rs.length) { actorId.value = null; return }
    if (!rs.some(r => r.personnel_id === actorId.value)) actorId.value = rs[0].personnel_id
  },
  { immediate: true }
)

const allowedActions = computed(() => (props.order ? (ALLOWED_ACTIONS[props.order.status] || []) : []))
const statusLabel = computed(() => (props.order ? (STATUS_LABEL[props.order.status] || props.order.status) : ''))

function nameOf(id) { return props.personnelMap[id]?.name || ('#' + id) }
function actionLabel(a) { return ACTION_LABEL[a] || a }

function doAction(action) {
  errMsg.value = ''
  if (!props.order || actorId.value == null) return
  try {
    applyAction(props.order.id, action, { actorType: 'personnel', actorId: actorId.value, loc: {} })
    emit('acted')
  } catch (e) {
    errMsg.value = (e && e.message) || '操作失败'
  }
}

function doDelivered() {
  errMsg.value = ''
  if (!props.order || actorId.value == null) return
  markDelivered(props.order.id, actorId.value)
  emit('acted')
}

function doRead() {
  errMsg.value = ''
  if (!props.order || actorId.value == null) return
  markRead(props.order.id, actorId.value)
  emit('acted')
}
</script>

<style scoped>
.sdp { border-style: dashed; border-color: var(--warning); }
.sdp__head { gap: 8px; background: var(--warning-bg); }
.sdp__flag { font-size: 13px; font-weight: 600; color: var(--warning); }
.sdp__hint { font-size: 11px; color: var(--text-3); }
.sdp__body { padding: 14px 16px; display: flex; flex-direction: column; gap: 12px; }
.sdp__empty { font-size: 13px; color: var(--text-3); }
.sdp__group { display: flex; flex-direction: column; gap: 6px; }
.sdp__btns { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
.sdp__none { font-size: 12px; color: var(--text-3); }
.sdp__err { font-size: 12px; color: var(--danger); background: var(--danger-bg); border-radius: var(--ctrl-radius, 6px); padding: 6px 10px; }
</style>
