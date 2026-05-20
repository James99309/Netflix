<template>
  <PageLayout>
    <template #top>
      <div class="hr-top">
        <h2 class="hr-title">健康度规则</h2>
        <div class="hr-top-actions">
          <button class="ctrl" @click="docDrawerOpen = true">健康度说明</button>
          <button class="ctrl ctrl-primary" @click="createDraft">+ 新建规则</button>
        </div>
      </div>
    </template>

    <div class="hr-layout">
      <!-- 左: 规则集列表 -->
      <aside class="hr-list">
        <div class="hr-list-head">规则集 <span class="count-badge">{{ rules.length }}</span></div>
        <div v-if="rules.length === 0" class="hr-empty">加载中…</div>
        <ul v-else class="hr-list-items">
          <li
            v-for="r in rules"
            :key="r.id"
            class="hr-list-item"
            :class="{ active: editing && editing.id === r.id }"
            @click="selectRule(r)"
          >
            <div class="hr-list-row">
              <div class="hr-list-name">
                <span v-if="r.name === 'default-global'" class="hr-builtin" title="内置规则">★</span>
                {{ r.name }}
              </div>
              <button
                v-if="r.name !== 'default-global'"
                class="hr-delete-btn"
                title="删除"
                @click.stop="confirmDelete(r)"
              >×</button>
            </div>
            <div class="hr-list-meta">
              <span class="badge-scope">{{ scopeBadgeLabel(r) }}</span>
              <span class="meta-version">v{{ r.version }}</span>
            </div>
          </li>
        </ul>
      </aside>

      <!-- 右: 编辑器 -->
      <section v-if="editing" class="hr-editor">
        <h3 class="sec-title">基本信息</h3>
        <div class="form-row-3col">
          <div class="form-row">
            <label>规则名称</label>
            <input v-model="editing.name" class="ctrl-input" placeholder="如 350M-系统规则" />
          </div>
          <div class="form-row">
            <label>作用域</label>
            <NfSelect v-model="editing.scope_type" :options="scopeOptions" @update:modelValue="onScopeChange" />
          </div>
          <div class="form-row">
            <label v-if="editing.scope_type === 'system'">绑定系统</label>
            <label v-else>—</label>
            <NfSelect
              v-if="editing.scope_type === 'system'"
              v-model="editing.scope_id"
              :options="systemOptions"
              placeholder="选系统"
            />
            <div v-else class="hint-inline">全局规则, 无需绑定</div>
          </div>
        </div>

        <h3 class="sec-title">
          维度权重
          <span class="sec-hint">合计 {{ weightsSumPct }}% (拖滑块自动等比分摊保持 100%)</span>
        </h3>
        <div class="weights-grid">
          <div v-for="k in WEIGHT_KEYS" :key="k" class="weight-row">
            <label class="weight-label">{{ WEIGHT_LABEL[k] }}</label>
            <input
              type="range" min="0" max="100" step="1"
              :value="weightPct(k)"
              @input="onWeightChange(k, Number($event.target.value))"
              class="weight-slider"
            />
            <input
              type="number" min="0" max="100" step="1"
              :value="weightPct(k)"
              @input="onWeightChange(k, Number($event.target.value))"
              class="weight-num ctrl-input"
            />
            <span class="weight-unit">%</span>
          </div>
        </div>

        <h3 class="sec-title">告警严重度权重</h3>
        <div class="severity-grid">
          <div v-for="level in SEVERITY_KEYS" :key="level" class="severity-row">
            <label>{{ SEVERITY_LABEL[level] }}</label>
            <input
              type="number" step="0.1" min="0" max="2"
              :value="editing.alarm_severity_weights[level] ?? 0"
              @input="onSeverityInput(level, $event)"
              class="ctrl-input"
            />
          </div>
        </div>
        <div class="hint">
          四个级别按"该级别告警发生时的扣分系数"配置, 取值 0-2 (0 = 该级别不扣分).
        </div>

        <h3 class="sec-title">
          评估范围
          <span class="sec-hint">控制哪些设备参与此规则下的健康度评估</span>
        </h3>
        <div class="scope-modes">
          <label class="radio-pill">
            <input type="radio" v-model="scopeMode" value="all" />
            全部参与 (默认)
          </label>
          <label class="radio-pill">
            <input type="radio" v-model="scopeMode" value="custom" />
            自定义白名单 ({{ editing.included_device_ids.length }} 已选)
          </label>
        </div>
        <div v-if="scopeMode === 'custom'" class="device-picker">
          <div class="device-picker-head">
            <span class="picker-stat">
              共 {{ supportedDevices.length }} 台 (active 驱动支持) / 已选 {{ editing.included_device_ids.length }}
            </span>
            <button class="ctrl ctrl-sm" @click="selectAllSupported">全选</button>
            <button class="ctrl ctrl-sm" @click="clearAllSupported">清空</button>
          </div>
          <div v-if="!supportedDevices.length" class="hint" style="padding: 12px">
            当前规则 scope 下无 active 驱动支持的设备 (检查关联系统的网关是否启用驱动)
          </div>
          <div v-else class="dev-type-groups">
            <div v-for="grp in devicesByType" :key="grp.type" class="dev-type-group">
              <div class="dev-type-head" @click="toggleDeviceTypeGroup(grp.type)">
                <span class="param-type-toggle">{{ expandedDeviceTypes[grp.type] ? '▼' : '▶' }}</span>
                <span class="dev-type-name">{{ grp.type }}</span>
                <span class="param-type-stat">{{ grp.selectedCount }} / {{ grp.devices.length }} 已选</span>
                <button class="ctrl ctrl-xs dev-type-allbtn" @click.stop="toggleAllInType(grp.type)">
                  {{ grp.allSelected ? '取消全选' : '全选此类' }}
                </button>
              </div>
              <div v-if="expandedDeviceTypes[grp.type]" class="dev-type-body">
                <label v-for="d in grp.devices" :key="d.id"
                       class="device-chip" :class="{ selected: isDeviceSelected(d.id) }">
                  <input type="checkbox" :checked="isDeviceSelected(d.id)" @change="toggleDevice(d.id)" />
                  <span class="dev-name">{{ d.name }}</span>
                </label>
              </div>
            </div>
          </div>
        </div>

        <h3 class="sec-title">
          参与算分的告警类型
          <span class="sec-hint">勾选哪些告警代码计入算分; 全不勾 = 全部告警都算 (默认). 数据源 = 当前项目内 active 驱动的告警字典 (动态)</span>
        </h3>
        <div v-if="alarmCodesLoading" class="hint">加载告警字典中...</div>
        <div v-else-if="!editing?.id" class="hint">先保存规则后才能配置白名单</div>
        <div v-else class="param-types">
          <div v-for="cat in CATEGORIES" :key="cat" class="param-type">
            <div class="param-type-head" @click="toggleCategory(cat)">
              <span class="param-type-toggle">{{ expandedCategories[cat] ? '▼' : '▶' }}</span>
              <span class="param-type-name">
                <span :class="['cat-chip', 'cat-' + cat]">{{ CATEGORY_LABEL[cat] }}</span>
              </span>
              <span class="param-type-stat">
                {{ categorySelectedCount(cat) }} / {{ (alarmCodesByCategory[cat] || []).length }} 已选
              </span>
            </div>
            <div v-if="expandedCategories[cat]" class="param-rows">
              <div v-for="c in (alarmCodesByCategory[cat] || [])"
                   :key="alarmCodeKey(c)" class="param-row alarm-code-row">
                <input
                  type="checkbox"
                  :checked="isAlarmCodeIncluded(alarmCodeKey(c))"
                  @change="toggleAlarmCode(alarmCodeKey(c))"
                />
                <span class="param-name">
                  <code class="alarm-code-id">{{ c.code }}</code>
                  <span class="alarm-code-name">{{ c.name }}</span>
                  <span class="ver-chip">v{{ c.version }}</span>
                  <span :class="['src-chip', sourceClass(c.source)]" :title="'类别来源: ' + sourceLabel(c.source)">
                    {{ sourceLabel(c.source) }}
                  </span>
                </span>
              </div>
              <div v-if="!(alarmCodesByCategory[cat] || []).length" class="hint" style="padding: 8px 16px">
                该类别下暂无告警代码
              </div>
            </div>
          </div>
          <p class="hint" style="margin-top: 8px">
            告警代码 + 业务类别 在 <a href="/alarm-rule-templates" target="_blank">告警规则模板</a> 维护. 此处仅"勾选哪些计入算分".
          </p>
        </div>

        <h3 class="sec-title">
          实时预览
          <span class="sec-hint">配置改动自动算分; 可切换系统级聚合分 / 设备级明细</span>
        </h3>
        <div class="preview-mode-tabs">
          <label class="radio-pill">
            <input type="radio" v-model="previewMode" value="system" />
            系统级 (聚合分)
          </label>
          <label class="radio-pill">
            <input type="radio" v-model="previewMode" value="device" />
            设备级 (明细)
          </label>
        </div>
        <div class="preview-block">
          <!-- 系统级模式 -->
          <template v-if="previewMode === 'system'">
            <div class="form-row" style="max-width: 320px">
              <label>选择系统</label>
              <NfSelect
                v-model="previewSystemId"
                :options="systemOptions"
                placeholder="选系统看聚合分"
                @update:modelValue="runPreviewSystem"
              />
            </div>
            <div v-if="previewSystemLoading" class="preview-state">计算中…</div>
            <div v-else-if="previewSystemResult" class="preview-card">
              <div class="preview-score" :style="{ color: previewSystemResult.grade_color }">
                <span class="score-val">{{ previewSystemResult.score ?? '—' }}</span>
                <span class="score-grade">{{ previewSystemResult.grade ?? '' }}</span>
              </div>
              <div class="preview-meta">
                聚合 {{ previewSystemResult.aggregated_count }} 台 ·
                跳过跨频 {{ previewSystemResult.skipped_cross_band_combiner }} ·
                规则排除 {{ previewSystemResult.skipped_excluded_by_rule }} ·
                非加权类型 {{ previewSystemResult.skipped_non_weighted }}
              </div>
              <div v-if="previewSystemResult.devices?.length" class="device-contrib">
                <div class="contrib-title">设备贡献:</div>
                <div v-for="d in previewSystemResult.devices.slice(0, 8)" :key="d.device_id" class="contrib-row">
                  <span class="contrib-name">{{ getDeviceName(d.device_id) }}</span>
                  <span class="contrib-weight">权重 {{ d.weight }}</span>
                  <span class="contrib-score">{{ d.score }}</span>
                </div>
                <div v-if="previewSystemResult.devices.length > 8" class="hint">
                  +还有 {{ previewSystemResult.devices.length - 8 }} 台…
                </div>
              </div>
            </div>
            <div v-else class="preview-state hint">选系统后自动算分</div>
          </template>

          <!-- 设备级模式 -->
          <template v-else>
            <div class="form-row-2col" style="max-width: 640px">
              <div class="form-row">
                <label>设备类型</label>
                <NfSelect
                  v-model="previewDeviceTypeFilter"
                  :options="deviceTypeOptions"
                  @update:modelValue="onPreviewTypeChange"
                />
              </div>
              <div class="form-row">
                <label>选择设备 (受白名单 + 类型筛选)</label>
                <NfSelect
                  v-model="previewDeviceId"
                  :options="previewDeviceOptions"
                  placeholder="选一个设备"
                  @update:modelValue="runPreviewDevice"
                />
              </div>
            </div>
            <div v-if="previewDeviceLoading" class="preview-state">计算中…</div>
            <div v-else-if="previewDeviceResult" class="preview-card">
              <div class="preview-score" :style="{ color: previewDeviceResult.grade_color }">
                <span class="score-val">{{ previewDeviceResult.score ?? '—' }}</span>
                <span class="score-grade">{{ previewDeviceResult.grade ?? '' }}</span>
              </div>
              <div v-if="previewDeviceResult.is_cross_band_combiner" class="hint hint-info">
                跨频合路器: {{ previewDeviceResult.note }}
              </div>
              <div v-else class="preview-breakdown">
                <div v-for="dim in ['online','fault','performance','connectivity','environment']" :key="dim" class="bd-row">
                  <span class="bd-label">{{ WEIGHT_LABEL[dim] }}</span>
                  <div class="bd-bar"><div :style="{ width: (previewDeviceResult.breakdown[dim] || 0) + '%' }"></div></div>
                  <span class="bd-val">{{ previewDeviceResult.breakdown[dim] ?? 0 }}</span>
                </div>
              </div>
              <div v-if="previewDeviceResult.top_issues?.length" class="preview-issues">
                <div class="issues-title">扣分主因:</div>
                <ul>
                  <li v-for="it in previewDeviceResult.top_issues" :key="it.dim">
                    <b>{{ WEIGHT_LABEL[it.dim] || it.dim }}</b> 扣 {{ it.lost_points }} 分
                  </li>
                </ul>
              </div>
            </div>
            <div v-else class="preview-state hint">选设备后自动算分</div>
          </template>
        </div>

        <div class="hr-actions">
          <button class="ctrl ctrl-primary" :disabled="saving" @click="saveRule">
            {{ saving ? '保存中…' : (editing.id ? '保存修改' : '创建规则') }}
          </button>
          <button v-if="editing.id && editing.name !== 'default-global'"
                  class="ctrl ctrl-danger" @click="confirmDelete(editing)">删除规则</button>
          <button class="ctrl" @click="cancelEdit">取消</button>
          <span v-if="saveMsg" class="save-msg" :class="{ 'err': saveErr }">{{ saveMsg }}</span>
        </div>
      </section>

      <section v-else class="hr-editor hr-empty">
        请从左侧选择一条规则编辑, 或点 [+ 新建规则].
      </section>
    </div>

    <!-- 健康度说明抽屉 -->
    <Teleport to="body">
      <div v-if="docDrawerOpen" class="doc-mask" @click="docDrawerOpen = false">
        <aside class="doc-drawer" @click.stop>
          <header class="doc-head">
            <h3>健康度说明</h3>
            <button class="doc-close" @click="docDrawerOpen = false">×</button>
          </header>
          <div class="doc-body">
            <p class="doc-intro">
              健康度反映通信系统的整体可用性. 从设备到系统到项目, 逐层聚合得出 <b>0-100</b> 分数, 越接近 100 表示越健康.
            </p>

            <h4>一、设备健康度</h4>
            <p>每台设备的健康度由四个维度综合评估:</p>
            <table class="doc-table">
              <thead><tr><th style="width:80px">维度</th><th>含义</th></tr></thead>
              <tbody>
                <tr><td><b>在线</b></td><td>设备当前是否正常通信 (在线 / 离线), 离线则综合分直接计为 0</td></tr>
                <tr><td><b>故障</b></td><td>设备级硬故障 (掉电 / 模组故障 / 功放电压超限等) 的活跃告警</td></tr>
                <tr><td><b>性能</b></td><td>性能类告警 (驻波超限 / 输出功率偏 / ALC 等), 影响业务但不致命</td></tr>
                <tr><td><b>连通</b></td><td>连通类告警 (信道不通 / 回传中断 / 光口断开 / 离线等), 链路相关</td></tr>
                <tr><td><b>环境</b></td><td>环境类告警 (温度过高/过低 / 风扇 / 电压异常等), 工况环境相关</td></tr>
              </tbody>
            </table>
            <pre class="doc-formula">设备评分 = 100 × 在线 × ( 故障得分 × 故障权重
                              + 性能得分 × 性能权重
                              + 连通得分 × 连通权重
                              + 环境得分 × 环境权重 )</pre>
            <p>关键规则:</p>
            <ul>
              <li>设备<b>离线</b>时, 综合得分直接计为 <b>0</b> (在线是乘性基础门槛)</li>
              <li>设备<b>在线</b>时, 4 类业务类别按用户配置的权重加权, 得到 0-100 之间的综合得分</li>
              <li>每类得分基于该类内活跃告警的严重度累计扣分, 无告警则该类满分</li>
              <li>用户可在"维度权重"区段调整四类的重要性, 拖动滑块自动等比分摊, 合计始终保持 100%</li>
            </ul>

            <h4>二、告警严重度权重</h4>
            <p>告警按严重程度分为四级, 每级有独立的扣分权重 (取值 0-2, 数值越大扣分越多):</p>
            <table class="doc-table">
              <thead><tr><th style="width:80px">级别</th><th>典型场景</th></tr></thead>
              <tbody>
                <tr><td><b>严重</b></td><td>设备掉电 / 联网中断等致命故障</td></tr>
                <tr><td><b>高</b></td><td>功放电压超限 / 驻波超限 / 过温等需立即处理的故障</td></tr>
                <tr><td><b>中</b></td><td>发射功率偏低等影响业务但不致命的异常</td></tr>
                <tr><td><b>低</b></td><td>性能轻度异常, 仅供观察</td></tr>
              </tbody>
            </table>
            <p>典型场景: 安全关键业务可将"中""低"权重调高, 让轻微问题也及时暴露; 一般运维场景保持默认即可.</p>

            <h4>三、系统健康度</h4>
            <p>一个系统下挂多台设备 (信道机 / 近端机 / 远端机等), 系统健康度按各类设备分数加权汇总:</p>
            <pre class="doc-formula">系统评分 = ( 远端机分数 × 0.5
            + 近端机分数 × 0.3
            + 信道机分数 × 0.2 )  ÷  加权设备总数</pre>
            <p>远端机权重最高, 反映其在信号覆盖效果上的关键作用.</p>

            <h4>四、项目健康度</h4>
            <p>项目含多个系统时, 项目健康度按各系统加权汇总:</p>
            <pre class="doc-formula">项目评分 = Σ( 系统评分 × 该系统远端机数 ) ÷ Σ 远端机数</pre>
            <p>下挂远端机数量越多的系统对项目分影响越大.</p>
            <p><b>跨频合路器</b>作为无源汇合器件, 不参与健康度评估, 在大屏角落独立显示其状态.</p>

            <h4>五、评级与告警</h4>
            <table class="doc-table">
              <thead><tr><th>分数</th><th>评级</th><th>颜色</th><th>系统行为</th></tr></thead>
              <tbody>
                <tr><td>≥ 90</td><td>优秀</td><td><span class="grade-dot" style="background:#22C55E"></span> 绿</td><td>正常</td></tr>
                <tr><td>75-89</td><td>良好</td><td><span class="grade-dot" style="background:#06B6D4"></span> 青</td><td>正常</td></tr>
                <tr><td>60-74</td><td>关注</td><td><span class="grade-dot" style="background:#EAB308"></span> 黄</td><td>顶部出现关注提示</td></tr>
                <tr><td>&lt; 60</td><td>异常</td><td><span class="grade-dot" style="background:#EF4444"></span> 红</td><td>自动生成一条项目级告警事件</td></tr>
              </tbody>
            </table>
            <p><b>降噪机制:</b> 同一对象连续跌落 (如分数从 70 跌到 50) 在 5 分钟内不会重复告警, 避免告警风暴.</p>

            <h4>六、规则覆盖优先级</h4>
            <p>当一台设备被多条规则覆盖时, 按以下优先级取最具体的规则生效:</p>
            <pre class="doc-formula">绑定该设备所属系统的规则  ﹥  全局规则</pre>
            <p>例如: 某设备所属系统已配置 "350M 系统规则", 同时存在全局规则, 实际算分使用 "350M 系统规则".</p>
            <p>全局规则是兜底, 系统规则可针对不同业务场景 (例如不同频段) 单独配置.</p>

            <h4>七、评估范围</h4>
            <p>每条规则可通过"评估范围"指定参与评估的设备列表 (按类型筛选 + 多选). 留空表示该规则下所有设备都参与评估.</p>
            <p>典型用法:</p>
            <ul>
              <li><b>试运行:</b> 创建试验规则仅勾选 1-2 台设备验证新权重, 不影响其他设备的现有评分</li>
              <li><b>重点覆盖:</b> 仅对关键链路设备 (如核心远端机) 启用更严格的评分规则</li>
            </ul>

            <h4>八、参与算分的告警类型</h4>
            <p>每条健康度规则可以指定<b>哪些告警代码计入算分</b>. 这一段把 “评什么” 和 “评得多严” 分开:</p>
            <table class="doc-table">
              <thead><tr><th style="width:120px">配置位置</th><th>负责的事</th></tr></thead>
              <tbody>
                <tr><td><b>告警规则模板</b></td><td>告警代码字典本身 (代码、名称、业务类别、严重度); 参数告警的实时门限 / 绑定关系</td></tr>
                <tr><td><b>健康度规则 (本页)</b></td><td>勾选哪些告警代码参与本规则的算分; 各业务类别的权重 + 严重度权重</td></tr>
              </tbody>
            </table>
            <p><b>勾选策略:</b></p>
            <ul>
              <li><b>全不勾</b> (默认): 所有告警都计入算分, 推荐多数场景使用</li>
              <li><b>勾选指定:</b> 只算选中的告警代码, 其余忽略 (白名单); 适合 “先看核心几条” 的精细化场景</li>
            </ul>
            <p>告警代码与业务类别在<b>告警规则模板</b>页面维护, 本页只做 “勾选”. 改动告警代码字典的归类会立刻影响本页分组显示.</p>
          </div>
        </aside>
      </div>
    </Teleport>

    <!-- G-027 D: 统一确认弹窗 (替换原生 confirm/alert) -->
    <NfConfirm
      v-model:visible="confirmDialog.visible"
      :title="confirmDialog.title"
      :message="confirmDialog.message"
      :confirm-text="confirmDialog.confirmText"
      @confirm="onConfirmYes"
      @cancel="onConfirmNo"
    />
  </PageLayout>
