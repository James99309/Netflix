<!--
  AlarmRuleTemplates.vue — G-028 重构 (2026-05-19)

  设计要点 (9 个签字决策):
    Q1 driver_alarm_codes.category 保留作驱动默认 (admin 不直接编辑, UI 不暴露)
    Q2 公共模板保留 (owner_system_id=NULL)
    Q3 跨多 system Tab 取 Union
    Q4 通知开关取消 (留 DB, UI 不显)
    Q5 历史告警码单列分组 (driver version 升级时残留)
    Q6 bound_event 智能推荐 (按驱动告警码 name token)
    Q7 一级 Tab=大类 (channel_machine/near_end/far_end/...)
    Q8 二级 Tab=driver_version (大类下多 active version 时)
    Q9 隐藏无 active driver 的大类 Tab
-->
<template>
  <div class="alarm-rule-templates">
    <div class="page-header">
      <div>
        <h1 class="page-title">告警规则</h1>
        <p class="page-desc">
          按"设备大类 → 驱动版本"分层组织. 自动加载该驱动版本的全部告警码, admin 直接打类别/等级.
          参数告警支持自定义 + 智能推荐绑定事件告警 (去重).
        </p>
      </div>
    </div>

    <!-- G-031: 顶部 Tab 切换 -->
    <div class="g031-top-tabs">
      <button :class="['g031-tab', { active: topTab === 'templates' }]" @click="topTab = 'templates'">
        规则模板
      </button>
      <button :class="['g031-tab', { active: topTab === 'noise' }]" @click="topTab = 'noise'">
        降噪规则
      </button>
      <button :class="['g031-tab', { active: topTab === 'driver_dict' }]" @click="topTab = 'driver_dict'">
        驱动告警码字典
      </button>
    </div>

    <!-- G-031: 降噪规则 Tab 内容 -->
    <AlarmNoiseRules v-if="topTab === 'noise'" />
    <!-- 标准化映射 (2026-05-22): 驱动告警码字典 + admin 维护平台标准码 -->
    <DriverAlarmCodeDict v-if="topTab === 'driver_dict'" />

    <div v-show="topTab === 'templates'" class="layout">
      <!-- 左: 模板列表 -->
      <aside class="tpl-list">
        <div class="tpl-list-head">
          <strong>模板库</strong>
          <button v-if="auth.isAdmin" class="btn-sm btn-primary" @click="openCreate">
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
            <div v-if="auth.isAdmin" class="header-actions">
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

          <!-- G-028: 关联系统 (反向绑定) -->
          <div class="bind-row">
            <label class="bind-label">关联系统</label>
            <div v-if="auth.isAdmin" class="multi-select" ref="multiSelectRef">
              <div class="multi-trigger" :class="{ active: multiPanelOpen }" @click.stop="toggleMultiPanel">
                <span v-for="sid in boundSystemIds" :key="sid" class="ms-chip">
                  {{ systemNameOf(sid) }}
                  <span class="ms-x" @click.stop="toggleBindSystem(sid)">×</span>
                </span>
                <span v-if="!boundSystemIds.length" class="ms-ph">选系统挂此模板</span>
                <span class="ms-caret">▾</span>
              </div>
              <div v-if="multiPanelOpen" class="multi-panel">
                <div v-if="!systems.length" class="muted center pad">无可用系统</div>
                <div
                  v-for="s in systems" :key="s.id" class="multi-opt"
                  :class="{ active: boundSystemIds.includes(s.id) }"
                  @click="toggleBindSystem(s.id)"
                >
                  <span class="ms-check">{{ boundSystemIds.includes(s.id) ? '✓' : '' }}</span>
                  <span>{{ s.name }}<span class="muted small"> · {{ s.code || ('#' + s.id) }}</span></span>
                </div>
              </div>
            </div>
            <div v-else class="bind-readonly">
              <span v-for="sid in boundSystemIds" :key="sid" class="tag tag-accent">
                {{ systemNameOf(sid) }}
              </span>
              <span v-if="!boundSystemIds.length" class="muted">未关联任何系统</span>
            </div>
            <p class="hint muted" v-if="selected.owner_system_id">
              此为独占模板, 仅能绑给系统 #{{ selected.owner_system_id }}.
            </p>
          </div>

          <!-- 一级 Tab: device_type 大类 (Q7) -->
          <div v-if="loadingScope" class="muted center pad">解析适用驱动…</div>
          <div v-else-if="!applicableGroups.length" class="empty-in-tab muted center pad">
            <p>当前模板未关联任何含 active 驱动的网关 (或模板未绑系统).</p>
            <p class="hint">{{ selected.owner_system_id || boundSystemIds.length
                ? '请确认所关联系统下网关已启用驱动.'
                : '提示: 可在上方"关联系统"挂一个系统, 或对独占模板做克隆.' }}</p>
          </div>
          <template v-else>
            <div class="tabs">
              <button v-for="g in applicableGroups" :key="g.device_type_slug"
                      class="tab" :class="{ active: currentDtSlug === g.device_type_slug }"
                      @click="onSwitchDt(g)">
                {{ g.device_type_name }}
                <span class="tab-count" v-if="g.versions.length > 1">{{ g.versions.length }} 版本</span>
              </button>
            </div>

            <!-- 二级 Tab: driver_version (Q8) -->
            <div v-if="currentGroup && currentGroup.versions.length > 1" class="sub-tabs">
              <button v-for="v in currentGroup.versions" :key="v.driver_version_id"
                      class="sub-tab" :class="{ active: currentVid === v.driver_version_id }"
                      @click="onSwitchVersion(v)">
                v{{ v.version }}
                <span class="sub-tab-models muted">{{ (v.applicable_models || []).join(' / ') || '—' }}</span>
              </button>
            </div>

            <!-- 当前 driver_version 的告警码 / 参数 -->
            <div v-if="loadingCodes" class="muted center pad">加载告警码字典…</div>
            <div v-else-if="!codesData" class="muted center pad">无数据</div>
            <div v-else class="version-pane">
              <div class="version-info muted">
                <Wrench :size="14" />
                <span>驱动 v{{ codesData.version }} · 适配型号: {{ (codesData.applicable_models || []).join(', ') || '—' }}</span>
              </div>

              <!-- 段 1: 事件告警 (自动展开) -->
              <div class="alarm-section">
                <div class="section-head">
                  <h4>事件告警 <span class="section-count">{{ codesData.event_codes.length }}</span></h4>
                </div>
                <table class="item-table">
                  <thead>
                    <tr>
                      <th class="col-code">告警码</th>
                      <th>名称</th>
                      <th class="col-cat">业务类别</th>
                      <th class="col-lv">等级</th>
                      <th>驱动默认</th>
                      <th>描述</th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr v-for="ec in codesData.event_codes" :key="ec.code"
                        :class="{ configured: ec.item }">
                      <td class="col-code"><code class="code-chip">{{ ec.code }}</code></td>
                      <td>{{ ec.name }}</td>
                      <td class="col-cat">
                        <select :value="ec.item?.category || ec.category_default || 'fault'"
                                :disabled="!auth.isAdmin" class="inline-select"
                                @change="onEventChange(ec, 'category', $event.target.value)">
                          <option v-for="c in CATEGORIES" :key="c" :value="c">{{ categoryLabel(c) }}</option>
                        </select>
                      </td>
                      <td class="col-lv">
                        <select :value="ec.item?.level || ec.level_default || 'medium'"
                                :disabled="!auth.isAdmin" class="inline-select"
                                @change="onEventChange(ec, 'level', $event.target.value)">
                          <option v-for="lv in LEVELS" :key="lv" :value="lv">{{ levelLabel(lv) }}</option>
                        </select>
                      </td>
                      <td>
                        <span v-if="ec.category_default || ec.level_default" class="muted">
                          {{ ec.category_default ? categoryLabel(ec.category_default) : '—' }} ·
                          {{ ec.level_default ? levelLabel(ec.level_default) : '—' }}
                        </span>
                        <span v-else class="muted">—</span>
                      </td>
                      <td class="muted small">{{ ec.description || '—' }}</td>
                    </tr>
                    <tr v-if="!codesData.event_codes.length">
                      <td colspan="6" class="empty-row">该驱动版本字典里无事件告警码</td>
                    </tr>
                  </tbody>
                </table>
              </div>

              <!-- 段 2: 参数告警 (自定义, 保留增/删) -->
              <div class="alarm-section">
                <div class="section-head">
                  <h4>参数告警 <span class="section-count">{{ codesData.param_items.length }}</span></h4>
                  <button v-if="auth.isAdmin && codesData.param_codes.length"
                          class="btn-sm btn-secondary" @click="openParamDialog()">
                    <Plus :size="13" /> 新增
                  </button>
                </div>
                <table class="item-table">
                  <thead>
                    <tr>
                      <th>参数</th>
                      <th class="col-cat">业务类别</th>
                      <th class="col-lv">等级</th>
                      <th>下限</th>
                      <th>上限</th>
                      <th>绑定事件</th>
                      <th v-if="auth.isAdmin" class="col-act"></th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr v-for="it in codesData.param_items" :key="it.id">
                      <td><code class="code-chip">{{ it.alarm_code }}</code></td>
                      <td class="col-cat">
                        <span :class="['cat-chip', categoryClass(it.category)]">
                          {{ categoryLabel(it.category) }}
                        </span>
                      </td>
                      <td class="col-lv">
                        <span :class="['level-chip', 'level-' + (it.level || 'medium')]">
                          {{ levelLabel(it.level) }}
                        </span>
                      </td>
                      <td class="num">{{ thresholdMin(it.threshold) }}</td>
                      <td class="num">{{ thresholdMax(it.threshold) }}</td>
                      <td><span v-if="it.bound_event_code">{{ it.bound_event_code }}</span><span v-else class="muted">—</span></td>
                      <td v-if="auth.isAdmin" class="col-act">
                        <button class="btn-icon" @click="openParamDialog(it)" title="编辑"><Pencil :size="13" /></button>
                        <button class="btn-icon danger" @click="askDeleteParamItem(it)" title="删除"><Trash2 :size="13" /></button>
                      </td>
                    </tr>
                    <tr v-if="!codesData.param_items.length">
                      <td :colspan="auth.isAdmin ? 7 : 6" class="empty-row">
                        此驱动版本暂未配置参数告警 (点"新增"添加)
                      </td>
                    </tr>
                  </tbody>
                </table>
                <p v-if="!codesData.param_codes.length" class="hint muted">
                  此驱动版本无参数字典 (driver_params 表空), 无法添加参数告警.
                </p>
              </div>

              <!-- 段 3: 历史告警码 (Q5 orphan) -->
              <div v-if="(codesData.orphan_event_items.length + codesData.orphan_param_items.length) > 0"
                   class="alarm-section orphan-section">
                <div class="section-head">
                  <h4>
                    <AlertTriangle :size="14" />
                    历史告警码 <span class="section-count">{{ codesData.orphan_event_items.length + codesData.orphan_param_items.length }}</span>
                  </h4>
                  <span class="hint muted">该模板配过但当前驱动字典已无的 code (驱动升级残留), 建议手动清理</span>
                </div>
                <table class="item-table">
                  <thead>
                    <tr>
                      <th>告警码</th>
                      <th>类型</th>
                      <th class="col-cat">类别</th>
                      <th class="col-lv">等级</th>
                      <th v-if="auth.isAdmin" class="col-act"></th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr v-for="it in [...codesData.orphan_event_items, ...codesData.orphan_param_items]" :key="it.id">
                      <td><code class="code-chip">{{ it.alarm_code }}</code></td>
                      <td><span class="tag tag-gray">{{ it.trigger_type === 'parameter' ? '参数' : '事件' }}</span></td>
                      <td class="col-cat">{{ categoryLabel(it.category) }}</td>
                      <td class="col-lv">{{ levelLabel(it.level) }}</td>
                      <td v-if="auth.isAdmin" class="col-act">
                        <button class="btn-icon danger" @click="askDeleteParamItem(it)" title="删除"><Trash2 :size="13" /></button>
                      </td>
                    </tr>
                  </tbody>
                </table>
              </div>
            </div>
          </template>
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
            <label>新模板编号 (留空自动生成)</label>
            <input v-model="cloneDialog.code" class="form-input" />
          </div>
          <div class="form-row">
            <label>克隆模式</label>
            <div class="radio-row">
              <label class="radio-opt">
                <input type="radio" v-model="cloneDialog.mode" value="public" />
                <span>公共模板</span>
              </label>
              <label class="radio-opt">
                <input type="radio" v-model="cloneDialog.mode" value="owned" />
                <span>绑给某系统独占</span>
              </label>
            </div>
          </div>
          <div class="form-row" v-if="cloneDialog.mode === 'owned'">
            <label>绑定到系统 <span class="required">*</span></label>
            <NfSelect v-model="cloneDialog.ownerSystemId" :options="systemSelectOpts" placeholder="— 选择系统 —" />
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

    <!-- 参数告警 dialog (新增/编辑) -->
    <div class="dialog-mask" v-if="paramDialog.visible" @click.self="paramDialog.visible = false">
      <div class="dialog dialog-wide">
        <div class="dialog-header">
          <h3>{{ paramDialog.editing ? '编辑参数告警' : '新增参数告警' }}</h3>
          <button class="btn-icon" @click="paramDialog.visible = false"><X :size="18" /></button>
        </div>
        <form class="dialog-body" @submit.prevent="saveParamItem">
          <div class="form-row">
            <label>参数 <span class="required">*</span></label>
            <select v-model="paramDialog.alarm_code" class="form-input" :disabled="!!paramDialog.editing"
                    @change="onParamCodeChange">
              <option value="">— 选参数 —</option>
              <option v-for="p in (codesData?.param_codes || [])" :key="p.param_code" :value="p.param_code">
                {{ p.param_code }}<span v-if="p.param_name"> · {{ p.param_name }}</span><span v-if="p.unit"> ({{ p.unit }})</span>
              </option>
            </select>
          </div>
          <div class="form-grid-2">
            <div class="form-row">
              <label>下限</label>
              <input v-model.number="paramDialog.alarm_min" type="number" step="any"
                     class="form-input" placeholder="留空 = 不判下限" />
            </div>
            <div class="form-row">
              <label>上限</label>
              <input v-model.number="paramDialog.alarm_max" type="number" step="any"
                     class="form-input" placeholder="留空 = 不判上限" />
            </div>
          </div>
          <div class="form-grid-2">
            <div class="form-row">
              <label>业务类别</label>
              <select v-model="paramDialog.category" class="form-input">
                <option v-for="c in CATEGORIES" :key="c" :value="c">{{ categoryLabel(c) }}</option>
              </select>
            </div>
            <div class="form-row">
              <label>等级</label>
              <select v-model="paramDialog.level" class="form-input">
                <option v-for="lv in LEVELS" :key="lv" :value="lv">{{ levelLabel(lv) }}</option>
              </select>
            </div>
          </div>
          <div class="form-row">
            <label>绑定事件告警 (去重)</label>
            <select v-model="paramDialog.bound_event_code" class="form-input">
              <option value="">— 不绑定 (可能重复告警) —</option>
              <optgroup v-if="paramSuggestions.length" label="智能推荐">
                <option v-for="s in paramSuggestions" :key="'sg-' + s.code" :value="s.code">
                  ★ {{ s.code }} · {{ s.name }}
                </option>
              </optgroup>
              <optgroup label="全部事件告警">
                <option v-for="ec in (codesData?.event_codes || [])" :key="ec.code" :value="ec.code">
                  {{ ec.code }} · {{ ec.name }}
                </option>
              </optgroup>
            </select>
            <p class="hint muted">绑定后, 同一时刻参数 + 事件同源告警自动合并, 避免重复扣分.</p>
          </div>
          <div v-if="paramDialog.error" class="form-error">{{ paramDialog.error }}</div>
          <div class="dialog-footer">
            <button type="button" class="btn-secondary" @click="paramDialog.visible = false">取消</button>
            <button type="submit" class="btn-primary" :disabled="paramDialog.saving">
              {{ paramDialog.saving ? '保存中…' : '保存' }}
            </button>
          </div>
        </form>
      </div>
    </div>

    <NfConfirm v-model:visible="deleteVisible" title="确认删除模板"
               :message="`删除模板「${selected?.name}」将同时删除它的全部明细, 确认?`"
               confirm-text="删除" @confirm="doDelete" />
    <NfConfirm v-model:visible="deleteItemVisible" title="确认删除"
               :message="`删除条目「${pendingDeleteItem?.alarm_code}」, 确认?`"
               confirm-text="删除" @confirm="doDeleteItem" />
    <NfToast v-model:visible="toast.visible" :message="toast.msg" :type="toast.type" />
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onBeforeUnmount, watch, reactive, nextTick } from 'vue'
import { Plus, Pencil, Trash2, X, Layers, Copy, Wrench, AlertTriangle } from 'lucide-vue-next'
import { api } from '../api'
import { useAuthStore } from '../stores/auth'
import NfSelect from '../components/NfSelect.vue'
import NfConfirm from '../components/NfConfirm.vue'
import NfToast from '../components/NfToast.vue'
import AlarmNoiseRules from './AlarmNoiseRules.vue'  // G-031 (2026-05-20)
import DriverAlarmCodeDict from '../components/alarm/DriverAlarmCodeDict.vue'  // 标准化映射 (2026-05-22)

