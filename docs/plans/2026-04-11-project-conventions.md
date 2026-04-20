# Netflex 项目级规范

**日期：** 2026-04-11
**范围：** 云端 Flask 后端 + Vue3 前端。边缘网关将来另立规范，但数据库字段与通信契约遵循本文。
**目的：** 所有已开发模块（areas / devices / personnel / patrol / auth）的隐性约定固化为显性标准；新模块（告警、巡更扩展、边缘对接等）必须遵守；老模块逐步对齐，**不一次性大改**。

---

## 0. 指导原则

1. **提取 > 发明。** 本文档 90% 是对现有代码做法的总结，不是凭空规定。先读约定再动手。
2. **先立规，再扩模块，再回填老模块。** 新模块 100% 遵循；老模块仅在"顺手修 bug 时"对齐，避免大爆炸改动。
3. **命名以后端字段为锚。** 前端直接消费后端 snake_case，**不做 camelCase 转换层**。
4. **复用 > 重写。** 任何在 2 个及以上页面重复的片段（删除弹窗、筛选条、表格、空状态、分页）都应抽出 composable 或 component。
5. **简单优先。** 不预建 TS 类型层、不引入 Axios、不引入状态管理库扩展、不预建 i18n。等真正的第 3 个场景出现再抽象。

---

## 1. 字段命名与数据类型

### 1.1 命名规范

| 场景 | 规则 | 例 |
|---|---|---|
| 数据库列名 | `snake_case`，全小写 | `created_at`, `bound_device_id` |
| 外键 | `<表单数>_id` | `area_id`, `floor_id`, `product_type_id` |
| 软删除 | `deleted_at` (DateTime nullable) | — |
| 时间戳 | `created_at` / `updated_at` / `<action>_at` | `last_login_at`, `bound_at`, `unbound_at` |
| 布尔 | 前缀 `is_` | `is_online` |
| JSON API 键名 | **与数据库列名一致**，`snake_case` | `bound_device_id`, `location_desc` |
| 前端变量/函数 | `camelCase` | `allPersonnel`, `loadPersonnel()` |
| 前端解构后端字段 | **保持 snake_case**，不要改名 | `p.bound_device_id`, `d.location_desc` |

**已知违反项（需要统一修复）：** 见 §6.1。

### 1.2 数据类型约定

| 类型 | 列定义 | `to_dict()` 序列化 |
|---|---|---|
| 主键 | `db.Column(db.Integer, primary_key=True)` | `int` |
| 外键 | `db.Column(db.Integer, db.ForeignKey('xxx.id', ondelete='SET NULL'))` | `int` or `None` |
| 名称/描述 | `db.String(100)` / `db.String(200)` | `str` |
| 时间 | `db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))` | `.isoformat()` 或 `None` |
| 布尔 | `db.Column(db.Boolean, default=False)` | `bool` |
| 经纬度 | 两个独立 `db.Float` 列：`position_lng`, `position_lat` | **合并为数组 `pos: [lng, lat]` 或 `None`** |
| 室内坐标 | `indoor_pos_x`, `indoor_pos_y` | **合并为 `indoor_pos: [x, y]` 或 `None`**（不再用 `indoorPos`） |
| 枚举值 | `db.String(20)` + 路由层校验 | `str` |
| 大文本 | `db.Text` | `str` |
| 多边形/轨迹 | `db.JSON` | 原样 |

**坐标二元组的规则：** 所有涉及坐标的 API 字段统一用 `[lng, lat]`（地理）和 `[x, y]`（室内像素），**先 lng 后 lat**。不使用 `{lng, lat}` 对象。

### 1.3 通用列模板

每个"前端有增删改操作"的实体表都必须包含：

```python
id           = db.Column(db.Integer, primary_key=True)
# ... 业务字段 ...
created_at   = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
updated_at   = db.Column(db.DateTime,
                         default=lambda: datetime.now(timezone.utc),
                         onupdate=lambda: datetime.now(timezone.utc))
deleted_at   = db.Column(db.DateTime, nullable=True)  # 软删除
```

**日志表 / 关联表 / 事件表** 无 `deleted_at`，按业务决定是否要 `created_at`。

---

## 2. 后端规范

### 2.1 目录结构

```
app/
├── __init__.py          # create_app + _auto_migrate
├── extensions.py        # db, jwt 单例
├── cli.py               # flask init-db 等命令
├── models/
│   ├── __init__.py      # 集中导出
│   ├── user.py
│   ├── area.py
│   ├── device.py        # Device + ProductType + DeviceBinding
│   ├── personnel.py
│   ├── patrol.py        # PatrolRoute/Plan/Task/Checkpoint/Checkin/RoutePoint
│   └── <new>.py
├── routes/
│   ├── __init__.py      # register_blueprints(app)
│   ├── auth.py          # /api/auth/* + /api/users
│   ├── areas.py
│   ├── devices.py
│   ├── personnel.py
│   ├── patrol.py
│   ├── static_files.py
│   └── <new>.py
└── utils/
    ├── auth.py          # login_required, role_required
    └── <new>.py
```

