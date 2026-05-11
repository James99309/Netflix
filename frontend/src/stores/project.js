import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { api } from '../api'
import { setProjectTimezone } from '../utils/formatDate'  // Sprint -1: project tz

export const useProjectStore = defineStore('project', () => {
  const projects = ref([])
  const currentProjectId = ref(
    parseInt(localStorage.getItem('netflex_project_id')) || null
  )
  const systems = ref([])
  const gateways = ref([])  // Sprint 0 R2

  const currentProject = computed(() =>
    projects.value.find(p => p.id === currentProjectId.value) || null
  )

  async function fetchProjects() {
    try {
      // /api/auth/me/projects 只返回当前用户有权看到的项目(admin 返回全部)
      projects.value = await api.get('/api/auth/me/projects')
      // If saved project no longer exists, clear it
      if (currentProjectId.value && !currentProject.value) {
        setProject(projects.value.length ? projects.value[0].id : null)
      }
      // Auto-select first project if none selected
      if (!currentProjectId.value && projects.value.length) {
        setProject(projects.value[0].id)
      }
      // Sprint -1: apply project timezone to date formatter
      const cur = projects.value.find(p => p.id === currentProjectId.value)
      if (cur && cur.timezone) setProjectTimezone(cur.timezone)
      // Sprint 0 R2 fix: ensure systems + gateways are loaded on every fetchProjects
      // (setProject only fires on initial select; page refresh keeps currentProjectId from
      //  localStorage but does NOT call setProject, so systems/gateways stay empty)
      if (currentProjectId.value) {
        fetchSystems()
        fetchGateways()
      }
    } catch {
      projects.value = []
    }
  }

  async function fetchSystems() {
    if (!currentProjectId.value) {
      systems.value = []
      return
    }
    try {
      systems.value = await api.get(`/api/projects/${currentProjectId.value}/systems`)
    } catch {
      systems.value = []
    }
  }

  // Sprint 0 R2: gateways = edge_gateway service accounts, scoped to current project
  async function fetchGateways() {
    if (!currentProjectId.value) {
      gateways.value = []
      return
    }
    try {
      const all = await api.get('/api/admin/service-accounts?role=edge_gateway')
      gateways.value = all.filter(g => g.project_id === currentProjectId.value)
    } catch {
      gateways.value = []
    }
  }

  function setProject(id) {
    currentProjectId.value = id
    if (id) {
      localStorage.setItem('netflex_project_id', String(id))
    } else {
      localStorage.removeItem('netflex_project_id')
    }
    systems.value = []
    gateways.value = []  // Sprint 0 R2
    // Sprint -1: re-apply timezone on project switch
    const cur = projects.value.find(p => p.id === id)
    if (cur && cur.timezone) setProjectTimezone(cur.timezone)
    if (id) { fetchSystems(); fetchGateways() }  // Sprint 0 R2
  }

  function clear() {
    currentProjectId.value = null
    projects.value = []
    systems.value = []
    gateways.value = []  // Sprint 0 R2
    localStorage.removeItem('netflex_project_id')
  }

  return {
    projects,
    currentProjectId,
    currentProject,
    systems,
    gateways,         // Sprint 0 R2
    fetchProjects,
    fetchSystems,
    fetchGateways,    // Sprint 0 R2
    setProject,
    clear,
  }
})