</template>

<script setup>
import { ref, computed, onMounted, watch, reactive } from 'vue'
import { api } from '../api'
import { useProjectStore } from '../stores/project'
import PageLayout from '../components/PageLayout.vue'
import NfSelect from '../components/NfSelect.vue'
import NfConfirm from '../components/NfConfirm.vue'

const projectStore = useProjectStore()

// 2+3 E (2026-05-11): 维度从 4 (online/alarm/param/link) 改成 4 类业务类别加权
// online 不进滑块 (它是基础门槛, 离线直接 0), 但预览 breakdown 仍显示
const WEIGHT_KEYS = ['fault', 'performance', 'connectivity', 'environment']
const WEIGHT_LABEL = {
  online: '在线',
  fault: '故障',
  performance: '性能',
  connectivity: '连通',
  environment: '环境',
}
const SEVERITY_KEYS = ['critical', 'high', 'medium', 'low']
const SEVERITY_LABEL = { critical: '严重', high: '高', medium: '中', low: '低' }

const scopeOptions = [
  { value: 'global', label: '全局 (所有系统)' },
  { value: 'system', label: '按系统' },
]

// ── state ──
const rules = ref([])
const editing = ref(null)
const devices = ref([])
const systems = ref([])
const scopeMode = ref('all')
const deviceTypeFilter = ref('')
const docDrawerOpen = ref(false)

