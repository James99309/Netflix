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

  function setProject(id) {
    currentProjectId.value = id
    if (id) {
      localStorage.setItem('netflex_project_id', String(id))
    } else {
      localStorage.removeItem('netflex_project_id')
    }
    systems.value = []
    // Sprint -1: re-apply timezone on project switch
    const cur = projects.value.find(p => p.id === id)
    if (cur && cur.timezone) setProjectTimezone(cur.timezone)
    if (id) fetchSystems()
  }

  function clear() {
    currentProjectId.value = null
    projects.value = []
    systems.value = []
    localStorage.removeItem('netflex_project_id')
  }

  return {
    projects,
    currentProjectId,
    currentProject,
    systems,
    fetchProjects,
    fetchSystems,
    setProject,
    clear,
  }
})
