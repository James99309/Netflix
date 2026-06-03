<!--
  项目信息 / 组织构建 Tab
  - 左: 部门树 (默认折叠, 右键菜单操作)
  - 右: 选中部门的人员管理 (A-Z 过滤 + 增删改查 + 转移部门)
-->
<template>
  <div class="org-tab">
    <div class="layout">
      <!-- 左: 树 -->
      <aside class="panel panel-tree">
        <div class="panel-head">
          <strong>组织架构</strong>
          <button class="ctrl ctrl-ghost ctrl-sm" @click="openCreate(null)">
            <Plus :size="13" /> 顶级部门
          </button>
        </div>
        <div class="tree-body">
          <div v-if="loading && !tree.length" class="muted center pad">加载中…</div>
          <div v-else-if="!tree.length" class="muted center pad">
            暂无部门, 点击"顶级部门"开始创建
          </div>
          <TreeNode v-else
                    v-for="(node, idx) in tree"
                    :key="node.id"
                    :node="node"
                    :selected-id="selectedId"
                    :depth="0"
                    :is-last="idx === tree.length - 1"
                    :ancestors-continue="[]"
                    @select="selectNode"
                    @context-menu="onContextMenu" />
        </div>
        <div class="tree-foot muted sm">右键点击部门节点 → 操作菜单</div>
      </aside>

      <!-- 右: 选中部门的人员管理 -->
      <section class="panel panel-personnel">
        <div v-if="!selected" class="empty-state">
          <Users :size="40" />
          <p>选择左侧一个部门查看人员</p>
        </div>
        <template v-else>
          <div class="detail-head">
            <div class="head-info">
              <h2 class="dep-name">{{ selected.name }}</h2>
              <div class="dep-path muted sm">{{ depPath(selected) }}</div>
            </div>
            <button class="ctrl ctrl-primary" @click="openPersonnelDrawer()">
              <Plus :size="13" /> 新建人员
            </button>
          </div>

          <!-- 工具栏: 搜索 + A-Z 过滤 + 统计 (一行) -->
          <div class="toolbar">
            <input v-model="searchName" class="ctrl ctrl-input" style="width:200px"
                   placeholder="搜索姓名" />
            <div class="az-filter">
              <button class="az-btn" :class="{ active: filterLetter === '' }"
                      @click="filterLetter = ''">全部</button>
              <button v-for="L in LETTERS" :key="L"
                      class="az-btn"
                      :class="{ active: filterLetter === L, empty: !letterCounts[L] }"
                      @click="filterLetter = filterLetter === L ? '' : L">
                {{ L }}
              </button>
            </div>
            <span class="muted sm count-badge">
              共 <strong>{{ filteredPersonnel.length }}</strong> / {{ personnel.length }} 人
            </span>
          </div>

          <!-- 人员表格 (滚动) -->
          <div class="table-card">
            <table v-data-table="'org-personnel'" class="data-table">
              <colgroup>
                <col style="width:56px" /><col style="width:11%" /><col style="width:7%" />
                <col style="width:13%" /><col style="width:12%" /><col style="width:14%" />
                <col style="width:16%" /><col style="width:170px" />
              </colgroup>
              <thead>
                <tr>
                  <th>序号</th><th>姓名</th><th>性别</th>
                  <th>职务</th><th>手机号</th><th>邮箱</th>
                  <th>绑定终端</th><th>操作</th>
                </tr>
              </thead>
              <tbody>
                <tr v-if="personnelLoading">
                  <td colspan="8" class="muted center" style="padding:30px">加载中…</td>
                </tr>
                <tr v-else-if="!filteredPersonnel.length">
                  <td colspan="8" class="muted center" style="padding:30px">
                    <template v-if="personnel.length === 0">该部门下暂无人员</template>
                    <template v-else>没有匹配的人员</template>
                  </td>
                </tr>
                <tr v-for="(p, i) in pagedPersonnel" :key="p.id">
                  <td class="mono">{{ (pgPage - 1) * pgSize + i + 1 }}</td>
                  <td>
                    <div class="name-cell">
                      <span class="avatar" :class="avatarGenderClass(p.gender)">
                        {{ firstChar(p.name) }}
                      </span>
                      <span>{{ p.name }}</span>
                    </div>
                  </td>
                  <td>{{ genderText(p.gender) }}</td>
                  <td>{{ p.title || '—' }}</td>
                  <td class="mono">{{ p.phone || '—' }}</td>
                  <td>{{ p.email || '—' }}</td>
                  <td>
                    <template v-if="personnelBindings(p).length">
                      <span v-for="code in personnelBindings(p)" :key="code"
                            class="binding-chip mono">{{ code }}</span>
                    </template>
                    <span v-else class="muted sm">未绑定</span>
                  </td>
                  <td>
                    <button class="btn-icon" @click="openPersonnelDrawer(p)" title="编辑">
                      <Pencil :size="14" />
                    </button>
                    <button class="btn-icon" @click="openBindings(p, $event)" title="对讲机绑定">
                      <Radio :size="14" />
                    </button>
                    <button class="btn-icon" @click="openTransfer(p, $event)" title="转移部门">
                      <ArrowRightLeft :size="14" />
                    </button>
                    <button class="btn-icon danger" @click="askDeletePersonnel(p)" title="删除">
                      <Trash2 :size="14" />
                    </button>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>

          <!-- 分页器 (吸底) -->
          <NfPagination class="pg-bar"
                        :total="filteredPersonnel.length"
                        :page="pgPage"
                        :page-size="pgSize"
                        :page-sizes="[10, 20, 50, 100]"
                        @update:page="pgPage = $event"
                        @update:pageSize="pgSize = $event" />
        </template>
      </section>
    </div>

    <!-- 右键上下文菜单 (部门) -->
    <Teleport to="body">
      <div v-if="ctxMenu.visible" class="ctx-menu"
           :style="{ left: ctxMenu.x + 'px', top: ctxMenu.y + 'px' }"
           @click.stop>
        <button class="ctx-item" @click="onCtxAction('add')">
          <Plus :size="13" /> 添加子部门
        </button>
        <button class="ctx-item" @click="onCtxAction('rename')">
          <Pencil :size="13" /> 重命名
        </button>
        <div class="ctx-sep"></div>
        <button class="ctx-item danger" @click="onCtxAction('delete')">
          <Trash2 :size="13" /> 删除
        </button>
      </div>
    </Teleport>

    <!-- 转移部门 抽屉 -->
    <Teleport to="body">
      <Transition name="drawer-fade">
        <div class="drawer-mask" v-if="xfer.visible" @click.self="closeXfer"></div>
      </Transition>
      <Transition name="drawer-slide">
        <aside class="drawer-panel xfer-drawer" v-if="xfer.visible">
          <header class="drawer-header">
            <h3 class="drawer-title">
              <ArrowRightLeft :size="16" />
              转移人员「{{ xfer.target?.name }}」
            </h3>
            <button class="btn-icon" @click="closeXfer"><X :size="18" /></button>
          </header>

          <div class="xfer-current">
            <span class="muted sm">当前部门:</span>
            <strong>{{ currentDeptOfTarget || '—' }}</strong>
          </div>

          <div class="xfer-search">
            <input v-model="xferSearch" class="ctrl ctrl-input"
                   placeholder="搜索部门名称" />
          </div>

          <div class="xfer-list-wrap">
            <div class="xfer-list-title muted sm">选择目标部门</div>
            <div class="xfer-list">
              <div v-if="!filteredXferDepts.length" class="muted sm bind-empty">
                没有匹配的部门
              </div>
              <button v-for="d in filteredXferDepts" :key="d.id"
                      class="xfer-item"
                      :class="{
                        current: d.id === xfer.target?.department_id,
                        selected: d.id === xferPending?.id,
                      }"
                      :disabled="d.id === xfer.target?.department_id"
                      @click="xferPending = d">
                <span class="xfer-name">{{ d.indent }}{{ d.name }}</span>
                <span v-if="d.id === xfer.target?.department_id"
                      class="muted sm">当前</span>
                <Check v-else-if="d.id === xferPending?.id"
                       :size="14" class="xfer-check" />
              </button>
            </div>
          </div>

          <!-- 底部确认栏: 防误操作, 必须点确认才真正转移 -->
          <footer class="drawer-footer xfer-footer">
            <div class="xfer-preview muted sm">
              <template v-if="xferPending">
                将转移到: <strong>{{ xferPending.indent }}{{ xferPending.name }}</strong>
              </template>
              <template v-else>请先在上方选择目标部门</template>
            </div>
            <div class="xfer-buttons">
              <button class="ctrl ctrl-ghost" :disabled="xferSaving" @click="closeXfer">
                取消
              </button>
              <button class="ctrl ctrl-primary" :disabled="!xferPending || xferSaving"
                      @click="confirmTransfer">
                {{ xferSaving ? '转移中…' : '确认转移' }}
              </button>
            </div>
          </footer>
        </aside>
      </Transition>
    </Teleport>

    <!-- 对讲机绑定 抽屉 -->
    <Teleport to="body">
      <Transition name="drawer-fade">
        <div class="drawer-mask" v-if="bind.visible" @click.self="closeBind"></div>
      </Transition>
      <Transition name="drawer-slide">
        <aside class="drawer-panel bind-drawer" v-if="bind.visible">
          <header class="drawer-header">
            <h3 class="drawer-title">
              <Radio :size="16" />
              {{ bind.target?.name }} · 对讲机绑定
            </h3>
            <button class="btn-icon" @click="closeBind"><X :size="18" /></button>
          </header>

          <!-- 已绑定设备 (此人员当前绑定) -->
          <div class="bind-section">
            <div class="bind-section-title">
              已绑定设备 <span class="count">({{ bind.current.length }})</span>
            </div>
            <div v-if="bind.loading && !bind.current.length" class="muted sm bind-empty">加载中…</div>
            <div v-else-if="!bind.current.length" class="muted sm bind-empty">此人员暂未绑定任何对讲机</div>
            <div v-else class="bind-table-card">
              <table v-data-table="'org-bind'" class="bind-table">
                <colgroup>
                  <col style="width:48px" /><col style="width:28%" /><col style="width:22%" />
                  <col style="width:24%" /><col style="width:80px" />
                </colgroup>
                <thead>
                  <tr>
                    <th>序号</th><th>对讲机ID</th><th>品牌</th><th>型号</th><th>操作</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="(b, i) in sortedCurrentBindings" :key="b.id">
                    <td class="mono">{{ i + 1 }}</td>
                    <td class="mono">{{ b.talkie_id || b.device_code || '#' + b.device_id }}</td>
                    <td>{{ bindBrandOf(b) || '—' }}</td>
                    <td>{{ bindModelOf(b) || '—' }}</td>
                    <td>
                      <button class="ctrl ctrl-danger ctrl-sm" @click="doUnbind(b)">解绑</button>
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>

          <!-- 设备列表 (全部设备, 按 device_code 排序, 不剔除已绑) -->
          <div class="bind-section bind-avail-section">
            <div class="bind-section-title">
              设备列表 <span class="count">(共 {{ filteredDevices.length }} / {{ allDevices.length }} 台)</span>
            </div>
            <div class="bind-search">
              <input v-model="bindSearch.keyword" class="ctrl ctrl-input"
                     placeholder="对讲机ID / 名称 关键字" />
              <NfSelect v-model="bindSearch.brand" :options="brandOptions"
                        placeholder="全部品牌" compact />
              <NfSelect v-model="bindSearch.model" :options="modelOptions"
                        placeholder="全部型号" compact />
            </div>
            <div class="bind-table-card scrollable">
              <table v-data-table="'org-bind'" class="bind-table">
                <colgroup>
                  <col style="width:48px" /><col style="width:28%" /><col style="width:22%" />
                  <col style="width:24%" /><col style="width:80px" />
                </colgroup>
                <thead>
                  <tr>
                    <th>序号</th><th>对讲机ID</th><th>品牌</th><th>型号</th><th>操作</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-if="bind.loading">
                    <td colspan="5" class="muted center" style="padding:20px">加载中…</td>
                  </tr>
                  <tr v-else-if="!filteredDevices.length">
                    <td colspan="5" class="muted center" style="padding:20px">
                      <template v-if="allDevices.length === 0">暂无设备</template>
                      <template v-else>没有匹配的设备</template>
                    </td>
                  </tr>
                  <tr v-for="(d, i) in filteredDevices" :key="d.id"
                      :class="{
                        'row-bound-me': deviceStatus(d) === 'mine',
                        'row-bound-other': deviceStatus(d) === 'other',
                      }">
                    <td class="mono">{{ i + 1 }}</td>
                    <td class="mono">{{ d.talkie_id || d.device_code || '#' + d.id }}</td>
                    <td>{{ d.product_brand || '—' }}</td>
                    <td>{{ d.product_model || '—' }}</td>
                    <td>
                      <button v-if="deviceStatus(d) === 'mine'"
                              class="ctrl ctrl-danger ctrl-sm" @click="doUnbindByDevice(d)">
                        解绑
                      </button>
                      <button v-else-if="deviceStatus(d) === 'other'"
                              class="ctrl ctrl-ghost ctrl-sm" disabled
                              :title="`已被 ${otherBinderName(d)} 绑定`">
                        已占用
                      </button>
                      <button v-else class="ctrl ctrl-primary ctrl-sm" @click="doBind(d)">
                        绑定
                      </button>
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>
        </aside>
      </Transition>
    </Teleport>

    <!-- 新建 / 重命名 部门弹窗 -->
    <Teleport to="body">
      <div class="dialog-mask" v-if="editDialog.visible" @click.self="editDialog.visible = false">
        <div class="dialog">
          <div class="dialog-header">
            <h3>{{ editDialog.mode === 'create' ? '新建部门' : '重命名部门' }}</h3>
            <button class="btn-icon" @click="editDialog.visible = false"><X :size="16" /></button>
          </div>
          <div class="dialog-body">
            <p v-if="editDialog.mode === 'create' && editDialog.parentName"
               class="muted sm" style="margin-bottom:10px">
              上级: <strong>{{ editDialog.parentName }}</strong>
            </p>
            <div class="form-row">
              <label>部门名称 <span class="req">*</span></label>
              <input v-model="editDialog.name" class="ctrl ctrl-input"
                     placeholder="例: 保安一部 / 运维组"
                     @keyup.enter="saveEdit" />
            </div>
            <div v-if="editDialog.error" class="error-box">{{ editDialog.error }}</div>
            <div class="actions">
              <button class="ctrl ctrl-ghost" @click="editDialog.visible = false">取消</button>
              <button class="ctrl ctrl-primary" :disabled="editDialog.saving" @click="saveEdit">
                {{ editDialog.saving ? '保存中…' : '保存' }}
              </button>
            </div>
          </div>
        </div>
      </div>
    </Teleport>

    <!-- 删除部门 确认 (带 has_personnel 选项) -->
    <Teleport to="body">
      <div class="dialog-mask" v-if="deleteDialog.visible" @click.self="deleteDialog.visible = false">
        <div class="dialog">
          <div class="dialog-header">
            <h3>{{ deleteDialog.title || '删除部门' }}</h3>
            <button class="btn-icon" @click="deleteDialog.visible = false"><X :size="16" /></button>
          </div>
          <div class="dialog-body">
            <p>{{ deleteDialog.message }}</p>
            <ul v-if="deleteDialog.options?.length" class="opt-list">
              <li v-for="(opt, i) in deleteDialog.options" :key="i">
                <button class="ctrl"
                        :class="opt.action === 'detach' ? 'ctrl-danger' : 'ctrl-ghost'"
                        @click="handleDeleteOption(opt)">{{ opt.label }}</button>
              </li>
            </ul>
            <div class="actions" v-if="!deleteDialog.options?.length">
              <button class="ctrl ctrl-ghost" @click="deleteDialog.visible = false">取消</button>
              <button class="ctrl ctrl-danger" :disabled="deleteDialog.saving"
                      @click="confirmDelete(null)">
                {{ deleteDialog.saving ? '删除中…' : '确认删除' }}
              </button>
            </div>
          </div>
        </div>
      </div>
    </Teleport>

    <!-- 人员 新建/编辑 抽屉 -->
    <Teleport to="body">
      <Transition name="drawer-fade">
        <div class="drawer-mask" v-if="personnelDrawer.visible" @click.self="closePersonnelDrawer"></div>
      </Transition>
      <Transition name="drawer-slide">
        <aside class="drawer-panel" v-if="personnelDrawer.visible">
          <header class="drawer-header">
            <h3 class="drawer-title">{{ personnelDrawer.editing ? '编辑人员' : '新建人员' }}</h3>
            <button class="btn-icon" @click="closePersonnelDrawer"><X :size="18" /></button>
          </header>
          <form class="drawer-body" @submit.prevent="savePersonnel">
            <!-- 大头像 (跟随性别自动变色, 系统默认无自定义) -->
            <div class="drawer-avatar-row">
              <span class="avatar avatar-lg" :class="avatarGenderClass(personnelForm.gender)">
                {{ firstChar(personnelForm.name) || '?' }}
              </span>
              <div class="muted sm">头像由姓名首字 + 性别色系自动生成</div>
            </div>
            <div class="form-grid-2">
              <div class="form-row">
                <label>姓名 <span class="req">*</span></label>
                <input v-model="personnelForm.name" class="ctrl ctrl-input" placeholder="真实姓名" />
              </div>
              <div class="form-row">
                <label>性别</label>
                <NfSelect v-model="personnelForm.gender" :options="genderOptions" />
              </div>
              <div class="form-row">
                <label>所属部门 <span class="req">*</span></label>
                <!-- 无论新建还是编辑都只读:
                     - 新建: 用户从树里某个部门进来的, 自动挂到该部门即可
                     - 编辑: 迁部门请走 ⇄ 转移按钮 (带两步确认防误操作)
                     2026-05-25 部门必填: 必须在左侧树先选择一个部门再点新建人员 -->
                <div class="ctrl ctrl-input readonly-dept"
                     :class="{ 'input-error': !personnelDrawer.editing && !personnelForm.department_id }">
                  {{ drawerDeptName || '未选择部门' }}
                  <span class="muted sm dept-hint">
                    {{ personnelDrawer.editing ? '改部门请用表格里的 ⇄ 转移' : '将挂到当前选中部门' }}
                  </span>
                </div>
              </div>
              <div class="form-row">
                <label>职务</label>
                <input v-model="personnelForm.title" class="ctrl ctrl-input"
                       placeholder="例: 保安组长 / 运维工程师" />
              </div>
              <div class="form-row">
                <label>手机号</label>
                <input v-model="personnelForm.phone" class="ctrl ctrl-input"
                       :class="{ 'input-error': phoneFieldError }"
                       placeholder="11 位手机号 / 座机 如 021-12345678" />
                <div v-if="phoneFieldError" class="field-error">{{ phoneFieldError }}</div>
              </div>
              <div class="form-row">
                <label>邮箱</label>
                <input v-model="personnelForm.email" type="email" class="ctrl ctrl-input"
                       :class="{ 'input-error': emailFieldError }"
                       placeholder="example@domain.com" />
                <div v-if="emailFieldError" class="field-error">{{ emailFieldError }}</div>
              </div>
              <div class="form-row">
                <label>终端登录账号</label>
                <input v-model="personnelForm.terminal_username" class="ctrl ctrl-input"
                       placeholder="终端业务登录账号（选填）" />
              </div>
              <div class="form-row">
                <label>终端登录密码</label>
                <input v-model="personnelForm.terminal_password" type="password" class="ctrl ctrl-input"
                       :placeholder="personnelDrawer.editing ? '留空不修改' : '终端业务登录密码（选填）'" />
              </div>
            </div>
            <div v-if="personnelFormError" class="error-box">{{ personnelFormError }}</div>
          </form>
          <footer class="drawer-footer">
            <button class="ctrl ctrl-ghost" :disabled="personnelSaving"
                    @click="closePersonnelDrawer">取消</button>
            <button class="ctrl ctrl-primary" :disabled="personnelSaving"
                    @click="savePersonnel">
              {{ personnelSaving ? '保存中…' : (personnelDrawer.editing ? '保存修改' : '创建人员') }}
            </button>
          </footer>
        </aside>
      </Transition>
    </Teleport>

    <NfConfirm v-model:visible="personnelDeleteVisible" title="确认删除"
               :message="`确定删除人员「${personnelDeleteTarget?.name}」?`"
               confirm-text="删除" @confirm="doDeletePersonnel" />
    <NfToast v-model:visible="toast.visible" :message="toast.msg" :type="toast.type" />
  </div>