// 2+3 D (2026-05-11): 参与算分的告警类型 (按 4 类业务类别分组, 拉全局 alarm_codes)
const CATEGORIES = ['fault', 'performance', 'connectivity', 'environment']
const CATEGORY_LABEL = { fault: '故障', performance: '性能', connectivity: '连通', environment: '环境' }
const allAlarmCodes = ref([])                  // 全局告警字典 [{code, name, category, level, ...}]
const expandedCategories = ref({})              // {[cat]: true} 折叠状态

// G-029: 合并 实时预览 - 系统级 / 设备级 为单一区块, mode 切换
const previewMode = ref('system')
const previewSystemId = ref('')
const previewSystemResult = ref(null)
const previewSystemLoading = ref(false)

const previewDeviceId = ref('')
const previewDeviceTypeFilter = ref('')
const previewDeviceResult = ref(null)
const previewDeviceLoading = ref(false)

const saving = ref(false)
const saveMsg = ref('')
const saveErr = ref(false)

// 问题 4: 标记本次会话内"新建"的规则, 取消时自动删除
const isNewRule = ref(false)

// ── computed ──
const systemOptions = computed(() =>
  systems.value.map(s => ({ value: s.id, label: s.name })),
)
const deviceTypeOptions = computed(() => {
  const types = new Set(devices.value.map(d => d.product_type).filter(Boolean))
  return [{ value: '', label: '— 全部类型 —' }, ...Array.from(types).map(t => ({ value: t, label: t }))]
})
const filteredDevices = computed(() => {
  if (!deviceTypeFilter.value) return devices.value
  return devices.value.filter(d => d.product_type === deviceTypeFilter.value)
})
const filteredSelectedCount = computed(() => {
  if (!editing.value) return 0
  const idsSet = new Set(editing.value.included_device_ids || [])
  return filteredDevices.value.filter(d => idsSet.has(d.id)).length
})