**新模块落地步骤：**

1. 在 `app/models/<name>.py` 新建模型（遵循 §1.3 模板）
2. 在 `app/models/__init__.py` 加导出
3. 在 `app/__init__.py` 的 `_auto_migrate()` 末尾加 "若表不存在则创建 + 若列缺失则 ALTER"
4. 在 `app/routes/<name>.py` 新建 Blueprint
5. 在 `app/routes/__init__.py` 的 `register_blueprints` 注册
6. 前端 `frontend/src/views/<Name>.vue` + 路由挂载

### 2.2 Blueprint / 路由命名

- **一个资源一个 Blueprint。** 文件名 = Blueprint name = URL 资源段（小写复数）。
- **URL 前缀：** `/api/<resource>`（不加版本号，内部系统）。
- **路径变量命名：** `<int:xid>`、`<int:pid>` — 短前缀 + `id`，与资源对应。

### 2.3 标准 CRUD 路由骨架

每个资源最少包含：

```python
from datetime import datetime, timezone
from flask import Blueprint, request, jsonify
from app.extensions import db
from app.models import <Model>
from app.utils.auth import login_required

bp = Blueprint('<resource>', __name__)


@bp.route('/api/<resource>', methods=['GET'])
def list_<resource>():
    q = <Model>.query.filter(<Model>.deleted_at.is_(None))
    # 搜索
    if request.args.get('q'):
        q = q.filter(<Model>.name.ilike(f"%{request.args['q']}%"))
    # 常用筛选（FK、枚举）
    if request.args.get('area_id'):
        q = q.filter_by(area_id=int(request.args['area_id']))
    return jsonify([x.to_dict() for x in q.order_by(<Model>.id.desc()).all()])


@bp.route('/api/<resource>', methods=['POST'])
@login_required
def create_<resource>():
    data = request.get_json() or {}
    if not data.get('name'):
        return jsonify({'error': '请输入名称'}), 400
    x = <Model>(
        name=data['name'],
        # ... 其它字段 ...
    )
    db.session.add(x)
    db.session.commit()
    return jsonify(x.to_dict()), 201


@bp.route('/api/<resource>/<int:xid>', methods=['PUT'])
@login_required
def update_<resource>(xid):
    x = <Model>.query.filter_by(id=xid).filter(<Model>.deleted_at.is_(None)).first_or_404()
    data = request.get_json() or {}
    for key in ('name', 'field1', 'field2'):
        if key in data:
            setattr(x, key, data[key])
    db.session.commit()
    return jsonify(x.to_dict())


@bp.route('/api/<resource>/<int:xid>', methods=['DELETE'])
@login_required
def delete_<resource>(xid):
    x = <Model>.query.filter_by(id=xid).filter(<Model>.deleted_at.is_(None)).first_or_404()
    x.deleted_at = datetime.now(timezone.utc)
    db.session.commit()
    return jsonify({'ok': True})
```

### 2.4 响应信封（Response envelope）

**保持现状的"裸结构"，不包裹 `{data, code, message}`：**

| 场景 | 返回体 | HTTP 状态 |
|---|---|---|
| 列表 | `[{...}, {...}]` | 200 |
| 单个资源 | `{...}` | 200 |
| 创建成功 | `{...}`（新对象的 `to_dict()`） | **201** |
| 操作成功（delete、login、bind 等无需回体） | `{"ok": true}` | 200 |
| 登录返回 | `{"token": "...", "user": {...}}` | 200 |
| 业务错误 | `{"error": "中文消息"}` | 400 / 401 / 403 / 404 / 409 |
| 服务器错误 | `{"error": "..."}` | 500 |

**错误码对应：**

| HTTP | 场景 |
|---|---|
| 400 | 参数校验失败、缺字段、格式错 |
| 401 | 未登录、token 失效、密码错 |
| 403 | 已登录但权限不够、账号被冻结 |
| 404 | 资源不存在（或已软删除）|
| 409 | 唯一性冲突（账号已存在等）|
| 500 | 未捕获异常 |

**分页：** 目前所有列表**不分页**，前端直接消费全量。等单张表记录数 > 500 再引入，届时改为：

```python
# 将来：列表分页信封（待启用）
return jsonify({
    'items': [...],
    'total': N,
    'page': 1,
    'page_size': 50
})
```

**触发条件：** 单实体记录数 > 500 或首屏加载 > 500ms。见 §6.2。

### 2.5 鉴权与权限

- **装饰器从 `app.utils.auth` 导入：** `@login_required` / `@role_required('admin')` / `@role_required('admin', 'service')`
- **GET 列表/单个：** 多数暂未鉴权（前端路由已有 token 卫兵）。告警、人员定位这类面向客户展示的资源保留匿名访问；**管理类数据**（users、product_types）必须鉴权。
- **POST/PUT/DELETE：** **一律 `@login_required` 起步**，admin 专属操作（用户管理、系统配置）加 `@role_required('admin')`。
- **JWT identity：** `str(user.id)`（字符串化避免 JWT 类型告警）；附加 claims 包含 `role`、`account`。
- **当前用户查询：**
  ```python
  user_id = get_jwt_identity()
  user = User.query.filter_by(id=int(user_id)).filter(User.deleted_at.is_(None)).first()
  ```

