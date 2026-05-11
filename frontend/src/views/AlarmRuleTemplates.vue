<!--
  AlarmRuleTemplates.vue — 告警规则 V2: 模板按型号分层
  左: 模板列表 (内置 / 公共 / 系统独占)
  右: 选中模板后, Tab 切设备类型 (信道机 / 数字光纤直放站), 每个 Tab 下按型号折叠分组, 组内一张表展示告警参量
-->
<template>
  <div class="alarm-rule-templates">
    <div class="page-header">
      <div>
        <h1 class="page-title">告警规则</h1>
        <p class="page-desc">
          规则模板按设备类型 → 型号 → 告警参量 三级组织。系统可直接引用公共模板, 或克隆一份做独占定制。
        </p>
      </div>
    </div>

    <div class="layout">
      <!-- 左: 模板列表 -->
      <aside class="tpl-list">
        <div class="tpl-list-head">
          <strong>模板库</strong>
          <button class="btn-sm btn-primary" @click="openCreate" v-if="auth.isAdmin">
            <Plus :size="14" /> 新建
          </button>
        </div>
        <div class="tpl-filters">
          <select v-model="filterKind" class="form-input form-input-sm">
            <option value="">全部</option>
            <option value="builtin">内置</option>
            <option value="public">公共</option>
            <option value="owned">系统独占</option>
          </select>
          <input v-model="filterKw" class="form-input form-input-sm" placeholder="搜索名称/编号" />
        </div>
        <div class="tpl-list-body">
          <div v-if="loadingTpls" class="muted center pad">加载中…</div>
          <div v-else-if="!filteredTemplates.length" class="muted center pad">暂无模板</div>
          <div v-else v-for="t in filteredTemplates" :key="t.id"
               class="tpl-item" :class="{ active: selectedId === t.id }"
               @click="selectTemplate(t)">
            <div class="tpl-head">
              <span class="tpl-name">{{ t.name }}</span>
              <span v-if="t.is_system" class="tag tag-gray">内置</span>
              <span v-else-if="t.owner_system_id" class="tag tag-accent">独占</span>
              <span v-else class="tag tag-green">公共</span>
            </div>
            <div class="tpl-code">{{ t.code }}</div>
            <div v-if="t.owner_system_id" class="tpl-owner">
              绑定系统: {{ systemNameOf(t.owner_system_id) }}
            </div>
          </div>
        </div>
      </aside>

      <!-- 右: 模板详情 -->
      <section class="tpl-detail">
        <div v-if="!selected" class="empty-state">
          <Layers :size="48" />
          <p>从左侧选一个模板查看详情, 或点击"新建"创建空模板</p>
        </div>

        <template v-else>
          <div class="detail-header">
            <div>
              <h2 class="tpl-title">
                {{ selected.name }}
                <span v-if="selected.is_system" class="tag tag-gray">内置</span>
                <span v-else-if="selected.owner_system_id" class="tag tag-accent">
                  独占 · {{ systemNameOf(selected.owner_system_id) }}
                </span>
                <span v-else class="tag tag-green">公共</span>
              </h2>
              <div class="tpl-meta">
                <code class="code-chip">{{ selected.code }}</code>
                <span v-if="selected.source_template_id" class="muted">
                  克隆自: {{ sourceTemplateLabel }}
                </span>
              </div>
              <p v-if="selected.description" class="tpl-desc">{{ selected.description }}</p>
            </div>
            <div class="header-actions" v-if="auth.isAdmin">
              <button class="btn-secondary" @click="openEdit">
                <Pencil :size="14" /> 编辑信息
              </button>
              <button class="btn-secondary" @click="openCloneDialog">
                <Copy :size="14" /> 克隆
              </button>
              <button v-if="!selected.is_system" class="btn-danger" @click="askDelete">
                <Trash2 :size="14" /> 删除
              </button>
            </div>
          </div>

          <!-- Tab: 设备类型 -->
          <div class="tabs">
            <button v-for="dt in deviceTypes" :key="dt.device_type"
                    class="tab" :class="{ active: currentDeviceType === dt.device_type }"
                    @click="currentDeviceType = dt.device_type">
              {{ dt.device_type }}
              <span class="tab-count">{{ itemCountByDeviceType(dt.device_type) }}</span>
            </button>
          </div>

          <div class="dt-body">
            <div class="dt-toolbar">
              <strong>{{ currentDeviceType }}</strong>
              <div v-if="auth.isAdmin" class="dt-tool-actions">
                <NfSelect v-model="addModelId" :options="availableProductTypeOptions"
                          placeholder="选择型号添加…" compact />
                <button class="btn-sm btn-secondary" :disabled="!addModelId" @click="addModel">
                  <Plus :size="13" /> 加入此型号
                </button>
                <button class="btn-sm btn-secondary" :disabled="!addModelId" @click="addModelFromDriver">
                  <Download :size="13" /> 加入并从驱动带出告警码
                </button>
              </div>
            </div>

            <div v-if="modelsInCurrentDt.length === 0" class="empty-in-tab">
              <p class="muted">此设备类型下还未加入任何型号。从上方下拉选型号后点"加入"。</p>
            </div>

            <div v-else v-for="group in modelsInCurrentDt" :key="group.product_type_id" class="model-group">
              <div class="model-head">
                <div>
                  <span class="model-brand">{{ group.product.brand }}</span>
                  <span class="model-name">{{ group.product.model }}</span>
                  <span class="model-desc muted">{{ group.product.name }}</span>
                </div>
                <div class="model-actions" v-if="auth.isAdmin">
                  <button class="btn-sm btn-secondary" @click="bulkFromDriver(group)">
                    <Download :size="13" /> 从驱动带出
                  </button>
                  <button class="btn-sm btn-danger" @click="removeEntireModel(group)">
                    <Trash2 :size="13" /> 移除此型号
                  </button>
                </div>
              </div>

              <!-- 段 1: 事件告警 -->
              <div class="alarm-section">
                <div class="section-head">
                  <h4>事件告警 <span class="section-count">{{ group.eventItems.length }}</span></h4>
                  <button v-if="auth.isAdmin" class="btn-sm btn-secondary"
                          @click="openAddItemDialog(group, 'event')">
                    <Plus :size="13" /> 加事件告警
                  </button>
                </div>
                <table class="item-table">
                  <thead>
                    <tr>
                      <th>告警码</th>
                      <th>名称</th>
                      <th>类别</th>
                      <th>等级</th>
                      <th>通知角色</th>
                      <th>启用</th>
                      <th v-if="auth.isAdmin"></th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr v-for="it in group.eventItems" :key="it.id">
                      <td class="num">{{ it.alarm_code }}</td>
                      <td>{{ alarmCodeName(it.alarm_code) }}</td>
                      <td>
                        <span :class="['cat-chip', categoryClass(it.category)]">
                          {{ categoryLabel(it.category) }}
                        </span>
                      </td>
                      <td>
                        <select :value="it.level" :disabled="!auth.isAdmin"
                                @change="patchItem(it, { level: $event.target.value })"
                                class="inline-select">
                          <option v-for="lv in LEVELS" :key="lv" :value="lv">{{ levelLabel(lv) }}</option>
                        </select>
                      </td>
                      <td>
                        <code v-if="it.notify_roles && it.notify_roles.length" class="json-inline">
                          {{ Array.isArray(it.notify_roles) ? it.notify_roles.join(', ') : JSON.stringify(it.notify_roles) }}
                        </code>
                        <span v-else class="muted">—</span>
                      </td>
                      <td>
                        <label class="switch">
                          <input type="checkbox" :checked="it.enabled" :disabled="!auth.isAdmin"
                                 @change="patchItem(it, { enabled: $event.target.checked })" />
                          <span class="switch-slider"></span>
                        </label>
                      </td>
                      <td v-if="auth.isAdmin" class="actions-cell">
                        <button class="btn-icon" @click="openEditItem(it)" title="编辑">
                          <Pencil :size="13" />
                        </button>
                        <button class="btn-icon danger" @click="deleteItem(it)" title="删除">
                          <Trash2 :size="13" />
                        </button>
                      </td>
                    </tr>
                    <tr v-if="!group.eventItems.length">
                      <td :colspan="auth.isAdmin ? 7 : 6" class="empty-row">
                        此型号还未配置事件告警
                      </td>
                    </tr>
                  </tbody>
                </table>
              </div>

              <!-- 段 2: 参数告警 (B2 新增) -->
              <div class="alarm-section">
                <div class="section-head">
                  <h4>参数告警 <span class="section-count">{{ group.paramItems.length }}</span></h4>
                  <button v-if="auth.isAdmin" class="btn-sm btn-secondary"
                          @click="openAddItemDialog(group, 'parameter')">
                    <Plus :size="13" /> 加参数告警
                  </button>
                </div>
                <table class="item-table">
                  <thead>
                    <tr>
                      <th>参数</th>
                      <th>类别</th>
                      <th>等级</th>
                      <th>下限</th>
                      <th>上限</th>
                      <th>绑定事件</th>
                      <th>启用</th>
                      <th v-if="auth.isAdmin"></th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr v-for="it in group.paramItems" :key="it.id">
                      <td class="num">{{ it.alarm_code }}</td>
                      <td>
                        <span :class="['cat-chip', categoryClass(it.category)]">
                          {{ categoryLabel(it.category) }}
                        </span>
                      </td>
                      <td>
                        <select :value="it.level" :disabled="!auth.isAdmin"
                                @change="patchItem(it, { level: $event.target.value })"
                                class="inline-select">
                          <option v-for="lv in LEVELS" :key="lv" :value="lv">{{ levelLabel(lv) }}</option>
                        </select>
                      </td>
                      <td class="num">{{ thresholdMin(it.threshold) }}</td>
                      <td class="num">{{ thresholdMax(it.threshold) }}</td>
                      <td class="num">
                        <span v-if="it.bound_event_code">{{ it.bound_event_code }}</span>
                        <span v-else class="muted">—</span>
                      </td>
                      <td>
                        <label class="switch">
                          <input type="checkbox" :checked="it.enabled" :disabled="!auth.isAdmin"
                                 @change="patchItem(it, { enabled: $event.target.checked })" />
                          <span class="switch-slider"></span>
                        </label>
                      </td>
                      <td v-if="auth.isAdmin" class="actions-cell">
                        <button class="btn-icon" @click="openEditItem(it)" title="编辑">
                          <Pencil :size="13" />
                        </button>
                        <button class="btn-icon danger" @click="deleteItem(it)" title="删除">
                          <Trash2 :size="13" />
                        </button>
                      </td>
                    </tr>
                    <tr v-if="!group.paramItems.length">
                      <td :colspan="auth.isAdmin ? 8 : 7" class="empty-row">
                        此型号还未配置参数告警
                      </td>
                    </tr>
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        </template>
      </section>
    </div>

    <!-- 模板创建/编辑弹窗 -->
    <div class="dialog-mask" v-if="metaDialog.visible" @click.self="metaDialog.visible = false">
      <div class="dialog">
        <div class="dialog-header">
          <h3>{{ metaDialog.editing ? '编辑模板信息' : '新建空模板' }}</h3>
          <button class="btn-icon" @click="metaDialog.visible = false"><X :size="18" /></button>
        </div>
        <form class="dialog-body" @submit.prevent="saveMeta">
          <div class="form-row">
            <label>模板编号 <span class="required">*</span></label>
            <input v-model="metaDialog.code" class="form-input" placeholder="例: custom-hygiene" />
          </div>
          <div class="form-row">
            <label>名称 <span class="required">*</span></label>
            <input v-model="metaDialog.name" class="form-input" placeholder="例: 消防通用规则" />
          </div>
          <div class="form-row">
            <label>描述</label>
            <textarea v-model="metaDialog.description" class="form-input form-textarea" rows="3"></textarea>
          </div>
          <div v-if="metaDialog.error" class="form-error">{{ metaDialog.error }}</div>
          <div class="dialog-footer">
            <button type="button" class="btn-secondary" @click="metaDialog.visible = false">取消</button>
            <button type="submit" class="btn-primary" :disabled="metaDialog.saving">
              {{ metaDialog.saving ? '保存中…' : '保存' }}
            </button>
          </div>
        </form>
      </div>
    </div>

    <!-- 克隆弹窗 -->
    <div class="dialog-mask" v-if="cloneDialog.visible" @click.self="cloneDialog.visible = false">
      <div class="dialog">
        <div class="dialog-header">
          <h3>克隆模板</h3>
          <button class="btn-icon" @click="cloneDialog.visible = false"><X :size="18" /></button>
        </div>
        <form class="dialog-body" @submit.prevent="doClone">
          <p class="sub">源: <b>{{ selected?.name }}</b> <code>{{ selected?.code }}</code></p>
          <div class="form-row">
            <label>新模板名称</label>
            <input v-model="cloneDialog.name" class="form-input" />
          </div>
          <div class="form-row">
            <label>新模板编号</label>
            <input v-model="cloneDialog.code" class="form-input" />
            <div class="form-hint">留空由系统自动生成</div>
          </div>
          <div class="form-row">
            <label>克隆模式</label>
            <div class="radio-row">
              <label class="radio-opt">
                <input type="radio" v-model="cloneDialog.mode" value="public" />
                <span>公共模板 (所有系统可引用)</span>
              </label>
              <label class="radio-opt">
                <input type="radio" v-model="cloneDialog.mode" value="owned" />
                <span>绑给某系统独占</span>
              </label>
            </div>
          </div>
          <div class="form-row" v-if="cloneDialog.mode === 'owned'">
            <label>绑定到系统 <span class="required">*</span></label>
            <NfSelect v-model="cloneDialog.ownerSystemId" :options="systemOptions" placeholder="— 选择系统 —" />
            <div class="form-hint">克隆后会自动把该系统的告警模板切换到新模板</div>
          </div>
          <div v-if="cloneDialog.error" class="form-error">{{ cloneDialog.error }}</div>
          <div class="dialog-footer">
            <button type="button" class="btn-secondary" @click="cloneDialog.visible = false">取消</button>
            <button type="submit" class="btn-primary" :disabled="cloneDialog.saving">
              {{ cloneDialog.saving ? '克隆中…' : '克隆' }}
            </button>
          </div>
        </form>
      </div>
    </div>

    <!-- 加告警码弹窗 -->
    <div class="dialog-mask" v-if="itemDialog.visible" @click.self="itemDialog.visible = false">
      <div class="dialog">
        <div class="dialog-header">
          <h3>{{ dialogTitle }}</h3>
          <button class="btn-icon" @click="itemDialog.visible = false"><X :size="18" /></button>
        </div>
        <form class="dialog-body" @submit.prevent="saveItem">
          <p class="sub" v-if="itemDialog.product">
            型号: <b>{{ itemDialog.product.brand }} {{ itemDialog.product.model }}</b>
          </p>
          <!-- mode = event: 选告警码 -->
          <div class="form-row" v-if="itemDialog.trigger_type === 'event'">
            <label>告警码 <span class="required">*</span></label>
            <div class="code-select-row">
              <select v-model="itemDialog.alarm_code" class="form-input" :disabled="itemDialog.editing"
                      @change="onAlarmCodeChange">
                <option value="">— 选告警码 —</option>
                <option v-for="c in allAlarmCodes" :key="c.code" :value="c.code">
                  {{ c.code }} · {{ c.name }}
                </option>
              </select>
            </div>
          </div>
          <!-- mode = parameter: 选参数 + 阈值 + 绑定事件 -->
          <template v-else>
            <div class="form-row">
              <label>参数 <span class="required">*</span></label>
              <select v-model="itemDialog.alarm_code" class="form-input" :disabled="itemDialog.editing">
                <option value="">— 选参数 —</option>
                <option v-for="p in driverParamsForCurrent" :key="p.param_code" :value="p.param_code">
                  {{ p.param_code }}<span v-if="p.param_name"> · {{ p.param_name }}</span><span v-if="p.unit"> ({{ p.unit }})</span>
                </option>
              </select>
              <p class="hint muted" v-if="!driverParamsForCurrent.length">
                此型号未绑驱动版本, 无可选参数. 请先去产品类型库配驱动版本.
              </p>
            </div>
            <div class="form-grid-2">
              <div class="form-row">
                <label>下限 (alarm_min)</label>
                <input v-model.number="itemDialog.alarm_min" type="number" step="any"
                       class="form-input" placeholder="留空 = 不判下限" />
              </div>
              <div class="form-row">
                <label>上限 (alarm_max)</label>
                <input v-model.number="itemDialog.alarm_max" type="number" step="any"
                       class="form-input" placeholder="留空 = 不判上限" />
              </div>
            </div>
            <div class="form-row">
              <label>绑定设备事件告警 (可选, 去重用)</label>
              <select v-model="itemDialog.bound_event_code" class="form-input">
                <option value="">— 不绑定 (有可能双扣) —</option>
                <option v-for="ev in eventItemsForCurrent" :key="ev.alarm_code" :value="ev.alarm_code">
                  {{ ev.alarm_code }} · {{ alarmCodeName(ev.alarm_code) }}
                </option>
              </select>
              <p class="hint muted">绑了之后, 平台和设备触发同一告警时合并成一条, 避免重复扣分.</p>
            </div>
          </template>
          <div class="form-grid-2">
            <div class="form-row">
              <label>等级</label>
              <select v-model="itemDialog.level" class="form-input">
                <option v-for="lv in LEVELS" :key="lv" :value="lv">{{ levelLabel(lv) }}</option>
              </select>
            </div>
            <div class="form-row">
              <label>业务类别</label>
              <select v-model="itemDialog.category" class="form-input">
                <option v-for="c in CATEGORIES" :key="c" :value="c">{{ categoryLabel(c) }}</option>
              </select>
            </div>
          </div>
          <div class="form-row">
            <label>启用</label>
            <label class="switch">
              <input type="checkbox" v-model="itemDialog.enabled" />
              <span class="switch-slider"></span>
            </label>
          </div>
          <div class="form-row" v-if="itemDialog.trigger_type === 'event'">
            <label>阈值 (JSON, 可选)</label>
            <textarea v-model="itemDialog.thresholdText" class="form-input form-textarea form-code" rows="3"
                      placeholder='例: {"warn":30,"alarm":60}'></textarea>
          </div>
          <div class="form-row">
            <label>通知角色 (JSON 数组)</label>
            <textarea v-model="itemDialog.rolesText" class="form-input form-textarea form-code" rows="2"
                      placeholder='例: ["admin","engineer"]'></textarea>
          </div>
          <div v-if="itemDialog.error" class="form-error">{{ itemDialog.error }}</div>
          <div class="dialog-footer">
            <button type="button" class="btn-secondary" @click="itemDialog.visible = false">取消</button>
            <button type="submit" class="btn-primary" :disabled="itemDialog.saving">
              {{ itemDialog.saving ? '保存中…' : '保存' }}
            </button>
          </div>
        </form>
      </div>
    </div>

    <NfConfirm v-model:visible="deleteVisible" title="确认删除模板"
               :message="`删除模板「${selected?.name}」将同时删除它的所有明细, 确认?`"
               confirm-text="删除" @confirm="doDelete" />
    <NfConfirm v-model:visible="removeModelVisible" title="确认移除型号"
               :message="`从模板中移除「${pendingRemoveGroup?.product?.brand} ${pendingRemoveGroup?.product?.model}」及其全部告警码, 确认?`"
               confirm-text="移除" @confirm="doRemoveModel" />
    <NfToast v-model:visible="toast.visible" :message="toast.msg" :type="toast.type" />
  </div>
