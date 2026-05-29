# 实时定位 — PersonnelListPanel S2 实施 Plan (tracking 复合 key + 收藏后端 + 一键定位)

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 把 S1 留下的 3 大坑收口 — tracking store 重构成复合 key (person/device), 收藏后端表 + store, 一键定位 (室外 panTo + halo / 室内楼层切换 + halo); 新建 PersonnelDetailDrawer 替换 DeviceDetailDrawer.

**Architecture:** S2 不动 PersonnelListPanel 本身的 UI 结构, 只接通 tracking/收藏 store + click handler. backend 加 favorites 表 + 3 个 endpoint. tracking 重构保持 API 名稳定 (track/untrack/toggle/setPrimary/isTracked/primaryId), 内部 Set<number> → Set<string>, 提供 trackedIds 兼容 getter (派生 number Set) 给未改造下游临时用. 详情卡新建 PersonnelDetailDrawer, RealtimePositioning 切换, HistoryTrajectory 仍用旧 DeviceDetailDrawer.

**Tech Stack:** Vue 3 / Pinia / Flask + SQLAlchemy / Vite 8 Rolldown / 部署: `make deploy` (prod 容器 image rebuild)

**关键约束** (来自 memory, 必须遵守):
- 部署 = `make deploy` (不是 `make build-fe`), SSH 用 Tailscale `100.73.245.109`
- 改前端 scp 到 host `/root/Netflex_claude/Netflex/frontend/`
- 改 backend 在服务器 (本地无 backend 文件) — 用 `scp 补丁脚本 + ssh python` 模式
- 浏览器视觉验证由**用户**截图, 不主动 Playwright
- 改完部署后停下等用户验证, 不主动 commit
- HistoryTrajectory 不动: tracking store 改造若破坏旧 API, 必须留 backward-compat getter
- Vue scoped CSS 跨组件 createElement DOM 注意 (memory `feedback_vue_sfc_style_not_global`)

---

## S1 已交付 (S2 不重做)

- PersonnelListPanel.vue 完整 UI 框架 (tab / search / 部门 select / 60px 双行 row / 3 个 SVG 按钮 / 折叠 fab)
- `trackedKeys` / `favoriteKeys` props 已接受 (S1 父传 `new Set()` 占位)
- 行内 ★ / ⊕ / → 3 个按钮 click 当前都 emit `click-row` (S2 拆开各自 action)
- `personnelRows.js` 派生函数
- backend `Personnel.to_dict.active_bindings` 含 `talkie_id`

---

## 数据流

```
Backend:
  GET /api/me/favorites                                    → [{entity_type, entity_id, created_at}]
  POST /api/me/favorites {entity_type, entity_id}          → 201 / 409 dup
  DELETE /api/me/favorites/<entity_type>/<entity_id>       → 204

Frontend stores:
  useFavoritesStore       — Set<string> 复合 key (跟 tracking 对齐)
  useTrackingStore        — 重构: Set<number> → Set<string> 复合 key + 旧 API 兼容
                            trackedKeys (Set<string>) | primaryKey (string) | track(key) | untrack(key) | toggle(key) | setPrimary(key) | isTracked(key) | isPrimary(key)
                            trackedIds (Set<number>, 兼容 getter, 派生 device_id 并集) | primaryId (number, 派生 primaryKey 的 device_id, person 的话取第一个 device)

行内按钮 (PersonnelListPanel):
  ⊕ 一键定位     → emit 'locate' (key)  → RealtimePositioning.locateEntity(key)
  ★ 加入跟踪     → tracking.toggle(key)   (PersonnelListPanel 内部调 store, 不 emit)
  ♥ 收藏         → favoritesStore.toggle(key)
  → 详情卡      → emit 'open-detail' (key)
  (整行 click 已删, S1 末)
```

---

## 文件结构 (S2 范围)

| 操作 | 文件 | 责任 |
|---|---|---|
| **新建** | `app/models/favorite.py` | Favorite 模型 (id/user_id/entity_type/entity_id/created_at, UNIQUE(user_id, entity_type, entity_id)) |
| **新建** | `app/routes/favorites.py` | 3 个 endpoint (GET 列表 / POST 加 / DELETE 删) + login_required + 测试 |
| **修改** | `app/__init__.py` | 注册 favorites blueprint |
| **修改** | `app/__init__.py` (bootstrap) | favorites 表 create_all 自动建 (sqlite 兼容) |
| **新建** | `tests/test_favorites.py` | pytest 用例 (create/list/dup 409/delete) |
| **新建** | `frontend/src/stores/favorites.js` | useFavoritesStore (Pinia, load/add/remove/toggle/isFavorite/keys/entries) |
| **修改** | `frontend/src/stores/tracking.js` | 重构成 Set<string> + 兼容 getter |
| **新建** | `frontend/src/views/location-map/realtime/locateEntity.js` | locateEntity helper (室外 panTo+halo, 室内 enterIndoor+设楼层+halo) |
| **修改** | `frontend/src/views/location-map/realtime/markerRenderer.css` | 新增 `.rt-marker--locate-halo` 3 秒脉冲 class |
| **修改** | `frontend/src/views/location-map/components/PersonnelListPanel.vue` | 行内 3 个按钮分别 emit `locate` / 内部 toggle 跟踪/收藏 / emit `open-detail`; tab 切换接 store real data |
| **修改** | `frontend/src/views/location-map/RealtimePositioning.vue` | 引入 favoritesStore + tracking 重构后 props; PersonnelListPanel 传 trackedKeys/favoriteKeys; 新 locateEntity handler; DeviceDetailDrawer → PersonnelDetailDrawer |
| **修改** | `frontend/src/views/location-map/components/TrackingChipBar.vue` | 适配复合 key (chip 显示 '人 张三 (2 台)' / '机 TLK-001'); 仍用 `tracking.tracked` 但形态变了 |
| **修改** | `frontend/src/views/location-map/components/DeviceMarkerTooltip.vue` | hover marker 显示其关联 person (active_bindings 反查) |
| **修改** | `frontend/src/views/location-map/realtime/markerRenderer.js` | tracking.isTracked 用 device_id 兼容 getter, 不动 |
| **修改** | `frontend/src/views/location-map/realtime/trailRenderer.js` | 同上, 用 trackedIds 兼容 getter |
| **新建** | `frontend/src/views/location-map/components/PersonnelDetailDrawer.vue` | 大头像+部门 path+主操作+绑定列表+详细字段折叠 |
| **不动** | `frontend/src/views/location-map/components/DeviceDetailDrawer.vue` | HistoryTrajectory 仍用 |

---

## Task 1: backend Favorite 模型 + migration

**Files:**
- Create: `app/models/favorite.py`
- Modify: `app/__init__.py` (import + create_all)

> **不用本地 Edit**, 用 ssh + python 脚本写文件 (本地无 backend 文件).

- [ ] **Step 1: 在服务器写 app/models/favorite.py**

