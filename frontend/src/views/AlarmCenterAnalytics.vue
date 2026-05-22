<!--
  AlarmCenterAnalytics.vue — 告警中心 / 分析 (S3 留位骨架, v0.6 B.20, 2026-05-22)
  现状: 视觉结构搭好, 数据接口/图表 S3 实装. 所有卡片标 "S3 待实装" 一致语言.
  v0.6 计划内容: MTTA/MTTR 趋势 + 按 system/code/area 切片 + 处理人绩效
-->
<template>
  <PageLayout>
    <template #top>
      <NfBreadcrumb :items="[
        { label: 'NetFlex', to: '/' },
        { label: '告警中心', to: '/alarm-center' },
        { label: '告警分析' },
      ]" />
      <div class="period-bar">
        <span class="period-label">分析周期:</span>
        <button
          v-for="p in periods" :key="p.key"
          class="period-chip"
          :class="{ active: period === p.key }"
          :disabled="true"
          :title="'S3 待实装'"
          @click="period = p.key"
        >{{ p.label }}</button>
        <span class="s3-tag"><Clock :size="11" /> S3 阶段功能, 数据接口待实装</span>
      </div>
    </template>

    <!-- KPI strip: MTTA / MTTR -->
    <div class="kpi-strip">
      <div class="kpi-card placeholder">
        <div class="kpi-label">MTTA <span class="hint">(平均认领时间)</span></div>
        <div class="kpi-value">--</div>
        <div class="kpi-trend muted">环比 -- · S3 待实装</div>
      </div>
      <div class="kpi-card placeholder">
        <div class="kpi-label">MTTR <span class="hint">(平均恢复时间)</span></div>
        <div class="kpi-value">--</div>
        <div class="kpi-trend muted">环比 -- · S3 待实装</div>
      </div>
      <div class="kpi-card placeholder">
        <div class="kpi-label">处理率 <span class="hint">(7日)</span></div>
        <div class="kpi-value">--</div>
        <div class="kpi-trend muted">环比 -- · S3 待实装</div>
      </div>
      <div class="kpi-card placeholder">
        <div class="kpi-label">忽略率 <span class="hint">(7日)</span></div>
        <div class="kpi-value">--</div>
        <div class="kpi-trend muted">环比 -- · S3 待实装</div>
      </div>
    </div>

    <!-- Row 1: 趋势对比 + 维度切片 -->
    <div class="chart-row">
      <div class="card placeholder">
        <div class="card-header">
          <h3>MTTA / MTTR 趋势对比</h3>
          <span class="s3-pill">S3</span>
        </div>
        <div class="placeholder-body">
          <TrendingUp :size="36" stroke-width="1.4" class="ph-icon" />
          <p class="ph-text">本周期 vs 上周期叠加折线</p>
          <p class="muted">数据源: <code>/api/alarms/analytics/mtta-mttr</code> (待实装)</p>
        </div>
      </div>
      <div class="card placeholder">
        <div class="card-header">
          <h3>按维度切片</h3>
          <span class="s3-pill">S3</span>
        </div>
        <div class="placeholder-body">
          <div class="dim-tabs">
            <span class="dim-tab active">系统</span>
            <span class="dim-tab">告警码</span>
            <span class="dim-tab">区域</span>
          </div>
          <PieChart :size="36" stroke-width="1.4" class="ph-icon" />
          <p class="ph-text">分布饼图 / 排行条</p>
          <p class="muted">数据源: <code>/api/alarms/analytics/slice?by=...</code> (待实装)</p>
        </div>
      </div>
    </div>

    <!-- Row 2: 处理人绩效 -->
    <div class="card placeholder full">
      <div class="card-header">
        <h3>处理人绩效</h3>
        <span class="s3-pill">S3</span>
      </div>
      <div class="placeholder-body">
        <Users :size="36" stroke-width="1.4" class="ph-icon" />
        <p class="ph-text">处理人 × 认领数 / 平均认领时长 / 平均恢复时长 / 忽略率</p>
        <p class="muted">数据源: <code>/api/alarms/analytics/operators</code> (待实装)</p>
      </div>
    </div>
  </PageLayout>
</template>

<script setup>
import { ref } from 'vue'
import PageLayout from '../components/PageLayout.vue'
import NfBreadcrumb from '../components/NfBreadcrumb.vue'
import { Clock, TrendingUp, PieChart, Users } from 'lucide-vue-next'

const period = ref('7d')
const periods = [
  { key: '1d', label: '今日' },
  { key: '7d', label: '近 7 日' },
  { key: '30d', label: '近 30 日' },
]
</script>

