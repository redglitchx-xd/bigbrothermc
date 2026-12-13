import * as T from 'three'
// Arc length, not elapsed time, drives each half-stride. Ease only at stops,
// keeping a continuous tangent and constant speed between path waypoints.
const routes = [
  [
    10,
    12,
    [
      [0.1, 7],
      [0.1, 5.05],
    ],
    3,
  ],
  [
    17,
    25,
    [
      [0.1, 5.05],
      [2.1, 3.6],
      [3.25, 1.2],
      [3, -1.2],
      [1.8, -2],
      [-0.92, -2.05],
    ],
    16,
  ],
  [
    29,
    32,
    [
      [-0.92, -2.05],
      [0.6, -1.87],
    ],
    3,
  ],
  [
    34.41,
    35.77,
    [
      [0.6, -1.87],
      [0, -1.82],
    ],
    2,
  ],
  [
    51.38,
    52.44,
    [
      [0, -1.82],
      [0.81, -1.87],
    ],
    2,
  ],
  [
    54.72,
    56.99,
    [
      [0.81, -1.87],
      [-1.42, -1.87],
    ],
    4,
  ],
].map(([a, b, points, steps]) => ({
  a,
  b,
  steps,
  path: new T.CatmullRomCurve3(points.map(([x, z]) => new T.Vector3(x, 0, z))),
}))
export function gait(t) {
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
    heading: Math.atan2(dir.x, dir.z),
    lift: 0.042 * Math.sin(phase) ** 2,
  }
}