**角色约定：** `admin` / `service` / `fire` / `operator`（见 `User.role` 默认值）。新角色先与产品确认，然后补充本文档。

### 2.6 `to_dict()` 写法

- **默认字段：** 所有业务字段都导出。
- **时间字段：** `x.created_at.isoformat() if x.created_at else None`（若前端不需要，可不导）。
- **外键 join 字段：** 按需嵌入，命名 `<fk>_name`、`<fk>_type`。**N+1 风险：** 列表接口要么用 `joinedload`/`selectinload`，要么在路由层一次性 `IN` 查询后注入。**不要在 `to_dict()` 内循环 `.get()`**（Personnel 当前即有此问题，见 §6.3）。
- **坐标合并：** `pos: [lng, lat]` / `indoor_pos: [x, y]`，空时 `None`。
- **密码哈希、`deleted_at` 等敏感字段不导出。**

### 2.7 Auto-migrate 约定

`app/__init__.py::_auto_migrate()` 负责在启动时对已存在库做**增量 schema 演进**，规则：

1. **新表：** `if not insp.has_table('xxx'): X.__table__.create(db.engine)`
2. **新列：** `if 'col' not in cols: ALTER TABLE ... ADD COLUMN ...`
3. **新索引：** `CREATE ... IF NOT EXISTS ...`
4. **`deleted_at` 特殊处理：** 新加软删除列时，若该列原来有唯一约束（如 users.account），需**同时**把约束替换为 `WHERE deleted_at IS NULL` 的 partial unique index。
5. **不写 downgrade。** 只做前向演进。破坏性变更走人工 `flask` 命令。
6. **全新库不走 auto-migrate。** `_auto_migrate()` 首行 `if not insp.has_table('areas'): return`，新库用 `flask init-db`。

**新模型加入 auto-migrate 的 checklist：**

```python
# 在 _auto_migrate() 末尾追加
if not insp.has_table('<new_table>'):
    <NewModel>.__table__.create(db.engine)
# 若将来加字段
if insp.has_table('<new_table>'):
    cols = [c['name'] for c in insp.get_columns('<new_table>')]
    if 'new_field' not in cols:
        db.session.execute(text('ALTER TABLE <new_table> ADD COLUMN new_field VARCHAR(50)'))
        db.session.commit()
```

### 2.8 软删除落地三件套

1. **模型：** 加 `deleted_at` 列
2. **查询：** 所有 SELECT 都串一个 `.filter(Model.deleted_at.is_(None))`（包括唯一性检查、登录、getter）
3. **DELETE 端点：** 设置 `x.deleted_at = datetime.now(timezone.utc)`，不 `db.session.delete()`

**适用表：** `users`, `devices`, `personnel`, `patrol_plans`, `patrol_routes`, `patrol_checkpoints`, 以及所有未来面向前端删除的实体表
**不适用：** 日志表、`patrol_route_points`（路线子节点）、`device_bindings`（已用 `unbound_at`）、`patrol_checkins`（签到流水）、`alarms`（走状态机 `active→acknowledged→resolved→closed`，详见告警计划）

**状态机 vs 软删除决策原则：** 如果业务要求**保留全部历史**且有明确生命周期阶段（告警、工单、审批），用状态机 + `<stage>_at` 时间戳；如果只是"用户能删但要兜底"，用 `deleted_at`。

---

## 3. 前端规范

### 3.1 目录结构

```
frontend/src/
├── main.js
├── App.vue
├── router/index.js
├── stores/
│   ├── auth.js
│   └── <new>.js
├── api/
│   ├── index.js              # 核心 fetch 封装 + api.{get,post,put,delete}
│   └── <resource>.js         # 将来按资源拆分时在这里加
├── components/
│   ├── NfConfirm.vue
│   ├── NfSelect.vue
│   ├── NfToast.vue
│   └── <new>.vue             # 详见 §4
├── composables/              # ⚠️ 待建，见 §6.4
│   ├── useList.js
│   ├── useDeleteFlow.js
│   └── useForm.js
├── utils/                    # ⚠️ 待建，见 §6.4
│   ├── formatDate.js
│   ├── constants.js          # 角色/状态枚举
│   └── formatters.js
├── views/                    # 一页一文件
│   ├── Login.vue
│   ├── Dashboard.vue
│   ├── Personnel.vue
│   └── <New>.vue
├── layouts/
└── assets/
    └── tokens.css            # 设计令牌
```

### 3.2 页面骨架模板

**每个管理类页面都应包含以下段落，顺序固定：**

