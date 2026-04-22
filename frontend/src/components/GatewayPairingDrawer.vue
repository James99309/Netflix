<!--
  GatewayPairingDrawer — 新增网关(配对码方式)
  两步:
    ① 配置: name + project + 有效期
    ② 展示配对码: 大号字体 + 一键复制 + 使用说明 + 倒计时
-->
<template>
  <Teleport to="body">
    <Transition name="drawer-fade">
      <div class="drawer-mask" v-if="visible" @click.self="close"></div>
    </Transition>
    <Transition name="drawer-slide">
      <aside class="drawer-panel" v-if="visible" role="dialog">
        <header class="drawer-header">
          <h3 class="drawer-title">新增网关(配对码)</h3>
          <button class="btn-icon" @click="close"><X :size="18" /></button>
        </header>

        <div class="drawer-body">
          <!-- 步骤 1: 配置 -->
          <template v-if="!result">
            <p class="tip">
              配对码是短时有效的凭证(默认 15 分钟)。
              生成后你把短码告诉现场操作员,他们在 install 脚本里输入即可完成网关接入,
              不用再手动复制 API Key。
            </p>
            <div class="form-row">
              <label>网关名称 <span class="required">*</span></label>
              <input v-model="form.name" class="ctrl" style="width:100%"
                     placeholder="如 总部楼 A 区网关" />
              <p class="hint-sm">用于后台识别;配对成功后将成为 ServiceAccount.name</p>
            </div>
            <div class="form-row">
              <label>所属项目</label>
              <select v-model="form.project_id" class="ctrl" style="width:100%">
                <option :value="null">未指定</option>
                <option v-for="p in projects" :key="p.id" :value="p.id">{{ p.name }}</option>
              </select>
            </div>
            <div class="form-row">
              <label>有效期(分钟)</label>
              <input v-model.number="form.ttl_min" type="number" min="1" max="1440"
                     class="ctrl" style="width:120px" />
              <p class="hint-sm">默认 15 分钟,最长 24 小时。过期后配对码作废。</p>
            </div>
            <div class="form-row">
              <label>备注</label>
              <input v-model="form.description" class="ctrl" style="width:100%"
                     placeholder="可选,便于区分 (如 机房位置 / 联系人)" />
            </div>
            <div v-if="err" class="form-error">{{ err }}</div>
          </template>

          <!-- 步骤 2: 展示 -->
          <template v-else>
            <div class="code-box">
              <div class="code-label">配对码</div>
              <div class="code-value">{{ result.code }}</div>
              <div class="code-actions">
                <button class="ctrl ctrl-primary" @click="copyCode">
                  <Copy :size="14" /> {{ copied ? '已复制' : '复制' }}
                </button>
              </div>
              <div class="code-meta">
                <span>剩余 <strong class="num">{{ countdown }}</strong></span>
                <span class="sep">·</span>
                <span>网关名: <strong>{{ result.name }}</strong></span>
                <span v-if="result.project_id" class="sep">·</span>
                <span v-if="result.project_id">项目: <strong>{{ projectName(result.project_id) || '—' }}</strong></span>
              </div>
            </div>

            <div class="instructions">
              <h4>操作员使用方式</h4>
              <ol>
                <li>在网关机上执行 <code>./install.sh</code>(或 PowerShell 下 <code>.\install.ps1</code>)</li>
                <li>当提示"配对码?"时,输入上面这 8 位短码</li>
                <li>脚本自动向平台换取 API Key 并写入 <code>.env</code></li>
                <li>完成后网关自动启动并注册到本项目下</li>
              </ol>
              <p class="hint-sm">⚠ 配对码只能被兑换一次;一次性凭证更安全。过期或已用后请回到此页重新生成。</p>
            </div>

            <p class="hint-sm" style="padding-top:8px; border-top: 1px dashed var(--border-light)">
              ℹ 若需作废此网关,请在列表页对这行点"删除"——会同时作废配对码并移除 pending 记录。
            </p>
          </template>
        </div>

        <footer class="drawer-footer">
          <template v-if="!result">
            <button class="ctrl ctrl-ghost" @click="close" :disabled="submitting">取消</button>
            <button class="ctrl ctrl-primary" @click="submit"
                    :disabled="submitting || !form.name.trim()">
              {{ submitting ? '生成中…' : '生成配对码' }}
            </button>
          </template>
          <template v-else>
            <button class="ctrl ctrl-primary" @click="close">完成</button>
          </template>
        </footer>
      </aside>
    </Transition>
  </Teleport>
</template>

<script setup>
import { ref, reactive, computed, watch, onUnmounted } from 'vue'
import { X, Copy } from 'lucide-vue-next'
import { api } from '../api'

const props = defineProps({
  visible: Boolean,
  projects: { type: Array, default: () => [] },
  presetSystemId: { type: Number, default: null },  // 阶段 3: 从"系统与网关"页进入时预填 system_id
})
const emit = defineEmits(['update:visible', 'created'])

const form = reactive({ name: '', project_id: null, ttl_min: 15, description: '' })
const result = ref(null)
const submitting = ref(false)
const err = ref('')
const copied = ref(false)

const now = ref(Date.now())
let tick = null

function startTick() {
  stopTick()
  tick = setInterval(() => { now.value = Date.now() }, 1000)
}
function stopTick() { if (tick) { clearInterval(tick); tick = null } }
onUnmounted(stopTick)

// 后端返回的时间是 naive UTC, 必须补 Z 再 new Date
function parseTimeUtc(s) {
  if (!s) return null
  const hasTz = /[zZ]|[+-]\d{2}:?\d{2}$/.test(s)
  return new Date(hasTz ? s : s + 'Z')
}