</template>

<script setup>
import { ref, reactive, computed, onMounted, onBeforeUnmount, watch, provide } from 'vue'
import { Plus, Pencil, Trash2, X, Users, ArrowRightLeft, Radio, Check } from 'lucide-vue-next'
import { api } from '../api'
import NfSelect from '../components/NfSelect.vue'
import NfConfirm from '../components/NfConfirm.vue'
import NfToast from '../components/NfToast.vue'
import NfPagination from '../components/NfPagination.vue'
import TreeNode from '../components/DepartmentTreeNode.vue'

const toast = reactive({ visible: false, msg: '', type: 'success' })
function showToast(msg, type = 'success') { toast.msg = msg; toast.type = type; toast.visible = true }

// ── 树 ──
const loading = ref(true)
const tree = ref([])
const flatMap = ref({})
const selectedId = ref(null)
const selected = ref(null)

// 展开节点 id 集合. 下发给 DepartmentTreeNode 用 inject 读写,
// 这样 loadTree 重建树 / 父级折叠 都不会导致 open 状态丢
const openNodes = reactive(new Set())
provide('openNodes', openNodes)

function rebuildFlatMap() {
  const m = {}
  function walk(nodes, parent) {
    for (const n of nodes) {
      m[n.id] = { ...n, _parent: parent }
      if (n.children) walk(n.children, n)
    }
  }
  walk(tree.value, null)
  flatMap.value = m
}