const auth = useAuthStore()

// G-031: 顶部 Tab 切换 规则模板 vs 降噪规则
const topTab = ref('templates')

// G-028 fix: 多选用 inline template 写, 避免 h() 渲染 + onMounted document listener 时序坑
const multiPanelOpen = ref(false)
const multiSelectRef = ref(null)
function toggleMultiPanel() { multiPanelOpen.value = !multiPanelOpen.value }
function onDocClickForMulti(e) {
  if (!multiSelectRef.value) return
  if (!multiSelectRef.value.contains(e.target)) multiPanelOpen.value = false
}
onMounted(() => document.addEventListener('click', onDocClickForMulti))
onBeforeUnmount(() => document.removeEventListener('click', onDocClickForMulti))

function toggleBindSystem(sid) {
  const set = new Set(boundSystemIds.value)
  if (set.has(sid)) set.delete(sid); else set.add(sid)
  onBindSystemsChange([...set])
}

const LEVELS = ['critical', 'high', 'medium', 'low']
const CATEGORIES = ['fault', 'performance', 'connectivity', 'environment']
function levelLabel(lv) { return { critical: '严重', high: '高', medium: '中', low: '低' }[lv] || lv }
function categoryLabel(c) { return { fault: '故障', performance: '性能', connectivity: '连通', environment: '环境' }[c] || c || '故障' }
function categoryClass(c) { return 'cat-' + (c || 'fault') }
function thresholdMin(t) { return t && t.alarm_min !== undefined && t.alarm_min !== null ? t.alarm_min : '—' }
function thresholdMax(t) { return t && t.alarm_max !== undefined && t.alarm_max !== null ? t.alarm_max : '—' }