</template>

<script setup>
import { ref, computed, onMounted, watch, reactive } from 'vue'
import { Plus, Pencil, Trash2, X, Layers, Copy, Download } from 'lucide-vue-next'
import { api } from '../api'
import { useAuthStore } from '../stores/auth'
import NfSelect from '../components/NfSelect.vue'
import NfConfirm from '../components/NfConfirm.vue'
import NfToast from '../components/NfToast.vue'

const auth = useAuthStore()
const LEVELS = ['critical', 'high', 'medium', 'low']
function levelLabel(lv) {
  return { critical: '严重', high: '高', medium: '中', low: '低' }[lv] || lv
}
// 2+3 B1: 业务类别 4 选 1
const CATEGORIES = ['fault', 'performance', 'connectivity', 'environment']
function categoryLabel(c) {
  return { fault: '故障', performance: '性能', connectivity: '连通', environment: '环境' }[c] || c || '故障'
}
function categoryClass(c) {
  return 'cat-' + (c || 'fault')
}

const toast = reactive({ visible: false, msg: '', type: 'success' })
function showToast(msg, type = 'success') { toast.msg = msg; toast.type = type; toast.visible = true }

// ── 数据 ──
const templates = ref([])
const loadingTpls = ref(false)
const selectedId = ref(null)
const selectedDetail = ref(null)  // 含 items
const deviceTypes = ref([])       // [{device_type, categories, product_types: [...]}]
const allAlarmCodes = ref([])     // 全局 alarm_codes
const systems = ref([])           // 所有系统 (供克隆时选 owner 和展示名称)

