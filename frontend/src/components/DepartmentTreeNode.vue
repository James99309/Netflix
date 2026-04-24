<!--
  部门树节点 (递归) — 经典 TreeView: 虚线 L 型连接 + 蓝色 [-]/[+] 切换方块
  必须独立文件以启用 scoped CSS (主 Tab 的 h() 渲染函数拿不到 scope, 样式无效)

  props:
    depth             层级 (0=根)
    isLast            同级末位?
    ancestorsContinue 长度=depth, 第 i 项 = "第 i 层祖先在我的子树后是否还有兄弟"
                      true = 该层画贯穿竖线, false = 该层留空
-->
<template>
  <div class="tree-node">
    <div class="tree-row"
         :class="{ active: isActive }"
         @click="$emit('select', node)"
         @contextmenu.prevent="$emit('context-menu', { event: $event, node })">
      <span v-for="(g, i) in guideClasses" :key="i" class="tree-guide" :class="g"></span>
      <span v-if="hasChildren"
            class="tree-toggle"
            @click.stop="open = !open">{{ open ? '−' : '+' }}</span>
      <span v-else class="tree-toggle leaf"></span>
      <span class="tree-name">{{ node.name }}</span>
      <span class="tree-count" :class="{ zero: !node.personnel_count }"
            :title="`直属人员 ${node.personnel_count || 0} 人`">
        {{ node.personnel_count || 0 }}
      </span>
    </div>
    <div v-if="hasChildren" v-show="open" class="tree-children">
      <DepartmentTreeNode
        v-for="(c, idx) in node.children"
        :key="c.id"
        :node="c"
        :selected-id="selectedId"
        :depth="depth + 1"
        :is-last="idx === node.children.length - 1"
        :ancestors-continue="childAncestorsContinue"
        @select="$emit('select', $event)"
        @context-menu="$emit('context-menu', $event)" />
    </div>
  </div>
</template>

<script setup>
import { computed, inject } from 'vue'

const props = defineProps({
  node: { type: Object, required: true },
  selectedId: { type: [Number, String, null], default: null },
  depth: { type: Number, default: 0 },
  isLast: { type: Boolean, default: true },
  ancestorsContinue: { type: Array, default: () => [] },
})
defineEmits(['select', 'context-menu'])

// open 状态提到父组件的 openNodes Set, 避免 loadTree 卸载时状态丢失,
// 也避免 v-if 收起父节点时子孙 open 状态被销毁
const openNodes = inject('openNodes')
const open = computed({
  get: () => openNodes?.has(props.node.id) ?? false,
  set: (v) => {
    if (!openNodes) return
    v ? openNodes.add(props.node.id) : openNodes.delete(props.node.id)
  },
})
const hasChildren = computed(() => Array.isArray(props.node.children) && props.node.children.length > 0)
const isActive = computed(() => props.selectedId === props.node.id)

const guideClasses = computed(() => {
  const out = []
  for (let i = 0; i < props.depth; i++) {
    if (i === props.depth - 1) {
      out.push(['branch', props.isLast ? 'last' : 'mid'])
    } else {
      out.push(props.ancestorsContinue[i] ? 'vline' : 'empty')
    }
  }
  return out
})

// 传给子: 在我的数组后追加一位 "我是否还有后续兄弟"
const childAncestorsContinue = computed(() => [...props.ancestorsContinue, !props.isLast])
</script>

<style scoped>
.tree-node { display: block; }

/* 节点行 — 固定 32px 行高 */
.tree-row {
  display: flex; align-items: stretch;
  height: 32px; cursor: pointer;
  font-size: 13px; color: var(--text);
  position: relative;
}
.tree-row:hover .tree-name { background: var(--surface); }
.tree-row.active .tree-name {
  background: var(--accent-bg);
  color: var(--accent);
  font-weight: 500;
}

/* guide 列: 每层 18px, 用 border dotted 画真点状线 */
.tree-guide {
  width: 18px; flex-shrink: 0; position: relative;
}
/* 贯穿竖线 (远祖还有后续兄弟) */
.tree-guide.vline::before {
  content: ''; position: absolute;
  left: 8px; top: 0; bottom: 0;
  border-left: 1px dotted #94a3b8;
}
/* empty: 该祖先已结束 */
.tree-guide.empty { }

/* branch 列 = 直属父 → 本行: 水平 stub 到行中线 */
.tree-guide.branch::after {
  content: ''; position: absolute;
  left: 8px; top: 50%;
  width: 10px;
  border-top: 1px dotted #94a3b8;
}
/* mid: 非末位, 竖线上中下贯穿 */
.tree-guide.branch.mid::before {
  content: ''; position: absolute;
  left: 8px; top: 0; bottom: 0;
  border-left: 1px dotted #94a3b8;
}
/* last: 末位, 竖线只到中线 (L 型) */
.tree-guide.branch.last::before {
  content: ''; position: absolute;
  left: 8px; top: 0; height: 50%;
  border-left: 1px dotted #94a3b8;
}

/* [-]/[+] 切换方块 */
.tree-toggle {
  flex-shrink: 0;
  width: 14px; height: 14px;
  align-self: center;
  display: inline-flex; align-items: center; justify-content: center;
  font-size: 13px; font-weight: 700; line-height: 1;
  color: #fff;
  background: var(--accent);
  border-radius: 2px;
  cursor: pointer;
  user-select: none;
  font-family: 'Consolas', 'Menlo', monospace;
  margin-right: 6px;
}
.tree-toggle.leaf {
  background: transparent; cursor: default;
}
.tree-toggle:not(.leaf):hover { filter: brightness(1.12); }

.tree-name {
  align-self: center;
  flex: 1; min-width: 0;
  overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
  padding: 2px 8px;
  border-radius: 3px;
  transition: background 0.12s;
}

.tree-count {
  align-self: center;
  padding: 1px 8px; font-size: 11px; font-weight: 500;
  background: var(--border-light); color: var(--text-3);
  border-radius: 10px; min-width: 24px; text-align: center;
  line-height: 1.4; flex-shrink: 0;
  font-family: var(--font-num);
  margin: 0 6px 0 6px;
}
.tree-count.zero { opacity: 0.45; }
.tree-row.active .tree-count {
  background: rgba(59, 130, 246, 0.18); color: var(--accent);
}

.tree-children { }
</style>
