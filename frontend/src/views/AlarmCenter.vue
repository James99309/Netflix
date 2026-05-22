<!--
  AlarmCenter.vue — 告警中心 layout 壳 (v0.6, 2026-05-22 改)
  纯 passthrough: 每个子页面 (overview/realtime/history/detail/analytics)
  各自承载自己的 PageLayout (面包屑 + 内容 + 吸底分页), 与 Users.vue / Devices.vue 同模式
-->
<template>
  <router-view />
</template>

<script setup>
</script>
