# 组织架构与项目管理 Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 实现"单位 → 项目"两级管理后台，对齐老系统 `UnitManagement` + `ProjectListManagement` 业务逻辑，UI 使用新系统现有风格（`page-header` + `data-table` + `dialog` + `NfSelect`/`NfConfirm`/`NfToast`）。

**Architecture:**
- **后端**：扩展 `app/routes/org.py`，为 `WorkUnit` / `Project` 补齐 POST/PUT/DELETE 端点，沿用项目软删除约定（`deleted_at` 时间戳）。所有查询过滤 `deleted_at IS NULL`。数据模型已在 `app/models/org.py` 定义，**不修改**。
- **前端**：新增 `UnitManagement.vue`（单位列表）和 `ProjectManagement.vue`（项目列表），完全对齐 `Users.vue` 的样式结构。菜单与路由加到 `MainLayout.vue` + `router/index.js`。
- **范围**：本计划只做 WorkUnit + Project 两张表。System / Department / 项目成员多选 / 地图绘制 列为 **Phase 2**，不在本计划内。

**Tech Stack:** Flask + SQLAlchemy（后端） / Vue 3 Composition API + 原生 fetch（前端）/ 现有 `NfSelect`、`NfConfirm`、`NfToast`、lucide-vue-next 图标。

---

## 设计对照（老系统 → 新系统）

### 单位（WorkUnit）
| 字段 | 老系统 | 新系统保留 |
|---|---|---|
| name | ✅ 必填 | ✅ |
| type | 1服务/2消防/3运营，必填 | ✅ NfSelect |
| province/city/county | 老系统三级联动下拉 | **简化为三个 text input**（一期先不做联动） |
| address | 文本 | ✅ |
| leader / contact | 联系人 + 电话 | ✅ |
| pid（上级单位） | 同类型单位中选 | ✅ NfSelect（按 type 过滤） |

### 项目（Project）
| 字段 | 老系统 | 新系统保留 |
|---|---|---|
| name / type / code | ✅ | ✅（`code` 即老 project_id，只读，由后端生成） |
| province/city/county/address | ✅ | ✅ |
| location (多边形) | 地图绘制 | **一期跳过**，字段保留 null |
| channel_machine_num / terminal_num / intercom_num | 授权数量 | ✅ 三个 number input |
| beacon_threshold_min / max / effective_time | 信标阈值 & 定位有效期 | ✅ number input |
| operating_unit_id（运营单位） | 下拉 | ✅ NfSelect（type=3 运营） |
| engineering_unit_id（服务单位） | 下拉 | ✅ NfSelect（type=1 服务） |
| 项目人员多选（engineering_user 等） | multiple | **一期跳过**（Phase 2） |

---

## Task 0: 分支准备

**Step 1: 确认干净的工作区**

Run:
```bash
cd /Users/nijie/Documents/Netflex && git status -s
```
Expected: 可以带未提交文件，但本计划的所有 commit 只动以下文件：
- `app/routes/org.py`
- `app/utils/org.py`（新文件，如需要）
- `frontend/src/views/UnitManagement.vue`（新）
- `frontend/src/views/ProjectManagement.vue`（新）
- `frontend/src/router/index.js`
- `frontend/src/layouts/MainLayout.vue`
- `docs/plans/2026-04-13-org-project-management.md`（本文件）

**Step 2: Commit 本计划文件**

```bash
git add docs/plans/2026-04-13-org-project-management.md
git commit -m "docs: plan for org/project management module"
```

---

## Task 1: 后端 — WorkUnit CRUD

**Files:** Modify `app/routes/org.py` (full rewrite)

**Step 1: 完整重写 `app/routes/org.py`**

保留已有的 3 个 GET，补充：
- `POST /api/work_units`  创建
- `PUT /api/work_units/<id>`  更新
- `DELETE /api/work_units/<id>`  软删除
- `GET /api/work_units/<id>`  单条详情