```bash
ssh root@100.73.245.109 'cat > /root/Netflex_claude/Netflex/app/models/favorite.py << "EOF"
from datetime import datetime, timezone

from app.extensions import db


class Favorite(db.Model):
    """用户收藏 — 复合 entity (person/device).

    跨实体收藏复合 key 对齐 tracking store: '<entity_type>:<entity_id>'.
    """
    __tablename__ = "favorites"
    __table_args__ = (
        db.UniqueConstraint("user_id", "entity_type", "entity_id", name="uq_favorites_user_entity"),
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    entity_type = db.Column(db.String(20), nullable=False)  # person | device
    entity_id = db.Column(db.Integer, nullable=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

    def to_dict(self):
        return {
            "id": self.id,
            "user_id": self.user_id,
            "entity_type": self.entity_type,
            "entity_id": self.entity_id,
            "created_at": self.created_at.isoformat() if self.created_at else None,
        }
EOF'
```

- [ ] **Step 2: 验证文件存在 + 导入语法**

```bash
ssh root@100.73.245.109 'cd /root/Netflex_claude/Netflex && python3 -c "from app.models.favorite import Favorite; print(Favorite.__tablename__)"'
```

预期: 输出 `favorites`. 若 ImportError, 检查文件内容.

- [ ] **Step 3: 在 app/__init__.py 注册 import (让 SQLAlchemy 看到模型)**

```bash
ssh root@100.73.245.109 'cd /root/Netflex_claude/Netflex && grep -n "from app.models" app/__init__.py | head -10'
```

找到 `from app.models...` 那段 (通常多个 import). 用 python 补丁脚本追加:

```bash
ssh root@100.73.245.109 'python3 -c "
import io
path = \"app/__init__.py\"
src = io.open(path, \"r\", encoding=\"utf-8\").read()
needle = \"from app.models.personnel import Personnel\"
add = \"from app.models.favorite import Favorite  # noqa: F401\"
if needle not in src:
    print(\"NEEDLE NOT FOUND - manual fix\")
elif add in src:
    print(\"ALREADY ADDED\")
else:
    src = src.replace(needle, needle + \"\\n\" + add)
    io.open(path, \"w\", encoding=\"utf-8\").write(src)
    print(\"ADDED Favorite import\")
"' 
```

> 若 `from app.models.personnel import Personnel` 不存在 (路径不一样), grep 找其他 from app.models 行作 anchor.

- [ ] **Step 4: deploy 触发 create_all (favorites 表自动建)**

```bash
ssh root@100.73.245.109 'cd /root/Netflex_claude/Netflex && make deploy' 2>&1 | tail -10
```

预期 smoke test 4 pass.

- [ ] **Step 5: 验证表创建**

```bash
ssh root@100.73.245.109 'docker exec netflex-db psql -U netflex -d netflex -c "\d favorites"'
```

预期看到 `favorites` 表 schema (id/user_id/entity_type/entity_id/created_at + UNIQUE constraint).

> 本任务无 commit, 等 T5 全部完成一起.

---

## Task 2: backend favorites 路由 + 测试

**Files:**
- Create: `app/routes/favorites.py`
- Modify: `app/__init__.py` (注册 blueprint)
- Create: `tests/test_favorites.py`

- [ ] **Step 1: ssh 写 app/routes/favorites.py**

```bash
ssh root@100.73.245.109 'cat > /root/Netflex_claude/Netflex/app/routes/favorites.py << "EOF"
"""收藏 CRUD — 当前用户作用域. Spec: RTP-PL S2."""
from flask import Blueprint, jsonify, request
from sqlalchemy.exc import IntegrityError

from app.extensions import db
from app.models.favorite import Favorite
from app.utils.auth import login_required, current_user_id

bp = Blueprint("favorites", __name__)

ALLOWED_TYPES = {"person", "device"}


@bp.route("/api/me/favorites", methods=["GET"])
@login_required
def list_my_favorites():
    uid = current_user_id()
    items = Favorite.query.filter_by(user_id=uid) \
        .order_by(Favorite.created_at.desc()).all()
    return jsonify([f.to_dict() for f in items])


@bp.route("/api/me/favorites", methods=["POST"])
@login_required
def add_favorite():
    uid = current_user_id()
    data = request.get_json(silent=True) or {}
    entity_type = data.get("entity_type")
    entity_id = data.get("entity_id")
    if entity_type not in ALLOWED_TYPES:
        return jsonify({"error": "entity_type must be person|device"}), 400
    try:
        entity_id = int(entity_id)
    except (TypeError, ValueError):
        return jsonify({"error": "entity_id required (int)"}), 400

    f = Favorite(user_id=uid, entity_type=entity_type, entity_id=entity_id)
    db.session.add(f)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify({"error": "already favorited"}), 409
    return jsonify(f.to_dict()), 201


@bp.route("/api/me/favorites/<entity_type>/<int:entity_id>", methods=["DELETE"])
@login_required
def remove_favorite(entity_type, entity_id):
    uid = current_user_id()
    if entity_type not in ALLOWED_TYPES:
        return jsonify({"error": "entity_type must be person|device"}), 400
    f = Favorite.query.filter_by(
        user_id=uid, entity_type=entity_type, entity_id=entity_id,
    ).first()
    if not f:
        return jsonify({"error": "not found"}), 404
    db.session.delete(f)
    db.session.commit()
    return "", 204
EOF
echo "WROTE app/routes/favorites.py"'
```

- [ ] **Step 2: 注册 blueprint 到 app/__init__.py**

先 grep 看现有 register_blueprint 模式:

```bash
ssh root@100.73.245.109 'cd /root/Netflex_claude/Netflex && grep -n "register_blueprint\|from app.routes" app/__init__.py | head -10'
```

期望看到一系列 `from app.routes.X import bp as X_bp` 和 `app.register_blueprint(X_bp)`.

加 favorites blueprint, 跟着已有模式. ssh + python 脚本:

```bash
ssh root@100.73.245.109 'python3 -c "
import io
path = \"app/__init__.py\"
src = io.open(path, \"r\", encoding=\"utf-8\").read()
# 找 personnel blueprint 作 anchor
imp_old = \"from app.routes.personnel import bp as personnel_bp\"
imp_new = imp_old + \"\\nfrom app.routes.favorites import bp as favorites_bp\"
reg_old = \"app.register_blueprint(personnel_bp)\"
reg_new = reg_old + \"\\n    app.register_blueprint(favorites_bp)\"

if imp_old not in src:
    print(\"IMP ANCHOR MISS\")
elif imp_new.split(\"\\n\")[1] in src:
    print(\"IMP ALREADY\")
else:
    src = src.replace(imp_old, imp_new)
    print(\"IMP DONE\")

if reg_old not in src:
    print(\"REG ANCHOR MISS\")
elif \"app.register_blueprint(favorites_bp)\" in src:
    print(\"REG ALREADY\")
else:
    # reg_old 在函数内, 缩进可能不同; 用更宽松匹配
    src = src.replace(reg_old, reg_new)
    print(\"REG DONE\")

io.open(path, \"w\", encoding=\"utf-8\").write(src)
"'
```