async function loadTree() {
  loading.value = true
  try {
    tree.value = await api.get('/api/departments/tree')
    rebuildFlatMap()
    if (selectedId.value && !flatMap.value[selectedId.value]) {
      selectedId.value = null; selected.value = null
    } else if (selectedId.value) {
      selected.value = flatMap.value[selectedId.value]
    }
  } catch (e) {
    showToast(e.message || '加载失败', 'error')
  } finally { loading.value = false }
}

function selectNode(n) {
  selectedId.value = n.id
  selected.value = flatMap.value[n.id]
  loadPersonnel(n.id)
}

function depPath(node) {
  const chain = []
  let cur = flatMap.value[node.id]
  while (cur) {
    chain.unshift(cur.name)
    cur = cur._parent ? flatMap.value[cur._parent.id] : null
  }
  return chain.join(' / ')
}

// ── 右键菜单 ──
const ctxMenu = reactive({ visible: false, x: 0, y: 0, node: null })
function onContextMenu(payload) {
  const { event: e, node } = payload
  // 估算菜单尺寸, 超出视口右/下边界时回退显示
  const MENU_W = 150, MENU_H = 108
  const x = e.clientX + MENU_W > window.innerWidth  ? window.innerWidth  - MENU_W - 4 : e.clientX
  const y = e.clientY + MENU_H > window.innerHeight ? window.innerHeight - MENU_H - 4 : e.clientY
  Object.assign(ctxMenu, { visible: true, x, y, node })
}
function closeCtxMenu() { ctxMenu.visible = false; ctxMenu.node = null }
function onCtxAction(action) {
  const n = ctxMenu.node
  closeCtxMenu()
  if (!n) return
  if (action === 'add')    openCreate(n)
  if (action === 'rename') openRename(n)
  if (action === 'delete') askDelete(n)
}

