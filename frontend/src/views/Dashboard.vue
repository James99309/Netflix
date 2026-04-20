<template>
  <div class="dashboard">
    <h1 class="page-title">工作台</h1>
    <p class="page-desc">欢迎回来，{{ auth.user?.realname || auth.user?.account }}</p>

    <div class="stats-grid">
      <div class="stat-card" v-for="stat in stats" :key="stat.label">
        <div class="stat-icon" :style="{ background: stat.bg }">
          <component :is="stat.icon" :size="20" :color="stat.color" />
        </div>
        <div class="stat-info">
          <div class="stat-value">{{ stat.value }}</div>
          <div class="stat-label">{{ stat.label }}</div>
        </div>
      </div>
    </div>
  </div>
</template>

<script setup>
import { ref, onMounted, watch } from 'vue'
import { useAuthStore } from '../stores/auth'
import { api } from '../api'
import { Radio, Users, MapPin, ClipboardList } from 'lucide-vue-next'
import { useProjectStore } from '../stores/project'

const projectStore = useProjectStore()

const auth = useAuthStore()
const stats = ref([
  { label: '设备总数', value: '-', icon: Radio, color: '#d97757', bg: 'rgba(217,119,87,0.07)' },
  { label: '人员总数', value: '-', icon: Users, color: '#3d8c5c', bg: 'rgba(61,140,92,0.07)' },
  { label: '巡检点位', value: '-', icon: MapPin, color: '#b88630', bg: 'rgba(184,134,48,0.07)' },
  { label: '今日任务', value: '-', icon: ClipboardList, color: '#5a7abf', bg: 'rgba(90,122,191,0.07)' },
])

async function loadStats() {
  try {
    const qs = projectStore.currentProjectId ? '?project_id=' + projectStore.currentProjectId : ''
    const [devices, personnel, checkpoints, taskStats] = await Promise.all([
      api.get('/api/devices' + qs),
      api.get('/api/personnel' + qs),
      api.get('/api/patrol/checkpoints' + qs),
      api.get('/api/patrol/stats' + qs),
    ])
    stats.value[0].value = devices.length
    stats.value[1].value = personnel.length
    stats.value[2].value = checkpoints.length
    stats.value[3].value = taskStats.today?.total_tasks || 0
  } catch {}
}

watch(() => projectStore.currentProjectId, () => { loadStats() })

onMounted(loadStats)
</script>

<style scoped>
.page-title { font-size: 28px; font-weight: 700; margin-bottom: 4px; }
.page-desc { font-size: 15px; color: var(--text-3); margin-bottom: 32px; }

.stats-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
  gap: 16px;
}

.stat-card {
  background: var(--white);
  border: 1px solid var(--border-light);
  border-radius: var(--radius-lg);
  padding: 24px;
  display: flex;
  align-items: center;
  gap: 16px;
  transition: box-shadow var(--duration) var(--ease);
}

.stat-card:hover { box-shadow: var(--shadow-sm); }

.stat-icon {
  width: 48px; height: 48px;
  border-radius: var(--radius-md);
  display: flex; align-items: center; justify-content: center;
  flex-shrink: 0;
}

.stat-value {
  font-size: 28px;
  font-weight: 600;
  font-family: var(--font-num);
  line-height: 1;
  margin-bottom: 4px;
}

.stat-label {
  font-size: 13px;
  color: var(--text-3);
}
</style>