> 若 anchor 不匹配, ssh 手动 vi/sed 加 import + register. 行号 grep 找定位.

- [ ] **Step 3: deploy + smoke test**

```bash
ssh root@100.73.245.109 'cd /root/Netflex_claude/Netflex && make deploy' 2>&1 | tail -10
```

- [ ] **Step 4: ssh 写 tests/test_favorites.py**

```bash
ssh root@100.73.245.109 'cat > /root/Netflex_claude/Netflex/tests/test_favorites.py << "EOF"
"""Tests for /api/me/favorites — RTP-PL S2."""


def test_add_and_list_favorite(authed_client, sample_personnel):
    """添加 + 列表往返."""
    r = authed_client.post("/api/me/favorites",
                            json={"entity_type": "person", "entity_id": sample_personnel.id})
    assert r.status_code == 201
    assert r.json["entity_type"] == "person"
    assert r.json["entity_id"] == sample_personnel.id

    r2 = authed_client.get("/api/me/favorites")
    assert r2.status_code == 200
    assert any(f["entity_id"] == sample_personnel.id for f in r2.json)


def test_duplicate_favorite_409(authed_client, sample_personnel):
    payload = {"entity_type": "person", "entity_id": sample_personnel.id}
    authed_client.post("/api/me/favorites", json=payload)
    r2 = authed_client.post("/api/me/favorites", json=payload)
    assert r2.status_code == 409


def test_invalid_type_400(authed_client):
    r = authed_client.post("/api/me/favorites",
                            json={"entity_type": "alarm", "entity_id": 1})
    assert r.status_code == 400


def test_delete_favorite(authed_client, sample_personnel):
    authed_client.post("/api/me/favorites",
                        json={"entity_type": "person", "entity_id": sample_personnel.id})
    r = authed_client.delete(f"/api/me/favorites/person/{sample_personnel.id}")
    assert r.status_code == 204

    r2 = authed_client.get("/api/me/favorites")
    assert all(f["entity_id"] != sample_personnel.id for f in r2.json)


def test_delete_missing_404(authed_client):
    r = authed_client.delete("/api/me/favorites/person/99999")
    assert r.status_code == 404


def test_add_device_favorite(authed_client, sample_device):
    """收藏独立机也支持."""
    r = authed_client.post("/api/me/favorites",
                            json={"entity_type": "device", "entity_id": sample_device.id})
    assert r.status_code == 201
EOF
echo "WROTE tests/test_favorites.py"'
```

> 注意: `authed_client` / `sample_personnel` / `sample_device` fixture 可能项目里已有 (检查 `tests/conftest.py`); 若没有, 用现有的 mock 用户/人员 fixture 适配.

- [ ] **Step 5: 跑 pytest**

```bash
ssh root@100.73.245.109 'cd /root/Netflex_claude/Netflex && docker exec netflex-app pytest tests/test_favorites.py -v 2>&1 | tail -20'
```

预期: 6 个 test 全 pass. 若 fixture 不存在或路径不同, 调整 test 用现有 fixture.

> 本任务无 commit.

---

## Task 3: frontend useFavoritesStore (Pinia)

**Files:**
- Create: `frontend/src/stores/favorites.js`

- [ ] **Step 1: 写 favorites.js**

写到 `d:/ETC_project/Netflex_claude_ni/frontend/src/stores/favorites.js`:

```javascript
/**
 * favorites.js — 用户收藏 store (复合 entity: person/device).
 * RTP-PL S2 (2026-05-29). 跨实体复合 key '<entity_type>:<entity_id>' 跟 tracking 对齐.
 */
import { defineStore } from 'pinia'
import { ref, computed } from 'vue'
import { api } from '../api'

export const useFavoritesStore = defineStore('favorites', () => {
  const entries = ref([])  // [{id, entity_type, entity_id, created_at}]
  const loaded = ref(false)

  const keys = computed(() => new Set(entries.value.map(e => `${e.entity_type}:${e.entity_id}`)))
  const isFavorite = computed(() => (key) => keys.value.has(key))

  function _parseKey(key) {
    const [t, id] = String(key).split(':')
    return { entity_type: t, entity_id: Number(id) }
  }

  async function load() {
    try {
      const r = await api.get('/api/me/favorites')
      entries.value = Array.isArray(r) ? r : (r.items || [])
      loaded.value = true
    } catch (e) {
      console.error('[favorites] load failed', e)
      entries.value = []
      loaded.value = true   // 失败也算 loaded, 避免反复重试
    }
  }
  async function add(key) {
    const p = _parseKey(key)
    try {
      const created = await api.post('/api/me/favorites', p)
      entries.value = [created, ...entries.value]
    } catch (e) {
      if (e?.response?.status === 409) return  // 已收藏, 静默忽略
      console.error('[favorites] add failed', e)
    }
  }
  async function remove(key) {
    const p = _parseKey(key)
    try {
      await api.delete(`/api/me/favorites/${p.entity_type}/${p.entity_id}`)
      entries.value = entries.value.filter(e => !(e.entity_type === p.entity_type && e.entity_id === p.entity_id))
    } catch (e) {
      console.error('[favorites] remove failed', e)
    }
  }
  async function toggle(key) {
    if (keys.value.has(key)) await remove(key)
    else await add(key)
  }
  function clear() { entries.value = []; loaded.value = false }

  return { entries, loaded, keys, isFavorite, load, add, remove, toggle, clear }
})
```

- [ ] **Step 2: scp**

```
scp d:/ETC_project/Netflex_claude_ni/frontend/src/stores/favorites.js root@100.73.245.109:/root/Netflex_claude/Netflex/frontend/src/stores/favorites.js
```

> 本任务暂不 deploy (等 T4 + T6 集成后一起 deploy).

---

## Task 4: tracking.js 重构成复合 key (保留旧 API 兼容)

**Files:**
- Modify: `frontend/src/stores/tracking.js`

> 当前 tracking 存 Set<number> (device_id), 重构成 Set<string> (复合 key). 保留旧方法名签名, 内部 string key. 加 `trackedIds` getter 派生 number Set (兼容未改造的 marker/trail).

- [ ] **Step 1: 重写 tracking.js**

完全替换 `d:/ETC_project/Netflex_claude_ni/frontend/src/stores/tracking.js`:

```javascript
/**
 * tracking.js — RTP-PL S2: 复合 key 重构.
 *
 * 复合 key 形如 'person:123' / 'device:456' (跟 favorites 对齐).
 * MAX_TRACKED = 5 (人+独立机 总和).
 *
 * **兼容性**: 加 trackedIds / primaryId getter 派生 number Set / number, 给未改造下游用.
 *   - 'person:N' → expandToDeviceIds 需要 personnel 数据, store 不持; 由调用方 (markerRenderer) 通过外部 helper 展开.
 *   - trackedIds (兼容 getter) 简化为: 解析 device key 直接取 id, person key 取 _registeredDeviceIds[key] (如果父注册了).
 *
 * 为不依赖外部 personnel 数据, store 提供 registerExpandedDeviceIds(key, [deviceIds]) — 父组件 (RealtimePositioning)
 * 在 person 入跟踪时调用, 记录该 person 当前对讲机 device_id 列表. tracking 内部用这个 map 派生 trackedIds.
 *
 * Spec: docs/superpowers/specs/2026-05-29-realtime-positioning-personnel-list-redesign.md §7.
 */
import { defineStore } from 'pinia'
import { ref, computed } from 'vue'

export const MAX_TRACKED = 5

export function parseKey(key) {
  const s = String(key)
  const [kind, idStr] = s.split(':')
  const id = Number(idStr)
  return { kind, id, key: s }
}

export const useTrackingStore = defineStore('tracking', () => {
  /** @type {import('vue').Ref<Set<string>>} */
  const trackedKeysSet = ref(new Set())
  /** @type {import('vue').Ref<string|null>} */
  const primaryKey = ref(null)
  /** 已注册的 key → device_id 映射 (父组件入跟踪时 register, 离开时清) */
  const registeredDeviceIds = ref(new Map())  // key → number[]
  const lastFullError = ref(0)

  const trackedKeys = computed(() => Array.from(trackedKeysSet.value))
  const isTracked = computed(() => (key) => trackedKeysSet.value.has(String(key)))
  const isPrimary = computed(() => (key) => primaryKey.value === String(key))
  const isFull = computed(() => trackedKeysSet.value.size >= MAX_TRACKED)

  // 兼容 getter — 给未改造的下游 (markerRenderer / trailRenderer / 旧代码) 用 number ID
  const trackedIds = computed(() => {
    const out = new Set()
    for (const key of trackedKeysSet.value) {
      const ids = registeredDeviceIds.value.get(key) || []
      for (const id of ids) out.add(id)
      // 兜底: device key 自身就是 device_id
      const { kind, id } = parseKey(key)
      if (kind === 'device' && Number.isFinite(id)) out.add(id)
    }
    return out
  })
  // 兼容 tracked (number 数组, S1 之前的接口)
  const tracked = computed(() => Array.from(trackedIds.value))
  const primaryId = computed(() => {
    if (!primaryKey.value) return null
    const ids = registeredDeviceIds.value.get(primaryKey.value)
    if (ids && ids.length > 0) return ids[0]
    const { kind, id } = parseKey(primaryKey.value)
    return kind === 'device' ? id : null
  })

  function track(key) {
    key = String(key)
    if (!key || key === 'null:NaN') return false
    if (trackedKeysSet.value.has(key)) {
      primaryKey.value = key
      return true
    }
    if (trackedKeysSet.value.size >= MAX_TRACKED) {
      lastFullError.value = Date.now()
      return false
    }
    const next = new Set(trackedKeysSet.value)
    next.add(key)
    trackedKeysSet.value = next
    primaryKey.value = key
    return true
  }
  function untrack(key) {
    key = String(key)
    if (!trackedKeysSet.value.has(key)) return false
    const next = new Set(trackedKeysSet.value)
    next.delete(key)
    trackedKeysSet.value = next
    registeredDeviceIds.value.delete(key)
    if (primaryKey.value === key) {
      primaryKey.value = next.size > 0 ? Array.from(next).pop() : null
    }
    return true
  }
  function toggle(key) {
    if (trackedKeysSet.value.has(String(key))) return untrack(key)
    return track(key)
  }
  function setPrimary(key) {
    key = String(key)
    if (!trackedKeysSet.value.has(key)) return false
    primaryKey.value = key
    return true
  }
  function clear() {
    trackedKeysSet.value = new Set()
    primaryKey.value = null
    registeredDeviceIds.value = new Map()
  }
  function registerExpandedDeviceIds(key, deviceIds) {
    registeredDeviceIds.value.set(String(key), Array.isArray(deviceIds) ? deviceIds.slice() : [])
  }

  return {
    // 新 API (S2)
    trackedKeysSet, primaryKey, trackedKeys, isTracked, isPrimary, isFull,
    track, untrack, toggle, setPrimary, clear, registerExpandedDeviceIds,
    parseKey,
    // 兼容 (S1 + 旧下游)
    trackedIds, tracked, primaryId,
    MAX_TRACKED, lastFullError,
  }
})
```

- [ ] **Step 2: scp**

```
scp d:/ETC_project/Netflex_claude_ni/frontend/src/stores/tracking.js root@100.73.245.109:/root/Netflex_claude/Netflex/frontend/src/stores/tracking.js
```

> 暂不 deploy. T6 集成后一起.

---

## Task 5: PersonnelListPanel 接通 store + 行内按钮拆 emit

**Files:**
- Modify: `frontend/src/views/location-map/components/PersonnelListPanel.vue`

S1 末态: 行内 3 个按钮 (⊕ / ★ / →) 都 `@click="$emit('click-row', r.key)"` 占位. S2 拆开:
- ⊕ 定位 → `emit('locate', key)`
- ★ 跟踪 → 内部调 store.toggle (不 emit, store 是组件直接可访问)
- → 详情 → `emit('open-detail', key)`

- [ ] **Step 1: 改 template button click + emits**

Read `d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/components/PersonnelListPanel.vue` 找 3 个按钮.

Edit ⊕ 按钮:
old_string:
```
              <button class="plp-row-btn" @click.stop="$emit('click-row', r.key)" title="一键定位 (S2 实装)" type="button">
```
new_string:
```
              <button class="plp-row-btn" @click.stop="$emit('locate', r.key)" title="一键定位" type="button">
```

Edit ★ 按钮:
old_string:
```
              <button
                class="plp-row-btn plp-row-btn--track"
                :class="{ 'is-active': trackedKeys.has(r.key) }"
                @click.stop="$emit('click-row', r.key)"
                title="加入跟踪 (S2 实装)"
                type="button"
              >
```
new_string:
```
              <button
                class="plp-row-btn plp-row-btn--track"
                :class="{ 'is-active': trackedKeys.has(r.key) }"
                @click.stop="onToggleTrack(r.key)"
                :title="trackedKeys.has(r.key) ? '取消跟踪' : '加入跟踪'"
                type="button"
              >
```

Edit → 按钮:
old_string:
```
          <button
            class="plp-row-detail"
            @click.stop="$emit('click-row', r.key)"
            title="查看详情"
            type="button"
          >
```
new_string:
```
          <button
            class="plp-row-detail"
            @click.stop="$emit('open-detail', r.key)"
            title="查看详情"
            type="button"
          >
```

- [ ] **Step 2: 改 defineEmits + 加 onToggleTrack handler + 接收 store**

Edit:
old_string:
```
defineEmits(['click-row', 'hover-row'])
```
new_string:
```
const emit = defineEmits(['locate', 'open-detail', 'hover-row', 'track-toggle'])

// T5 (S2): 跟踪按钮直接调父注入的 toggle (避免组件直接依赖 store, 父侧统一管理 expand+register)
function onToggleTrack(key) {
  emit('track-toggle', key)
}
```

