<!--
  AddDevicesDrawer.vue (Sprint S3-3, 2026-05-23)
  设备中心 / 实时看板 — 右侧抽屉, 选设备加入看板

  左侧系统树 + 右侧设备表 (多选), 已加入禁选
  Props:
    visible: Boolean
    existingDeviceIds: Set<number>   (当前看板已含 device_id 集合, 用于禁选 + 上限计算)
  Emits:
    close
    submit(deviceIds: number[])     父组件负责 addCards 调用 + metric 默认选第一个
-->
<template>
  <Teleport to="body">
    <Transition name="fade">
      <div v-if="visible" class="drawer-mask" @click.self="$emit('close')" />
    </Transition>
    <Transition name="slide">
      <aside v-if="visible" class="drawer-body">
        <header class="drawer-head">
          <span><Plus :size="16" /> 添加设备到看板</span>
          <X :size="18" class="btn-close" @click="$emit('close')" />
        </header>
        <div class="drawer-content">
          <aside class="tree">
            <div class="tree-title">按系统筛选</div>
            <div class="tree-node" :class="{ active: systemFilter == null }"
                 @click="systemFilter = null">
              <span>全部</span><span class="cnt">{{ devices.length }}</span>
            </div>
            <div v-for="s in systems" :key="s.id"
                 class="tree-node"
                 :class="{ active: systemFilter === s.id }"
                 @click="systemFilter = s.id">
              <span>{{ s.name }}</span>
              <span class="cnt">{{ countBySystem(s.id) }}</span>
            </div>
          </aside>
          <main class="dev-list">
            <div class="search-bar">
              <input v-model="search" placeholder="搜索 名称/SN" class="f-input" />
              <span class="result-count">
                可选 {{ availableCount }} / 共 {{ filteredDevices.length }}
              </span>
            </div>
            <div class="tbl-wrap">
              <table class="add-tbl">
                <thead>
                  <tr>
                    <th class="th-sel">
                      <input type="checkbox"
                             :checked="allFilteredSelected"
                             @change="toggleAllFiltered" />
                    </th>
                    <th>名称</th><th>SN</th><th>类型</th><th>系统</th><th>状态</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="d in filteredDevices" :key="d.id"
                      :class="{ disabled: existingDeviceIds.has(d.id) }">
                    <td>
                      <input type="checkbox" v-model="selected" :value="d.id"
                             :disabled="existingDeviceIds.has(d.id)" />
                    </td>
                    <td>{{ d.name }}</td>
                    <td class="mono">{{ d.sn || '—' }}</td>
                    <td>{{ d.device_type || '—' }}</td>
                    <td>{{ systemName(d.system_id) }}</td>
                    <td>
                      <span v-if="existingDeviceIds.has(d.id)" class="tag-added">已加入</span>
                      <template v-else>
                        <span class="status-dot" :class="`s-${d.status}`"></span>
                        {{ statusLabel(d.status) }}
                      </template>
                    </td>
                  </tr>
                  <tr v-if="!filteredDevices.length">
                    <td colspan="6" class="empty-tip">暂无设备</td>
                  </tr>
                </tbody>
              </table>
            </div>
          </main>
        </div>
        <footer class="drawer-footer">
          <span v-if="overflowMsg" class="warn">{{ overflowMsg }}</span>
          <button class="ctrl ctrl-ghost" @click="$emit('close')">取消</button>
          <button class="ctrl ctrl-primary"
                  :disabled="!selected.length || willOverflow"
                  @click="submit">
            加入 ({{ selected.length }})
          </button>
        </footer>
      </aside>
    </Transition>
  </Teleport>
</template>

<script setup>
import { ref, computed, watch } from 'vue'
import { storeToRefs } from 'pinia'
import { X, Plus } from 'lucide-vue-next'
import { useProjectStore } from '../stores/project'
import { api } from '../api'

const props = defineProps({
  visible: { type: Boolean, default: false },
  existingDeviceIds: { type: Set, default: () => new Set() },
})
const emit = defineEmits(['close', 'submit'])

const projectStore = useProjectStore()
const { currentProjectId } = storeToRefs(projectStore)