规则：
- 软删除：`deleted_at = datetime.now(timezone.utc)`
- 唯一性：同 type 下 name 唯一（排除已删除）
- POST/PUT 接受字段：`name, type, parent_id, province, city, county, address, leader, contact, sort_order, tag, status, level`
- 权限：`@login_required`；DELETE + POST 要求 `role == 'admin'`
- 删除时校验：若该单位被 projects.operating_unit_id 或 engineering_unit_id 引用，返回 400 "仍有项目关联该单位"

代码大纲：
```python
"""组织架构端点：work_units / projects / systems."""
from datetime import datetime, timezone
from flask import Blueprint, jsonify, request
from app.extensions import db
from app.models.org import WorkUnit, Project, System
from app.utils.auth import login_required, admin_required

bp = Blueprint('org', __name__)

_WU_FIELDS = ('name', 'type', 'parent_id', 'province', 'city', 'county',
              'address', 'leader', 'contact', 'sort_order', 'tag', 'status', 'level')

@bp.route('/api/work_units', methods=['GET'])
@login_required
def list_work_units():
    q = WorkUnit.query.filter(WorkUnit.deleted_at.is_(None))
    if request.args.get('type'):
        q = q.filter_by(type=int(request.args['type']))
    if request.args.get('q'):
        kw = f"%{request.args['q']}%"
        q = q.filter(WorkUnit.name.ilike(kw))
    q = q.order_by(WorkUnit.sort_order.asc(), WorkUnit.id.asc())
    return jsonify([w.to_dict() for w in q.all()])

@bp.route('/api/work_units/<int:wid>', methods=['GET'])
@login_required
def get_work_unit(wid):
    w = WorkUnit.query.filter_by(id=wid).filter(WorkUnit.deleted_at.is_(None)).first_or_404()
    return jsonify(w.to_dict())

@bp.route('/api/work_units', methods=['POST'])
@admin_required
def create_work_unit():
    data = request.get_json() or {}
    if not data.get('name'):
        return jsonify({'error': '单位名称必填'}), 400
    if not data.get('type'):
        return jsonify({'error': '单位类型必填'}), 400
    # 重名校验
    exists = WorkUnit.query.filter_by(name=data['name'], type=int(data['type'])).filter(WorkUnit.deleted_at.is_(None)).first()
    if exists:
        return jsonify({'error': '同类型下已存在同名单位'}), 400
    w = WorkUnit(**{k: data.get(k) for k in _WU_FIELDS if k in data})
    db.session.add(w)
    db.session.commit()
    return jsonify(w.to_dict()), 201

@bp.route('/api/work_units/<int:wid>', methods=['PUT'])
@admin_required
def update_work_unit(wid):
    w = WorkUnit.query.filter_by(id=wid).filter(WorkUnit.deleted_at.is_(None)).first_or_404()
    data = request.get_json() or {}
    # 重名校验（排除自己）
    if 'name' in data or 'type' in data:
        name = data.get('name', w.name); tp = int(data.get('type', w.type))
        exists = WorkUnit.query.filter_by(name=name, type=tp).filter(WorkUnit.id != wid, WorkUnit.deleted_at.is_(None)).first()
        if exists:
            return jsonify({'error': '同类型下已存在同名单位'}), 400
    for k in _WU_FIELDS:
        if k in data:
            setattr(w, k, data[k])
    db.session.commit()
    return jsonify(w.to_dict())

@bp.route('/api/work_units/<int:wid>', methods=['DELETE'])
@admin_required
def delete_work_unit(wid):
    w = WorkUnit.query.filter_by(id=wid).filter(WorkUnit.deleted_at.is_(None)).first_or_404()
    # 引用检查
    ref = Project.query.filter(
        ((Project.operating_unit_id == wid) | (Project.engineering_unit_id == wid))
        & Project.deleted_at.is_(None)
    ).first()
    if ref:
        return jsonify({'error': f'仍有项目「{ref.name}」关联该单位，无法删除'}), 400
    w.deleted_at = datetime.now(timezone.utc)
    db.session.commit()
    return jsonify({'ok': True})

# ... 保留原有的 list_projects / list_project_systems ...
```