> 说明: 跟踪 toggle 仍走 emit, 让父组件 (RealtimePositioning) 决定如何调 store (因为还要 registerExpandedDeviceIds — 即 person → device_id 数组的 expand). 收藏类似, 但简单 (无需 expand), 也走 emit.

实际上收藏更应该子组件直接调 favoritesStore.toggle. 但 S2 我们让两个 toggle 都 emit, 父统一调度, 保持子组件 pure presentation.

加 favorite-toggle emit + onToggleFav handler:

old_string:
```
const emit = defineEmits(['locate', 'open-detail', 'hover-row', 'track-toggle'])

// T5 (S2): 跟踪按钮直接调父注入的 toggle (避免组件直接依赖 store, 父侧统一管理 expand+register)
function onToggleTrack(key) {
  emit('track-toggle', key)
}
```

new_string:
```
const emit = defineEmits(['locate', 'open-detail', 'hover-row', 'track-toggle', 'favorite-toggle'])

function onToggleTrack(key) { emit('track-toggle', key) }
function onToggleFav(key) { emit('favorite-toggle', key) }
```

> S2 占位: ★ 按钮我们已经接 onToggleTrack. ♥ 收藏按钮 S1 未加, 这里也不加 (用户没要求加新按钮). 收藏功能通过详情卡内主操作触发 — S2 范围里详情卡 PersonnelDetailDrawer 主操作行有 ♥ 按钮.

> 移除 onToggleFav (不需要) — 简化 emits 为 `['locate', 'open-detail', 'hover-row', 'track-toggle']`.

old_string:
```
const emit = defineEmits(['locate', 'open-detail', 'hover-row', 'track-toggle', 'favorite-toggle'])

function onToggleTrack(key) { emit('track-toggle', key) }
function onToggleFav(key) { emit('favorite-toggle', key) }
```

new_string:
```
const emit = defineEmits(['locate', 'open-detail', 'hover-row', 'track-toggle'])

function onToggleTrack(key) { emit('track-toggle', key) }
```

- [ ] **Step 3: tab 切换接 store real data**

S1 末态: tracked/favorited tab 是 disabled. S2 启用 — 根据 props.trackedKeys 和 props.favoriteKeys 计算 count, 不再 disabled.

Edit TABS:
old_string:
```
const TABS = computed(() => [
  { key: 'all', label: '全部', count: null, disabled: false },
  { key: 'tracked', label: '跟踪', count: props.trackedKeys.size, disabled: true },
  { key: 'favorited', label: '收藏', count: props.favoriteKeys.size, disabled: true },
  { key: 'orphan', label: '未绑定', count: orphanRows.value.length, disabled: false },
])
```
new_string:
```
const TABS = computed(() => [
  { key: 'all', label: '全部', count: null, disabled: false },
  { key: 'tracked', label: '跟踪', count: props.trackedKeys.size, disabled: false },
  { key: 'favorited', label: '收藏', count: props.favoriteKeys.size, disabled: false },
  { key: 'orphan', label: '未绑定', count: orphanRows.value.length, disabled: false },
])
```

- [ ] **Step 4: groups computed 加 tracked/favorited 真实数据 (跨 person+orphan 合并)**

Edit groups:
old_string:
```
const groups = computed(() => {
  if (activeTab.value === 'orphan') {
    if (filteredOrphanRows.value.length === 0) return []
    return [{ key: '__orphan__', label: '独立对讲机', rows: filteredOrphanRows.value }]
  }
  if (activeTab.value === 'tracked' || activeTab.value === 'favorited') {
    return []   // S1 占位 (tab 已 disabled, 实际进不来)
  }
  // 'all': 仅 person rows (orphan 已移到独立 tab)
  return groupRowsByDepartment(filteredPersonRows.value, [], props.departments)
})
```

new_string:
```
const groups = computed(() => {
  if (activeTab.value === 'orphan') {
    if (filteredOrphanRows.value.length === 0) return []
    return [{ key: '__orphan__', label: '独立对讲机', rows: filteredOrphanRows.value }]
  }
  if (activeTab.value === 'tracked') {
    const all = [...filteredPersonRows.value, ...filteredOrphanRows.value].filter(r => props.trackedKeys.has(r.key))
    if (all.length === 0) return []
    return [{ key: '__tracked__', label: '已跟踪', rows: all }]
  }
  if (activeTab.value === 'favorited') {
    const all = [...filteredPersonRows.value, ...filteredOrphanRows.value].filter(r => props.favoriteKeys.has(r.key))
    if (all.length === 0) return []
    return [{ key: '__favorited__', label: '已收藏', rows: all }]
  }
  // 'all': 仅 person rows (orphan 已移到独立 tab)
  return groupRowsByDepartment(filteredPersonRows.value, [], props.departments)
})
```

- [ ] **Step 5: scp**

```
scp d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/components/PersonnelListPanel.vue root@100.73.245.109:/root/Netflex_claude/Netflex/frontend/src/views/location-map/components/PersonnelListPanel.vue
```

> 暂不 deploy. T6 集成完一起.

---

## Task 6: RealtimePositioning 接通 store + emit handler + 一键定位入口

**Files:**
- Modify: `frontend/src/views/location-map/RealtimePositioning.vue`

- [ ] **Step 1: import favoritesStore + onMounted load**

Read `d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/RealtimePositioning.vue`.

加 import:
old_string:
```
import { useTrackingStore } from '../../stores/tracking'
```
new_string:
```
import { useTrackingStore } from '../../stores/tracking'
import { useFavoritesStore } from '../../stores/favorites'
```

加 store 实例化:
old_string:
```
const tracking = useTrackingStore()
```
new_string:
```
const tracking = useTrackingStore()
const favorites = useFavoritesStore()
```

加 onMounted load:
old_string:
```
onMounted(async () => {
  await loadInitial()
  startStatsRefresh()
})
```
new_string:
```
onMounted(async () => {
  await loadInitial()
  startStatsRefresh()
  favorites.load()
})
```

- [ ] **Step 2: PersonnelListPanel props 传 trackedKeys + favoriteKeys**

old_string:
```
        <PersonnelListPanel
          :personnel="personnel"
          :devices="allDevices"
          :departments="departments"
          :positions="positions"
          @click-row="onClickRow"
          @hover-row="onHoverRow"
          class="realtime__list lmg-z-list"
        />
```

new_string:
```
        <PersonnelListPanel
          :personnel="personnel"
          :devices="allDevices"
          :departments="departments"
          :positions="positions"
          :tracked-keys="tracking.trackedKeysSet"
          :favorite-keys="favorites.keys"
          @locate="locateEntity"
          @open-detail="onOpenDetail"
          @track-toggle="onTrackToggle"
          @hover-row="onHoverRow"
          class="realtime__list lmg-z-list"
        />
```

- [ ] **Step 3: 加 onTrackToggle / onOpenDetail / locateEntity 函数**

在 script 内 (onClickRow 附近):

