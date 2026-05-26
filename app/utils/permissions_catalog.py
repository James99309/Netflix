"""权限目录 + 内置角色默认权限映射。

权限命名: module:action
  - module 与前端菜单分组对齐 (便于 UI 分组展示)
  - action 动词统一: view / create / edit / delete / 特殊操作
"""

# (code, module, label, description)
PERMISSION_CATALOG = [
    # ── 账户 & 角色 ──
    ('user:view',            'account', '查看账户',        None),
    ('user:create',          'account', '创建账户',        None),
    ('user:edit',            'account', '编辑账户',        None),
    ('user:disable',         'account', '启用/禁用账户',   None),
    ('user:reset_password',  'account', '重置密码',        '强制目标用户下次登录改密'),
    ('user:delete',          'account', '删除账户',        '软删除'),
    ('role:view',            'account', '查看角色',        None),
    ('role:create',          'account', '创建角色',        None),
    ('role:edit',            'account', '编辑角色',        '修改角色的权限集'),
    ('role:delete',          'account', '删除角色',        '内置角色不可删'),
    ('role:assign',          'account', '分配角色',        '给用户加/减角色'),

    # ── 项目信息 ──
    ('project:view',         'project', '查看项目信息',    None),
    ('project:edit',         'project', '编辑项目信息',    None),

    # ── 系统 & 网关 ──
    ('system:view',          'system',  '查看业务系统',    None),
    ('system:create',        'system',  '创建业务系统',    None),
    ('system:edit',          'system',  '编辑业务系统',    None),
    ('system:delete',        'system',  '删除业务系统',    None),
    ('gateway:view',         'system',  '查看网关',        None),
    ('gateway:pair',         'system',  '生成配对码',      '新增待配对网关'),
    ('gateway:edit',         'system',  '编辑网关',        '改名/改归属系统'),
    ('gateway:restart',      'system',  '远程重启网关',    None),
    ('gateway:delete',       'system',  '删除网关',        None),

    # ── 设备 ──
    ('device:view',          'device',  '查看设备',        None),
    ('device:create',        'device',  '创建设备',        None),
    ('device:edit',          'device',  '编辑设备',        None),
    ('device:delete',        'device',  '删除设备',        None),

    # ── 人员 & 组织 ──
    ('personnel:view',       'org',     '查看人员',        None),
    ('personnel:create',     'org',     '创建人员',        None),
    ('personnel:edit',       'org',     '编辑人员',        None),
    ('personnel:delete',     'org',     '删除人员',        None),
    ('personnel:bind_device', 'org',    '绑定/解绑对讲机', None),
    ('department:view',      'org',     '查看部门',        None),
    ('department:create',    'org',     '创建部门',        None),
    ('department:edit',      'org',     '编辑部门',        None),
    ('department:delete',    'org',     '删除部门',        None),

    # ── 地图 ──
    ('area:view',            'map',     '查看区域',        None),
    ('area:create',          'map',     '创建区域',        None),
    ('area:edit',            'map',     '编辑区域',        None),
    ('area:delete',          'map',     '删除区域',        None),
    ('floor:create',         'map',     '创建楼层',        None),
    ('floor:edit',           'map',     '编辑楼层',        '含图片/标尺'),
    ('floor:delete',         'map',     '删除楼层',        None),
    ('location:view',        'map',     '查看定位地图',    '进入定位地图模块, 看实时定位, 进行目标跟踪'),
    ('location:history',     'map',     '查看历史轨迹',    '查询/回放他人的历史轨迹'),

    # ── 告警 ──
    ('alarm:view',           'alarm',   '查看告警',        '含实时 + 历史'),
    ('alarm:handle',         'alarm',   '处理告警',        None),
    ('alarm:export',         'alarm',   '导出告警',        None),
    ('alarm_rule:view',      'alarm',   '查看告警规则',    None),
    ('alarm_rule:edit_template', 'alarm', '编辑告警模板',  None),
    ('alarm_rule:bind_system', 'alarm', '绑定告警到系统', '含阈值覆盖'),

    # ── 巡更 ──
    ('patrol:view',          'patrol',  '查看巡更',        None),
    ('patrol:create',        'patrol',  '创建巡更',        '路线/计划'),
    ('patrol:edit',          'patrol',  '编辑巡更',        None),
    ('patrol:delete',        'patrol',  '删除巡更',        None),
    ('patrol:execute',       'patrol',  '执行巡更',        '签到/处理异常'),

    # ── 工单 ──
    ('workorder:view',       'workorder', '查看工单',      None),
    ('workorder:create',     'workorder', '创建工单',      None),
    ('workorder:edit',       'workorder', '编辑工单',      None),
    ('workorder:handle',     'workorder', '处理工单',      '流转状态'),
    ('workorder:delete',     'workorder', '删除工单',      None),

    # ── 录音 ──
    ('recording:view',       'recording', '查看录音',      None),
    ('recording:download',   'recording', '下载录音',      None),
    ('recording:delete',     'recording', '删除录音',      None),

    # ── 驱动 ──
    ('driver:view',          'driver',  '查看驱动',        None),
    ('driver:upload',        'driver',  '上传驱动',        None),
    ('driver:delete',        'driver',  '删除驱动',        None),
    ('driver:assign',        'driver',  '指派驱动到网关',  None),
    ('driver_type:view',     'driver',  '查看驱动类型',    None),
    ('driver_type:create',   'driver',  '创建驱动类型',    None),
    ('driver_type:edit',     'driver',  '编辑驱动类型',    None),
    ('driver_type:delete',   'driver',  '删除驱动类型',    None),

    # ── 单位 ──
    ('unit:view',            'unit',    '查看单位',        None),
    ('unit:create',          'unit',    '创建单位',        None),
    ('unit:edit',            'unit',    '编辑单位',        None),
    ('unit:delete',          'unit',    '删除单位',        None),

    # ── 产品类型库 ──
    ('product_type:view',    'product_type', '查看产品类型', None),
    ('product_type:create',  'product_type', '创建产品类型', None),
    ('product_type:edit',    'product_type', '编辑产品类型', None),
    ('product_type:delete',  'product_type', '删除产品类型', None),

    # ── 审计 ──
    ('login_log:view',       'audit',   '查看登录历史',    None),
    ('operation_log:view',   'audit',   '查看操作日志',    None),

    # ── 系统配置 ──
    ('config:view',          'config',  '查看系统配置',    '阈值/参数'),
    ('config:edit',          'config',  '编辑系统配置',    None),
]