const toast = reactive({ visible: false, msg: '', type: 'success' })
function showToast(msg, type = 'success') { toast.msg = msg; toast.type = type; toast.visible = true }

// ── 数据 ──
const templates = ref([])
const loadingTpls = ref(false)
const selectedId = ref(null)
const systems = ref([])
const applicableGroups = ref([])           // 大类 + version 双层结构
const loadingScope = ref(false)
const boundSystemIds = ref([])
const currentDtSlug = ref('')
const currentVid = ref(null)
const codesData = ref(null)
const loadingCodes = ref(false)
const paramSuggestions = ref([])

// 过滤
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

const systemMap = computed(() => Object.fromEntries((systems.value || []).map(s => [s.id, s])))
function systemNameOf(id) { return systemMap.value[id]?.name || `系统 #${id}` }
const systemSelectOpts = computed(() => [
  { value: '', label: '— 选择系统 —' },
  ...(systems.value || []).map(s => ({ value: String(s.id), label: `${s.name} (${s.code || s.id})` })),
])

const templateMap = computed(() => Object.fromEntries(templates.value.map(t => [t.id, t])))
const selected = computed(() => templates.value.find(t => t.id === selectedId.value) || null)
const sourceTemplateLabel = computed(() => {
  if (!selected.value?.source_template_id) return ''
  return templateMap.value[selected.value.source_template_id]?.name || `#${selected.value.source_template_id}`
})

