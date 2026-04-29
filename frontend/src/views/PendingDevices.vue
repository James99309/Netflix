<!--
  PendingDevices.vue (Sprint H.4 改造)
  双 tab:
    1. 待确认设备 — source=edge_pending (Sprint C 历史数据, 新方案下基本不会再有)
    2. 网关陌生尝试 — 来自网关 rejected_attempts 表 (Sprint H 新增, 主流程)
-->
<template>
  <PageLayout>
    <template #top>
      <NfBreadcrumb :items="[{ label: 'NetFlex', to: '/' }, { label: '陌生设备' }]" />
      <div class="tabs">
        <button
          class="tab-btn"
          :class="{ active: activeTab === 'rejected' }"
          @click="activeTab = 'rejected'; reload()"
        >
          <ShieldAlert :size="14" />
          <span>网关陌生尝试</span>
          <span v-if="rejected.length" class="tab-num">{{ rejected.length }}</span>
        </button>
        <button
          class="tab-btn"
          :class="{ active: activeTab === 'pending' }"
          @click="activeTab = 'pending'; reload()"
        >
          <Inbox :size="14" />
          <span>待确认设备 (历史)</span>
          <span v-if="items.length" class="tab-num">{{ items.length }}</span>
        </button>

        <span class="tab-spacer"></span>
        <button class="ctrl ctrl-ghost" @click="reload">
          <RotateCcw :size="14" /> 刷新
        </button>
      </div>
    </template>

    <!-- Tab 1: 网关陌生尝试 -->
    <div v-if="activeTab === 'rejected'">
      <div v-if="loading" class="state-empty"><p>加载中…</p></div>
      <div v-else-if="!rejected.length" class="state-empty">
        <ShieldCheck :size="48" style="opacity:0.4" />
        <p>没有被网关拒绝的设备尝试</p>
        <p class="hint">网关已开启严格白名单, 任何未在平台录入的设备发来的请求会被记录在这里. 当前清单为空, 说明没有可疑流量.</p>
      </div>

      <div v-else class="rejected-list">
        <div v-for="r in rejected" :key="r.id" class="rejected-card">
          <div class="card-row card-info">
            <div class="info-col main">
              <div class="info-label">来源 IP</div>
              <div class="info-val main-val mono">{{ r.ip }}</div>
            </div>
            <div class="info-col">
              <div class="info-label">设备类型 (驱动猜的)</div>
              <div class="info-val">{{ r.device_type }}</div>
            </div>
            <div class="info-col">
              <div class="info-label">尝试次数</div>
              <div class="info-val num">
                <span class="count-pill">{{ r.count }}</span>
              </div>
            </div>
            <div class="info-col">
              <div class="info-label">首次尝试</div>
              <div class="info-val">{{ formatTime(r.first_attempt_at) }}</div>
            </div>
            <div class="info-col">
              <div class="info-label">最近尝试</div>
              <div class="info-val">{{ formatTime(r.last_attempt_at) }}</div>
            </div>
          </div>

          <div class="card-row card-actions">
            <button class="ctrl ctrl-primary" @click="addToWhitelist(r)">
              <Check :size="14" /> 加入白名单 (录为新设备)
            </button>
            <button class="ctrl ctrl-danger" @click="dismiss(r)">
              <X :size="14" /> 忽略 (清记录)
            </button>
          </div>
        </div>
      </div>
    </div>

    <!-- Tab 2: 待确认设备 (Sprint C 历史) -->
    <div v-else>
      <div v-if="loading" class="state-empty"><p>加载中…</p></div>
      <div v-else-if="!items.length" class="state-empty">
        <Inbox :size="48" style="opacity:0.4" />
        <p>暂无待确认设备</p>
        <p class="hint">Sprint H 启用严格白名单后, 网关不再 auto-register, 此 tab 只显示历史 source=edge_pending 设备.</p>
      </div>

      <div v-else class="pending-list">
        <div v-for="d in items" :key="d.id" class="pending-card">
          <div class="card-row card-info">
            <div class="info-col main">
              <div class="info-label">设备名称</div>
              <div class="info-val main-val">{{ d.name }}</div>
            </div>
            <div class="info-col">
              <div class="info-label">设备类型</div>
              <div class="info-val">{{ d.type }}</div>
            </div>
            <div class="info-col">
              <div class="info-label">网关下发编码</div>
              <div class="info-val mono">{{ d.device_code || '—' }}</div>
            </div>
            <div class="info-col">
              <div class="info-label">MAC</div>
              <div class="info-val mono">{{ d.mac_address || '—' }}</div>
            </div>
            <div class="info-col">
              <div class="info-label">上报时间</div>
              <div class="info-val">{{ formatTime(d.last_seen_at) || '—' }}</div>
            </div>
          </div>

          <div class="card-row card-match">
            <div class="match-label">
              <Sparkles :size="14" />
              <span>智能推荐型号</span>
            </div>
            <div class="match-chips">
              <template v-if="matches[d.id]?.loading">
                <span class="muted">推荐中…</span>
              </template>
              <template v-else-if="matches[d.id]?.suggestions?.length">
                <button
                  v-for="pt in matches[d.id].suggestions"
                  :key="pt.id"
                  class="suggest-chip"
                  :class="{ active: selected[d.id] === pt.id }"
                  @click="selected[d.id] = pt.id"
                  :title="pt.spec || ''"
                >
                  <Check v-if="selected[d.id] === pt.id" :size="12" />
                  {{ pt.name }}<span class="model-suf" v-if="pt.model">·{{ pt.model }}</span>
                </button>
              </template>
              <template v-else>
                <span class="muted">无匹配建议</span>
              </template>
            </div>
          </div>

          <div class="card-row card-actions">
            <span v-if="errors[d.id]" class="row-error">{{ errors[d.id] }}</span>
            <button class="ctrl ctrl-primary" :disabled="!selected[d.id] || saving[d.id]" @click="doConfirm(d)">
              <Check :size="14" />
              {{ saving[d.id] ? '转正中…' : '转正' }}
            </button>
            <button class="ctrl ctrl-danger" :disabled="saving[d.id]" @click="doReject(d)">
              <X :size="14" /> 拒收
            </button>
          </div>
        </div>
      </div>
    </div>
  </PageLayout>
