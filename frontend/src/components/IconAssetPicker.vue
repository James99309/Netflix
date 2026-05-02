<!--
  IconAssetPicker — 通用图标资源选择器 (popover)

  使用:
    <IconAssetPicker v-model="form.icon_asset_id" filter-category="device" />

  Props:
    modelValue       Number | null    选中的 icon_asset_id
    filterCategory   String           只显示该 category 的图标 ('device' | 'building_marker' | null)
    placeholder      String           未选时占位文案
-->
<template>
  <div class="icon-picker" :class="{open: showPanel}">
    <button type="button" class="picker-trigger" @click="togglePanel">
      <IconAssetThumb v-if="selectedAsset" :asset="selectedAsset" :size="28" />
      <span v-else class="picker-empty">无</span>
      <span class="picker-label">{{ selectedAsset ? selectedAsset.name : placeholder }}</span>
      <ChevronDown :size="14" class="picker-chevron" />
    </button>

    <div v-if="showPanel" class="picker-panel" @click.stop>
      <div class="picker-search">
        <input v-model="search" placeholder="搜索图标名称..." />
        <button class="btn-clear" v-if="modelValue" @click="clear">清除选择</button>
      </div>

      <div class="picker-body">
        <div v-if="loading" class="hint">加载中...</div>
        <div v-else-if="filteredGroups.length === 0" class="hint">无匹配图标</div>
        <div v-for="group in filteredGroups" :key="group.id" class="picker-group">
          <div class="picker-group-label">
            <span class="dot" :style="{background: group.icon_color}" />
            {{ group.name }}
          </div>
          <div class="picker-grid">
            <div v-for="asset in group.items" :key="asset.id"
                 class="picker-item" :class="{selected: asset.id === modelValue}"
                 @click="selectAsset(asset)">
              <IconAssetThumb :asset="asset" :size="32" />
              <span class="picker-item-name">{{ asset.name }}</span>
            </div>
          </div>
        </div>
      </div>
    </div>

    <div v-if="showPanel" class="picker-mask" @click="showPanel = false" />
  </div>
</template>

<script setup>
import { ref, computed, watch, onMounted } from 'vue'
import { ChevronDown } from 'lucide-vue-next'
import { api } from '../api'
import IconAssetThumb from './IconAssetThumb.vue'

const props = defineProps({
  modelValue: { type: [Number, null], default: null },
  filterCategory: { type: String, default: '' },
  placeholder: { type: String, default: '点击选择图标' },
})
const emit = defineEmits(['update:modelValue'])

const showPanel = ref(false)
const search = ref('')
const loading = ref(false)
const allCategories = ref([])
const allAssets = ref([])

const selectedAsset = computed(() => allAssets.value.find(a => a.id === props.modelValue) || null)

const filteredGroups = computed(() => {
  let cats = allCategories.value
  if (props.filterCategory) {
    cats = cats.filter(c => c.category === props.filterCategory)
  }
  const kw = search.value.trim().toLowerCase()
  const groups = []
  for (const cat of cats) {
    let items = allAssets.value.filter(a => a.category_id === cat.id && a.is_active)
    if (kw) items = items.filter(a => a.name.toLowerCase().includes(kw))
    if (items.length > 0) {
      groups.push({ id: cat.id, name: cat.name, icon_color: cat.icon_color, items })
    }
  }
  return groups
})

async function loadIcons() {
  loading.value = true
  try {
    const [cr, ar] = await Promise.all([
      api.get('/api/icon-categories'),
      api.get('/api/icon-assets'),
    ])
    allCategories.value = (cr && cr.items) || []
    allAssets.value = (ar && ar.items) || []
  } catch (e) {
    console.error('IconAssetPicker load failed:', e)
  } finally {
    loading.value = false
  }
}

function togglePanel() {
  showPanel.value = !showPanel.value
  if (showPanel.value && allAssets.value.length === 0) {
    loadIcons()
  }
}

function selectAsset(asset) {
  emit('update:modelValue', asset.id)
  showPanel.value = false
  search.value = ''
}

function clear() {
  emit('update:modelValue', null)
  showPanel.value = false
}

onMounted(() => {
  // 预加载, 让选中状态立即可显
  loadIcons()
})

// 暴露刷新方法供父组件调用 (例如新上传图标后)
defineExpose({ refresh: loadIcons })
</script>

<style scoped>
.icon-picker {
  position: relative; display: inline-block; width: 100%;
}
.picker-trigger {
  display: flex; align-items: center; gap: 10px;
  padding: 5px 10px; width: 100%;
  border: 1px solid var(--border-light, #ddd); border-radius: var(--radius-sm, 4px);
  background: #fff; cursor: pointer; font-size: 13px; color: var(--text, #333);
}
.picker-trigger:hover { border-color: var(--primary, #1976D2); }
.picker-empty {
  display: inline-flex; align-items: center; justify-content: center;
  width: 28px; height: 28px; border: 1px dashed var(--border-light, #ccc);
  border-radius: 4px; color: var(--text-3, #999); font-size: 11px;
}
.picker-label { flex: 1; text-align: left; color: var(--text, #333); }
.picker-chevron { color: var(--text-3, #999); flex-shrink: 0; }

.picker-mask {
  position: fixed; inset: 0; z-index: 600;
}
.picker-panel {
  position: absolute; top: calc(100% + 4px); left: 0; right: 0;
  background: #fff; border: 1px solid var(--border-light, #ddd);
  border-radius: var(--radius-md, 6px); box-shadow: 0 4px 16px rgba(0,0,0,0.1);
  z-index: 601; max-height: 360px; display: flex; flex-direction: column;
  min-width: 360px;
}
.picker-search {
  padding: 8px 10px; border-bottom: 1px solid var(--border-light, #eee);
  display: flex; gap: 6px; align-items: center;
}
.picker-search input {
  flex: 1; padding: 5px 8px; border: 1px solid var(--border-light, #ddd);
  border-radius: 3px; font-size: 12px; background: var(--surface, #fafafa);
}
.btn-clear {
  background: transparent; border: 1px solid var(--border-light, #ddd);
  color: var(--text-3, #666); padding: 4px 8px; border-radius: 3px;
  cursor: pointer; font-size: 11px;
}
.btn-clear:hover { color: var(--danger, #d32f2f); border-color: #d32f2f; }
.picker-body { flex: 1; overflow-y: auto; padding: 8px 10px; }
.picker-group { margin-bottom: 10px; }
.picker-group-label {
  display: flex; align-items: center; gap: 6px;
  font-size: 11px; color: var(--text-3, #777); margin-bottom: 4px;
}
.picker-group-label .dot { width: 6px; height: 6px; border-radius: 50%; }
.picker-grid { display: grid; grid-template-columns: repeat(5, 1fr); gap: 4px; }
.picker-item {
  display: flex; flex-direction: column; align-items: center; gap: 2px;
  padding: 6px 4px; border-radius: 4px; cursor: pointer;
  transition: background 0.1s;
}
.picker-item:hover { background: var(--surface, #f5f5f5); }
.picker-item.selected {
  background: rgba(25, 118, 210, 0.1);
  outline: 2px solid var(--primary, #1976D2);
}
.picker-item-name {
  font-size: 10px; color: var(--text-2, #555); line-height: 1.2;
  text-align: center; word-break: break-word;
}
.hint { color: var(--text-3, #999); font-size: 12px; padding: 16px; text-align: center; }
</style>
