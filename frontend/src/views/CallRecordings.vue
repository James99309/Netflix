<template>
  <div class="recordings-page">
    <!-- Page Header + Tab -->
    <div class="page-header">
      <h1 class="page-title">通话录音</h1>
      <div class="tab-bar">
        <button class="tab-btn" :class="{ active: tab === 'analysis' }" @click="tab = 'analysis'">
          <BarChart3 :size="16" />数据分析
        </button>
        <button class="tab-btn" :class="{ active: tab === 'list' }" @click="tab = 'list'">
          <ListIcon :size="16" />通话列表
        </button>
      </div>
    </div>

    <!-- ═════════════════════════════════════════════════════
         Tab 1: 数据分析
         ═════════════════════════════════════════════════════ -->
    <div v-show="tab === 'analysis'" class="tab-pane tab-pane-scroll">
      <!-- 周期切换器 + 系统下拉 (Sprint G) -->
      <div class="period-bar">
        <span class="period-label">统计周期</span>
        <div class="period-tabs">
          <button
            v-for="p in periodOptions"
            :key="p.key"
            class="period-tab"
            :class="{ active: period === p.key }"
            @click="setPeriod(p.key)"
          >{{ p.label }}</button>
        </div>
        <div v-if="period === 'custom'" class="custom-range">
          <input type="date" v-model="customFrom" class="filter-input" @change="loadAnalysis" />
          <span class="filter-sep">-</span>
          <input type="date" v-model="customTo" class="filter-input" @change="loadAnalysis" />
        </div>
        <div class="period-system">
          <span class="period-label">系统</span>
          <NfSelect v-model="analysisSystem" :options="systemOpts" placeholder="全部" compact @update:modelValue="loadAnalysis" />
        </div>
      </div>

      <!-- 概览卡 4 张 -->
      <div class="stat-grid">
        <div class="stat-card">
          <div class="stat-icon-wrap accent"><Phone :size="20" /></div>
          <div class="stat-body">
            <div class="stat-label">总通话数</div>
            <div class="stat-value font-num">{{ stats?.count ?? '—' }}</div>
          </div>
        </div>
        <div class="stat-card">
          <div class="stat-icon-wrap success"><Clock :size="20" /></div>
          <div class="stat-body">
            <div class="stat-label">总时长</div>
            <div class="stat-value font-num">{{ fmtDurationLong(stats?.duration_sec) }}</div>
          </div>
        </div>
        <div class="stat-card">
          <div class="stat-icon-wrap warning"><Radio :size="20" /></div>
          <div class="stat-body">
            <div class="stat-label">活跃设备</div>
            <div class="stat-value font-num">{{ stats?.active_devices ?? '—' }}</div>
          </div>
        </div>
        <div class="stat-card">
          <div class="stat-icon-wrap purple"><CheckCircle2 :size="20" /></div>
          <div class="stat-body">
            <div class="stat-label">平均通话时长</div>
            <div class="stat-value font-num">{{ fmtAvgDuration(stats?.avg_duration_sec) }}</div>
            <div class="stat-sub">仅统计 &gt; 0s 通话</div>
          </div>
        </div>
      </div>

      <!-- 第一行: 趋势 (占 2 列, line+bar 需要横向空间) + 类型饼 (1 列) -->
      <div class="chart-grid row-3-1-1">
        <div class="chart-card">
          <div class="chart-header">
            <div class="chart-title">通话趋势</div>
            <div class="chart-tabs">
              <button v-for="g in granularityOpts" :key="g.key"
                      class="mini-tab" :class="{ active: granularity === g.key }"
                      @click="granularity = g.key; loadTrend()">{{ g.label }}</button>
            </div>
          </div>
          <div class="chart-body">
            <v-chart v-if="trendOption" class="chart" :option="trendOption" autoresize />
            <div v-else class="chart-empty"><BarChart3 :size="28" /><span>暂无趋势数据</span></div>
          </div>
        </div>
        <div class="chart-card">
          <div class="chart-header"><div class="chart-title">通话类型分布</div></div>
          <div class="chart-body">
            <v-chart v-if="distributionOption" class="chart" :option="distributionOption" autoresize />
            <div v-else class="chart-empty"><PieChartIcon :size="28" /><span>暂无类型数据</span></div>
          </div>
        </div>
        <div class="chart-card">
          <div class="chart-header">
            <div class="chart-title">通话时长分布</div>
            <div class="chart-tabs">
              <button class="mini-tab" :class="{ active: durationMode === 'count' }" @click="durationMode = 'count'">数量</button>
              <button class="mini-tab" :class="{ active: durationMode === 'ratio' }" @click="durationMode = 'ratio'">占比</button>
            </div>
          </div>
          <div class="chart-body">
            <v-chart v-if="durationOption" class="chart" :option="durationOption" autoresize />
            <div v-else class="chart-empty"><BarChart3 :size="28" /><span>暂无时长数据</span></div>
          </div>
        </div>
      </div>

      <!-- 第二行: 设备 TOP10 + 人员 TOP10 -->
      <div class="chart-grid two-col">
        <div class="chart-card">
          <div class="chart-header">
            <div class="chart-title">设备 TOP10</div>
            <div class="chart-tabs">
              <button class="mini-tab" :class="{ active: topMetric === 'count' }" @click="topMetric = 'count'; loadTops()">按次数</button>
              <button class="mini-tab" :class="{ active: topMetric === 'duration' }" @click="topMetric = 'duration'; loadTops()">按时长</button>
            </div>
          </div>
          <div class="chart-body">
            <v-chart v-if="topDeviceOption" class="chart chart-tall" :option="topDeviceOption" autoresize />
            <div v-else class="chart-empty"><Radio :size="28" /><span>暂无设备数据</span></div>
          </div>
        </div>
        <div class="chart-card">
          <div class="chart-header"><div class="chart-title">人员 TOP10</div></div>
          <div class="chart-body">
            <v-chart v-if="topPersonOption" class="chart chart-tall" :option="topPersonOption" autoresize />
            <div v-else class="chart-empty"><Users :size="28" /><span>暂无人员数据</span></div>
          </div>
        </div>
      </div>
    </div>

    <!-- ═════════════════════════════════════════════════════
         Tab 2: 通话列表
         ═════════════════════════════════════════════════════ -->
    <PageLayout v-show="tab === 'list'" class="tab-pane">
      <template #top>
        <div class="filter-bar">
          <div class="filter-group">
            <span class="filter-label">日期</span>
            <input type="date" v-model="filterFrom" class="filter-input" />
            <span class="filter-sep">-</span>
            <input type="date" v-model="filterTo" class="filter-input" />
          </div>
          <div class="filter-group">
            <span class="filter-label">系统</span>
            <NfSelect v-model="filterSystem" :options="systemOpts" placeholder="全部" compact />
          </div>
          <div class="filter-group">
            <span class="filter-label">类型</span>
            <NfSelect v-model="filterCallType" :options="callTypeFilterOpts" placeholder="全部" compact />
          </div>
          <div class="filter-group">
            <span class="filter-label">人员</span>
            <NfSelect v-model="filterPersonnel" :options="personnelOpts" placeholder="全部" compact />
          </div>
          <div class="filter-group">
            <span class="filter-label">关键词</span>
            <input v-model="filterKeyword" class="filter-input" placeholder="文件名/编号/标签" />
          </div>
          <label class="toggle-row" :title="'信道机短按未实际通话产生的空录音'">
            <input type="checkbox" v-model="hideZeroDuration" @change="onHideZeroToggle" />
            <span>隐藏空录音 (0s)</span>
          </label>
          <div class="filter-divider"></div>
          <div class="filter-actions">
            <button class="btn-filter primary" @click="page = 1; loadList()">
              <Search :size="14" />查询
            </button>
            <button class="btn-filter secondary" @click="resetFilters">
              <RotateCcw :size="14" />重置
            </button>
          </div>
        </div>
      </template>

      <div class="data-table data-table-12col">
        <div class="table-header">
          <span>#</span>
          <span>类型</span>
          <span>呼叫方设备</span>
          <span>设备ID</span>
          <span>呼叫方</span>
          <span>部门</span>
          <span>被叫方</span>
          <span>信道机</span>
          <span>频率</span>
          <span>时隙</span>
          <span>时长</span>
          <span>开始时间</span>
          <span>结束时间</span>
          <span class="text-right">操作</span>
        </div>
        <div v-if="list.length === 0 && !loading" class="empty-state">
          <Mic :size="48" class="icon" />
          <p>暂无录音数据</p>
        </div>
        <div v-for="(r, idx) in list" :key="r.id" class="table-row">
          <div class="table-cell muted font-num">{{ (page - 1) * pageSize + idx + 1 }}</div>
          <div class="table-cell">
            <span class="type-tag" :class="callTypeCls[r.call_type_label]">{{ r.call_type_label }}</span>
          </div>
          <div class="table-cell">{{ r.device_name || r.device_code || '—' }}</div>
          <div class="table-cell muted font-num">{{ r.speaker_talkie_id != null ? r.speaker_talkie_id : '—' }}</div>
          <div class="table-cell muted">{{ r.personnel_name || '—' }}</div>
          <div class="table-cell muted">{{ r.speaker_department || '—' }}</div>
          <div class="table-cell muted">
            <!-- Sprint G: 被叫方按 call_type 解析: 全呼→全体, 私呼→人名(ID), 组呼→组ID -->
            <span v-if="r.call_type_label === '全呼'">全体</span>
            <template v-else-if="r.call_type_label === '私呼'">
              <span v-if="r.receiver_personnel_name">{{ r.receiver_personnel_name }}</span>
              <span v-else-if="r.receiver_device_name">{{ r.receiver_device_name }}</span>
              <span v-else-if="r.receiver_talkie_id != null" class="font-num">ID {{ r.receiver_talkie_id }}</span>
              <span v-else>—</span>
            </template>
            <template v-else-if="r.call_type_label === '组呼'">
              <span class="font-num">组 {{ r.receiver_talkie_id ?? '—' }}</span>
            </template>
            <span v-else>—</span>
          </div>
          <div class="table-cell muted" :title="r.channel_machine_code">{{ r.channel_machine_name || '—' }}</div>
          <div class="table-cell font-num">{{ r.frequency_mhz != null ? r.frequency_mhz + ' MHz' : '—' }}</div>
          <div class="table-cell font-num">{{ r.communication_timeslot != null ? '时隙 ' + r.communication_timeslot : '—' }}</div>
          <div class="table-cell font-num">{{ fmtDuration(r.duration) }}</div>
          <div class="table-cell muted font-num">{{ formatDate(r.start_time) }}</div>
          <div class="table-cell muted font-num">{{ formatDate(r.over_time) }}</div>
          <div class="table-cell table-actions">
            <button class="action-link" :disabled="!r.stream_url" @click="openPlayer(r)">播放</button>
            <button class="action-link" :disabled="!r.download_url" @click="doDownload(r)">下载</button>
            <button v-if="canDelete" class="action-link danger" @click="confirmDelete(r)">删除</button>
          </div>
        </div>
      </div>

      <template #bottom>
        <NfPagination
          :total="total"
          :page="page"
          :page-size="pageSize"
          @update:page="onPage"
          @update:page-size="onPageSize"
        />
      </template>
    </PageLayout>

    <!-- ═════════════════════════════════════════════════════
         播放抽屉 (right drawer)
         ═════════════════════════════════════════════════════ -->
    <div class="drawer-mask" v-if="playerVisible" @click.self="closePlayer">
      <div class="drawer-panel">
        <div class="drawer-header">
          <h3>录音 #{{ playing?.id }}</h3>
          <button class="btn-icon" @click="closePlayer"><X :size="18" /></button>
        </div>
        <div class="drawer-body">
          <div class="player-info">
            <div class="info-row"><span class="info-label">类型</span>
              <span class="type-tag" :class="callTypeCls[playing?.call_type_label]">{{ playing?.call_type_label }}</span>
            </div>
            <div class="info-row"><span class="info-label">呼叫方设备</span><span>{{ playing?.device_name || playing?.device_code || '—' }}<span class="cell-sub" v-if="playing?.speaker_talkie_id != null">  ID: {{ playing.speaker_talkie_id }}</span></span></div>
            <div class="info-row"><span class="info-label">呼叫方</span><span>{{ playing?.personnel_name || '—' }}<span class="cell-sub" v-if="playing?.speaker_department">  /  {{ playing.speaker_department }}</span></span></div>
            <div class="info-row" v-if="playing?.receiver_talkie_id != null">
              <span class="info-label">被叫方</span>
              <span>
                {{ playing?.receiver_device_name || '—' }}
                <span class="cell-sub" v-if="playing?.receiver_display !== '全体'">ID: {{ playing.receiver_talkie_id }}</span>
                <span v-if="playing?.receiver_personnel_name">  /  {{ playing.receiver_personnel_name }}<span v-if="playing?.receiver_department"> / {{ playing.receiver_department }}</span></span>
              </span>
            </div>
            <div class="info-row" v-if="playing?.channel_machine_name"><span class="info-label">信道机</span><span :title="playing?.channel_machine_code">{{ playing.channel_machine_name }}</span></div>
            <div class="info-row" v-if="playing?.frequency_mhz != null"><span class="info-label">频率</span><span class="font-num">{{ playing.frequency_mhz }} MHz</span></div>
            <div class="info-row" v-if="playing?.communication_timeslot != null"><span class="info-label">时隙</span><span class="font-num">{{ playing.communication_timeslot }}</span></div>
            <div class="info-row"><span class="info-label">时长</span><span class="font-num">{{ fmtDuration(playing?.duration) }}</span></div>
            <div class="info-row"><span class="info-label">开始时间</span><span class="font-num">{{ formatDate(playing?.start_time) }}</span></div>
            <div class="info-row"><span class="info-label">结束时间</span><span class="font-num">{{ formatDate(playing?.over_time) }}</span></div>
            <div class="info-row"><span class="info-label">文件</span><span class="ellipsis" :title="playing?.original_name">{{ playing?.original_name || '—' }}</span></div>
            <div class="info-row" v-if="playing?.file_size != null"><span class="info-label">大小</span><span class="font-num">{{ fmtSize(playing.file_size) }}</span></div>
          </div>
          <audio
            v-if="audioSrc"
            ref="audioRef"
            :src="audioSrc"
            controls
            preload="metadata"
            class="audio-player"
          />
          <div v-else class="audio-empty">
            <AlertCircle :size="20" />
            <span>无可播放的音频文件</span>
          </div>
          <div class="drawer-footer">
            <button class="btn-secondary" @click="closePlayer">关闭</button>
            <button class="btn-primary" :disabled="!playing?.download_url" @click="doDownload(playing)">
              <Download :size="14" />下载
            </button>
          </div>
        </div>
      </div>
    </div>

    <NfConfirm
      v-model:visible="deleteConfirmVisible"
      title="确认删除"
      :message="`确定删除录音 #${deletingRec?.id}？`"
      confirm-text="确定删除"
      @confirm="doDelete"
    />
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onBeforeUnmount, watch } from 'vue'
import { api } from '../api'
import { formatDate } from '../utils/formatDate'
import {
  BarChart3, ChevronLeft, ChevronRight, CheckCircle2, Clock, Download,
  Mic, Phone, PieChart as PieChartIcon, Radio, RotateCcw, Search,
  Users, X, AlertCircle, List as ListIcon,
} from 'lucide-vue-next'
import NfSelect from '../components/NfSelect.vue'
import NfConfirm from '../components/NfConfirm.vue'
import PageLayout from '../components/PageLayout.vue'
import NfPagination from '../components/NfPagination.vue'
import { useProjectStore } from '../stores/project'