old_string:
```
function onClickRow(key) {
  const parsed = _parseRowKey(key)
  if (!parsed) return
  if (parsed.kind === 'device') {
    selectDevice(parsed.id, { addToTrack: false })
    return
  }
  // person:X → 取该人 active_bindings 第一个对讲机
  const p = personnel.value.find(x => x.id === parsed.id)
  if (!p) return
  const firstBinding = (p.active_bindings || []).find(
    b => devices.value.find(d => d.id === b.device_id && d.product_type === '对讲机')
  )
  if (firstBinding) selectDevice(firstBinding.device_id, { addToTrack: false })
}
```

new_string:
```
function onClickRow(key) {
  const parsed = _parseRowKey(key)
  if (!parsed) return
  if (parsed.kind === 'device') {
    selectDevice(parsed.id, { addToTrack: false })
    return
  }
  const p = personnel.value.find(x => x.id === parsed.id)
  if (!p) return
  const firstBinding = (p.active_bindings || []).find(
    b => devices.value.find(d => d.id === b.device_id && d.product_type === '对讲机')
  )
  if (firstBinding) selectDevice(firstBinding.device_id, { addToTrack: false })
}

// RTP-PL S2: open-detail emit (PersonnelDetailDrawer 处理, T8 引入)
function onOpenDetail(key) {
  drawerOpen.value = true
  drawerActiveKey.value = key   // S2 drawer 用 key, S1 drawer 用 device_id; T8 drawer 改造
}

// RTP-PL S2: 跟踪 toggle — person 时同步 registerExpandedDeviceIds (让 markerRenderer/trail 兼容 getter 派生 trackedIds)
function onTrackToggle(key) {
  const parsed = _parseRowKey(key)
  if (!parsed) return
  if (tracking.isTracked(key)) {
    tracking.untrack(key)
    return
  }
  // 入跟踪前 register expand
  let deviceIds = []
  if (parsed.kind === 'person') {
    const p = personnel.value.find(x => x.id === parsed.id)
    if (p) {
      deviceIds = (p.active_bindings || [])
        .map(b => b.device_id)
        .filter(id => devices.value.find(d => d.id === id && d.product_type === '对讲机') || allDevices.value.find(d => d.id === id && d.product_type === '对讲机'))
    }
  } else if (parsed.kind === 'device') {
    deviceIds = [parsed.id]
  }
  tracking.registerExpandedDeviceIds(key, deviceIds)
  const ok = tracking.track(key)
  if (!ok) toast(`已达 ${tracking.MAX_TRACKED} 个上限, 请先取消其他`)
}

// RTP-PL S2: 一键定位
import { locateEntity as _locateEntityHelper } from './realtime/locateEntity.js'
async function locateEntity(key) {
  await _locateEntityHelper(key, {
    personnel: personnel.value,
    devices: allDevices.value,
    positions: positions.value,
    areas: areas.value,
    mode,
    selectedAreaId,
    currentFloorId,
    map: () => map.value,
    onRequestEnterIndoor,
    onRequestExitIndoor,
    toast,
  })
}
```

> 注意 `import` 应该在 script 顶部, 不在函数里. 上面 inline import 仅示意, 实际改 script 顶部 import 区:

- [ ] **Step 4: 把 locateEntity import 移到 script 顶部 + drawerActiveKey ref**

old_string:
```
import { enterIndoorWithTransition, exitIndoorWithTransition } from './realtime/cinematicTransition'
```
new_string:
```
import { enterIndoorWithTransition, exitIndoorWithTransition } from './realtime/cinematicTransition'
import { locateEntity as _locateEntityHelper } from './realtime/locateEntity'
```

加 drawerActiveKey ref:
old_string:
```
const drawerActiveId = ref(null)
```
new_string:
```
const drawerActiveId = ref(null)
const drawerActiveKey = ref(null)   // S2: PersonnelDetailDrawer 用 key (兼容 device_id 旧 drawer)
```

> 在 locateEntity 函数里去掉 inline import 那行.

- [ ] **Step 5: scp + deploy + 用户验证**

T6 集成完, 但 locateEntity 助手 + PersonnelDetailDrawer 都未实施 (T7/T8), 所以暂时:
- onOpenDetail / drawerActiveKey 已加 (drawer 切换还没接好)
- locateEntity 引用 './realtime/locateEntity' (文件不存在 → build 报错)

策略: 把 step 4 import locateEntity 注释掉 + locateEntity 函数体留 console.log 占位, deploy 不报错; T7 加文件后取消注释.

Edit:
old_string:
```
import { enterIndoorWithTransition, exitIndoorWithTransition } from './realtime/cinematicTransition'
import { locateEntity as _locateEntityHelper } from './realtime/locateEntity'
```
new_string:
```
import { enterIndoorWithTransition, exitIndoorWithTransition } from './realtime/cinematicTransition'
// T7 占位: locateEntity helper 在 T7 加, 先注释
// import { locateEntity as _locateEntityHelper } from './realtime/locateEntity'
```

Edit locateEntity 函数:
old_string:
```
async function locateEntity(key) {
  await _locateEntityHelper(key, {
    personnel: personnel.value,
    devices: allDevices.value,
    positions: positions.value,
    areas: areas.value,
    mode,
    selectedAreaId,
    currentFloorId,
    map: () => map.value,
    onRequestEnterIndoor,
    onRequestExitIndoor,
    toast,
  })
}
```
new_string:
```
async function locateEntity(key) {
  console.log('[locate] T7 实装', key)   // T7 替换为真实调用
  toast('一键定位: T7 实装中', 1500)
}
```

- [ ] **Step 6: scp + deploy**

```
scp d:/ETC_project/Netflex_claude_ni/frontend/src/stores/favorites.js root@100.73.245.109:/root/Netflex_claude/Netflex/frontend/src/stores/favorites.js && \
scp d:/ETC_project/Netflex_claude_ni/frontend/src/stores/tracking.js root@100.73.245.109:/root/Netflex_claude/Netflex/frontend/src/stores/tracking.js && \
scp d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/components/PersonnelListPanel.vue root@100.73.245.109:/root/Netflex_claude/Netflex/frontend/src/views/location-map/components/PersonnelListPanel.vue && \
scp d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/RealtimePositioning.vue root@100.73.245.109:/root/Netflex_claude/Netflex/frontend/src/views/location-map/RealtimePositioning.vue && \
ssh root@100.73.245.109 'cd /root/Netflex_claude/Netflex && make deploy' 2>&1 | tail -15
```

- [ ] **Step 7: 用户浏览器验证 (停下等用户)**

让用户:
1. 刷新 `/location-map/realtime`
2. 点行内 ★ 按钮 → 按钮变填充, 切到"跟踪" tab → 看到该行
3. 再点 ★ → 取消, "跟踪" tab 数量减 1
4. 切到"未绑定" tab → 4 mock 对讲机; 点其中一个 ★ → "跟踪" tab count 增加
5. 点 ⊕ 按钮 → toast "一键定位: T7 实装中" (T7 后真实 halo)
6. 点 → 详情按钮 → drawer 打开 (drawer 内容 S1 旧的, T8 才改)