// ── 过滤 ──
const filterKind = ref('')
const filterKw = ref('')
const filteredTemplates = computed(() => {
  const kw = filterKw.value.trim().toLowerCase()
  let list = templates.value
  if (filterKind.value === 'builtin') list = list.filter(t => t.is_system)
  if (filterKind.value === 'public') list = list.filter(t => !t.owner_system_id)
  if (filterKind.value === 'owned') list = list.filter(t => t.owner_system_id)
  if (kw) list = list.filter(t => (t.name + t.code).toLowerCase().includes(kw))
  return list
})

const systemMap = computed(() => {
  const m = {}; systems.value.forEach(s => { m[s.id] = s }); return m
})
function systemNameOf(id) { return systemMap.value[id]?.name || `系统 #${id}` }

const templateMap = computed(() => {
  const m = {}; templates.value.forEach(t => { m[t.id] = t }); return m
})
const sourceTemplateLabel = computed(() => {
  const t = selected.value && selected.value.source_template_id
    ? templateMap.value[selected.value.source_template_id] : null
  return t ? t.name : selected.value?.source_template_id
})

const selected = computed(() => templates.value.find(t => t.id === selectedId.value) || null)

// 当前 Tab 的 device_type
const currentDeviceType = ref('信道机')

// 根据当前选中的设备类型分组型号
const modelsInCurrentDt = computed(() => {
  if (!selectedDetail.value) return []
  const items = (selectedDetail.value.items || []).filter(i => i.device_type === currentDeviceType.value)
  const byPt = {}
  for (const it of items) {
    if (!byPt[it.product_type_id]) byPt[it.product_type_id] = []
    byPt[it.product_type_id].push(it)
  }
  // B2: 拆 eventItems / paramItems
  const splitItems = (arr) => ({
    eventItems: arr.filter(it => (it.trigger_type || 'event') === 'event'),
    paramItems: arr.filter(it => it.trigger_type === 'parameter'),
  })
  const dt = deviceTypes.value.find(d => d.device_type === currentDeviceType.value)
  const pts = dt ? dt.product_types : []
  const ptMap = {}; pts.forEach(p => { ptMap[p.id] = p })
  const groups = Object.keys(byPt).map(id => ({
    product_type_id: Number(id),
    product: ptMap[id] || { brand: '?', model: `型号#${id}`, name: '' },
    items: byPt[id].sort((a, b) => String(a.alarm_code).localeCompare(String(b.alarm_code))),
    ...splitItems(byPt[id].sort((a, b) => String(a.alarm_code).localeCompare(String(b.alarm_code)))),
  }))
  // 稳定排序: 按 product.brand + model
  groups.sort((a, b) => (a.product.brand + a.product.model).localeCompare(b.product.brand + b.product.model))
  return groups
})