// ECharts: 复用项目已引入的 echarts@6 + vue-echarts@8 (OverviewScreen 已 use 过, 这里再 use 一次幂等)
import { use } from 'echarts/core'
import { CanvasRenderer } from 'echarts/renderers'
import { BarChart, LineChart, PieChart } from 'echarts/charts'
import { GridComponent, TooltipComponent, LegendComponent } from 'echarts/components'
import VChart from 'vue-echarts'
use([CanvasRenderer, BarChart, LineChart, PieChart, GridComponent, TooltipComponent, LegendComponent])

const projectStore = useProjectStore()

// ───── Permissions ─────
const auth = computed(() => {
  try {
    return JSON.parse(localStorage.getItem('netflex_user') || '{}')
  } catch { return {} }
})
const canDelete = computed(() => (auth.value.permissions || []).includes('recording:delete'))

// ───── Tab ─────
const tab = ref('analysis')

// ───── 周期切换 (Tab 1) ─────
const periodOptions = [
  { key: 'today',  label: '今日' },
  { key: 'week',   label: '本周' },
  { key: 'month',  label: '本月' },
  { key: 'last30', label: '近30天' },
  { key: 'custom', label: '自定义' },
]
const period = ref('today')
const customFrom = ref('')
const customTo = ref('')

function periodRange() {
  // 返回 ISO date 字符串 (YYYY-MM-DD), 项目时区
  const now = new Date()
  const y = now.getFullYear(), m = now.getMonth(), d = now.getDate()
  const fmt = (dt) => `${dt.getFullYear()}-${String(dt.getMonth()+1).padStart(2,"0")}-${String(dt.getDate()).padStart(2,"0")}`
  if (period.value === 'today') {
    const t = fmt(new Date(y, m, d))
    return { from: t, to: t }
  }
  if (period.value === 'week') {
    // 周一为始
    const dow = now.getDay() || 7
    const start = new Date(y, m, d - (dow - 1))
    return { from: fmt(start), to: fmt(new Date(y, m, d)) }
  }
  if (period.value === 'month') {
    return { from: fmt(new Date(y, m, 1)), to: fmt(new Date(y, m, d)) }
  }
  if (period.value === 'last30') {
    return { from: fmt(new Date(y, m, d - 29)), to: fmt(new Date(y, m, d)) }
  }
  // custom
  return { from: customFrom.value || '', to: customTo.value || '' }
}