> ⏸️ **暂停等用户**. 本任务无 commit.

---

## Task 7: locateEntity helper (室外 panTo+halo / 室内 enterIndoor+设楼层+halo) + halo CSS

**Files:**
- Create: `frontend/src/views/location-map/realtime/locateEntity.js`
- Modify: `frontend/src/views/location-map/realtime/markerRenderer.css`

- [ ] **Step 1: 写 locateEntity.js**

写到 `d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/realtime/locateEntity.js`:

```javascript
/**
 * locateEntity.js — 一键定位 helper.
 * RTP-PL S2 §9.
 *
 * Outdoor: panTo + halo 3s, 不强制改 zoom.
 * Indoor: 切到 area + floor (经 cinematic transition), indoor halo (markerRenderer.css 共用 class).
 *
 * @param {string} key — 'person:N' / 'device:N'
 * @param {Object} ctx — 父组件注入的运行时:
 *   personnel: Array, devices: Array, positions: Object, areas: Array,
 *   mode: Ref<'outdoor'|'indoor'>, selectedAreaId: Ref<number>, currentFloorId: Ref<number>,
 *   map: () => AMap.Map instance,
 *   onRequestEnterIndoor: (areaId) => Promise<void>,
 *   onRequestExitIndoor: () => Promise<void>,
 *   toast: (msg, ms?) => void,
 */

const HALO_DURATION_MS = 3000

function _parseKey(key) {
  const [kind, id] = String(key).split(':')
  return { kind, id: Number(id) }
}

function _expandDeviceIds(key, personnel, devices) {
  const { kind, id } = _parseKey(key)
  if (kind === 'device') return [id]
  if (kind === 'person') {
    const p = personnel.find(x => x.id === id)
    if (!p) return []
    return (p.active_bindings || [])
      .filter(b => devices.find(d => d.id === b.device_id && d.product_type === '对讲机'))
      .map(b => b.device_id)
  }
  return []
}

function _pickPosition(deviceIds, positions) {
  for (const id of deviceIds) {
    const pos = positions[id]
    if (pos && !pos.is_stale) return { deviceId: id, pos }
  }
  return null
}

function _triggerOutdoorHalo(deviceIds) {
  // 给 rt-marker DOM 加 locate-halo class, HALO_DURATION_MS 后移除
  const sel = deviceIds.map(id => `.rt-marker[data-device-id="${id}"]`).join(', ')
  if (!sel) return
  const els = document.querySelectorAll(sel)
  els.forEach(el => el.classList.add('rt-marker--locate-halo'))
  setTimeout(() => {
    els.forEach(el => el.classList.remove('rt-marker--locate-halo'))
  }, HALO_DURATION_MS)
}

export async function locateEntity(key, ctx) {
  const {
    personnel, devices, positions, areas,
    mode, selectedAreaId, currentFloorId,
    map: mapGetter,
    onRequestEnterIndoor, onRequestExitIndoor,
    toast,
  } = ctx

  const deviceIds = _expandDeviceIds(key, personnel, devices)
  if (deviceIds.length === 0) {
    toast?.('该目标暂无对讲机绑定', 2000)
    return
  }
  const picked = _pickPosition(deviceIds, positions)
  if (!picked) {
    toast?.('该目标暂无位置数据', 2000)
    return
  }
  const { pos } = picked

  if (pos.mode === 'outdoor' && pos.outdoor) {
    // 若当前是 indoor, 先 cinematic exit
    if (mode.value === 'indoor') {
      await onRequestExitIndoor()
    }
    const m = mapGetter()
    if (m && pos.outdoor.lng != null) {
      m.panTo([pos.outdoor.lng, pos.outdoor.lat])
    }
    // halo 等下一帧, 让 panTo 完成
    setTimeout(() => _triggerOutdoorHalo(deviceIds), 200)
    return
  }

  if (pos.mode === 'indoor' && pos.indoor) {
    selectedAreaId.value = pos.indoor.area_id
    currentFloorId.value = pos.indoor.floor_id
    if (mode.value !== 'indoor') {
      await onRequestEnterIndoor(pos.indoor.area_id)
    }
    // IndoorView 内 marker DOM 同样有 .rt-marker, halo class 同款
    setTimeout(() => _triggerOutdoorHalo(deviceIds), 400)
    return
  }

  toast?.('该目标位置数据异常', 2000)
}
```

- [ ] **Step 2: 改 markerRenderer.css 加 .rt-marker--locate-halo**

Read `d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/realtime/markerRenderer.css`.

Edit (在文件末尾追加):

old_string (任选最后一个 } 块):
```
.alarm-pulse-off .rt-marker__status-ring--alarm {
  animation: none !important;
}
```

new_string:
```
.alarm-pulse-off .rt-marker__status-ring--alarm {
  animation: none !important;
}

/* RTP-PL S2 T7: 一键定位 halo (3 秒脉冲) — 大于 L3 primary halo, 视觉更醒目 */
.rt-marker--locate-halo .rt-marker__icon {
  box-shadow:
    0 0 0 4px rgba(6, 182, 212, 0.40),
    0 0 16px rgba(6, 182, 212, 0.70);
  animation: rt-locate-halo 1.0s ease-in-out 3;   /* 3 次 × 1s = 3 秒 */
}
@keyframes rt-locate-halo {
  0%, 100% {
    box-shadow:
      0 0 0 4px rgba(6, 182, 212, 0.40),
      0 0 16px rgba(6, 182, 212, 0.70);
  }
  50% {
    box-shadow:
      0 0 0 16px rgba(6, 182, 212, 0),
      0 0 32px rgba(6, 182, 212, 0.95);
  }
}
```

- [ ] **Step 3: 改 markerRenderer.js 让 createMarkerEl 加 data-device-id attr (locateEntity 用 querySelector 用)**

Read `d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/realtime/markerRenderer.js`.

期望找到 createMarkerEl 函数, 在创建 rt-marker DOM 时 setAttribute data-device-id.

Edit (在 createMarkerEl 函数内, 创建 el 后):
找 `el.className = 'rt-marker'` 或类似, 之后追加:
```
el.setAttribute('data-device-id', device?.device_id ?? device?.id ?? '')
```

> 若 createMarkerEl 现状代码结构不同, 找合适位置 setAttribute. 关键是 root rt-marker DIV 上有 data-device-id="N".

- [ ] **Step 4: RealtimePositioning 取消 T6 注释的 import + 替换占位 locateEntity**

Edit:
old_string:
```
import { enterIndoorWithTransition, exitIndoorWithTransition } from './realtime/cinematicTransition'
// T7 占位: locateEntity helper 在 T7 加, 先注释
// import { locateEntity as _locateEntityHelper } from './realtime/locateEntity'
```
new_string:
```
import { enterIndoorWithTransition, exitIndoorWithTransition } from './realtime/cinematicTransition'
import { locateEntity as _locateEntityHelper } from './realtime/locateEntity'
```

