<template>
  <span
    ref="anchorRef"
    class="status-help-anchor"
    tabindex="0"
    role="button"
    aria-label="状态判定规则说明"
    @mouseenter="show"
    @mouseleave="hideLater"
    @focus="show"
    @blur="hideLater"
  >
    <AlertCircle :size="13" />
  </span>
  <Teleport to="body">
    <div
      v-if="visible"
      class="status-help-pop"
      :style="{ top: popTop + 'px', left: popLeft + 'px' }"
      @mouseenter="cancelHide"
      @mouseleave="hide"
    >
      <div class="status-help-title">状态判定规则</div>
      <div class="status-help-row">
        <span class="dot ok"></span>
        <span class="lbl">在线</span>
        <span class="rng">心跳 &lt; {{ thresholds.unstable_threshold_sec }}s</span>
      </div>
      <div class="status-help-row">
        <span class="dot warn"></span>
        <span class="lbl">网络不稳</span>
        <span class="rng">{{ thresholds.unstable_threshold_sec }}–{{ thresholds.offline_threshold_sec }}s</span>
      </div>
      <div class="status-help-row">
        <span class="dot warn2"></span>
        <span class="lbl">离线</span>
        <span class="rng">{{ thresholds.offline_threshold_sec }}–{{ thresholds.long_offline_threshold_sec }}s</span>
      </div>
      <div class="status-help-row">
        <span class="dot err"></span>
        <span class="lbl">长时间离线</span>
        <span class="rng">≥ {{ thresholds.long_offline_threshold_sec }}s</span>
      </div>
      <div class="status-help-row">
        <span class="dot muted"></span>
        <span class="lbl">未激活</span>
        <span class="rng">从未上报</span>
      </div>
      <div v-if="showPending" class="status-help-row">
        <span class="dot warn"></span>
        <span class="lbl">等待配对</span>
        <span class="rng">配对码未兑换</span>
      </div>
      <div class="status-help-hint">阈值可在 "状态阈值设置" 中调整</div>
    </div>
  </Teleport>
</template>

<script setup>
import { ref, onUnmounted } from 'vue'
import { AlertCircle } from 'lucide-vue-next'

defineProps({
  thresholds: { type: Object, required: true },
  showPending: { type: Boolean, default: false },
})

const anchorRef = ref(null)
const visible = ref(false)
const popTop = ref(0)
const popLeft = ref(0)
const POP_MIN_WIDTH = 300

let hideTimer = null
function cancelHide() {
  if (hideTimer) { clearTimeout(hideTimer); hideTimer = null }
}
function reposition() {
  if (!anchorRef.value) return
  const r = anchorRef.value.getBoundingClientRect()
  popTop.value = r.bottom + 6
  const maxLeft = window.innerWidth - POP_MIN_WIDTH - 8
  popLeft.value = Math.max(8, Math.min(r.left, maxLeft))
}
function show() {
  reposition()
  visible.value = true
  cancelHide()
  window.addEventListener('scroll', hide, true)
  window.addEventListener('resize', hide)
}
function hide() {
  visible.value = false
  cancelHide()
  window.removeEventListener('scroll', hide, true)
  window.removeEventListener('resize', hide)
}
function hideLater() {
  cancelHide()
  hideTimer = setTimeout(hide, 120)
}
onUnmounted(hide)
</script>

<style scoped>
.status-help-anchor {
  display: inline-flex; align-items: center;
  cursor: help;
  color: var(--text-3);
  margin-left: 6px;
  vertical-align: middle;
  outline: none;
}
.status-help-anchor:hover,
.status-help-anchor:focus { color: var(--accent); }

.status-help-pop {
  position: fixed;
  z-index: 9999;
  background: var(--white);
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  box-shadow: var(--shadow-dropdown);
  padding: 12px 14px;
  min-width: 300px;
  white-space: nowrap;
}

.status-help-title {
  font-weight: 600; font-size: 13px;
  margin-bottom: 8px; color: var(--text);
  border-bottom: 1px solid var(--border-light);
  padding-bottom: 6px;
}

.status-help-row {
  display: grid;
  grid-template-columns: 12px 84px 1fr;
  align-items: center;
  gap: 8px;
  font-size: 12px;
  line-height: 1.9;
  color: var(--text-2);
}
.status-help-row .lbl { color: var(--text); font-weight: 500; }
.status-help-row .rng { color: var(--text-3); font-family: var(--font-num); }
.status-help-row .dot { width: 8px; height: 8px; border-radius: 50%; display: inline-block; }
.status-help-row .dot.ok    { background: #22c55e; }
.status-help-row .dot.warn  { background: #eab308; }
.status-help-row .dot.warn2 { background: #f97316; }
.status-help-row .dot.err   { background: #ef4444; }
.status-help-row .dot.muted { background: var(--text-3); }

.status-help-hint {
  font-size: 11px;
  color: var(--text-3);
  margin-top: 8px;
  border-top: 1px solid var(--border-light);
  padding-top: 6px;
}
</style>
