import * as T from 'three'
// Episode 2 gait: Episode 1's arc-length walker (walk.js) generalized to any
// route table. Arc length, not elapsed time, drives each half-stride; easing
// happens only at stops, keeping one continuous tangent and constant speed
// between waypoints. The same timeline is sampled on every seek.
export function makeGait(routesRaw) {
  const routes = routesRaw.map(([a, b, points, steps]) => {
    const path = new T.CatmullRomCurve3(points.map(([x, z]) => new T.Vector3(x, 0, z)))
    const length = path.getLength()
    return { a, b, path, length, steps: steps || Math.max(2, Math.round(length / 1.1)) }
  })
  return function gait(t) {
    const { a, b, path, steps } = routes.find((r) => t <= r.b) || routes.at(-1)
    const u = T.MathUtils.clamp((t - a) / (b - a), 0, 1),
      d = Math.min(0.22, 0.42 / (b - a))
    const p =
      (u < d
        ? (u * u) / (2 * d)
        : u > 1 - d
          ? 1 - d - (1 - u) ** 2 / (2 * d)
          : u - d / 2) /
      (1 - d)
    const { x, z } = path.getPointAt(p),
      dir = path.getTangentAt(p)
    const phase = p * steps * Math.PI,
      amplitude = path.getLength() / steps / 1.5
    // A rounded triangle slows the foot at toe-off and keeps its ground
    // speed close to the inverse root speed through the stance phase.
    const stride =
      (amplitude * Math.asin(0.96 * Math.sin(phase))) / Math.asin(0.96)
    const swingFoot =
      -Math.cos(phase) * Math.min(1, p * steps * 2, (1 - p) * steps * 2)
    return {
      x,
      z,
      stride,
      swingFoot,
      moving: u > 0 && u < 1,
      heading: Math.atan2(dir.x, dir.z),
      lift: 0.042 * Math.sin(phase) ** 2,
    }
  }
}

// Smoothstep-interpolated position track used for short repositioning moves
// (digging stances, steps into the shelter). Phase is arc length travelled,
// so a seek never depends on previously drawn frames.
export function makeTrack(list) {
  // list: [[t, x, z], ...] sorted by t
  const segLen = []
  let total = 0
  for (let i = 1; i < list.length; i++) {
    const l = Math.hypot(list[i][1] - list[i - 1][1], list[i][2] - list[i - 1][2])
    segLen.push(l)
    total += l
  }
  const smooth = (x) => {
    x = Math.max(0, Math.min(1, x))
    return x * x * (3 - 2 * x)
  }
  return function track(t) {
    if (t <= list[0][0]) return { x: list[0][1], z: list[0][2], phase: 0, moving: false }
    let travelled = 0
    for (let i = 1; i < list.length; i++) {
      const [t1, x1, z1] = list[i],
        [t0, x0, z0] = list[i - 1]
      if (t <= t1) {
        const u = smooth((t - t0) / (t1 - t0)),
          travelledHere = travelled + segLen[i - 1] * u
        const phase = (travelledHere / 1.1) * Math.PI
        return {
          x: x0 + (x1 - x0) * u,
          z: z0 + (z1 - z0) * u,
          phase,
          stride:
            ((0.42 * Math.asin(0.96 * Math.sin(phase))) / Math.asin(0.96)) *
            Math.min(1, segLen[i - 1] / 0.3),
          moving: segLen[i - 1] > 0.01 && t > t0 && t < t1,
        }
      }
      travelled += segLen[i - 1]
    }
    const last = list.at(-1)
    return { x: last[1], z: last[2], phase: (total / 1.1) * Math.PI, stride: 0, moving: false }
  }
}
