<!--
  RejectedAttemptDetailDrawer — 陌生访问详情抽屉 (Sprint H.7)

  Sprint H.7 改动:
    - "尝试类型 (驱动猜的)" → "来源" (用真实 gateway_name + driver_name 字段)
    - 加 payload_history 时间轴展示 (最多 10 次尝试的请求体)
-->
<template>
  <Teleport to="body">
    <Transition name="drawer">
      <div v-if="visible" class="drawer-mask" @click="close" />
    </Transition>
    <Transition name="slide">
      <aside v-if="visible" class="drawer-panel" role="dialog">
        <header class="drawer-header">
          <h3>陌生访问详情</h3>
          <button class="icon-btn" @click="close" aria-label="关闭">
            <X :size="18" />
          </button>
        </header>

        <div class="drawer-body">
          <section v-if="record" class="info-grid">
            <div class="info-item">
              <div class="info-label">设备 IP</div>
              <div class="info-val mono main-val">{{ record.ip }}</div>
            </div>
            <div class="info-item">
              <div class="info-label">来源</div>
              <div class="info-val">{{ sourceLabel }}</div>
            </div>
            <div class="info-item">
              <div class="info-label">处理状态</div>
              <div class="info-val">
                <span class="rej-status-badge" :class="'rej-' + (record.status || 'pending')">
                  {{ STATUS_LABELS[record.status] || (record.status || 'pending') }}
                </span>
              </div>
            </div>
            <div class="info-item">
              <div class="info-label">尝试次数</div>
              <div class="info-val num">
                <span class="count-pill">{{ record.count }}</span>
              </div>
            </div>
            <div class="info-item">
              <div class="info-label">首次尝试时间</div>
              <div class="info-val">{{ formatTime(record.first_attempt_at) }}</div>
            </div>
            <div class="info-item">
              <div class="info-label">最近尝试时间</div>
              <div class="info-val">{{ formatTime(record.last_attempt_at) }}</div>
            </div>
          </section>

          <!-- Sprint H.7: 历史请求体时间轴 (最多 10 条) -->
          <section v-if="record" class="payload-section">
            <div class="section-label">
              <Clock :size="13" style="vertical-align:-2px" />
              请求体记录
              <span v-if="historyList.length" class="hist-count num">{{ historyList.length }}/{{ record.count }}</span>
            </div>

            <template v-if="historyList.length">
              <div class="hist-tabs" v-if="historyList.length > 1">
                <button v-for="(h, i) in historyList" :key="i"
                        class="hist-tab" :class="{ active: activeHistIdx === i }"
                        @click="activeHistIdx = i">
                  <span class="hist-idx num">#{{ historyList.length - i }}</span>
                  <span class="hist-time">{{ formatShortTime(h.ts) }}</span>
                </button>
              </div>
              <div class="hist-meta">
                <span>第 {{ historyList.length - activeHistIdx }} 次尝试</span>
                <span class="meta-sep">·</span>
                <span>{{ formatTime(currentHist.ts) }}</span>
              </div>
              <pre class="payload-box">{{ prettyPayloadOf(currentHist.payload) }}</pre>
              <p class="hint" v-if="record.count > historyList.length">
                提示: 该记录累计 {{ record.count }} 次, 最早的 {{ record.count - historyList.length }} 次未保留 (历史最多 10 条)
              </p>
            </template>

            <!-- 老数据 fallback: 没有 payload_history, 显示 last_payload -->
            <template v-else-if="prettyLast">
              <div class="hist-meta">
                <span>最近一次</span>
                <span class="meta-sep">·</span>
                <span>{{ formatTime(record.last_attempt_at) }}</span>
              </div>
              <pre class="payload-box">{{ prettyLast }}</pre>
              <p class="hint">该记录是 H.7 之前的, 网关只缓存了最近一次. 后续新尝试会保留历史.</p>
            </template>

            <div v-else class="payload-empty">该记录无 payload 缓存 (老数据)</div>
          </section>
        </div>

        <footer v-if="record && record.status === 'pending'" class="drawer-footer">
          <button class="ctrl ctrl-ghost" @click="onBlock">
            <X :size="14" /> 屏蔽
          </button>
          <button class="ctrl ctrl-primary" @click="onPromote">
            <Check :size="14" /> 加入白名单 (转正)
          </button>
        </footer>
        <footer v-else-if="record && record.status === 'blocked'" class="drawer-footer">
          <button class="ctrl ctrl-ghost" @click="onUnblock">
            取消屏蔽
          </button>
          <span class="footer-hint">屏蔽中, 取消屏蔽后才可删除记录</span>
        </footer>
        <footer v-else-if="record && record.status === 'promoted'" class="drawer-footer">
          <button class="ctrl ctrl-ghost" @click="onDelete">
            <X :size="14" /> 删除记录
          </button>
          <span class="footer-hint">该记录已转正</span>
        </footer>
        <footer v-else-if="record" class="drawer-footer">
          <span class="footer-hint">该记录已处理 ({{ STATUS_LABELS[record.status] }}), 不可再操作</span>
        </footer>
      </aside>
    </Transition>
  </Teleport>