```vue
<template>
  <div class="<name>-page">
    <!-- 1. Page Header：标题 + 主操作按钮 -->
    <div class="page-header">
      <h1 class="page-title">列表名</h1>
      <button class="btn-primary" @click="openModal()">
        <Plus :size="16" />添加
      </button>
    </div>

    <!-- 2. Search / Filter Bar -->
    <div class="search-bar">
      <div class="search-input-wrap">
        <Search :size="16" class="search-icon" />
        <input v-model="searchQuery" class="search-input"
               placeholder="搜索" @input="load" />
      </div>
      <NfSelect v-model="filter" :options="..." placeholder="全部" compact />
    </div>

    <!-- 3. Data Table -->
    <div class="data-table">
      <div class="table-header"><span>...</span></div>
      <template v-if="items.length > 0">
        <div v-for="(x, i) in items" :key="x.id" class="table-row">
          <div class="table-cell num-col">{{ i + 1 }}</div>
          ...
          <div class="table-cell table-actions">
            <button class="action-link" @click="openEdit(x)">编辑</button>
            <button class="action-link danger" @click="confirmDelete(x)">删除</button>
          </div>
        </div>
      </template>
      <div v-else class="empty-state">
        <Icon :size="48" class="empty-icon" />
        <p>暂无数据</p>
      </div>
    </div>

    <!-- 4. Pagination Info -->
    <div class="pagination" v-if="items.length > 0">
      <span class="pagination-info">共计 <span class="font-num">{{ items.length }}</span> 条</span>
    </div>

    <!-- 5. Create/Edit Modal -->
    <div class="dialog-mask" v-if="modalVisible" @click.self="modalVisible = false">
      <div class="dialog">
        <div class="dialog-header">
          <h3>{{ editId ? '编辑' : '添加' }}</h3>
          <button class="btn-icon" @click="modalVisible = false"><X :size="18" /></button>
        </div>
        <form @submit.prevent="submit" class="dialog-body">
          <div class="form-grid">
            <div class="form-group">
              <label class="form-label">字段</label>
              <input v-model="form.field" class="form-input" />
            </div>
          </div>
          <div class="dialog-footer">
            <button type="button" class="btn-secondary" @click="modalVisible = false">取消</button>
            <button type="submit" class="btn-primary">提交</button>
          </div>
          <div class="form-error" v-if="formError">{{ formError }}</div>
        </form>
      </div>
    </div>

    <!-- 6. Delete Confirm -->
    <NfConfirm v-model:visible="deleteConfirmVisible"
               title="确认删除"
               :message="`确定删除「${deleting?.name}」？`"
               confirm-text="删除"
               @confirm="doDelete" />
  </div>
</template>
```

**缩写原则：** 不需要的段落（如无筛选、无搜索）可以省略，但存在时必须用这些 class 名和结构。

**已知例外：** `Users.vue` 使用原生 `<table>` 而非 div-grid `.data-table`（全 12 个 view 中唯一的结构违规）。未来重构 Users.vue 时对齐，现在不动。

### 3.3 `<script setup>` 代码结构

**按此顺序组织，提高 diff 可读性。**

> **注意：** 下方代码示例中的变量名（`items`、`editId`、`deleting`）和函数名（`load`、`submit`、`confirmDelete`）是**示意性**的，不是硬性规则。重点是**12 段的顺序**和**段落间的关系**。具体命名见 §3.3 末尾表格（参考方案，自文件一致优先）。

```js
// 1. Vue / 库
import { ref, computed, onMounted } from 'vue'
import { api } from '../api'
import { Plus, Search, X, ... } from 'lucide-vue-next'

// 2. 共享组件
import NfSelect from '../components/NfSelect.vue'
import NfConfirm from '../components/NfConfirm.vue'

// 3. 列表 state
const items = ref([])
const searchQuery = ref('')
const activeFilter = ref('')

// 4. Modal state
const modalVisible = ref(false)
const editId = ref(null)
const formError = ref('')
const form = ref({ name: '', ... })

// 5. Delete confirm state
const deleteConfirmVisible = ref(false)
const deleting = ref(null)

// 6. 枚举（从 utils/constants.js 导入；临时可本地）
const statusOptions = [...]

// 7. Computed
const filtered = computed(() => ...)

// 8. 数据加载
async function load() {
  try {
    const params = new URLSearchParams()
    if (searchQuery.value) params.set('q', searchQuery.value)
    const qs = params.toString()
    items.value = await api.get(`/api/<resource>${qs ? '?' + qs : ''}`)
  } catch (e) {
    items.value = []
  }
}

// 9. Modal 操作
function openModal(x = null) { ... }
function openEdit(x) { openModal(x) }

// 10. 提交
async function submit() {
  formError.value = ''
  // 校验
  // 构造 payload
  try {
    if (editId.value) {
      await api.put(`/api/<resource>/${editId.value}`, payload)
    } else {
      await api.post('/api/<resource>', payload)
    }
    modalVisible.value = false
    await load()
  } catch (e) {
    formError.value = e.message || '操作失败'
  }
}

// 11. 删除
function confirmDelete(x) {
  deleting.value = x
  deleteConfirmVisible.value = true
}
async function doDelete() {
  if (!deleting.value) return
  try {
    await api.delete(`/api/<resource>/${deleting.value.id}`)
    await load()
  } catch (e) {
    formError.value = e.message || '删除失败'
  }
  deleting.value = null
}

// 12. 初始化
onMounted(() => { load() })
```