function setPeriod(k) {
  period.value = k
  if (k !== 'custom') loadAnalysis()
  else if (customFrom.value && customTo.value) loadAnalysis()
}

// ───── 趋势粒度 ─────
const granularityOpts = [
  { key: 'day',   label: '日' },
  { key: 'week',  label: '周' },
  { key: 'month', label: '月' },
]
const granularity = ref('day')

// ───── Top 指标 ─────
const topMetric = ref('count')

// ───── 时长分布展示模式 ─────
const durationMode = ref('count')

// ───── 数据状态 ─────
const stats = ref(null)
const trendBuckets = ref([])
const distributionItems = ref([])
const durationBuckets = ref([])
const topDeviceItems = ref([])
const topPersonItems = ref([])

// ───── 列表状态 (Tab 2) ─────
const list = ref([])
const total = ref(0)
const page = ref(1)
const pageSize = ref(20)
const loading = ref(false)
const personnel = ref([])

const filterFrom = ref('')
const filterTo = ref('')
const filterCallType = ref('')
const filterPersonnel = ref('')
const filterKeyword = ref('')
const filterSystem = ref('')                  // Sprint G: 通话列表系统过滤
const analysisSystem = ref('')                // Sprint G: 数据分析系统过滤
const hideZeroDuration = ref(localStorage.getItem('nf_rec_hide_zero') !== '0')

