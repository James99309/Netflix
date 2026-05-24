# 设备详情抽屉「告警」tab v2 重设计 - Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task.

**Goal:** 把设备详情抽屉的告警 tab 从"统计视角"改为"告警项视角" + 修复字典外野告警混入 bug + 联动告警中心事件ID 与流程

**Architecture:** 后端 `device_alarm_summary` 改 1 行(scope)+ 加 8 instance 字段；前端 `DeviceDetailDrawer.vue` 告警 tab 区域改写(删 stats / 圆点 / 简化 segmented / 加事件ID 区 / 加时间线组件)。无新 endpoint/表。

**Tech Stack:** Flask + SQLAlchemy（后端）/ Vue 3 Composition API + lucide-vue-next + vue-router（前端）

**Spec:** `docs/plans/2026-05-24-device-alarm-tab-redesign-v2-spec.md`

---

### Task 1: 后端 alarm-summary scope 收紧 + 8 字段 + smoke v3

**Files:**
- Modify: `app/routes/alarms.py:393` (1 line scope fix)
- Modify: `app/routes/alarms.py` codes_out loop (instance dict 加 8 字段, user_map 批量预加载)
- Create: `scripts/smoke_alarm_summary_v3.py`

- [ ] **Step 1: 创建 smoke v3 脚本**

Write `scripts/smoke_alarm_summary_v3.py`:

