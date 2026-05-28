<!--
  LocationMapLayout.vue — 定位地图父级路由壳子.
  Sprint 1 (2026-05-28): 沉浸式重构 — 去掉独立面包屑, 改由 ModeCapsule 承担; 注入玻璃主题 CSS.
  地图本体 (LocationMapBase) 在各 child view (RealtimePositioning / HistoryTrajectory) 里渲染.
-->
<template>
  <PageLayout>
    <router-view />
  </PageLayout>
</template>

<script setup>
import PageLayout from '../../components/PageLayout.vue'
import '../../styles/location-map-glass.css'  // Sprint 1: 玻璃主题 token, 所有 location-map 组件共用
</script>