// G-029 Bugfix 2: 评估范围限定 active 驱动支持的 device_type, 按类型分组折叠
const supportedDevices = computed(() => {
  if (!supportedDeviceTypes.value.length) return []
  const supportedSet = new Set(supportedDeviceTypes.value)
  return (devices.value || []).filter(d => d.product_type && supportedSet.has(d.product_type))
})

const expandedDeviceTypes = ref({})

const devicesByType = computed(() => {
  const includedSet = new Set(editing.value?.included_device_ids || [])
  const byType = {}
  for (const d of supportedDevices.value) {
    const t = d.product_type
    if (!byType[t]) byType[t] = []
    byType[t].push(d)
  }
  // 默认全部展开 (首次访问)
  for (const t of Object.keys(byType)) {
    if (!(t in expandedDeviceTypes.value)) expandedDeviceTypes.value[t] = true
  }
  return Object.entries(byType).map(([type, devs]) => {
    const sorted = devs.slice().sort((a, b) => (a.name || '').localeCompare(b.name || ''))
    const selectedCount = sorted.filter(d => includedSet.has(d.id)).length
    return {
      type,
      devices: sorted,
      selectedCount,
      allSelected: sorted.length > 0 && selectedCount === sorted.length,
    }
  }).sort((a, b) => a.type.localeCompare(b.type))
})

function toggleDeviceTypeGroup(t) {
  expandedDeviceTypes.value[t] = !expandedDeviceTypes.value[t]
}

function toggleAllInType(t) {
  if (!editing.value) return
  const grp = devicesByType.value.find(g => g.type === t)
  if (!grp) return
  const idsSet = new Set(editing.value.included_device_ids || [])
  if (grp.allSelected) {
    grp.devices.forEach(d => idsSet.delete(d.id))
  } else {
    grp.devices.forEach(d => idsSet.add(d.id))
  }
  editing.value.included_device_ids = [...idsSet]
  schedulePreview()
}

function selectAllSupported() {
  if (!editing.value) return
  editing.value.included_device_ids = supportedDevices.value.map(d => d.id)
  schedulePreview()
}
function clearAllSupported() {
  if (!editing.value) return
  editing.value.included_device_ids = []
  schedulePreview()
}
const previewDeviceOptions = computed(() => {
  if (!editing.value) return []
  const idsSet = new Set(editing.value.included_device_ids || [])
  let pool = (idsSet.size > 0) ? devices.value.filter(d => idsSet.has(d.id)) : devices.value
  if (previewDeviceTypeFilter.value) {
    pool = pool.filter(d => d.product_type === previewDeviceTypeFilter.value)
  }
  return pool.map(d => ({ value: d.id, label: d.name }))
})

function onPreviewTypeChange() {
  // 切换类型时清空设备选择, 避免残留无效 device_id
  previewDeviceId.value = ''
  previewDeviceResult.value = null
}

function getDeviceName(id) {
  const d = devices.value.find(x => x.id === id)
  return d ? d.name : `#${id}`
}

// G-029 (2026-05-20): 参与算分告警类型 — 改为动态联动 active driver_version 的 driver_alarm_codes
// 数据源: /api/health-rules/<rid>/applicable-alarm-codes (按 category 桶分组)
// 元素 key: "v{driver_version_id}:{code}" (二元组), 跟 alarms.driver_version_id + alarm_type 精准匹配
const applicableAlarmGroups = ref({ fault: [], performance: [], connectivity: [], environment: [] })
const alarmCodesLoading = ref(false)

function alarmCodeKey(item) { return `v${item.driver_version_id}:${item.code}` }

const alarmCodesByCategory = computed(() => applicableAlarmGroups.value)

// G-029 Bugfix 2: scope 内 active 驱动覆盖的设备类型 (中文 name 集合, 用于 device picker 过滤)
const supportedDeviceTypes = ref([])

async function loadApplicableAlarmCodes() {
  if (!editing.value?.id) {
    applicableAlarmGroups.value = { fault: [], performance: [], connectivity: [], environment: [] }
    supportedDeviceTypes.value = []
    return
  }
  alarmCodesLoading.value = true
  try {
    // G-029 Bugfix 3: 用 projectStore.currentProjectId (localStorage key=netflex_project_id)
    const pid = projectStore.currentProjectId
    const url = pid
      ? `/api/health-rules/${editing.value.id}/applicable-alarm-codes?project_id=${pid}`
      : `/api/health-rules/${editing.value.id}/applicable-alarm-codes`
    const data = await api.get(url)
    applicableAlarmGroups.value = data.groups || { fault: [], performance: [], connectivity: [], environment: [] }
    supportedDeviceTypes.value = data.supported_device_types || []
  } catch (e) {
    console.warn('loadApplicableAlarmCodes', e)
    applicableAlarmGroups.value = { fault: [], performance: [], connectivity: [], environment: [] }
    supportedDeviceTypes.value = []
  } finally { alarmCodesLoading.value = false }
}

