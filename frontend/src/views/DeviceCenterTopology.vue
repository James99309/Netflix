<!--
  DeviceCenterTopology.vue — 设备中心 / 系统拓扑 (2026-05-25 v2)
  复用大屏 TopologyView 的浅色版 (TopologyViewLight), projectId 自动从 store 取
-->
<template>
  <PageLayout>
    <template #top>
      <NfBreadcrumb :items="[{ label: 'NetFlex', to: '/' }, { label: '设备中心' }, { label: '系统拓扑' }]" />
      <div class="dc-head"><span class="page-title">系统拓扑</span></div>
    </template>
    <div class="topo-wrap">
      <div v-if="!projectId" class="muted center" style="padding:60px">
        尚未选择项目, 请先在右上角切换到目标项目。
      </div>
      <TopologyViewLight v-else :project-id="projectId" />
    </div>
  </PageLayout>
</template>

<script setup>
import { computed, defineAsyncComponent } from 'vue'
import { storeToRefs } from 'pinia'
import { useProjectStore } from '../stores/project'
import PageLayout from '../components/PageLayout.vue'
import NfBreadcrumb from '../components/NfBreadcrumb.vue'

const TopologyViewLight = defineAsyncComponent({
  loader: () => import('../components/TopologyViewLight.vue'),
  loadingComponent: {
    template: '<div style="padding:20px;color:#94a3b8;font-size:12px">加载拓扑…</div>',
  },
  errorComponent: {
    template: '<div style="padding:20px;color:#dc2626;font-size:12px;line-height:1.6">⚠ 拓扑加载失败 (chunk 404)<br>多次部署清缓存所致, 请按 Ctrl+F5 强刷新页面</div>',
  },
  delay: 200,
  timeout: 12000,
})

const projectStore = useProjectStore()
const { currentProjectId } = storeToRefs(projectStore)
const projectId = computed(() => currentProjectId.value)
</script>

<style scoped>
.topo-wrap {
  position: relative;
  width: 100%;
  height: calc(100vh - 140px);
  min-height: 480px;
  background: var(--white);
  border: 1px solid var(--border-light);
  border-radius: var(--radius);
  overflow: hidden;
  font-family: var(--font-cn);
}
.muted { color: var(--text-3, #94a3b8); }
.center { text-align: center; }
.dc-head { display:flex; align-items:center; gap:8px; padding:8px 0 12px; font-family:var(--font-cn); }
.page-title { font-size:15px; font-weight:600; color:var(--text); font-family:var(--font-cn); }
</style>
