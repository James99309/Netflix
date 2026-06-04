<!-- src/views/patrol/PatrolSettings.vue — 参数配置 (Phase 6 Task 6.3) -->
<template>
  <PageLayout>
    <template #top>
      <NfBreadcrumb :items="[{ label: 'NetFlex', to: '/' }, { label: '巡更管理' }, { label: '参数配置' }]" />
      <div class="set-head"><span class="page-title">参数配置</span><span class="spacer"></span>
        <button class="ctrl" @click="restore">恢复默认</button>
        <button class="ctrl ctrl-primary" @click="save">保存</button>
      </div>
    </template>

    <div class="set-body">
      <div class="card">
        <div class="card-h">定位参数</div>
        <div class="grid">
          <div class="frow"><label>室外打卡半径</label><input v-model.number="form.radius_outdoor" type="number" min="1" class="finput" /><span class="unit">米</span></div>
          <div class="frow"><label>室内打卡半径</label><input v-model.number="form.radius_indoor" type="number" min="1" class="finput" /><span class="unit">米</span></div>
          <div class="frow"><label>信标 RSSI 阈值</label><input v-model.number="form.beacon_rssi" type="number" class="finput" /><span class="unit">dBm</span></div>
          <div class="frow"><label>GPS 精度要求</label><input v-model.number="form.gps_accuracy" type="number" min="1" class="finput" /><span class="unit">米</span></div>
          <div class="frow"><label>信标驻留时长</label><input v-model.number="form.beacon_hold_sec" type="number" min="0" class="finput" /><span class="unit">秒</span></div>
        </div>
      </div>

      <div class="card">
        <div class="card-h">打卡规则</div>
        <div class="grid">
          <div class="frow"><label>默认点位顺序</label>
            <div class="seg">
              <button :class="{ on: form.default_point_order === 'strict' }" @click="form.default_point_order = 'strict'">严格顺序</button>
              <button :class="{ on: form.default_point_order === 'loose' }" @click="form.default_point_order = 'loose'">不限顺序</button>
            </div>
          </div>
          <div class="frow"><label>超时阈值</label><input v-model.number="form.overtime_thr" type="number" min="0" class="finput" /><span class="unit">分钟</span></div>
          <div class="frow"><label>允许提前</label><input v-model.number="form.allow_early_min" type="number" min="0" class="finput" /><span class="unit">分钟</span></div>
          <div class="frow"><label>允许迟到签到</label><input v-model.number="form.allow_late_signin_min" type="number" min="0" class="finput" /><span class="unit">分钟</span></div>
          <div class="frow"><label>默认双重确认</label>
            <button class="toggle" :class="{ on: form.double_check_default }" @click="form.double_check_default = !form.double_check_default"><span class="knob"></span></button>
          </div>
        </div>
      </div>

      <div class="card">
        <div class="card-h">异常检测</div>
        <div class="grid">
          <div class="frow"><label>可疑速度阈值</label><input v-model.number="form.suspicious_speed_kmh" type="number" min="1" class="finput" /><span class="unit">km/h</span></div>
          <div class="frow"><label>漏检重试间隔</label><input v-model.number="form.missed_retry_min" type="number" min="1" class="finput" /><span class="unit">分钟</span></div>
          <div class="frow"><label>自动标记漏巡</label>
            <button class="toggle" :class="{ on: form.auto_mark_missed }" @click="form.auto_mark_missed = !form.auto_mark_missed"><span class="knob"></span></button>
          </div>
        </div>
      </div>
    </div>
  </PageLayout>

  <NfToast v-model:visible="toast.visible" :message="toast.message" :type="toast.type" />
</template>

<script setup>
import { reactive, onMounted } from 'vue'
import PageLayout from '../../components/PageLayout.vue'
import NfBreadcrumb from '../../components/NfBreadcrumb.vue'
import NfToast from '../../components/NfToast.vue'
import { patrolApi } from '../../api/patrol'

const toast = reactive({ visible: false, message: '', type: 'success' })
function showToast(message, type = 'success') { toast.message = message; toast.type = type; toast.visible = true }

const DEFAULTS = {
  radius_outdoor: 20, radius_indoor: 10, beacon_rssi: -75, gps_accuracy: 30, beacon_hold_sec: 3,
  default_point_order: 'strict', overtime_thr: 5, allow_early_min: 0, allow_late_signin_min: 15, double_check_default: false,
  suspicious_speed_kmh: 60, missed_retry_min: 30, auto_mark_missed: true,
}
const form = reactive({ ...DEFAULTS })

async function load() {
  try { const s = await patrolApi.settings.get(); if (s) Object.assign(form, s) }
  catch (e) { console.error('[PatrolSettings] load', e) }
}
async function save() {
  try { await patrolApi.settings.save({ ...form }); showToast('参数已保存') }
  catch { showToast('保存失败', 'error') }
}
function restore() { Object.assign(form, DEFAULTS); showToast('已恢复默认（记得点保存）', 'info') }

onMounted(load)
</script>

<style scoped>
.set-head { display: flex; align-items: center; gap: 8px; padding: 8px 0 12px; }
.page-title { font-size: 15px; font-weight: 600; color: var(--text); font-family: var(--font-cn); }
.spacer { flex: 1; }
.ctrl { display: inline-flex; align-items: center; height: 32px; padding: 0 16px; border-radius: var(--radius-sm); border: 1px solid var(--border); background: var(--white); color: var(--text); font-size: 13px; font-family: var(--font-cn); cursor: pointer; }
.ctrl:hover { background: var(--surface); }
.ctrl-primary { background: var(--black); color: var(--bg); border-color: var(--black); font-weight: 600; }

.set-body { font-family: var(--font-cn); display: flex; flex-direction: column; gap: 16px; max-width: 760px; padding-bottom: 24px; }
.card { background: var(--white); border: 1px solid var(--border-light); border-radius: var(--radius); overflow: hidden; }
.card-h { padding: 12px 16px; font-size: 13px; font-weight: 600; color: var(--text); border-bottom: 1px solid var(--border-light); background: var(--surface); }
.grid { display: grid; grid-template-columns: 1fr 1fr; gap: 4px 24px; padding: 16px; }
.frow { display: flex; align-items: center; gap: 10px; padding: 8px 0; }
.frow label { width: 110px; flex-shrink: 0; font-size: 13px; color: var(--text-2); }
.unit { font-size: 12px; color: var(--text-3); }
.finput { height: 32px; width: 110px; padding: 0 10px; border: 1px solid var(--border); border-radius: var(--radius-sm); background: var(--white); color: var(--text); font-size: 13px; outline: none; font-family: var(--font-num); }
.finput:focus { border-color: var(--accent); }

.seg { display: inline-flex; border: 1px solid var(--border); border-radius: var(--radius-sm); overflow: hidden; }
.seg button { padding: 6px 14px; background: var(--white); border: none; border-right: 1px solid var(--border); font-size: 12.5px; color: var(--text-2); cursor: pointer; font-family: var(--font-cn); }
.seg button:last-child { border-right: none; }
.seg button.on { background: var(--accent); color: #fff; }

.toggle { width: 40px; height: 22px; border-radius: 11px; background: var(--border); border: none; position: relative; cursor: pointer; transition: background .15s; }
.toggle.on { background: var(--success); }
.toggle .knob { position: absolute; top: 2px; left: 2px; width: 18px; height: 18px; border-radius: 50%; background: #fff; transition: left .15s; }
.toggle.on .knob { left: 20px; }
</style>