function itemCountByDeviceType(dt) {
  if (!selectedDetail.value) return 0
  return (selectedDetail.value.items || []).filter(i => i.device_type === dt).length
}

// 当前 device_type 下可供"加入"的型号 (已加入的排除)
const addModelId = ref('')
const availableProductTypeOptions = computed(() => {
  const dt = deviceTypes.value.find(d => d.device_type === currentDeviceType.value)
  if (!dt) return []
  const existing = new Set(
    (selectedDetail.value?.items || [])
      .filter(i => i.device_type === currentDeviceType.value)
      .map(i => i.product_type_id),
  )
  return [
    { value: '', label: '— 选型号 —' },
    ...dt.product_types
      .filter(p => !existing.has(p.id))
      .map(p => ({
        value: String(p.id),
        label: `${p.brand} ${p.model} (${p.name})`,
      })),
  ]
})

function alarmCodeName(code) {
  const c = allAlarmCodes.value.find(x => x.code === code)
  return c ? c.name : ''
}

// B1.5: 选告警码时自动同步业务类别 (字典里有 category 就跟着走)
function onAlarmCodeChange() {
  const c = allAlarmCodes.value.find(x => x.code === itemDialog.alarm_code)
  if (c && c.category) {
    itemDialog.category = c.category
  }
  // 字典里没匹配/没 category → 保持用户当前选的 (不强行覆盖)
}

// 克隆弹窗里的系统选项
const systemOptions = computed(() => [
  { value: '', label: '— 选择系统 —' },
  ...systems.value.map(s => ({ value: String(s.id), label: `${s.name} (${s.code})` })),
])

// ── 加载 ──
async function fetchTemplates() {
  loadingTpls.value = true
  try {
    templates.value = await api.get('/api/alarm-rule-templates')
    if (!selectedId.value && templates.value.length) await selectTemplate(templates.value[0])
  } catch (e) { showToast(e.message, 'error') }
  finally { loadingTpls.value = false }
}

async function fetchSelectedDetail() {
  if (!selectedId.value) { selectedDetail.value = null; return }
  try {
    selectedDetail.value = await api.get(`/api/alarm-rule-templates/${selectedId.value}`)
  } catch (e) { showToast(e.message, 'error') }
}

