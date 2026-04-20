<template>
  <component :is="current" />
</template>

<script setup>
import { computed } from 'vue'
import { useAuthStore } from '../stores/auth'
import DashboardOperator from './DashboardOperator.vue'
import DashboardService from './DashboardService.vue'
import DashboardAdmin from './DashboardAdmin.vue'
import DashboardFire from './DashboardFire.vue'
import Dashboard from './Dashboard.vue'

const auth = useAuthStore()

const current = computed(() => {
  switch (auth.user?.role) {
    case 'operator': return DashboardOperator
    case 'service':  return DashboardService
    case 'admin':    return DashboardAdmin
    case 'fire':     return DashboardFire
    default:         return Dashboard
  }
})
</script>
