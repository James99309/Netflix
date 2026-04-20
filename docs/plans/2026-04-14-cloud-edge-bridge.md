# 云端 ↔ 边缘网关 桥接补齐计划

**日期：** 2026-04-14
**依赖：**
- `docs/plans/2026-04-13-gateway-rebuild.md`（边缘网关重建计划，§0.2 / §3.5 / §7.1 留下未解项）
- `docs/migration/old-gateway-modules.md`（老网关保留/迁移判断）

**背景：** 云端 NetFlex 主干已开发完毕，与"边缘去掉 8 项后"的职责划分逻辑一致。但边缘网关调云端所需的**服务账号 JWT**、**按 code 更新设备**等关键路径尚未铺通。本计划把这 4 条阻塞项补齐后，边缘网关即可立项开发。

**范围：** 仅云端侧改造，不涉及边缘网关代码。

**工期估算：** 3~4 天

---

## 0. 现状快照（2026-04-14 审计）

### 已就绪
- `POST/PUT /api/devices`（`app/routes/devices.py:38-98`）
- `POST /api/alarms/batch`（`app/routes/alarms.py:207-286`，需调 role 白名单）
- `POST /api/recordings` multipart（`app/routes/recordings.py:113-172`）
- 告警 CRUD/统计、组织/项目管理、录音列表：全部完备

### 废弃 8 项验证（云端侧干净，无需处理）
- 无 Redis / 无 RSA / 无 MD5 签名 / 无 PDT / 无 ActiveMQ ✅
- `app/utils/auth.py` 用 bcrypt，旧签名机制未被移植进来 ✅

---

## 1. 阻塞清单

| ID | 描述 | 优先级 | 工期 | 依赖文件 |
|---|---|---|---|---|
| **BR-01** | 无 `edge_gateway` 服务账号与 JWT 签发机制 | 🔴 P0 | 2 天 | `app/models/user.py`、`app/utils/auth.py`、`app/routes/auth.py` |
| **BR-02** | 缺 `PATCH /api/devices/by-code/{code}` 按设备码更新端点 | 🔴 P0 | 1 天 | `app/routes/devices.py` |
| **BR-03** | `/api/alarms/batch` 的 `role_required` 未纳入 `edge_gateway` | 🟡 P1 | 10 分钟 | `app/routes/alarms.py:208` |
| **BR-04** | 未产出"边缘上行字段合约"文档 | 🟡 P1 | 半天 | 新建 `docs/migration/edge-uplink-contract.md` |

---

## 2. BR-01：服务账号 + JWT 签发（核心）

### 2.1 数据模型

新增 `service_accounts` 表（独立于 `users`，不复用以区分"人"与"机器"）：

```python
# app/models/service_account.py（新文件）
class ServiceAccount(db.Model):
    __tablename__ = 'service_accounts'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(64), unique=True, nullable=False)   # e.g. "edge-site-001"
    role = db.Column(db.String(32), nullable=False)                # 'edge_gateway'
    api_key_hash = db.Column(db.String(255), nullable=False)       # bcrypt(api_key)
    api_key_prefix = db.Column(db.String(12), nullable=False)      # 前 8 位明文便于排查
    project_id = db.Column(db.Integer, db.ForeignKey('projects.id'), nullable=True)
    enabled = db.Column(db.Boolean, default=True)
    last_used_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    deleted_at = db.Column(db.DateTime, nullable=True)  # 软删除（符合项目规范）
```

### 2.2 注册码 → API key 流程

现场部署时:

```
1. 运维在云端生成注册码(一次性 token, 24h 有效)
   POST /api/admin/service-accounts      [admin JWT]
   body: {name: "edge-site-001", role: "edge_gateway", project_id: 3}
   resp: {api_key: "sk_live_xxxxx...", api_key_prefix: "sk_live_"}   ← 只此一次明文返回

2. 现场脚本 deploy.sh 读取 api_key,落盘 /etc/netflex-gateway/credentials
3. 边缘启动时调 /api/auth/service-token 换短期 JWT
```

### 2.3 端点

| 路径 | 用途 | 授权 |
|---|---|---|
| `POST /api/admin/service-accounts` | 创建服务账号,返回 api_key | admin JWT |
| `GET /api/admin/service-accounts` | 列表 | admin JWT |
| `DELETE /api/admin/service-accounts/{id}` | 禁用/软删 | admin JWT |
| `POST /api/auth/service-token` | api_key → 短期 JWT(12h) | api_key(Header: `X-API-Key`) |

### 2.4 授权装饰器扩展

`app/utils/auth.py` 增加:

```python
def role_required(*allowed_roles):
    """支持 user.role 与 service_account.role 两套身份"""
    # 解析 JWT claims:
    #   type='user'             → users 表 role 校验
    #   type='service_account'  → service_accounts 表 role 校验
```

