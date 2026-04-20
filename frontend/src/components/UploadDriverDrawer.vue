<!--
  UploadDriverDrawer — 驱动上传抽屉
  流程: 选 ZIP → 自动预览解析 → 用户补类型/名称/描述 → 提交
  版本号以 ZIP 内 device-xml.xml 的 driVersion 为准,只读展示。
-->
<template>
  <Teleport to="body">
    <Transition name="drawer-fade">
      <div class="drawer-mask" v-if="visible" @click.self="close"></div>
    </Transition>
    <Transition name="drawer-slide">
      <aside class="drawer-panel" v-if="visible" role="dialog">
        <header class="drawer-header">
          <h3 class="drawer-title">上传驱动</h3>
          <button class="btn-icon" @click="close"><X :size="18" /></button>
        </header>

        <div class="drawer-body">
          <!-- 第一步: 文件 -->
          <section class="sec">
            <h4 class="sec-title">① 驱动文件</h4>
            <div class="file-picker" :class="{ has: !!form.fileName }">
              <label class="file-btn">
                <Upload :size="14" />
                <span>{{ form.fileName || '选择 .zip / .driver' }}</span>
                <input ref="fileInput" type="file" accept=".zip,.driver"
                       @change="onFile" style="display:none" />
              </label>
              <button v-if="form.file" class="action-link" @click="clearFile">重新选择</button>
            </div>
            <div v-if="parsing" class="hint-sm">正在解析 ZIP…</div>
            <div v-if="parseErr" class="form-error">{{ parseErr }}</div>
          </section>

          <!-- 第二步: 解析结果 -->
          <section class="sec" v-if="preview">
            <h4 class="sec-title">② 解析结果</h4>

            <!-- SHA-256 完全相同 → 即将被后端硬拒 -->
            <div v-if="preview.duplicate_sha256 && preview.duplicate_sha256.state === 'active'"
                 class="warn-banner warn-banner-err">
              ✗ 驱动仓库已存在 SHA-256 完全相同的活动版本:
              <strong>{{ preview.duplicate_sha256.driver_name }}</strong>
              <span class="num"> v{{ fmtVer(preview.duplicate_sha256.version) }}</span>。
              服务器将拒绝该上传。
            </div>
            <div v-else-if="preview.duplicate_sha256 && preview.duplicate_sha256.state === 'deleted'"
                 class="warn-banner warn-banner-info">
              ℹ 此内容曾以
              <strong>{{ preview.duplicate_sha256.driver_name }}</strong>
              <span class="num"> v{{ fmtVer(preview.duplicate_sha256.version) }}</span>
              上传过,已于 {{ fmtDate(preview.duplicate_sha256.deleted_at) }} 删除。
            </div>

            <!-- uniqueKey 身份匹配 → 自动归入已有驱动 -->
            <div v-if="preview.identity_match"
                 class="warn-banner"
                 :class="{ 'warn-banner-err': preview.identity_match.version_conflict,
                           'warn-banner-ok': !preview.identity_match.version_conflict }">
              <template v-if="preview.identity_match.version_conflict">
                ✗ 驱动身份 (uniqueKey={{ preview.unique_key }}) 已存在,
                且版本号 <span class="num">v{{ fmtVer(preview.identity_match.new_version) }}</span>
                与现有版本冲突。请在 XML 中 bump <code>driVersion</code> 后重新打包上传。
              </template>
              <template v-else>
                ✓ 识别为已有驱动 <strong>{{ preview.identity_match.driver_name }}</strong>
                (类型: {{ preview.identity_match.type_name }}) 的新版本
                <span class="num">v{{ fmtVer(preview.identity_match.new_version) }}</span>。
                <br>现有版本: {{ (preview.identity_match.existing_versions || []).map(x => 'v' + fmtVer(x)).join(', ') || '无' }}。
                提交后将自动加入该驱动的版本历史。
              </template>
            </div>
            <div class="meta-grid">
              <div class="kv">
                <span class="k">版本号</span>
                <strong class="v num">v{{ fmtVer(preview.version) }}</strong>
              </div>
              <div class="kv">
                <span class="k">App 名</span>
                <span class="v mono">{{ preview.application_name || '—' }}</span>
              </div>
              <div class="kv">
                <span class="k">Spring 端口</span>
                <span class="v num">{{ preview.spring_port || '—' }}</span>
              </div>
              <div class="kv">
                <span class="k">文件大小</span>
                <span class="v num">{{ fmtBytes(preview.file_size) }}</span>
              </div>
              <div class="kv">
                <span class="k">设备型号</span>
                <span class="v">
                  <template v-if="preview.device_models?.length">
                    <span v-for="m in preview.device_models" :key="m" class="pill">{{ m }}</span>
                  </template>
                  <span v-else class="muted">—</span>
                </span>
              </div>
              <div class="kv">
                <span class="k">告警码 / 参数</span>
                <span class="v num">{{ preview.alarm_count }} / {{ preview.param_count }}</span>
              </div>
              <div class="kv full">
                <span class="k">SHA-256</span>
                <span class="v mono sha">{{ preview.sha256 }}</span>
              </div>
            </div>
          </section>

          <!-- 第三步: 归属 -->
          <section class="sec" v-if="preview">
            <h4 class="sec-title">③ 归属信息</h4>

            <!-- 身份匹配路径: 类型/驱动名锁定显示 -->
            <template v-if="preview.identity_match && !preview.identity_match.version_conflict">
              <div class="form-row">
                <label>驱动类型</label>
                <div class="readonly-field">{{ preview.identity_match.type_name }}</div>
              </div>
              <div class="form-row">
                <label>驱动名称</label>
                <div class="readonly-field">{{ preview.identity_match.driver_name }}</div>
                <p class="hint-sm">已按 uniqueKey 识别归属,无需手动选择。</p>
              </div>
            </template>

            <!-- 无身份匹配路径: 让用户选 -->
            <template v-else>
              <div class="form-row">
                <label>驱动类型 <span class="required">*</span></label>
                <select v-model="form.type_id" class="ctrl" style="width:100%">
                  <option :value="''">请选择</option>
                  <option v-for="t in types" :key="t.id" :value="t.id">
                    {{ t.name }} <span v-if="t.slug">({{ t.slug }})</span>
                  </option>
                </select>
                <p class="hint-sm">
                  还没合适的类型?
                  <a href="#" @click.prevent="$emit('open-types')">去类型管理新建 →</a>
                </p>
              </div>
              <div class="form-row">
                <label>驱动名称 <span class="required">*</span></label>
                <input v-model="form.driver_name" class="ctrl" style="width:100%"
                       placeholder="如 海康 DS-TCG 系列" />
                <p class="hint-sm">产品显示名。同类型下唯一,不同版本共享同一驱动名。</p>
              </div>
            </template>

            <div class="form-row">
              <label>版本描述</label>
              <input v-model="form.description" class="ctrl" style="width:100%"
                     placeholder="简述本版本的变更/用途 (可选)" />
            </div>
          </section>

          <div v-if="submitErr" class="form-error">{{ submitErr }}</div>
        </div>

        <footer class="drawer-footer">
          <button class="ctrl ctrl-ghost" @click="close" :disabled="submitting">取消</button>
          <button class="ctrl ctrl-primary" @click="submit"
                  :disabled="!canSubmit || submitting">
            {{ submitting ? '上传中…' : '确认上传' }}
          </button>
        </footer>
      </aside>
    </Transition>
  </Teleport>