const totalPages = computed(() => Math.max(1, Math.ceil(total.value / pageSize.value)))

// Sprint E (2026-05-21): call_type raw 字段单独无法决定语义 (全呼/组呼 raw 都是 0),
// 改用派生 enum: broadcast (全呼) / private (私呼) / group (组呼). 后端 to_dict 派生 call_type_label.
const callTypeOpts = [
  { value: 'broadcast', label: '全呼' },
  { value: 'private', label: '私呼' },
  { value: 'group', label: '组呼' },
]
const callTypeFilterOpts = [{ value: '', label: '全部' }, ...callTypeOpts]
const callTypeCls = { '全呼': 'broadcast', '私呼': 'private', '组呼': 'group' }

const personnelOpts = computed(() => [
  { value: '', label: '全部' },
  ...personnel.value.map(p => ({ value: p.id, label: p.name })),
])
// Sprint G: 系统下拉数据源 = projectStore.systems
const systemOpts = computed(() => [
  { value: '', label: '全部' },
  ...(projectStore.systems || []).map(s => ({ value: s.id, label: s.name })),
])

// ───── 分页处理 (Sprint D: NfPagination emit) ─────
function onPage(p) {
  page.value = p
  loadList()
}
function onPageSize(s) {
  pageSize.value = s
  page.value = 1
  loadList()
}

// ───── 工具 ─────
function fmtDuration(sec) {
  if (sec == null) return '—'
  const m = Math.floor(sec / 60)
  const s = sec % 60
  return `${m}:${String(s).padStart(2, '0')}`
}
function fmtDurationLong(sec) {
  if (sec == null) return '—'
  const h = Math.floor(sec / 3600)
  const m = Math.floor((sec % 3600) / 60)
  const s = sec % 60
  if (h) return `${h}h${m}m`
  if (m) return `${m}m${s}s`
  return `${s}s`
}
// Sprint G-fix: 平均通话时长保留小数点后 1 位 (avg_duration_sec 是浮点数)
function fmtAvgDuration(sec) {
  if (sec == null) return '—'
  if (sec >= 3600) {
    const h = Math.floor(sec / 3600)
    const m = ((sec % 3600) / 60).toFixed(1)
    return `${h}h${m}m`
  }
  if (sec >= 60) {
    const m = Math.floor(sec / 60)
    const s = (sec % 60).toFixed(1)
    return `${m}m${s}s`
  }
  return `${sec.toFixed(1)}s`
}
function fmtRatio(r) {
  if (r == null) return '—'
  return (r * 100).toFixed(1) + '%'
}
function fmtSize(b) {
  if (b == null) return '—'
  if (b < 1024) return b + 'B'
  if (b < 1024 * 1024) return (b / 1024).toFixed(1) + 'KB'
  return (b / 1024 / 1024).toFixed(2) + 'MB'
}

// ───── 加载: 分析区 ─────
// Sprint G: 数据分析共享参数构造 (project_id + system_id + 日期)
function _analysisParams() {
  const { from, to } = periodRange()
  const params = new URLSearchParams()
  if (from) params.set('date_from', from)
  if (to) params.set('date_to', to)
  if (projectStore.currentProjectId) params.set('project_id', projectStore.currentProjectId)
  if (analysisSystem.value) params.set('system_id', analysisSystem.value)
  return params
}

async function loadStats() {
  try {
    stats.value = await api.get('/api/recordings/stats?' + _analysisParams().toString())
  } catch {
    stats.value = null
  }
}

async function loadTrend() {
  const params = _analysisParams()
  params.set('granularity', granularity.value)
  try {
    const res = await api.get('/api/recordings/trend?' + params.toString())
    trendBuckets.value = res.buckets || []
  } catch {
    trendBuckets.value = []
  }
}

async function loadDistribution() {
  try {
    const res = await api.get('/api/recordings/distribution?' + _analysisParams().toString())
    distributionItems.value = res.items || []
  } catch {
    distributionItems.value = []
  }
}

async function loadDurationBuckets() {
  try {
    const res = await api.get('/api/recordings/duration-buckets?' + _analysisParams().toString())
    durationBuckets.value = res.buckets || []
  } catch {
    durationBuckets.value = []
  }
}

async function loadTops() {
  const baseQS = _analysisParams()
  baseQS.set('limit', '10')
  baseQS.set('metric', topMetric.value)
  try {
    const [d, p] = await Promise.all([
      api.get(`/api/recordings/top?dim=device&${baseQS.toString()}`),
      api.get(`/api/recordings/top?dim=personnel&${baseQS.toString()}`),
    ])
    topDeviceItems.value = d.items || []
    topPersonItems.value = p.items || []
  } catch {
    topDeviceItems.value = []
    topPersonItems.value = []
  }
}

function loadAnalysis() {
  loadStats(); loadTrend(); loadDistribution(); loadDurationBuckets(); loadTops()
}

