<template>
  <div class="layout">
    <!-- Top Nav -->
    <header class="topnav">
      <div class="topnav-left">
        <button class="sidebar-toggle" @click="sidebarCollapsed = !sidebarCollapsed">
          <component :is="sidebarCollapsed ? PanelLeftOpen : PanelLeftClose" :size="20" />
        </button>
        <div class="brand">
          <Radio :size="20" class="brand-icon" />
          <span class="brand-name">NETFLEX</span>
        </div>
      </div>
      <div class="topnav-right">
        <span class="user-role">{{ roleLabel }}</span>
        <div class="notif-wrap" @click="toggleNotifPanel">
          <button class="theme-btn" :title="'通知'">
            <Bell :size="18" />
          </button>
          <span class="notif-badge" v-if="unreadCount > 0">{{ unreadCount > 99 ? '99+' : unreadCount }}</span>
          <div class="notif-panel" v-show="showNotifPanel" @click.stop>
            <div class="notif-panel-header">
              <span class="notif-panel-title">通知</span>
              <button v-if="unreadCount > 0" class="notif-mark-all" @click="markAllRead">全部已读</button>
            </div>
            <div class="notif-list" v-if="notifications.length > 0">
              <div
                v-for="n in notifications"
                :key="n.id"
                class="notif-item"
                :class="{ unread: !n.read }"
                @click="handleNotifClick(n)"
              >
                <div class="notif-icon-wrap" :class="n.type">
                  <component :is="notifIcon(n.type)" :size="14" />
                </div>
                <div class="notif-body">
                  <div class="notif-title">{{ n.title }}</div>
                  <div class="notif-time">{{ fmtTime(n.created_at) }}</div>
                </div>
                <span class="notif-dot" v-if="!n.read"></span>
              </div>
            </div>
            <div class="notif-empty" v-else>暂无通知</div>
          </div>
        </div>
        <button class="theme-btn" @click="toggleTheme" :title="isDark ? '浅色模式' : '深色模式'">
          <component :is="isDark ? Sun : Moon" :size="18" />
        </button>
        <div class="user-menu" @click="showUserMenu = !showUserMenu">
          <div class="avatar">{{ userInitial }}</div>
          <span class="user-name">{{ auth.user?.realname || auth.user?.account }}</span>
          <ChevronDown :size="16" />
          <div class="dropdown" v-show="showUserMenu">
            <div class="dropdown-item" @click.stop="goPersonalCenter">
              <User :size="16" />
              个人中心
            </div>
            <div class="dropdown-item" @click.stop="goChangePassword">
              <KeyRound :size="16" />
              修改密码
            </div>
            <div class="dropdown-divider"></div>
            <div class="dropdown-item" @click.stop="handleLogout">
              <LogOut :size="16" />
              退出登录
            </div>
          </div>
        </div>
      </div>
    </header>

    <!-- Sidebar (三分区: 我的项目 / 业务应用 / 系统管理) -->
    <aside class="sidebar" :class="{ collapsed: sidebarCollapsed }">
      <nav class="sidebar-nav">
        <!-- Sprint 2: 大屏入口 (置顶, a target=NetflexOverview 同名复用 Dec 27) -->
        <a class="nav-bigscreen"
           :href="bigScreenUrl"
           target="NetflexOverview" rel="noopener"
           :title="sidebarCollapsed ? '项目可视化' : ''">
          <MonitorPlay :size="18" />
          <span class="nav-label" v-show="!sidebarCollapsed">项目可视化</span>
        </a>
        <div v-for="sec in menuSections" :key="sec.key" class="nav-section">
          <div v-if="!sidebarCollapsed" class="nav-section-head"
               @click="toggleSection(sec.key)">
            <component :is="sec.icon" :size="14" class="nav-section-icon" />
            <span class="nav-section-label">{{ sec.label }}</span>
            <ChevronDown :size="12" class="nav-section-chevron"
                         :class="{ collapsed: collapsedSections[sec.key] }" />
          </div>
          <div v-if="sidebarCollapsed || !collapsedSections[sec.key]" class="nav-section-body">
            <template v-for="(it, idx) in sec.items" :key="idx">
              <div v-if="it.groupLabel" class="nav-group-label">{{ it.groupLabel }}</div>
              <!-- v0.6: 父项 (含 children, 如告警中心) -->
              <template v-else-if="it.children">
                <div
                  class="nav-item nav-parent"
                  :class="{ active: isActive(it.path) }"
                  :title="sidebarCollapsed ? it.label : ''"
                  @click="handleParentClick(it)"
                >
                  <component :is="it.icon" :size="18" />
                  <span class="nav-label" v-show="!sidebarCollapsed">{{ it.label }}</span>
                  <ChevronDown
                    v-show="!sidebarCollapsed"
                    :size="12"
                    class="nav-item-chevron"
                    :class="{ collapsed: !isItemExpanded(it.path) }"
                  />
                </div>
                <div
                  v-show="!sidebarCollapsed && isItemExpanded(it.path)"
                  class="nav-children"
                >
                  <router-link
                    v-for="ch in it.children" :key="ch.path"
                    :to="ch.path"
                    class="nav-item nav-subitem"
                    :class="{ active: isActive(ch.path) }"
                  >
                    <component :is="ch.icon" :size="14" />
                    <span class="nav-label">{{ ch.label }}</span>
                  </router-link>
                </div>
              </template>
              <!-- leaf 项 -->
              <router-link
                v-else-if="it.path"
                :to="it.path"
                class="nav-item"
                :class="{ active: isActive(it.path) }"
                :title="sidebarCollapsed ? it.label : ''"
              >
                <component :is="it.icon" :size="18" />
                <span class="nav-label" v-show="!sidebarCollapsed">{{ it.label }}</span>
              </router-link>
            </template>
          </div>
        </div>
      </nav>
    </aside>

    <!-- Content -->
    <main class="content" :class="{ 'sidebar-collapsed': sidebarCollapsed }">
      <router-view />
    </main>
  </div>