const currentGroup = computed(() => applicableGroups.value.find(g => g.device_type_slug === currentDtSlug.value) || null)

// ── 加载 ──
async function fetchTemplates() {
  loadingTpls.value = true
  try {
    templates.value = await api.get('/api/alarm-rule-templates')
    if (!selectedId.value && templates.value.length) await selectTemplate(templates.value[0])
  } catch (e) { showToast(e.message, 'error') }
  finally { loadingTpls.value = false }
}
async function fetchSystems() {
  try {
    const data = await api.get('/api/systems')
    // /api/systems 返回 {items, total, page, page_size}; 兜底直接数组
    systems.value = Array.isArray(data) ? data : (data.items || [])
  } catch (e) { systems.value = [] }
}
async function fetchApplicable() {
  if (!selectedId.value) { applicableGroups.value = []; return }
  loadingScope.value = true
  try {
    // 从 currentProject 拿 project_id (公共模板未关联系统时 fallback 用)
    const pid = (window.__currentProjectId || localStorage.getItem('currentProjectId') || '') | 0
    const url = pid
      ? `/api/alarm-rule-templates/${selectedId.value}/applicable-product-types?project_id=${pid}`
      : `/api/alarm-rule-templates/${selectedId.value}/applicable-product-types`
    const data = await api.get(url)
    applicableGroups.value = data.groups || []
    // 默认选中第一个大类 + 第一个 version
    if (applicableGroups.value.length) {
      const g = applicableGroups.value[0]
      currentDtSlug.value = g.device_type_slug
      currentVid.value = g.versions[0]?.driver_version_id || null
    } else {
      currentDtSlug.value = ''; currentVid.value = null
    }
  } catch (e) {
    showToast(e?.message || '加载失败', 'error')
    applicableGroups.value = []
  } finally { loadingScope.value = false }
}
async function fetchBoundSystems() {
  if (!selectedId.value) { boundSystemIds.value = []; return }
  try {
    const rows = await api.get(`/api/alarm-rule-templates/${selectedId.value}/bound-systems`)
    boundSystemIds.value = rows.map(r => r.id)
  } catch (e) { boundSystemIds.value = [] }
}
async function fetchCodes() {
  if (!selectedId.value || !currentVid.value) { codesData.value = null; return }
  loadingCodes.value = true
  try {
    codesData.value = await api.get(`/api/alarm-rule-templates/${selectedId.value}/codes-for-version/${currentVid.value}`)
  } catch (e) {
    showToast(e?.message || '加载失败', 'error')
    codesData.value = null
  } finally { loadingCodes.value = false }
}