// ───── ECharts options ─────
const trendOption = computed(() => {
  if (!trendBuckets.value.length) return null
  const xs = trendBuckets.value.map(b => b.bucket)
  const counts = trendBuckets.value.map(b => b.count)
  const durations = trendBuckets.value.map(b => Math.round((b.duration_sec || 0) / 60))
  return {
    grid: { left: 8, right: 8, top: 30, bottom: 6, containLabel: true },
    tooltip: { trigger: 'axis', axisPointer: { type: 'shadow' } },
    legend: { data: ['通话数', '总时长(分)'], top: 0, itemWidth: 12, itemHeight: 8, textStyle: { fontSize: 11 } },
    xAxis: {
      type: 'category', data: xs,
      axisLine: { lineStyle: { color: '#cbd5e1' } },
      axisLabel: { fontSize: 11 },
    },
    yAxis: [
      { type: 'value', name: '次数', nameTextStyle: { fontSize: 10 }, axisLine: { show: false }, axisLabel: { fontSize: 11 } },
      { type: 'value', name: '分钟', nameTextStyle: { fontSize: 10 }, position: 'right',
        axisLine: { show: false }, splitLine: { show: false }, axisLabel: { fontSize: 11 } },
    ],
    series: [
      {
        name: '通话数', type: 'bar', barMaxWidth: 18, data: counts,
        itemStyle: { borderRadius: [4, 4, 0, 0], color: '#3b82f6' },
      },
      {
        name: '总时长(分)', type: 'line', yAxisIndex: 1, data: durations, smooth: true,
        itemStyle: { color: '#10b981' }, lineStyle: { width: 2 }, symbol: 'circle', symbolSize: 5,
      },
    ],
  }
})

const distributionOption = computed(() => {
  if (!distributionItems.value.length) return null
  return {
    tooltip: { trigger: 'item', formatter: '{b}: {c} ({d}%)' },
    legend: { bottom: 0, itemWidth: 10, itemHeight: 8, textStyle: { fontSize: 11 } },
    color: ['#3b82f6', '#10b981', '#f59e0b'],
    series: [{
      type: 'pie', radius: ['40%', '65%'], center: ['50%', '46%'],
      avoidLabelOverlap: true,
      itemStyle: { borderRadius: 4, borderColor: '#fff', borderWidth: 2 },
      label: { show: true, fontSize: 11, formatter: '{b}\n{d}%' },
      labelLine: { length: 6, length2: 6 },
      data: distributionItems.value.map(x => ({ name: x.label, value: x.count })),
    }],
  }
})

const durationOption = computed(() => {
  if (!durationBuckets.value.length) return null
  const xs = durationBuckets.value.map(b => b.label)
  const values = durationMode.value === 'ratio'
    ? durationBuckets.value.map(b => +(b.ratio * 100).toFixed(1))
    : durationBuckets.value.map(b => b.count)
  return {
    grid: { left: 6, right: 10, top: 28, bottom: 6, containLabel: true },
    tooltip: {
      trigger: 'axis', axisPointer: { type: 'shadow' },
      formatter: (params) => {
        const p = params[0]
        const b = durationBuckets.value[p.dataIndex]
        return `${b.label}<br/>${b.count} 条 (${(b.ratio * 100).toFixed(1)}%)`
      },
    },
    xAxis: {
      type: 'category', data: xs,
      axisLabel: { fontSize: 11, interval: 0, rotate: xs.length > 5 ? 25 : 0 },
    },
    yAxis: {
      type: 'value',
      axisLabel: {
        fontSize: 11,
        formatter: durationMode.value === 'ratio' ? '{value}%' : '{value}',
      },
    },
    series: [{
      type: 'bar', barMaxWidth: 28, data: values,
      itemStyle: {
        borderRadius: [4, 4, 0, 0],
        color: (p) => {
          const palette = ['#94a3b8', '#fbbf24', '#3b82f6', '#10b981', '#10b981', '#0ea5e9', '#8b5cf6']
          return palette[p.dataIndex] || '#3b82f6'
        },
      },
      label: {
        show: true, position: 'top', fontSize: 11,
        formatter: durationMode.value === 'ratio' ? '{c}%' : '{c}',
      },
    }],
  }
})

function makeTopOption(items, label) {
  if (!items.length) return null
  const sorted = items.slice().reverse()  // echarts y 倒序: 最大在顶
  const isDuration = topMetric.value === 'duration'
  return {
    grid: { left: 6, right: 40, top: 4, bottom: 4, containLabel: true },
    tooltip: {
      trigger: 'axis', axisPointer: { type: 'shadow' },
      formatter: (params) => {
        const p = params[0]
        const it = sorted[p.dataIndex]
        return `${p.name}<br/>次数: ${it.count}<br/>时长: ${fmtDurationLong(it.duration_sec)}`
      },
    },
    xAxis: { type: 'value', show: false },
    yAxis: {
      type: 'category', data: sorted.map(x => x.name || x.code || `#${x.id}`),
      axisLabel: { color: '#475569', fontSize: 11, width: 110, overflow: 'truncate' },
      axisLine: { show: false }, axisTick: { show: false },
    },
    series: [{
      type: 'bar', barWidth: 12,
      data: sorted.map(x => x.value),
      itemStyle: {
        borderRadius: [0, 4, 4, 0],
        color: { type: 'linear', x: 0, y: 0, x2: 1, y2: 0,
                 colorStops: [{ offset: 0, color: '#3b82f6' }, { offset: 1, color: '#8b5cf6' }] },
      },
      label: {
        show: true, position: 'right', fontSize: 11, color: '#475569',
        formatter: isDuration ? (p) => fmtDurationLong(p.value) : '{c}',
      },
    }],
  }
}
const topDeviceOption = computed(() => makeTopOption(topDeviceItems.value, '设备'))
const topPersonOption = computed(() => makeTopOption(topPersonItems.value, '人员'))

// ───── 列表加载 ─────
async function loadList() {
  loading.value = true
  try {
    const params = new URLSearchParams()
    params.set('page', String(page.value))
    params.set('page_size', String(pageSize.value))
    if (filterCallType.value !== '') params.set('call_kind', filterCallType.value)
    if (filterSystem.value) params.set('system_id', filterSystem.value)  // Sprint G
    if (filterPersonnel.value) params.set('personnel_id', filterPersonnel.value)
    if (filterFrom.value) params.set('date_from', filterFrom.value)
    if (filterTo.value) params.set('date_to', filterTo.value)
    if (filterKeyword.value) params.set('keyword', filterKeyword.value)
    if (hideZeroDuration.value) params.set('min_duration', '1')
    if (projectStore.currentProjectId) params.set('project_id', projectStore.currentProjectId)
    const res = await api.get('/api/recordings?' + params.toString())
    list.value = res.items || []
    total.value = res.total || 0
  } catch { list.value = []; total.value = 0 }
  loading.value = false
}

