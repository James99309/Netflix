<!--
  BatchAddToDashboardDialog.vue (Sprint S6-1, 2026-05-23)
  设备中心 / 列表页 — 批量加入看板对话框

  Props:
    visible: Boolean
    deviceIds: Array<Number>     选中要加入的设备 id 列表
  Emits:
    close
    done({dashboardId, count})  加入成功后通知父组件 (清空 selected + toast)

  逻辑:
    - 加载用户现有看板列表 (含 cards 计数)
    - 模式: existing (加入已有) | new (新建)
    - existing: 选目标 dashboard, 校验当前 cards + 本次设备数 ≤ 16
    - new: 输入名称
    - 提交: 调 store.create (如果 new) → 拉每个 device 的 metric 选项 → 取第一个 metric → store.addCards
-->
<template>
  <Teleport to="body">
    <Transition name="fade">
      <div v-if="visible" class="dlg-mask" @click.self="$emit('close')" />
    </Transition>
    <Transition name="zoom">
      <div v-if="visible" class="dlg-body" role="dialog">
        <header class="dlg-head">
          <span><Plus :size="16" /> 批量加入看板</span>
          <button class="btn-close" @click="$emit('close')"><X :size="18" /></button>
        </header>
        <div class="dlg-content">
          <p class="meta">已选 <b>{{ deviceIds.length }}</b> 个设备, 将各自取第一个监控参数作默认卡片.</p>

          <label class="radio-row">
            <input type="radio" v-model="mode" value="existing" :disabled="!dashboards.length" />
            <span>加入已有看板</span>
          </label>
          <select v-if="mode === 'existing'" v-model="targetId" class="f-select"
                  :disabled="!dashboards.length">
            <option v-for="d in dashboards" :key="d.id" :value="d.id">
              {{ d.name }} ({{ d.cards.length }}/16)
            </option>
            <option v-if="!dashboards.length" :value="null">— 暂无看板, 请先新建 —</option>
          </select>

          <label class="radio-row">
            <input type="radio" v-model="mode" value="new" />
            <span>新建看板</span>
          </label>
          <input v-if="mode === 'new'" v-model="newName"
                 class="f-input" placeholder="看板名称" maxlength="64" />

          <p v-if="overflowMsg" class="warn">{{ overflowMsg }}</p>
        </div>
        <footer class="dlg-foot">
          <button class="ctrl ctrl-ghost" @click="$emit('close')" :disabled="busy">取消</button>
          <button class="ctrl ctrl-primary" :disabled="!canSubmit || busy" @click="submit">
            <span v-if="busy">提交中…</span>
            <span v-else>加入</span>
          </button>
        </footer>
      </div>
    </Transition>
  </Teleport>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import { Plus, X } from 'lucide-vue-next'
import { useDashboardStore } from '../composables/useDashboardStore'
import { api } from '../api'

const props = defineProps({
  visible: { type: Boolean, default: false },
  deviceIds: { type: Array, default: () => [] },
})
const emit = defineEmits(['close', 'done'])

const store = useDashboardStore()

const mode = ref('existing')
const targetId = ref(null)
const newName = ref('')
const busy = ref(false)

const dashboards = computed(() => store.dashboards.value || [])

const overflowMsg = computed(() => {
  if (mode.value === 'existing' && targetId.value) {
    const d = dashboards.value.find(x => x.id === targetId.value)
    if (d && d.cards.length + props.deviceIds.length > 16) {
      const remain = Math.max(0, 16 - d.cards.length)
      return `该看板已有 ${d.cards.length} 张, 加入 ${props.deviceIds.length} 个会超过 16 上限 (最多还能加 ${remain})`
    }
  }
  if (mode.value === 'new' && props.deviceIds.length > 16) {
    return `单看板上限 16, 当前选了 ${props.deviceIds.length} 个设备`
  }
  return ''
})

const canSubmit = computed(() => {
  if (!props.deviceIds.length) return false
  if (overflowMsg.value) return false
  if (mode.value === 'existing') return !!targetId.value
  return !!newName.value.trim()
})

