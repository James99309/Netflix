# 项目人员多选 + 同步码 Implementation Plan

> **For Claude:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development to implement this plan task-by-task.

**Goal:** 实现老系统 `ProjectListManagement` 两个 Phase 2 功能：(1) 项目的三类人员多选（工程/维保/联系人）；(2) 同步码（Redis 缓存 4 位大写字母码，TTL 7200s，带倒计时弹窗）。

**Architecture:**
- **后端**：
  - 3 张关联表（项目 ↔ 账号多对多）：`project_engineering_users` / `project_maintenance_users` / `project_contact_users`。主键 `(project_id, user_id)`。**不加 deleted_at**（关联表不软删，随项目软删一起失效）。
  - 同步码：走 Redis，key=`sync_code:<project_id>`，value=4 位大写字母，TTL 7200s。Redis 未配置时报 503。
  - 端点：Project 的 GET/POST/PUT 带 `engineering_user_ids`/`maintenance_user_ids`/`contact_user_ids` 字段；新增 `GET /api/projects/<id>/sync-code`。
- **前端**：
  - 新组件 `NfMultiSelect.vue`：多选下拉，勾选 + 已选 chips，沿用 NfSelect 的深色面板风格。
  - `ProjectManagement.vue`：表单加三个 NfMultiSelect；表格操作栏加"同步码"按钮；新增同步码弹窗组件 `SyncCodeDialog.vue`，显示大字码 + `MM:SS` 倒计时 + "重新获取"按钮。
- **老系统对齐但纠正命名错乱**：老系统前端 `maintain_user` 映射后端 `operating_user_ids`、`contact_user` 映射 `maintenance_user_ids`，已互换。新系统统一用直觉命名：engineering=工程、maintenance=维保、contact=联系人。

**Tech Stack:** Flask + SQLAlchemy + redis-py（新增依赖） / Vue 3 Composition API / 原生 fetch。

---

## 设计对照（老系统 → 新系统）

### 项目人员多选
| 维度 | 老系统 | 新系统 |
|---|---|---|
| 前端字段名 | engineering_user / maintain_user / contact_user | engineering_user_ids / maintenance_user_ids / contact_user_ids |
| 后端表名 | project_engineering_user / project_maintenance_user / project_operating_user | project_engineering_users / project_maintenance_users / project_contact_users |
| 关联对象 | admin_user（合并表） | users（仅账号）|
| 候选池过滤 | 全部 admin_user | `role != 'admin'` 且 `deleted_at IS NULL` 的 users |
| UI 组件 | Element UI `<el-select multiple>` | 自建 `NfMultiSelect` |

### 同步码
| 维度 | 老系统 | 新系统 |
|---|---|---|
| 码格式 | `strtoupper(str_random(4))` (4 位大写字母) | 同 |
| 存储 | Redis `SYNC_CODE_<pid>` | Redis `sync_code:<pid>` |
| TTL | 7200s | 7200s |
| 获取 | 有缓存返回缓存+剩余 TTL，无则新建 | 同 |
| 前端 | el-dialog + CountDown 工具类 | `SyncCodeDialog.vue` + `setInterval` |
| 到期行为 | 停倒计时，按钮可重新获取 | 同 |

---

## Task 0: 分支与依赖准备

**Step 1: 加 Redis 依赖**

Modify `/Users/nijie/Documents/Netflex/requirements.txt`，追加：
```
redis==5.2.1
```

**Step 2: 安装**

```bash
cd /Users/nijie/Documents/Netflex && pip install redis==5.2.1
```
Expected: 成功安装。

**Step 3: Commit 本计划**

```bash
cd /Users/nijie/Documents/Netflex && git add docs/plans/2026-04-13-project-members-and-sync-code.md requirements.txt && git commit -m "docs: plan for project members + sync code"
```

---

## Task 1: 后端 — 三张关联表 + 模型

**Files:**
- Modify `app/models/org.py`：为 `Project` 加三个 `relationship` + 定义关联表
- Modify `app/__init__.py`：auto-migrate 里 create 三张表（`CREATE TABLE IF NOT EXISTS`）

**Step 1: 定义关联表 (`app/models/org.py`)**