**Step 2: 确认 `admin_required` 可用**

Run:
```bash
grep -n "def admin_required" /Users/nijie/Documents/Netflex/app/utils/auth.py
```
Expected: 找到。如果没有，改用 `@login_required` 后在函数体内手动检查 `g.user['role'] == 'admin'`。

**Step 3: 跑服务，手动验证**

```bash
cd /Users/nijie/Documents/Netflex && python run.py &
sleep 2
TOKEN=$(curl -s -X POST http://localhost:5000/api/auth/login -H "Content-Type: application/json" -d '{"account":"admin","password":"admin123"}' | python -c "import sys,json;print(json.load(sys.stdin)['token'])")

# 创建
curl -s -X POST http://localhost:5000/api/work_units -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" -d '{"name":"测试服务单位","type":1,"leader":"张三","contact":"13800138000"}'
# 列表
curl -s http://localhost:5000/api/work_units -H "Authorization: Bearer $TOKEN"
# 更新
curl -s -X PUT http://localhost:5000/api/work_units/1 -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" -d '{"leader":"李四"}'
# 删除
curl -s -X DELETE http://localhost:5000/api/work_units/1 -H "Authorization: Bearer $TOKEN"
```
Expected: 每步返回 200/201，列表过滤掉软删数据。

**Step 4: Commit**

```bash
git add app/routes/org.py
git commit -m "feat(org): add WorkUnit CRUD endpoints with soft delete"
```

---

## Task 2: 后端 — Project CRUD + System 只读

**Files:** Modify `app/routes/org.py`

**Step 1: 追加 Project 端点**

同样规则：软删除 + login_required + 写操作 admin。

- `POST /api/projects`  创建（自动生成 `code`，如 `P20260413001`）
- `PUT /api/projects/<id>`
- `DELETE /api/projects/<id>`
- `GET /api/projects/<id>`

字段白名单：
```python
_PROJ_FIELDS = ('name', 'type', 'province', 'city', 'county', 'address',
                'channel_machine_num', 'terminal_num', 'intercom_num',
                'engineering_unit_id', 'operating_unit_id',
                'sort_order', 'tag', 'status',
                'beacon_threshold_min', 'beacon_threshold_max', 'effective_time')
```

`code` 生成规则：`P + YYYYMMDD + 3位序号`，由后端生成，创建后不允许修改。

**Step 2: 增强现有 `list_projects`**

加入：
- `q` 按 name 模糊
- `operating_unit_id` / `engineering_unit_id` 精确过滤
- 返回字段里补两个单位名字：`engineering_unit_name` / `operating_unit_name`（通过 join 或批量查）

**Step 3: 删除时引用检查**

若该 project 下有未删除的 systems / departments / personnel（`project_id` 字段），返回 400。检查代码：
```python
from app.models.personnel import Personnel  # 若存在
# System.query.filter_by(project_id=pid).filter(System.deleted_at.is_(None)).first()
# Personnel.query.filter_by(project_id=pid).filter(Personnel.deleted_at.is_(None)).first()
```

**Step 4: 手动验证**

```bash
curl -s -X POST http://localhost:5000/api/projects -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" -d '{"name":"演示项目A","type":1,"operating_unit_id":1,"engineering_unit_id":2}'
curl -s 'http://localhost:5000/api/projects?q=演示' -H "Authorization: Bearer $TOKEN"
```
Expected: 返回带 `code` 与两个单位名称；列表筛选生效。

**Step 5: Commit**

```bash
git add app/routes/org.py
git commit -m "feat(org): add Project CRUD with unit bindings"
```

---

## Task 3: 前端 — UnitManagement.vue 页面

**Files:**
- Create: `frontend/src/views/UnitManagement.vue`
- Modify: `frontend/src/router/index.js`
- Modify: `frontend/src/layouts/MainLayout.vue`