function _globalClickHandler() { closeCtxMenu() }
function _escHandler(e) {
  if (e.key === 'Escape') { closeCtxMenu(); closeXfer(); closeBind() }
}
onMounted(() => {
  document.addEventListener('click', _globalClickHandler)
  document.addEventListener('contextmenu', (e) => {
    // 在树之外右键时关闭菜单 (组件自身的 @contextmenu.prevent 会阻止本处)
    if (ctxMenu.visible) closeCtxMenu()
  }, true)
  document.addEventListener('keydown', _escHandler)
})
onBeforeUnmount(() => {
  document.removeEventListener('click', _globalClickHandler)
  document.removeEventListener('keydown', _escHandler)
})

// ── 部门新建/重命名 ──
const editDialog = reactive({
  visible: false, mode: 'create', target: null, parentName: '',
  name: '', error: '', saving: false,
})
function openCreate(parent) {
  Object.assign(editDialog, {
    visible: true, mode: 'create', target: parent,
    parentName: parent?.name || '', name: '', error: '', saving: false,
  })
}
function openRename(node) {
  Object.assign(editDialog, {
    visible: true, mode: 'rename', target: node,
    parentName: '', name: node.name, error: '', saving: false,
  })
}
async function saveEdit() {
  const name = editDialog.name.trim()
  if (!name) { editDialog.error = '名称不能为空'; return }
  editDialog.saving = true; editDialog.error = ''
  try {
    if (editDialog.mode === 'create') {
      await api.post('/api/departments', { name, parent_id: editDialog.target?.id || null })
      showToast('已创建', 'success')
    } else {
      await api.patch(`/api/departments/${editDialog.target.id}`, { name })
      showToast('已重命名', 'success')
    }
    editDialog.visible = false
    await loadTree()
  } catch (e) {
    editDialog.error = e.message || '保存失败'
  } finally { editDialog.saving = false }
}

// ── 部门删除 ──
async function rawDelete(path) {
  const token = localStorage.getItem('netflex_token')
  const resp = await fetch(path, {
    method: 'DELETE',
    headers: token ? { Authorization: `Bearer ${token}` } : {},
  })
  const data = await resp.json().catch(() => ({}))
  return { ok: resp.ok, status: resp.status, data }
}
const deleteDialog = reactive({
  visible: false, title: '', target: null, message: '', options: null, saving: false,
})
function askDelete(node) {
  Object.assign(deleteDialog, {
    visible: true, title: `删除 "${node.name}"`, target: node,
    message: `确定删除部门 "${node.name}"? 此操作不可撤销。`,
    options: null, saving: false,
  })
}
async function confirmDelete(url) {
  if (!deleteDialog.target) return
  deleteDialog.saving = true
  try {
    const { ok, status, data } = await rawDelete(url || `/api/departments/${deleteDialog.target.id}`)
    if (ok) {
      deleteDialog.visible = false
      showToast('已删除', 'success')
      if (selectedId.value === deleteDialog.target.id) {
        selectedId.value = null; selected.value = null
      }
      await loadTree()
      return
    }
    if (status === 409) {
      // has_children / has_personnel: dialog 保留显示错误, 不再带 detach 选项 (2026-05-25 部门必填)
      deleteDialog.message = data.error
      deleteDialog.options = data.options || null
      return
    }
    showToast(data.error || '删除失败', 'error')
    deleteDialog.visible = false
  } finally { deleteDialog.saving = false }
}
function handleDeleteOption(opt) {
  if (opt.action === 'detach' && opt.url) confirmDelete(opt.url)
  else deleteDialog.visible = false
}

// ── 人员 ──
const personnel = ref([])
const personnelLoading = ref(false)
const searchName = ref('')
const filterLetter = ref('')  // '' = 全部, 'A'..'Z'

async function loadPersonnel(depId) {
  personnelLoading.value = true
  try {
    personnel.value = await api.get(`/api/personnel?department_id=${depId}`)
  } catch {
    personnel.value = []
  } finally { personnelLoading.value = false }
}

// 拼音首字母: 用 zh-CN-u-co-pinyin collator + 每字母的锚点字 (该字母拼音最小字)
// 锚点全部 <= 该字母任何 pinyin 的字, 比如 A = "阿" (ā), Z = "匝" (zā)
const LETTERS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
// 拼音中真实存在的 23 个声母 (跳过 I/U/V)
const PINYIN_PRESENT = ['A','B','C','D','E','F','G','H','J','K','L','M',
                        'N','O','P','Q','R','S','T','W','X','Y','Z']
const PINYIN_ANCHORS = {
  A: '阿', B: '八', C: '擦', D: '搭', E: '呃', F: '发',
  G: '嘎', H: '哈', J: '击', K: '咔', L: '垃', M: '媽',
  N: '拿', O: '哦', P: '趴', Q: '七', R: '日', S: '撒',
  T: '他', W: '挖', X: '西', Y: '压', Z: '匝',
}
let _pinyinCollator = null
function getPinyinCollator() {
  if (_pinyinCollator) return _pinyinCollator
  try {
    _pinyinCollator = new Intl.Collator('zh-CN-u-co-pinyin', { sensitivity: 'base' })
  } catch {
    _pinyinCollator = new Intl.Collator('zh-CN', { sensitivity: 'base' })
  }
  return _pinyinCollator
}
function pinyinInitial(name) {
  if (!name) return '#'
  const first = name[0]
  if (/[a-zA-Z]/.test(first)) return first.toUpperCase()
  if (first.charCodeAt(0) < 0x4e00 || first.charCodeAt(0) > 0x9fff) return '#'
  const c = getPinyinCollator()
  for (let i = 0; i < PINYIN_PRESENT.length; i++) {
    const L = PINYIN_PRESENT[i]
    const next = PINYIN_PRESENT[i + 1]
    const anchor = PINYIN_ANCHORS[L]
    const nextAnchor = next ? PINYIN_ANCHORS[next] : null
    if (c.compare(first, anchor) >= 0 && (!nextAnchor || c.compare(first, nextAnchor) < 0)) {
      return L
    }
  }
  return '#'
}

// 排序: 优先用 pinyin collator
const sortedPersonnel = computed(() => {
  const c = getPinyinCollator()
  return personnel.value.slice().sort((a, b) => c.compare(a.name || '', b.name || ''))
})

// 每字母的人员计数 (用于 A-Z 按钮禁用态)
const letterCounts = computed(() => {
  const m = {}
  for (const L of LETTERS) m[L] = 0
  for (const p of sortedPersonnel.value) {
    const L = pinyinInitial(p.name)
    if (m[L] !== undefined) m[L]++
  }
  return m
})