</template>

<script setup>
import { ref, reactive, onMounted } from 'vue'
import { Inbox, Sparkles, Check, X, RotateCcw, Search, ShieldAlert, ShieldCheck } from 'lucide-vue-next'
import { api } from '../api'
import PageLayout from '../components/PageLayout.vue'
import NfBreadcrumb from '../components/NfBreadcrumb.vue'

const activeTab = ref('rejected')  // 默认打开"网关陌生尝试" — 这是新方案主战场
const items = ref([])         // edge_pending 设备 (Sprint C 历史)
const rejected = ref([])      // rejected_attempts (网关陌生尝试)
const matches = reactive({})
const selected = reactive({})
const saving = reactive({})
const errors = reactive({})
const loading = ref(false)

async function reload() {
  loading.value = true
  try {
    if (activeTab.value === 'pending') {
      const data = await api.get('/api/devices/pending')
      items.value = Array.isArray(data) ? data : (data.items || [])
      items.value.forEach(d => loadMatch(d.id))
    } else {
      const data = await api.get('/api/edge-rejected-attempts')
      rejected.value = Array.isArray(data) ? data : []
    }
  } catch (e) {
    console.error(e)
    if (activeTab.value === 'pending') items.value = []
    else rejected.value = []
  } finally {
    loading.value = false
  }
}

async function loadMatch(did) {
  matches[did] = { loading: true, suggestions: [] }
  try {
    const r = await api.get(`/api/devices/${did}/match-suggestions`)
    matches[did] = { loading: false, suggestions: r.suggestions || [] }
    if (!selected[did] && r.suggestions?.length) selected[did] = r.suggestions[0].id
  } catch (e) {
    matches[did] = { loading: false, suggestions: [] }
  }
}

async function doConfirm(d) {
  errors[d.id] = ''
  if (!selected[d.id]) { errors[d.id] = '请先选择产品型号'; return }
  saving[d.id] = true
  try {
    await api.post(`/api/devices/${d.id}/confirm`, { product_type_id: selected[d.id] })
    items.value = items.value.filter(x => x.id !== d.id)
  } catch (e) {
    errors[d.id] = e.message || '转正失败'
  } finally { saving[d.id] = false }
}

async function doReject(d) {
  if (!confirm(`确定拒收"${d.name}"?`)) return
  saving[d.id] = true
  try {
    await api.post(`/api/devices/${d.id}/reject`)
    items.value = items.value.filter(x => x.id !== d.id)
  } catch (e) {
    errors[d.id] = e.message || '拒收失败'
  } finally { saving[d.id] = false }
}

// === H.4 新增动作 ===

function addToWhitelist(r) {
  // 跳转到设备管理 + 触发新增弹窗 + 预填 IP/type
  // 这里走 query 参数, Devices.vue 接收后打开抽屉
  const params = new URLSearchParams({
    new: '1',
    device_ip: r.ip,
    device_type: r.device_type,
  })
  window.location.href = '/devices?' + params.toString()
}

