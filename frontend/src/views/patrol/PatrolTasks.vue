<!-- src/views/patrol/PatrolTasks.vue -->
<template>
  <PageLayout>
    <template #top>
      <NfBreadcrumb :items="[{ label: 'NetFlex', to: '/' }, { label: '巡更管理' }, { label: '巡更任务' }]" />
    </template>
    <div style="padding:24px;color:#94a3b8">巡更任务（占位，Phase 4 实现）</div>
  </PageLayout>
</template>
<script setup>
import PageLayout from '../../components/PageLayout.vue'
import NfBreadcrumb from '../../components/NfBreadcrumb.vue'
</script>
