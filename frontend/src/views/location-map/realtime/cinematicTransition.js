/**
 * cinematicTransition.js — outdoor ↔ indoor 影院过渡 orchestrator (Spec §4)
 * Sprint 2 (2026-05-28, 2026-05-28 调优 v3)
 *
 * 设计原则 (用户偏好): outdoor 地图视野**从头到尾都不动** — 不做 zoom/center/pitch 任何操作.
 * 进入是"indoor 楼层图盖到 outdoor 之上 (含 fog)", 退出是"indoor 撤离 outdoor 显露".
 * 这避免 AMap setZoomAndCenter 触发 tile 重新加载导致"地图加载中"提示和 jank.
 *
 * 时序:
 *   enter: 0-200ms outdoor markers fade + fog 0→0.85 (并行)
 *          200ms+  onMidpoint() → indoor mount (调用方应已 preload 图片)
 *          paint 完 onComplete()
 *   exit:  0-150ms 浮窗 out
 *          150ms+  onMidpoint() → indoor unmount (含 floor-plan 收)
 *          paint 完 fog 0.85→0 + markers 复现 + onComplete()
 *
 * 不直接操作 DOM, 通过 callback 让调用方 mount/unmount 组件 + 切 reactive ref.
 * 不操作 AMap (zoom/center/pitch), 保持 outdoor 视野静止.
 */

const ENTER_FADE = 200    // markers fade + fog up
const ENTER_TAIL = 60     // mount 后停留, 让浏览器 paint 完
const EXIT_FADE_OUT = 150 // 浮窗 out
const EXIT_FADE_IN = 220  // fog 散 + markers 复现

function _wait(ms) { return new Promise(r => setTimeout(r, ms)) }
function _raf() { return new Promise(r => requestAnimationFrame(() => r())) }

/**
 * @param {Object} opts
 * @param {function} opts.setFogOpacity              (0..1) — 调 .map-fog opacity
 * @param {function} opts.setOutdoorMarkerOpacity    (0..1) — 调 outdoor markers opacity
 * @param {function} opts.onMidpoint                 midpoint 时调用, 应在此 mount indoor 容器
 *                                                   (调用方应在此之前已完成 floor-plan image preload)
 * @param {function} opts.onComplete                 完成时调用
 * @returns {Promise<void>}
 *
 * 注: 不再返回 originalView, 因为不再做视野复位.
 */
export async function enterIndoorWithTransition(opts) {
  const { setFogOpacity, setOutdoorMarkerOpacity, onMidpoint, onComplete } = opts

  // Phase 1: 0-200ms outdoor markers fade + fog up (并行)
  setOutdoorMarkerOpacity?.(0)
  setFogOpacity?.(0.85)
  await _wait(ENTER_FADE)

  // Phase 2: midpoint — mount indoor (调用方应已 preload 图片, mount 时图立刻完整显示)
  await onMidpoint?.()
  await _raf()  // 让 Vue patch + 浏览器 paint
  await _wait(ENTER_TAIL)

  await onComplete?.()
}

/**
 * @param {Object} opts
 * @param {function} opts.setFogOpacity
 * @param {function} opts.setOutdoorMarkerOpacity
 * @param {function} opts.onMidpoint                 unmount indoor 容器
 * @param {function} opts.onComplete
 *
 * 注: 不再接受 originalView, outdoor 视野从未被修改, 无需复位.
 */
export async function exitIndoorWithTransition(opts) {
  const { setFogOpacity, setOutdoorMarkerOpacity, onMidpoint, onComplete } = opts

  // Phase 1: 浮窗 out (由调用方在 onMidpoint 前自行 slide-out, 此处只等)
  await _wait(EXIT_FADE_OUT)

  // Phase 2: indoor unmount
  await onMidpoint?.()
  await _raf()

  // Phase 3: fog 散 + outdoor markers 复现 (并行, 时长由 CSS transition 控制)
  setFogOpacity?.(0)
  setOutdoorMarkerOpacity?.(1)
  await _wait(EXIT_FADE_IN)

  await onComplete?.()
}

export const TRANSITION_TIMING = {
  ENTER_TOTAL: ENTER_FADE + ENTER_TAIL,
  EXIT_TOTAL: EXIT_FADE_OUT + EXIT_FADE_IN,
}
