<!--
  AlarmCenter.vue — 告警中心入口 (2026-05-22 重建)
  老告警中心 (AlarmsRealtime / AlarmsHistory / AlarmRuleTemplates) 已废弃删除
  新模块在此文件内逐步搭建, 当前仅显示占位
-->
<template>
  <PageLayout>
    <template #top>
      <NfBreadcrumb :items="[{ label: 'NetFlex', to: '/' }, { label: '告警中心' }]" />
      <div class="page-head">
        <p class="tip">告警实时看板、历史告警查询、规则模板与噪声抑制配置 (新模块建设中)。</p>
      </div>
    </template>

    <AlarmCenterPlaceholder />
  </PageLayout>
</template>

<script setup>
import PageLayout from '../components/PageLayout.vue'
import NfBreadcrumb from '../components/NfBreadcrumb.vue'
import AlarmCenterPlaceholder from './AlarmCenterPlaceholder.vue'
</script>

<style scoped>
.page-head { padding: 4px 0 8px; }
.tip { color: var(--text-3); font-size: 13px; margin: 0; }
</style>