// 过滤: 按搜索 + A-Z 字母
const filteredPersonnel = computed(() => {
  let arr = sortedPersonnel.value
  if (filterLetter.value) {
    arr = arr.filter(p => pinyinInitial(p.name) === filterLetter.value)
  }
  if (searchName.value.trim()) {
    const q = searchName.value.trim().toLowerCase()
    arr = arr.filter(p => (p.name || '').toLowerCase().includes(q))
  }
  return arr
})

// 分页
const pgPage = ref(1)
const pgSize = ref(10)
const pagedPersonnel = computed(() => {
  const start = (pgPage.value - 1) * pgSize.value
  return filteredPersonnel.value.slice(start, start + pgSize.value)
})
// 过滤/搜索/部门变化时把页号归零
watch([filteredPersonnel, pgSize], () => { pgPage.value = 1 })

const genderOptions = [
  { value: '', label: '未设置' },
  { value: 'M', label: '男' },
  { value: 'F', label: '女' },
]
function genderText(g) { return g === 'M' ? '男' : g === 'F' ? '女' : '—' }

// 头像: 跟随性别自动上色, 显示姓名首字 (中文取首字, 英文取首字母大写)
function avatarGenderClass(g) {
  if (g === 'M') return 'avatar-male'
  if (g === 'F') return 'avatar-female'
  return 'avatar-unknown'
}
function firstChar(name) {
  if (!name) return ''
  const c = name.trim().charAt(0)
  return /[a-zA-Z]/.test(c) ? c.toUpperCase() : c
}

// 扁平部门列表 (用于抽屉的"所属部门" + 转移菜单. 保持树形顺序, 前缀缩进空格)
const allDeps = ref([])
async function fetchAllDeps() {
  try { allDeps.value = await api.get('/api/departments') }
  catch { allDeps.value = [] }
}
const xferDeptOptions = computed(() => flattenTreeForXfer(tree.value, 0))
function flattenTreeForXfer(nodes, depth) {
  const out = []
  for (const n of nodes) {
    out.push({ id: n.id, name: n.name, indent: '　'.repeat(depth) })
    if (n.children?.length) out.push(...flattenTreeForXfer(n.children, depth + 1))
  }
  return out
}

// 人员 新建/编辑 抽屉
const personnelDrawer = reactive({ visible: false, editing: null })
const personnelForm = reactive({
  name: '', gender: '', department_id: null, title: '', phone: '', email: '',
  terminal_username: '', terminal_password: '',
})
const personnelSaving = ref(false)
const personnelFormError = ref('')

function openPersonnelDrawer(p = null) {
  personnelDrawer.editing = p
  personnelFormError.value = ''
  if (p) {
    Object.assign(personnelForm, {
      name: p.name || '', gender: p.gender || '',
      department_id: p.department_id || null,
      title: p.title || '', phone: p.phone || '', email: p.email || '',
      terminal_username: p.terminal_username || '', terminal_password: '',
    })
  } else {
    Object.assign(personnelForm, {
      name: '', gender: '', department_id: selectedId.value,  // 默认挂到当前选中部门
      title: '', phone: '', email: '',
      terminal_username: '', terminal_password: '',
    })
  }
  personnelDrawer.visible = true
}
function closePersonnelDrawer() { if (!personnelSaving.value) personnelDrawer.visible = false }

// 抽屉里展示的部门名 (只读):
// - 编辑态: 看这个人当前挂在哪个部门
// - 新建态: 跟随树里当前选中的节点 (进入抽屉时已经把 selectedId 写进 form.department_id)
const drawerDeptName = computed(() => {
  const id = personnelDrawer.editing?.department_id ?? personnelForm.department_id
  if (!id) return ''
  return flatMap.value[id]?.name || ''
})
// 实时手机号/邮箱校验 (保存前也会再校一次)
const phoneFieldError = computed(() => validatePhoneStr(personnelForm.phone))
const emailFieldError = computed(() => validateEmailStr(personnelForm.email))

// 手机号: 大陆手机 1[3-9]XXXXXXXXX 或 座机 0XX-XXXXXXXX / 0XXX-XXXXXXX 都支持
function validatePhoneStr(v) {
  if (!v) return ''
  const s = v.trim()
  if (/^1[3-9]\d{9}$/.test(s)) return ''              // 手机
  if (/^0\d{2,3}-?\d{7,8}$/.test(s)) return ''        // 座机
  return '手机号/座机号格式不正确'
}
function validateEmailStr(v) {
  if (!v) return ''
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v.trim())
    ? '' : '邮箱格式不正确'
}

async function savePersonnel() {
  if (!personnelForm.name.trim()) { personnelFormError.value = '姓名不能为空'; return }
  // 2026-05-25 部门必填 (新建模式才校验; 编辑模式部门变更走 ⇄ 转移按钮)
  if (!personnelDrawer.editing && !personnelForm.department_id) {
    personnelFormError.value = '请先在左侧树中选择一个部门再新建人员'; return
  }
  const phoneErr = validatePhoneStr(personnelForm.phone)
  if (phoneErr) { personnelFormError.value = phoneErr; return }
  const emailErr = validateEmailStr(personnelForm.email)
  if (emailErr) { personnelFormError.value = emailErr; return }
  personnelSaving.value = true; personnelFormError.value = ''
  try {
    const body = {
      name: personnelForm.name.trim(),
      gender: personnelForm.gender || null,
      title: personnelForm.title, phone: personnelForm.phone, email: personnelForm.email,
      terminal_username: personnelForm.terminal_username,
      terminal_password: personnelForm.terminal_password,
    }
    // 编辑时不带 department_id, 避免误转移. 部门变更走专门的 ⇄ 转移按钮 (带确认)
    if (!personnelDrawer.editing) {
      body.department_id = personnelForm.department_id
    }
    if (personnelDrawer.editing) {
      await api.put(`/api/personnel/${personnelDrawer.editing.id}`, body)
    } else {
      await api.post('/api/personnel', body)
    }
    personnelDrawer.visible = false
    showToast(personnelDrawer.editing ? '已更新' : '已创建', 'success')
    await loadPersonnel(selectedId.value)
    await loadTree()  // personnel_count 变化
  } catch (e) {
    personnelFormError.value = e.message || '保存失败'
  } finally { personnelSaving.value = false }
}

// 人员 删除
const personnelDeleteVisible = ref(false)
const personnelDeleteTarget = ref(null)
function askDeletePersonnel(p) { personnelDeleteTarget.value = p; personnelDeleteVisible.value = true }
async function doDeletePersonnel() {
  if (!personnelDeleteTarget.value) return
  try {
    await api.delete(`/api/personnel/${personnelDeleteTarget.value.id}`)
    showToast('已删除', 'success')
    await loadPersonnel(selectedId.value)
    await loadTree()
  } catch (e) { showToast(e.message, 'error') }
  personnelDeleteTarget.value = null
}

// ── 对讲机绑定 (抽屉) ──
const bind = reactive({
  visible: false, target: null,
  current: [],           // 该人员当前 active 绑定
  loading: false,
})
const bindSearch = reactive({ keyword: '', brand: '', model: '' })
const allDevices = ref([])        // 本地缓存所有设备
const allActiveBindings = ref([]) // 所有活跃绑定 (判定设备是否已被占用)

async function fetchAllDevicesAndBindings() {
  try {
    const [devs, bindings] = await Promise.all([
      api.get('/api/devices'),
      api.get('/api/device-bindings?active=true'),
    ])
    const rawDevs = Array.isArray(devs) ? devs : (devs.items || [])
    // 绑定池只收录 "对讲机" 类型设备, 信道机/远端机/天线 等不参与人员绑定
    allDevices.value = rawDevs.filter(d => d.product_type === '对讲机')
    allActiveBindings.value = Array.isArray(bindings) ? bindings : (bindings.items || [])
  } catch {
    allDevices.value = []
    allActiveBindings.value = []
  }
}