</template>

<script setup>
import { ref, reactive, computed, watch } from 'vue'
import { Upload, X } from 'lucide-vue-next'
import { api } from '../api'

const props = defineProps({
  visible: Boolean,
  types: { type: Array, default: () => [] },
})
const emit = defineEmits(['update:visible', 'uploaded', 'open-types'])

const fileInput = ref(null)
const parsing = ref(false)
const parseErr = ref('')
const preview = ref(null)
const submitting = ref(false)
const submitErr = ref('')

const form = reactive({
  file: null, fileName: '',
  type_id: '', driver_name: '', description: '',
})

const canSubmit = computed(() => {
  if (!preview.value || !form.file) return false
  // 硬阻止: SHA 级重复 或 身份匹配但版本号冲突
  if (preview.value.duplicate_sha256?.state === 'active') return false
  if (preview.value.identity_match?.version_conflict) return false
  // 身份匹配通过: 不需要填类型/驱动名
  if (preview.value.identity_match && !preview.value.identity_match.version_conflict) return true
  // 新建驱动路径: 需要用户填类型+驱动名
  return !!form.type_id && !!form.driver_name.trim()
})

function reset() {
  form.file = null; form.fileName = ''
  form.type_id = ''; form.driver_name = ''; form.description = ''
  preview.value = null
  parseErr.value = ''
  submitErr.value = ''
  if (fileInput.value) fileInput.value.value = ''
}

