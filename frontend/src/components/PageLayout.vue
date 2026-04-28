<!--
  PageLayout — 页面容器壳,三层结构:
    #top     固定区（面包屑 + 工具栏 + 筛选），flex-shrink:0
    默认 slot 滚动区（表格、列表、卡片等主内容）
    #bottom  固定区（分页条、批量操作条），flex-shrink:0

  使用:
    <PageLayout>
      <template #top>...</template>
      ...scroll content...
      <template #bottom>...</template>
    </PageLayout>
-->
<template>
  <div class="pg">
    <div v-if="$slots.top" class="pg-top"><slot name="top" /></div>
    <div class="pg-scroll"><slot /></div>
    <div v-if="$slots.bottom" class="pg-bottom"><slot name="bottom" /></div>
  </div>
</template>

<script setup></script>

<style scoped>
.pg {
  display: flex;
  flex-direction: column;
  height: 100%;
  overflow: hidden;
}
.pg-top {
  flex-shrink: 0;
  padding: 16px 24px 12px;
  background: var(--bg);
  border-bottom: 1px solid var(--border-light);
}
.pg-scroll {
  flex: 1;
  overflow-y: auto;
  overflow-x: hidden;
  padding: 16px 24px;
  min-width: 0;
}
.pg-bottom {
  flex-shrink: 0;
  padding: 10px 24px;
  background: var(--bg);
  border-top: 1px solid var(--border-light);
}
</style>
