<!--
  DriverDetailDrawer — 驱动版本详情抽屉
  两大区块:
    ① 基本信息: 类型 / 驱动名 / 版本 / 版本描述 / 上传时间 / 上传人 / 文件信息 / SHA-256
    ② 能力声明: 告警码 + 参数 (XML 解析出的设备能力字典)
-->
<template>
  <Teleport to="body">
    <Transition name="drawer-fade">
      <div class="drawer-mask" v-if="visible" @click.self="close"></div>
    </Transition>
    <Transition name="drawer-slide">
      <aside class="drawer-panel" v-if="visible" role="dialog">
        <header class="drawer-header">
          <div>
            <h3 class="drawer-title">
              {{ data?.name || '驱动详情' }}
              <span class="num muted" v-if="data">v{{ fmtVer(data.version) }}</span>
            </h3>
            <div class="sub" v-if="data?.type_name">{{ data.type_name }}</div>
          </div>
          <button class="btn-icon" @click="close"><X :size="18" /></button>
        </header>

        <div class="drawer-body" v-if="data">
          <!-- 区块 ① 基本信息 -->
          <section class="sec">
            <h4 class="sec-title">① 基本信息</h4>
            <div class="kv-grid">
              <div class="kv"><span class="k">驱动类型</span><span class="v">{{ data.type_name || '—' }} <code v-if="data.type_slug" class="mono dim">({{ data.type_slug }})</code></span></div>
              <div class="kv"><span class="k">驱动名称</span><span class="v">{{ data.name || '—' }}</span></div>
              <div class="kv"><span class="k">版本号</span><span class="v num">v{{ fmtVer(data.version) }}</span></div>
              <div class="kv"><span class="k">Spring 端口</span><span class="v num">{{ data.spring_port || '—' }}</span></div>
              <div class="kv full"><span class="k">版本描述</span><span class="v">{{ data.description || '—' }}</span></div>
              <div class="kv"><span class="k">App 名</span><span class="v mono">{{ data.application_name || '—' }}</span></div>
              <div class="kv"><span class="k">文件大小</span><span class="v num">{{ fmtBytes(data.file_size) }}</span></div>
              <div class="kv full"><span class="k">设备型号</span>
                <span class="v">
                  <template v-if="data.device_models?.length">
                    <span v-for="m in data.device_models" :key="m" class="pill">{{ m }}</span>
                  </template>
                  <span v-else class="muted">—</span>
                </span>
              </div>
              <div class="kv"><span class="k">上传时间</span><span class="v num dim">{{ fmtTime(data.uploaded_at) }}</span></div>
              <div class="kv"><span class="k">上传人</span><span class="v">{{ data.uploaded_by_name || '—' }}</span></div>
              <div class="kv full"><span class="k">SHA-256</span><span class="v mono sha">{{ data.sha256 }}</span></div>
            </div>
            <!-- G-021: 抽屉删除下载按钮 (主表行的"下载"操作已足够, 避免重复 UX) -->
          </section>

          <!-- 区块 ② 能力声明 -->
          <section class="sec">
            <h4 class="sec-title">② 能力声明 (驱动 XML 解析)</h4>

            <div class="cap-block">
              <div class="cap-header">
                <strong>告警码</strong>
                <span class="count">{{ data.alarms?.length || 0 }}</span>
              </div>
              <div v-if="data.alarms?.length" class="sub-table">
                <div class="sub-row sub-head"><span>code</span><span>name</span></div>
                <div v-for="a in data.alarms" :key="a.code" class="sub-row">
                  <span class="mono">{{ a.code }}</span>
                  <span>{{ a.name }}</span>
                </div>
              </div>
              <div v-else class="hint-sm">无告警码定义</div>
            </div>

            <div class="cap-block">
              <div class="cap-header">
                <strong>参数</strong>
                <span class="count">{{ data.params?.length || 0 }}</span>
              </div>
              <div v-if="data.params?.length" class="sub-table">
                <div class="sub-row sub-head sub-row-5">
                  <span>code</span><span>name</span><span>type</span><span>r/w</span><span>unit</span>
                </div>
                <div v-for="p in data.params" :key="p.param_code" class="sub-row sub-row-5">
                  <span class="mono">{{ p.param_code }}</span>
                  <span>{{ p.param_name || '—' }}</span>
                  <span>{{ p.val_type || '—' }}</span>
                  <span>{{ p.power_rw || '—' }}</span>
                  <span>{{ p.unit || '—' }}</span>
                </div>
              </div>
              <div v-else class="hint-sm">无参数定义</div>
            </div>
          </section>

          <!-- 区块 ③ 当前生效范围 (G-021 阶段 3) -->
          <section class="sec">
            <h4 class="sec-title">
              📍 当前生效范围
              <span class="count">{{ data.usage_targets?.length || 0 }} 个网关</span>
            </h4>
            <div v-if="data.usage_targets?.length" class="sub-table">
              <div class="sub-row sub-head usage-row">
                <span>网关</span>
                <span>实际运行</span>
                <span>状态</span>
                <span>激活时间</span>
              </div>
              <div v-for="t in data.usage_targets" :key="t.edge_sa_id" class="sub-row usage-row">
                <span>
                  {{ t.edge_name || '—' }}
                  <span v-if="t.edge_enabled === false" class="muted small">(已禁用)</span>
                </span>
                <span class="mono">{{ t.applied_version ? 'v' + fmtVer(t.applied_version) : '—' }}</span>
                <span :class="'st st-' + statusClass(t.status)">
                  {{ t.status }}
                  <span v-if="t.last_error" class="err-icon" :title="t.last_error">⚠️</span>
                </span>
                <span class="num dim">{{ fmtTime(t.activated_at) }}</span>
              </div>
            </div>
            <div v-else class="hint-sm">此版本当前未在任何网关激活</div>
          </section>
        </div>

        <div v-else class="drawer-body muted" style="text-align:center; padding:60px">
          加载中…
        </div>
      </aside>
    </Transition>
  </Teleport>