// 不再在 watch(visible) 里做 reset。reset 只由以下路径触发:
//   1. 父组件打开全新上传时显式调用 defineExpose 的 reset()
//   2. 成功上传后
//   3. 用户点"取消/X/点击遮罩"主动关闭
defineExpose({ reset })

function close() {
  if (submitting.value) return
  reset()  // 用户主动关闭 → 清空状态
  emit('update:visible', false)
}

async function onFile(e) {
  const f = e.target.files?.[0]
  if (!f) return
  form.file = f
  form.fileName = f.name
  preview.value = null
  parseErr.value = ''
  parsing.value = true
  try {
    const fd = new FormData()
    fd.append('file', f)
    preview.value = await api.upload('/api/drivers/preview', fd)
  } catch (e) {
    parseErr.value = e.message || '解析失败'
  } finally {
    parsing.value = false
  }
}

function clearFile() {
  form.file = null; form.fileName = ''
  preview.value = null
  parseErr.value = ''
  if (fileInput.value) fileInput.value.value = ''
}

async function submit() {
  if (!canSubmit.value) return
  submitErr.value = ''
  submitting.value = true
  try {
    const fd = new FormData()
    const matched = preview.value.identity_match && !preview.value.identity_match.version_conflict
    if (matched) {
      // 身份匹配:把 type_id 也带上 (服务器仍会校验一致性);driver_name 不传
      fd.append('type_id', preview.value.identity_match.type_id)
    } else {
      fd.append('type_id', form.type_id)
      fd.append('driver_name', form.driver_name.trim())
    }
    if (form.description) fd.append('description', form.description.trim())
    fd.append('file', form.file)
    await api.upload('/api/drivers', fd)
    reset()  // 成功后清空状态
    emit('uploaded')
    emit('update:visible', false)
  } catch (e) {
    submitErr.value = e.message || '上传失败'
  } finally {
    submitting.value = false
  }
}

function fmtBytes(n) {
  if (!n) return '—'
  if (n < 1024) return `${n} B`
  if (n < 1024 * 1024) return `${(n / 1024).toFixed(1)} KB`
  return `${(n / 1024 / 1024).toFixed(2)} MB`
}

// 去掉版本号的前导 v/V,避免模板统一加 v 前缀后出现 "vV1.0.0"
function fmtVer(v) {
  if (!v) return '—'
  return String(v).replace(/^[vV]/, '')
}

function fmtDate(iso) {
  if (!iso) return '—'
  return new Date(iso).toLocaleString('zh-CN', { hour12: false })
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
  display: flex; justify-content: space-between; align-items: center; flex-shrink: 0;
}
.drawer-title { font-size: 16px; font-weight: 600; }
.btn-icon {
  width: 32px; height: 32px; border: none; border-radius: var(--radius-sm);
  background: transparent; color: var(--text-3); cursor: pointer;
  display: flex; align-items: center; justify-content: center;
}
.btn-icon:hover { background: var(--surface); color: var(--text); }

