<!--
  HistoryTrajectory.vue — 定位地图二级菜单 B: 历史轨迹.
  Sprint 0 创建 shell. Sprint 2 落地完整功能 (查询条 / 回放控件 / 轨迹渐变色 / 停留点 / 跨楼层箭头 / 幽灵延续).

  当前 Sprint 0 状态: 渲染 LocationMapBase + 顶部 banner "Sprint 2 待实施"
-->
<template>
  <div class="history-trajectory">
    <div class="sprint-banner">
      <strong>Sprint 2 待实施</strong> — 历史轨迹完整功能 (查询条 / 回放控件 / 轨迹渐变色 / 停留点 / 跨楼层箭头 / 幽灵延续) 正在开发中. 当前页面仅显示底层地图骨架. 旧 /trajectory 已重定向至此.
    </div>

    <div class="map-area">
      <LocationMapBase
        :project-id="projectId"
        :read-only="false"
        @area:dblclick="onAreaDblclick"
        @indoor:enter="onIndoorEnter"
        @indoor:exit="onIndoorExit"
      />
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'
import { useRoute } from 'vue-router'
import LocationMapBase from './components/LocationMapBase.vue'
import { useProjectStore } from '../../stores/project'

const route = useRoute()
const projectStore = useProjectStore()
const projectId = computed(() =>
  Number(route.query.project_id) || projectStore.currentProjectId || null
)

function onAreaDblclick(area) {
  console.log('[HistoryTrajectory] area dblclick:', area)
}
function onIndoorEnter(area) {
  console.log('[HistoryTrajectory] indoor enter:', area)
}
function onIndoorExit() {
  console.log('[HistoryTrajectory] indoor exit')
}
</script>

<style scoped>
.history-trajectory {
  position: relative;
  width: 100%;
  height: 100%;
  display: flex;
  flex-direction: column;
}
.sprint-banner {
  padding: 10px 16px;
  background: #cfe2ff;
  border-bottom: 1px solid #9ec5fe;
  color: #052c65;
  font-size: 13px;
}
.map-area {
  flex: 1;
  position: relative;
  overflow: hidden;
}
</style>