</template>

<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useRouter, useRoute } from 'vue-router'
import { useAuthStore } from '../stores/auth'
import { useProjectStore } from '../stores/project'
import { api } from '../api'
import {
  Radio, PanelLeftClose, PanelLeftOpen, Sun, Moon,
  ChevronDown, LogOut, Bell, User, KeyRound,
  LayoutDashboard, Users, MapPin, Shield, Radio as RadioIcon,
  ClipboardList, UserCog, Link, Package, CalendarClock, Route,
  Map, Building, Building2, AlertTriangle, History, SlidersHorizontal, Wrench, Mic, Briefcase,
  LocateFixed, Send, BookText,
  HardDrive, Server, ShieldCheck, Network,
  MonitorPlay,  // Sprint 2: 大屏入口图标
  BarChart3,    // v0.6 告警中心: 告警分析
  Activity, Gauge, List,   // S1-3 设备中心
} from 'lucide-vue-next'

const router = useRouter()
const auth = useAuthStore()
const projectStore = useProjectStore()

const sidebarCollapsed = ref(false)
const showUserMenu = ref(false)
const showNotifPanel = ref(false)
const isDark = ref(document.documentElement.classList.contains('dark'))

// ── Notifications ──
const unreadCount = ref(0)
const notifications = ref([])
let pollTimer = null

function notifIcon(type) {
  if (type === 'alarm') return AlertTriangle
  if (type === 'work_order') return Wrench
  if (type === 'patrol') return ClipboardList
  return Bell
}

function fmtTime(s) {
  if (!s) return ''
  return s.replace('T', ' ').replace(/:\d{2}(\.\d+)?Z?$/, '')
}

async function fetchUnreadCount() {
  try {
    const res = await api.get('/api/notifications/unread-count')
    unreadCount.value = res.count || 0
  } catch { /* ignore */ }
}

async function fetchNotifications() {
  try {
    const res = await api.get('/api/notifications?page_size=20')
    notifications.value = res.items || []
  } catch { notifications.value = [] }
}

function toggleNotifPanel() {
  showNotifPanel.value = !showNotifPanel.value
  if (showNotifPanel.value) fetchNotifications()
}

async function handleNotifClick(n) {
  if (!n.read) {
    try {
      await api.put(`/api/notifications/${n.id}/read`)
      n.read = true
      unreadCount.value = Math.max(0, unreadCount.value - 1)
    } catch { /* ignore */ }
  }
  showNotifPanel.value = false
  if (n.ref_type === 'work_order') router.push('/work-orders')
  else if (n.ref_type === 'alarm') router.push('/alarm-center')
  else if (n.ref_type === 'patrol_exception') router.push('/patrol/exceptions')
}