const countdown = computed(() => {
  if (!result.value?.expires_at) return '—'
  const exp = parseTimeUtc(result.value.expires_at)?.getTime() || 0
  const left = Math.max(0, Math.floor((exp - now.value) / 1000))
  const m = Math.floor(left / 60), s = left % 60
  return `${m}:${String(s).padStart(2, '0')}`
})

function reset() {
  form.name = ''; form.project_id = null; form.ttl_min = 15; form.description = ''
  result.value = null; err.value = ''; copied.value = false
  stopTick()
}

watch(() => props.visible, (v) => {
  if (v) reset()
  else stopTick()
})

function close() {
  if (submitting.value) return
  emit('update:visible', false)
}

function projectName(id) {
  const p = props.projects.find(x => x.id === id)
  return p ? p.name : null
}

async function submit() {
  err.value = ''
  submitting.value = true
  try {
    const body = {
      name: form.name.trim(),
      project_id: form.project_id,
      system_id: props.presetSystemId,   // 阶段 3
      description: form.description.trim() || null,
      expires_in_seconds: Math.max(60, Math.min(86400, Number(form.ttl_min) * 60 || 900)),
    }
    result.value = await api.post('/api/admin/pairing-codes', body)
    startTick()
    emit('created')
  } catch (e) {
    err.value = e.message || '生成失败'
  } finally {
    submitting.value = false
  }
}

async function copyCode() {
  try {
    await navigator.clipboard.writeText(result.value.code)
    copied.value = true
    setTimeout(() => { copied.value = false }, 1500)
  } catch (e) {
    alert('复制失败,请手动复制: ' + result.value.code)
  }
}

</script>

<style scoped>
.drawer-mask {
  position: fixed; inset: 0; background: rgba(0,0,0,0.3);
  backdrop-filter: blur(3px); z-index: 500;
}
.drawer-panel {
  position: fixed; top: 0; right: 0; bottom: 0;
  width: 520px; max-width: 100vw;
  background: var(--white); box-shadow: -2px 0 20px rgba(0,0,0,0.15);
  display: flex; flex-direction: column; z-index: 501;
}
.drawer-header {
  padding: 16px 20px; border-bottom: 1px solid var(--border-light);
  display: flex; justify-content: space-between; align-items: center;
  flex-shrink: 0;
}
.drawer-title { font-size: 16px; font-weight: 600; }
.btn-icon {
  width: 32px; height: 32px; border: none; border-radius: var(--radius-sm);
  background: transparent; color: var(--text-3); cursor: pointer;
  display: flex; align-items: center; justify-content: center;
}
.btn-icon:hover { background: var(--surface); color: var(--text); }

.drawer-body {
  flex: 1; overflow-y: auto; padding: 18px 20px;
  display: flex; flex-direction: column; gap: 16px;
}

.tip {
  padding: 10px 12px; background: var(--accent-bg); color: var(--accent);
  font-size: 12px; border-radius: var(--radius-sm); line-height: 1.5; margin: 0;
}

.form-row { display: flex; flex-direction: column; gap: 6px; }
.form-row > label { font-size: 13px; font-weight: 500; color: var(--text-2); }
.ctrl { height: 36px; }
.required { color: var(--danger); }
.hint-sm { font-size: 12px; color: var(--text-3); margin: 0; }
.form-error {
  padding: 10px 12px; background: var(--danger-bg); color: var(--danger);
  font-size: 13px; border-radius: var(--radius-sm);
}

.code-box {
  padding: 20px; background: linear-gradient(135deg, #e0e7ff 0%, #f3e8ff 100%);
  border: 1px solid #c7d2fe; border-radius: var(--radius-md);
  text-align: center;
}
.code-label { font-size: 12px; color: #6366f1; margin-bottom: 8px; letter-spacing: 1px; }
.code-value {
  font-family: var(--font-num);
  font-size: 32px; font-weight: 700; letter-spacing: 4px;
  color: #312e81; margin-bottom: 16px; user-select: all;
}
.code-actions { margin-bottom: 10px; }
.code-meta { font-size: 12px; color: var(--text-2); }
.code-meta .sep { margin: 0 6px; color: var(--text-3); }
.code-meta strong { color: var(--text); }

.instructions {
  padding: 14px 16px; background: var(--surface);
  border: 1px solid var(--border-light); border-radius: var(--radius-sm);
}
.instructions h4 { font-size: 13px; font-weight: 600; margin: 0 0 8px; color: var(--text-2); }
.instructions ol { margin: 0 0 8px 20px; padding: 0; font-size: 13px; line-height: 1.7; }
.instructions code {
  padding: 1px 5px; background: var(--white); border: 1px solid var(--border-light);
  border-radius: 3px; font-family: var(--font-num); font-size: 12px;
}

.danger-zone {
  padding-top: 10px; border-top: 1px dashed var(--border-light);
  display: flex; align-items: center; gap: 10px; font-size: 12px;
}
.muted { color: var(--text-3); }
.num { font-family: var(--font-num); }

.drawer-footer {
  padding: 12px 20px; border-top: 1px solid var(--border-light);
  display: flex; justify-content: flex-end; gap: 8px; flex-shrink: 0;
}

.drawer-fade-enter-active,.drawer-fade-leave-active { transition: opacity .18s ease; }
.drawer-fade-enter-from,.drawer-fade-leave-to { opacity: 0; }
.drawer-slide-enter-active,.drawer-slide-leave-active { transition: transform .22s cubic-bezier(.22,.61,.36,1); }
.drawer-slide-enter-from,.drawer-slide-leave-to { transform: translateX(100%); }
</style>