</template>

<script setup>
import { computed, ref, watch } from 'vue'
import { X, Check, Clock } from 'lucide-vue-next'

const props = defineProps({
  visible: { type: Boolean, default: false },
  record:  { type: Object,  default: null },
})

const emit = defineEmits(['update:visible', 'promote', 'dismiss'])

const STATUS_LABELS = {
  pending:   '待处理',
  promoted:  '已转正',
  dismissed: '已忽略',
}

// === 来源 (用后端真值, 不再前端拼接) ===
const sourceLabel = computed(() => {
  if (!props.record) return ''
  const gw = props.record.gateway_name || 'edge-gateway'
  const dr = props.record.driver_name || props.record.device_type || '未知驱动'
  return `${gw} · ${dr}`
})

// === payload_history 时间轴 ===
const activeHistIdx = ref(0)
// 倒序: 最新的在最前 (index=0)
const historyList = computed(() => {
  if (!props.record || !Array.isArray(props.record.payload_history)) return []
  return [...props.record.payload_history].reverse()
})
const currentHist = computed(() => historyList.value[activeHistIdx.value] || { ts: '', payload: '' })

watch(() => props.record?.id, () => {
  activeHistIdx.value = 0
})

function prettyPayloadOf(p) {
  if (!p) return ''
  try {
    return JSON.stringify(JSON.parse(p), null, 2)
  } catch {
    return String(p)
  }
}

const prettyLast = computed(() => {
  if (!props.record || !props.record.last_payload) return ''
  return prettyPayloadOf(props.record.last_payload)
})