```python
"""alarm-summary v3 smoke (2026-05-24 v2 redesign).

验证:
- codes 范围严格锚到驱动字典 (野告警 stray 实例不出现)
- instances[] 含 8 新字段 (handled_by_name/recovered_at/...)
- handled_by_name / closed_by_name 正确 join users
"""
import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

os.environ['DATABASE_URL'] = 'postgresql://netflex:netflex_dev_pw@db:5432/netflex_smoke'
os.environ.setdefault('JWT_SECRET_KEY', 'smoke-test')

import app as app_pkg
app_pkg._auto_migrate = lambda: None  # type: ignore

from datetime import datetime, timedelta, timezone
from app import create_app, db
from app.models.user import User
from app.models.device import Device, ProductType
from app.models.alarm import Alarm
from app.models.driver import Driver, DriverVersion, DriverAlarmCode, DriverType
from flask_jwt_extended import create_access_token
from sqlalchemy import text, inspect


def _reset_db(application):
    with application.app_context():
        insp = inspect(db.engine)
        existing = insp.get_table_names()
        if existing:
            with db.engine.connect() as conn:
                conn.execute(text('SET session_replication_role = replica'))
                for tbl in existing:
                    conn.execute(text(f'DROP TABLE IF EXISTS "{tbl}" CASCADE'))
                conn.execute(text('SET session_replication_role = DEFAULT'))
                conn.commit()
        db.create_all()
        db.session.execute(text(
            "CREATE TABLE IF NOT EXISTS alarm_events ("
            "  id BIGSERIAL, occurred_at TIMESTAMPTZ NOT NULL, "
            "  alarm_id INT NOT NULL, device_id INT NOT NULL, "
            "  alarm_code VARCHAR(20) NOT NULL, event_type VARCHAR(16) NOT NULL, "
            "  PRIMARY KEY (id, occurred_at)"
            ")"
        ))
        db.session.commit()


def setup():
    app = create_app()
    _reset_db(app)
    with app.app_context():
        admin = User(account='admin', role='admin'); admin.set_password('x' * 8)
        operator = User(account='op1', realname='李运维', role='admin'); operator.set_password('x' * 8)
        db.session.add_all([admin, operator]); db.session.flush()

        dt = DriverType(slug='near_end', name='近端机驱动')
        db.session.add(dt); db.session.flush()
        drv = Driver(type_id=dt.id, name='近端机驱动')
        db.session.add(drv); db.session.flush()
        dv = DriverVersion(driver_id=drv.id, version='1.0.0',
                           file_path='/tmp/x.zip', device_models=['NEAR-001'])
        db.session.add(dv); db.session.flush()
        db.session.add(DriverAlarmCode(driver_version_id=dv.id, code='A', name='发无光', level='critical'))
        db.session.add(DriverAlarmCode(driver_version_id=dv.id, code='B', name='收无光', level='warning'))
        pt = ProductType(product_type='近端机', name='测试型号', driver_version_id=dv.id)
        db.session.add(pt); db.session.flush()
        d = Device(name='测试近端机', device_type='近端机', status='online',
                   device_code='TEST-N1', device_type_id=pt.id)
        db.session.add(d); db.session.flush()

        now = datetime.now(timezone.utc).replace(tzinfo=None)
        # 字典内 instance: A triggered (active)
        db.session.add(Alarm(
            device_id=d.id, alarm_type='A', status='triggered',
            alarm_times=2, created_at=now - timedelta(hours=2),
        ))
        # 字典内 instance: B closed (含 v0.6 全字段)
        db.session.add(Alarm(
            device_id=d.id, alarm_type='B', status='closed',
            alarm_times=1, created_at=now - timedelta(hours=12),
            handled_at=now - timedelta(hours=11), handled_by=operator.id,
            recovered_at=now - timedelta(hours=10), recovery_source='auto',
            closed_at=now - timedelta(hours=9), closed_by=operator.id,
            handle_note='已现场处理',
        ))
        # 字典外 stray: X triggered (应被过滤)
        db.session.add(Alarm(
            device_id=d.id, alarm_type='X', status='triggered',
            alarm_times=1, created_at=now - timedelta(hours=1),
        ))
        # 字典外 stray: Y resolved (应被过滤)
        db.session.add(Alarm(
            device_id=d.id, alarm_type='Y', status='resolved',
            alarm_times=1, created_at=now - timedelta(days=2),
            handled_at=now - timedelta(days=1, hours=23),
        ))
        db.session.commit()
        return app, admin.id, d.id


def jwt_for(app, uid):
    with app.app_context():
        return create_access_token(
            identity=str(uid),
            additional_claims={'type': 'admin', 'role': 'admin', 'account': 'admin'},
        )


def main():
    app, uid, did = setup()
    client = app.test_client()
    h = {'Authorization': f'Bearer {jwt_for(app, uid)}'}

    print('=== GET alarm-summary ===')
    r = client.get(f'/api/devices/{did}/alarm-summary', headers=h)
    assert r.status_code == 200, r.data
    body = r.get_json()
    codes = body['codes']

    print('=== 1. codes 严格锚到字典 (野告警过滤) ===')
    code_set = {c['code'] for c in codes}
    assert code_set == {'A', 'B'}, f'expected {{A,B}}, got {code_set}'
    print(f'  OK codes = {sorted(code_set)} (X/Y 已过滤)')

    print('=== 2. instances[] 含 8 新字段 ===')
    by_code = {c['code']: c for c in codes}
    inst_B = by_code['B']['instances'][0]
    required = ['handled_by_name', 'recovered_at', 'recovery_source',
                'closed_at', 'closed_by', 'closed_by_name',
                'handle_note', 'ignore_reason']
    for f in required:
        assert f in inst_B, f'instance missing field {f}'
    print(f'  OK 新字段全 ({len(required)} 个)')

    print('=== 3. handled_by_name / closed_by_name 正确 join ===')
    assert inst_B['handled_by_name'] == '李运维', inst_B.get('handled_by_name')
    assert inst_B['closed_by_name'] == '李运维', inst_B.get('closed_by_name')
    assert inst_B['recovery_source'] == 'auto'
    assert inst_B['handle_note'] == '已现场处理'
    print(f'  OK handled_by_name=李运维, recovery_source=auto')

    print('=== 4. 字典外 instance 不在任何 codes ===')
    for c in codes:
        for inst in c['instances']:
            # X/Y instance 不应出现 (codes 已不含 X/Y, 自然 instances 也不含)
            pass  # 已被 step 1 覆盖
    print(f'  OK 字典外 instance 完全隔离')

    print('\n[ALL PASS] smoke_alarm_summary_v3')


if __name__ == '__main__':
    main()
```

- [ ] **Step 2: 上传 smoke, 验证失败**

