/**
 * trajectoryEvents.js — 从一条轨迹的 points + stops 提取"关键变化节点"事件.
 * 供 TrajectoryPlayer 多轨时间轴标注用. 纯逻辑, 无 Vue/AMap 依赖 (可 node 直跑).
 *
 * 事件类型:
 *   enter_indoor  outdoor → indoor
 *   exit_indoor   indoor → outdoor
 *   floor_change  indoor 内同区域 floor_id 变
 *   area_change   indoor 内 area_id 变
 *   stop          来自 trajectory.stops (停留点)
 *
 * @typedef {{ ts:number, type:string, label:string, areaId?:number, floorId?:number }} TrajectoryEvent
 */

function toMs(ts) {
  const n = new Date(ts).getTime()
  return Number.isFinite(n) ? n : 0
}

/** 秒 → 人类可读时长 ("30秒" / "1分30秒" / "1小时2分") */
export function fmtDuration(sec) {
  const s = Math.max(0, Math.floor(Number(sec) || 0))
  if (s < 60) return `${s}秒`
  if (s < 3600) {
    const m = Math.floor(s / 60)
    const r = s % 60
    return r ? `${m}分${r}秒` : `${m}分`
  }
  const h = Math.floor(s / 3600)
  const m = Math.floor((s % 3600) / 60)
  return m ? `${h}小时${m}分` : `${h}小时`
}

/**
 * @param {{ points?:Array, stops?:Array }} trajectory
 * @returns {TrajectoryEvent[]}  按 ts 升序
 */
export function deriveTrajectoryEvents(trajectory) {
  const out = []
  const points = Array.isArray(trajectory?.points) ? trajectory.points : []
  const stops = Array.isArray(trajectory?.stops) ? trajectory.stops : []

  for (let i = 1; i < points.length; i++) {
    const prev = points[i - 1]
    const cur = points[i]
    if (!prev || !cur) continue
    const ts = toMs(cur.ts)

    // outdoor → indoor
    if (prev.mode === 'outdoor' && cur.mode === 'indoor' && cur.indoor) {
      out.push({
        ts, type: 'enter_indoor',
        label: `进入 ${cur.indoor.area_name || '区域'} ${cur.indoor.floor_label || ''}`.trim(),
        areaId: cur.indoor.area_id, floorId: cur.indoor.floor_id,
      })
      continue
    }
    // indoor → outdoor
    if (prev.mode === 'indoor' && cur.mode === 'outdoor' && prev.indoor) {
      out.push({
        ts, type: 'exit_indoor',
        label: `离开 ${prev.indoor.area_name || '区域'}`,
        areaId: prev.indoor.area_id,
      })
      continue
    }
    // indoor → indoor
    if (prev.mode === 'indoor' && cur.mode === 'indoor' && prev.indoor && cur.indoor) {
      if (cur.indoor.area_id !== prev.indoor.area_id) {
        out.push({
          ts, type: 'area_change',
          label: `进入 ${cur.indoor.area_name || '区域'}`,
          areaId: cur.indoor.area_id, floorId: cur.indoor.floor_id,
        })
      } else if (cur.indoor.floor_id !== prev.indoor.floor_id) {
        out.push({
          ts, type: 'floor_change',
          label: `${cur.indoor.area_name || '区域'} ${prev.indoor.floor_label || ''}→${cur.indoor.floor_label || ''}`,
          areaId: cur.indoor.area_id, floorId: cur.indoor.floor_id,
        })
      }
    }
  }

  for (const st of stops) {
    if (!st) continue
    out.push({
      ts: toMs(st.start_ts),
      type: 'stop',
      label: `停留 ${fmtDuration(st.duration_s)}`,
      areaId: st.indoor?.area_id,
      floorId: st.indoor?.floor_id,
    })
  }

  out.sort((a, b) => a.ts - b.ts)
  return out
}