async function dismiss(r) {
  if (!confirm(`忽略来自 ${r.ip} 的 ${r.count} 次尝试?`)) return
  try {
    await api.delete(`/api/edge-rejected-attempts/${r.id}`)
    rejected.value = rejected.value.filter(x => x.id !== r.id)
  } catch (e) {
    alert(e.message || '清除失败')
  }
}

function formatTime(iso) {
  if (!iso) return ''
  const d = new Date(iso)
  if (isNaN(d.getTime())) return ''
  const pad = n => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth()+1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`
}

onMounted(reload)
</script>

<style scoped>
/* tabs */
.tabs {
  display: flex; gap: 4px; align-items: center;
  border-bottom: 1px solid var(--border-light);
  margin-bottom: 8px;
}
.tab-btn {
  display: inline-flex; align-items: center; gap: 6px;
  padding: 10px 16px; border: none; background: transparent;
  font-size: 13px; color: var(--text-2); cursor: pointer;
  border-bottom: 2px solid transparent;
}
.tab-btn:hover { background: var(--surface); }
.tab-btn.active {
  color: var(--primary); border-bottom-color: var(--primary); font-weight: 600;
}
.tab-num {
  display: inline-block; padding: 0 6px; border-radius: 8px;
  background: var(--surface); font-size: 11px; min-width: 18px; text-align: center;
}
.tab-btn.active .tab-num { background: var(--primary); color: var(--white); }
.tab-spacer { flex: 1; }

.state-empty {
  padding: 80px 20px; text-align: center; color: var(--text-3);
  display: flex; flex-direction: column; align-items: center; gap: 12px;
}
.state-empty .hint { font-size: 13px; max-width: 480px; }

.rejected-list, .pending-list {
  display: flex; flex-direction: column; gap: 12px;
  padding: 12px 0;
}
.rejected-card, .pending-card {
  background: var(--white); border: 1px solid var(--border-light);
  border-radius: var(--radius); padding: 16px;
  display: flex; flex-direction: column; gap: 12px;
  box-shadow: 0 1px 2px rgba(0,0,0,0.03);
}
.rejected-card { border-left: 3px solid #f59e0b; }

.card-row { display: flex; gap: 16px; align-items: flex-start; flex-wrap: wrap; }
.card-info { padding-bottom: 12px; border-bottom: 1px dashed var(--border-light); }
.info-col { min-width: 120px; }
.info-col.main { min-width: 180px; flex: 1; }
.info-label { font-size: 11px; color: var(--text-3); margin-bottom: 4px; }
.info-val { font-size: 14px; color: var(--text); }
.main-val { font-weight: 600; font-size: 16px; }
.mono { font-family: var(--font-num, monospace); font-size: 13px; }
.num { font-family: var(--font-num, monospace); }

.count-pill {
  display: inline-block; padding: 2px 10px; border-radius: 12px;
  background: #fef3c7; color: #92400e; font-weight: 600;
}

.card-match { align-items: center; }
.match-label {
  display: flex; align-items: center; gap: 4px;
  font-size: 13px; color: var(--text-2); font-weight: 500;
}
.match-chips { display: flex; flex-wrap: wrap; gap: 6px; flex: 1; }

.suggest-chip {
  display: inline-flex; align-items: center; gap: 4px;
  padding: 6px 12px; border-radius: 16px;
  border: 1px solid var(--border); background: var(--white);
  cursor: pointer; font-size: 13px; color: var(--text);
}
.suggest-chip.active { background: var(--primary); color: var(--white); border-color: var(--primary); }
.model-suf { color: var(--text-3); font-size: 11px; }
.suggest-chip.active .model-suf { color: rgba(255,255,255,0.85); }
.muted { color: var(--text-3); font-size: 13px; }

.card-actions { justify-content: flex-end; gap: 8px; }
.row-error { color: #b91c1c; font-size: 13px; margin-right: auto; }

.ctrl {
  display: inline-flex; align-items: center; gap: 4px;
  height: 32px; padding: 0 14px; border-radius: var(--radius-sm);
  font-size: 13px; cursor: pointer; border: 1px solid var(--border);
  background: var(--white); color: var(--text);
}
.ctrl:disabled { opacity: 0.5; cursor: not-allowed; }
.ctrl-ghost:hover { background: var(--surface); }
.ctrl-primary { background: var(--primary); color: var(--white); border-color: var(--primary); }
.ctrl-danger { border-color: #fecaca; color: #b91c1c; background: #fef2f2; }
.ctrl-danger:hover { background: #fee2e2; }
</style>