const systems = ref([])
const devices = ref([])
const systemFilter = ref(null)
const search = ref('')
const selected = ref([])

const CARD_LIMIT = 16
const existingCount = computed(() => props.existingDeviceIds.size)
const canAdd = computed(() => Math.max(0, CARD_LIMIT - existingCount.value))
const willOverflow = computed(() => selected.value.length > canAdd.value)
const overflowMsg = computed(() => {
  if (willOverflow.value) {
    return `单看板最多 ${CARD_LIMIT} 张, 当前已 ${existingCount.value}, 最多还能加 ${canAdd.value}`
  }
  if (canAdd.value === 0) return `当前看板已满 ${CARD_LIMIT}/${CARD_LIMIT}, 无法添加`
  return ''
})

const filteredDevices = computed(() => {
  let list = devices.value
  if (systemFilter.value != null) {
    list = list.filter(d => d.system_id === systemFilter.value)
  }
  if (search.value.trim()) {
    const kw = search.value.trim().toLowerCase()
    list = list.filter(d =>
      (d.name || '').toLowerCase().includes(kw) ||
      (d.sn || '').toLowerCase().includes(kw)
    )
  }
  // 在线优先
  const order = { online: 0, fault: 1, offline: 2 }
  return [...list].sort((a, b) => {
    const oa = order[a.status] ?? 99
    const ob = order[b.status] ?? 99
    if (oa !== ob) return oa - ob
    return (a.name || '').localeCompare(b.name || '', 'zh')
  })
})

const availableCount = computed(() =>
  filteredDevices.value.filter(d => !props.existingDeviceIds.has(d.id)).length)

const allFilteredSelected = computed(() => {
  const selectable = filteredDevices.value.filter(d => !props.existingDeviceIds.has(d.id))
  if (!selectable.length) return false
  return selectable.every(d => selected.value.includes(d.id))
})

function toggleAllFiltered(e) {
  const selectable = filteredDevices.value
    .filter(d => !props.existingDeviceIds.has(d.id)).map(d => d.id)
  if (e.target.checked) {
    selected.value = [...new Set([...selected.value, ...selectable])]
  } else {
    selected.value = selected.value.filter(id => !selectable.includes(id))
  }
}

function countBySystem(sid) {
  return devices.value.filter(d => d.system_id === sid).length
}

function systemName(sid) {
  if (!sid) return '—'
  return systems.value.find(s => s.id === sid)?.name || `#${sid}`
}

function statusLabel(s) {
  return ({ online: '在线', offline: '离线', fault: '故障' })[s] || (s || '—')
}

async function load() {
  if (!currentProjectId.value) return
  const pid = currentProjectId.value
  try {
    const [s, d] = await Promise.all([
      api.get(`/api/systems?project_id=${pid}`).catch(() => []),
      api.get(`/api/devices?project_id=${pid}`).catch(() => []),
    ])
    systems.value = Array.isArray(s) ? s : (s.items || [])
    devices.value = Array.isArray(d) ? d : (d.items || [])
  } catch (e) {
    console.error('[AddDevicesDrawer] load failed', e)
  }
}

function submit() {
  if (willOverflow.value || !selected.value.length) return
  emit('submit', [...selected.value])
}

watch(() => props.visible, (v) => {
  if (v) {
    selected.value = []
    search.value = ''
    systemFilter.value = null
    load()
  }
})
</script>