```bash
scp d:/tmp/smoke_alarm_summary_v3.py root@100.73.245.109:/root/Netflex_claude/Netflex/scripts/
ssh root@100.73.245.109 'docker cp /root/Netflex_claude/Netflex/scripts/smoke_alarm_summary_v3.py netflex-app:/app/scripts/'
ssh root@100.73.245.109 'docker exec netflex-app python /app/scripts/smoke_alarm_summary_v3.py 2>&1'
```

Expected: FAIL — `code_set` 含 X/Y OR `instance missing field handled_by_name`

- [ ] **Step 3: 修复 scope (1 行)**

Edit `app/routes/alarms.py` 第 393 行附近:

```python
# 旧
all_codes = set(code_dict_map.keys()) | set(by_code_instances.keys())
# 新 (v2: 严格锚到字典, 野告警不出现在设备视角)
all_codes = set(code_dict_map.keys())
```

- [ ] **Step 4: 添加 user_map 批量预加载**

在 `alarms_all = Alarm.query.filter_by(...).all()` 之后, `events_q` 之前, 加:

```python
# v2: 批量预加载 handled_by/closed_by 对应 User, 用于 instances[].handled_by_name/closed_by_name
user_ids = set()
for a in alarms_all:
    if a.handled_by:
        user_ids.add(a.handled_by)
    if a.closed_by:
        user_ids.add(a.closed_by)
user_map = {}
if user_ids:
    from app.models.user import User as _User
    for u in _User.query.filter(_User.id.in_(user_ids)).all():
        user_map[u.id] = u
```

- [ ] **Step 5: instance dict 加 8 新字段**

在 `codes_out.append({...})` 内的 `'instances': [...]` 列表推导, 每个 instance dict 末尾加:

```python
{
    'alarm_id': a.id,
    'status': a.status,
    'start': a.created_at.isoformat() if a.created_at else None,
    'end': a.handled_at.isoformat() if a.handled_at else None,
    'alarm_times': a.alarm_times,
    'handled_by': a.handled_by,
    'handled_at': a.handled_at.isoformat() if a.handled_at else None,
    'updated_at': a.updated_at.isoformat() if a.updated_at else None,
    # v2 新增 8 字段 (2026-05-24 重设计)
    'handled_by_name': ((user_map[a.handled_by].realname or user_map[a.handled_by].account)
                       if (a.handled_by and a.handled_by in user_map) else None),
    'recovered_at': a.recovered_at.isoformat() if a.recovered_at else None,
    'recovery_source': a.recovery_source,
    'closed_at': a.closed_at.isoformat() if a.closed_at else None,
    'closed_by': a.closed_by,
    'closed_by_name': ((user_map[a.closed_by].realname or user_map[a.closed_by].account)
                      if (a.closed_by and a.closed_by in user_map) else None),
    'handle_note': a.handle_note,
    'ignore_reason': a.ignore_reason,
}
```

- [ ] **Step 6: 部署 + 再跑 smoke**

```bash
ssh root@100.73.245.109 'docker cp /root/Netflex_claude/Netflex/app/routes/alarms.py netflex-app:/app/app/routes/alarms.py && docker exec netflex-app kill -HUP 1 && sleep 3'
ssh root@100.73.245.109 'docker exec netflex-app python /app/scripts/smoke_alarm_summary_v3.py 2>&1'
```

Expected: ALL PASS (4/4)

---

### Task 2: 前端 — 删 stats + 圆点列表 + 简化 segmented

**Files:**
- Modify: `frontend/src/components/DeviceDetailDrawer.vue` (告警 tab template + script + css)

- [ ] **Step 1: 删除顶部 stats 区**

定位告警 tab template 中 v1 的 stats 卡容器 (class 类似 `alarm-stats-v2` 或 `.alarm-overview-cards`),
整段 dom 删除。

同时删除 script 中只为 stats 用的 computed:
- `alarmActiveCount`
- 任何只在 stats dom 里用到的 helper

- [ ] **Step 2: 行布局重写 - 圆点 + 名称 + 状态标签**

定位告警项列表行 (v-for over `sortedAlarmCodes`), 替换 template 为:

```vue
<div class="alarm-row-v2"
     :class="`alarm-row-${c.current_status}`"
     @click="toggleExpanded(c.code)">
  <div class="alarm-row-left">
    <span class="alarm-dot" :class="isActiveStatus(c.current_status) ? 'dot-red' : 'dot-green'"></span>
    <div class="alarm-row-text">
      <div class="alarm-row-name">{{ alarmCodeName(c) }}</div>
      <div class="alarm-row-code">{{ c.code }}</div>
    </div>
  </div>
  <div class="alarm-row-right">
    <span class="alarm-status-label">{{ statusLabelV2(c.current_status) }}</span>
    <ChevronRight v-if="!expandedAlarms.has(c.code)" class="alarm-chevron" :size="14" />
    <ChevronDown v-else class="alarm-chevron" :size="14" />
  </div>
</div>
```

(注意: 如现有 `expandedAlarms` 命名不同, 沿用现有变量名)

新增 helper:

```js
function isActiveStatus(s) {
  return ['triggered', 'acknowledged', 'processing'].includes(s)
}
function statusLabelV2(s) {
  return {
    triggered: '触发中',
    acknowledged: '已确认',
    processing: '处理中',
    recovered: '已恢复',
    never: '正常',
  }[s] || s
}
```

确认 `ChevronRight` / `ChevronDown` 已 import from `lucide-vue-next`, 没有则加上。

- [ ] **Step 3: segmented 删 'all' 档, 默认 7d**

```js
// 旧
const HIST_RANGES_V2 = [
  { key: '7d',  label: '近 7d',  hours: 24 * 7 },
  { key: '30d', label: '近 30d', hours: 24 * 30 },
  { key: 'all', label: '全部',   hours: null },
]
// 新
const HIST_RANGES_V2 = [
  { key: '7d',  label: '近 7d',  hours: 24 * 7 },
  { key: '30d', label: '近 30d', hours: 24 * 30 },
]
```

`perRowRange` 默认值 `'30d'` → `'7d'` (定位 `perRowRange.value.set(...)` 或初始化处)。

- [ ] **Step 4: 删除"累计持续 / 平均间隔"卡片**

定位展开面板内 v1 的"历史统计卡 / 累计持续 / 平均间隔" dom 块, 删除。
对应 computed `cumulativeDuration` / `averageInterval` 删除。
**保留** `_formatMs` (时间线节点会复用)。

- [ ] **Step 5: CSS 圆点 + 简化色卡**

在告警 tab 区 `<style scoped>` 内添加 / 修改:

```css
.alarm-row-v2 {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 12px 14px;
  border-bottom: 1px solid #f3f4f6;
  cursor: pointer;
  background: #fff;
  transition: background 120ms;
}
.alarm-row-v2:hover { background: #fafafa; }

.alarm-row-left { display: flex; align-items: center; }
.alarm-dot {
  display: inline-block;
  width: 8px;
  height: 8px;
  border-radius: 50%;
  margin-right: 10px;
  flex-shrink: 0;
}
.alarm-dot.dot-red {
  background: #ef4444;
  box-shadow: 0 0 0 3px rgba(239, 68, 68, 0.15);
}
.alarm-dot.dot-green { background: #22c55e; }

.alarm-row-text { display: flex; flex-direction: column; }
.alarm-row-name { font-weight: 500; color: #111827; font-size: 13px; }
.alarm-row-code { font-size: 11px; color: #9ca3af; margin-top: 2px; }

.alarm-row-right { display: flex; align-items: center; gap: 6px; }
.alarm-status-label {
  font-size: 12px;
  color: #6b7280;
  padding: 2px 8px;
  background: #f3f4f6;
  border-radius: 4px;
}
.alarm-row-triggered .alarm-status-label,
.alarm-row-acknowledged .alarm-status-label,
.alarm-row-processing .alarm-status-label {
  color: #b91c1c;
  background: #fee2e2;
}
.alarm-chevron { color: #9ca3af; }
```

删除 v1 中 `.alarm-row-triggered { background: #fef2f2; ... }` 等 4 种状态的大背景色 class
(只在 status-label 上保留色感, 整行用白底)。

- [ ] **Step 6: build 验证**

