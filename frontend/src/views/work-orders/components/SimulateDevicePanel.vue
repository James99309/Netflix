<!--
  SimulateDevicePanel.vue — 模拟员工端 (Phase F, mock 阶段)
  接入真实对讲机/设备链路后整体移除。
  以某参与人身份对工单触发状态流转动作 + 模拟送达/已阅, 便于演示走通快递式跟踪。
  props: order / recipients / personnelMap
  emits: acted (任意动作落地后通知父刷新)
-->
<template>
  <div class="sdp">
    <div class="sdp__head">
      <span class="sdp__flag">🧪 模拟员工端</span>
      <span class="sdp__hint">接真实设备后移除</span>
    </div>

    <div v-if="!recipients.length" class="sdp__empty">该工单暂无参与人。</div>

    <template v-else>
      <label class="sdp__field">
        <span class="sdp__label">以谁的身份</span>
        <select class="sdp__input" v-model="actorId">
          <option v-for="r in recipients" :key="r.personnel_id" :value="r.personnel_id">
            {{ nameOf(r.personnel_id) }}
          </option>
        </select>
      </label>

      <div class="sdp__group">
        <span class="sdp__label">状态动作</span>
        <div class="sdp__btns">
          <button
            v-for="a in allowedActions"
            :key="a"
            class="sdp__btn"
            @click="doAction(a)"
          >{{ actionLabel(a) }}</button>
          <span v-if="!allowedActions.length" class="sdp__none">当前状态（{{ statusLabel }}）无可执行动作</span>
        </div>
      </div>

      <div class="sdp__group">
        <span class="sdp__label">设备回执</span>
        <div class="sdp__btns">
          <button class="sdp__btn sdp__btn--ghost" @click="doDelivered">模拟送达</button>
          <button class="sdp__btn sdp__btn--ghost" @click="doRead">模拟已阅</button>
        </div>
      </div>

      <div v-if="errMsg" class="sdp__err">{{ errMsg }}</div>
    </template>
  </div>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import { ACTION_LABEL, ALLOWED_ACTIONS, STATUS_LABEL } from '../constants'
import { applyAction, markDelivered, markRead } from '../mock/workOrdersMock'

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
.sdp {
  background: var(--card-bg, #1e293b); border: 1px dashed rgba(245, 158, 11, 0.5);
  border-radius: 12px; padding: 14px 16px; display: flex; flex-direction: column; gap: 12px;
}
.sdp__head { display: flex; align-items: center; gap: 8px; }
.sdp__flag { font-size: 14px; font-weight: 600; color: #f59e0b; }
.sdp__hint { font-size: 11px; color: var(--text-secondary, #94a3b8); }
.sdp__empty { font-size: 13px; color: var(--text-secondary, #94a3b8); }
.sdp__field { display: flex; flex-direction: column; gap: 5px; }
.sdp__group { display: flex; flex-direction: column; gap: 6px; }
.sdp__label { font-size: 12px; color: var(--text-secondary, #94a3b8); }
.sdp__input {
  background: var(--input-bg, #0f172a); border: 1px solid var(--border-color, #334155);
  color: var(--text-primary, #e2e8f0); border-radius: 6px; padding: 8px 10px; font-size: 13px;
  width: 100%; box-sizing: border-box;
}
.sdp__input:focus { outline: none; border-color: #06b6d4; }
.sdp__btns { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
.sdp__btn {
  background: #06b6d4; border: 1px solid #06b6d4; color: #0f172a; font-weight: 600;
  border-radius: 6px; padding: 7px 14px; font-size: 13px; cursor: pointer; transition: all .15s;
}
.sdp__btn:hover { background: #0891b2; }
.sdp__btn--ghost {
  background: var(--input-bg, #0f172a); border: 1px solid var(--border-color, #334155);
  color: var(--text-primary, #e2e8f0); font-weight: 500;
}
.sdp__btn--ghost:hover { border-color: #06b6d4; background: var(--hover-bg, #243044); }
.sdp__none { font-size: 12px; color: var(--text-secondary, #94a3b8); }
.sdp__err { font-size: 12px; color: #ef4444; background: rgba(239, 68, 68, 0.1); border-radius: 6px; padding: 6px 10px; }
</style>