async function markAllRead() {
  try {
    await api.put('/api/notifications/read-all')
    unreadCount.value = 0
    notifications.value.forEach(n => n.read = true)
  } catch { /* ignore */ }
}

const userInitial = computed(() => {
  const name = auth.user?.realname || auth.user?.account || '?'
  return name.charAt(0).toUpperCase()
})

const roleLabels = { admin: '管理员', service: '服务单位', fire: '消防单位', operator: '运营单位' }
const roleLabel = computed(() => roleLabels[auth.user?.role] || '')

// 三分区导航 (每区可折叠)
const collapsedSections = ref(
  JSON.parse(localStorage.getItem('netflex_menu_collapsed') || '{}')
)
function toggleSection(key) {
  collapsedSections.value[key] = !collapsedSections.value[key]
  localStorage.setItem('netflex_menu_collapsed', JSON.stringify(collapsedSections.value))
}
function isActive(path) {
  return $route.path === path || $route.path.startsWith(path + '/')
}
const $route = useRoute()

// v0.6: 二级菜单展开状态 (parent path -> collapsed?). 默认: 当前路由在 parent 下则自动展开
const collapsedItems = ref(
  JSON.parse(localStorage.getItem('netflex_menu_items_collapsed') || '{}')
)
function isItemExpanded(path) {
  if (collapsedItems.value[path] !== undefined) return !collapsedItems.value[path]
  return $route.path === path || $route.path.startsWith(path + '/')
}
function toggleItem(path) {
  const expanded = isItemExpanded(path)
  collapsedItems.value[path] = expanded  // 当前展开 -> collapsed=true
  localStorage.setItem('netflex_menu_items_collapsed', JSON.stringify(collapsedItems.value))
}
function handleParentClick(it) {
  // sidebar 收起态: 点父项 = 跳转 (无法展开子菜单)
  if (sidebarCollapsed.value && it.path) { router.push(it.path); return }
  // 展开态: 仅切换 children 展开 (不跳转, 由 children 处理导航)
  if (it.path) toggleItem(it.path)
}

const menuSections = computed(() => {
  const sections = [
    {
      key: 'my', label: '我的项目', icon: Briefcase,
      items: [
        { path: '/project-overview',     label: '项目总览', icon: LayoutDashboard },
        {
          path: '/location-map', label: '定位地图', icon: Map,
          children: [
            { path: '/location-map/realtime', label: '实时定位', icon: Activity },
            { path: '/location-map/history',  label: '历史轨迹', icon: History },
          ],
        },
        {
          path: '/alarm-center', label: '告警中心', icon: AlertTriangle,
          children: [
            { path: '/alarm-center/overview',  label: '告警概览', icon: LayoutDashboard },
            { path: '/alarm-center/realtime',  label: '实时告警', icon: Bell },
            { path: '/alarm-center/history',   label: '历史告警', icon: History },
            { path: '/alarm-center/analytics', label: '告警分析', icon: BarChart3 },
          ],
        },
        {
          path: '/device-center', label: '设备中心', icon: Activity,
          children: [
            { path: '/device-center/overview',  label: '设备概览', icon: LayoutDashboard },
            { path: '/device-center/topology',  label: '系统拓扑', icon: Network },
            { path: '/device-center/list',      label: '设备列表', icon: List },
            { path: '/device-center/dashboard', label: '实时看板', icon: Gauge },
          ],
        },
      ],
    },
    {
      key: 'biz', label: '业务应用', icon: ClipboardList,
      items: [
        { path: '/patrol', label: '巡更管理', icon: Route, children: [
          { path: '/patrol/dashboard',  label: '巡更工作台', icon: LayoutDashboard },
          { path: '/patrol/analytics',  label: '业务分析',   icon: BarChart3 },
          { path: '/patrol/tasks',      label: '巡更任务',   icon: ClipboardList },
          { path: '/patrol/exceptions', label: '异常处置',   icon: AlertTriangle },
          { path: '/patrol/plans',      label: '巡更计划',   icon: CalendarClock },
          { path: '/patrol/locations',  label: '点位与路线', icon: MapPin },
          { path: '/patrol/settings',   label: '参数配置',   icon: SlidersHorizontal },
        ] },
        { path: '/work-orders', label: '服务工单', icon: Wrench, children: [
          { path: '/work-orders/analytics',  label: '统计分析', icon: BarChart3 },
          { path: '/work-orders/dispatch',   label: '即时派单', icon: Send },
          { path: '/work-orders/list',       label: '工单列表', icon: ClipboardList },
          { path: '/work-orders/dictionary', label: '内容字典', icon: BookText },
        ] },
        { path: '/call-recordings', label: '通话录音', icon: Mic, children: [
          { path: '/call-recordings/analysis', label: '数据分析', icon: BarChart3 },
          { path: '/call-recordings/list',     label: '通话列表', icon: List },
        ] },
      ],
    },
  ]
  if (auth.isAdmin) {
    sections.push({
      key: 'sys', label: '系统管理', icon: SlidersHorizontal,
      items: [
        { groupLabel: '基础信息' },
        { path: '/projects', label: '项目信息', icon: Briefcase },
        { groupLabel: '系统构建' },
        { path: '/gateways', label: '系统与网关', icon: Server },
        { path: '/product-types', label: '产品类型库', icon: Package },
        { path: '/drivers', label: '驱动仓库', icon: HardDrive },
        { path: '/devices', label: '设备管理', icon: RadioIcon },
        { path: '/device-map', label: '设备地图', icon: LocateFixed },
        { groupLabel: '规则' },
        { path: '/health-rules', label: '健康度规则', icon: SlidersHorizontal },
        { path: '/alarm-rule-templates', label: '告警规则', icon: SlidersHorizontal },
        { groupLabel: '安全与审计' },
        { path: '/users', label: '账户管理', icon: UserCog },
        { path: '/roles', label: '角色与权限', icon: ShieldCheck },
      ],
    })
  }
  return sections
})