**变量命名（参考方案，新模块推荐）：**

| 用途 | 推荐名 | 可接受的其它名 |
|---|---|---|
| 列表主数据 | `items` | `rows` / `list` / `allX` / `<resource>s` |
| 搜索关键词 | `searchQuery` | `search` / `keyword` |
| 筛选条件 | `activeFilter` / `<name>Filter` | 同 |
| Modal 显示 | `modalVisible` | `dialogVisible` |
| 编辑中的 id | `editId` | `editingId` / `editXId` |
| 编辑中的对象 | `editing` | `editingX` |
| 表单 | `form` | — |
| 表单错误 | `formError` | — |
| 删除确认显示 | `deleteConfirmVisible` | `confirmVisible` |
| 待删除对象 | `deleting` | `deletingX` |

**核心原则：**
1. **自文件内部保持一致即可。** 一个文件选定一套命名，别在同文件里混用 `allPersonnel` 和 `items`。
2. **跨文件不强求统一。** 老的 12 个 view 各自为政（`allPersonnel` / `users` / `allDevices` / `allProducts` / `allRoutes` / `allPlans` / `currentTasks` / `allBindings`），作为 legacy 冻结，**不改**。
3. **新模块优先用"推荐名"列。** 但如果你有充分理由用其它命名，只要自文件一致就行。

**函数命名同理：** 代码示例里的 `load()` / `submit()` / `confirmDelete()` / `doDelete()` 是参考样板。实际代码里 `loadPersonnel` / `fetchUsers` / `handleSave` / `savePlan` 都在用，**不统一**。新模块选一套自己一致即可。

**真正的硬规则（必须遵守）：**
- 使用 `NfConfirm` 删除（禁止 `confirm()`）
- 使用 `NfSelect` 下拉（禁止 `<select>`）
- 使用 `api.get/post/put/delete`（禁止直接 `fetch()`）
- 禁止直接访问 `localStorage`（走 `stores/auth.js`）
- CSS 只用 `var(--...)`（禁止硬编码 hex）
- 6 段页面骨架的 class 名称保持一致（`.page-header` / `.search-bar` / `.data-table` / `.table-row` / `.dialog` / `.form-input` 等）
- **新模块**：所有错误通过 `NfToast.error()` 展示，`formError` 只留给表单内联校验

### 3.4 API 层

**现状（`src/api/index.js`）保持不变。** 核心封装只做：token 注入、401 跳转、JSON 解析、错误转异常。

**调用规则：**
- 查询参数用 `URLSearchParams` 拼接
- POST/PUT 直接传对象，封装层自动序列化
- FormData 上传直接传 FormData 即可（封装已识别）

**资源化 API（可选，建议后期做）：**

将来 API 多起来后，按资源拆分 `api/personnel.js`：
```js
import { api } from './index'
export const personnelApi = {
  list: (params) => api.get('/api/personnel' + qs(params)),
  create: (data) => api.post('/api/personnel', data),
  update: (id, data) => api.put(`/api/personnel/${id}`, data),
  remove: (id) => api.delete(`/api/personnel/${id}`),
}
```
**现在不强制。** 继续直接用 `api.get/post/put/delete` 即可。

### 3.5 Store（Pinia）

**现状：只有 `stores/auth.js`。** 保持 minimal：登录状态进 store，业务数据**不进** store，留在页面本地 state。

**原则：**
- **共享状态** 才进 store：当前用户、全局 Toast 队列、主题。
- **列表、表单** 留在 view 内。
- **避免** 全局缓存。除非同一资源在 2+ 页面频繁读取。

### 3.6 路由与鉴权

`router/index.js` 的 `router.beforeEach`:
- 无 `meta.public` 的路由：未登录跳 `Login`
- Login 页加 `meta: { public: true }`

**新页面挂载：**
1. `router/index.js` 加路由
2. `layouts/` 的侧边栏菜单加入口
3. 页面内按需调用 `useAuthStore()` 做角色级遮挡

### 3.7 样式与设计令牌

**全部变量来自 `assets/tokens.css`：**