function onHideZeroToggle() {
  localStorage.setItem('nf_rec_hide_zero', hideZeroDuration.value ? '1' : '0')
  page.value = 1
  loadList()
}

// Sprint G: loadDevices 已删除 (筛选条件不再含"设备")
async function loadPersonnel() {
  try {
    const params = new URLSearchParams()
    if (projectStore.currentProjectId) params.set('project_id', projectStore.currentProjectId)
    const qs = params.toString()
    const res = await api.get('/api/personnel' + (qs ? '?' + qs : ''))
    personnel.value = res || []
  } catch { personnel.value = [] }
}

function resetFilters() {
  filterFrom.value = ''
  filterTo.value = ''
  filterCallType.value = ''
  filterSystem.value = ''
  filterPersonnel.value = ''
  filterKeyword.value = ''
  page.value = 1
  loadList()
}

// ───── 播放抽屉 ─────
const playerVisible = ref(false)
const playing = ref(null)
const audioRef = ref(null)
const audioSrc = ref('')

function openPlayer(r) {
  playing.value = r
  // 带 JWT 取 blob 后再 src (避免 query token 暴露)
  fetchAudioBlob(r)
  playerVisible.value = true
}

async function fetchAudioBlob(r) {
  audioSrc.value = ''
  if (!r?.stream_url) return
  try {
    const token = localStorage.getItem('netflex_token')
    const resp = await fetch(r.stream_url, { headers: { Authorization: `Bearer ${token}` } })
    if (!resp.ok) {
      audioSrc.value = ''
      return
    }
    const blob = await resp.blob()
    audioSrc.value = URL.createObjectURL(blob)
  } catch {
    audioSrc.value = ''
  }
}

function closePlayer() {
  if (audioRef.value) { audioRef.value.pause() }
  if (audioSrc.value) URL.revokeObjectURL(audioSrc.value)
  audioSrc.value = ''
  playerVisible.value = false
  playing.value = null
}

async function doDownload(r) {
  if (!r?.download_url) return
  try {
    const token = localStorage.getItem('netflex_token')
    const resp = await fetch(r.download_url, { headers: { Authorization: `Bearer ${token}` } })
    if (!resp.ok) return
    const blob = await resp.blob()
    const cd = resp.headers.get('Content-Disposition') || ''
    const m = cd.match(/filename="([^"]+)"/i)
    const name = m ? m[1] : (r.original_name || `recording-${r.id}.mp3`)
    const a = document.createElement('a')
    a.href = URL.createObjectURL(blob)
    a.download = name
    a.click()
    URL.revokeObjectURL(a.href)
  } catch { /* ignore */ }
}

// ───── 软删 ─────
const deleteConfirmVisible = ref(false)
const deletingRec = ref(null)
function confirmDelete(r) {
  deletingRec.value = r
  deleteConfirmVisible.value = true
}
async function doDelete() {
  if (!deletingRec.value) return
  try {
    await api.delete(`/api/recordings/${deletingRec.value.id}`)
    loadList()
    if (tab.value === 'analysis') loadAnalysis()
  } catch { /* ignore */ }
  deletingRec.value = null
}

// ───── 分析 Tab 自动刷新 (今日周期) ─────
// Sprint A (2026-05-21): 用户停在 /call-recordings 分析 Tab + 今日 时, 30s 自动 loadAnalysis
let analysisTimer = null
function startAnalysisAutoRefresh() {
  stopAnalysisAutoRefresh()
  if (tab.value === 'analysis' && period.value === 'today') {
    analysisTimer = setInterval(loadAnalysis, 30000)
  }
}
function stopAnalysisAutoRefresh() {
  if (analysisTimer) {
    clearInterval(analysisTimer)
    analysisTimer = null
  }
}
watch([tab, period], startAnalysisAutoRefresh, { immediate: true })

// ───── 列表 Tab 自动刷新 (Sprint G, 30s 轮询) ─────
let listTimer = null
function startListAutoRefresh() {
  stopListAutoRefresh()
  if (tab.value === 'list') {
    listTimer = setInterval(loadList, 30000)
  }
}
function stopListAutoRefresh() {
  if (listTimer) {
    clearInterval(listTimer)
    listTimer = null
  }
}
watch(tab, startListAutoRefresh, { immediate: true })

// ───── 项目切换联动 ─────
// Sprint G: 项目切换时, 同时重载人员下拉 + 清空系统过滤
watch(() => projectStore.currentProjectId, () => {
  filterSystem.value = ''
  analysisSystem.value = ''
  loadPersonnel()
  loadAnalysis()
  loadList()
})

onMounted(() => {
  loadPersonnel()
  loadAnalysis()
  loadList()
})

onBeforeUnmount(() => {
  stopAnalysisAutoRefresh()
  stopListAutoRefresh()
  if (audioSrc.value) URL.revokeObjectURL(audioSrc.value)
})
</script>

<style scoped>
/* Sprint D: 根容器 flex 列, Tab pane 内部独立滚 (Tab 2 用 PageLayout 吸底分页) */
.recordings-page {
  padding: 16px 20px 0;
  display: flex;
  flex-direction: column;
  height: 100%;
  overflow: hidden;
}
.tab-pane {
  flex: 1;
  min-height: 0;
  display: flex;
  flex-direction: column;
}
.tab-pane-scroll {
  overflow-y: auto;
  overflow-x: hidden;
  padding-bottom: 16px;
}

.page-header {
  display: flex; align-items: center; justify-content: space-between;
  margin-bottom: 12px;
  flex-shrink: 0;
}
.page-title { font-size: 22px; font-weight: 700; }