**Step 1: 新建 `UnitManagement.vue`**

结构 100% 镜像 `Users.vue`：
- `.page-header`：标题"单位管理" + 描述"管理服务、消防、运营三类单位" + `btn-primary "新增单位"`
- `.filters`：`filter-input` 按名称搜索 + `NfSelect compact` 按 type 过滤
- `.table-wrapper`：表格列「名称 / 类型 / 负责人 / 联系电话 / 所在地 / 状态 / 创建时间 / 操作」
- 操作列：`btn-icon Pencil`（编辑）+ `btn-icon danger Trash2`（删除）
- Dialog：`form-section` 基本信息（name / type / status）+ 联系方式（leader / contact / parent_id）+ 地址信息（province / city / county / address）
- `NfConfirm` 删除确认 + `NfToast` 错误提示

关键状态与函数：
```js
const units = ref([])
const search = ref('')
const filterType = ref('')
const typeOptions = [
  { value: 1, label: '服务单位' },
  { value: 2, label: '消防单位' },
  { value: 3, label: '运营单位' },
]
const typeLabels = { 1: '服务单位', 2: '消防单位', 3: '运营单位' }

// parent 选项：同 type 下除自己
const parentOptions = computed(() => [
  { value: null, label: '无上级单位' },
  ...units.value
    .filter(u => u.type === form.value.type && u.id !== editingUnit.value?.id)
    .map(u => ({ value: u.id, label: u.name }))
])

async function fetchUnits() {
  const p = new URLSearchParams()
  if (search.value) p.set('q', search.value)
  if (filterType.value) p.set('type', filterType.value)
  units.value = await api.get(`/api/work_units${p.toString() ? '?' + p : ''}`)
}

async function handleSave() { /* POST or PUT */ }
async function doDelete() { await api.delete(`/api/work_units/${deleting.value.id}`); fetchUnits() }
```

**Step 2: 加路由**

在 `frontend/src/router/index.js` 的 children 数组里加：
```js
{ path: 'units', name: 'UnitManagement', component: () => import('../views/UnitManagement.vue'), meta: { title: '单位管理', role: 'admin' } },
```

**Step 3: 加菜单项**

在 `frontend/src/layouts/MainLayout.vue` 的 `menuItems` 内，**在 `if (auth.isAdmin)` 块里**（因为要求 admin 权限）加：
```js
items.push({ path: '/units', label: '单位管理', icon: Building2 })
```
`Building2` 需要从 `lucide-vue-next` 导入（文件顶部 import 处添加）。

**Step 4: 手动验证（浏览器）**

```bash
cd /Users/nijie/Documents/Netflex/frontend && npm run dev
```
- 用 admin 登录 → 侧栏看到"单位管理" → 点击进入
- 新增服务单位"演示服务A"，验证列表出现
- 编辑改名，验证表格同步更新
- 用运营/消防 filter 验证筛选
- 删除，验证 NfConfirm 弹窗 → 删完不在列表

如果能用 Playwright MCP，额外截图验证样式与 `Users.vue` 一致。

**Step 5: Commit**

```bash
git add frontend/src/views/UnitManagement.vue frontend/src/router/index.js frontend/src/layouts/MainLayout.vue
git commit -m "feat(frontend): add UnitManagement page with CRUD dialog"
```

---

## Task 4: 前端 — ProjectManagement.vue 页面

**Files:**
- Create: `frontend/src/views/ProjectManagement.vue`
- Modify: `frontend/src/router/index.js`
- Modify: `frontend/src/layouts/MainLayout.vue`

**Step 1: 新建 `ProjectManagement.vue`**

