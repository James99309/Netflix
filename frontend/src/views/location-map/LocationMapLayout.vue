<!--
  LocationMapLayout.vue — 定位地图父级路由壳子.
  Sprint 0 (2026-05-26) 创建. 只承载面包屑 + 标题 + <router-view />.
  地图本体 (LocationMapBase) 在各 child view (RealtimePositioning / HistoryTrajectory) 里渲染.
-->
<template>
  <PageLayout>
    <template #top>
      <NfBreadcrumb :items="breadcrumb" />
    </template>
    <router-view />
  </PageLayout>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import PageLayout from '../../components/PageLayout.vue'
import NfBreadcrumb from '../../components/NfBreadcrumb.vue'

const route = useRoute()
const breadcrumb = computed(() => {
  const last = route.meta?.title || ''
  return [
    { label: 'NetFlex', to: '/' },
    { label: '定位地图', to: '/location-map' },
    ...(last && last !== '定位地图' ? [{ label: last }] : []),
  ]
})
</script>
