// curve.js -- Catmull-Rom spline helpers for patrol route editor.
// A control-point list P = [A, ...waypoints, B] (>=2 points). Pure functions, no deps.

// Catmull-Rom -> sampled point list (outdoor AMap polyline). pts: [[x,y],...] -> [[x,y],...]
export function sampleSpline(pts, perSeg = 16) {
  if (!pts || pts.length < 2) return pts ? [...pts] : []
  if (pts.length === 2) return [pts[0], pts[1]]
  const out = []
  const P = pts
  for (let i = 0; i < P.length - 1; i++) {
    const p0 = P[i - 1] || P[i]
    const p1 = P[i]
    const p2 = P[i + 1]
    const p3 = P[i + 2] || P[i + 1]
    for (let t = 0; t < perSeg; t++) {
      out.push(_cr(p0, p1, p2, p3, t / perSeg))
    }
  }
  out.push(P[P.length - 1])
  return out
}

// Catmull-Rom -> SVG path d (indoor SVG). scale: world->px. Returns "M.. C.." string
export function splinePathD(pts, scale = 1) {
  if (!pts || pts.length < 2) return ''
  const P = pts.map(p => [p[0] * scale, p[1] * scale])
  if (P.length === 2) return `M ${P[0][0]},${P[0][1]} L ${P[1][0]},${P[1][1]}`
  let d = `M ${P[0][0]},${P[0][1]}`
  for (let i = 0; i < P.length - 1; i++) {
    const p0 = P[i - 1] || P[i], p1 = P[i], p2 = P[i + 1], p3 = P[i + 2] || P[i + 1]
    const c1 = [p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6]
    const c2 = [p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6]
    d += ` C ${c1[0]},${c1[1]} ${c2[0]},${c2[1]} ${p2[0]},${p2[1]}`
  }
  return d
}

function _cr(p0, p1, p2, p3, t) {
  const t2 = t * t, t3 = t2 * t
  const f = (a, b, c, d) =>
    0.5 * ((2 * b) + (-a + c) * t + (2 * a - 5 * b + 4 * c - d) * t2 + (-a + 3 * b - 3 * c + d) * t3)
  return [f(p0[0], p1[0], p2[0], p3[0]), f(p0[1], p1[1], p2[1], p3[1])]
}