async function submit() {
  busy.value = true
  try {
    // 确保 store 是最新的
    if (!store.loaded.value) await store.load()

    let did
    if (mode.value === 'new') {
      const d = await store.create(newName.value.trim().slice(0, 64))
      did = d.id
    } else {
      did = targetId.value
    }

    // 为每个 device 拉第一个 metric
    const cards = []
    for (const dvid of props.deviceIds) {
      try {
        const r = await api.get(`/api/devices/${dvid}/telemetry/metrics`)
        const metrics = r.metrics || []
        if (metrics.length) {
          cards.push({ device_id: dvid, metric: metrics[0].param_code })
        }
      } catch (e) { /* skip device */ }
    }
    if (cards.length) {
      await store.addCards(did, cards)
    }
    emit('done', { dashboardId: did, count: cards.length })
    emit('close')
  } catch (e) {
    alert('加入失败: ' + (e?.message || e))
  } finally {
    busy.value = false
  }
}

watch(() => props.visible, async (v) => {
  if (v) {
    busy.value = false
    if (!store.loaded.value) {
      try { await store.load() } catch {}
    }
    // 默认选项: 有看板 → existing 第一个; 无 → new
    if (dashboards.value.length) {
      mode.value = 'existing'
      targetId.value = dashboards.value[0].id
    } else {
      mode.value = 'new'
    }
    newName.value = ''
  }
})
</script>

<style scoped>
.dlg-mask {
  position: fixed; inset: 0;
  background: rgba(0, 0, 0, 0.5);
  z-index: 110;
}
.dlg-body {
  position: fixed; top: 50%; left: 50%;
  transform: translate(-50%, -50%);
  width: 440px; max-width: 92vw;
  background: var(--card-bg, #fff);
  border-radius: 8px;
  z-index: 111;
  box-shadow: 0 10px 40px rgba(0, 0, 0, 0.25);
  display: flex; flex-direction: column;
}
.dlg-head {
  padding: 12px 16px;
  border-bottom: 1px solid var(--border, #e5e7eb);
  display: flex; justify-content: space-between; align-items: center;
  font-weight: 600; font-size: 14px;
}
.dlg-head > span { display: inline-flex; align-items: center; gap: 8px; }
.btn-close { border: none; background: transparent; cursor: pointer; color: var(--text-muted, #6b7280); }
.btn-close:hover { color: var(--text, #111827); }

.dlg-content {
  padding: 16px;
  display: flex; flex-direction: column; gap: 10px;
}
.meta { font-size: 13px; color: var(--text-muted, #6b7280); margin: 0 0 4px 0; }
.meta b { color: var(--primary, #3b82f6); }

.radio-row { display: flex; align-items: center; gap: 8px; font-size: 13px; cursor: pointer; }
.f-input, .f-select {
  padding: 6px 10px;
  border: 1px solid var(--border, #e5e7eb);
  border-radius: 4px;
  background: var(--card-bg, #fff);
  font-size: 13px;
  margin-left: 22px;
}
.warn { color: #ef4444; font-size: 12px; margin: 0; }

.dlg-foot {
  padding: 10px 16px;
  border-top: 1px solid var(--border, #e5e7eb);
  display: flex; gap: 8px; justify-content: flex-end;
}
.ctrl {
  padding: 6px 14px;
  border-radius: 4px;
  cursor: pointer;
  font-size: 13px;
  border: 1px solid var(--border, #d1d5db);
}
.ctrl:disabled { opacity: 0.5; cursor: not-allowed; }
.ctrl-ghost { background: var(--card-bg, #fff); color: var(--text, #111827); }
.ctrl-ghost:hover:not(:disabled) { background: var(--bg-hover, #f9fafb); }
.ctrl-primary { background: var(--primary, #3b82f6); border-color: var(--primary, #3b82f6); color: white; }
.ctrl-primary:hover:not(:disabled) { opacity: 0.9; }

.fade-enter-from, .fade-leave-to { opacity: 0; }
.fade-enter-active, .fade-leave-active { transition: opacity 0.2s; }
.zoom-enter-from, .zoom-leave-to { opacity: 0; transform: translate(-50%, -50%) scale(0.96); }
.zoom-enter-active, .zoom-leave-active { transition: opacity 0.2s, transform 0.2s; }
</style>
