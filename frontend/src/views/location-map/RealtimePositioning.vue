<!--
  RealtimePositioning.vue — 定位地图二级菜单 A: 实时定位.
  Sprint 0 创建 shell. Sprint 1 落地完整功能 (markers / cluster / 跟踪 / 详情抽屉 / 楼层立面图 / 室外统计浮卡 / 设备列表 / chip filters / 模式切换 tab).

  当前 Sprint 0 状态: 渲染 LocationMapBase + 顶部 banner "Sprint 1 待实施"
-->
<template>
  <div class="realtime-positioning">
    <div class="sprint-banner">
      <strong>Sprint 1 待实施</strong> — 实时定位完整功能 (顶部 tab + selector / 跟踪 / 详情抽屉 / 楼层立面图 / 设备列表) 正在开发中. 当前页面仅显示底层地图骨架.
    </div>

    <div class="map-area">
      <LocationMapBase
        :project-id="projectId"
        :read-only="false"
        @area:dblclick="onAreaDblclick"
        @indoor:enter="onIndoorEnter"
        @indoor:exit="onIndoorExit"
        @map:ready="onMapReady"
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
  console.log('[RealtimePositioning] area dblclick:', area)
}
function onIndoorEnter(area) {
  console.log('[RealtimePositioning] indoor enter:', area)
}
function onIndoorExit() {
  console.log('[RealtimePositioning] indoor exit')
}
function onMapReady(map) {
  console.log('[RealtimePositioning] map ready')
}
</script>

<style scoped>
.realtime-positioning {
  position: relative;
  width: 100%;
  height: 100%;
  display: flex;
  flex-direction: column;
}
.sprint-banner {
  padding: 10px 16px;
  background: #fff3cd;
  border-bottom: 1px solid #ffe69c;
  color: #664d03;
  font-size: 13px;
}
.map-area {
  flex: 1;
  position: relative;
  overflow: hidden;
}
</style>