在文件顶部 import 之后加：
```python
# 项目人员关联表（多对多，无额外字段）
project_engineering_users = db.Table(
    'project_engineering_users',
    db.Column('project_id', db.Integer, db.ForeignKey('projects.id', ondelete='CASCADE'), primary_key=True),
    db.Column('user_id', db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), primary_key=True),
)

project_maintenance_users = db.Table(
    'project_maintenance_users',
    db.Column('project_id', db.Integer, db.ForeignKey('projects.id', ondelete='CASCADE'), primary_key=True),
    db.Column('user_id', db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), primary_key=True),
)

project_contact_users = db.Table(
    'project_contact_users',
    db.Column('project_id', db.Integer, db.ForeignKey('projects.id', ondelete='CASCADE'), primary_key=True),
    db.Column('user_id', db.Integer, db.ForeignKey('users.id', ondelete='CASCADE'), primary_key=True),
)
```

在 `class Project(db.Model)` 里加：
```python
    engineering_users = db.relationship('User', secondary=project_engineering_users, lazy='selectin')
    maintenance_users = db.relationship('User', secondary=project_maintenance_users, lazy='selectin')
    contact_users = db.relationship('User', secondary=project_contact_users, lazy='selectin')
```

`to_dict()` 里追加：
```python
            'engineering_user_ids': [u.id for u in self.engineering_users if u.deleted_at is None],
            'maintenance_user_ids': [u.id for u in self.maintenance_users if u.deleted_at is None],
            'contact_user_ids': [u.id for u in self.contact_users if u.deleted_at is None],
```

**Step 2: auto-migrate 三张表 (`app/__init__.py`)**

在 `_auto_migrate()` 现有逻辑末尾追加（模仿已有 index 创建的写法）：
```python
    for tbl in ['project_engineering_users', 'project_maintenance_users', 'project_contact_users']:
        if not insp.has_table(tbl):
            db.session.execute(db.text(f"""
                CREATE TABLE {tbl} (
                    project_id INTEGER NOT NULL REFERENCES projects(id) ON DELETE CASCADE,
                    user_id INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
                    PRIMARY KEY (project_id, user_id)
                )
            """))
            db.session.commit()
```

**Step 3: 重启后端验证**

```bash
cd /Users/nijie/Documents/Netflex && pkill -f "python3 run.py" 2>/dev/null; sleep 1; nohup python3 run.py > /tmp/netflex-backend.log 2>&1 & sleep 3; grep -iE "error|traceback" /tmp/netflex-backend.log | head -5
```
Expected: 无 error，Flask 启动成功。

```bash
psql -c "\d project_engineering_users" netflex 2>/dev/null | head -10
```
Expected: 表存在。

**Step 4: Commit**

```bash
git add app/models/org.py app/__init__.py
git commit -m "feat(org): project member M2M tables (engineering/maintenance/contact)"
```

---

## Task 2: 后端 — Project CRUD 支持人员绑定

**Files:** Modify `app/routes/org.py`

**Step 1: 读回人员列表**

Project list/detail 已经通过 `to_dict()` 自动带上三个 `*_user_ids` 数组（Task 1 已改）。**无需改 GET 路由。**

**Step 2: POST/PUT 接收人员数组**

在 `_validate_and_build_project_payload` 同文件里加一个 helper：
```python
def _apply_member_ids(project, data, key, rel_attr):
    """从 data[key] 读 user_id 数组，替换 project.<rel_attr> 的关联。
    key 示例: 'engineering_user_ids'；rel_attr: 'engineering_users'。
    未传 key 时跳过（edit 时只传部分字段的场景）。"""
    if key not in data:
        return None  # 未提供 → 不动
    raw = data.get(key) or []
    if not isinstance(raw, list):
        return 'ids must be an array'
    try:
        ids = [int(x) for x in raw]
    except (TypeError, ValueError):
        return 'ids must be integers'
    if not ids:
        setattr(project, rel_attr, [])
        return None
    users = User.query.filter(User.id.in_(ids), User.deleted_at.is_(None)).all()
    if len(users) != len(set(ids)):
        return 'some user_ids not found or deleted'
    setattr(project, rel_attr, users)
    return None
```

在 `POST /api/projects` 和 `PUT /api/projects/<id>` 里，设置基础字段之后、commit 之前，调用三次：
```python
    for key, attr in [
        ('engineering_user_ids', 'engineering_users'),
        ('maintenance_user_ids', 'maintenance_users'),
        ('contact_user_ids', 'contact_users'),
    ]:
        err = _apply_member_ids(project, data, key, attr)
        if err:
            db.session.rollback()
            return jsonify({'error': f'{key}: {err}'}), 400
```

import 顶部加：`from app.models.user import User`（如果尚未导入）。

**Step 3: 候选池 API（复用 /api/users）**