async function selectTemplate(t) { selectedId.value = t.id }

watch(selectedId, async () => {
  if (!selectedId.value) return
  await Promise.all([fetchApplicable(), fetchBoundSystems()])
  await fetchCodes()
})
watch(currentVid, fetchCodes)

function onSwitchDt(g) {
  currentDtSlug.value = g.device_type_slug
  currentVid.value = g.versions[0]?.driver_version_id || null
}
function onSwitchVersion(v) {
  currentVid.value = v.driver_version_id
}

// ── 绑定系统 ──
async function onBindSystemsChange(newIds) {
  if (!selectedId.value) return
  const prev = [...boundSystemIds.value]
  boundSystemIds.value = newIds
  try {
    await api.post(`/api/alarm-rule-templates/${selectedId.value}/bind-systems`, { system_ids: newIds })
    showToast('关联系统已保存', 'success')
    await fetchApplicable()
  } catch (e) {
    boundSystemIds.value = prev
    showToast(e?.message || '关联失败', 'error')
  }
}

// ── 事件告警行内编辑 (debounced bulk-upsert) ──
const pendingEventEdits = reactive({})
let _debounceTimer = null
function onEventChange(ec, field, value) {
  if (!auth.isAdmin || !currentVid.value) return
  // 立即本地反映
  if (!ec.item) {
    ec.item = {
      alarm_code: ec.code, trigger_type: 'event',
      category: ec.category_default || 'fault',
      level: ec.level_default || 'medium',
    }
  }
  ec.item[field] = value
  pendingEventEdits[ec.code] = ec.item
  clearTimeout(_debounceTimer)
  _debounceTimer = setTimeout(flushEventEdits, 400)
}
async function flushEventEdits() {
  const codes = Object.keys(pendingEventEdits)
  if (!codes.length || !currentVid.value) return
  const items = codes.map(c => ({
    alarm_code: c, trigger_type: 'event',
    category: pendingEventEdits[c].category,
    level: pendingEventEdits[c].level,
  }))
  for (const c of codes) delete pendingEventEdits[c]
  try {
    await api.post(`/api/alarm-rule-templates/${selectedId.value}/items/bulk-upsert`, {
      driver_version_id: currentVid.value, items,
    })
  } catch (e) { showToast(e?.message || '保存失败', 'error') }
}

// ── 参数告警 dialog ──
const paramDialog = reactive({
  visible: false, editing: null,
  alarm_code: '', category: 'fault', level: 'medium',
  alarm_min: null, alarm_max: null, bound_event_code: '',
  error: '', saving: false,
})
function openParamDialog(it = null) {
  Object.assign(paramDialog, {
    visible: true, editing: it,
    alarm_code: it?.alarm_code || '',
    category: it?.category || 'fault',
    level: it?.level || 'medium',
    alarm_min: it?.threshold?.alarm_min ?? null,
    alarm_max: it?.threshold?.alarm_max ?? null,
    bound_event_code: it?.bound_event_code || '',
    error: '', saving: false,
  })
  paramSuggestions.value = []
  if (it?.alarm_code) refreshSuggestions(it.alarm_code)
}
async function onParamCodeChange() {
  await refreshSuggestions(paramDialog.alarm_code)
}
async function refreshSuggestions(code) {
  if (!code || !currentVid.value) { paramSuggestions.value = []; return }
  try {
    const data = await api.get(
      `/api/alarm-rule-templates/${selectedId.value}/suggest-bound-event?driver_version_id=${currentVid.value}&param_code=${encodeURIComponent(code)}`,
    )
    paramSuggestions.value = data.suggestions || []
  } catch (e) { paramSuggestions.value = [] }
}
async function saveParamItem() {
  paramDialog.error = ''; paramDialog.saving = true
  try {
    if (!paramDialog.alarm_code) { paramDialog.error = '请选参数'; paramDialog.saving = false; return }
    const hasMin = paramDialog.alarm_min !== null && paramDialog.alarm_min !== '' && !Number.isNaN(paramDialog.alarm_min)
    const hasMax = paramDialog.alarm_max !== null && paramDialog.alarm_max !== '' && !Number.isNaN(paramDialog.alarm_max)
    if (!hasMin && !hasMax) { paramDialog.error = '下限和上限至少填一个'; paramDialog.saving = false; return }
    const item = {
      alarm_code: paramDialog.alarm_code,
      trigger_type: 'parameter',
      category: paramDialog.category,
      level: paramDialog.level,
      threshold: {
        alarm_min: hasMin ? paramDialog.alarm_min : null,
        alarm_max: hasMax ? paramDialog.alarm_max : null,
      },
      bound_event_code: paramDialog.bound_event_code || null,
    }
    await api.post(`/api/alarm-rule-templates/${selectedId.value}/items/bulk-upsert`, {
      driver_version_id: currentVid.value, items: [item],
    })
    paramDialog.visible = false
    await fetchCodes()
    showToast('已保存', 'success')
  } catch (e) { paramDialog.error = e?.message || '保存失败' }
  finally { paramDialog.saving = false }
}