// Sprint 2: 大屏 URL (带当前 project_id)
const bigScreenUrl = computed(() => {
  const pid = projectStore.currentProjectId
  return pid ? `/overview-screen?project_id=${pid}` : '/overview-screen'
})

function toggleTheme() {
  isDark.value = !isDark.value
  document.documentElement.classList.toggle('dark', isDark.value)
  localStorage.setItem('theme', isDark.value ? 'dark' : 'light')
}

function handleLogout() {
  auth.logout()
  router.push('/login')
}

function goPersonalCenter() {
  showUserMenu.value = false
  router.push('/me')
}

function goChangePassword() {
  showUserMenu.value = false
  router.push('/change-password')
}

// Restore theme
if (localStorage.getItem('theme') === 'dark') {
  document.documentElement.classList.add('dark')
  isDark.value = true
}

// Close dropdowns on outside click
document.addEventListener('click', (e) => {
  if (!e.target.closest('.user-menu')) showUserMenu.value = false
  if (!e.target.closest('.notif-wrap')) showNotifPanel.value = false
})

// 本地单项目, 不再需要切换器 (2026-04-22 菜单重构)
// Poll unread count every 30s
onMounted(() => {
  fetchUnreadCount()
  pollTimer = setInterval(fetchUnreadCount, 30000)
  projectStore.fetchProjects()  // 仍加载, 其它页可能用 currentProjectId 做筛选
})
onUnmounted(() => {
  if (pollTimer) clearInterval(pollTimer)
})
</script>

<style scoped>
.layout {
  min-height: 100vh;
}

/* ── TopNav ── */
.topnav {
  position: fixed;
  top: 0;
  left: 0;
  right: 0;
  height: var(--topnav-h);
  background: var(--nav-bg);
  backdrop-filter: blur(20px);
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 0 20px;
  z-index: 100;
}

.topnav-left {
  display: flex;
  align-items: center;
  gap: 16px;
}

.sidebar-toggle {
  width: 36px;
  height: 36px;
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  background: var(--surface);
  color: var(--text-2);
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all var(--duration) var(--ease);
}

.sidebar-toggle:hover {
  background: var(--surface-hover);
  color: var(--text);
}

.brand {
  display: flex;
  align-items: center;
  gap: 10px;
}

.brand-icon { color: var(--accent); }

.brand-name {
  font-size: 16px;
  font-weight: 700;
  letter-spacing: 2px;
}

.topnav-right {
  display: flex;
  align-items: center;
  gap: 16px;
}

.user-role {
  font-size: 13px;
  color: var(--text-3);
  padding: 4px 10px;
  background: var(--surface);
  border-radius: var(--radius-sm);
}

.theme-btn {
  width: 36px;
  height: 36px;
  border: 1px solid var(--border);
  border-radius: var(--radius-sm);
  background: var(--surface);
  color: var(--text-2);
  cursor: pointer;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: all var(--duration) var(--ease);
}

