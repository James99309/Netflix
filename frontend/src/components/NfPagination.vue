<!--
  NfPagination — 分页条（吸底用）
  props:
    total, page, pageSize
    pageSizes: [15,30,50,100]
  emits:
    update:page, update:pageSize
-->
<template>
  <div class="nf-pg">
    <div class="nf-pg-info">
      共 <span class="num">{{ total }}</span> 条,
      <span class="num">{{ page }}</span> / <span class="num">{{ totalPages }}</span> 页
    </div>
    <div class="nf-pg-controls">
      <button class="ctrl ctrl-ghost ctrl-square" :disabled="page <= 1" @click="go(1)">«</button>
      <button class="ctrl ctrl-ghost ctrl-square" :disabled="page <= 1" @click="go(page - 1)">‹</button>

      <button
        v-for="p in pages"
        :key="p.v"
        class="ctrl ctrl-square"
        :class="p.v === page ? 'ctrl-primary' : 'ctrl-ghost'"
        :disabled="p.ellipsis"
        @click="!p.ellipsis && go(p.v)"
      >{{ p.ellipsis ? '…' : p.v }}</button>

      <button class="ctrl ctrl-ghost ctrl-square" :disabled="page >= totalPages" @click="go(page + 1)">›</button>
      <button class="ctrl ctrl-ghost ctrl-square" :disabled="page >= totalPages" @click="go(totalPages)">»</button>

      <select class="ctrl" :value="pageSize" @change="onSizeChange($event.target.value)">
        <option v-for="s in pageSizes" :key="s" :value="s">每页 {{ s }}</option>
      </select>
    </div>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  total: { type: Number, default: 0 },
  page: { type: Number, default: 1 },
  pageSize: { type: Number, default: 15 },
  pageSizes: { type: Array, default: () => [15, 30, 50, 100] },
})
const emit = defineEmits(['update:page', 'update:pageSize'])

const totalPages = computed(() => Math.max(1, Math.ceil(props.total / props.pageSize)))

function go(v) {
  const clamped = Math.max(1, Math.min(totalPages.value, v))
  if (clamped !== props.page) emit('update:page', clamped)
}

function onSizeChange(v) {
  emit('update:pageSize', Number(v))
  emit('update:page', 1)
}

// 最多 7 格数字按钮,中间用 … 压缩
const pages = computed(() => {
  const n = totalPages.value, p = props.page
  if (n <= 7) return Array.from({ length: n }, (_, i) => ({ v: i + 1 }))
  const out = []
  const push = v => out.push({ v })
  const gap = () => out.push({ v: `e${out.length}`, ellipsis: true })
  push(1)
  if (p > 4) gap(); else for (let i = 2; i < Math.min(5, p); i++) push(i)
  const s = Math.max(2, p - 1), e = Math.min(n - 1, p + 1)
  for (let i = s; i <= e; i++) if (i !== 1 && i !== n) push(i)
  if (p < n - 3) gap(); else for (let i = Math.max(n - 3, e + 1); i < n; i++) push(i)
  push(n)
  return out
})
</script>

<style scoped>
.nf-pg {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}
.nf-pg-info {
  font-size: 13px;
  color: var(--text-3);
}
.nf-pg-info .num { font-family: var(--font-num); color: var(--text-2); font-weight: 600; }
.nf-pg-controls {
  display: flex;
  align-items: center;
  gap: 4px;
}
.nf-pg-controls select.ctrl {
  margin-left: 12px;
}
</style>