async function fetchMeta() {
  try {
    const [dts, codes, syss] = await Promise.all([
      api.get('/api/alarm-rule-templates/meta/device-types'),
      api.get('/api/alarm-rule-templates/meta/alarm-codes'),
      api.get('/api/systems').catch(() => []),
    ])
    deviceTypes.value = dts
    allAlarmCodes.value = codes
    systems.value = syss
    if (dts.length && !dts.find(d => d.device_type === currentDeviceType.value)) {
      currentDeviceType.value = dts[0].device_type
    }
  } catch (e) { showToast(e.message, 'error') }
}

async function selectTemplate(t) {
  selectedId.value = t.id
}

watch(selectedId, fetchSelectedDetail)

// ── 新建/编辑 模板元数据 ──
const metaDialog = reactive({ visible: false, editing: false, code: '', name: '', description: '', error: '', saving: false })
function openCreate() {
  Object.assign(metaDialog, { visible: true, editing: false, code: '', name: '', description: '', error: '' })
}
function openEdit() {
  if (!selected.value) return
  Object.assign(metaDialog, {
    visible: true, editing: true,
    code: selected.value.code, name: selected.value.name,
    description: selected.value.description || '',
    error: '', saving: false,
  })
}
async function saveMeta() {
  metaDialog.error = ''; metaDialog.saving = true
  try {
    const body = { code: metaDialog.code.trim(), name: metaDialog.name.trim(), description: metaDialog.description }
    if (metaDialog.editing) {
      await api.patch(`/api/alarm-rule-templates/${selectedId.value}`, body)
      showToast('已更新', 'success')
    } else {
      const created = await api.post('/api/alarm-rule-templates', body)
      await fetchTemplates()
      selectedId.value = created.id
      showToast('模板已创建', 'success')
    }
    metaDialog.visible = false
    await fetchTemplates()
  } catch (e) { metaDialog.error = e.message }
  finally { metaDialog.saving = false }
}

// ── 删除模板 ──
const deleteVisible = ref(false)
function askDelete() { deleteVisible.value = true }
async function doDelete() {
  try {
    await api.delete(`/api/alarm-rule-templates/${selectedId.value}`)
    selectedId.value = null
    selectedDetail.value = null
    await fetchTemplates()
    showToast('已删除', 'success')
  } catch (e) { showToast(e.message, 'error') }
}

// ── 克隆 ──
const cloneDialog = reactive({ visible: false, mode: 'public', ownerSystemId: '', name: '', code: '', error: '', saving: false })
function openCloneDialog() {
  Object.assign(cloneDialog, {
    visible: true, mode: selected.value?.owner_system_id ? 'owned' : 'public',
    ownerSystemId: selected.value?.owner_system_id ? String(selected.value.owner_system_id) : '',
    name: `${selected.value?.name || ''} 副本`,
    code: '', error: '', saving: false,
  })
}
async function doClone() {
  cloneDialog.error = ''; cloneDialog.saving = true
  try {
    const body = { name: cloneDialog.name.trim() || undefined, code: cloneDialog.code.trim() || undefined }
    if (cloneDialog.mode === 'owned') {
      if (!cloneDialog.ownerSystemId) { cloneDialog.error = '请选择要绑定的系统'; cloneDialog.saving = false; return }
      body.owner_system_id = Number(cloneDialog.ownerSystemId)
      body.auto_bind = true
    }
    const newTpl = await api.post(`/api/alarm-rule-templates/${selectedId.value}/clone`, body)
    cloneDialog.visible = false
    await fetchTemplates()
    selectedId.value = newTpl.id
    showToast('克隆成功', 'success')
  } catch (e) { cloneDialog.error = e.message }
  finally { cloneDialog.saving = false }
}

// ── 型号加入/移除 ──
async function addModel() {
  if (!addModelId.value) return
  // 开弹窗让用户加告警码。直接加一个"占位 item"不合适 — 改为: 在 UI 里添加一个空分组, 让用户下一步点"加告警码"
  // 实现方式: 拿一个默认告警码塞进去? 不行; 用户没选 code 就没 item, 型号就没 "加入" 的概念
  // 简化: 让用户立刻开 "加告警码" 弹窗, 传 product_type_id 进去
  const dt = deviceTypes.value.find(d => d.device_type === currentDeviceType.value)
  const product = dt?.product_types.find(p => String(p.id) === String(addModelId.value))
  if (!product) return
  // 直接开弹窗, 选告警码后再真正创建 item
  itemDialog.product = product
  itemDialog.product_type_id = product.id
  itemDialog.device_type = currentDeviceType.value
  itemDialog.editing = null
  itemDialog.alarm_code = ''
  itemDialog.level = 'medium'
  itemDialog.enabled = true
  itemDialog.thresholdText = ''
  itemDialog.rolesText = ''
  itemDialog.error = ''
  itemDialog.visible = true
}

async function addModelFromDriver() {
  if (!addModelId.value) return
  const dt = deviceTypes.value.find(d => d.device_type === currentDeviceType.value)
  const product = dt?.product_types.find(p => String(p.id) === String(addModelId.value))
  if (!product) return
  try {
    const res = await api.post(
      `/api/alarm-rule-templates/${selectedId.value}/items/bulk-from-driver`,
      { device_type: currentDeviceType.value, product_type_id: product.id },
    )
    if (res.added > 0) {
      showToast(`从驱动 ${res.driver_version} 带出 ${res.added} 条告警码 (跳过已存在 ${res.skipped})`, 'success')
    } else if (res.reason) {
      showToast(res.reason + ', 可手动添加告警码', 'error')
    } else {
      showToast('没有新增告警码 (全都已存在)', 'success')
    }
    addModelId.value = ''
    await fetchSelectedDetail()
  } catch (e) { showToast(e.message, 'error') }
}

// 从某型号组里通过"从驱动带出"按钮批量补齐
async function bulkFromDriver(group) {
  try {
    const res = await api.post(
      `/api/alarm-rule-templates/${selectedId.value}/items/bulk-from-driver`,
      { device_type: currentDeviceType.value, product_type_id: group.product_type_id },
    )
    if (res.added > 0) {
      showToast(`从驱动 ${res.driver_version} 带出 ${res.added} 条 (跳过 ${res.skipped})`, 'success')
    } else if (res.reason) {
      showToast(res.reason, 'error')
    } else {
      showToast('没有新增告警码', 'success')
    }
    await fetchSelectedDetail()
  } catch (e) { showToast(e.message, 'error') }
}