</template>

<script setup>
import { X } from 'lucide-vue-next'

defineProps({
  visible: Boolean,
  data: { type: Object, default: null },
})
const emit = defineEmits(['update:visible', 'download'])

function close() {
  emit('update:visible', false)
}

function fmtVer(v) {
  if (!v) return '—'
  return String(v).replace(/^[vV]/, '')
}
function fmtTime(iso) {
  if (!iso) return '—'
  const hasTz = /[zZ]|[+-]\d{2}:?\d{2}$/.test(iso)
  const d = new Date(hasTz ? iso : iso + 'Z')
  return d.toLocaleString('zh-CN', { hour12: false })
}
function fmtBytes(n) {
  if (!n) return '—'
  if (n < 1024) return `${n} B`
  if (n < 1024 * 1024) return `${(n / 1024).toFixed(1)} KB`
  return `${(n / 1024 / 1024).toFixed(2)} MB`
}

// G-021 阶段 3: target.status 颜色分类
function statusClass(s) {
  if (['running', 'active', 'installed'].includes(s)) return 'ok'
  if (['failed', 'rolled_back', 'port_conflict'].includes(s)) return 'err'
  if (['stopped', 'staged'].includes(s)) return 'muted'
  return 'pending'  // pending / installing / starting / downloading
}
</script>

<style scoped>
.drawer-mask {
  position: fixed; inset: 0; background: rgba(0,0,0,0.3);
  backdrop-filter: blur(3px); z-index: 500;
}
.drawer-panel {
  position: fixed; top: 0; right: 0; bottom: 0;
  width: 560px; max-width: 100vw;
  background: var(--white); box-shadow: -2px 0 20px rgba(0,0,0,0.15);
  display: flex; flex-direction: column; z-index: 501;
}
.drawer-header {
  padding: 16px 20px; border-bottom: 1px solid var(--border-light);
  display: flex; justify-content: space-between; align-items: flex-start;
  gap: 12px; flex-shrink: 0;
}
.drawer-title { font-size: 16px; font-weight: 600; margin: 0; }
.drawer-header .sub { font-size: 12px; color: var(--text-3); margin-top: 2px; }
.btn-icon {
  width: 32px; height: 32px; border: none; border-radius: var(--radius-sm);
  background: transparent; color: var(--text-3); cursor: pointer;
  display: flex; align-items: center; justify-content: center; flex-shrink: 0;
}
.btn-icon:hover { background: var(--surface); color: var(--text); }