Edit locateEntity 函数:
old_string:
```
async function locateEntity(key) {
  console.log('[locate] T7 实装', key)   // T7 替换为真实调用
  toast('一键定位: T7 实装中', 1500)
}
```
new_string:
```
async function locateEntity(key) {
  await _locateEntityHelper(key, {
    personnel: personnel.value,
    devices: allDevices.value,
    positions: positions.value,
    areas: areas.value,
    mode,
    selectedAreaId,
    currentFloorId,
    map: () => map.value,
    onRequestEnterIndoor,
    onRequestExitIndoor,
    toast,
  })
}
```

- [ ] **Step 5: scp + deploy**

```
scp d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/realtime/locateEntity.js root@100.73.245.109:/root/Netflex_claude/Netflex/frontend/src/views/location-map/realtime/locateEntity.js && \
scp d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/realtime/markerRenderer.css root@100.73.245.109:/root/Netflex_claude/Netflex/frontend/src/views/location-map/realtime/markerRenderer.css && \
scp d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/realtime/markerRenderer.js root@100.73.245.109:/root/Netflex_claude/Netflex/frontend/src/views/location-map/realtime/markerRenderer.js && \
scp d:/ETC_project/Netflex_claude_ni/frontend/src/views/location-map/RealtimePositioning.vue root@100.73.245.109:/root/Netflex_claude/Netflex/frontend/src/views/location-map/RealtimePositioning.vue && \
ssh root@100.73.245.109 'cd /root/Netflex_claude/Netflex && make deploy' 2>&1 | tail -10
```

- [ ] **Step 6: 用户验证**

1. 点 mock 对讲机 (室外) 行 ⊕ → map 平移到该位置, marker 3 秒 cyan halo 脉冲
2. 点 mock 对讲机 (室内) 行 ⊕ → 进入 cinematic enter indoor, 切到该楼层, indoor marker halo

> ⏸️ 等用户. 无 commit.

---

## Task 8: PersonnelDetailDrawer.vue 替换 DeviceDetailDrawer (新建)

**Files:**
- Create: `frontend/src/views/location-map/components/PersonnelDetailDrawer.vue`
- Modify: `frontend/src/views/location-map/RealtimePositioning.vue` (template 切到新 drawer + 适配 props)

> 这是 S2 最大的一个 task. 详情卡承载 PersonnelListPanel 行不显示的所有信息: 大头像/姓名/部门 path/绑定列表/主操作行 (跟踪/收藏/定位/历史)/详细字段折叠.

由于篇幅, 见 spec §5.5. 实施时:
- 接受 `key` (复合) 作 activeKey, 内部 parseKey 后渲染 person 卡或 device 卡 (independent 机)
- 主操作行 4 个 button: 跟踪 toggle / 收藏 toggle / 定位 / 历史轨迹 (跟 PersonnelListPanel 行内按钮等同)
- person 卡: header (avatar + name + 部门 path), 关键指标 grid (位置 / 工号 / 手机), 绑定列表 (每台一行含 talkie_id / device_code / 在线 / 绑定时间 + 单独跳设备中心 button), 详细字段折叠 (邮箱/性别/年龄/生日/备注)
- device 卡: device_code / talkie_id / 系统 / 位置 / 主操作

代码量约 300-400 行, 详细 step 见后续 implementation. 此 plan 留 placeholder.

具体 step (略, 实施时展开):
- [ ] Step 1-N: 写组件
- [ ] Step N+1: RealtimePositioning template 切换
- [ ] Step N+2: scp + deploy + 用户验证

---

## Task 9: TrackingChipBar 适配复合 key

**Files:**
- Modify: `frontend/src/views/location-map/components/TrackingChipBar.vue`

> chip 显示 '人 张三 (2 台)' / '机 TLK-001', 当前显示 device.name. 改成接受 trackedKeys + personnel + devices, 自己派生 chip 数据.

- [ ] **Step 1**: 改 props (devices → trackedKeys + personnel + devices), 加 chips computed
- [ ] **Step 2**: emit 改成 key
- [ ] **Step 3**: RealtimePositioning 适配 (trackedDevices 拆成 trackedKeys)
- [ ] **Step 4**: scp + deploy + 用户验证

---

## Task 10: DeviceMarkerTooltip 适配 (hover 显关联 person)

**Files:**
- Modify: `frontend/src/views/location-map/components/DeviceMarkerTooltip.vue`

> hover marker 时, 若该 device 属于某人员, tooltip 顶部显示人员姓名 + 头像 + 部门, 而非纯 device 信息.

- [ ] **Step 1**: 加 props personnelByDeviceId (computed map: device_id → person)
- [ ] **Step 2**: template 加 person section v-if
- [ ] **Step 3**: RealtimePositioning 传 props
- [ ] **Step 4**: scp + deploy + 用户验证

---

## Task 11: 收尾 + commit

- [ ] Step 1: 用户整体回归
- [ ] Step 2: 写 SERVER_CHANGELOG(3).md S2 条目
- [ ] Step 3: git add 全部 S2 文件 + commit

---

## Self-Review

### Spec 覆盖

| Spec 需求 (§7-9 + §5.5) | Task |
|---|---|
| §7 tracking 复合 key 重构 | T4 |
| §7 兼容 trackedIds/primaryId getter | T4 |
| §8 backend favorites 表 | T1 |
| §8 backend 3 endpoint + tests | T2 |
| §8 useFavoritesStore | T3 |
| §9 一键定位室外 panTo+halo | T7 |
| §9 一键定位室内 enterIndoor+楼层+halo | T7 |
| §5.5 PersonnelDetailDrawer | T8 |
| §7.3 TrackingChipBar 适配复合 key | T9 |
| §7.3 DeviceMarkerTooltip 关联 person | T10 |
| 行内 ★ 跟踪 toggle | T5 |
| Tab 启用真实数据 | T5 |

### Placeholder 扫描

T8 PersonnelDetailDrawer 写了 placeholder (详见后续). T9/T10 也是粗粒度. 实施时各 task 用 sub-step 细化, 配合 implementer subagent 跟用户回路.

### 类型一致性

- 复合 key 在 tracking/favorites/locateEntity/parseKey 全部一致 (`<type>:<id>`)
- store API 名签名: track(key) / untrack(key) / toggle(key) / setPrimary(key) / isTracked(key) / isPrimary(key) — 全部 string
- 兼容 getter: trackedIds (Set<number>) / primaryId (number|null) — 给未改造下游

---

## 范围与时间估计

- **Tasks**: 11
- **预估**: 1.5-2 工作日 (~10-14h), 含 backend migration + tests + drawer 重构 + 一键定位调试
- **风险**:
  - tracking 兼容 getter 在某些下游 (marker/trail) 行为不一致, T6/T7 部署后用户验证发现的话单独修
  - 一键定位室内楼层切换跟 cinematic transition 时序, T7 步骤 6 需要测各种 (outdoor→outdoor / outdoor→indoor / indoor→outdoor / indoor 同楼层 / indoor 跨楼层)
  - PersonnelDetailDrawer 是大改, T8 拆 sub-step 时可能需要多轮跟用户对齐 UI 细节