.theme-btn:hover {
  background: var(--surface-hover);
  color: var(--text);
}

.user-menu {
  display: flex;
  align-items: center;
  gap: 8px;
  cursor: pointer;
  padding: 4px 8px;
  border-radius: var(--radius-sm);
  position: relative;
  transition: background var(--duration) var(--ease);
}

.user-menu:hover { background: var(--surface); }

.avatar {
  width: 32px;
  height: 32px;
  border-radius: 50%;
  background: var(--accent);
  color: white;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 14px;
  font-weight: 600;
}

.user-name {
  font-size: 14px;
  font-weight: 500;
}

.dropdown {
  position: absolute;
  top: 100%;
  right: 0;
  margin-top: 8px;
  background: var(--white);
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  box-shadow: var(--shadow-dropdown);
  min-width: 150px;
  padding: 6px;
  z-index: 200;
}

.dropdown-item {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 14px;
  border-radius: var(--radius-sm);
  font-size: 14px;
  color: var(--text-2);
  cursor: pointer;
  transition: all var(--duration) var(--ease);
}

.dropdown-item:hover {
  background: var(--surface);
  color: var(--text);
}

.dropdown-divider {
  height: 1px;
  background: var(--border-light);
  margin: 4px 0;
}

/* ── Sidebar ── */
.sidebar {
  position: fixed;
  top: var(--topnav-h);
  left: 0;
  bottom: 0;
  width: var(--sidebar-w);
  background: var(--bg);
  border-right: 1px solid var(--border-light);
  padding: 16px 12px;
  transition: width var(--duration) var(--ease);
  z-index: 90;
  overflow-x: hidden;
  /* 需求: 内容超长可垂直滚动, 但隐藏滚动条 */
  overflow-y: auto;
  scrollbar-width: none;          /* Firefox */
  -ms-overflow-style: none;       /* 旧 Edge/IE */
}
.sidebar::-webkit-scrollbar {     /* Chrome/Edge/Safari */
  width: 0;
  height: 0;
  display: none;
}

.sidebar.collapsed {
  width: var(--sidebar-collapsed-w);
}

/* Sprint 2: 大屏入口 (sidebar 顶部 special link) */
.nav-bigscreen {
  display: flex; align-items: center; gap: 10px;
  margin: 8px 12px; padding: 10px 12px;
  border-radius: 8px; cursor: pointer;
  background: linear-gradient(135deg, rgba(6,182,212,0.12), rgba(139,92,246,0.12));
  border: 1px solid rgba(6,182,212,0.2);
  color: #06b6d4; text-decoration: none; font-size: 13px; font-weight: 500;
  transition: all 0.2s;
}
.nav-bigscreen:hover {
  background: linear-gradient(135deg, rgba(6,182,212,0.20), rgba(139,92,246,0.20));
  border-color: rgba(6,182,212,0.4);
}
.sidebar.collapsed .nav-bigscreen {
  justify-content: center; padding: 10px 0; margin: 8px 8px;
}

