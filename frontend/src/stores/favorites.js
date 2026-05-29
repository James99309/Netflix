/**
 * favorites.js — 用户收藏 store (复合 entity: person/device).
 * RTP-PL S2 (2026-05-29). 跨实体复合 key '<entity_type>:<entity_id>' 跟 tracking 对齐.
 */
import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { api } from '../api'

export const useFavoritesStore = defineStore('favorites', () => {
  const entries = ref([])  // [{id, entity_type, entity_id, created_at}]
  const loaded = ref(false)

  const keys = computed(() => new Set(entries.value.map(e => `${e.entity_type}:${e.entity_id}`)))
  const isFavorite = computed(() => (key) => keys.value.has(key))

  function _parseKey(key) {
    const [t, id] = String(key).split(':')
    return { entity_type: t, entity_id: Number(id) }
  }

  async function load() {
    try {
      const r = await api.get('/api/me/favorites')
      entries.value = Array.isArray(r) ? r : (r.items || [])
      loaded.value = true
    } catch (e) {
      console.error('[favorites] load failed', e)
      entries.value = []
      loaded.value = true   // 失败也算 loaded, 避免反复重试
    }
  }
  async function add(key) {
    const p = _parseKey(key)
    try {
      const created = await api.post('/api/me/favorites', p)
      entries.value = [created, ...entries.value]
    } catch (e) {
      if (e?.response?.status === 409) return  // 已收藏, 静默忽略
      console.error('[favorites] add failed', e)
    }
  }
  async function remove(key) {
    const p = _parseKey(key)
    try {
      await api.delete(`/api/me/favorites/${p.entity_type}/${p.entity_id}`)
      entries.value = entries.value.filter(e => !(e.entity_type === p.entity_type && e.entity_id === p.entity_id))
    } catch (e) {
      console.error('[favorites] remove failed', e)
    }
  }
  async function toggle(key) {
    if (keys.value.has(key)) await remove(key)
    else await add(key)
  }
  function clear() { entries.value = []; loaded.value = false }

  return { entries, loaded, keys, isFavorite, load, add, remove, toggle, clear }
})