// 删 item (参数/orphan)
const deleteItemVisible = ref(false)
const pendingDeleteItem = ref(null)
function askDeleteParamItem(it) { pendingDeleteItem.value = it; deleteItemVisible.value = true }
async function doDeleteItem() {
  if (!pendingDeleteItem.value) return
  try {
    await api.delete(`/api/alarm-rule-templates/${selectedId.value}/items/${pendingDeleteItem.value.id}`)
    await fetchCodes()
    showToast('已删除', 'success')
  } catch (e) { showToast(e?.message || '删除失败', 'error') }
  finally { pendingDeleteItem.value = null }
}

// ── 模板 CRUD ──
const metaDialog = reactive({ visible: false, editing: false, code: '', name: '', description: '', error: '', saving: false })
function openCreate() { Object.assign(metaDialog, { visible: true, editing: false, code: '', name: '', description: '', error: '' }) }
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
    } else {
      const t = await api.post('/api/alarm-rule-templates', body)
      selectedId.value = t.id
    }
    metaDialog.visible = false
    await fetchTemplates()
    showToast('已保存', 'success')
  } catch (e) { metaDialog.error = e?.message || '保存失败' }
  finally { metaDialog.saving = false }
}

// 克隆
const cloneDialog = reactive({
  visible: false, name: '', code: '', mode: 'public', ownerSystemId: '',
  error: '', saving: false,
})
function openCloneDialog() {
  if (!selected.value) return
  Object.assign(cloneDialog, {
    visible: true,
    name: `${selected.value.name} 副本`, code: '',
    mode: 'public', ownerSystemId: '',
    error: '', saving: false,
  })
}
async function doClone() {
  cloneDialog.error = ''; cloneDialog.saving = true
  try {
    const body = {
      name: cloneDialog.name.trim() || undefined,
      code: cloneDialog.code.trim() || undefined,
    }
    if (cloneDialog.mode === 'owned') {
      if (!cloneDialog.ownerSystemId) { cloneDialog.error = '独占模式必须选系统'; cloneDialog.saving = false; return }
      body.owner_system_id = Number(cloneDialog.ownerSystemId)
      body.auto_bind = true
    }
    const t = await api.post(`/api/alarm-rule-templates/${selectedId.value}/clone`, body)
    cloneDialog.visible = false
    await fetchTemplates()
    selectedId.value = t.id
    showToast('已克隆', 'success')
  } catch (e) { cloneDialog.error = e?.message || '克隆失败' }
  finally { cloneDialog.saving = false }
}

// 删模板
const deleteVisible = ref(false)
function askDelete() { deleteVisible.value = true }
async function doDelete() {
  try {
    await api.delete(`/api/alarm-rule-templates/${selectedId.value}`)
    selectedId.value = null
    await fetchTemplates()
    showToast('已删除', 'success')
  } catch (e) { showToast(e?.message || '删除失败', 'error') }
}

onMounted(async () => {
  await Promise.all([fetchSystems(), fetchTemplates()])
})
</script>

<style scoped>
.alarm-rule-templates { padding: 0; height: 100%; display: flex; flex-direction: column; }
.page-header { margin-bottom: 16px; flex-shrink: 0; padding: 16px 16px 0; }
.page-title { font-size: 22px; font-weight: 700; margin: 0 0 4px; color: var(--text); }
.page-desc { font-size: 13px; color: var(--text-3); max-width: 70em; margin: 0; }
.layout { display: grid; grid-template-columns: 300px 1fr; gap: 16px; flex: 1; min-height: 0; padding: 0 16px 16px; }
@media (max-width: 1100px) { .layout { grid-template-columns: 1fr; } }