function toggleCategory(cat) {
  expandedCategories.value[cat] = !expandedCategories.value[cat]
}

function isAlarmCodeIncluded(key) {
  if (!editing.value) return false
  const arr = editing.value.included_alarm_codes
  return Array.isArray(arr) && arr.includes(key)
}

function toggleAlarmCode(key) {
  if (!editing.value) return
  if (!Array.isArray(editing.value.included_alarm_codes)) {
    editing.value.included_alarm_codes = []
  }
  const arr = editing.value.included_alarm_codes
  const idx = arr.indexOf(key)
  if (idx >= 0) arr.splice(idx, 1)
  else arr.push(key)
  schedulePreview()
}

function categorySelectedCount(cat) {
  if (!editing.value || !Array.isArray(editing.value.included_alarm_codes)) return 0
  const keys = (applicableAlarmGroups.value[cat] || []).map(alarmCodeKey)
  const set = new Set(editing.value.included_alarm_codes)
  return keys.filter(k => set.has(k)).length
}

function sourceLabel(source) {
  return { template: '模板', driver_default: '驱动默认', default: '默认' }[source] || ''
}
function sourceClass(source) {
  return 'src-' + (source || 'default')
}
// G-029: weightPct 改为读 weightDisplayPct (校正后总和严格 = 100)
function weightPct(k) {
  return weightDisplayPct.value[k] || 0
}
const weightsSumPct = computed(() =>
  WEIGHT_KEYS.reduce((s, k) => s + weightPct(k), 0),
)

function scopeBadgeLabel(r) {
  if (r.scope_type === 'global') return '全局'
  if (r.scope_type === 'system') {
    const s = systems.value.find(x => x.id === r.scope_id)
    return `系统 · ${s ? s.name : ('#' + (r.scope_id ?? '?'))}`
  }
  return r.scope_type
}

// ── 数据加载 ──
async function loadRules() {
  const data = await api.get('/api/health-rules')
  rules.value = data.items || []
  // G-029: 告警字典改为按 rule scope 动态拉 (selectRule 触发), 不再 mounted 一次拉全局
  if (!editing.value && rules.value.length > 0) selectRule(rules.value[0])
}
async function loadDevices() {
  try {
    const data = await api.get('/api/devices')
    devices.value = ((data.items || data || []) || []).filter(d => d && d.id)
  } catch (e) { console.warn('loadDevices', e) }
}
async function loadSystems() {
  try {
    const data = await api.get('/api/systems')
    systems.value = data.items || data || []
  } catch (e) { console.warn('loadSystems', e) }
}

// ── 选规则 ──
function selectRule(r) {
  isNewRule.value = false  // 切换到现有规则: 取消草稿标记 (除非紧接 createDraft 显式 set)
  editing.value = {
    id: r.id,
    name: r.name,
    scope_type: r.scope_type === 'product_type' ? 'global' : r.scope_type,  // 老 product_type 规则降级显示为 global
    scope_id: r.scope_id,
    weights: { ...(r.weights || {}) },
    alarm_severity_weights: { ...(r.alarm_severity_weights || {}) },
    // 2+3 D: included_alarm_codes 取代旧 param_thresholds
    included_alarm_codes: [...(r.included_alarm_codes || [])],
    included_device_ids: [...(r.included_device_ids || [])],
    version: r.version,
  }
  scopeMode.value = editing.value.included_device_ids.length > 0 ? 'custom' : 'all'
  saveMsg.value = ''
  saveErr.value = false
  previewSystemResult.value = null
  previewDeviceResult.value = null
  // G-029: 按 rule scope 拉适用 driver_alarm_codes (替代 mounted 一次性拉全局字典)
  loadApplicableAlarmCodes()
  if (previewSystemId.value) runPreviewSystem()
  if (previewDeviceId.value) runPreviewDevice()
}

// 问题 4: eager create — 立即 POST 创建草稿, 用户改完点保存确认 / 点取消则删除
async function createDraft() {
  saveMsg.value = ''
  saveErr.value = false
  const ts = new Date().toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' })
  try {
    const r = await api.post('/api/health-rules', {
      name: `新规则 ${ts}`,
      scope_type: 'global',
      scope_id: null,
      // 2+3 E: 4 类业务类别权重 (和 = 1.0); 严重度 4 级
      weights: { fault: 0.40, performance: 0.25, connectivity: 0.20, environment: 0.15 },
      alarm_severity_weights: { critical: 1.0, high: 0.7, medium: 0.4, low: 0.2 },
      included_alarm_codes: [],
      included_device_ids: [],
    })
    await loadRules()
    selectRule(r)
    isNewRule.value = true  // 标记本次新建, 取消时自动 DELETE
  } catch (e) {
    saveMsg.value = e?.message || '创建失败'
    saveErr.value = true
  }
}

// G-027 D: 用 NfConfirm 替换原生 confirm/alert (规范: NetFlex CLAUDE.md 禁止原生)
const confirmDialog = reactive({
  visible: false,
  title: '确认操作',
  message: '',
  confirmText: '确定',
  _resolve: null,
})

function askConfirm(message, { title = '确认操作', confirmText = '确定' } = {}) {
  confirmDialog.title = title
  confirmDialog.message = message
  confirmDialog.confirmText = confirmText
  confirmDialog.visible = true
  return new Promise(resolve => { confirmDialog._resolve = resolve })
}

function onConfirmYes() {
  if (confirmDialog._resolve) confirmDialog._resolve(true)
  confirmDialog._resolve = null
}

function onConfirmNo() {
  if (confirmDialog._resolve) confirmDialog._resolve(false)
  confirmDialog._resolve = null
}

async function cancelEdit() {
  if (isNewRule.value && editing.value?.id) {
    const ok = await askConfirm(
      `本次新建的规则 "${editing.value.name}" 将被删除, 是否继续?`,
      { title: '取消并删除草稿', confirmText: '删除' },
    )
    if (!ok) return
    try {
      await api.delete(`/api/health-rules/${editing.value.id}`)
    } catch (e) {
      // 404 (已删) 视为成功, 其他错才报
      if (e?.status !== 404) {
        saveMsg.value = e?.message || '删除失败'
        saveErr.value = true
        return
      }
    }
    await loadRules()
  }
  isNewRule.value = false
  editing.value = null
}

function onScopeChange(newScope) {
  if (newScope === 'global') editing.value.scope_id = null
  else editing.value.scope_id = null
  // G-029: scope 变更后重新拉告警字典
  loadApplicableAlarmCodes()
}

// G-029: scope_id 变化时 (system 选择变了) 也重新拉
watch(() => editing.value?.scope_id, () => { if (editing.value?.id) loadApplicableAlarmCodes() })

// ── 权重联动 (G-029: 重写为 remaining ratio fill, 修旧 diff-based 算法 round 累积 bug) ──
// 数学保证: 4 维浮点 sum 始终 = 1.0 (UI round 后偶尔 ±1, 用 weightDisplayPct 吸收偏到最大那个)
// G-029 Bugfix 1: 当 others 全 0 (例: 某维度曾拖到 100%), 不再平均分, 按默认权重比例分配
const _DEFAULT_WEIGHTS_RATIO = { fault: 0.40, performance: 0.25, connectivity: 0.20, environment: 0.15 }

