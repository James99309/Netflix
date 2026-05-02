<!--
  IconAssetThumb — 通用图标资源缩略展示
  
  使用方式:
    <IconAssetThumb :asset="iconAsset" :size="32" :color="customColor" />
  
  渲染逻辑:
    - 如果 asset.file_format === 'emoji', 渲染 emoji 字符 (从 file_url 'emoji:...' 解析)
    - 如果 asset.file_format ∈ {png, svg, jpg, jpeg}, 渲染 <img :src="asset.file_url" />
    - 容器有圆角背景, 颜色 = props.color || asset.display_color || asset.category.icon_color
-->
<template>
  <div class="icon-thumb" :style="thumbStyle" :title="asset?.name">
    <span v-if="isEmoji" class="emoji" :style="{fontSize: emojiSize + 'px'}">{{ emojiChar }}</span>
    <img v-else-if="asset?.file_url" :src="resolvedUrl" :alt="asset.name" :style="{width: imgSize + 'px', height: imgSize + 'px'}" />
    <span v-else class="placeholder">?</span>
  </div>
</template>

<script setup>
import { computed } from 'vue'

const props = defineProps({
  asset: { type: Object, default: null },     // {file_format, file_url, display_color, name, category: {icon_color}}
  size: { type: Number, default: 32 },         // 容器边长 px
  color: { type: String, default: '' },        // 覆盖背景色
  rounded: { type: Boolean, default: true },
})

const isEmoji = computed(() => props.asset?.file_format === 'emoji')
const emojiChar = computed(() => {
  const url = props.asset?.file_url || ''
  return url.startsWith('emoji:') ? url.substring(6) : ''
})
const emojiSize = computed(() => Math.round(props.size * 0.65))
const imgSize = computed(() => Math.round(props.size * 0.78))

const resolvedUrl = computed(() => {
  const url = props.asset?.file_url || ''
  if (url.startsWith('http') || url.startsWith('/')) return url
  return url
})

const bgColor = computed(() => {
  return props.color || props.asset?.display_color || props.asset?.category?.icon_color || '#E0E0E0'
})

const opacityHex = computed(() => {
  const op = props.asset?.bg_opacity
  const v = (op === null || op === undefined) ? 20 : Math.max(0, Math.min(100, Number(op)))
  return Math.round((v / 100) * 255).toString(16).padStart(2, '0')
})
const borderHex = computed(() => {
  const op = props.asset?.bg_opacity
  const v = (op === null || op === undefined) ? 20 : Math.max(0, Math.min(100, Number(op)))
  const borderV = Math.min(100, v * 2.5)
  return Math.round((borderV / 100) * 255).toString(16).padStart(2, '0')
})

const thumbStyle = computed(() => ({
  width: props.size + 'px',
  height: props.size + 'px',
  background: bgColor.value + opacityHex.value,
  borderRadius: props.rounded ? '50%' : '0',
  border: `1px solid ${bgColor.value}${borderHex.value}`,
}))
</script>

<style scoped>
.icon-thumb {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  user-select: none;
  overflow: hidden;
}
.emoji { line-height: 1; }
.placeholder { color: #999; font-size: 14px; }
</style>
