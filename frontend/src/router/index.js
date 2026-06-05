import { createRouter, createWebHistory } from 'vue-router'
import { useAuthStore } from '../stores/auth'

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
    // Sprint 2: 大屏 (独立路由, 无 MainLayout, 新开 tab 用)
    path: '/overview-screen',
    name: 'OverviewScreen',
    component: () => import('../views/OverviewScreen.vue'),
    meta: { title: '项目总览大屏', bigScreen: true },
  },
  {
    // Sprint 5: 室内楼层模式 (大屏内独立路由)
    path: '/indoor-screen',
    name: 'IndoorView',
    component: () => import('../views/IndoorView.vue'),
    meta: { title: '室内楼层模式', bigScreen: true },
  },
  {
    path: '/',
    component: () => import('../layouts/MainLayout.vue'),
    children: [
      { path: '', redirect: '/project-overview' },
      { path: 'devices', name: 'Devices', component: () => import('../views/Devices.vue'), meta: { title: '设备管理' } },
      { path: 'device-map', name: 'DeviceMap', component: () => import('../views/DeviceMapView.vue'), meta: { title: '设备地图' } },
      { path: 'pending-devices', redirect: () => ({ path: '/devices', query: { tab: 'stranger' } }) },
      // Sprint 2B Plan B (2026-05-27): 旧 Trajectory.vue 已删除, 仅保留重定向兼容旧链接
      { path: 'trajectory', redirect: '/location-map/history' },
      { path: 'patrol', component: () => import('../views/patrol/Patrol.vue'), children: [
        { path: '', redirect: '/patrol/dashboard' },
        { path: 'dashboard',  name: 'PatrolDashboard',  component: () => import('../views/patrol/PatrolDashboard.vue'),  meta: { title: '巡更工作台' } },
        { path: 'locations',  name: 'PatrolLocations',  component: () => import('../views/patrol/PatrolLocations.vue'),  meta: { title: '点位与路线' } },
        { path: 'plans',      name: 'PatrolPlans',      component: () => import('../views/patrol/PatrolPlans.vue'),      meta: { title: '巡更计划' } },
        { path: 'plans/create',   name: 'PatrolPlanCreate', component: () => import('../views/patrol/PatrolPlanEditor.vue'), meta: { title: '新建巡更计划' } },
        { path: 'plans/:id/edit', name: 'PatrolPlanEdit',   component: () => import('../views/patrol/PatrolPlanEditor.vue'), meta: { title: '编辑巡更计划' } },
        { path: 'plans/:id',      name: 'PatrolPlanDetail', component: () => import('../views/patrol/PatrolPlanDetail.vue'), meta: { title: '计划详情' } },
        { path: 'tasks',      name: 'PatrolTasks',      component: () => import('../views/patrol/PatrolTasks.vue'),      meta: { title: '巡更任务' } },
        { path: 'tasks/:id',  name: 'PatrolTaskDetail', component: () => import('../views/patrol/PatrolTaskDetail.vue'), meta: { title: '任务详情' } },
        { path: 'exceptions', name: 'PatrolExceptions', component: () => import('../views/patrol/PatrolExceptions.vue'), meta: { title: '异常处置' } },
        { path: 'analytics',  name: 'PatrolAnalytics',  component: () => import('../views/patrol/PatrolAnalytics.vue'),  meta: { title: '业务分析' } },
        { path: 'settings',   name: 'PatrolSettings',   component: () => import('../views/patrol/PatrolSettings.vue'),   meta: { title: '参数配置' } },
        { path: 'checkpoints',    name: 'PatrolCheckpoints', component: () => import('../views/patrol/CheckpointMapManager.vue'), meta: { title: '巡更点管理' } },
        { path: 'routes/create',  name: 'PatrolRouteCreate',  component: () => import('../views/patrol/RouteMapEditor.vue'),       meta: { title: '新建路线' } },
        { path: 'routes/:id/edit',name: 'PatrolRouteEdit',    component: () => import('../views/patrol/RouteMapEditor.vue'),       meta: { title: '编辑路线' } },
      ]},
      { path: 'work-orders', redirect: '/work-orders/list' },
      { path: 'work-orders/dispatch', name: 'WorkOrderDispatch', component: () => import('../views/work-orders/DispatchWorkbench.vue'), meta: { title: '即时派单' } },
      { path: 'work-orders/list', name: 'WorkOrders', component: () => import('../views/work-orders/OrderList.vue'), meta: { title: '工单列表' } },
      { path: 'work-orders/dictionary', name: 'WorkOrderDictionary', component: () => import('../views/work-orders/Dictionary.vue'), meta: { title: '内容字典' } },
      { path: 'work-orders/analytics', name: 'WorkOrderAnalytics', component: () => import('../views/work-orders/Analytics.vue'), meta: { title: '统计分析' } },
      { path: 'work-orders/:id', name: 'WorkOrderDetail', component: () => import('../views/work-orders/OrderDetail.vue'), meta: { title: '工单详情' } },
      { path: 'health-rules', name: 'HealthRules', component: () => import('../views/HealthRules.vue'), meta: { title: '健康度规则', role: 'admin' } },
      { path: 'alarm-rule-templates', name: 'AlarmRuleTemplates', component: () => import('../views/AlarmRuleTemplates.vue'), meta: { title: '告警规则', role: 'admin' } },
      { path: 'call-recordings', component: () => import('../views/CallRecordings.vue'), meta: { title: '通话录音' }, children: [
        { path: '', redirect: '/call-recordings/analysis' },
        { path: 'analysis', name: 'CallRecordingsAnalysis', component: () => import('../views/CallRecordingsAnalysis.vue'), meta: { title: '数据分析' } },
        { path: 'list',     name: 'CallRecordingsList',     component: () => import('../views/CallRecordingsList.vue'),     meta: { title: '通话列表' } },
      ]},
      { path: 'product-types', name: 'ProductTypes', component: () => import('../views/ProductTypes.vue'), meta: { title: '产品类型库', role: 'admin' } },
      // 2026-05-22 原 /my-project/:tab 聚合页拆为 4 个独立一级菜单
      { path: 'project-overview', name: 'ProjectOverview', component: () => import('../views/ProjectOverview.vue'), meta: { title: '项目总览' } },
      { path: 'system-topology', redirect: '/device-center/topology' },
      {
        path: 'location-map',
        component: () => import('../views/location-map/LocationMapLayout.vue'),
        meta: { title: '定位地图', requiresPermission: 'location:view' },
        children: [
          { path: '', redirect: '/location-map/realtime' },
          { path: 'realtime', name: 'LocationRealtime', component: () => import('../views/location-map/RealtimePositioning.vue'), meta: { title: '实时定位', requiresPermission: 'location:view' } },
          { path: 'history',  name: 'LocationHistory',  component: () => import('../views/location-map/HistoryTrajectory.vue'),  meta: { title: '历史轨迹', requiresPermission: 'location:history' } },
        ],
      },
      { path: 'personnel-locations', redirect: '/location-map/realtime' },
      {
        path: 'alarm-center',
        component: () => import('../views/AlarmCenter.vue'),
        meta: { title: '告警中心' },
        children: [
          { path: '', redirect: '/alarm-center/overview' },
          { path: 'overview',   name: 'AlarmCenterOverview',   component: () => import('../views/AlarmCenterOverview.vue'),  meta: { title: '告警概览' } },
          { path: 'realtime',   name: 'AlarmCenterRealtime',   component: () => import('../views/AlarmCenterRealtime.vue'),  meta: { title: '实时告警' } },
          { path: 'history',    name: 'AlarmCenterHistory',    component: () => import('../views/AlarmCenterHistory.vue'),   meta: { title: '历史告警' } },
          { path: 'detail/:id', name: 'AlarmCenterDetail',     component: () => import('../views/AlarmCenterDetail.vue'),    meta: { title: '告警详情' } },
          { path: 'analytics',  name: 'AlarmCenterAnalytics',  component: () => import('../views/AlarmCenterAnalytics.vue'), meta: { title: '告警分析' } },
        ],
      },
      // S1-3: 设备中心模块 (设备视角的概览/列表/实时看板)
      {
        path: 'device-center',
        component: () => import('../views/DeviceCenter.vue'),
        meta: { title: '设备中心' },
        children: [
          { path: '', redirect: '/device-center/overview' },
          { path: 'overview',  name: 'DeviceCenterOverview',  component: () => import('../views/DeviceCenterOverview.vue'),  meta: { title: '设备概览' } },
          { path: "topology",  name: "DeviceCenterTopology", component: () => import("../views/DeviceCenterTopology.vue"), meta: { title: "系统拓扑" } },
          { path: 'list',      name: 'DeviceCenterList',      component: () => import('../views/DeviceCenterList.vue'),      meta: { title: '设备列表' } },
          { path: 'dashboard', name: 'DeviceCenterDashboard', component: () => import('../views/DeviceCenterDashboard.vue'), meta: { title: '实时看板' } },
        ],
      },
      // 老 /my-project/:tab 兼容: 重定向到对应顶级路由
      { path: 'my-project', redirect: '/project-overview' },
      { path: 'my-project/overview', redirect: '/project-overview' },
      { path: 'my-project/topology', redirect: '/device-center/topology' },
      { path: 'my-project/locations', redirect: '/location-map/realtime' },
      { path: 'my-project/alarm-center', redirect: '/alarm-center' },
      { path: 'me', name: 'PersonalCenter', component: () => import('../views/PersonalCenter.vue'), meta: { title: '个人中心' } },
      { path: 'users', name: 'Users', component: () => import('../views/Users.vue'), meta: { title: '账户管理', role: 'admin' } },
      { path: 'roles', name: 'RolesPermissions', component: () => import('../views/RolesPermissions.vue'), meta: { title: '角色与权限', role: 'admin' } },
      { path: 'projects', redirect: '/projects/basic' },
      { path: 'projects/:tab', name: 'ProjectInfo', component: () => import('../views/ProjectInfo.vue'), meta: { title: '项目信息', role: 'admin' } },
      // 阶段 3: 系统与网关 (系统管理菜单指向这里)
      { path: 'gateways', name: 'SystemsGateways', component: () => import('../views/SystemsGateways.vue'), meta: { title: '系统与网关', role: 'admin' } },
      { path: 'gateways/:id', name: 'GatewayDetail', component: () => import('../views/GatewayDetail.vue'), meta: { title: '网关详情', role: 'admin' } },
      { path: 'drivers', name: 'Drivers', component: () => import('../views/Drivers.vue'), meta: { title: '驱动仓库', role: 'admin' } },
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

// Sprint 0 (2026-05-26): permission-based guard, 兼容旧 role-based meta
router.beforeEach((to) => {
  if (!to.meta.requiresPermission) return
  const auth = useAuthStore()
  if (!auth.hasPermission(to.meta.requiresPermission)) {
    console.warn('[router] denied:', to.fullPath, 'requires', to.meta.requiresPermission)
    return { path: '/' }
  }
})

export default router