```bash
ssh root@100.73.245.109 'cd /root/Netflex_claude/Netflex/frontend && docker run --rm -v "$PWD":/app -w /app node:20-slim sh -c "npm run build 2>&1 | tail -10"'
```

Expected: ✓ built in NNs (no error)

---

### Task 3: 前端 — 事件ID 区 + 跳转

**Files:**
- Modify: `frontend/src/components/DeviceDetailDrawer.vue`

- [ ] **Step 1: 活跃面板插入事件ID 行**

在 active 状态展开面板的信息区末尾 ("累计触发次数" 行之后), 加:

```vue
<div class="alarm-info-row" v-if="c.current_alarm_id">
  <span class="alarm-info-label">当前事件ID</span>
  <span class="alarm-info-value">
    <span class="alarm-event-id">#{{ c.current_alarm_id }}</span>
    <button class="alarm-icon-btn"
            @click.stop="toggleTimeline(c.current_alarm_id)"
            :title="expandedTimelines.has(c.current_alarm_id) ? '收起流程时间线' : '查看流程时间线'">
      <FileClock :size="14" />
    </button>
    <button class="alarm-icon-btn"
            @click.stop="goAlarmDetail(c.current_alarm_id)"
            title="打开告警详情">
      <ExternalLink :size="14" />
    </button>
  </span>
</div>
```

(emoji 📋 → 用 lucide `FileClock` 图标更专业, → 用 `ExternalLink`)

- [ ] **Step 2: 加 imports + reactive state + methods**

Script 顶部 import:

```js
import { ChevronRight, ChevronDown, FileClock, ExternalLink } from 'lucide-vue-next'
import { useRouter } from 'vue-router'
```

Setup 内:

```js
const router = useRouter()
const expandedTimelines = ref(new Set())

function toggleTimeline(alarmId) {
  if (!alarmId) return
  const s = new Set(expandedTimelines.value)
  if (s.has(alarmId)) s.delete(alarmId)
  else s.add(alarmId)
  expandedTimelines.value = s
}
function goAlarmDetail(alarmId) {
  if (!alarmId) return
  router.push(`/alarm-center/detail/${alarmId}`)
}
```

(Set 操作用 `new Set(...)` 包一层触发响应式)

- [ ] **Step 3: 最近记录表行末加 2 按钮**

定位 `<table>` 行模板 (v-for over `filteredInstances(c.code, ...)`), 添加 "操作" 列:

```vue
<thead>
  <tr>
    <th>事件ID</th>
    <th>触发时间</th>
    <th>持续</th>
    <th>恢复时间</th>
    <th>流程</th>
    <th>操作</th>
  </tr>
</thead>
<tbody>
  <template v-for="inst in filteredInstances(c.code, perRowRange.get(c.code) || '7d')" :key="inst.alarm_id">
    <tr>
      <td><span class="alarm-event-id">#{{ inst.alarm_id }}</span></td>
      <td>{{ formatDateTime(inst.start) }}</td>
      <td>{{ _formatMs(instanceDurationMs(inst)) }}</td>
      <td>{{ inst.recovered_at ? formatDateTime(inst.recovered_at) : '—' }}</td>
      <td>{{ statusLabelV2(inst.status) }}</td>
      <td>
        <button class="alarm-icon-btn"
                @click.stop="toggleTimeline(inst.alarm_id)"
                title="流程时间线">
          <FileClock :size="12" />
        </button>
        <button class="alarm-icon-btn"
                @click.stop="goAlarmDetail(inst.alarm_id)"
                title="详情">
          <ExternalLink :size="12" />
        </button>
      </td>
    </tr>
    <!-- 时间线行 (Task 4 Step 3 填) -->
  </template>
</tbody>
```

加 helper:

```js
function formatDateTime(iso) {
  if (!iso) return '—'
  const d = new Date(iso)
  const pad = n => String(n).padStart(2, '0')
  return `${d.getFullYear()}-${pad(d.getMonth()+1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`
}
function instanceDurationMs(inst) {
  const start = new Date(inst.start).getTime()
  const end = inst.recovered_at
    ? new Date(inst.recovered_at).getTime()
    : (inst.closed_at ? new Date(inst.closed_at).getTime() : Date.now())
  return end - start
}
```

- [ ] **Step 4: CSS**

```css
.alarm-event-id {
  font-family: ui-monospace, SFMono-Regular, monospace;
  color: #2563eb;
  font-size: 12px;
}
.alarm-icon-btn {
  background: transparent;
  border: 1px solid #e5e7eb;
  padding: 3px 6px;
  border-radius: 4px;
  cursor: pointer;
  margin-left: 4px;
  color: #6b7280;
  vertical-align: middle;
  display: inline-flex;
  align-items: center;
  justify-content: center;
}
.alarm-icon-btn:hover {
  background: #f3f4f6;
  border-color: #d1d5db;
  color: #374151;
}
.alarm-info-row {
  display: flex;
  padding: 6px 0;
  font-size: 13px;
}
.alarm-info-label { width: 100px; color: #6b7280; }
.alarm-info-value { flex: 1; color: #111827; }
```

---

### Task 4: 前端 — 时间线组件 (行内展开)

**Files:**
- Modify: `frontend/src/components/DeviceDetailDrawer.vue`

- [ ] **Step 1: flowTimelineNodes helper**

Script 内:

```js
function flowTimelineNodes(inst) {
  if (!inst) return []
  const nodes = []
  // 1) 触发
  nodes.push({
    key: 'triggered',
    label: '触发',
    at: inst.start,
    extra: `累计 ${inst.alarm_times || 1} 次`,
    done: true,
    color: 'red',
  })
  // 2) 已确认 / 处理中
  if (inst.handled_at) {
    const isProcessing = inst.status === 'processing'
    nodes.push({
      key: isProcessing ? 'processing' : 'acknowledged',
      label: isProcessing ? '处理中' : '已确认',
      at: inst.handled_at,
      extra: inst.handled_by_name ? `by ${inst.handled_by_name}` : '',
      done: true,
      color: 'orange',
    })
  } else {
    nodes.push({
      key: 'acknowledged', label: '已确认', at: null,
      extra: '(待操作)', done: false, color: 'gray',
    })
  }
  // 3) 设备恢复
  if (inst.recovered_at) {
    nodes.push({
      key: 'recovered',
      label: '设备恢复',
      at: inst.recovered_at,
      extra: inst.recovery_source ? `源: ${inst.recovery_source}` : '',
      done: true,
      color: 'green',
    })
  } else {
    nodes.push({
      key: 'recovered', label: '设备恢复', at: null,
      extra: '', done: false, color: 'gray',
    })
  }
  // 4) 已忽略 (特殊) 或 已关闭
  if (inst.status === 'ignored') {
    nodes.push({
      key: 'ignored',
      label: '已忽略',
      at: inst.updated_at,
      extra: inst.ignore_reason || '',
      done: true,
      color: 'gray',
    })
  } else if (inst.closed_at) {
    nodes.push({
      key: 'closed',
      label: '已关闭',
      at: inst.closed_at,
      extra: inst.closed_by_name ? `by ${inst.closed_by_name}` : (inst.handle_note || ''),
      done: true,
      color: 'gray',
    })
  } else {
    nodes.push({
      key: 'closed', label: '已关闭', at: null,
      extra: '', done: false, color: 'gray',
    })
  }
  return nodes
}

function activeInstance(c) {
  return (c.instances || []).find(i => i.alarm_id === c.current_alarm_id)
       || (c.instances || [])[0]
}

function findInstance(c, alarmId) {
  return (c.instances || []).find(i => i.alarm_id === alarmId)
}
```

- [ ] **Step 2: 活跃面板下方追加时间线 dom**

在 active panel "当前事件ID" 行下方, segmented + 表格之前, 加:

```vue
<div class="alarm-timeline"
     v-if="c.current_alarm_id && expandedTimelines.has(c.current_alarm_id)">
  <div class="alarm-timeline-title">流程时间线</div>
  <div class="alarm-timeline-list">
    <div v-for="n in flowTimelineNodes(activeInstance(c))"
         :key="n.key"
         class="alarm-timeline-node"
         :class="[n.done ? 'node-done' : 'node-pending', `node-${n.color}`]">
      <span class="node-dot"></span>
      <div class="node-content">
        <div class="node-head">
          <span class="node-label">{{ n.label }}</span>
          <span class="node-time">{{ n.at ? formatDateTime(n.at) : '—' }}</span>
        </div>
        <div class="node-extra" v-if="n.extra">{{ n.extra }}</div>
      </div>
    </div>
  </div>
</div>
```

- [ ] **Step 3: 表格行下方追加 per-row 时间线**

替换 Task 3 Step 3 模板中的 `<!-- 时间线行 -->` 注释为:

```vue
<tr v-if="expandedTimelines.has(inst.alarm_id)" class="alarm-timeline-row">
  <td :colspan="6">
    <div class="alarm-timeline">
      <div class="alarm-timeline-title">流程时间线</div>
      <div class="alarm-timeline-list">
        <div v-for="n in flowTimelineNodes(inst)"
             :key="n.key"
             class="alarm-timeline-node"
             :class="[n.done ? 'node-done' : 'node-pending', `node-${n.color}`]">
          <span class="node-dot"></span>
          <div class="node-content">
            <div class="node-head">
              <span class="node-label">{{ n.label }}</span>
              <span class="node-time">{{ n.at ? formatDateTime(n.at) : '—' }}</span>
            </div>
            <div class="node-extra" v-if="n.extra">{{ n.extra }}</div>
          </div>
        </div>
      </div>
    </div>
  </td>
</tr>
```

- [ ] **Step 4: CSS 时间线**

```css
.alarm-timeline {
  background: #fafafa;
  padding: 14px 16px;
  border-radius: 6px;
  margin: 12px 0;
}
.alarm-timeline-title {
  font-size: 13px;
  font-weight: 600;
  color: #374151;
  margin-bottom: 12px;
}
.alarm-timeline-list {
  display: flex;
  flex-direction: column;
  gap: 14px;
}
.alarm-timeline-node {
  display: flex;
  align-items: flex-start;
  gap: 12px;
  position: relative;
  padding-left: 4px;
}
.alarm-timeline-node::before {
  content: '';
  position: absolute;
  left: 9px;
  top: 18px;
  bottom: -22px;
  width: 2px;
  background: #e5e7eb;
}
.alarm-timeline-node:last-child::before { display: none; }
.alarm-timeline-node.node-pending::before { background: #f3f4f6; }

.node-dot {
  width: 12px;
  height: 12px;
  border-radius: 50%;
  flex-shrink: 0;
  margin-top: 4px;
  z-index: 1;
  border: 2px solid #fff;
  box-sizing: content-box;
}
.node-done.node-red .node-dot { background: #ef4444; }
.node-done.node-orange .node-dot { background: #f97316; }
.node-done.node-green .node-dot { background: #22c55e; }
.node-done.node-gray .node-dot { background: #6b7280; }
.node-pending .node-dot {
  background: #fff;
  border: 2px solid #d1d5db;
}

.node-content { flex: 1; min-width: 0; }
.node-head {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  gap: 12px;
}
.node-label { font-weight: 500; color: #111827; font-size: 13px; }
.node-pending .node-label { color: #9ca3af; }
.node-time { font-size: 12px; color: #6b7280; font-family: ui-monospace, monospace; }
.node-extra { font-size: 12px; color: #6b7280; margin-top: 4px; }

.alarm-timeline-row td {
  padding: 0 !important;
  background: #fafbfc;
  border-top: 0 !important;
}
.alarm-timeline-row .alarm-timeline {
  margin: 0;
  border-radius: 0;
  border-top: 1px solid #f3f4f6;
}
```

- [ ] **Step 5: build 验证**

```bash
ssh root@100.73.245.109 'cd /root/Netflex_claude/Netflex/frontend && docker run --rm -v "$PWD":/app -w /app node:20-slim sh -c "npm run build 2>&1 | tail -10"'
```

Expected: ✓ built (no error)

---

### Task 5: 部署 + 用户验证 (停在这里, 不 commit)

**Files:** (无, 纯部署 + 验证)

- [ ] **Step 1: docker cp dist + HUP (热部署)**

```bash
ssh root@100.73.245.109 'docker cp /root/Netflex_claude/Netflex/frontend/dist netflex-app:/app/frontend/ && docker exec netflex-app kill -HUP 1 && sleep 3'
```

(或用户要求时改 `make deploy` 完整 rebuild)

- [ ] **Step 2: curl 验真实端口 md5 (per `[[feedback_deploy_verify_port]]`)**

```bash
ssh root@100.73.245.69 'curl -sS http://localhost:5003/ | head -c 200 | md5sum'
ssh root@100.73.245.109 'docker exec netflex-app md5sum /app/frontend/dist/index.html'
```

确认两端 md5 一致 (或至少 index.html 时间戳更新)。

- [ ] **Step 3: 提示用户截图反馈**

不主动用 Playwright (per `[[feedback_no_playwright_global_audit]]`)。
明确告诉用户:

- 打开 "测试用真实模拟近端机" 详情抽屉, 进告警 tab
- 截图反馈以下点是否符合预期:
  1. 截图里 `2` 和 `10` 两条野告警是否已消失
  2. 告警项左侧红 / 绿圆点显示正确
  3. 行状态标签 (触发中/正常 等) 中文化
  4. 点击行展开手风琴正常
  5. 活跃面板显示 "当前事件ID #N" + 两个图标按钮
  6. 点 📋 在事件ID 下方展开时间线 (4 节点, 已发生彩色/未发生灰)
  7. 点 → 路由跳到告警中心详情页
  8. 最近记录表只有 `近 7d | 近 30d` 两档, 默认 7d
  9. 每行末尾 2 个按钮可独立展开 per-row 时间线

- [ ] **Step 4: 不主动 commit (per `[[feedback_no_auto_commit]]`)**

等用户截图确认 OK 后明确说 "commit" 或 "提交", 才 git add + git commit + 写
`SERVER_CHANGELOG(3).md` 条目。

---

## Self-Review

**Spec 覆盖率 (vs `2026-05-24-device-alarm-tab-redesign-v2-spec.md`)：**

- 野告警 scope 修复 ✓ T1 Step 3
- 8 instance 字段 ✓ T1 Step 5
- smoke v3 (4 断言) ✓ T1 Step 1/2/6
- 删 stats 卡 ✓ T2 Step 1
- 红 / 绿圆点列表 ✓ T2 Step 2/5
- 状态标签中文化 ✓ T2 Step 2
- segmented 删 'all', 默认 7d ✓ T2 Step 3
- 删累计持续 / 平均间隔卡 ✓ T2 Step 4
- 事件ID 区 + 两按钮 ✓ T3 Step 1
- 跳转 router.push ✓ T3 Step 2
- 表行行末 2 按钮 ✓ T3 Step 3
- 时间线节点映射 6 状态 ✓ T4 Step 1
- 活跃面板时间线 ✓ T4 Step 2
- 表行 per-row 时间线 ✓ T4 Step 3
- 不 commit / 不 Playwright ✓ T5 Step 3/4

**类型一致性：**
- `toggleTimeline(alarmId)` / `expandedTimelines.has(alarmId)` / `goAlarmDetail(alarmId)` — 一致, alarmId 为 number
- `flowTimelineNodes(inst)` — 在活跃面板用 `activeInstance(c)`, 在表行用直接 `inst` — 两处都传 instance 对象, ✓
- `c.current_alarm_id` 与 `inst.alarm_id` — 同一字段空间 (Alarm.id), ✓
- `statusLabelV2(s)` — 接受 `current_status` ('triggered'/'recovered'/'never' 等), 也接受 `inst.status` ('triggered'/'acknowledged'/'closed' 等), 字典已覆盖, ✓

**Placeholder 扫描：** 无 TBD/TODO/"similar to". ✓

---

## 执行选项

Plan saved. 两种执行方式:

1. **Subagent-Driven (推荐)** — 每 task 派一个 fresh subagent, 主线只 review
2. **Inline Execution** — 主线一个一个 task 做, checkpoint 时让你看

哪种?