| 令牌 | 用途 |
|---|---|
| `--bg` / `--surface` / `--surface-hover` | 背景三层 |
| `--text` / `--text-2` / `--text-3` | 文字三档（主/次/弱）|
| `--accent` (#d97757) | 主色 |
| `--border` / `--border-light` | 分割线 |
| `--success` / `--warning` / `--danger` + `-bg` 后缀 | 状态色 |
| `--radius-sm` (8) / `-md` (12) / `-lg` (16) / `-btn` (12) | 圆角 |
| `--shadow-sm` / `-dropdown` / `-panel` | 阴影 |
| `--font-cn` / `--font-num` | 字体 |
| `--ease` / `--duration` (200ms) | 动效 |
| `--topnav-h` (60) / `--sidebar-w` (220) | 布局 |

**写 CSS 的铁则：**
- 颜色、间距、圆角、阴影**一律走 var(--...)**，禁止硬编码 hex
- 暗色模式通过 `html.dark` class 切换，不写媒体查询
- 页面 CSS 用 `<style scoped>`
- 公共类名（`.btn-primary` / `.form-input` / `.dialog` 等）**从现有页面复制粘贴**，不立全局样式

**将来：** 当 `<style scoped>` 里重复 `.btn-primary` 样式超过 5 个文件时，抽到全局 `buttons.css` 引入 `main.js`。现在不做。

---

## 4. 通用组件清单

| 组件 | 路径 | 用途 | 已用 | 状态 |
|---|---|---|---|---|
| `NfConfirm` | `components/NfConfirm.vue` | 删除/危险确认；禁止原生 `confirm()` | ✅ | 已定型 |
| `NfSelect` | `components/NfSelect.vue` | 下拉选择；禁止原生 `<select>` | ✅ | 已定型 |
| `NfToast` | `components/NfToast.vue` | 成功/错误消息 Toast | ❌ 1/12 页面使用 | 待推广（新模块强制，老页面不强迁） |
| `NfDialog` | 待建 | 统一的 modal 外壳（header + body + footer + mask） | ❌ | §6.4 任务 |
| `NfTable` | 待建 | 列表表格（header + row + empty + pagination） | ❌ | §6.4 任务 |
| `NfPageHeader` | 待建 | 标题 + 主操作按钮 + 面包屑 | ❌ | §6.4 任务 |
| `NfFormField` | 待建 | `label + input + error` 组合 | ❌ | §6.4 任务 |

**使用 NfConfirm 的标准模板：** 见 §3.2 Delete Confirm 段。

**NfToast 使用规则：**
- **新模块强制：** 所有 async 错误通过 `NfToast.error()` 展示；成功操作触发 `NfToast.success()`，不静默。
- **`formError` 仅保留给表单内联校验**（如 `!form.name && '请输入姓名'`）。
- **老页面不强制迁移。** 下次修改老页面时顺手升级，不单独立 PR。
- **现状：** 仅 `Users.vue` 部分使用。告警模块作为首个全量 Toast 样板。

---

## 5. 告警/通知/其它 cross-cutting 约定

### 5.1 日期格式

所有 API 返回 ISO 8601 带时区字符串（`.isoformat()`）。前端展示走统一 util：

```js
// utils/formatDate.js（待建）
export function formatDate(iso, fmt = 'YYYY-MM-DD HH:mm') { ... }
export function formatRelative(iso) { ... }  // "3 分钟前"
```

**禁止** 在组件里写 `new Date().toLocaleString()`。

### 5.2 枚举常量

后端枚举值（device type, role, status）**同时** 维护：

- 后端：暂不用 SQLAlchemy Enum 类型，继续 String 列 + 应用层校验
- 前端：集中到 `utils/constants.js`，跨页面共享

```js
// utils/constants.js（待建）
export const USER_ROLES = [
  { value: 'admin',    label: '管理员' },
  { value: 'service',  label: '服务单位' },
  { value: 'fire',     label: '消防单位' },
  { value: 'operator', label: '运营单位' },
]
export const DEVICE_STATUSES = [
  { value: 'online',  label: '在线', color: 'success' },
  { value: 'offline', label: '离线', color: 'text-3' },
  { value: 'alarm',   label: '告警', color: 'danger' },
]
```

**新增 `ALARM_LEVELS`、`PATROL_STATUSES` 等同理。**

### 5.3 错误消息语言

- **后端 error message：** 中文面向用户（"账号或密码不正确"），不带 stack trace
- **前端：** 直接展示 `e.message`，不加前缀
- **日志：** 走 Python logging，中英文混用按实际情况

### 5.4 文件上传

- **路径：** `UPLOAD_FOLDER = uploads/<category>/`（当前只有 `floor_plans`）
- **大小限制：** `MAX_CONTENT_LENGTH = 16MB`
- **前端：** 用 FormData 直接 `api.post('/api/upload', formData)`（封装已识别 FormData）
- **响应：** `{url, filename}` 格式

---

## 6. 待对齐/待补齐清单

### 6.1 命名不一致（legacy 冻结策略）

| 当前 | 理想 | 位置 | 策略 |
|---|---|---|---|
| `Device.to_dict()` 返回 `type` | `device_type` | `app/models/device.py:59` | **冻结。** 不主动改，不双写 |
| `Personnel.to_dict()` 返回 `online` | `is_online` | `app/models/personnel.py:42` | 冻结 |
| `indoorPos` (camelCase) | `indoor_pos` | `personnel.py`, `device.py`, 路由 | 冻结 |
| `pos` 作为二元组 | 保留 `pos: [lng, lat]` | — | ✅ 保留（简洁，不改）|
| Personnel route 同时接受 `online` 和 `is_online` | 只保留 `is_online` | `routes/personnel.py:61` | 冻结 |
| 前端 12 个 view 的变量/函数命名各自为政（0% 遵循 `items`/`editId`/`load()`/`submit()`）| 新模块用自文件一致的命名 | 所有 `frontend/src/views/*.vue` | 冻结（见 §3.3）|
| `MapManagement.vue:558` 直接 `fetch()` | 走 `api.get()` | `frontend/src/views/MapManagement.vue:558` | P1 清理，非冻结 |
| `Login.vue` + `MapManagement.vue` 直接 `localStorage.get/set/remove` | 走 `stores/auth.js` | `Login.vue` L85/96/108/110/122, `MapManagement.vue` L555/560/561/572 | P1 清理 |
| `Dashboard.vue:28-31` JS 对象里硬编码 4 个 hex | 走 `utils/constants.js` | `Dashboard.vue:28-31` | P1 清理 |
| 地图/巡更页 50+ 硬编码 hex 颜色 | 走 `var(--map-*)` 令牌 | `MapView.vue`, `MapManagement.vue`, `PatrolRoutes.vue`, `Devices.vue` | P2（需先定义 `--map-*` 令牌系统）|

**策略说明：** 内部系统无外部消费方，双写兼容是过度工程。
- **老字段不主动迁移。** 冻结即可。
- **顺手迁移：** 下次因别的原因改到相应文件时，一个原子 PR 同步切换后端 + 前端 + 删兼容。
- **无时间表。**

**硬规则（新模块必须遵守）：**
- **不要**引入任何 camelCase JSON key
- **不要**在 `to_dict()` 里重命名列名（`is_online` 不要变成 `online`）
- **不要**复制老模块的别名做法

### 6.2 分页缺失（未触发，先定契约）

**现状：** 所有列表 `jsonify([...all()])`。
**触发条件：** 单表 > 500 条 或 首屏 > 500ms。
**契约（届时启用）：** `?page=1&page_size=50&sort=-created_at`，响应 `{items, total, page, page_size}`。
**现在不做。** 新模块直接按现状裸列表写。

### 6.3 N+1 查询（Personnel）

`Personnel.to_dict()` 在循环中调用 `Device.query.get(bound_device_id)`，列表接口对每个人 +1 次查询。修复：

```python
# routes/personnel.py:list_personnel
personnel = q.all()
device_ids = [p.bound_device_id for p in personnel if p.bound_device_id]
devices = {d.id: d for d in Device.query.filter(Device.id.in_(device_ids)).all()} if device_ids else {}
return jsonify([p.to_dict(device_map=devices) for p in personnel])
```

**何时修：** 下次触碰 `routes/personnel.py` 时顺手。不单独立 PR。

### 6.4 待建基础设施（本规范落地后第一批任务）

**优先级 P0 - 告警模块开工前必须有（硬依赖）：**

| # | 项目 | 类型 | 证据/必要性 |
|---|---|---|---|
| 1 | `frontend/src/utils/formatDate.js` | 新建文件 | `PatrolTasks.vue:421-424` 已用 ad-hoc 正则，真实需求 |
| 2 | `frontend/src/utils/constants.js` | 新建文件 | 告警 41 码、`ALARM_LEVEL_BY_CODE`、`ALARM_STATUSES` 等必须集中 |
| 3 | `frontend/src/composables/useDeleteFlow.js` | 新建文件 | 审计证据：6 个 CRUD 页 × 5 行 × 纯重复，阈值已过 |
| 4 | **NfToast 推广**（行为规范） | 现有组件启用 | 审计 1/12 使用；告警作为首个全量样板 |

**优先级 P1 - 告警模块完成后评估（不阻塞）：**

| # | 项目 | 类型 | 触发条件 |
|---|---|---|---|
| 5 | `composables/useList.js` | 新建 | 告警 3 页写完后，若 `items/searchQuery/load()` 重复 3+ 次再抽 |
| 6 | `composables/useForm.js` | 新建 | 同上 |
| 7 | `NfDialog.vue` | 新建 | 告警弹窗写完后看 |
| 8 | `NfTable.vue` | 新建 | 同上 |
| 9 | `NfPageHeader.vue` | 新建 | 同上 |

**优先级 P1 低风险清理（可并行，不阻塞告警）：**

| # | 项目 | 位置 | 动作 |
|---|---|---|---|
| 10 | `MapManagement.vue:558` 直接 `fetch()` | 1 处 | 改为 `api.get()` |
| 11 | `Login.vue` / `MapManagement.vue` 直接访问 `localStorage` | 9 处 | 走 `stores/auth.js` 统一入口 |
| 12 | `Dashboard.vue:28-31` 4 个 hex 颜色 | 4 行 | 提到 `utils/constants.js` |

**优先级 P2 （需前置工作，独立任务）：**

| # | 项目 | 为什么是 P2 |
|---|---|---|
| 13 | 地图页 50+ 硬编码 hex 颜色 | 需先定义 `--map-polygon-primary` / `--map-marker-*` 等新令牌系统 |
| 14 | `Users.vue` 原生 `<table>` → `.data-table` div-grid | 结构级重构，独立 PR |
| 15 | 老页面变量命名统一化 | 命名规范已降级为参考，不强求 |

**原则：**
- P0 的 1、2、3 先建，4 在告警模块里验证
- P1 的 5-9 是组件化，等到第 2 个新模块完成再决定（遵守"重复 3 次才抽象"）
- P1 的 10-12 是 bug 级修复，任何时候都可以顺手做
- P2 是长期工作，不在本次规划范围

### 6.5 工具化的小事

- **NfToast 全量启用：** 所有 catch 走 Toast，而不是页面级 `formError`（`formError` 只保留给表单内联校验）
- **Loading state：** 所有 `load()` 加 `loading.value = true/false`，配 `<Skeleton>` 或 `<Spinner>`（新建）
- **Date util：** 删除所有 `.toLocaleString()` 散布

---

## 7. 新模块开发 Checklist

**起新模块时逐项打勾：**

### 后端
- [ ] `app/models/<name>.py` 新建模型，包含 §1.3 通用列
- [ ] `app/models/__init__.py` 加导出
- [ ] `app/__init__.py::_auto_migrate()` 末尾加建表/补列片段
- [ ] `app/routes/<name>.py` 按 §2.3 骨架写 CRUD
- [ ] `app/routes/__init__.py` 注册 Blueprint
- [ ] 所有 SELECT 串 `.filter(Model.deleted_at.is_(None))`
- [ ] 所有 POST/PUT/DELETE 加 `@login_required` 或 `@role_required(...)`
- [ ] `to_dict()` 命名与列名一致，无 camelCase
- [ ] 不在 `to_dict()` 内做循环查询（有外键 join 走路由层批量查）
- [ ] 错误消息中文，走 §2.4 响应信封

### 前端
- [ ] `src/views/<Name>.vue` 按 §3.2 骨架
- [ ] `<script setup>` 按 §3.3 顺序
- [ ] 导入 `api` / `NfConfirm` / `NfSelect` / `lucide-vue-next`
- [ ] 删除走 `NfConfirm`（禁止 `confirm()`）
- [ ] 下拉走 `NfSelect`（禁止 `<select>`）
- [ ] 字段名与后端一致（snake_case，无转换）
- [ ] 枚举值走 `utils/constants.js`（如已建）
- [ ] 日期走 `utils/formatDate.js`（如已建）
- [ ] 样式只用 `var(--...)`，禁止硬编码
- [ ] `router/index.js` 加路由
- [ ] 侧边栏菜单加入口

### 联调
- [ ] 三种前端场景跑通：列表、创建、编辑、删除、搜索、筛选
- [ ] 401 后能跳回登录
- [ ] 软删除后下次 list 不再出现
- [ ] 页面 CSS 暗色模式无崩（`html.dark` class 切一下看）

---

## 8. 本规范的维护

- **规范文件位置：** `docs/plans/2026-04-11-project-conventions.md`
- **变更方式：** 任何决定"写法 A 不是 B"的事情落进本文档 §6 或对应章节。**不另起新文档**。
- **修订规则：** 修订在文末加 `## 9. 变更日志`（到时再加）。
- **与 `CLAUDE.md` 的关系：** `CLAUDE.md` 保留"机器铁则"（软删除、NfConfirm/NfSelect 禁止原生）；本文档放"完整规格"。两者冲突以本文档为准，同步回写 `CLAUDE.md`。

---

## 附录 A：现有模块对照表

| 模块 | Model | Routes | View | 状态 |
|---|---|---|---|---|
| 认证 | `User` | `routes/auth.py` | `Login.vue` / `Users.vue` | ✅ 规范 |
| 区域/楼层 | `Area` / `Floor` | `routes/areas.py` | `MapManagement.vue` / `MapView.vue` | ✅ 规范 |
| 设备 | `Device` / `ProductType` / `DeviceBinding` | `routes/devices.py` | `Devices.vue` / `DeviceBindings.vue` / `ProductTypes.vue` | ⚠️ `type` 键待对齐 |
| 人员 | `Personnel` | `routes/personnel.py` | `Personnel.vue` | ⚠️ `online` 键、`indoorPos`、N+1 待对齐 |
| 巡更 | `PatrolRoute` / `Plan` / `Task` / 等 | `routes/patrol.py` | `PatrolRoutes.vue` / `PatrolPlans.vue` / `PatrolTasks.vue` | ✅ 规范 |
| 仪表盘 | — | — | `Dashboard.vue` | ✅ 规范 |

## 附录 B：边缘网关将来对齐点（预告）

当开始边缘网关开发时：

- **字段命名** 沿用本规范（snake_case JSON）
- **云-边消息 payload** 走本规范响应信封（`{items}` / `{error}`）
- **MySQL schema** 由厂商驱动决定，不套用本规范
- **前端** 边缘本地 UI 直接复用 `components/`、`tokens.css`、`utils/`、`composables/`（通过相对 import 或 git submodule，待定）
- **驱动部署** 单独规范
