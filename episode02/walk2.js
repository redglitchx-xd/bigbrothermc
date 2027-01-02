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
  // Together to the frozen lake as the storm breaks; he steps onto the ice,
  // deeper than Steve, who stops behind him on the shore side.
  [
    40.5,
    48,
    [
      [-1.35, -0.35],
      [-2.6, -4.5],
      [-4.0, -9.0],
      [-4.55, -12.6],
      [-4.85, -14.6],
    ],
    15,
  ],
  // The storm run up the mountain path to Herobrine's house, in the door,
  // to his stool by the fireplace.
  [
    62,
    74,
    [
      [-4.85, -14.6],
      [-6.8, -15.6],
      [-9.2, -18.0],
      [-11.2, -18.6],
      [-12.4, -19.2],
      [-12.5, -20.2],
      [-13.85, -21.9],
    ],
    16,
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
  // Onto the lake ice behind Herobrine, where his reflection waits.
  [
    41,
    48.5,
    [
      [0.01, 2.44],
      [-1.2, 0.6],
      [-2.5, -4.2],
      [-3.7, -8.8],
      [-4.15, -11.6],
      [-4.25, -12.55],
    ],
    16,
  ],
  // The run up the mountain, through the door, to his stool at the table.
  [
    63.5,
    75.5,
    [
      [-4.25, -12.55],
      [-6.0, -15.2],
      [-8.6, -17.6],
      [-10.8, -17.9],
      [-12.3, -18.7],
      [-12.5, -19.8],
      [-12.45, -20.8],
      [-11.75, -21.9],
    ],
    16,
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