`service-token` 签发的 JWT claim 形如:
```json
{ "type": "service_account", "sa_id": 3, "role": "edge_gateway", "exp": ... }
```

### 2.5 验收

- [ ] 单测:api_key 错误返回 401;过期 JWT 返回 401;role 不匹配返回 403
- [ ] 单测:`@role_required('edge_gateway')` 对 user JWT 拒绝、对 service_account JWT 通过
- [ ] `last_used_at` 每次 token 换发时更新
- [ ] 泄漏演练:删除一条 service_account,其已签发 JWT 立即失效(通过查 sa_id + enabled 校验)
- [ ] 硬件指纹变更演练:替换 `X-HW-Fingerprint` 头,返回 403 并写审计日志
- [ ] 管理员重置指纹后,新指纹可正常写入

### 2.6 硬件指纹绑定(强化,防 api_key 转机泄漏)

**目的:** 单 api_key 被拷走到另一台机器也用不了,必须原机 + 原 key 同时匹配才能换 JWT。

#### 2.6.1 指纹算法

边缘侧在 `deploy.sh` 或首次启动时采集,落盘到 `/etc/netflex-gateway/fingerprint`:

```python
# 边缘侧 scripts/gen_fingerprint.py
import hashlib, subprocess, uuid

def read_file(p):
    try:    return open(p).read().strip()
    except: return ''

def dmi(key):
    try:    return subprocess.check_output(['sudo', 'dmidecode', '-s', key], text=True).strip()
    except: return ''

parts = [
    read_file('/etc/machine-id'),          # systemd 生成,重装系统才变
    dmi('system-serial-number'),           # 主板序列号
    dmi('processor-serial-number'),        # CPU 序列号(有些厂商返回空)
    subprocess.getoutput("cat /sys/class/net/$(ls /sys/class/net | grep -v lo | head -1)/address"),  # 第一块物理网卡 MAC
    subprocess.getoutput('hostname'),
]
fingerprint = hashlib.sha256('|'.join(parts).encode()).hexdigest()
```

指纹是 **64 位 hex 字符串**,边缘运行时从文件读,不每次重算。

#### 2.6.2 数据模型扩展

```python
class ServiceAccount(db.Model):
    # ... 原有字段
    hw_fingerprint = db.Column(db.String(64), nullable=True)       # 学习模式下首次写入
    fingerprint_locked_at = db.Column(db.DateTime, nullable=True)  # 首次学习时间
    last_used_ip = db.Column(db.String(64), nullable=True)
```

#### 2.6.3 登录/换 token 流程

`POST /api/auth/service-token` 必须带两个头:

```
X-API-Key: sk_live_xxxxx
X-HW-Fingerprint: a3f5e8c2d4b6...
```

云端校验逻辑:

```python
sa = find_by_api_key(x_api_key)
if not sa or not sa.enabled:
    return 401

submitted_fp = request.headers.get('X-HW-Fingerprint')
if not submitted_fp:
    return 400, 'X-HW-Fingerprint required'

if sa.hw_fingerprint is None:
    # 学习模式:首次使用,写入
    sa.hw_fingerprint = submitted_fp
    sa.fingerprint_locked_at = datetime.now(timezone.utc)
    db.session.commit()
elif sa.hw_fingerprint != submitted_fp:
    # 硬件指纹不匹配:拒绝 + 审计
    audit_log('FINGERPRINT_MISMATCH', sa.id, request.remote_addr, submitted_fp)
    return 403, 'hardware fingerprint mismatch'

sa.last_used_at = datetime.now(timezone.utc)
sa.last_used_ip = request.remote_addr
db.session.commit()
return issue_jwt(sa)
```

#### 2.6.4 合法换硬件处理

现场工控机报废 / 网卡更换 / 系统重装时,管理员在云端操作:

```
POST /api/admin/service-accounts/{id}/reset-fingerprint
Body: { "reason": "motherboard replacement 2026-05-10" }
```

- 清空 `hw_fingerprint` 和 `fingerprint_locked_at`
- 写审计日志(谁 / 何时 / 为什么重置)
- 下次该网关首次换 token 时重新学习

**此端点仅 admin 可调用,`@role_required('admin')`。**

#### 2.6.5 Docker 部署的特殊处理

容器内读不到宿主机指纹,必须:

- 宿主机跑 `scripts/gen_fingerprint.py` 生成指纹文件
- `docker-compose.yml` 挂载:`- /etc/netflex-gateway/fingerprint:/etc/netflex-gateway/fingerprint:ro`
- 边缘应用读文件、不要在容器内重采

否则容器每次重启可能产生不同指纹。

#### 2.6.6 三层防御叠加效果

| 层 | 拦截什么 |
|---|---|
| api_key 错 | 没钥匙进不来(401) |
| 指纹错 | 钥匙被拷到另一台机器,进不来(403) |
| `last_used_ip` 异常 | 同一台机器被移位置 / 被伪造指纹,触发审计告警 |

