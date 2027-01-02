import * as T from 'three'
// Episode 02 gait: Episode 1's arc-length walker (walk.js) with Ep2 routes.
// Arc length, not elapsed time, drives each half-stride. Ease only at stops,
// keeping a continuous tangent and constant speed between path waypoints.
const heroRoutes = [
  // Herobrine walks in from the left foreground to the generator.
  [
    9,
    14.5,
    [
      [-2.6, 2.2],
      [-1.75, 0.7],
      [-1.35, -0.35],
    ],
    6,
  ],
  // Together to the frozen lake as the storm breaks.
  [
    40.5,
    48,
    [
      [-1.35, -0.35],
      [-2.6, -4.5],
      [-4.0, -9.0],
      [-4.7, -11.9],
    ],
    16,
  ],
  // The run back to the lean-to shelter by the campfire.
  [
    62,
    69.5,
    [
      [-4.7, -11.9],
      [-2.8, -12.6],
      [0.2, -10.2],
      [2.0, -8.0],
      [2.05, -6.85],
    ],
    12,
  ],
]
const steveRoutes = [
  // Stationary at the generator for the POV opening.
  [
    0,
    41,
    [
      [0, 2.45],
      [0.01, 2.44],
    ],
    1,
  ],
  [
    41,
    48.5,
    [
      [0.01, 2.44],
      [-1.2, 0.6],
      [-2.5, -4.2],
      [-3.7, -8.8],
      [-4.05, -10.9],
    ],
    16,
  ],
  [
    62.5,
    70,
    [
      [-4.05, -10.9],
      [-2.4, -12.2],
      [0.4, -10.0],
      [2.6, -8.2],
      [3.35, -6.85],
    ],
    13,
  ],
]
function makeGait(routes) {
  const paths = routes.map(([a, b, points, steps]) => ({
    a,
    b,
    steps,
    path: new T.CatmullRomCurve3(
      points.map(([x, z]) => new T.Vector3(x, 0, z)),
    ),
  }))
  return (t) => {
    const { a, b, path, steps } = paths.find((r) => t <= r.b) || paths.at(-1)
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
}
export const gaitH = makeGait(heroRoutes)
export const gaitS = makeGait(steveRoutes)