不新增端点；前端通过 `GET /api/users?role=all` 拉候选。验证前端能用现有 users 列表。**无需改后端**，跳过此步。

**Step 4: 测试**

```bash
TOKEN=$(curl -s -X POST http://localhost:5001/api/auth/login -H 'Content-Type: application/json' -d '{"account":"admin","password":"admin123"}' | python3 -c 'import sys,json;print(json.load(sys.stdin)["token"])')

# 取两个非 admin 账号 id
USER_IDS=$(curl -s "http://localhost:5001/api/users" -H "Authorization: Bearer $TOKEN" | python3 -c 'import sys,json;d=json.load(sys.stdin);ids=[u["id"] for u in (d if isinstance(d,list) else d.get("items",[])) if u.get("role")!="admin"][:2];print(",".join(map(str,ids)))')
echo "USER_IDS=$USER_IDS"

# 创建带人员的项目
curl -s -X POST http://localhost:5001/api/projects \
  -H "Authorization: Bearer $TOKEN" -H 'Content-Type: application/json' \
  -d "{\"name\":\"测试人员绑定\",\"type\":1,\"engineering_user_ids\":[${USER_IDS}]}" | python3 -m json.tool | head -40
```
Expected: 返回包含 `"engineering_user_ids": [..]` 的项目。

**Step 5: Commit**

```bash
git add app/routes/org.py
git commit -m "feat(org): bind engineering/maintenance/contact users on project CRUD"
```

---

## Task 3: 后端 — 同步码端点

**Files:**
- Create `app/utils/sync_code.py`
- Modify `app/routes/org.py`
- Modify `config.py`（加 Redis URL 配置）

**Step 1: 加配置 (`config.py`)**

```python
# Redis 用于同步码等临时缓存
REDIS_URL = os.environ.get('REDIS_URL', 'redis://localhost:6379/0')
```
（保持和现有 os.environ 风格一致）

**Step 2: 创建 `app/utils/sync_code.py`**

```python
"""同步码：Redis 缓存 4 位大写字母，TTL 7200s，项目级别。

对齐老 NetFlex `ProjectController@getSyncCode`：
- key = sync_code:<project_id>
- value = 4 位大写字母（A-Z）
- TTL = 7200 秒
- 有缓存返回缓存+剩余TTL，无则生成并写入
"""
import random
import string
from flask import current_app

try:
    import redis
except ImportError:
    redis = None

_SYNC_CODE_TTL = 7200
_SYNC_CODE_LENGTH = 4
_redis_client = None


def _get_client():
    global _redis_client
    if redis is None:
        return None
    if _redis_client is None:
        url = current_app.config.get('REDIS_URL', 'redis://localhost:6379/0')
        try:
            _redis_client = redis.Redis.from_url(url, decode_responses=True, socket_connect_timeout=2)
            _redis_client.ping()
        except Exception:
            _redis_client = None
    return _redis_client


def get_or_create_sync_code(project_id: int):
    """返回 (code, ttl_seconds) 或抛 RuntimeError 若 Redis 不可用。"""
    client = _get_client()
    if client is None:
        raise RuntimeError('Redis 服务不可用')
    key = f'sync_code:{project_id}'
    code = client.get(key)
    if code:
        ttl = client.ttl(key)
        return code, max(ttl, 0)
    code = ''.join(random.choices(string.ascii_uppercase, k=_SYNC_CODE_LENGTH))
    client.set(key, code, ex=_SYNC_CODE_TTL)
    return code, _SYNC_CODE_TTL
```

**Step 3: 加路由 (`app/routes/org.py`)**

import：
```python
from app.utils.sync_code import get_or_create_sync_code
```

新增路由（放在 Project 其它路由附近）：
```python
@bp.route('/api/projects/<int:pid>/sync-code', methods=['GET'])
@login_required
@role_required('admin')
def get_project_sync_code(pid):
    project = Project.query.filter_by(id=pid).filter(Project.deleted_at.is_(None)).first()
    if not project:
        return jsonify({'error': '项目不存在'}), 404
    try:
        code, ttl = get_or_create_sync_code(pid)
    except RuntimeError as e:
        return jsonify({'error': str(e)}), 503
    return jsonify({'code': code, 'ttl': ttl, 'project_id': pid, 'project_name': project.name})
```

**Step 4: 测试**

先确认本机 Redis 可用（brew services or docker）：
```bash
redis-cli ping 2>&1 | head -1
```
如果返回 `PONG` 则继续；否则：
```bash
brew services start redis 2>&1 | head -3
```

