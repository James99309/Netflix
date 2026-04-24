<!--
  ProjectInfo.vue — 项目信息聚合页
  一站式管理项目相关配置: 基本信息 / 地图 / 组织人员 / 对讲机绑定 / 系统网关 / 对讲机终端
  每个 Tab 懒加载,不激活不渲染
-->
<template>
  <PageLayout>
    <template #top>
      <NfBreadcrumb :items="[{ label: 'NetFlex', to: '/' }, { label: '项目信息' }]" />
      <div class="tabs-bar">
        <router-link
          v-for="t in tabs"
          :key="t.key"
          :to="`/projects/${t.key}`"
          class="tab"
          :class="{ active: activeTab === t.key }"
        >
          <component :is="t.icon" :size="15" />
          {{ t.label }}
        </router-link>
      </div>
    </template>

    <div class="tab-body" :class="`tab-${activeTab}`">
      <component :is="activeComponent" v-if="activeComponent" />
      <div v-else class="muted center" style="padding:60px">加载中…</div>
    </div>
  </PageLayout>
</template>

<script setup>
import { computed, defineAsyncComponent, markRaw } from 'vue'
import { useRoute } from 'vue-router'
import {
  Info, Map, Users, Link, Server, Radio, Network,
} from 'lucide-vue-next'
import PageLayout from '../components/PageLayout.vue'
import NfBreadcrumb from '../components/NfBreadcrumb.vue'

const route = useRoute()

// 懒加载: 只有首次激活 Tab 才拉取对应 chunk, 减少首屏
// 新版 (本地单项目 2026-04-23): basic / org / personnel 用专门组件
const BasicInfoTab  = markRaw(defineAsyncComponent(() => import('./ProjectBasicInfoTab.vue')))
const OrgTab        = markRaw(defineAsyncComponent(() => import('./OrgTreeTab.vue')))
const PersonnelTab  = markRaw(defineAsyncComponent(() => import('./PersonnelMgmtTab.vue')))
// 其余保持旧组件接入, 后续再重写
const MapTab        = markRaw(defineAsyncComponent(() => import('./MapManagement.vue')))
const BindingsTab   = markRaw(defineAsyncComponent(() => import('./DeviceBindings.vue')))
const SystemsTab    = markRaw(defineAsyncComponent(() => import('./SystemsGateways.vue')))
const DevicesTab    = markRaw(defineAsyncComponent(() => import('./Devices.vue')))

const tabs = [
  { key: 'basic',      label: '基本信息',     icon: Info,    comp: BasicInfoTab },
  { key: 'org',        label: '组织构建',     icon: Network, comp: OrgTab },
  { key: 'personnel',  label: '人员管理',     icon: Users,   comp: PersonnelTab },
  { key: 'map',        label: '地图区域',     icon: Map,     comp: MapTab },
  { key: 'bindings',   label: '对讲机绑定',   icon: Link,    comp: BindingsTab },
  { key: 'systems',    label: '系统与网关',   icon: Server,  comp: SystemsTab },
  { key: 'devices',    label: '对讲机终端',   icon: Radio,   comp: DevicesTab },
]

const activeTab = computed(() => {
  const t = route.params.tab
  return tabs.find(x => x.key === t) ? t : 'basic'
})
const activeComponent = computed(() =>
  tabs.find(t => t.key === activeTab.value)?.comp
)
</script>

<style scoped>
.tabs-bar {
  display: flex; gap: 2px; border-bottom: 1px solid var(--border);
  margin-top: 4px; overflow-x: auto;
}
.tab {
  padding: 8px 14px; cursor: pointer; color: var(--text-2);
  border-bottom: 2px solid transparent; font-size: 13px;
  display: flex; align-items: center; gap: 6px;
  text-decoration: none; white-space: nowrap;
}
.tab:hover { color: var(--text); }
.tab.active { color: var(--accent); border-bottom-color: var(--accent); font-weight: 600; }

.tab-body {
  flex: 1; display: flex; flex-direction: column; min-height: 0;
}
/* 嵌入的子页通常自己带 padding/header,这里去掉 wrapper 的额外 padding */
.tab-body > :deep(*) {
  flex: 1; min-height: 0;
}
/* 让 PageLayout 的 .pg-scroll 本身成 flex-column, 这样 .tab-body flex:1
   能真正拿到视口剩余高度 (默认它只有 overflow:auto 不是 flex, 导致 flex:1 无效) */
:deep(.pg-scroll) {
  display: flex;
  flex-direction: column;
  min-height: 0;
}

.muted { color: var(--text-3); }
.center { text-align: center; }
</style>
