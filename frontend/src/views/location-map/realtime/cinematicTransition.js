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
// 2026-06-01: 镜头拉近 (CSS scale 假动作) — #1 双击 / #2 缩放阈值 进入用
//   时长加长 (足以并行预加载室内图): scale 动画跑 DIVE_MS, midpoint 再 await preload 才挂载.
const DIVE_MS = 900       // 拉近时长 (与 setMapScale transition 一致); 加长到肉眼可见 + 覆盖预加载
const DIVE_SCALE = 2.6    // 拉近峰值缩放
const DIVE_TAIL = 60      // mount 后停留让 paint 完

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
 * 镜头拉近进入 (CSS scale 假动作) — #1 双击 / #2 缩放阈值 用.
 * 把 outdoor 地图画面朝目标点放大 + 雾化升起, 峰值挂载 indoor, 再瞬时复位 scale (被全白雾遮住, 看不到回弹).
 * 不触发高德 zoom/瓦片重载, 因此无"加载中"卡顿.
 *
 * @param {Object} opts
 * @param {function} opts.setFogOpacity
 * @param {function} opts.setOutdoorMarkerOpacity
 * @param {function} opts.setMapScale            (originPx|null, scale) — originPx={x,y} 带 transition 放大; null 瞬时复位
 * @param {{x:number,y:number}|null} opts.originPx 拉近中心 (屏幕像素)
 * @param {function} opts.onMidpoint             midpoint 时调用, 应在此 mount indoor 容器
 * @param {function} opts.onComplete
 */
export async function enterIndoorWithZoomDive(opts) {
  const { setFogOpacity, setOutdoorMarkerOpacity, setMapScale, originPx, onMidpoint, onComplete } = opts

  // 基线: 瞬时设 origin + scale 1 (无 transition), 给随后放大做干净起点
  setMapScale?.(originPx, 1, 0)
  await _raf()

  // 拉近 (DIVE_MS 平滑) + 雾起 + markers 淡出 (并行)
  setOutdoorMarkerOpacity?.(0)
  setFogOpacity?.(0.92)
  setMapScale?.(originPx, DIVE_SCALE, DIVE_MS)
  await _wait(DIVE_MS)

  // midpoint: 全白雾已遮住, 挂 indoor (调用方在此 await 预加载, 确保室内图已就绪)
  await onMidpoint?.()
  await _raf()
  await _wait(DIVE_TAIL)

  // 瞬时复位 map scale (被雾遮住看不到回弹)
  setMapScale?.(null, 1, 0)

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