重启后端 + 调用：
```bash
TOKEN=$(cat /tmp/nf-token.txt)
PID=$(curl -s "http://localhost:5001/api/projects" -H "Authorization: Bearer $TOKEN" | python3 -c 'import sys,json;d=json.load(sys.stdin);print(d[0]["id"])')
echo "testing pid=$PID"

curl -s "http://localhost:5001/api/projects/$PID/sync-code" -H "Authorization: Bearer $TOKEN"
echo
# 再次调用应返回同样的 code，TTL 略小
curl -s "http://localhost:5001/api/projects/$PID/sync-code" -H "Authorization: Bearer $TOKEN"
```
Expected: 两次 code 相同，第二次 ttl < 第一次。

**Step 5: Commit**

```bash
git add app/utils/sync_code.py app/routes/org.py config.py
git commit -m "feat(org): add Redis-backed project sync code endpoint"
```

---

## Task 4: 前端 — NfMultiSelect 组件

**Files:** Create `frontend/src/components/NfMultiSelect.vue`

**Step 1: 实现组件**

风格对齐 `NfSelect.vue`：深色面板、白色文字、勾选项显示 check。差异：
- 支持 `modelValue: Array`（v-model 绑定 id 数组）
- 选项带 checkbox，点击切换
- 顶部输入框显示"已选 N 项"或"请选择"
- 面板支持搜索框过滤 options（label includes）
- 外部点击关闭

Props:
| name | type | default | 说明 |
|---|---|---|---|
| modelValue | Array | [] | v-model 绑定 id 数组 |
| options | Array | [] | `[{value, label, desc?}]`，desc 为副标题（如角色） |
| placeholder | String | '请选择' | 未选时占位 |
| searchable | Boolean | true | 是否显示搜索框 |
| emptyText | String | '暂无选项' | 无 options 时的占位 |

Events: `update:modelValue`

参考 NfSelect.vue 的 DOM 结构，在 NfMultiSelect.vue 实现中：
- 面板打开时自动 focus 搜索框
- 选中项在面板顶部显示已勾选状态（用 Check 图标 from lucide-vue-next）
- 外部 click listener 绑在 document 上，组件卸载时移除

不写单测（项目无前端测试框架），下一个任务会在真页面中验证。

**Step 2: Commit**

```bash
git add frontend/src/components/NfMultiSelect.vue
git commit -m "feat(frontend): add NfMultiSelect component"
```

---

## Task 5: 前端 — SyncCodeDialog 组件

**Files:** Create `frontend/src/components/SyncCodeDialog.vue`

**Step 1: 实现组件**

Props:
| name | type | default |
|---|---|---|
| visible | Boolean | false |
| projectId | Number \| null | null |
| projectName | String | '' |

Events: `update:visible`

功能：
- `watch(visible)` 打开时调用 `/api/projects/{projectId}/sync-code`
- 显示：
  - 标题 `{projectName} 同步码`
  - 大号字码（字母间距宽，letter-spacing: 8px, font-size: 48px）
  - `剩余 MM:SS`（`setInterval` 每秒 -1，到 0 停止）
  - "重新获取"按钮（失效/手动调用）
  - "关闭"按钮
- onUnmount / visible=false 时清 interval
- 关闭时重置 interval 和 code

样式沿用 `.dialog-mask` / `.dialog-content` 全局类。

**Step 2: Commit**

```bash
git add frontend/src/components/SyncCodeDialog.vue
git commit -m "feat(frontend): add SyncCodeDialog with countdown"
```

---

## Task 6: 前端 — ProjectManagement 集成

**Files:** Modify `frontend/src/views/ProjectManagement.vue`

**Step 1: 加载用户候选池**

`<script setup>` 里：
```js
import NfMultiSelect from '../components/NfMultiSelect.vue'
import SyncCodeDialog from '../components/SyncCodeDialog.vue'

const userOptions = ref([])  // [{value, label, desc: role_label}]

async function fetchUsers() {
  try {
    const resp = await api.get('/api/users')
    const list = Array.isArray(resp) ? resp : (resp.items || [])
    userOptions.value = list
      .filter(u => u.role !== 'admin')
      .map(u => ({
        value: u.id,
        label: u.realname || u.account,
        desc: roleLabel(u.role),
      }))
  } catch (e) {
    /* toast */
  }
}

function roleLabel(role) {
  return { service: '服务单位', fire: '消防', operator: '运营' }[role] || role
}
```