// device_code 自然序排序辅助
function _cmpDeviceCode(a, b) {
  return (a.device_code || '').localeCompare(b.device_code || '',
    undefined, { numeric: true, sensitivity: 'base' })
}

// device.id → device 查表 (加速 personnelBindings 列的遍历)
const deviceMap = computed(() => {
  const m = {}
  for (const d of allDevices.value) m[d.id] = d
  return m
})

// personnel.id → 绑定的 device_code 数组 (按 code 排序, 仅对讲机)
const personnelBindingsMap = computed(() => {
  const map = {}
  const bs = allActiveBindings.value.slice().sort(_cmpDeviceCode)
  for (const b of bs) {
    // 只统计对讲机绑定 (后端约束 + 历史数据防御)
    if (b.product_type && b.product_type !== '对讲机') continue
    const d = deviceMap.value[b.device_id]
    const code = b.device_code || d?.device_code || `#${b.device_id}`
    if (!map[b.personnel_id]) map[b.personnel_id] = []
    map[b.personnel_id].push(code)
  }
  return map
})
function personnelBindings(p) { return personnelBindingsMap.value[p.id] || [] }

// 抽屉内 搜索+过滤 后的设备列表 (全部设备, 不剔除已绑, 按 device_code 排序)
const filteredDevices = computed(() => {
  let arr = allDevices.value
  const kw = bindSearch.keyword.trim().toLowerCase()
  if (kw) {
    arr = arr.filter(d => {
      const hay = [d.device_code, d.name, d.product_brand, d.product_model]
        .filter(Boolean).join(' ').toLowerCase()
      return hay.includes(kw)
    })
  }
  if (bindSearch.brand) arr = arr.filter(d => d.product_brand === bindSearch.brand)
  if (bindSearch.model) arr = arr.filter(d => d.product_model === bindSearch.model)
  return arr.slice().sort(_cmpDeviceCode)
})

// 当前人员已绑定 (按 device_code 排序)
const sortedCurrentBindings = computed(() => {
  return bind.current.slice().sort((a, b) => {
    const ac = a.device_code || deviceMap.value[a.device_id]?.device_code || ''
    const bc = b.device_code || deviceMap.value[b.device_id]?.device_code || ''
    return ac.localeCompare(bc, undefined, { numeric: true, sensitivity: 'base' })
  })
})

// 设备状态: 'mine' | 'other' | 'free'
function deviceStatus(d) {
  const b = allActiveBindings.value.find(x => x.device_id === d.id)
  if (!b) return 'free'
  if (b.personnel_id === bind.target?.id) return 'mine'
  return 'other'
}
function otherBinderName(d) {
  const b = allActiveBindings.value.find(x => x.device_id === d.id)
  return b?.personnel_name || (b ? `#${b.personnel_id}` : '')
}
async function doUnbindByDevice(d) {
  const b = allActiveBindings.value.find(
    x => x.device_id === d.id && x.personnel_id === bind.target?.id
  )
  if (b) await doUnbind(b)
}

// 下拉选项 (全量设备去重)
const brandOptions = computed(() => {
  const set = new Set()
  for (const d of allDevices.value) if (d.product_brand) set.add(d.product_brand)
  return [{ value: '', label: '全部品牌' },
          ...[...set].sort().map(b => ({ value: b, label: b }))]
})
const modelOptions = computed(() => {
  const set = new Set()
  for (const d of allDevices.value) {
    if (bindSearch.brand && d.product_brand !== bindSearch.brand) continue
    if (d.product_model) set.add(d.product_model)
  }
  return [{ value: '', label: '全部型号' },
          ...[...set].sort().map(m => ({ value: m, label: m }))]
})
watch(() => bindSearch.brand, () => { bindSearch.model = '' })

// 已绑定 table 里显示品牌/型号: 从 allDevices 里查
function bindBrandOf(b) { return deviceMap.value[b.device_id]?.product_brand || '' }
function bindModelOf(b) { return deviceMap.value[b.device_id]?.product_model || '' }

async function openBindings(p, e) {
  e.stopPropagation()
  Object.assign(bind, { visible: true, target: p, current: [], loading: true })
  Object.assign(bindSearch, { keyword: '', brand: '', model: '' })
  await Promise.all([
    refreshCurrentBindings(p.id),
    fetchAllDevicesAndBindings(),
  ])
  bind.loading = false
}

async function refreshCurrentBindings(personnelId) {
  try {
    const all = await api.get(`/api/device-bindings?personnel_id=${personnelId}&active=true`)
    // 防御: 历史老数据可能存在非对讲机绑定, 这里只显示对讲机, 其余由后端约束 + 手动清理
    bind.current = all.filter(b => !b.product_type || b.product_type === '对讲机')
  } catch { bind.current = [] }
}

function closeBind() { bind.visible = false; bind.target = null }

async function doBind(device) {
  if (!bind.target) return
  try {
    await api.post('/api/device-bindings', {
      personnel_id: bind.target.id,
      device_id: device.id,
    })
    showToast(`已绑定「${device.name || device.device_code}」`, 'success')
    await Promise.all([refreshCurrentBindings(bind.target.id), fetchAllDevicesAndBindings()])
  } catch (e) { showToast(e.message || '绑定失败', 'error') }
}

async function doUnbind(b) {
  try {
    await api.post(`/api/device-bindings/${b.id}/unbind`)
    showToast('已解绑', 'success')
    await Promise.all([refreshCurrentBindings(bind.target.id), fetchAllDevicesAndBindings()])
  } catch (e) { showToast(e.message || '解绑失败', 'error') }
}

// 转移部门 (抽屉: 搜索 + 部门列表 + 点目标暂存 + 底部确认)
// 仅改 personnel.department_id, 不影响 device_bindings (FK 独立在 personnel.id)
const xfer = reactive({ visible: false, target: null })
const xferSearch = ref('')
const xferPending = ref(null)   // 暂存用户选中但未确认的目标部门
const xferSaving = ref(false)

function openTransfer(p, e) {
  e.stopPropagation()
  xferSearch.value = ''
  xferPending.value = null
  xferSaving.value = false
  Object.assign(xfer, { visible: true, target: p })
}
function closeXfer() {
  if (xferSaving.value) return
  xfer.visible = false; xfer.target = null; xferPending.value = null
}

async function confirmTransfer() {
  const d = xferPending.value
  if (!d || !xfer.target || d.id === xfer.target.department_id) return
  xferSaving.value = true
  try {
    await api.put(`/api/personnel/${xfer.target.id}`, { department_id: d.id })
    showToast(`已转移到「${d.name}」`, 'success')
    xfer.visible = false; xfer.target = null; xferPending.value = null
    await loadPersonnel(selectedId.value)
    await loadTree()
  } catch (e) {
    showToast(e.message || '转移失败', 'error')
  } finally { xferSaving.value = false }
}

const currentDeptOfTarget = computed(() => {
  const id = xfer.target?.department_id
  if (!id) return ''
  const d = flatMap.value[id]
  return d ? depPath(d) : ''
})

const filteredXferDepts = computed(() => {
  const q = xferSearch.value.trim().toLowerCase()
  const all = xferDeptOptions.value
  if (!q) return all
  return all.filter(d => (d.name || '').toLowerCase().includes(q))
})
// 切换部门时清掉 A-Z 过滤 + 搜索
watch(selectedId, () => { filterLetter.value = ''; searchName.value = '' })

