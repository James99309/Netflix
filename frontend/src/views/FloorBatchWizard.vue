<!--
  楼层批量添加向导 (P4) — 5 步 workspace, 全屏接管 Tab
  - Step 1 上传图纸 (批量 PDF, 文件名解析楼层号)
  - Step 2 基准比例尺 + 参考点 anchor
  - Step 3 选框 cropPolygon (同尺寸默认套用)
  - Step 4 上下层水平对齐 (anchor 自动 + x/y 微调)
  - Step 5 整 stack 在地图上 layer_transform 校准
-->
<template>
  <div class="floor-wizard">
    <!-- 顶栏 -->
    <header class="wizard-head">
      <button class="ctrl ctrl-ghost" @click="onCancel">
        <ArrowLeft :size="14" /> 退出
      </button>
      <h2 class="wizard-title">
        <Layers :size="16" />
        添加楼层 <span class="muted">→</span>
        <span class="area-name">{{ area?.name || '' }}</span>
      </h2>
      <div class="step-num muted sm">Step {{ step }} / {{ STEPS.length }}</div>
    </header>

    <!-- 步骤进度条 -->
    <div class="step-bar">
      <template v-for="(s, i) in STEPS" :key="s.key">
        <div class="step"
             :class="{
               active: step === i + 1,
               done: step > i + 1,
               clickable: step > i + 1,
             }"
             @click="step > i + 1 && goToStep(i + 1)">
          <span class="step-dot">
            <component :is="step > i + 1 ? Check : null" :size="13" v-if="step > i + 1" />
            <template v-else>{{ i + 1 }}</template>
          </span>
          <span class="step-label">{{ s.label }}</span>
        </div>
        <div v-if="i < STEPS.length - 1"
             class="step-sep"
             :class="{ done: step > i + 1 }"></div>
      </template>
    </div>

    <!-- 主工作区 -->
    <div class="wizard-body">
      <!-- ── Step 1: 上传图纸 (P4.2 实现) ── -->
      <div v-if="step === 1" class="step-content">
        <div class="ph muted center" style="padding:80px">
          <Upload :size="40" />
          <p>Step 1 上传图纸 — 待 P4.2 实现</p>
        </div>
      </div>

      <!-- ── Step 2: 基准比例尺 + 参考点 (P4.3 实现) ── -->
      <div v-else-if="step === 2" class="step-content">
        <div class="ph muted center" style="padding:80px">
          <Ruler :size="40" />
          <p>Step 2 基准比例尺 + 参考点 — 待 P4.3 实现</p>
        </div>
      </div>

      <!-- ── Step 3: 选框 (P4.4 实现) ── -->
      <div v-else-if="step === 3" class="step-content">
        <div class="ph muted center" style="padding:80px">
          <Crop :size="40" />
          <p>Step 3 选框 cropPolygon — 待 P4.4 实现</p>
        </div>
      </div>

      <!-- ── Step 4: 上下层对齐 (P4.5 实现) ── -->
      <div v-else-if="step === 4" class="step-content">
        <div class="ph muted center" style="padding:80px">
          <ArrowDownUp :size="40" />
          <p>Step 4 上下层水平对齐 — 待 P4.5 实现</p>
        </div>
      </div>

      <!-- ── Step 5: 地图位置 (P4.6 实现) ── -->
      <div v-else-if="step === 5" class="step-content">
        <div class="ph muted center" style="padding:80px">
          <MapPin :size="40" />
          <p>Step 5 地图位置校准 — 待 P4.6 实现</p>
        </div>
      </div>
    </div>

    <!-- 底栏 -->
    <footer class="wizard-foot">
      <div class="foot-info muted sm">
        <template v-if="floors.length">
          已添加 {{ floors.length }} 个楼层
        </template>
        <template v-else>
          请先在 Step 1 上传图纸
        </template>
      </div>
      <div class="foot-buttons">
        <button v-if="step > 1" class="ctrl ctrl-ghost" @click="prevStep">
          上一步
        </button>
        <button v-if="step < STEPS.length" class="ctrl ctrl-primary"
                :disabled="!canNext" @click="nextStep">
          下一步 <ChevronRight :size="13" />
        </button>
        <button v-else class="ctrl ctrl-primary" @click="onFinish">
          <Check :size="13" /> 完成
        </button>
      </div>
    </footer>

    <NfToast v-model:visible="toast.visible" :message="toast.msg" :type="toast.type" />
  </div>
</template>

<script setup>
import { ref, reactive, computed } from 'vue'
import {
  ArrowLeft, Layers, Check, ChevronRight,
  Upload, Ruler, Crop, ArrowDownUp, MapPin,
} from 'lucide-vue-next'
import NfToast from '../components/NfToast.vue'