/* Tab */
.tab-bar { display: flex; gap: 4px; background: var(--surface); border-radius: var(--radius-btn); padding: 3px; }
.tab-btn {
  display: inline-flex; align-items: center; gap: 6px;
  padding: 6px 14px; border: none; border-radius: calc(var(--radius-btn) - 4px);
  background: transparent; color: var(--text-2); font-size: 13px; font-weight: 500; cursor: pointer;
}
.tab-btn.active { background: var(--white); color: var(--text); box-shadow: var(--shadow-card); }

/* 周期切换 */
.period-bar {
  display: flex; align-items: center; gap: 12px;
  background: var(--card-bg); border-radius: var(--radius-lg); padding: 8px 14px; margin-bottom: 12px;
}
.period-label { font-size: 13px; color: var(--text-2); }
.period-tabs { display: flex; gap: 4px; }
.period-tab {
  padding: 5px 12px; border: 1px solid var(--border); border-radius: 14px;
  background: var(--white); color: var(--text-2); font-size: 12px; cursor: pointer;
}
.period-tab.active { background: var(--black); color: var(--bg); border-color: var(--black); }
.custom-range { display: flex; align-items: center; gap: 6px; }
/* Sprint G: 系统下拉跟周期 tabs 同一行, 用 margin-left:auto 推到右侧 */
.period-system { display: flex; align-items: center; gap: 8px; margin-left: auto; }

