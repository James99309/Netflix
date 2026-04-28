// 室内地图坐标系换算契约 v1 (refactor/coords-v1)
//
// 三个存储坐标系:
//   ① 经纬度:   area.center_*, area.bounds_*  (本 utils 不涉及, amap SDK 直处理)
//   ② 图纸像素: floor.align_anchor / pivot_anchor / crop_polygon / ruler_data
//               单位=px, 原点=图纸左上, X 向右增, Y 向下增
//   ③ 物理米:   device.indoor_pos_x/y / personnel.indoor_pos_x/y / patrol.indoor_pos_x/y / beacon.anchor_x/y
//               单位=米, 原点=楼层图纸左上, X 向右增, Y 向下增
//
// 桥: floor.scale (单位 px/m). 米 × scale = 像素; 像素 / scale = 米.
//
// 渲染中转 (不存储, 仅运行时):
//   amap container px - 由 map.lngLatToContainer 出口, 用完即丢
//   图纸百分比 (0~100) - CSS left%/top% / clip-path 输出, 用完即丢
//
// !!! 禁止再出现 indoor_pos[0] / 100 这种魔数. 全栈唯一入口走本文件函数.

// ───────── 单维度换算 (核心) ─────────

export function imgPxToMeters(px, scale) {
  if (!scale || scale <= 0) return null
  return px / scale
}

export function metersToImgPx(m, scale) {
  if (!scale || scale <= 0) return null
  return m * scale
}

// 图纸像素 → 图纸百分比 (0~100). 用于 CSS left%/top%.
export function imgPxToImgPct(px, imgDim) {
  if (!imgDim || imgDim <= 0) return 0
  return (px / imgDim) * 100
}

// 图纸百分比 → 图纸像素.
export function imgPctToImgPx(pct, imgDim) {
  if (!imgDim || imgDim <= 0) return 0
  return (pct / 100) * imgDim
}

// ───────── 复合: 米点 → 图纸像素点 ─────────

// 米点 [mx, my] → 图纸像素点 {x, y}. floor 必须有 scale 且 > 0; 否则返回 null.
export function metersPointToImgPx(point_m, floor) {
  if (!floor || !floor.scale || floor.scale <= 0) return null
  return {
    x: point_m[0] * floor.scale,
    y: point_m[1] * floor.scale,
  }
}

// ───────── 复合: 米点 → 图纸百分比 (CSS 渲染主用) ─────────

// 米点 [mx, my] + floor → {left%, top%}. floor 必须有 scale + image_width + image_height.
export function metersPointToImgPct(point_m, floor) {
  if (!floor || !floor.scale || floor.scale <= 0) return null
  if (!floor.image_width || !floor.image_height) return null
  const px = metersPointToImgPx(point_m, floor)
  return {
    left: imgPxToImgPct(px.x, floor.image_width),
    top:  imgPxToImgPct(px.y, floor.image_height),
  }
}

// 图纸像素点 → 图纸百分比. 用于 align_anchor / crop_polygon 等图纸标记类字段渲染.
export function imgPxPointToImgPct(point_px, floor) {
  if (!floor || !floor.image_width || !floor.image_height) return null
  const x = Array.isArray(point_px) ? point_px[0] : point_px.x
  const y = Array.isArray(point_px) ? point_px[1] : point_px.y
  return {
    left: imgPxToImgPct(x, floor.image_width),
    top:  imgPxToImgPct(y, floor.image_height),
  }
}

// ───────── 渲染管道终点: 图纸百分比 → amap container px (含 rotate) ─────────

// pct: { left, top } 0~100, 图纸百分比
// bbox: { swPx: {x, y}, nePx: {x, y} } 楼层 sw/ne 用 amap.lngLatToContainer 投影后的容器像素
//       sw=西南角(图纸左下), ne=东北角(图纸右上). 注意: 图纸 top 对应北 (ne 的 y), 图纸 bottom 对应南 (sw 的 y)
// rotate: 图纸顺时针旋转角 (deg). marker 必须围绕 bbox 中心同步旋转.
export function imgPctToContainerPx(pct, bbox, rotate = 0) {
  if (!bbox || !bbox.swPx || !bbox.nePx) return null
  const { swPx, nePx } = bbox
  const x0 = swPx.x + (nePx.x - swPx.x) * (pct.left / 100)
  const y0 = nePx.y + (swPx.y - nePx.y) * (pct.top  / 100)
  if (!rotate) return { x: x0, y: y0 }
  const cx = (swPx.x + nePx.x) / 2
  const cy = (swPx.y + nePx.y) / 2
  const rad = (rotate * Math.PI) / 180
  const cos = Math.cos(rad)
  const sin = Math.sin(rad)
  const dx = x0 - cx
  const dy = y0 - cy
  return {
    x: cx + dx * cos - dy * sin,
    y: cy + dx * sin + dy * cos,
  }
}

// ───────── 渲染管道全段: 米点 → amap container px ─────────

// 米点 + floor + bbox + rotate → amap container px. 设备/人员/巡检主入口.
export function metersPointToContainerPx(point_m, floor, bbox, rotate = 0) {
  const pct = metersPointToImgPct(point_m, floor)
  if (!pct) return null
  return imgPctToContainerPx(pct, bbox, rotate)
}

// 图纸像素点 + floor + bbox + rotate → amap container px. 用于 align_anchor / crop_polygon 等.
export function imgPxPointToContainerPx(point_px, floor, bbox, rotate = 0) {
  const pct = imgPxPointToImgPct(point_px, floor)
  if (!pct) return null
  return imgPctToContainerPx(pct, bbox, rotate)
}

// ───────── 反向: amap 屏幕点击 → 米点 (设备标定时用) ─────────

// 容器 px 点 + bbox + rotate → 图纸百分比 {left, top}. 反向投影, 含 rotate 反转.
export function containerPxToImgPct(point_px, bbox, rotate = 0) {
  if (!bbox || !bbox.swPx || !bbox.nePx) return null
  const { swPx, nePx } = bbox
  let x = point_px.x
  let y = point_px.y
  if (rotate) {
    const cx = (swPx.x + nePx.x) / 2
    const cy = (swPx.y + nePx.y) / 2
    const rad = (-rotate * Math.PI) / 180
    const cos = Math.cos(rad)
    const sin = Math.sin(rad)
    const dx = x - cx
    const dy = y - cy
    x = cx + dx * cos - dy * sin
    y = cy + dx * sin + dy * cos
  }
  const wPx = nePx.x - swPx.x
  const hPx = swPx.y - nePx.y
  if (!wPx || !hPx) return null
  return {
    left: ((x - swPx.x) / wPx) * 100,
    top:  ((y - nePx.y) / hPx) * 100,
  }
}

// 容器 px 点 → 米点. 设备标定 (用户点击屏幕指定设备位置) 主入口.
export function containerPxToMeters(point_px, floor, bbox, rotate = 0) {
  if (!floor || !floor.scale || floor.scale <= 0) return null
  if (!floor.image_width || !floor.image_height) return null
  const pct = containerPxToImgPct(point_px, bbox, rotate)
  if (!pct) return null
  const px_x = imgPctToImgPx(pct.left, floor.image_width)
  const px_y = imgPctToImgPx(pct.top,  floor.image_height)
  return {
    x: px_x / floor.scale,
    y: px_y / floor.scale,
  }
}
