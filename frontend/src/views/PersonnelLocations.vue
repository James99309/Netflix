<!--
  PersonnelLocations.vue — 人员定位 (2026-05-22 从 MyProject.vue 拆出)
  MapView 全屏嵌入
-->
<template>
  <PageLayout>
    <template #top>
      <NfBreadcrumb :items="[{ label: 'NetFlex', to: '/' }, { label: '人员定位' }]" />
      <div class="page-head">
        <p class="tip">查看当前在岗人员的实时位置及定位历史。</p>
      </div>
    </template>

    <div class="map-wrap">
      <MapView />
    </div>
  </PageLayout>
</template>

<script setup>
import PageLayout from '../components/PageLayout.vue'
import NfBreadcrumb from '../components/NfBreadcrumb.vue'
import MapView from './MapView.vue'
</script>

<style scoped>
.page-head { padding: 4px 0 8px; }
.tip { color: var(--text-3); font-size: 13px; margin: 0; }

.map-wrap {
  height: 100%;
  display: flex;
  flex-direction: column;
}
.map-wrap > :deep(*) { flex: 1; min-height: 0; }
</style>
