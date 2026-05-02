// floor-coords.js — T11 楼层标定专用 CSS transform 坐标工具
//
// 米/像素/百分比换算遵循 coords.js v1 契约, 不在此文件重复.
// 这里只处理 CSS transform 层 (translate + scale) — T11 独立 <img>
// 画布的拖拽/缩放/平移交互, 与 AMap bbox 体系完全解耦.
//
// 4 个空间:
//   meters     [mx, my]  DB indoor_pos_x/y, 米
//   imagePx    {px, py}  楼层图原图像素 (origin=图左上)
//   container  {cx, cy}  T11 画布容器坐标 (origin=容器左上, 不含 transform)
//   screen     {sx, sy}  viewport (event.clientX/Y)
//
// CSS transform 应用在 .canvas-stage 内层:
//   stage style = `translate(${tx}px, ${ty}px) scale(${scale})`
//   container_x = imagePx_x * scale + tx
//   container_y = imagePx_y * scale + ty

// ── 图像像素 ↔ 容器坐标 (CSS transform 应用 / 反向) ──
export function imagePxToContainer(px, py, transform) {
  return {
    cx: px * transform.scale + transform.tx,
    cy: py * transform.scale + transform.ty,
  }
}

export function containerToImagePx(cx, cy, transform) {
  if (!transform.scale) return { px: 0, py: 0 }
  return {
    px: (cx - transform.tx) / transform.scale,
    py: (cy - transform.ty) / transform.scale,
  }
}

// ── 屏幕 → 容器 (减 canvasRect) ──
export function screenToContainer(clientX, clientY, canvasRect) {
  return { cx: clientX - canvasRect.left, cy: clientY - canvasRect.top }
}

// ── 一站式: 屏幕 → 米 (拖拽落点核心) ──
export function screenToMeters(clientX, clientY, canvasRect, transform, floor) {
  if (!floor || !floor.scale || floor.scale <= 0) return null
  const { cx, cy } = screenToContainer(clientX, clientY, canvasRect)
  const { px, py } = containerToImagePx(cx, cy, transform)
  return { mx: px / floor.scale, my: py / floor.scale }
}

// ── 一站式: 米 → 容器 (marker DOM 定位用) ──
export function metersToContainer(mx, my, transform, floor) {
  if (!floor || !floor.scale || floor.scale <= 0) return null
  const px = mx * floor.scale
  const py = my * floor.scale
  return imagePxToContainer(px, py, transform)
}

// ── 初始 fit-to-container (大小图自适应) ──
export function fitTransform(containerW, containerH, imageW, imageH, padding = 0.95) {
  if (!imageW || !imageH || !containerW || !containerH) {
    return { scale: 1, tx: 0, ty: 0 }
  }
  const scale = Math.min(containerW / imageW, containerH / imageH) * padding
  return {
    scale,
    tx: (containerW - imageW * scale) / 2,
    ty: (containerH - imageH * scale) / 2,
  }
}

// ── 滚轮缩放: 鼠标位置作为锚点 ──
// pivotCx/pivotCy 是容器坐标 (调用方需先 screenToContainer 转换)
export function zoomAtPoint(transform, pivotCx, pivotCy, factor, minScale = 0.1, maxScale = 8.0) {
  const newScale = Math.max(minScale, Math.min(maxScale, transform.scale * factor))
  const actualFactor = newScale / transform.scale
  return {
    scale: newScale,
    tx: pivotCx - (pivotCx - transform.tx) * actualFactor,
    ty: pivotCy - (pivotCy - transform.ty) * actualFactor,
  }
}

// ── 自检: 反变换 + 缩放锚点不偏移 (开发期手测) ──
export function _selfCheck() {
  const t = { scale: 0.5, tx: 100, ty: 50 }
  // 1. transform 正反变换
  const { cx, cy } = imagePxToContainer(200, 300, t)
  const back = containerToImagePx(cx, cy, t)
  const okInverse = Math.abs(back.px - 200) < 0.01 && Math.abs(back.py - 300) < 0.01
  // 2. 缩放锚点不偏移 (pivot 在缩放前后容器坐标相同)
  const pivotImage = { px: 150, py: 75 }
  const beforeZoom = imagePxToContainer(pivotImage.px, pivotImage.py, t)
  const zoomed = zoomAtPoint(t, beforeZoom.cx, beforeZoom.cy, 1.5)
  const afterZoom = imagePxToContainer(pivotImage.px, pivotImage.py, zoomed)
  const okPivot = Math.abs(afterZoom.cx - beforeZoom.cx) < 0.01
              && Math.abs(afterZoom.cy - beforeZoom.cy) < 0.01
  return { transform_inverse: okInverse, zoom_pivot: okPivot }
}