`onMounted` 里调用 `fetchUsers()`（和 `fetchUnits` 并行）。

**Step 2: 表单数据**

在 `emptyForm()` 里加：
```js
    engineering_user_ids: [],
    maintenance_user_ids: [],
    contact_user_ids: [],
```

`openEditDialog(project)` 读取时：
```js
    engineering_user_ids: project.engineering_user_ids || [],
    maintenance_user_ids: project.maintenance_user_ids || [],
    contact_user_ids: project.contact_user_ids || [],
```

`submitForm` 构造 payload 里加：
```js
    engineering_user_ids: form.value.engineering_user_ids,
    maintenance_user_ids: form.value.maintenance_user_ids,
    contact_user_ids: form.value.contact_user_ids,
```

**Step 3: 加人员表单分区**

在 form-section「授权配置」之后，新增一个 `.form-section`：
```vue
      <div class="form-section">
        <h3>项目人员</h3>
        <div class="form-field">
          <label>工程人员</label>
          <NfMultiSelect
            v-model="form.engineering_user_ids"
            :options="userOptions"
            placeholder="选择工程人员"
          />
        </div>
        <div class="form-field">
          <label>维保人员</label>
          <NfMultiSelect
            v-model="form.maintenance_user_ids"
            :options="userOptions"
            placeholder="选择维保人员"
          />
        </div>
        <div class="form-field">
          <label>联系人</label>
          <NfMultiSelect
            v-model="form.contact_user_ids"
            :options="userOptions"
            placeholder="选择联系人"
          />
        </div>
      </div>
```

**Step 4: 表格操作栏加"同步码"按钮**

表格最后一列"操作"里，在编辑/删除之间加：
```vue
        <button class="btn-text" @click="openSyncCode(project)">同步码</button>
```

脚本里：
```js
const syncCodeVisible = ref(false)
const syncCodeProject = ref(null)

function openSyncCode(project) {
  syncCodeProject.value = project
  syncCodeVisible.value = true
}
```

模板底部加：
```vue
  <SyncCodeDialog
    v-model:visible="syncCodeVisible"
    :project-id="syncCodeProject?.id || null"
    :project-name="syncCodeProject?.name || ''"
  />
```

**Step 5: 启动 dev server 端到端验证**

已在跑的话跳过；否则：
```bash
cd /Users/nijie/Documents/Netflex/frontend && lsof -i:5173 >/dev/null 2>&1 || nohup npm run dev > /tmp/netflex-vite.log 2>&1 &
```

用 Playwright：
1. 访问 http://localhost:5173/projects 登录后
2. 点"新增项目"，填名称、类型、勾选 2 个工程人员、1 个维保人员，保存
3. 编辑刚建的项目，确认人员已勾选
4. 表格里点该项目"同步码"，弹窗显示 4 位大写字母 + MM:SS 倒计时
5. 关闭弹窗，再次打开，码相同，TTL 略小

截图存档 `project-members-form.png` 和 `project-sync-code.png`。

**Step 6: Commit**

```bash
git add frontend/src/views/ProjectManagement.vue
git commit -m "feat(frontend): wire project members multi-select and sync code dialog"
```

---

## Task 7: 回归

**Step 1: 已有页面回归**

Playwright smoke（无控制台错误）：
- /units
- /users
- /personnel
- /projects（列表 + 创建 + 编辑 + 删除）

**Step 2: 同步码并发 / 缓存语义**

```bash
TOKEN=$(cat /tmp/nf-token.txt)
PID=1
# 连续 3 次，code 应相同
for i in 1 2 3; do curl -s "http://localhost:5001/api/projects/$PID/sync-code" -H "Authorization: Bearer $TOKEN" | python3 -c 'import sys,json;d=json.load(sys.stdin);print(d["code"],d["ttl"])'; done
```
Expected: 3 行 code 相同，ttl 递减。

**Step 3: Commit 截图**

```bash
git add project-members-form.png project-sync-code.png
git commit -m "docs: screenshots for project members + sync code"
```

---

## 完成标准

- Project CRUD 支持 `engineering_user_ids` / `maintenance_user_ids` / `contact_user_ids`
- 项目表单可勾选三类人员，保存后回填正确
- 项目列表有"同步码"按钮，点击弹出带倒计时的 4 位大写字母码
- 同一项目重复获取码不变，过期（2小时）后重新生成
- Redis 不可用时返回 503 + 友好 toast 提示
- 无前端控制台错误
- 每个 commit 独立可回滚