# 内置角色默认权限集 (slug → 权限 code 列表; '__all__' 表示全部)
BUILTIN_ROLES = [
    {
        'slug': 'admin', 'name': '系统管理员', 'sort_order': 1,
        'description': '本平台全权,含账户/角色/系统配置',
        'permissions': '__all__',
    },
    {
        'slug': 'engineer', 'name': '工程师', 'sort_order': 2,
        'description': '系统构建与规则维护,不涉及账户/角色管理',
        'permissions': [
            'user:view', 'role:view',
            'project:view',
            'system:view', 'system:create', 'system:edit', 'system:delete',
            'gateway:view', 'gateway:pair', 'gateway:edit', 'gateway:restart', 'gateway:delete',
            'device:view', 'device:create', 'device:edit', 'device:delete',
            'personnel:view', 'personnel:create', 'personnel:edit', 'personnel:delete',
            'personnel:bind_device',
            'department:view', 'department:create', 'department:edit', 'department:delete',
            'area:view', 'area:create', 'area:edit', 'area:delete',
            'floor:create', 'floor:edit', 'floor:delete',
            'location:view', 'location:history',
            'alarm:view', 'alarm_rule:view', 'alarm_rule:edit_template', 'alarm_rule:bind_system',
            'driver:view', 'driver:upload', 'driver:delete', 'driver:assign',
            'driver_type:view', 'driver_type:create', 'driver_type:edit', 'driver_type:delete',
            'unit:view', 'unit:create', 'unit:edit', 'unit:delete',
            'product_type:view', 'product_type:create', 'product_type:edit', 'product_type:delete',
            'patrol:view', 'workorder:view', 'recording:view',
            'login_log:view', 'operation_log:view',
            'config:view', 'config:edit',
        ],
    },
    {
        'slug': 'operator', 'name': '运营', 'sort_order': 3,
        'description': '日常业务操作: 告警处理/巡更/工单/录音, 不改系统底层',
        'permissions': [
            'project:view',
            'system:view', 'gateway:view',
            'device:view',
            'personnel:view', 'department:view',
            'area:view',
            'location:view', 'location:history',
            'alarm:view', 'alarm:handle', 'alarm:export',
            'patrol:view', 'patrol:create', 'patrol:edit', 'patrol:execute',
            'workorder:view', 'workorder:create', 'workorder:edit', 'workorder:handle',
            'recording:view', 'recording:download',
        ],
    },
    {
        'slug': 'viewer', 'name': '只读', 'sort_order': 4,
        'description': '全站只读, 任何修改操作都禁止',
        'permissions': [p[0] for p in PERMISSION_CATALOG if p[0].endswith(':view')],
    },
]

# 旧 role 字符串 → 新 role slug 的迁移映射
LEGACY_ROLE_MAP = {
    'admin': 'admin',
    'service': 'engineer',   # 服务单位 → 工程师
    'fire': 'viewer',        # 消防单位 → 只读 (角色废弃)
    'operator': 'operator',
}


def get_all_permission_codes():
    return [p[0] for p in PERMISSION_CATALOG]