.drawer-body {
  flex: 1; overflow-y: auto; padding: 18px 20px;
  display: flex; flex-direction: column; gap: 20px;
}

.sec { display: flex; flex-direction: column; gap: 10px; }
.sec-title {
  font-size: 13px; font-weight: 600; color: var(--text-2);
  padding-bottom: 6px; border-bottom: 1px dashed var(--border-light);
  margin: 0;
}

.kv-grid {
  display: grid; grid-template-columns: 1fr 1fr; gap: 10px 16px;
  padding: 10px 12px; background: var(--surface);
  border-radius: var(--radius-sm);
}
.kv { display: flex; flex-direction: column; gap: 2px; font-size: 13px; min-width: 0; }
.kv.full { grid-column: 1 / -1; }
.kv .k { font-size: 11px; color: var(--text-3); }
.kv .v { color: var(--text); word-break: break-word; }
.kv .v.sha { font-size: 11px; line-height: 1.4; }

.actions { display: flex; gap: 8px; justify-content: flex-end; }

.cap-block { display: flex; flex-direction: column; gap: 6px; }
.cap-header {
  display: flex; align-items: center; gap: 8px; font-size: 13px;
  color: var(--text-2);
}
.cap-header strong { font-weight: 600; color: var(--text); }
.cap-header .count {
  display: inline-block; padding: 1px 8px;
  background: var(--surface); border-radius: 10px;
  font-size: 11px; color: var(--text-3);
}

.sub-table {
  border: 1px solid var(--border-light); border-radius: var(--radius-sm);
  overflow: hidden; font-size: 12px;
}
.sub-row {
  display: grid; grid-template-columns: 1.4fr 2fr;
  padding: 7px 10px; border-bottom: 1px solid var(--border-light); gap: 10px;
}
.sub-row.sub-row-5 { grid-template-columns: 1.4fr 1.6fr 0.7fr 0.6fr 0.6fr; }
.sub-row.usage-row { grid-template-columns: 1.4fr 1fr 1fr 1.2fr; }
.sub-row:last-child { border-bottom: none; }
.sub-row.sub-head { background: var(--surface); font-weight: 600; color: var(--text-3); font-size: 11px; }
.sub-row span { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }

/* G-021 阶段 3: 生效范围 status 颜色 */
.st { font-size: 11px; padding: 1px 5px; border-radius: 3px; }
.st-ok { color: #16a34a; background: rgba(34,197,94,0.08); }
.st-err { color: #dc2626; background: rgba(239,68,68,0.08); }
.st-muted { color: var(--text-3); background: var(--surface); }
.st-pending { color: #d97706; background: rgba(245,158,11,0.08); }
.err-icon { margin-left: 3px; cursor: help; }
.small { font-size: 11px; }

.pill {
  display: inline-block; padding: 1px 8px; margin-right: 4px;
  background: var(--accent-bg); color: var(--accent);
  border-radius: 10px; font-size: 12px;
}
.mono { font-family: var(--font-num); font-size: 12px; color: var(--text-2); }
.mono.dim { color: var(--text-3); font-size: 11px; }
.num { font-family: var(--font-num); }
.muted, .dim { color: var(--text-3); }
.hint-sm { font-size: 12px; color: var(--text-3); padding: 8px 0; }

.drawer-fade-enter-active,.drawer-fade-leave-active { transition: opacity .18s ease; }
.drawer-fade-enter-from,.drawer-fade-leave-to { opacity: 0; }
.drawer-slide-enter-active,.drawer-slide-leave-active { transition: transform .22s cubic-bezier(.22,.61,.36,1); }
.drawer-slide-enter-from,.drawer-slide-leave-to { transform: translateX(100%); }
</style>
