<!-- src/views/patrol/PatrolDashboard.vue -->
<template>
  <PageLayout>
    <template #top>
      <NfBreadcrumb :items="[{ label: 'NetFlex', to: '/' }, { label: '巡更管理' }, { label: '巡更工作台' }]" />
    </template>
    <div style="padding:24px;color:#94a3b8">巡更工作台（占位，Phase 6 实现）</div>
  </PageLayout>
</template>
<script setup>
import PageLayout from '../../components/PageLayout.vue'
import NfBreadcrumb from '../../components/NfBreadcrumb.vue'
</script>