<style scoped>
.drawer-mask {
  position: fixed; inset: 0;
  background: rgba(0,0,0,0.4);
  z-index: 90;
}
.drawer-body {
  position: fixed; top: 0; right: 0; bottom: 0;
  width: 72vw; max-width: 1100px; min-width: 700px;
  background: var(--card-bg, #fff);
  z-index: 91;
  display: flex; flex-direction: column;
  box-shadow: -4px 0 16px rgba(0,0,0,0.1);
}
.drawer-head {
  padding: 12px 16px;
  border-bottom: 1px solid var(--border, #e5e7eb);
  display: flex; justify-content: space-between; align-items: center;
  font-weight: 600; font-size: 14px;
}
.drawer-head > span { display: inline-flex; align-items: center; gap: 8px; }
.btn-close { cursor: pointer; color: var(--text-muted, #6b7280); }
.btn-close:hover { color: var(--text, #111827); }

.drawer-content { flex: 1; display: flex; overflow: hidden; min-height: 0; }
.tree {
  width: 200px; border-right: 1px solid var(--border, #e5e7eb);
  padding: 8px; overflow-y: auto;
  background: var(--bg-hover, #f9fafb);
}
.tree-title { font-size: 11px; color: var(--text-muted, #6b7280); padding: 4px 8px; text-transform: uppercase; letter-spacing: 0.5px; }
.tree-node {
  padding: 6px 10px; cursor: pointer; border-radius: 4px;
  font-size: 13px; color: var(--text, #111827);
  display: flex; justify-content: space-between; align-items: center;
  margin-bottom: 2px;
}
.tree-node:hover { background: var(--card-bg, #fff); }
.tree-node.active { background: var(--primary, #3b82f6); color: white; }
.tree-node .cnt { font-size: 11px; opacity: 0.7; }

.dev-list { flex: 1; padding: 12px; display: flex; flex-direction: column; gap: 8px; overflow: hidden; min-width: 0; }
.search-bar { display: flex; gap: 8px; align-items: center; flex-shrink: 0; }
.f-input { flex: 1; padding: 6px 10px; border: 1px solid var(--border, #e5e7eb); border-radius: 4px; background: var(--card-bg, #fff); font-size: 13px; }
.result-count { font-size: 11px; color: var(--text-muted, #6b7280); white-space: nowrap; }

.tbl-wrap { flex: 1; overflow: auto; border: 1px solid var(--border, #e5e7eb); border-radius: 6px; }
.add-tbl { width: 100%; border-collapse: collapse; font-size: 13px; }
.add-tbl thead { position: sticky; top: 0; background: var(--bg-hover, #f9fafb); z-index: 1; }
.add-tbl th, .add-tbl td { padding: 7px 10px; text-align: left; border-bottom: 1px solid var(--border, #e5e7eb); white-space: nowrap; }
.add-tbl th { font-weight: 600; color: var(--text, #111827); font-size: 12px; }
.add-tbl tr.disabled { opacity: 0.5; }
.th-sel { width: 1%; }
.mono { font-family: ui-monospace, monospace; font-size: 12px; color: var(--text-muted, #6b7280); }
.status-dot { display: inline-block; width: 8px; height: 8px; border-radius: 50%; margin-right: 6px; vertical-align: middle; }
.s-online { background: #10b981; }
.s-offline { background: #9ca3af; }
.s-fault { background: #ef4444; }
.tag-added { font-size: 11px; padding: 2px 8px; background: var(--bg-hover, #f3f4f6); border-radius: 3px; color: var(--text-muted, #6b7280); }
.empty-tip { text-align: center; color: var(--text-muted, #9ca3af); padding: 40px 0 !important; }

.drawer-footer {
  padding: 12px 16px;
  border-top: 1px solid var(--border, #e5e7eb);
  display: flex; gap: 8px; justify-content: flex-end; align-items: center;
  flex-shrink: 0;
}
.warn { color: #ef4444; font-size: 12px; margin-right: auto; }
.ctrl { padding: 6px 14px; border-radius: 4px; cursor: pointer; font-size: 13px; border: 1px solid var(--border, #d1d5db); }
.ctrl-ghost { background: var(--card-bg, #fff); color: var(--text, #111827); }
.ctrl-ghost:hover { background: var(--bg-hover, #f9fafb); }
.ctrl-primary { background: var(--primary, #3b82f6); border-color: var(--primary, #3b82f6); color: white; }
.ctrl-primary:hover:not(:disabled) { opacity: 0.9; }
.ctrl-primary:disabled { opacity: 0.4; cursor: not-allowed; }

.fade-enter-from, .fade-leave-to { opacity: 0; }
.fade-enter-active, .fade-leave-active { transition: opacity 0.25s; }
.slide-enter-from, .slide-leave-to { transform: translateX(100%); }
.slide-enter-active, .slide-leave-active { transition: transform 0.25s ease-out; }
</style>
