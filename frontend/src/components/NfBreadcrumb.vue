<!--
  NfBreadcrumb — 面包屑
  props:
    items: [{label, to?}]
  规则:
    - 最后一项始终为"当前页"(加粗)
    - 非末项有 to: 可点击链接
    - 非末项无 to: 普通文本(不加粗,也不可点击)
-->
<template>
  <nav class="nf-bc">
    <template v-for="(it, i) in items" :key="i">
      <span v-if="i === items.length - 1" class="nf-bc-current">{{ it.label }}</span>
      <router-link
        v-else-if="it.to"
        :to="it.to"
        class="nf-bc-link"
      >{{ it.label }}</router-link>
      <span v-else class="nf-bc-static">{{ it.label }}</span>
      <ChevronRight v-if="i < items.length - 1" :size="14" class="nf-bc-sep" />
    </template>
  </nav>
</template>

<script setup>
import { ChevronRight } from 'lucide-vue-next'

defineProps({
  items: { type: Array, required: true },
})
</script>

<style scoped>
.nf-bc {
  display: flex;
  align-items: center;
  gap: 4px;
  height: var(--ctrl-h);
  font-size: 13px;
  color: var(--text-3);
}
.nf-bc-link {
  color: var(--text-3);
  font-weight: 400;
  padding: 2px 4px;
  border-radius: 4px;
  transition: color var(--duration) var(--ease);
  text-decoration: none;
}
.nf-bc-link:hover { color: var(--accent); }
.nf-bc-static {
  color: var(--text-3);
  font-weight: 400;
  padding: 2px 4px;
}
.nf-bc-current {
  color: var(--text);
  font-weight: 600;
  padding: 2px 4px;
}
.nf-bc-sep { color: var(--text-3); opacity: 0.5; }
</style>
