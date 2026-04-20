<claude-mem-context>

</claude-mem-context>

# NetFlex 开发规范

## 软删除规则

**所有有前端删除操作的数据表，必须实现软删除：**

1. 模型添加 `deleted_at` 字段：
   ```python
   deleted_at = db.Column(db.DateTime, nullable=True)  # 软删除
   ```

2. DELETE 端点改为设置时间戳，不做物理删除：
   ```python
   record.deleted_at = datetime.now(timezone.utc)
   db.session.commit()
   ```

3. 所有查询（列表、登录、唯一性检查）必须过滤已删除记录：
   ```python
   query.filter(Model.deleted_at.is_(None))
   ```

4. auto-migrate 中为已有表添加 `deleted_at` 字段。

**适用范围：** users、devices、personnel、patrol_plans、patrol_routes、patrol_checkpoints，以及未来所有支持前端删除的实体表。

**不适用：** 日志表、关联表（如 patrol_route_points、device_bindings）。

---

## 前端通用组件规范

所有前端页面必须使用以下通用组件，禁止使用浏览器原生控件：

### NfConfirm — 确认弹窗

**路径：** `frontend/src/components/NfConfirm.vue`

**用途：** 所有删除、危险操作的确认提示。禁止使用 `confirm()` 或 `alert()`。

**用法：**
```vue
<template>
  <NfConfirm
    v-model:visible="showConfirm"
    title="确认删除"
    :message="`确定删除「${item.name}」？`"
    confirm-text="删除"
    @confirm="doDelete"
  />
</template>

<script setup>
import NfConfirm from '../components/NfConfirm.vue'

const showConfirm = ref(false)
const item = ref(null)

function confirmDelete(target) {
  item.value = target
  showConfirm.value = true
}

async function doDelete() {
  await api.delete(`/api/xxx/${item.value.id}`)
  fetchList()
}
</script>
```

**Props：**

| Prop | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `visible` | Boolean | false | v-model 控制显隐 |
| `title` | String | '确认操作' | 弹窗标题 |
| `message` | String | '' | 提示内容 |
| `confirmText` | String | '删除' | 确认按钮文字 |

**Events：** `confirm`、`cancel`

---

### NfSelect — 自定义下拉选择

**路径：** `frontend/src/components/NfSelect.vue`

**用途：** 所有下拉选择场景。禁止使用原生 `<select>`。

**用法：**
```vue
<NfSelect
  v-model="form.role"
  :options="[
    { value: 'admin', label: '管理员' },
    { value: 'operator', label: '运营单位' },
  ]"
  placeholder="请选择角色"
/>

<!-- 紧凑模式（用于筛选栏） -->
<NfSelect v-model="filter" :options="opts" placeholder="全部" compact />
```

**Props：**

| Prop | 类型 | 默认值 | 说明 |
|------|------|--------|------|
| `modelValue` | String/Number | '' | v-model 绑定值 |
| `options` | Array | 必填 | `[{ value, label }]` |
| `placeholder` | String | '请选择' | 占位文字 |
| `compact` | Boolean | false | 紧凑模式（筛选栏用） |

**样式特征：** 深色下拉面板、白色文字、选中项显示勾号，与设计系统一致。