// 初始化: 加载树 + 设备/绑定 → 默认选中第一个顶级部门
onMounted(async () => {
  await Promise.all([loadTree(), fetchAllDeps(), fetchAllDevicesAndBindings()])
  if (tree.value.length) selectNode(tree.value[0])
})
</script>

<style scoped>
.org-tab {
  padding: 0;
  display: flex; flex-direction: column;
  flex: 1; min-height: 0;
}
.layout {
  display: grid; grid-template-columns: 360px 1fr; gap: 16px;
  flex: 1; min-height: 0;        /* 关键: 让内部 panel 撑满并内部滚动 */
}
@media (max-width: 900px) { .layout { grid-template-columns: 1fr; } }

.panel {
  background: var(--white); border: 1px solid var(--border-light);
  border-radius: var(--radius-md); display: flex; flex-direction: column;
  overflow: hidden;
  min-height: 0;
  height: 100%;
}
.panel-tree .panel-head {
  padding: 10px 14px; display: flex; justify-content: space-between; align-items: center;
  border-bottom: 1px solid var(--border-light);
  background: var(--surface);
}
.tree-body { flex: 1; overflow-y: auto; padding: 8px 6px 12px; }
.tree-foot {
  padding: 8px 14px; border-top: 1px solid var(--border-light);
  background: var(--surface-soft, var(--surface));
  font-size: 11px; color: var(--text-3);
}
/* 树节点样式归 DepartmentTreeNode.vue 独立 scoped */

/* ── 右侧人员面板 ── */
.panel-personnel {
  padding: 16px 18px 0;          /* 底部交给 pagination 自己留 padding */
  display: flex; flex-direction: column;
  min-height: 0;
}
.empty-state {
  flex: 1; display: flex; flex-direction: column; align-items: center; justify-content: center;
  color: var(--text-3); gap: 10px;
}
.detail-head {
  display: flex; justify-content: space-between; align-items: flex-start; gap: 12px;
  padding-bottom: 12px; margin-bottom: 10px;
  border-bottom: 1px solid var(--border-light);
  flex-shrink: 0;
}
.head-info { min-width: 0; }
.dep-name { font-size: 18px; font-weight: 600; }
.dep-path { margin-top: 3px; }

/* 工具栏: 搜索 + A-Z 一整行 */
.toolbar {
  display: flex; align-items: center; gap: 10px;
  margin-bottom: 10px;
  flex-shrink: 0;
  flex-wrap: wrap;
}
.toolbar strong { color: var(--text); font-family: var(--font-num); }
.count-badge { margin-left: auto; white-space: nowrap; }

/* A-Z 过滤栏 - 行内紧凑 */
.az-filter {
  display: flex; align-items: center; gap: 1px;
  padding: 2px 4px;
  background: var(--surface); border-radius: var(--radius-sm);
  flex: 1; flex-wrap: wrap;
}
.az-btn {
  width: 22px; height: 24px; border: none; background: transparent;
  font-size: 11px; font-weight: 500; color: var(--text-2);
  border-radius: 3px; cursor: pointer;
  font-family: var(--font-num);
  transition: background 0.12s, color 0.12s;
  padding: 0;
}
.az-btn:first-child {
  width: auto; padding: 0 8px; font-size: 11px; font-weight: 500;
}
.az-btn:hover { background: var(--white); color: var(--accent); }
.az-btn.active { background: var(--accent); color: white; }
.az-btn.empty { color: var(--text-3); opacity: 0.4; }

/* 表格: 内部滚动, 剩余高度 */
.table-card {
  background: var(--white); border: 1px solid var(--border-light);
  border-radius: var(--radius-md);
  flex: 1; min-height: 0;
  overflow: auto;
}
.data-table { border-collapse: collapse; }
.data-table th, .data-table td {
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
  padding: 10px 12px; text-align: left; font-size: 13px;
  border-bottom: 1px solid var(--border-light);
}
.data-table thead th {
  position: sticky; top: 0; z-index: 1;
  font-size: 12px; font-weight: 500; color: var(--text-3);
  background: var(--surface);
}
.data-table tbody tr:last-child td { border-bottom: none; }
.data-table tbody tr:hover td { background: var(--surface); }

/* 分页吸底 */
.pg-bar {
  flex-shrink: 0;
  border-top: 1px solid var(--border-light);
  padding: 8px 0 10px;
  margin-top: 10px;
}
.mono { font-family: var(--font-num); }
:deep(.nf-select .nf-select-trigger) { height: 32px; }

.btn-icon {
  width: 28px; height: 28px; border: none; background: transparent;
  color: var(--text-3); cursor: pointer;
  border-radius: var(--radius-sm);
  display: inline-flex; align-items: center; justify-content: center;
}
.btn-icon:hover { background: var(--surface); color: var(--text); }
.btn-icon.danger:hover { background: var(--danger-bg); color: var(--danger); }

/* 右键菜单 & 转移菜单 */
.ctx-menu {
  position: fixed; z-index: 600;
  background: var(--white);
  border: 1px solid var(--border-light);
  border-radius: var(--radius-sm);
  box-shadow: var(--shadow-dropdown, 0 4px 12px rgba(0,0,0,0.12));
  padding: 4px;
  min-width: 150px;
  display: flex; flex-direction: column; gap: 1px;
}
.ctx-item {
  display: flex; align-items: center; gap: 8px;
  height: 30px; padding: 0 10px;
  border: none; background: transparent;
  color: var(--text);
  font-size: 13px; text-align: left; cursor: pointer;
  border-radius: 3px;
}
.ctx-item:not(:disabled):hover { background: var(--accent-bg); color: var(--accent); }
.ctx-item.danger { color: var(--danger); }
.ctx-item.danger:hover { background: var(--danger-bg); }
.ctx-item.current { color: var(--text-3); }
.ctx-item:disabled { cursor: default; }
.ctx-sep { height: 1px; background: var(--border-light); margin: 3px 2px; }

/* 转移部门抽屉 */
.xfer-drawer {
  width: 440px;
  display: flex; flex-direction: column;
}
.xfer-drawer .drawer-title {
  display: flex; align-items: center; gap: 8px;
}
.xfer-current {
  padding: 12px 20px;
  background: var(--surface);
  border-bottom: 1px solid var(--border-light);
  display: flex; align-items: center; gap: 10px;
  font-size: 13px;
  flex-shrink: 0;
}
.xfer-current strong { color: var(--text); }
.xfer-search {
  padding: 12px 20px 6px;
  flex-shrink: 0;
}
.xfer-list-wrap {
  flex: 1; min-height: 0;
  display: flex; flex-direction: column;
  padding: 0 20px 14px;
}
.xfer-list-title {
  padding: 6px 2px 8px;
  flex-shrink: 0;
}
.xfer-list {
  flex: 1; min-height: 0;
  overflow-y: auto;
  border: 1px solid var(--border-light);
  border-radius: var(--radius-sm);
  background: var(--white);
  padding: 4px 0;
}
.xfer-item {
  display: flex; align-items: center; justify-content: space-between;
  width: 100%;
  padding: 8px 14px;
  background: transparent; border: none;
  font-size: 13px; color: var(--text);
  text-align: left; cursor: pointer;
}
.xfer-item:not(:disabled):hover {
  background: var(--accent-bg); color: var(--accent);
}
.xfer-item.current {
  color: var(--text-3); cursor: default;
  background: var(--surface);
}
.xfer-item:disabled { cursor: default; }
.xfer-item.selected {
  background: var(--accent-bg);
  color: var(--accent);
  font-weight: 500;
}
.xfer-check { color: var(--accent); flex-shrink: 0; }
.xfer-name {
  flex: 1;
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
  text-align: left;
}