复用 `UnitManagement.vue` 的整体结构，差异：
- 列：「项目编码 / 项目名称 / 类型 / 服务单位 / 运营单位 / 地址 / 状态 / 操作」
- 过滤：按名称 + 按运营单位 + 按服务单位
- Dialog form-section：
  - 基本信息：name / type（NfSelect，1~15 先用 1-消控室/2-写字楼/3-住宅/99-其他 四类占位）/ status
  - 地址：province / city / county / address（三个 text input + address）
  - 组织归属：operating_unit_id（NfSelect，来自 `/api/work_units?type=3`）+ engineering_unit_id（`/api/work_units?type=1`）
  - 授权数量：channel_machine_num / terminal_num / intercom_num（number input）
  - 定位参数：beacon_threshold_min / beacon_threshold_max（0-100）/ effective_time（分钟）
- 只读展示：`code`（编辑时显示，新建时隐藏）
- `NfConfirm` 删除 + `NfToast`

项目类型选项（先占位，老库里 1-15 后续补完）：
```js
const projectTypeOptions = [
  { value: 1, label: '消控室' },
  { value: 2, label: '写字楼' },
  { value: 3, label: '住宅小区' },
  { value: 99, label: '其他' },
]
```

**Step 2: 路由**

```js
{ path: 'projects', name: 'ProjectManagement', component: () => import('../views/ProjectManagement.vue'), meta: { title: '项目管理', role: 'admin' } },
```

**Step 3: 菜单**

在 admin 块加：
```js
items.push({ path: '/projects', label: '项目管理', icon: Briefcase })
```
`Briefcase` from lucide-vue-next。放在"单位管理"后面。

**Step 4: 手动验证**

1. 启动前后端
2. admin 登录 → 先到"单位管理"创建 1 个服务单位 + 1 个运营单位
3. 进入"项目管理" → 新增：填完信息，选刚创建的两个单位 → 保存
4. 验证表格显示项目编码、两个单位名字
5. 编辑 → 改授权数量 + 信标阈值 → 保存 → 列表更新
6. 尝试删除正被使用的单位 → 应提示"仍有项目关联该单位"
7. 删除项目 → 再次尝试删除单位 → 成功

**Step 5: Commit**

```bash
git add frontend/src/views/ProjectManagement.vue frontend/src/router/index.js frontend/src/layouts/MainLayout.vue
git commit -m "feat(frontend): add ProjectManagement page"
```

---

## Task 5: 回归 + 截图存档

**Step 1: 全量回归**

用 admin 账号手工跑一遍：
- 登录 → Dashboard 正常
- Users 页、Personnel 页仍可正常加载（所属单位下拉应显示新创建的单位名）
- 单位管理 新增/编辑/删除/过滤/搜索均 OK
- 项目管理 同上

**Step 2: 用 Playwright 截图（可选）**

```
mcp__plugin_playwright__browser_navigate → http://localhost:5173/units
mcp__plugin_playwright__browser_take_screenshot → units-page.png
mcp__plugin_playwright__browser_navigate → /projects
mcp__plugin_playwright__browser_take_screenshot → projects-page.png
```
目测页面配色、间距、字体与 `Users.vue` 一致。

**Step 3: 若有截图，放进仓库**

```bash
git add units-page.png projects-page.png 2>/dev/null
git commit -m "docs: screenshots for org/project management" 2>/dev/null || true
```

---

## Phase 2（本次不做，留作下一轮）

- System CRUD + "项目下系统列表"子弹窗
- Department CRUD
- Personnel.project_id / user.project_id 表单里加项目选择器
- 项目人员多选（engineering_user / maintain_user / contact_user）
- Project.location 地图多边形绘制
- 同步码（老系统 `getSyncCodeFunc`）

---

## 完成标准

- `work_units` 和 `projects` 两张表在后台可创建、编辑、软删除、筛选
- admin 登录后侧栏能看到"单位管理"和"项目管理"两个新菜单
- 页面样式、交互、组件与 `Users.vue` / `Personnel.vue` 一致（page-header / filters / data-table / dialog 结构）
- 删除被引用的单位会被后端拒绝并弹 `NfToast` 错误提示
- 所有 commit 都是独立、可回滚的小粒度提交
