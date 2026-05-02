import { createRouter, createWebHistory } from 'vue-router'

const routes = [
  {
    path: '/login',
    name: 'Login',
    component: () => import('../views/Login.vue'),
    meta: { public: true },
  },
  {
    path: '/change-password',
    name: 'ChangePassword',
    component: () => import('../views/ChangePassword.vue'),
    meta: { title: '修改密码', allowMustChange: true },
  },
  {
    path: '/setup-project',
    name: 'SetupProject',
    component: () => import('../views/SetupProject.vue'),
    meta: { title: '系统初始化', allowMustChange: true, allowNoProject: true },
  },
  {
    path: '/',
    component: () => import('../layouts/MainLayout.vue'),
    children: [
      { path: '', redirect: '/my-project/overview' },
      { path: 'dashboard', name: 'Dashboard', component: () => import('../views/DashboardRouter.vue'), meta: { title: '工作台' } },
      { path: 'devices', name: 'Devices', component: () => import('../views/Devices.vue'), meta: { title: '设备管理' } },
      { path: 'device-map', name: 'DeviceMap', component: () => import('../views/DeviceMapView.vue'), meta: { title: '设备地图' } },
      { path: 'pending-devices', redirect: () => ({ path: '/devices', query: { tab: 'stranger' } }) },
      { path: 'trajectory', name: 'Trajectory', component: () => import('../views/Trajectory.vue'), meta: { title: '历史轨迹' } },
      { path: 'device-bindings', name: 'DeviceBindings', component: () => import('../views/DeviceBindings.vue'), meta: { title: '设备绑定' } },
      { path: 'personnel', name: 'Personnel', component: () => import('../views/Personnel.vue'), meta: { title: '人员管理' } },
      { path: 'map', name: 'MapView', component: () => import('../views/MapView.vue'), meta: { title: '设备/人员地图' } },
      { path: 'map-management', name: 'MapManagement', component: () => import('../views/MapManagement.vue'), meta: { title: '区域管理' } },
      { path: 'patrol-routes', name: 'PatrolRoutes', component: () => import('../views/PatrolRoutes.vue'), meta: { title: '巡更点位/路线' } },
      { path: 'patrol-plans', name: 'PatrolPlans', component: () => import('../views/PatrolPlans.vue'), meta: { title: '巡更计划' } },
      { path: 'patrol-tasks', name: 'PatrolTasks', component: () => import('../views/PatrolTasks.vue'), meta: { title: '巡更任务' } },
      { path: 'patrol-exceptions', name: 'PatrolExceptions', component: () => import('../views/PatrolExceptions.vue'), meta: { title: '巡更异常' } },
      { path: 'work-orders', name: 'WorkOrders', component: () => import('../views/WorkOrders.vue'), meta: { title: '服务工单' } },
      { path: 'alarms/realtime', name: 'AlarmsRealtime', component: () => import('../views/AlarmsRealtime.vue'), meta: { title: '实时告警' } },
      { path: 'alarms/history', name: 'AlarmsHistory', component: () => import('../views/AlarmsHistory.vue'), meta: { title: '历史告警' } },
      { path: 'alarms/rules', name: 'AlarmRules', component: () => import('../views/AlarmRules.vue'), meta: { title: '告警规则 (旧)', role: 'admin' } },
      { path: 'alarm-rule-templates', name: 'AlarmRuleTemplates', component: () => import('../views/AlarmRuleTemplates.vue'), meta: { title: '告警规则', role: 'admin' } },
      { path: 'recordings', name: 'Recordings', component: () => import('../views/Recordings.vue'), meta: { title: '录音管理' } },
      { path: 'product-types', name: 'ProductTypes', component: () => import('../views/ProductTypes.vue'), meta: { title: '产品类型库', role: 'admin' } },
      { path: 'my-project', redirect: '/my-project/overview' },
      { path: 'my-project/:tab', name: 'MyProject', component: () => import('../views/MyProject.vue'), meta: { title: '我的项目' } },
      { path: 'me', name: 'PersonalCenter', component: () => import('../views/PersonalCenter.vue'), meta: { title: '个人中心' } },
      { path: 'users', name: 'Users', component: () => import('../views/Users.vue'), meta: { title: '账户管理', role: 'admin' } },
      { path: 'roles', name: 'RolesPermissions', component: () => import('../views/RolesPermissions.vue'), meta: { title: '角色与权限', role: 'admin' } },
      { path: 'units', name: 'UnitManagement', component: () => import('../views/UnitManagement.vue'), meta: { title: '单位管理', role: 'admin' } },
      { path: 'projects', redirect: '/projects/basic' },
      { path: 'projects/:tab', name: 'ProjectInfo', component: () => import('../views/ProjectInfo.vue'), meta: { title: '项目信息', role: 'admin' } },
      { path: 'projects-legacy', name: 'ProjectManagementLegacy', component: () => import('../views/ProjectManagement.vue'), meta: { title: '项目管理 (旧)', role: 'admin' } },
      // 阶段 3: 系统与网关 (系统管理菜单指向这里)
      { path: 'gateways', name: 'SystemsGateways', component: () => import('../views/SystemsGateways.vue'), meta: { title: '系统与网关', role: 'admin' } },
      { path: 'gateways-legacy', name: 'GatewaysLegacy', component: () => import('../views/Gateways.vue'), meta: { title: '网关列表 (旧)', role: 'admin' } },
      { path: 'gateways/:id', name: 'GatewayDetail', component: () => import('../views/GatewayDetail.vue'), meta: { title: '网关详情', role: 'admin' } },
      { path: 'drivers', name: 'Drivers', component: () => import('../views/Drivers.vue'), meta: { title: '驱动仓库', role: 'admin' } },
      { path: 'edge-targets', name: 'EdgeTargets', component: () => import('../views/EdgeTargets.vue'), meta: { title: '驱动指派', role: 'admin' } },
    ],
  },
]

const router = createRouter({
  history: createWebHistory(),
  routes,
})

router.beforeEach((to) => {
  const token = localStorage.getItem('netflex_token')
  if (!to.meta.public && !token) {
    return { name: 'Login' }
  }
  // 首次登录强制改密: 必须先到 /change-password
  if (token) {
    let userStr = localStorage.getItem('netflex_user')
    if (userStr) {
      try {
        const u = JSON.parse(userStr)
        if (u.must_change_password && !to.meta.allowMustChange && to.name !== 'Login') {
          return { name: 'ChangePassword' }
        }
      } catch { /* ignore */ }
    }
  }
})

// 项目未初始化守卫 (独立 after hook, 允许异步拉取): 若 /api/projects 返空,
// 且当前路由不是 /setup-project, 则跳转引导页。只在登录后触发。
router.beforeEach(async (to) => {
  const token = localStorage.getItem('netflex_token')
  if (!token) return
  if (to.meta.public || to.meta.allowNoProject) return
  if (to.name === 'Login' || to.name === 'SetupProject' || to.name === 'ChangePassword') return
  // 缓存: 只在会话首次校验一次, 后续由 SetupProject 创建成功后刷新
  if (window.__netflex_project_inited === true) return
  try {
    const resp = await fetch('/api/projects', {
      headers: { Authorization: `Bearer ${token}` },
    })
    if (resp.ok) {
      const data = await resp.json()
      const list = Array.isArray(data) ? data : (data.items || [])
      if (list.length === 0) {
        return { name: 'SetupProject' }
      }
      window.__netflex_project_inited = true
    }
  } catch { /* 网络失败不强制跳转 */ }
})

export default router