三层都对,才能签发 JWT。

---

## 3. BR-02：`PATCH /api/devices/by-code/{code}`

**触发场景：** 边缘心跳判定后,只持有 `device_code`(Device.code),无云端 PK。

**实现**(加在 `app/routes/devices.py`):

```python
@bp.route('/api/devices/by-code/<string:code>', methods=['PATCH'])
@role_required('admin', 'service', 'edge_gateway')
def patch_device_by_code(code):
    dev = Device.query.filter_by(code=code, deleted_at=None).first()
    if not dev:
        return jsonify({'error': 'device not found'}), 404
    allowed = {'is_online', 'status', 'last_heartbeat_at'}
    for k, v in request.json.items():
        if k in allowed:
            setattr(dev, k, v)
    db.session.commit()
    return jsonify(dev.to_dict())
```

**验收：**
- [ ] 单测:不存在的 code 返回 404
- [ ] 单测:非白名单字段忽略(不允许修改 name/type 等核心属性)
- [ ] 单测:软删设备不可更新

---

## 4. BR-03：`/api/alarms/batch` 放行 edge_gateway

**一行改动**,`app/routes/alarms.py:208`:

```python
# before
@role_required('admin', 'service')

# after
@role_required('admin', 'service', 'edge_gateway')
```

同步审查 `recordings.py:113` 等所有"边缘会推的端点",按清单加 `edge_gateway`:

| 端点 | 文件 | 是否开放给 edge_gateway |
|---|---|---|
| `POST /api/alarms/batch` | alarms.py:207 | ✅ 必须 |
| `POST /api/recordings` | recordings.py:113 | ✅ 必须 |
| `POST/PUT /api/devices` | devices.py:38,67 | ✅ 必须(设备首注册) |
| `PATCH /api/devices/by-code/{code}` | 本次新增 | ✅ 必须 |
| `GET /api/alarm-codes` | alarms.py:189 | ✅ 必须(边缘拉字典) |
| 其它前端 CRUD | — | ❌ 不开放 |

---

## 5. BR-04：边缘上行字段合约文档

**新建** `docs/migration/edge-uplink-contract.md`,内容:

1. 服务账号获取 & JWT 刷新流程(引用 BR-01)
2. **字段映射表**:老驱动 form-urlencoded 字段 → 云端 REST JSON 字段,逐端点列
   - 设备注册:`DevBasicInfoDto` → `POST /api/devices` 字段对应
   - 告警上报:`EventDto` / `AlarmDto` → `POST /api/alarms/batch` 字段对应
   - 录音上报:`RecordInfoDto` + MP3 → `POST /api/recordings` 字段对应
   - 心跳:`devStatusList` → `PATCH /api/devices/by-code/{code}` 字段对应
3. 错误码约定:云端 4xx/5xx 下边缘侧重试策略
4. 样本 payload(每端点至少 1 个真实 JSON)

此文档在边缘网关开发阶段 A 的 Day 3-7(兼容层实现)会被 pytest fixture 直接引用。

---

## 6. 执行顺序与 PR 拆分

| PR | 内容 | 依赖 | 预计合并 |
|---|---|---|---|
| PR#1 | BR-01 服务账号模型 + auth.py 扩展 + 管理端点 + **硬件指纹校验** + reset-fingerprint 管理端点 | — | Day 1-3(因指纹多 1 天) |
| PR#2 | BR-02 `by-code` 端点 + BR-03 role 白名单 | PR#1 | Day 4 |
| PR#3 | BR-04 合约文档(含 `X-API-Key` + `X-HW-Fingerprint` 请求头) | PR#1/2 | Day 4-5(与 PR#2 并行) |

---

## 7. 验收清单(全部阻塞解除)

- [ ] 用 `curl` 走通"创建 SA → 换 JWT → 调 `/api/alarms/batch` → 入库"全链
- [ ] 用 `curl` 走通"换 JWT → PATCH /api/devices/by-code/ABC123 → online 翻转"
- [ ] `pytest` 覆盖 BR-01 / BR-02 / BR-03
- [ ] `edge-uplink-contract.md` 每端点至少 1 个样本 payload
- [ ] 更新 `gateway-rebuild.md §0.2` 状态表,把两个 ⚠️ 待确认改为 ✅
- [ ] 更新 `gateway-rebuild.md §7.1` 前置清单,把服务账号项打勾

---

## 8. 不在本计划范围

- ❌ 推送规则引擎(老 `PushRuleController` 迁移)——独立立项
- ❌ 第三方平台对接(老 `SystemsIsOnlineTask` 迁移)——独立立项
- ❌ Excel 设备批量导入——独立立项
- ❌ 任何边缘网关侧代码——见 `gateway-rebuild.md`

---

**计划批准后**:按 §6 顺序开 3 个 PR,每个 PR 描述引用本文锚点(BR-01/02/03/04)。合并后边缘网关立项即刻启动。