const removeModelVisible = ref(false)
const pendingRemoveGroup = ref(null)
function removeEntireModel(group) {
  pendingRemoveGroup.value = group
  removeModelVisible.value = true
}
async function doRemoveModel() {
  if (!pendingRemoveGroup.value) return
  try {
    for (const it of pendingRemoveGroup.value.items) {
      await api.delete(`/api/alarm-rule-template-items/${it.id}`)
    }
    await fetchSelectedDetail()
    showToast('型号已移除', 'success')
  } catch (e) { showToast(e.message, 'error') }
  pendingRemoveGroup.value = null
}

// ── 告警码 CRUD (弹窗) ──
const itemDialog = reactive({
  visible: false, editing: null, product: null, product_type_id: null, device_type: '',
  trigger_type: 'event',  // B2: 'event' (设备主动喊) / 'parameter' (平台监控触发)
  alarm_code: '', level: 'medium', category: 'fault', enabled: true,
  // parameter 专用
  alarm_min: null, alarm_max: null, bound_event_code: '',
  // event 专用
  thresholdText: '', rolesText: '',
  error: '', saving: false,
})

// B2: 当前型号的驱动参数列表 (按 product_type_id 缓存)
const driverParamsCache = ref({})
const driverParamsForCurrent = computed(() => {
  return driverParamsCache.value[itemDialog.product_type_id] || []
})

// B2: 当前型号已有的 event 告警条目 (绑定下拉用)
const eventItemsForCurrent = computed(() => {
  const ptId = itemDialog.product_type_id
  if (!ptId || !selectedDetail.value) return []
  return (selectedDetail.value.items || []).filter(
    it => it.product_type_id === ptId && (it.trigger_type || 'event') === 'event'
  )
})

// B2: 弹窗标题 (按 mode + editing 状态切换)
const dialogTitle = computed(() => {
  const isParam = itemDialog.trigger_type === 'parameter'
  const verb = itemDialog.editing ? '编辑' : '加'
  return verb + (isParam ? '参数告警' : '事件告警')
})

// B2: 参数告警阈值显示 helper
function thresholdMin(t) {
  if (!t) return '—'
  return (t.alarm_min === null || t.alarm_min === undefined) ? '—' : t.alarm_min
}
function thresholdMax(t) {
  if (!t) return '—'
  return (t.alarm_max === null || t.alarm_max === undefined) ? '—' : t.alarm_max
}

// B2: 拉某型号的驱动参数列表
async function loadDriverParams(productTypeId) {
  if (driverParamsCache.value[productTypeId]) return  // 缓存命中
  try {
    const params = await api.get(`/api/alarm-rule-templates/meta/driver-params/${productTypeId}`)
    driverParamsCache.value = { ...driverParamsCache.value, [productTypeId]: params }
  } catch (e) {
    driverParamsCache.value = { ...driverParamsCache.value, [productTypeId]: [] }
  }
}
function openAddItemDialog(group, triggerType = 'event') {
  itemDialog.visible = true
  itemDialog.editing = null
  itemDialog.product = group.product
  itemDialog.product_type_id = group.product_type_id
  itemDialog.device_type = currentDeviceType.value
  itemDialog.trigger_type = triggerType
  itemDialog.alarm_code = ''
  itemDialog.level = 'medium'
  itemDialog.category = 'fault'
  itemDialog.enabled = true
  itemDialog.alarm_min = null
  itemDialog.alarm_max = null
  itemDialog.bound_event_code = ''
  itemDialog.thresholdText = ''
  itemDialog.rolesText = ''
  itemDialog.error = ''
  // B2: parameter mode 加载驱动参数列表
  if (triggerType === 'parameter') {
    loadDriverParams(group.product_type_id)
  }
}
function openEditItem(it) {
  itemDialog.visible = true
  itemDialog.editing = it
  const grp = modelsInCurrentDt.value.find(g => g.product_type_id === it.product_type_id)
  itemDialog.product = grp?.product || null
  itemDialog.product_type_id = it.product_type_id
  itemDialog.device_type = it.device_type
  itemDialog.trigger_type = it.trigger_type || 'event'
  itemDialog.alarm_code = it.alarm_code
  itemDialog.level = it.level
  itemDialog.category = it.category || 'fault'
  itemDialog.enabled = it.enabled
  itemDialog.bound_event_code = it.bound_event_code || ''
  // B2: parameter 时从 threshold 解析 alarm_min/max
  if (itemDialog.trigger_type === 'parameter' && it.threshold) {
    itemDialog.alarm_min = it.threshold.alarm_min ?? null
    itemDialog.alarm_max = it.threshold.alarm_max ?? null
    itemDialog.thresholdText = ''
    loadDriverParams(it.product_type_id)
  } else {
    itemDialog.alarm_min = null
    itemDialog.alarm_max = null
    itemDialog.thresholdText = it.threshold ? JSON.stringify(it.threshold, null, 2) : ''
  }
  itemDialog.rolesText = it.notify_roles ? JSON.stringify(it.notify_roles) : ''
  itemDialog.error = ''
}
function _parseJSON(text, label) {
  const s = (text || '').trim()
  if (!s) return null
  try { return JSON.parse(s) }
  catch { throw new Error(`${label} 不是合法的 JSON`) }
}
async function saveItem() {
  itemDialog.error = ''; itemDialog.saving = true
  try {
    const isParam = itemDialog.trigger_type === 'parameter'
    const body = {
      level: itemDialog.level,
      category: itemDialog.category,
      enabled: itemDialog.enabled,
      notify_roles: _parseJSON(itemDialog.rolesText, '通知角色'),
    }
    if (isParam) {
      // B2: parameter — threshold 用 alarm_min/max 组装, 至少一个非空
      const hasMin = itemDialog.alarm_min !== null && itemDialog.alarm_min !== '' && !Number.isNaN(itemDialog.alarm_min)
      const hasMax = itemDialog.alarm_max !== null && itemDialog.alarm_max !== '' && !Number.isNaN(itemDialog.alarm_max)
      if (!hasMin && !hasMax) {
        itemDialog.error = '下限和上限至少填一个'; itemDialog.saving = false; return
      }
      body.threshold = {
        alarm_min: hasMin ? itemDialog.alarm_min : null,
        alarm_max: hasMax ? itemDialog.alarm_max : null,
      }
      body.bound_event_code = itemDialog.bound_event_code || null
    } else {
      body.threshold = _parseJSON(itemDialog.thresholdText, '阈值')
    }
    if (itemDialog.editing) {
      await api.patch(`/api/alarm-rule-template-items/${itemDialog.editing.id}`, body)
    } else {
      if (!itemDialog.alarm_code) {
        itemDialog.error = isParam ? '请选参数' : '请选告警码'
        itemDialog.saving = false; return
      }
      body.device_type = itemDialog.device_type
      body.product_type_id = itemDialog.product_type_id
      body.alarm_code = itemDialog.alarm_code
      body.trigger_type = itemDialog.trigger_type
      await api.post(`/api/alarm-rule-templates/${selectedId.value}/items`, body)
    }
    itemDialog.visible = false
    addModelId.value = ''
    await fetchSelectedDetail()
    showToast('已保存', 'success')
  } catch (e) { itemDialog.error = e.message }
  finally { itemDialog.saving = false }
}
async function patchItem(it, patch) {
  try {
    await api.patch(`/api/alarm-rule-template-items/${it.id}`, patch)
    await fetchSelectedDetail()
  } catch (e) { showToast(e.message, 'error'); await fetchSelectedDetail() }
}
async function deleteItem(it) {
  try {
    await api.delete(`/api/alarm-rule-template-items/${it.id}`)
    await fetchSelectedDetail()
    showToast('已删除', 'success')
  } catch (e) { showToast(e.message, 'error') }
}