const props = defineProps({
  area: { type: Object, required: true },     // { id, name, ... }
  // 主地图 instance, Step 5 需要; 其它 step 用各自的 canvas
  map: { type: Object, default: null },
})
const emit = defineEmits(['done', 'cancel'])

const STEPS = [
  { key: 'upload',   label: '上传图纸' },
  { key: 'scale',    label: '基准比例 + 参考点' },
  { key: 'crop',     label: '选框' },
  { key: 'align',    label: '上下层对齐' },
  { key: 'position', label: '地图位置' },
]

const step = ref(1)
const floors = ref([])  // 已上传成功的楼层数据 [{id, name, floor_num, image_path, ...}, ...]
const toast = reactive({ visible: false, msg: '', type: 'success' })
function showToast(msg, type = 'success') {
  toast.msg = msg; toast.type = type; toast.visible = true
}

// 下一步是否可用 (各 step 的前置条件)
const canNext = computed(() => {
  if (step.value === 1) return floors.value.length > 0
  if (step.value === 2) return true   // 占位, P4.3 完善
  if (step.value === 3) return true   // 占位, P4.4
  if (step.value === 4) return true   // 占位, P4.5
  return false
})

// ── Step 切换 ──
function nextStep() {
  if (!canNext.value) return
  if (step.value < STEPS.length) step.value += 1
}
function prevStep() { if (step.value > 1) step.value -= 1 }
function goToStep(target) {
  if (target < step.value) step.value = target
}

// ── 退出 / 完成 ──
function onCancel() {
  if (floors.value.length) {
    if (!confirm(`已添加 ${floors.value.length} 个楼层. 退出会保留它们 (但可能未完成全部配置). 确定退出?`)) return
  }
  emit('cancel')
}
function onFinish() {
  emit('done', floors.value)
}
</script>

<style scoped>
.floor-wizard {
  display: flex; flex-direction: column;
  flex: 1; min-height: 0;
  background: var(--white);
  border: 1px solid var(--border-light);
  border-radius: var(--radius-md);
  overflow: hidden;
}

/* 顶栏 */
.wizard-head {
  display: flex; align-items: center; gap: 16px;
  padding: 10px 20px;
  border-bottom: 1px solid var(--border-light);
  background: var(--surface);
  flex-shrink: 0;
  height: 52px;
}
.wizard-title {
  display: flex; align-items: center; gap: 8px;
  font-size: 15px; font-weight: 600;
  flex: 1; min-width: 0;
}
.area-name { color: var(--accent); }
.step-num { font-family: var(--font-num); }

/* 进度条 */
.step-bar {
  display: flex; align-items: center;
  padding: 14px 24px;
  background: var(--surface);
  border-bottom: 1px solid var(--border-light);
  flex-shrink: 0;
}
.step {
  display: flex; align-items: center; gap: 6px;
  color: var(--text-3); font-size: 12px;
  padding: 2px 4px; border-radius: 3px;
  user-select: none;
  white-space: nowrap;
}
.step.clickable { cursor: pointer; }
.step.clickable:hover { background: rgba(34, 197, 94, 0.10); }
.step-dot {
  width: 22px; height: 22px;
  display: inline-flex; align-items: center; justify-content: center;
  border-radius: 50%;
  background: var(--border-light); color: var(--text-3);
  font-weight: 600; font-size: 11px;
  font-family: var(--font-num);
}
.step.active .step-dot { background: var(--accent); color: white; }
.step.done .step-dot { background: #16a34a; color: white; }
.step.active .step-label { color: var(--accent); font-weight: 500; }
.step.done .step-label { color: #16a34a; }
.step-sep {
  flex: 1; height: 1px;
  background: var(--border-light);
  margin: 0 10px;
  max-width: 60px;
}
.step-sep.done { background: #16a34a; }

/* 主工作区 (步骤内容) */
.wizard-body {
  flex: 1; min-height: 0;
  overflow: auto;
  background: var(--white);
}
.step-content {
  height: 100%;
  display: flex; flex-direction: column;
  padding: 16px 24px;
}
.ph {
  flex: 1;
  display: flex; flex-direction: column; align-items: center; justify-content: center;
  gap: 12px; color: var(--text-3);
}

/* 底栏 */
.wizard-foot {
  display: flex; justify-content: space-between; align-items: center;
  padding: 10px 20px;
  border-top: 1px solid var(--border-light);
  background: var(--surface);
  flex-shrink: 0;
  height: 52px;
}
.foot-buttons {
  display: flex; gap: 10px;
}
.foot-buttons .ctrl {
  display: inline-flex; align-items: center; gap: 4px;
}

.muted { color: var(--text-3); }
.sm { font-size: 11px; }
.center { text-align: center; }
</style>
