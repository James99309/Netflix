<!--
  NfBreadcrumb — 面包屑
  props:
    items: [{label, to?}]   最后一项无链接(当前页)
-->
<template>
  <nav class="nf-bc">
    <template v-for="(it, i) in items" :key="i">
      <router-link
        v-if="it.to && i < items.length - 1"
        :to="it.to"
        class="nf-bc-link"
      >{{ it.label }}</router-link>
      <span v-else class="nf-bc-current">{{ it.label }}</span>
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
  padding: 2px 4px;
  border-radius: 4px;
  transition: color var(--duration) var(--ease);
}
.nf-bc-link:hover { color: var(--accent); }
.nf-bc-current {
  color: var(--text);
  font-weight: 600;
  padding: 2px 4px;
}
.nf-bc-sep { color: var(--text-3); opacity: 0.5; }
</style>