function formatTime(iso) {
  if (!iso) return '—'
  const d = new Date(iso)
  if (isNaN(d.getTime())) return '—'
  const pad = n => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth()+1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`
}
function formatShortTime(iso) {
  if (!iso) return ''
  const d = new Date(iso)
  if (isNaN(d.getTime())) return ''
  const pad = n => String(n).padStart(2, '0')
  return `${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`
}

function close() { emit('update:visible', false) }
function onPromote() { emit('promote', props.record); close() }
function onDismiss() { emit('dismiss', props.record); close() }
</script>

<style scoped>
.drawer-mask {
  position: fixed; inset: 0;
  background: rgba(0,0,0,0.3);
  backdrop-filter: blur(3px);
  z-index: 500;
}
.drawer-panel {
  position: fixed; top: 0; right: 0; bottom: 0;
  width: 580px; max-width: 100vw;
  background: var(--white);
  box-shadow: -2px 0 20px rgba(0,0,0,0.15);
  display: flex; flex-direction: column;
  z-index: 501;
}
.drawer-header {
  display: flex; align-items: center; justify-content: space-between;
  padding: 18px 24px;
  border-bottom: 1px solid var(--border-light);
}
.drawer-header h3 { font-size: 16px; font-weight: 600; color: var(--text); }
.icon-btn {
  width: 28px; height: 28px;
  border: none; background: none;
  border-radius: var(--radius-sm);
  display: flex; align-items: center; justify-content: center;
  cursor: pointer; color: var(--text-3);
}
.icon-btn:hover { background: var(--surface); color: var(--text); }

.drawer-body { flex: 1; overflow-y: auto; padding: 20px 24px; }

.info-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 14px 20px;
  margin-bottom: 20px;
}
.info-item { display: flex; flex-direction: column; gap: 4px; }
.info-label { font-size: 11px; color: var(--text-3); }
.info-val { font-size: 14px; color: var(--text); word-break: break-all; }
.main-val { font-weight: 600; font-size: 15px; }
.mono { font-family: var(--font-num, monospace); }
.num { font-family: var(--font-num, monospace); }

.count-pill {
  display: inline-block; padding: 1px 8px; border-radius: 10px;
  background: #fef3c7; color: #92400e;
  font-size: 12px;
}

.rej-status-badge {
  display: inline-block; padding: 2px 10px; border-radius: 12px;
  font-size: 12px;
}
.rej-status-badge.rej-pending   { background: #fef3c7; color: #92400e; }
.rej-status-badge.rej-promoted  { background: #dcfce7; color: #15803d; }
.rej-status-badge.rej-blocked  { background: #fee2e2; color: #b91c1c; }
.rej-status-badge.rej-dismissed { background: #f3f4f6; color: #6b7280; }  /* 兼容残留 */

.payload-section { margin-top: 8px; }
.section-label {
  font-size: 12px;
  color: var(--text-3);
  margin-bottom: 8px;
  display: flex; align-items: center; gap: 4px;
}
.hist-count {
  margin-left: auto;
  background: var(--surface);
  padding: 1px 8px;
  border-radius: 8px;
  font-size: 11px;
  color: var(--text-2);
}

.hist-tabs {
  display: flex; gap: 4px;
  overflow-x: auto;
  padding: 0 0 6px;
  margin-bottom: 8px;
  border-bottom: 1px dashed var(--border-light);
}
.hist-tab {
  display: inline-flex; flex-direction: column; align-items: center;
  gap: 2px;
  padding: 6px 10px; min-width: 64px;
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  background: var(--white);
  cursor: pointer;
  font-family: var(--font-cn);
  transition: all var(--duration) var(--ease);
}
.hist-tab:hover { background: var(--surface); }
.hist-tab.active {
  background: var(--accent-bg);
  border-color: var(--accent);
  color: var(--accent);
}
.hist-idx { font-size: 12px; }
.hist-time { font-size: 10.5px; color: var(--text-3); }
.hist-tab.active .hist-time { color: var(--accent); }

.hist-meta {
  font-size: 12px; color: var(--text-3);
  margin-bottom: 6px;
  display: flex; align-items: center; gap: 6px;
}
.meta-sep { opacity: 0.4; }

.payload-box {
  background: var(--surface);
  padding: 12px;
  border-radius: var(--radius-sm);
  font-family: var(--font-num, monospace);
  font-size: 12px;
  color: var(--text-2);
  white-space: pre-wrap;
  word-break: break-all;
  max-height: 240px;
  overflow-y: auto;
  margin: 0;
}
.hint {
  font-size: 11.5px; color: var(--text-3);
  margin: 6px 0 0;
}
.payload-empty {
  background: var(--surface);
  padding: 16px; border-radius: var(--radius-sm);
  font-size: 13px; color: var(--text-3); text-align: center;
}

.drawer-footer {
  display: flex;
  align-items: center;
  justify-content: flex-end;
  gap: 12px;
  padding: 14px 24px;
  border-top: 1px solid var(--border-light);
  flex-shrink: 0;
}
.footer-hint {
  font-size: 13px;
  color: var(--text-3);
  font-style: italic;
}

.ctrl {
  display: inline-flex; align-items: center; gap: 6px;
  height: 32px; padding: 0 14px;
  border-radius: var(--radius-sm);
  font-size: 13px;
  cursor: pointer;
  border: 1px solid var(--border);
  background: var(--white);
  color: var(--text);
  font-family: var(--font-cn);
}
.ctrl:hover { background: var(--surface); }
.ctrl-primary {
  background: var(--accent, #d97757);
  color: var(--white);
  border-color: var(--accent, #d97757);
}
.ctrl-primary:hover { opacity: 0.9; background: var(--accent, #d97757); }

.drawer-enter-active, .drawer-leave-active { transition: opacity 0.2s ease; }
.drawer-enter-from, .drawer-leave-to { opacity: 0; }
.slide-enter-active, .slide-leave-active { transition: transform 0.25s cubic-bezier(0.4, 0, 0.2, 1); }
.slide-enter-from, .slide-leave-to { transform: translateX(100%); }
</style>