/* 转移抽屉底部确认栏 */
.xfer-footer {
  flex-direction: column; align-items: stretch; gap: 8px;
  padding: 12px 20px;
}
.xfer-preview {
  padding: 6px 10px;
  background: var(--surface);
  border-radius: var(--radius-sm);
  line-height: 1.5;
}
.xfer-preview strong {
  color: var(--accent); font-weight: 600;
}
.xfer-buttons {
  display: flex; justify-content: flex-end; gap: 10px;
}

/* 对讲机绑定抽屉 */
.bind-drawer { width: 620px; }
.bind-drawer .drawer-title {
  display: flex; align-items: center; gap: 8px;
}

.bind-section {
  padding: 14px 20px;
  border-bottom: 1px solid var(--border-light);
  display: flex; flex-direction: column; min-height: 0;
}
.bind-section:last-child { border-bottom: none; }
.bind-avail-section { flex: 1; min-height: 0; overflow: hidden; }
.bind-section-title {
  font-size: 12px; font-weight: 600; color: var(--text-2);
  margin-bottom: 8px;
}
.bind-section-title .count { color: var(--text-3); font-weight: 400; }

.bind-empty { padding: 16px; text-align: center; }

.bind-search {
  display: grid; grid-template-columns: 1fr 140px 140px; gap: 8px;
  margin-bottom: 8px;
}
.bind-search .ctrl-input { height: 32px; }

/* 绑定抽屉里的 table */
.bind-table-card {
  border: 1px solid var(--border-light);
  border-radius: var(--radius-sm);
  background: var(--white);
  overflow: hidden;
  max-height: 200px;
  overflow-y: auto;
}
.bind-table-card.scrollable {
  flex: 1; min-height: 0;
  max-height: none;
}
.bind-table {
  border-collapse: collapse;
}
.bind-table th, .bind-table td {
  padding: 8px 10px; text-align: left; font-size: 12px;
  border-bottom: 1px solid var(--border-light);
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
}
.bind-table thead th {
  position: sticky; top: 0; z-index: 1;
  font-weight: 500; color: var(--text-3);
  background: var(--surface);
  font-size: 11px;
}
.bind-table tbody tr:last-child td { border-bottom: none; }
.bind-table tbody tr:hover td { background: var(--surface); }

/* 行状态着色 */
.bind-table .row-bound-me td {
  background: rgba(59, 130, 246, 0.06);
}
.bind-table .row-bound-me:hover td {
  background: rgba(59, 130, 246, 0.10);
}
.bind-table .row-bound-other td {
  color: var(--text-3);
  background: var(--surface);
}
.bind-table .row-bound-other:hover td {
  background: var(--surface);
}

.ctrl-sm { height: 26px; padding: 0 10px; font-size: 12px; min-width: 48px; }

/* 表单字段错误提示 */
.input-error {
  border-color: var(--danger) !important;
}
.field-error {
  color: var(--danger); font-size: 11px; margin-top: 3px;
}

/* 性别默认头像 */
.avatar {
  display: inline-flex; align-items: center; justify-content: center;
  width: 28px; height: 28px;
  border-radius: 50%;
  font-size: 12px; font-weight: 600;
  color: #fff;
  user-select: none;
  flex-shrink: 0;
  line-height: 1;
}
.avatar-lg {
  width: 60px; height: 60px; font-size: 24px;
}
.avatar-male    { background: linear-gradient(135deg, #60a5fa, #3b82f6); }    /* 蓝 */
.avatar-female  { background: linear-gradient(135deg, #f472b6, #ec4899); }    /* 粉 */
.avatar-unknown { background: linear-gradient(135deg, #94a3b8, #64748b); }    /* 灰 */

/* 人员表 姓名单元格 */
.name-cell { display: flex; align-items: center; gap: 8px; }

/* 抽屉顶部大头像区 */
.drawer-avatar-row {
  display: flex; align-items: center; gap: 14px;
  padding: 4px 0 16px;
  margin-bottom: 8px;
  border-bottom: 1px dashed var(--border-light);
}

/* 编辑抽屉 所属部门 只读显示 */
.readonly-dept {
  background: var(--surface);
  color: var(--text-2);
  cursor: default;
  display: flex; align-items: center; justify-content: space-between;
  gap: 10px;
}
.readonly-dept .dept-hint {
  font-size: 11px; color: var(--text-3);
  font-weight: normal;
}

/* 人员表 "绑定终端" 列的小徽章 */
.binding-chip {
  display: inline-block;
  padding: 1px 7px;
  margin: 1px 3px 1px 0;
  background: rgba(59, 130, 246, 0.10);
  color: var(--accent);
  border-radius: 3px;
  font-size: 11px;
  line-height: 1.5;
}

/* ── 部门 新建/重命名 对话框 ── */
.dialog-mask {
  position: fixed; inset: 0; background: rgba(0,0,0,0.3); backdrop-filter: blur(3px);
  display: flex; align-items: center; justify-content: center; z-index: 500;
}
.dialog {
  background: var(--white); border-radius: var(--radius-md);
  box-shadow: var(--shadow-dropdown); width: 420px; max-width: 92vw;
}
.dialog-header {
  padding: 14px 18px; border-bottom: 1px solid var(--border-light);
  display: flex; justify-content: space-between; align-items: center;
}
.dialog-header h3 { font-size: 15px; font-weight: 600; }
.dialog-body { padding: 16px 18px; }
.form-row { display: flex; flex-direction: column; gap: 5px; margin-bottom: 12px; }
.form-row label { font-size: 12px; font-weight: 500; color: var(--text-2); }
.ctrl-input { width: 100%; }
.req { color: var(--danger); }
.error-box {
  padding: 8px 12px; background: var(--danger-bg); color: var(--danger);
  font-size: 12px; border-radius: var(--radius-sm); margin-top: 8px;
}
.actions { display: flex; gap: 10px; justify-content: flex-end; margin-top: 14px; }
.opt-list { list-style: none; padding: 0; margin: 12px 0 0; display: flex; flex-direction: column; gap: 8px; }
.opt-list .ctrl { width: 100%; justify-content: flex-start; }

/* ── 人员 抽屉 ── */
.drawer-mask {
  position: fixed; inset: 0; background: rgba(0,0,0,0.3); backdrop-filter: blur(3px); z-index: 550;
}
.drawer-panel {
  position: fixed; top: 0; right: 0; bottom: 0;
  width: 520px; max-width: 100vw;
  background: var(--white); box-shadow: -2px 0 20px rgba(0,0,0,0.15);
  display: flex; flex-direction: column; z-index: 551;
}
.drawer-header {
  padding: 16px 20px; border-bottom: 1px solid var(--border-light);
  display: flex; justify-content: space-between; align-items: center;
}
.drawer-title { font-size: 16px; font-weight: 600; }
.drawer-body { flex: 1; overflow-y: auto; padding: 18px 20px; }
.drawer-footer {
  padding: 12px 20px; border-top: 1px solid var(--border-light);
  display: flex; justify-content: flex-end; gap: 10px;
}
.form-grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 10px 14px; }

.drawer-fade-enter-active, .drawer-fade-leave-active { transition: opacity .18s ease; }
.drawer-fade-enter-from, .drawer-fade-leave-to { opacity: 0; }
.drawer-slide-enter-active, .drawer-slide-leave-active { transition: transform .22s cubic-bezier(.22,.61,.36,1); }
.drawer-slide-enter-from, .drawer-slide-leave-to { transform: translateX(100%); }

.muted { color: var(--text-3); }
.sm { font-size: 11px; }
.center { text-align: center; }
.pad { padding: 30px 10px; }
</style>