function onWeightChange(changedKey, newPct) {
  if (!editing.value) return
  const newVal = Math.max(0, Math.min(100, Number(newPct) || 0))
  editing.value.weights[changedKey] = newVal / 100
  const others = WEIGHT_KEYS.filter(k => k !== changedKey)
  const remainingFraction = (100 - newVal) / 100
  const othersSum = others.reduce((s, k) => s + (editing.value.weights[k] || 0), 0)
  if (othersSum <= 0) {
    // Bugfix 1: fallback 到默认 weights 比例 (恢复 "约定权重" 语义), 不再均分
    const defaultOthersSum = others.reduce((s, k) => s + (_DEFAULT_WEIGHTS_RATIO[k] || 0), 0)
    if (defaultOthersSum > 0) {
      others.forEach(k => {
        editing.value.weights[k] = ((_DEFAULT_WEIGHTS_RATIO[k] || 0) / defaultOthersSum) * remainingFraction
      })
    } else {
      // 最后兜底: 平均 (理论上不会到这, 因为 _DEFAULT_WEIGHTS_RATIO sum > 0)
      const share = remainingFraction / others.length
      others.forEach(k => { editing.value.weights[k] = share })
    }
  } else {
    const scale = remainingFraction / othersSum
    others.forEach(k => { editing.value.weights[k] = (editing.value.weights[k] || 0) * scale })
  }
  schedulePreview()
}

// 显示用 round + 校正: 把 round 偏差吸收到当前最大那个 key, 保证 sum 始终 = 100
const weightDisplayPct = computed(() => {
  if (!editing.value?.weights) return { fault: 0, performance: 0, connectivity: 0, environment: 0 }
  const raw = {}
  let sum = 0
  WEIGHT_KEYS.forEach(k => {
    raw[k] = Math.round((editing.value.weights[k] || 0) * 100)
    sum += raw[k]
  })
  const delta = 100 - sum
  if (delta !== 0) {
    // 偏 +/-1/2: 加到当前最大值的 key 上 (避免 显示 99/101)
    let maxKey = WEIGHT_KEYS[0]
    WEIGHT_KEYS.forEach(k => { if (raw[k] > raw[maxKey]) maxKey = k })
    raw[maxKey] = Math.max(0, Math.min(100, raw[maxKey] + delta))
  }
  return raw
})

function onSeverityInput(level, e) {
  const v = Number(e.target.value)
  editing.value.alarm_severity_weights[level] = isNaN(v) ? 0 : Math.max(0, Math.min(2, v))
  schedulePreview()
}

// ── 设备白名单 ──
function isDeviceSelected(id) { return editing.value?.included_device_ids?.includes(id) }
function toggleDevice(id) {
  if (!editing.value) return
  const arr = editing.value.included_device_ids
  const idx = arr.indexOf(id)
  if (idx >= 0) arr.splice(idx, 1)
  else arr.push(id)
  schedulePreview()
}
function selectAllFiltered() {
  if (!editing.value) return
  const set = new Set(editing.value.included_device_ids)
  filteredDevices.value.forEach(d => set.add(d.id))
  editing.value.included_device_ids = Array.from(set)
  schedulePreview()
}
function clearAllFiltered() {
  if (!editing.value) return
  const filteredIds = new Set(filteredDevices.value.map(d => d.id))
  editing.value.included_device_ids = editing.value.included_device_ids.filter(id => !filteredIds.has(id))
  schedulePreview()
}

watch(scopeMode, (v) => {
  if (v === 'all' && editing.value) editing.value.included_device_ids = []
})

// ── 预览 ──
let previewTimer = null
function schedulePreview() {
  clearTimeout(previewTimer)
  previewTimer = setTimeout(() => {
    if (previewSystemId.value) runPreviewSystem()
    if (previewDeviceId.value) runPreviewDevice()
  }, 300)
}

async function runPreviewSystem() {
  if (!previewSystemId.value || !editing.value) { previewSystemResult.value = null; return }
  previewSystemLoading.value = true
  try {
    previewSystemResult.value = await api.post('/api/health-rules/preview', {
      scope: 'system',
      system_id: previewSystemId.value,
      weights: editing.value.weights,
      alarm_severity_weights: editing.value.alarm_severity_weights,
      included_device_ids: editing.value.included_device_ids,
    })
  } catch (e) {
    previewSystemResult.value = null
    console.warn('preview-system', e)
  } finally { previewSystemLoading.value = false }
}

async function runPreviewDevice() {
  if (!previewDeviceId.value || !editing.value) { previewDeviceResult.value = null; return }
  previewDeviceLoading.value = true
  try {
    previewDeviceResult.value = await api.post('/api/health-rules/preview', {
      scope: 'device',
      device_id: previewDeviceId.value,
      weights: editing.value.weights,
      alarm_severity_weights: editing.value.alarm_severity_weights,
      included_device_ids: editing.value.included_device_ids,
    })
  } catch (e) {
    previewDeviceResult.value = null
    console.warn('preview-device', e)
  } finally { previewDeviceLoading.value = false }
}

// ── 保存/删除 ──
async function saveRule() {
  if (!editing.value.name?.trim()) { saveMsg.value = '名称不能为空'; saveErr.value = true; return }
  if (editing.value.scope_type === 'system' && !editing.value.scope_id) {
    saveMsg.value = '作用域=按系统时必须选绑定系统'; saveErr.value = true; return
  }
  saving.value = true; saveMsg.value = ''; saveErr.value = false
  try {
    const payload = {
      name: editing.value.name,
      scope_type: editing.value.scope_type,
      scope_id: editing.value.scope_id,
      weights: editing.value.weights,
      alarm_severity_weights: editing.value.alarm_severity_weights,
      included_alarm_codes: editing.value.included_alarm_codes || [],
      included_device_ids: scopeMode.value === 'custom' ? editing.value.included_device_ids : [],
    }
    const r = editing.value.id
      ? await api.put(`/api/health-rules/${editing.value.id}`, payload)
      : await api.post('/api/health-rules', payload)
    saveMsg.value = `已保存 (v${r.version})`
    isNewRule.value = false  // 草稿转正
    await loadRules()
    selectRule(r)
  } catch (e) {
    saveMsg.value = e?.message || '保存失败'; saveErr.value = true
  } finally { saving.value = false }
}

async function confirmDelete(rule) {
  if (rule.name === 'default-global') {
    saveMsg.value = 'default-global 是内置规则, 不允许删除'
    saveErr.value = true
    setTimeout(() => { if (saveMsg.value.startsWith('default-global')) { saveMsg.value = ''; saveErr.value = false } }, 3000)
    return
  }
  const ok = await askConfirm(`确定删除规则 "${rule.name}"?`, {
    title: '删除规则', confirmText: '删除',
  })
  if (!ok) return
  try {
    await api.delete(`/api/health-rules/${rule.id}`)
  } catch (e) {
    // 404 (已删) 视为成功, 其他错才报
    if (e?.status !== 404) {
      saveMsg.value = e?.message || '删除失败'
      saveErr.value = true
      return
    }
  }
  // 直接清空当前编辑状态 (不再调 cancelEdit, 避免 isNewRule 触发二次 DELETE → 404)
  if (editing.value?.id === rule.id) {
    editing.value = null
    isNewRule.value = false
  }
  await loadRules()
}

onMounted(() => {
  loadRules()
  loadDevices()
  loadSystems()
})
</script>

<style scoped>
/* 顶部 toolbar */
.hr-top { display: flex; align-items: center; justify-content: space-between; gap: 16px; }
.hr-title { margin: 0; font-size: 18px; font-weight: 600; }
.hr-top-actions { display: flex; gap: 8px; }