onMounted(async () => {
  await fetchMeta()
  await fetchTemplates()
})
</script>

<style scoped>
/* B2 layout fix: 根容器 + .layout 撑满到底部 */
.alarm-rule-templates {
  padding: 0;
  height: 100%;
  display: flex;
  flex-direction: column;
}
.page-header { margin-bottom: 20px; flex-shrink: 0; }
.page-title { font-size: 28px; font-weight: 700; margin-bottom: 4px; }
.page-desc { font-size: 14px; color: var(--text-3); max-width: 60em; }

.layout {
  display: grid;
  grid-template-columns: 320px 1fr;
  gap: 16px;
  flex: 1;
  min-height: 0;
}
@media (max-width: 1100px) { .layout { grid-template-columns: 1fr; } }

.tpl-list, .tpl-detail {
  background: var(--white); border: 1px solid var(--border-light);
  border-radius: var(--radius-lg); overflow: hidden;
  display: flex; flex-direction: column;
}

.tpl-list-head {
  padding: 12px 14px;
  display: flex; justify-content: space-between; align-items: center;
  border-bottom: 1px solid var(--border-light);
}
.tpl-filters {
  padding: 10px 14px;
  display: flex; gap: 8px; flex-direction: column;
  border-bottom: 1px solid var(--border-light);
}
.form-input-sm { height: 30px !important; font-size: 12px; padding: 0 8px; }
.tpl-list-body { flex: 1; overflow-y: auto; }
.tpl-item {
  padding: 10px 14px; border-bottom: 1px solid var(--border-light); cursor: pointer;
  transition: background var(--duration) var(--ease);
}
.tpl-item:hover { background: var(--surface); }
.tpl-item.active { background: var(--accent-bg); border-left: 3px solid var(--accent); padding-left: 11px; }
.tpl-head { display: flex; align-items: center; gap: 6px; margin-bottom: 4px; flex-wrap: wrap; }
.tpl-name { font-size: 14px; font-weight: 500; color: var(--text); flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.tpl-code { font-family: var(--font-num); font-size: 11px; color: var(--text-3); }
.tpl-owner { font-size: 11px; color: var(--accent); margin-top: 4px; }

.tpl-detail { padding: 0; }
.empty-state {
  flex: 1; display: flex; flex-direction: column; align-items: center; justify-content: center;
  color: var(--text-3); gap: 12px;
}

.detail-header {
  padding: 20px 20px 14px;
  border-bottom: 1px solid var(--border-light);
  display: flex; justify-content: space-between; align-items: flex-start; gap: 16px;
}
.tpl-title { font-size: 18px; font-weight: 600; margin-bottom: 6px; display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.tpl-meta { display: flex; align-items: center; gap: 10px; margin-bottom: 6px; flex-wrap: wrap; font-size: 12px; }
.tpl-desc { font-size: 13px; color: var(--text-3); line-height: 1.5; max-width: 60em; }
.code-chip { font-family: var(--font-num); font-size: 11px; padding: 2px 6px; background: var(--surface); border-radius: 4px; }
.header-actions { display: flex; gap: 8px; flex-shrink: 0; flex-wrap: wrap; }

.tabs { display: flex; gap: 4px; padding: 0 20px; border-bottom: 1px solid var(--border-light); }
.tab {
  padding: 12px 16px; background: transparent; border: none; border-bottom: 2px solid transparent;
  font-size: 14px; color: var(--text-3); cursor: pointer;
  transition: all var(--duration) var(--ease);
  display: inline-flex; align-items: center; gap: 6px;
}
.tab:hover { color: var(--text); }
.tab.active { color: var(--text); border-bottom-color: var(--accent); font-weight: 500; }
.tab-count {
  display: inline-flex; align-items: center; justify-content: center;
  min-width: 20px; height: 18px; padding: 0 5px;
  background: var(--surface); color: var(--text-3);
  font-size: 11px; border-radius: 9px;
}
.tab.active .tab-count { background: var(--accent-bg); color: var(--accent); }

.dt-body { padding: 16px 20px 20px; flex: 1; overflow-y: auto; }
.dt-toolbar {
  display: flex; justify-content: space-between; align-items: center;
  margin-bottom: 12px; gap: 10px; flex-wrap: wrap;
}
.dt-tool-actions { display: flex; gap: 6px; align-items: center; flex-wrap: wrap; }

.empty-in-tab { padding: 40px 20px; text-align: center; }

.model-group {
  margin-bottom: 18px;
  border: 1px solid var(--border-light); border-radius: var(--radius-md);
  overflow: hidden;
}
.model-head {
  padding: 10px 14px; background: var(--surface);
  border-bottom: 1px solid var(--border-light);
  display: flex; justify-content: space-between; align-items: center; gap: 10px; flex-wrap: wrap;
}
.model-brand { font-weight: 500; font-size: 13px; color: var(--text); margin-right: 8px; }
.model-name { font-family: var(--font-num); font-size: 12px; color: var(--text); padding: 2px 6px; background: var(--white); border-radius: 4px; border: 1px solid var(--border-light); margin-right: 8px; }
.model-desc { font-size: 12px; }
.model-actions { display: flex; gap: 6px; flex-wrap: wrap; }

.item-table { width: 100%; border-collapse: collapse; }
.item-table th { background: var(--white); text-align: left; padding: 8px 10px; font-size: 12px; font-weight: 500; color: var(--text-3); border-bottom: 1px solid var(--border-light); }
.item-table td { padding: 8px 10px; font-size: 13px; border-bottom: 1px solid var(--border-light); }
.item-table tr:last-child td { border-bottom: none; }
.num { font-family: var(--font-num); font-size: 12px; color: var(--text-2); }
.inline-select {
  height: 28px; padding: 0 8px; border: 1px solid var(--border); border-radius: var(--radius-sm);
  background: var(--white); font-size: 12px; outline: none;
}
.inline-select:focus:not(:disabled) { border-color: var(--accent); }
.inline-select:disabled { background: var(--surface); color: var(--text-3); }
.json-inline { font-family: var(--font-num); font-size: 11px; padding: 2px 6px; background: var(--surface); border-radius: 3px; }
/* 2+3 B2: 告警段落 (事件 / 参数 分段) */
.alarm-section { margin-top: 12px; }
.alarm-section:first-of-type { margin-top: 0; }
.section-head { display: flex; justify-content: space-between; align-items: center; padding: 8px 14px; background: var(--white); border-top: 1px solid var(--border-light); }
.section-head:first-child { border-top: none; }
.section-head h4 { margin: 0; font-size: 13px; font-weight: 600; color: var(--text); }
.section-count { display: inline-block; margin-left: 6px; padding: 1px 7px; font-size: 11px; background: var(--surface); color: var(--text-3); border-radius: 9px; }
.hint { font-size: 11px; margin: 4px 0 0; }
/* 2+3 B1: 业务类别 chip 4 类配色 */
.cat-chip { display: inline-block; padding: 2px 8px; font-size: 11px; border-radius: 9px; font-weight: 500; white-space: nowrap; }
.cat-chip.cat-fault { background: #fef2f2; color: #dc2626; }
.cat-chip.cat-performance { background: #faf5ff; color: #9333ea; }
.cat-chip.cat-connectivity { background: #eff6ff; color: #2563eb; }
.cat-chip.cat-environment { background: #f0fdf4; color: #16a34a; }
.actions-cell { text-align: right; white-space: nowrap; }
.empty-row { text-align: center; color: var(--text-3); padding: 20px !important; }

/* Switch */
.switch { position: relative; display: inline-block; width: 34px; height: 18px; vertical-align: middle; }
.switch input { opacity: 0; width: 0; height: 0; }
.switch-slider {
  position: absolute; cursor: pointer; inset: 0;
  background: var(--border); border-radius: 18px; transition: background var(--duration) var(--ease);
}
.switch-slider::before {
  content: ''; position: absolute; width: 14px; height: 14px; left: 2px; top: 2px;
  background: var(--white); border-radius: 50%; transition: transform var(--duration) var(--ease);
}
.switch input:checked + .switch-slider { background: var(--accent); }
.switch input:checked + .switch-slider::before { transform: translateX(16px); }
.switch input:disabled + .switch-slider { opacity: 0.6; cursor: not-allowed; }

/* Tags */
.tag { display: inline-block; padding: 1px 7px; font-size: 10px; border-radius: 9px; font-weight: 500; line-height: 1.4; }
.tag-gray { background: var(--surface); color: var(--text-3); }
.tag-green { background: var(--success-bg); color: var(--success); }
.tag-accent { background: var(--accent-bg); color: var(--accent); }

/* Buttons */
.btn-primary, .btn-secondary, .btn-danger, .btn-sm {
  display: inline-flex; align-items: center; gap: 5px;
  padding: 7px 12px; font-size: 13px;
  border-radius: var(--radius-btn); cursor: pointer;
  transition: all var(--duration) var(--ease);
  border: 1px solid transparent;
}
.btn-sm { padding: 4px 9px; font-size: 12px; }
.btn-primary { background: var(--black); color: var(--bg); border: none; }
.btn-primary:hover { opacity: 0.85; }
.btn-primary:disabled { opacity: 0.5; cursor: not-allowed; }
.btn-secondary { background: var(--white); color: var(--text); border-color: var(--border); }
.btn-secondary:hover { background: var(--surface); }
.btn-secondary:disabled { opacity: 0.5; cursor: not-allowed; }
.btn-danger { background: var(--white); color: var(--danger); border-color: var(--danger); }
.btn-danger:hover { background: var(--danger-bg); }
.btn-icon {
  width: 26px; height: 26px; border: none; background: transparent; color: var(--text-3);
  border-radius: var(--radius-sm); cursor: pointer;
  display: inline-flex; align-items: center; justify-content: center;
}
.btn-icon:hover { background: var(--surface); color: var(--text); }
.btn-icon.danger:hover { background: var(--danger-bg); color: var(--danger); }

/* Dialog */
.dialog-mask {
  position: fixed; inset: 0; background: rgba(0,0,0,0.3); backdrop-filter: blur(4px);
  display: flex; align-items: center; justify-content: center; z-index: 500;
}
.dialog { background: var(--white); border-radius: var(--radius-lg); box-shadow: var(--shadow-dropdown); width: 540px; max-width: 92vw; max-height: 90vh; overflow-y: auto; }
.dialog-header { display: flex; justify-content: space-between; align-items: center; padding: 14px 18px; border-bottom: 1px solid var(--border-light); }
.dialog-header h3 { font-size: 16px; font-weight: 600; }
.dialog-body { padding: 18px; }
.dialog-footer { display: flex; justify-content: flex-end; gap: 10px; margin-top: 16px; }

.form-grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 0 14px; }
.form-row { margin-bottom: 13px; }
.form-row label { display: block; font-size: 12px; font-weight: 500; color: var(--text-2); margin-bottom: 5px; }
.form-input { width: 100%; height: 36px; padding: 0 12px; border: 1px solid var(--border); border-radius: var(--radius-md); background: var(--white); color: var(--text); font-size: 13px; outline: none; }
.form-input:focus:not(:disabled) { border-color: var(--accent); box-shadow: 0 0 0 3px var(--accent-bg); }
.form-textarea { height: auto; padding: 8px 12px; resize: vertical; }
.form-code { font-family: var(--font-num); font-size: 12px; }
.form-hint { font-size: 11px; color: var(--text-3); margin-top: 4px; line-height: 1.5; }
.form-error { padding: 9px 12px; background: var(--danger-bg); color: var(--danger); font-size: 12px; border-radius: var(--radius-sm); margin-top: 8px; }
.radio-row { display: flex; flex-direction: column; gap: 6px; }
.radio-opt { display: flex; align-items: center; gap: 6px; font-size: 13px; color: var(--text-2); cursor: pointer; }
.code-select-row { display: flex; gap: 8px; }
.sub { font-size: 13px; color: var(--text-2); margin-bottom: 12px; line-height: 1.6; }
.required { color: var(--danger); }
.muted { color: var(--text-3); }
.center { text-align: center; }
.pad { padding: 30px 10px; }
</style>