.sidebar-nav {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.nav-section { margin-bottom: 8px; }
.nav-section-head {
  display: flex; align-items: center; gap: 6px;
  padding: 10px 12px 6px; cursor: pointer;
  font-size: 12px; color: var(--text-3);
  text-transform: uppercase; letter-spacing: 1px;
  user-select: none;
}
.nav-section-head:hover { color: var(--text-2); }
.nav-section-icon { color: var(--text-3); }
.nav-section-label { flex: 1; font-weight: 600; }
.nav-section-chevron { transition: transform 0.15s; }
.nav-section-chevron.collapsed { transform: rotate(-90deg); }
.nav-section-body { display: flex; flex-direction: column; gap: 2px; padding-left: 2px; }
.nav-group-label {
  font-size: 11px; color: var(--text-3);
  padding: 8px 12px 4px; margin-top: 4px;
  border-top: 1px dashed var(--border-light);
  letter-spacing: 0.5px;
}
.nav-group-label:first-child { border-top: none; margin-top: 0; }

.sidebar.collapsed .nav-section-head,
.sidebar.collapsed .nav-group-label { display: none; }

.nav-item {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 10px 12px;
  border-radius: var(--radius-sm);
  font-size: 14px;
  color: var(--text-2);
  transition: all var(--duration) var(--ease);
  white-space: nowrap;
}

.nav-item:hover {
  background: var(--surface);
  color: var(--text);
}

.nav-item.active {
  background: var(--surface);
  color: var(--text);
  font-weight: 600;
}

.nav-label {
  overflow: hidden;
}

/* v0.6: 二级菜单 (父项 + children) */
.nav-parent { cursor: pointer; }
.nav-item-chevron {
  margin-left: auto;
  color: var(--text-3);
  transition: transform 0.15s;
  flex-shrink: 0;
}
.nav-item-chevron.collapsed { transform: rotate(-90deg); }
.nav-children {
  display: flex; flex-direction: column;
  gap: 2px;
  margin: 2px 0 4px 14px;
  padding-left: 12px;
  border-left: 1px dashed var(--border-light);
}
.nav-subitem {
  padding: 7px 10px;
  font-size: 13px;
  color: var(--text-2);
}
.nav-subitem.active {
  background: var(--surface);
  color: var(--text);
  font-weight: 600;
}

/* ── Content ── */
/* 固定视口:window 不滚,内部 PageLayout 自己管滚动 */
.content {
  position: fixed;
  top: var(--topnav-h);
  left: var(--sidebar-w);
  right: 0;
  bottom: 0;
  padding: 0;
  overflow: hidden;
  display: flex;
  flex-direction: column;
  transition: left var(--duration) var(--ease);
  background: var(--bg);
}

.content.sidebar-collapsed {
  left: var(--sidebar-collapsed-w);
}

/* 让直接子 view (router-view 的组件) 占满 content */
.content > * {
  flex: 1;
  min-height: 0;
}

/* ── Notification Bell ── */
.notif-wrap {
  position: relative;
}

.notif-badge {
  position: absolute;
  top: -4px;
  right: -6px;
  min-width: 18px;
  height: 18px;
  padding: 0 5px;
  border-radius: 9px;
  background: var(--danger, #ef4444);
  color: #fff;
  font-size: 11px;
  font-weight: 600;
  display: flex;
  align-items: center;
  justify-content: center;
  pointer-events: none;
  line-height: 1;
}

.notif-panel {
  position: absolute;
  top: calc(100% + 8px);
  right: 0;
  width: 360px;
  max-height: 440px;
  background: var(--white);
  border: 1px solid var(--border);
  border-radius: var(--radius-md);
  box-shadow: var(--shadow-dropdown);
  z-index: 200;
  display: flex;
  flex-direction: column;
}

.notif-panel-header {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 14px 16px;
  border-bottom: 1px solid var(--border-light);
}

.notif-panel-title {
  font-size: 15px;
  font-weight: 600;
}

.notif-mark-all {
  font-size: 13px;
  color: var(--accent);
  background: none;
  border: none;
  cursor: pointer;
  padding: 2px 6px;
  border-radius: 4px;
}

.notif-mark-all:hover {
  background: var(--accent-bg);
}

.notif-list {
  overflow-y: auto;
  flex: 1;
}

.notif-item {
  display: flex;
  align-items: flex-start;
  gap: 10px;
  padding: 12px 16px;
  cursor: pointer;
  transition: background var(--duration) var(--ease);
  position: relative;
}

.notif-item:hover {
  background: var(--surface);
}

.notif-item.unread {
  background: var(--surface-hover, rgba(0,0,0,0.02));
}

.notif-icon-wrap {
  width: 28px;
  height: 28px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  margin-top: 2px;
}

.notif-icon-wrap.alarm {
  background: var(--danger-bg, #fef2f2);
  color: var(--danger, #ef4444);
}

.notif-icon-wrap.work_order {
  background: var(--accent-bg, #eff6ff);
  color: var(--accent, #3b82f6);
}

.notif-icon-wrap.patrol {
  background: var(--warning-bg, #fffbeb);
  color: var(--warning, #f59e0b);
}

.notif-body {
  flex: 1;
  min-width: 0;
}

.notif-title {
  font-size: 13px;
  color: var(--text);
  line-height: 1.4;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}

.notif-time {
  font-size: 12px;
  color: var(--text-3);
  margin-top: 2px;
}

.notif-dot {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: var(--accent, #3b82f6);
  flex-shrink: 0;
  margin-top: 6px;
}

.notif-empty {
  padding: 40px 16px;
  text-align: center;
  color: var(--text-3);
  font-size: 14px;
}
</style>
