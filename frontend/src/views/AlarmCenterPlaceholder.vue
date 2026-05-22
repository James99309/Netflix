<!--
  AlarmCenterPlaceholder.vue — 2026-05-22
  新告警中心建设中占位. 老告警中心 (AlarmsRealtime/AlarmsHistory/AlarmRuleTemplates/AlarmNoiseRules) 已废弃删除,
  新模块设计中, 完成后将替换此占位.
-->
<template>
  <div class="placeholder">
    <div class="card">
      <div class="icon">
        <Hammer :size="56" stroke-width="1.4" />
      </div>
      <h2>新告警中心建设中</h2>
      <p class="muted">
        老告警中心已废弃删除, 新告警中心模块正在重新设计与实现。
      </p>
      <p class="sub muted">
        预计内容: 实时看板 · 历史告警 · 告警详情 · 规则模板 · 噪声抑制
      </p>
    </div>
  </div>
</template>

<script setup>
import { Hammer } from 'lucide-vue-next'
</script>

<style scoped>
.placeholder {
  flex: 1; display: flex; align-items: center; justify-content: center;
  padding: 40px 20px; min-height: 360px;
}
.card {
  max-width: 480px; text-align: center;
  background: var(--white); border: 1px dashed var(--border);
  border-radius: var(--radius-md);
  padding: 36px 32px;
}
.icon { color: var(--text-3); margin-bottom: 14px; }
h2 { font-size: 18px; font-weight: 600; margin: 0 0 12px; color: var(--text); }
p { font-size: 13px; line-height: 1.7; margin: 6px 0; }
p.sub { font-size: 12px; }
.muted { color: var(--text-3); }
</style>