/* Stat cards */
.stat-grid {
  display: grid; grid-template-columns: repeat(4, 1fr); gap: 12px; margin-bottom: 12px;
}
.stat-card {
  display: flex; align-items: center; gap: 12px;
  background: var(--card-bg); border-radius: var(--radius-lg); padding: 12px 16px;
}
.stat-icon-wrap {
  width: 38px; height: 38px; border-radius: 10px; flex-shrink: 0;
  display: flex; align-items: center; justify-content: center;
}
.stat-icon-wrap.accent { background: var(--accent-bg); color: var(--accent); }
.stat-icon-wrap.success { background: var(--success-bg); color: var(--success); }
.stat-icon-wrap.warning { background: var(--warning-bg); color: var(--warning); }
.stat-icon-wrap.purple { background: rgba(139, 92, 246, 0.12); color: #8b5cf6; }
.stat-body { flex: 1; min-width: 0; }
.stat-label { font-size: 12px; color: var(--text-3); margin-bottom: 2px; }
.stat-value { font-size: 22px; font-weight: 700; color: var(--text); line-height: 1.1; }
.stat-sub { font-size: 11px; color: var(--text-3); margin-top: 2px; }

/* Chart cards */
.chart-grid {
  display: grid; gap: 12px; margin-bottom: 12px;
}
.chart-grid.two-col { grid-template-columns: 1fr 1fr; }
/* 第一行 3 卡: 趋势(2份) + 类型(1份) + 时长(1份) — 严格 2:1:1 对齐顶部 4 张统计卡的 4 等分网格 */
.chart-grid.row-3-1-1 { grid-template-columns: 2fr 1fr 1fr; }
.chart-card {
  background: var(--card-bg); border-radius: var(--radius-lg);
  padding: 12px 16px; display: flex; flex-direction: column; min-width: 0;
}
.chart-header {
  display: flex; align-items: center; justify-content: space-between;
  margin-bottom: 8px; gap: 8px;
}
.chart-title { font-size: 14px; font-weight: 600; color: var(--text); }
.chart-tabs { display: flex; gap: 4px; flex-shrink: 0; }
.mini-tab {
  padding: 3px 8px; border: 1px solid var(--border); border-radius: 10px;
  background: var(--white); color: var(--text-2); font-size: 11px; cursor: pointer;
}
.mini-tab.active { background: var(--accent-bg); color: var(--accent); border-color: transparent; }
.chart-body { position: relative; flex: 1; min-height: 240px; }
.chart { width: 100%; height: 240px; }
.chart-tall { height: 280px; }
.chart-empty {
  height: 240px; display: flex; flex-direction: column; align-items: center; justify-content: center;
  gap: 8px; color: var(--text-3); font-size: 12px;
}

/* Filter (Tab 2) */
.filter-bar {
  display: flex; align-items: center; gap: 16px;
  background: var(--card-bg); border-radius: var(--radius-lg);
  padding: 14px 18px; margin-bottom: 20px; flex-wrap: wrap;
}
.filter-group { display: flex; align-items: center; gap: 8px; }
.filter-label { font-size: 13px; color: var(--text-2); white-space: nowrap; }
.filter-input {
  height: 36px; padding: 0 10px; border: 1px solid var(--border); border-radius: var(--radius-sm);
  background: var(--white); color: var(--text); font-size: 13px; font-family: var(--font-num);
  min-width: 140px;
}
.filter-sep { color: var(--text-3); }
.filter-divider { flex: 1; }
.filter-actions { display: flex; gap: 8px; }
.btn-filter {
  display: inline-flex; align-items: center; gap: 6px;
  height: 36px; padding: 0 16px; border: none; border-radius: var(--radius-sm);
  font-size: 13px; font-weight: 500; cursor: pointer;
}
.btn-filter.primary { background: var(--black); color: var(--bg); }
.btn-filter.primary:hover { opacity: 0.85; }
.btn-filter.secondary { background: var(--surface); color: var(--text-2); }
.btn-filter.secondary:hover { background: var(--surface-hover); color: var(--text); }
.toggle-row { display: flex; align-items: center; gap: 6px; font-size: 13px; color: var(--text-2); cursor: pointer; }
.toggle-row input[type=checkbox] { cursor: pointer; }

/* Table */
.data-table { width: 100%; background: var(--card-bg); border-radius: var(--radius-lg); padding: 8px 0; }
.table-header {
  display: grid; grid-template-columns: 60px 80px 1.2fr 1fr 80px 160px 1.4fr 160px;
  padding: 12px 16px; font-size: 13px; font-weight: 500; color: var(--text-3);
  border-bottom: 1px solid var(--border);
}
.table-row {
  display: grid; grid-template-columns: 60px 80px 1.2fr 1fr 80px 160px 1.4fr 160px;
  align-items: center; padding: 14px 16px; border-bottom: 1px solid var(--border-light);
}
.table-row:hover { background: var(--surface-hover); }
.table-cell { font-size: 14px; color: var(--text); overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
.table-cell.id-col { font-family: var(--font-num); color: var(--text-3); font-size: 13px; }
.table-cell.muted { color: var(--text-2); }
.font-num { font-family: var(--font-num); }
.text-right { text-align: right; }

.type-tag {
  display: inline-block; padding: 3px 10px; border-radius: 10px; font-size: 12px; font-weight: 550;
}
.type-tag.broadcast { background: var(--accent-bg); color: var(--accent); }
.type-tag.private { background: var(--success-bg); color: var(--success); }
.type-tag.group { background: var(--warning-bg); color: var(--warning); }

.table-actions { display: flex; align-items: center; gap: 4px; justify-content: flex-end; }
.action-link {
  font-size: 13px; font-weight: 500; color: var(--accent); cursor: pointer;
  padding: 4px 10px; border-radius: 6px; background: none; border: none;
}
.action-link:hover { background: var(--accent-bg); }
.action-link:disabled { color: var(--text-3); cursor: not-allowed; background: none; }
.action-link.danger { color: var(--danger); }
.action-link.danger:hover { background: var(--danger-bg); }

.empty-state { padding: 80px 20px; text-align: center; color: var(--text-3); }
.empty-state .icon { margin-bottom: 16px; opacity: 0.4; }
.empty-state p { font-size: 14px; }

/* Sprint G: 14 列宽表 (新增 序号/设备ID, 删除 被叫设备列) */
.data-table-12col .table-header,
.data-table-12col .table-row {
  display: grid;
  grid-template-columns:
    60px        /* 序号 */
    80px        /* 类型 */
    140px       /* 呼叫方设备 */
    90px        /* 设备ID */
    100px       /* 呼叫方 */
    110px       /* 部门 */
    140px       /* 被叫方 */
    150px       /* 信道机 */
    100px       /* 频率 */
    80px        /* 时隙 */
    80px        /* 时长 */
    160px       /* 开始时间 */
    160px       /* 结束时间 */
    150px;      /* 操作 */
  min-width: 1600px;
  align-items: center;
  gap: 0 12px;
}
.data-table-12col {
  overflow-x: auto;
}
.data-table-12col .table-cell .cell-main {
  font-size: 13px;
  line-height: 1.3;
  color: var(--text);
}
.data-table-12col .table-cell .cell-sub {
  font-size: 11px;
  color: var(--text-3);
  margin-top: 2px;
}

.pagination { display: flex; align-items: center; justify-content: space-between; padding: 20px 16px 0; }
.pagination-info { font-size: 13px; color: var(--text-3); }
.pagination-btns { display: flex; align-items: center; gap: 8px; }
.page-btn {
  width: 32px; height: 32px; border: 1px solid var(--border); border-radius: var(--radius-sm);
  background: var(--white); cursor: pointer; display: flex; align-items: center; justify-content: center;
  color: var(--text-2);
}
.page-btn:hover:not(:disabled) { background: var(--surface); color: var(--text); }
.page-btn:disabled { opacity: 0.4; cursor: not-allowed; }
.page-num { font-size: 13px; color: var(--text-2); font-family: var(--font-num); min-width: 60px; text-align: center; }

/* Drawer (右侧抽屉) */
.drawer-mask {
  position: fixed; inset: 0; background: rgba(0,0,0,0.3); backdrop-filter: blur(4px);
  display: flex; justify-content: flex-end; z-index: 500;
}
.drawer-panel {
  background: var(--white); width: 500px; max-width: 100vw; height: 100vh;
  box-shadow: var(--shadow-dropdown); display: flex; flex-direction: column;
  animation: slideIn 0.18s ease-out;
}
@keyframes slideIn {
  from { transform: translateX(40px); opacity: 0; }
  to { transform: translateX(0); opacity: 1; }
}
.drawer-header {
  display: flex; justify-content: space-between; align-items: center;
  padding: 20px 24px; border-bottom: 1px solid var(--border-light);
}
.drawer-header h3 { font-size: 18px; font-weight: 600; }
.drawer-body { padding: 24px; overflow-y: auto; flex: 1; display: flex; flex-direction: column; }
.btn-icon {
  width: 32px; height: 32px; border: none; border-radius: var(--radius-sm);
  background: transparent; color: var(--text-3); cursor: pointer;
  display: flex; align-items: center; justify-content: center;
}
.btn-icon:hover { background: var(--surface); color: var(--text); }
.player-info { margin-bottom: 20px; }
.info-row { display: flex; gap: 12px; margin-bottom: 10px; font-size: 14px; }
.info-label { width: 80px; flex-shrink: 0; color: var(--text-3); font-size: 13px; }
.ellipsis { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; min-width: 0; }
.audio-player { width: 100%; margin-bottom: 16px; }
.audio-empty {
  display: flex; align-items: center; justify-content: center; gap: 8px;
  padding: 24px; background: var(--surface); border-radius: var(--radius-md);
  color: var(--text-3); font-size: 13px; margin-bottom: 16px;
}
.drawer-footer {
  display: flex; justify-content: flex-end; gap: 12px;
  padding-top: 16px; margin-top: auto; border-top: 1px solid var(--border-light);
}
.btn-primary {
  display: inline-flex; align-items: center; gap: 8px;
  padding: 10px 20px; border: none; border-radius: var(--radius-btn);
  background: var(--black); color: var(--bg); font-size: 14px; font-weight: 600; cursor: pointer;
}
.btn-primary:hover { opacity: 0.85; }
.btn-primary:disabled { opacity: 0.5; cursor: not-allowed; }
.btn-secondary {
  display: inline-flex; align-items: center; gap: 8px;
  padding: 10px 20px; border: 1px solid var(--border); border-radius: var(--radius-btn);
  background: var(--white); color: var(--text); font-size: 14px; cursor: pointer;
}
.btn-secondary:hover { background: var(--surface); }

@media (max-width: 1200px) {
  .stat-grid { grid-template-columns: repeat(2, 1fr); }
  .chart-grid.row-3-1-1 { grid-template-columns: 1fr 1fr; }
  .chart-grid.row-3-1-1 > :first-child { grid-column: 1 / -1; }
  .chart-grid.two-col { grid-template-columns: 1fr; }
}
</style>