<style scoped>
/* ── period bar (顶部周期切换) ── */
.period-bar {
  display: flex; align-items: center; gap: 8px; flex-wrap: wrap;
  padding: 10px 0 0;
}
.period-label { font-size: 12.5px; color: var(--text-2); margin-right: 2px; }
.period-chip {
  padding: 4px 12px; border: 1px solid var(--border); background: var(--white);
  border-radius: 14px; font-size: 12.5px; color: var(--text-2); cursor: not-allowed;
  opacity: 0.55;
}
.period-chip.active { background: var(--primary-bg, #eef4ff); border-color: var(--primary, #2563eb); color: var(--primary, #2563eb); }
.s3-tag {
  margin-left: auto; display: inline-flex; align-items: center; gap: 4px;
  font-size: 11.5px; color: var(--text-3); padding: 3px 8px;
  border: 1px dashed var(--border); border-radius: 10px; background: #fafbfc;
}

/* ── KPI strip ── */
.kpi-strip {
  display: grid; grid-template-columns: repeat(4, minmax(0, 1fr)); gap: 10px;
  margin-bottom: 10px;
}
.kpi-card {
  background: var(--white); border: 1px solid var(--border); border-radius: var(--radius-md, 8px);
  padding: 14px 16px; min-height: 88px;
}
.kpi-label { font-size: 12.5px; color: var(--text-2); }
.kpi-label .hint { color: var(--text-3); margin-left: 4px; font-weight: normal; }
.kpi-value { font-size: 24px; font-weight: 600; color: var(--text-3); margin: 4px 0; letter-spacing: 0.5px; }
.kpi-trend { font-size: 11.5px; }
.kpi-trend.muted { color: var(--text-3); }

/* ── chart row ── */
.chart-row {
  display: grid; grid-template-columns: minmax(0, 1.6fr) minmax(0, 1fr); gap: 10px;
  margin-bottom: 10px;
}
.card {
  background: var(--white); border: 1px solid var(--border); border-radius: var(--radius-md, 8px);
  padding: 14px 16px; display: flex; flex-direction: column;
}
.card.full { width: 100%; }
.card-header {
  display: flex; align-items: center; justify-content: space-between;
  border-bottom: 1px solid var(--border); padding-bottom: 8px; margin-bottom: 10px;
}
.card-header h3 { font-size: 14px; font-weight: 600; color: var(--text); margin: 0; }
.s3-pill {
  font-size: 10.5px; padding: 2px 8px; border-radius: 9px;
  background: #fff7e6; color: #b76f00; border: 1px solid #ffe2a8;
  font-weight: 500; letter-spacing: 0.4px;
}

/* ── placeholder body ── */
.placeholder {
  background: var(--white);
  background-image: linear-gradient(135deg, transparent 0, transparent 49%, var(--border) 49%, var(--border) 51%, transparent 51%);
  background-size: 14px 14px;
  background-position: -1px -1px;
  background-blend-mode: normal;
  position: relative;
}
.placeholder::before {
  content: ''; position: absolute; inset: 0; background: rgba(255,255,255,0.92);
  pointer-events: none; border-radius: inherit;
}
.placeholder > * { position: relative; z-index: 1; }
.placeholder-body {
  flex: 1; display: flex; flex-direction: column; align-items: center; justify-content: center;
  text-align: center; padding: 28px 12px; min-height: 180px;
}
.ph-icon { color: var(--text-3); margin-bottom: 10px; }
.ph-text { font-size: 13px; color: var(--text-2); margin: 0 0 6px; }
.muted { font-size: 11.5px; color: var(--text-3); margin: 0; }
.muted code {
  background: #f5f5f5; padding: 1px 6px; border-radius: 4px;
  font-family: ui-monospace, monospace; font-size: 11px; color: var(--text-2);
}

.dim-tabs { display: flex; gap: 6px; margin-bottom: 10px; }
.dim-tab {
  padding: 3px 10px; border: 1px solid var(--border); border-radius: 10px;
  font-size: 11.5px; color: var(--text-3); background: var(--white);
}
.dim-tab.active { color: var(--primary, #2563eb); border-color: var(--primary, #2563eb); background: var(--primary-bg, #eef4ff); }

/* ── responsive ── */
@media (max-width: 1100px) {
  .kpi-strip { grid-template-columns: repeat(2, minmax(0, 1fr)); }
  .chart-row { grid-template-columns: 1fr; }
}
</style>