.drawer-body {
  flex: 1; overflow-y: auto;
  padding: 20px;
  display: flex; flex-direction: column; gap: 24px;
}
.sec { display: flex; flex-direction: column; gap: 8px; }
.sec-title {
  font-size: 13px; font-weight: 600; color: var(--text-2);
  padding-bottom: 4px; border-bottom: 1px dashed var(--border-light);
}

.file-picker { display: flex; align-items: center; gap: 12px; }
.file-btn {
  display: inline-flex; align-items: center; gap: 8px;
  padding: 10px 14px; border: 1px dashed var(--border);
  border-radius: var(--radius-sm); cursor: pointer;
  font-size: 13px; color: var(--text-2);
  flex: 1;
}
.file-btn:hover { border-color: var(--accent); color: var(--accent); }
.file-picker.has .file-btn { border-style: solid; color: var(--text); border-color: var(--border); }

.meta-grid {
  display: grid; grid-template-columns: 1fr 1fr; gap: 10px 14px;
  padding: 12px 14px; background: var(--surface); border-radius: var(--radius-sm);
}
.kv { display: flex; flex-direction: column; gap: 2px; font-size: 13px; }
.kv.full { grid-column: 1 / -1; }
.kv .k { font-size: 11px; color: var(--text-3); }
.kv .v { color: var(--text); }
.kv .v.sha { font-size: 11px; word-break: break-all; line-height: 1.4; }

.form-row { display: flex; flex-direction: column; gap: 6px; }
.form-row > label { font-size: 13px; font-weight: 500; color: var(--text-2); }
.ctrl { height: 36px; }
.required { color: var(--danger); }
.hint-sm { font-size: 12px; color: var(--text-3); margin: 0; }
.hint-sm a { color: var(--accent); }
.form-error {
  padding: 10px 12px; background: var(--danger-bg); color: var(--danger);
  font-size: 13px; border-radius: var(--radius-sm);
}
.warn-banner {
  padding: 10px 12px; background: var(--warning-bg); color: var(--warning);
  font-size: 12px; border-radius: var(--radius-sm); margin-bottom: 8px;
  line-height: 1.5;
}
.warn-banner strong { color: var(--warning); }
.warn-banner.warn-banner-info {
  background: var(--accent-bg); color: var(--accent);
}
.warn-banner.warn-banner-info strong { color: var(--accent); }
.warn-banner.warn-banner-err {
  background: var(--danger-bg); color: var(--danger);
}
.warn-banner.warn-banner-err strong { color: var(--danger); }
.warn-banner.warn-banner-ok {
  background: var(--success-bg); color: var(--success);
}
.warn-banner.warn-banner-ok strong { color: var(--success); }

.readonly-field {
  padding: 8px 12px; background: var(--surface);
  border: 1px solid var(--border-light); border-radius: var(--radius-sm);
  font-size: 13px; color: var(--text); min-height: 36px;
  display: flex; align-items: center;
}

.drawer-footer {
  padding: 12px 20px; border-top: 1px solid var(--border-light);
  display: flex; justify-content: flex-end; gap: 8px; flex-shrink: 0;
}

.pill {
  display: inline-block; padding: 1px 8px; margin-right: 4px;
  background: var(--accent-bg); color: var(--accent);
  border-radius: 10px; font-size: 12px;
}
.mono { font-family: var(--font-num); font-size: 12px; color: var(--text-2); }
.num { font-family: var(--font-num); }
.muted { color: var(--text-3); }
.action-link {
  font-size: 13px; color: var(--accent); cursor: pointer;
  padding: 4px 8px; border-radius: 4px;
  background: none; border: none; font-family: var(--font-cn);
}
.action-link:hover { background: var(--accent-bg); }

.drawer-fade-enter-active,.drawer-fade-leave-active { transition: opacity .18s ease; }
.drawer-fade-enter-from,.drawer-fade-leave-to { opacity: 0; }
.drawer-slide-enter-active,.drawer-slide-leave-active { transition: transform .22s cubic-bezier(.22,.61,.36,1); }
.drawer-slide-enter-from,.drawer-slide-leave-to { transform: translateX(100%); }
</style>