/* 主布局 — 撑满 PageLayout.pg-scroll 可用区 */
.hr-layout {
  display: grid;
  grid-template-columns: 300px 1fr;
  gap: 16px;
  height: 100%;
  min-height: 0;       /* grid item 关键: 允许子项 overflow */
}
.hr-list, .hr-editor {
  min-height: 0;        /* 同上 */
  overflow-y: auto;
}
.hr-list {
  background: var(--surface-elevated, #fafafa);
  border: 1px solid var(--border, #e5e7eb);
  border-radius: 8px;
  padding: 12px;
}
.hr-list-head { font-weight: 600; margin-bottom: 8px; display: flex; align-items: center; gap: 8px; }
.count-badge {
  background: var(--surface, #e5e7eb); color: var(--text-secondary, #6b7280);
  font-size: 11px; padding: 1px 6px; border-radius: 10px;
}
.hr-list-items { list-style: none; padding: 0; margin: 0; }
.hr-list-item {
  padding: 8px 10px; border-radius: 6px; cursor: pointer; margin-bottom: 4px;
  border: 1px solid transparent;
}
.hr-list-item:hover { background: rgba(99, 102, 241, 0.06); }
.hr-list-item.active { background: rgba(99, 102, 241, 0.12); border-color: rgba(99, 102, 241, 0.3); }
.hr-list-row { display: flex; align-items: center; justify-content: space-between; gap: 8px; }
.hr-list-name { font-weight: 500; font-size: 13px; display: flex; align-items: center; gap: 4px; }
.hr-builtin { color: #f59e0b; }
.hr-delete-btn {
  border: none; background: transparent; cursor: pointer; color: #9ca3af;
  font-size: 18px; line-height: 1; padding: 0 4px; border-radius: 4px;
}
.hr-delete-btn:hover { color: #ef4444; background: rgba(239, 68, 68, 0.1); }
.hr-list-meta { font-size: 11px; color: var(--text-secondary, #6b7280); display: flex; gap: 8px; margin-top: 4px; }
.badge-scope { background: rgba(99, 102, 241, 0.1); color: #6366f1; padding: 1px 6px; border-radius: 4px; }

.hr-editor {
  padding: 20px; background: var(--surface, #fff);
  border: 1px solid var(--border, #e5e7eb); border-radius: 8px;
}
.hr-editor.hr-empty { display: flex; align-items: center; justify-content: center; color: var(--text-secondary, #9ca3af); }

.sec-title {
  font-size: 14px; font-weight: 600; margin: 20px 0 10px;
  padding-bottom: 6px; border-bottom: 1px solid var(--border, #e5e7eb);
}
.sec-title:first-child { margin-top: 0; }
.sec-hint { font-weight: normal; font-size: 12px; color: var(--text-secondary, #9ca3af); margin-left: 8px; }
.hint-inline { font-size: 12px; color: var(--text-secondary, #9ca3af); padding-top: 8px; }
.form-row-3col { display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 16px; }
.form-row { display: flex; flex-direction: column; gap: 4px; }
.form-row label { font-size: 12px; color: var(--text-secondary, #6b7280); }

.ctrl-input {
  width: 100%; height: 38px; padding: 0 12px;
  border: 1px solid var(--border, #d1d5db); border-radius: 6px;
  background: var(--white, #fff); color: var(--text, #111827);
  font-size: 13px; outline: none; box-sizing: border-box;
  transition: border-color 0.15s;
}
.ctrl-input:focus { border-color: var(--accent, #6366f1); box-shadow: 0 0 0 3px rgba(99, 102, 241, 0.1); }

.weights-grid { display: flex; flex-direction: column; gap: 10px; }
.weight-row { display: grid; grid-template-columns: 60px 1fr 70px 20px; gap: 10px; align-items: center; }
.weight-label { font-size: 13px; }
.weight-slider { width: 100%; }
.weight-num { width: 70px; }
.weight-unit { color: var(--text-secondary, #9ca3af); font-size: 12px; }

.severity-grid { display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; }
.severity-row { display: flex; flex-direction: column; gap: 4px; }
.severity-row label { font-size: 12px; color: var(--text-secondary, #6b7280); }

.hint { font-size: 12px; color: var(--text-secondary, #9ca3af); margin-top: 6px; line-height: 1.5; }
.hint-info {
  color: #6366f1; background: rgba(99, 102, 241, 0.06);
  border-left: 3px solid #6366f1; padding: 8px 10px; border-radius: 4px;
}

.scope-modes { display: flex; gap: 12px; flex-wrap: wrap; }
.radio-pill {
  display: inline-flex; align-items: center; gap: 6px; padding: 6px 12px;
  border: 1px solid var(--border, #d1d5db); border-radius: 6px; cursor: pointer; font-size: 13px;
}
.device-picker {
  margin-top: 12px; background: var(--surface-elevated, #fafafa); border-radius: 8px; padding: 12px;
}
.device-picker-head { display: flex; align-items: center; gap: 12px; margin-bottom: 10px; flex-wrap: wrap; }
.picker-stat { font-size: 12px; color: var(--text-secondary, #6b7280); }
.ctrl-sm { height: 30px; padding: 0 10px; font-size: 12px; border-radius: 4px; border: 1px solid var(--border, #d1d5db); background: #fff; cursor: pointer; }
.ctrl-sm:hover { border-color: var(--accent, #6366f1); }
.device-grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(220px, 1fr)); gap: 6px; max-height: 280px; overflow-y: auto; }
.device-chip {
  display: flex; align-items: center; gap: 6px; padding: 6px 8px;
  background: var(--white, #fff); border: 1px solid var(--border, #e5e7eb); border-radius: 4px;
  font-size: 12px; cursor: pointer;
}
.device-chip:hover { background: rgba(99, 102, 241, 0.04); }
.device-chip.selected { background: rgba(99, 102, 241, 0.08); border-color: rgba(99, 102, 241, 0.3); }
.dev-name { flex: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.dev-type { color: var(--text-secondary, #9ca3af); font-size: 11px; }

.preview-block { background: var(--surface-elevated, #fafafa); border-radius: 8px; padding: 12px; }
.preview-state { text-align: center; padding: 16px; color: var(--text-secondary, #9ca3af); }
.preview-card { margin-top: 12px; }
.preview-score { font-size: 36px; font-weight: 700; display: flex; align-items: baseline; gap: 12px; margin-bottom: 12px; }
.score-grade { font-size: 16px; }
.preview-meta { font-size: 12px; color: var(--text-secondary, #6b7280); margin-bottom: 12px; }
.preview-breakdown { display: flex; flex-direction: column; gap: 6px; }
.bd-row { display: grid; grid-template-columns: 60px 1fr 60px; gap: 8px; align-items: center; font-size: 12px; }
.bd-bar { background: rgba(0, 0, 0, 0.06); height: 8px; border-radius: 4px; overflow: hidden; }
.bd-bar > div { height: 100%; background: #22c55e; transition: width 0.3s; }
.bd-val { font-weight: 600; text-align: right; }
.preview-issues { margin-top: 12px; padding: 10px; background: rgba(245, 158, 11, 0.06); border-radius: 6px; font-size: 12px; }
.issues-title { margin-bottom: 4px; color: #92400e; }
.preview-issues ul { margin: 0; padding-left: 18px; }

.device-contrib { margin-top: 10px; padding: 10px; background: var(--white, #fff); border-radius: 6px; }
.contrib-title { font-size: 12px; font-weight: 600; margin-bottom: 6px; }
.contrib-row { display: grid; grid-template-columns: 1fr auto auto; gap: 12px; font-size: 12px; padding: 2px 0; }
.contrib-name { color: var(--text, #111827); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }

/* 参与算分的参量与阈值 — 问题 3 */
.param-types { display: flex; flex-direction: column; gap: 10px; }
.param-type {
  border: 1px solid var(--border, #e5e7eb); border-radius: 6px; overflow: hidden;
}
.param-type-head {
  background: var(--surface-elevated, #fafafa); padding: 8px 12px;
  display: flex; align-items: center; gap: 10px; cursor: pointer; font-size: 13px;
  user-select: none;
}
.param-type-head:hover { background: rgba(99, 102, 241, 0.06); }
.param-type-toggle { color: var(--text-secondary, #6b7280); width: 12px; font-size: 11px; }
.param-type-name { flex: 1; font-weight: 500; }
.param-type-stat {
  background: rgba(99, 102, 241, 0.1); color: #6366f1;
  padding: 2px 8px; border-radius: 10px; font-size: 11px;
}
.param-rows { padding: 8px 12px 12px; }
.param-row {
  display: grid;
  grid-template-columns: 24px 1.6fr 1fr 1fr 1fr 1fr;
  gap: 8px; align-items: center; padding: 4px 0; font-size: 12px;
}
.param-row-head {
  font-size: 11px; color: var(--text-secondary, #6b7280);
  border-bottom: 1px solid var(--border, #e5e7eb); padding-bottom: 6px; margin-bottom: 4px;
}
.param-row input[type="checkbox"] { width: 16px; height: 16px; cursor: pointer; }
.param-name { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.param-unit {
  margin-left: 4px; padding: 1px 5px; background: rgba(99, 102, 241, 0.08);
  color: #6366f1; border-radius: 3px; font-size: 10px;
}
.ctrl-input-sm { height: 28px; padding: 0 8px; font-size: 12px; }
.ctrl-input-sm:disabled { background: var(--surface-elevated, #f5f5f5); color: var(--text-secondary, #9ca3af); cursor: not-allowed; }
.contrib-weight { color: var(--text-secondary, #9ca3af); }
.contrib-score { font-weight: 600; }

.hr-actions {
  display: flex; align-items: center; gap: 12px; margin-top: 24px; padding-top: 12px;
  border-top: 1px solid var(--border, #e5e7eb);
}
.ctrl-danger { background: #ef4444; color: #fff; border: none; padding: 8px 14px; border-radius: 6px; cursor: pointer; }
.ctrl-danger:hover { background: #dc2626; }
.save-msg { font-size: 12px; color: #22c55e; }
.save-msg.err { color: #ef4444; }

/* 健康度说明抽屉 */
.doc-mask {
  position: fixed; top: 0; left: 0; right: 0; bottom: 0;
  background: rgba(0, 0, 0, 0.35); z-index: 1000;
  display: flex; justify-content: flex-end;
}
.doc-drawer {
  width: min(540px, 100vw);
  height: 100vh;
  background: #fff;
  box-shadow: -4px 0 16px rgba(0, 0, 0, 0.12);
  display: flex; flex-direction: column;
}
.doc-head {
  padding: 16px 20px; border-bottom: 1px solid #e5e7eb;
  display: flex; align-items: center; justify-content: space-between;
}
.doc-head h3 { margin: 0; font-size: 16px; }
.doc-close {
  border: none; background: transparent; cursor: pointer;
  font-size: 22px; line-height: 1; color: #6b7280;
}
.doc-close:hover { color: #111827; }
.doc-body {
  padding: 16px 20px; overflow-y: auto; font-size: 13px; line-height: 1.7;
  flex: 1;
}
.doc-body h4 { margin: 20px 0 8px; font-size: 14px; color: #6366f1; border-left: 3px solid #6366f1; padding-left: 8px; }
.doc-body h4:first-of-type { margin-top: 0; }
.doc-body p { margin: 0 0 8px; }
.doc-body ul { padding-left: 20px; margin: 0 0 10px; }
.doc-body li { margin-bottom: 4px; }
.doc-intro { background: rgba(99, 102, 241, 0.06); border-radius: 6px; padding: 10px 12px; margin: 0 0 16px; font-size: 13px; line-height: 1.7; }
.doc-formula {
  background: #f9fafb; border: 1px solid #e5e7eb; border-radius: 6px;
  padding: 10px 12px; margin: 0 0 10px; font-family: 'JetBrains Mono', Consolas, monospace;
  font-size: 12px; line-height: 1.6; white-space: pre-wrap;
}
.doc-table { width: 100%; border-collapse: collapse; margin: 4px 0 12px; font-size: 12px; }
.doc-table th, .doc-table td { border: 1px solid #e5e7eb; padding: 6px 10px; text-align: left; }
.doc-table th { background: #f9fafb; font-weight: 600; }
.grade-dot { display: inline-block; width: 10px; height: 10px; border-radius: 50%; margin-right: 4px; vertical-align: middle; }

/* 2+3 D (2026-05-11): 告警类型勾选段 - 复用 .param-type / .param-row, 加 alarm chip */
.cat-chip {
  display: inline-block; padding: 2px 10px; font-size: 12px; font-weight: 500;
  border-radius: 9px; white-space: nowrap; vertical-align: middle;
}
.cat-chip.cat-fault { background: #fef2f2; color: #dc2626; }
.cat-chip.cat-performance { background: #faf5ff; color: #9333ea; }
.cat-chip.cat-connectivity { background: #eff6ff; color: #2563eb; }
.cat-chip.cat-environment { background: #f0fdf4; color: #16a34a; }
.alarm-code-row { grid-template-columns: 28px 1fr !important; padding: 6px 10px; }
.alarm-code-row code.alarm-code-id {
  display: inline-block; min-width: 50px; padding: 1px 8px; margin-right: 8px;
  background: var(--surface); border-radius: 3px; font-size: 11px; color: var(--text-2);
  font-family: var(--font-num);
}
.alarm-code-row .alarm-code-name { font-size: 13px; color: var(--text); }

/* G-029: 实时预览 mode 切换 */
.preview-mode-tabs { display: flex; gap: 8px; margin-bottom: 12px; }

/* G-029 Bugfix 2: 设备评估范围按类型分组 */
.dev-type-groups { display: flex; flex-direction: column; gap: 8px; padding: 8px 0; }
.dev-type-group { border: 1px solid var(--border-light); border-radius: 6px; overflow: hidden; }
.dev-type-head {
  display: flex; align-items: center; gap: 10px; padding: 8px 12px;
  background: var(--surface); cursor: pointer; user-select: none;
}
.dev-type-head:hover { background: var(--surface-hover, var(--surface)); }
.dev-type-name { flex: 1; font-weight: 500; color: var(--text); font-size: 13px; }
.dev-type-allbtn { padding: 2px 8px; font-size: 11px; }
.dev-type-body { padding: 8px 12px; display: flex; flex-wrap: wrap; gap: 6px; background: var(--white); }

/* G-029: 驱动版本 + category 来源标签 */
.ver-chip {
  display: inline-block; font-size: 11px; padding: 1px 6px; border-radius: 3px;
  background: var(--surface); color: var(--text-3); font-family: var(--font-num);
  margin-left: 4px;
}
.src-chip {
  display: inline-block; font-size: 10px; padding: 1px 6px; border-radius: 3px;
  margin-left: 4px; font-weight: 500;
}
.src-template { background: var(--accent-bg); color: var(--accent); }
.src-driver_default { background: rgba(245,158,11,0.12); color: #92400e; }
.src-default { background: var(--surface); color: var(--text-3); }
</style>