.tpl-list, .tpl-detail {
  background: var(--white); border: 1px solid var(--border-light);
  border-radius: var(--radius-lg); overflow: hidden;
  display: flex; flex-direction: column;
}
.tpl-list-head { padding: 12px 14px; display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid var(--border-light); }
.tpl-filters { padding: 10px 14px; display: flex; gap: 8px; flex-direction: column; border-bottom: 1px solid var(--border-light); }
.form-input-sm { height: 30px !important; font-size: 12px; padding: 0 8px; }
.tpl-list-body { flex: 1; overflow-y: auto; }
.tpl-item { padding: 10px 14px; border-bottom: 1px solid var(--border-light); cursor: pointer; }
.tpl-item:hover { background: var(--surface); }
.tpl-item.active { background: var(--accent-bg); border-left: 3px solid var(--accent); padding-left: 11px; }
.tpl-head { display: flex; align-items: center; gap: 6px; margin-bottom: 4px; flex-wrap: wrap; }
.tpl-name { font-size: 14px; font-weight: 500; color: var(--text); flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.tpl-code { font-family: var(--font-num); font-size: 11px; color: var(--text-3); }
.tpl-owner { font-size: 11px; color: var(--accent); margin-top: 4px; }

.tpl-detail { padding: 0; overflow-y: auto; }
.empty-state, .empty-in-tab { flex: 1; display: flex; flex-direction: column; align-items: center; justify-content: center; color: var(--text-3); gap: 8px; padding: 40px; }
.detail-header { padding: 16px 20px 12px; border-bottom: 1px solid var(--border-light); display: flex; justify-content: space-between; align-items: flex-start; gap: 12px; flex-wrap: wrap; }
.tpl-title { margin: 0 0 4px; font-size: 18px; display: flex; align-items: center; gap: 8px; flex-wrap: wrap; color: var(--text); }
.tpl-meta { font-size: 12px; color: var(--text-3); display: flex; gap: 12px; align-items: center; flex-wrap: wrap; }
.tpl-desc { margin: 6px 0 0; font-size: 13px; color: var(--text-2); }
.code-chip { font-family: var(--font-num); font-size: 12px; background: var(--surface); padding: 2px 6px; border-radius: 4px; color: var(--accent); }
.header-actions { display: flex; gap: 6px; flex-wrap: wrap; }
.tag { font-size: 11px; padding: 2px 8px; border-radius: 4px; font-weight: 500; }
.tag-gray { background: var(--surface); color: var(--text-2); }
.tag-accent { background: var(--accent-bg); color: var(--accent); }
.tag-green { background: rgba(34,197,94,0.12); color: #15803d; }

.bind-row { padding: 12px 20px; border-bottom: 1px solid var(--border-light); display: flex; align-items: center; gap: 12px; flex-wrap: wrap; }
.bind-label { font-size: 13px; color: var(--text-2); white-space: nowrap; }
.bind-readonly { display: flex; gap: 6px; flex-wrap: wrap; }
.hint { font-size: 11px; }
.muted { color: var(--text-3); }
.center { text-align: center; }
.pad { padding: 24px; }

.tabs { display: flex; gap: 4px; padding: 0 20px; border-bottom: 1px solid var(--border-light); overflow-x: auto; }
.tab { background: transparent; border: 0; padding: 10px 14px; cursor: pointer; font-size: 13px; color: var(--text-2); border-bottom: 2px solid transparent; white-space: nowrap; display: flex; align-items: center; gap: 6px; }
.tab.active { color: var(--accent); border-bottom-color: var(--accent); font-weight: 500; }
.tab-count { font-size: 11px; background: var(--surface); padding: 1px 6px; border-radius: 10px; color: var(--text-3); }
.sub-tabs { padding: 8px 20px 0; display: flex; gap: 6px; flex-wrap: wrap; }
.sub-tab { background: var(--surface); border: 1px solid var(--border-light); padding: 6px 12px; border-radius: 6px; cursor: pointer; font-size: 12px; display: flex; flex-direction: column; align-items: flex-start; gap: 2px; min-width: 100px; }
.sub-tab.active { border-color: var(--accent); background: var(--accent-bg); }
.sub-tab-models { font-size: 10px; }

.version-pane { padding: 12px 20px 24px; }
.version-info { display: flex; align-items: center; gap: 6px; padding: 8px 12px; background: var(--surface); border-radius: 6px; margin-bottom: 12px; font-size: 12px; }

.alarm-section { margin-top: 16px; }
.section-head { display: flex; align-items: center; gap: 12px; margin-bottom: 8px; }
.section-head h4 { margin: 0; font-size: 14px; font-weight: 600; color: var(--text); display: flex; align-items: center; gap: 6px; }
.section-count { font-size: 11px; background: var(--surface); padding: 2px 8px; border-radius: 10px; color: var(--text-3); }
.orphan-section .section-head h4 { color: #d97706; }

.item-table { width: 100%; border-collapse: collapse; font-size: 13px; }
.item-table th { text-align: left; padding: 8px 10px; font-size: 12px; color: var(--text-3); border-bottom: 1px solid var(--border-light); font-weight: 500; }
.item-table td { padding: 8px 10px; border-bottom: 1px solid var(--border-light); color: var(--text); }
.item-table tr.configured td { background: rgba(59,130,246,0.04); }
.item-table tr:hover td { background: var(--surface); }
.col-code, .col-cat, .col-lv { width: 110px; }
.col-act { width: 60px; text-align: right; }
.empty-row { text-align: center; padding: 24px; color: var(--text-3); }
.small { font-size: 11px; }

.inline-select { background: var(--white); border: 1px solid var(--border-light); border-radius: 4px; padding: 4px 6px; font-size: 12px; min-width: 80px; }
.cat-chip, .level-chip { padding: 2px 8px; border-radius: 4px; font-size: 11px; font-weight: 500; display: inline-block; }
.cat-fault { background: rgba(239,68,68,0.12); color: #b91c1c; }
.cat-performance { background: rgba(59,130,246,0.12); color: #1d4ed8; }
.cat-connectivity { background: rgba(168,85,247,0.12); color: #7e22ce; }
.cat-environment { background: rgba(34,197,94,0.12); color: #15803d; }
.level-critical { background: #fef2f2; color: #b91c1c; }
.level-high     { background: #fff7ed; color: #c2410c; }
.level-medium   { background: #eff6ff; color: #1d4ed8; }
.level-low      { background: #f0fdf4; color: #15803d; }

.btn-sm, .btn-primary, .btn-secondary, .btn-danger { padding: 6px 12px; border-radius: 6px; cursor: pointer; font-size: 13px; border: 1px solid var(--border-light); background: var(--white); color: var(--text); display: inline-flex; align-items: center; gap: 4px; }
.btn-primary { background: var(--accent); color: #fff; border-color: var(--accent); }
.btn-primary:disabled { opacity: 0.5; cursor: not-allowed; }
.btn-secondary { background: var(--surface); }
.btn-danger { background: #fff; color: #b91c1c; border-color: #fecaca; }
.btn-sm { padding: 4px 10px; font-size: 12px; }
.btn-icon { background: transparent; border: 0; cursor: pointer; padding: 4px; color: var(--text-2); border-radius: 4px; }
.btn-icon:hover { background: var(--surface); }
.btn-icon.danger { color: #b91c1c; }
.num { font-family: var(--font-num); }

/* dialog */
.dialog-mask { position: fixed; inset: 0; background: rgba(0,0,0,0.4); z-index: 100; display: flex; align-items: center; justify-content: center; }
.dialog { background: var(--white); border-radius: 8px; min-width: 480px; max-width: 600px; box-shadow: 0 10px 40px rgba(0,0,0,0.2); }
.dialog-wide { min-width: 560px; }
.dialog-header { padding: 16px 20px; border-bottom: 1px solid var(--border-light); display: flex; justify-content: space-between; align-items: center; }
.dialog-header h3 { margin: 0; font-size: 16px; color: var(--text); }
.dialog-body { padding: 20px; }
.dialog-footer { display: flex; gap: 8px; justify-content: flex-end; margin-top: 16px; }
.form-row { margin-bottom: 14px; }
.form-row label { display: block; margin-bottom: 4px; font-size: 13px; color: var(--text-2); }
.form-input { width: 100%; box-sizing: border-box; padding: 8px 10px; border: 1px solid var(--border-light); border-radius: 6px; font-size: 13px; background: var(--white); color: var(--text); }
.form-textarea { font-family: inherit; resize: vertical; }
.form-grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 12px; }
.form-error { padding: 8px 12px; background: #fef2f2; color: #b91c1c; border-radius: 6px; font-size: 12px; margin-top: 8px; }
.required { color: #ef4444; }
.radio-row { display: flex; gap: 12px; }
.radio-opt { display: flex; align-items: center; gap: 4px; font-size: 13px; cursor: pointer; }

/* G-028: 关联系统多选 inline (NfSelect 单选不够) */
.multi-select { position: relative; flex: 1; min-width: 280px; max-width: 480px; }
.multi-trigger { width: 100%; min-height: 32px; padding: 4px 28px 4px 8px; border: 1px solid var(--border-light); border-radius: 6px; background: var(--white); cursor: pointer; display: flex; flex-wrap: wrap; gap: 4px; align-items: center; position: relative; }
.multi-trigger:hover { border-color: var(--accent); }
.multi-trigger.active { border-color: var(--accent); box-shadow: 0 0 0 2px var(--accent-bg); }
.ms-chip { display: inline-flex; align-items: center; gap: 4px; background: var(--accent-bg); color: var(--accent); padding: 2px 8px; border-radius: 4px; font-size: 12px; }
.ms-x { cursor: pointer; padding: 0 2px; font-weight: bold; opacity: 0.7; }
.ms-x:hover { opacity: 1; }
.ms-ph { color: var(--text-3); font-size: 13px; }
.ms-caret { position: absolute; right: 8px; top: 50%; transform: translateY(-50%); font-size: 10px; color: var(--text-3); pointer-events: none; }
.multi-panel { position: absolute; top: calc(100% + 4px); left: 0; right: 0; max-height: 280px; overflow-y: auto; background: var(--white); border: 1px solid var(--border-light); border-radius: 6px; box-shadow: 0 4px 12px rgba(0,0,0,0.08); z-index: 50; }
.multi-opt { padding: 8px 12px; cursor: pointer; display: flex; align-items: center; gap: 8px; font-size: 13px; }
.multi-opt:hover { background: var(--surface); }
.multi-opt.active { background: var(--accent-bg); color: var(--accent); }
.ms-check { width: 14px; font-weight: bold; }

/* G-031: 顶部 Tab 切换 */
.g031-top-tabs {
  display: flex;
  gap: 2px;
  border-bottom: 1px solid var(--border-light);
  margin-bottom: 12px;
}
.g031-tab {
  padding: 10px 18px;
  font-size: 13px;
  font-weight: 450;
  color: var(--text-3);
  background: none;
  border: none;
  cursor: pointer;
  border-bottom: 2px solid transparent;
  margin-bottom: -1px;
  transition: color 0.15s;
}
.g031-tab:hover { color: var(--text-2); }
.g031-tab.active {
  color: var(--text);
  font-weight: 600;
  border-bottom-color: var(--accent);
}
</style>
