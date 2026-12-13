import * as T from 'three'
const canvas = document.querySelector('canvas'),
  renderer = new T.WebGLRenderer({
    canvas,
    antialias: false,
    preserveDrawingBuffer: true,
  })
const scene = new T.Scene(),
  camera = new T.PerspectiveCamera(62, 16 / 9, 0.02, 85)
scene.add(camera)
const { sin, cos, PI } = Math,
  clamp = (x) => Math.max(0, Math.min(1, x)),
  smooth = (x) => clamp(x) ** 2 * (3 - 2 * clamp(x))
const ramp = (t, a, b) => smooth((t - a) / (b - a)),
  pulse = (t, a, b, d = 0.35) => ramp(t, a, a + d) - ramp(t, b, b + d)
function keys(t, list) {
  let prev = list[0]
  for (const k of list.slice(1)) {
    if (t <= k[0]) return prev[1] + (k[1] - prev[1]) * ramp(t, prev[0], k[0])
    prev = k
  }
  return prev[1]
}
let seed = 276
const rand = () => (seed = (seed * 16807) % 2147483647) / 2147483647
const cube = new T.BoxGeometry(),
  plane = new T.PlaneGeometry()
function mesh(geo, mat, x, y, z, parent = scene) {
  const m = new T.Mesh(geo, mat)
  m.position.set(x, y, z)
  parent.add(m)
  return m
}
function box(mat, x, y, z, w = 1, h = 1, d = 1, parent) {
  let m = mesh(cube, mat, x, y, z, parent)
  m.scale.set(w, h, d)
  return m
}
const flat = (color) => new T.MeshBasicMaterial({ color }),
  lit = (map, color = 0xffffff, opts = {}) =>
    new T.MeshLambertMaterial({ map, color, ...opts })
const tex = {},
  loader = new T.TextureLoader()
await Promise.all(
  'iron_pickaxe water_bucket lava_bucket Steve herobrine grass_block_top grass_block_side grass_block_side_overlay dirt stone cobblestone oak_log oak_log_top oak_leaves oak_planks short_grass poppy dandelion cornflower water_still lava_still destroy_stage_4 destroy_stage_8'
    .split(' ')
    .map(async (n) => {
      const m = (tex[n] = await loader.loadAsync('textures/' + n + '.png'))
      m.colorSpace = T.SRGBColorSpace
      m.magFilter = m.minFilter = T.NearestFilter
      m.generateMipmaps = false
    }),
)
const grass = lit(tex.grass_block_top, 0x97d855),
  leaf = lit(tex.oak_leaves, 0x76bd43, { alphaTest: 0.4 }),
  dirt = lit(tex.dirt),
  stone = lit(tex.stone),
  wood = lit(tex.oak_planks),
  log = lit(tex.oak_log),
  end = lit(tex.oak_log_top),
  cobble = lit(tex.cobblestone)
const side = lit(tex.grass_block_side),
  fringe = lit(tex.grass_block_side_overlay, 0x97d855, {
    alphaTest: 0.5,
    polygonOffset: true,
    polygonOffsetFactor: -1,
    polygonOffsetUnits: -1,
  })
scene.background = new T.Color(0x86caff)
scene.fog = new T.FogExp2(0xcae6ff, 0.042)
scene.add(
  new T.AmbientLight(0xfff4ef, 0.3),
  new T.HemisphereLight(0xe3f4ff, 0xffd0ac, 1.32),
)
const sun = new T.DirectionalLight(0xffedc0, 2.62)
sun.position.set(-8, 13, 5)
scene.add(sun)
renderer.shadowMap.enabled = true
renderer.shadowMap.type = T.BasicShadowMap
renderer.shadowMap.autoUpdate = false
renderer.shadowMap.needsUpdate = true
sun.castShadow = true
Object.assign(sun.shadow.camera, {
  left: -12,
  right: 12,
  bottom: -12,
  top: 12,
  near: 0.1,
  far: 40,
})
sun.shadow.mapSize.set(1024, 1024)
sun.shadow.normalBias = 0.024
sun.shadow.bias = -0.00035
// Batch exposed voxel faces by material. A second layer supplies biome-tinted grass edges.
const batches = new Map(),
  dummy = new T.Object3D()
function face(mat, x, y, z, ry = 0, rx = 0) {
  if (!batches.has(mat)) batches.set(mat, [])
  dummy.position.set(x, y, z)
  dummy.rotation.set(rx, ry, 0)
  dummy.updateMatrix()
  batches.get(mat).push(dummy.matrix.clone())
}
const height = (x, z) =>
  Math.floor(
    Math.max(0, Math.hypot(x, z) - 6) *
      (0.29 + 0.14 * sin(x * 0.65) + 0.1 * cos(z * 0.93)),
  )
const plants = ['short_grass', 'poppy', 'dandelion', 'cornflower'].map((n, i) =>
  lit(tex[n], i ? 0xffffff : 0x94d858, { alphaTest: 0.45, side: T.DoubleSide }),
)
const dirs = [
    [0, 1],
    [1, 0],
    [0, -1],
    [-1, 0],
  ],
  trees = []
for (let x = -13; x <= 13; x++)
  for (let z = -13; z <= 13; z++) {
    const y = height(x, z),
      r = Math.hypot(x, z)
    if (z === 0 && x >= -2 && x <= 1) continue
    face(y > 4 ? stone : grass, x, y, z, 0, -PI / 2)
    for (const [i, [dx, dz]] of dirs.entries())
      for (let h = height(x + dx, z + dz); h < y; h++) {
        let args = [x + dx * 0.5, h + 0.5, z + dz * 0.5, (i * PI) / 2]
        face(y > 3 ? stone : h === y - 1 ? side : dirt, ...args)
        if (h === y - 1 && y <= 3) face(fringe, ...args)
      }
    if (
      r > 6 &&
      rand() < 0.064 &&
      trees.every(([a, b]) => Math.hypot(x - a, z - b) > 3.6)
    )
      trees.push([x, y, z])
    else if (r > 4.1 && !(Math.abs(x) < 1.5 && z > 0) && rand() < 0.32) {
      const p = plants[rand() < 0.73 ? 0 : 1 + Math.floor(rand() * 3)]
      face(p, x, y + 0.5, z, 0.78)
      face(p, x, y + 0.5, z, -0.78)
    }
  }
for (let [x, y, z] of trees) {
  let h = 4 + Math.floor(rand() * 3)
  for (let i = 0; i < h; i++)
    dirs.forEach(([dx, dz], j) =>
      face(log, x + 0.5 * dx, y + i + 0.5, z + 0.5 * dz, (j * PI) / 2),
    )
  face(end, x, y + h, z, 0, -PI / 2)
  const inside = (a, b, c) =>
    b >= -1 &&
    b <= 2 &&
    Math.max(Math.abs(a), Math.abs(c)) <= (b > 0 ? 1 : 2) &&
    Math.abs(a) + Math.abs(c) <= (b === 2 ? 1 : 3)
  for (let a = -2; a <= 2; a++)
    for (let b = -1; b <= 2; b++)
      for (let c = -2; c <= 2; c++)
        if (inside(a, b, c)) {
          let xx = x + a,
            yy = y + h + b + 0.5,
            zz = z + c
          dirs.forEach(([dx, dz], i) => {
            if (!inside(a + dx, b, c + dz))
              face(leaf, xx + 0.5 * dx, yy, zz + 0.5 * dz, (i * PI) / 2)
          })
          if (!inside(a, b + 1, c)) face(leaf, xx, yy + 0.5, zz, 0, -PI / 2)
          if (!inside(a, b - 1, c)) face(leaf, xx, yy - 0.5, zz, 0, PI / 2)
        }
}
let foliage
for (let [mat, ms] of batches) {
  let obj = new T.InstancedMesh(plane, mat, ms.length)
  ms.forEach((m, i) => obj.setMatrixAt(i, m))
  scene.add(obj)
  obj.receiveShadow = mat === grass
  obj.castShadow = mat === leaf || mat === log || mat === side
  if (mat === leaf) foliage = obj
}
const clouds = Array.from({ length: 12 }, () =>
  box(
    flat(0xffffff),
    rand() * 80 - 40,
    9 + rand() * 4,
    rand() * 80 - 40,
    4 + rand() * 9,
    0.7,
    2 + rand() * 4,
  ),
)
// Recessed channel, with a deeper drain immediately downstream of the water.
for (let x = -2; x <= 1; x++) {
  for (let z of [-1, 1]) box(dirt, x, -0.501, z)
  box(stone, x, x === -1 ? -2.5 : -1.5, 0)
}
for (let x of [-3, 2]) box(dirt, x, -0.501, 0)
for (let x of [-3, 2])
  for (let z of [-1, 1])
    box([log, log, end, end, log, log], x, 0.24, z, 1, 0.48, 1).castShadow =
      true
const mistakes = [box(wood, -1, -0.5, 0), box(wood, 0, -0.5, 0)],
  rim = [-2, -1, 0, 1].map((x) => box(wood, x, 0.12, -1, 1, 0.24, 1))
const waterMat = lit(tex.water_still, 0x489fff, {
    transparent: true,
    emissive: 0x0f4089,
    opacity: 0.91,
  }),
  lavaMat = lit(tex.lava_still, 0xffd3ab, {
    emissive: 0xff6108,
    emissiveMap: tex.lava_still,
  })
const water = box(waterMat, -2, -0.55, 0),
  flow = box(waterMat, -1, -1, 0),
  lava = box(lavaMat, 1, -0.55, 0),
  tongue = box(lavaMat, 0.48, -0.62, 0),
  rock = box(cobble, 0, -0.5, 0)
const cracks = [4, 8].map((i) =>
  box(
    new T.MeshBasicMaterial({
      map: tex['destroy_stage_' + i],
      alphaTest: 0.1,
      color: 0x393331,
    }),
    0,
    -0.5,
    0,
    1.003,
    1.003,
    1.003,
  ),
)
const fire = new T.PointLight(0xff7620, 2, 3)
fire.position.set(1, 0.35, 0)
scene.add(fire)
// Minecraft skin unwrap: top-left pixel origin; BoxGeometry face order +X -X +Y -Y +Z -Z.
function part(parent, skin, x, y, z, u, v, w, h, d) {
  const pivot = new T.Group()
  parent.add(pivot)
  pivot.position.set(x / 16, y / 16, z / 16)
  const g = new T.BoxGeometry(w / 16, h / 16, d / 16),
    uv = g.attributes.uv
  ;[
    [0, d, d, h],
    [d + w, d, d, h],
    [d, 0, w, d],
    [d + w, 0, w, d],
    [d, d, w, h],
    [2 * d + w, d, w, h],
  ].forEach(([a, b, c, e], i) => {
    for (let j = 0; j < 4; j++)
      uv.setXY(
        i * 4 + j,
        (u + a + (j % 2) * c) / 64,
        1 - (v + b + (j >> 1) * e) / 64,
      )
  })
  const body = mesh(g, skin, 0, -h / 32, 0, pivot)
  body.castShadow = false
  body.receiveShadow = true
  return pivot
}
function actor(name) {
  const root = new T.Group(),
    skin = lit(tex[name])
  scene.add(root)
  const head = part(root, skin, 0, 24, 0, 0, 0, 8, 8, 8)
  head.children[0].position.y = 0.25
  if (name === 'herobrine')
    for (let x of [-0.125, 0.125])
      box(flat(0xffffff), x, 0.22, 0.252, 0.125, 0.0625, 0.008, head)
  part(root, skin, 0, 24, 0, 16, 16, 8, 12, 4)
  const arms = [
    part(root, skin, -6, 24, 0, 40, 16, 4, 12, 4),
    part(root, skin, 6, 24, 0, 32, 48, 4, 12, 4),
  ]
  const legs = [
    part(root, skin, -2, 12, 0, 0, 16, 4, 12, 4),
    part(root, skin, 2, 12, 0, 16, 48, 4, 12, 4),
  ]
  return { root, arms, legs, head }
}
const hero = actor('herobrine'),
  steve = actor('Steve'),
  hand = part(camera, lit(tex.Steve), 0, 0, 0, 40, 16, 4, 12, 4)
function prop(n, parent, x, y, z) {
  const m = mesh(
    plane,
    lit(tex[n], 0xffffff, { alphaTest: 0.3, side: T.DoubleSide }),
    x,
    y,
    z,
    parent,
  )
  m.scale.setScalar(0.54)
  return m
}
const pick = prop('iron_pickaxe', camera, 0.32, -0.16, -0.73)
const buckets = ['water_bucket', 'lava_bucket'].map((n) =>
  prop(n, hero.arms[0], 0, -0.84, 0.08),
)
for (const actor of [hero, steve]) {
  const shadow = mesh(
    plane,
    new T.MeshBasicMaterial({
      color: 0x1e190e,
      transparent: true,
      opacity: 0.32,
    }),
    0.12,
    0.009,
    -0.1,
    actor.root,
  )
  shadow.rotation.x = -PI / 2
  shadow.scale.set(0.86, 0.68, 1)
}
const debris = Array.from({ length: 28 }, () =>
  box(flat(rand() > 0.45 ? 0x9f9d96 : 0x635f56), 0, 0, 0, 0.08, 0.08, 0.08),
)
const steam = Array.from({ length: 22 }, () => box(flat(0xf7f6ed), 0, 0, 0))
const motes = Array.from({ length: 35 }, () => [
  box(flat(0xfff4ba), 0, 0, 0, 0.015, 0.015, 0.015),
  rand() * 13 - 6,
  rand() * 4,
  rand() * 14 - 5,
])
function fill(obj, k, h = 0.91) {
  obj.visible = k > 0
  obj.scale.y = Math.max(0.001, k * h)
  obj.position.y = -1 + obj.scale.y / 2
}
function generator(t) {
  mistakes[0].visible = t >= 1.5 && t < 26.7
  mistakes[1].visible = t >= 3.35 && t < 8.5
  rim.forEach((m, i) => {
    m.visible = t >= [0, 4.55, 30.2, 31][i]
  })
  tex.water_still.repeat.y = 1 / 32
  tex.water_still.offset.y = 1 - (1 + (Math.floor(t * 8) % 32)) / 32
  tex.lava_still.repeat.y = 1 / 20
  tex.lava_still.offset.y = 1 - (1 + Math.round(9.5 + 9.5 * sin(t * 1.1))) / 20
  lavaMat.emissiveIntensity = 0.45 + 0.18 * sin(t * 5)
  fill(water, pulse(t, 5, 9, 0.5) + ramp(t, 28, 28.6))
  flow.visible = t > 28.5
  flow.scale.set(Math.max(0.001, ramp(t, 28.5, 29.6)), 1.76, 1)
  flow.position.set(-1.5 + flow.scale.x / 2, -1.12, 0)
  fill(lava, ramp(t, 33, 34))
  fire.intensity = 2 * lava.scale.y
  const progress =
    ramp(t, 39, 40.6) -
    ramp(t, 40.6, 40.8) +
    ramp(t, 52, 53) -
    ramp(t, 53, 53.2)
  tongue.visible = progress > 0
  tongue.scale.set(progress, 0.76, 1)
  tongue.position.x = 0.5 - progress / 2
  rock.visible = (t >= 40.6 && t < 52) || t >= 53
  cracks[0].visible = t >= 50.45 && t < 51.3
  cracks[1].visible = t >= 51.3 && t < 52
  const age = t - (t >= 53 ? 53 : 40.6)
  steam.forEach((m, i) => {
    let k = (age - i * 0.025) / 0.9
    m.visible = k >= 0 && k < 1
    m.scale.setScalar(0.13 * (1 - k))
    m.position.set(0.4 * sin(i * 7) + k * 0.3, k * 1.2, 0.35 * cos(i * 9))
  })
  const dt = t - (t >= 52 ? 52 : t >= 26.7 ? 26.7 : 8.5)
  debris.forEach((m, i) => {
    m.visible = dt >= 0 && dt < 0.55
    m.position.set(
      (t >= 26.7 && t < 52 ? -1 : 0) + sin(i * 8) * dt * 2,
      dt * (2 + (i % 4)) - 10 * dt * dt,
      cos(i * 9) * dt * 2,
    )
    m.rotation.x = i + dt * 9
  })
}
const lines = [
  [1, 3.65, 0, 'Okay... this should work.'],
  [6, 9, 0, "Wait... why isn't this working?"],
  [12.1, 14.4, 1, 'Having a little trouble?'],
  [15, 17.6, 0, 'WHAT?! Herobrine?!'],
  [18, 20.8, 1, "You're building it wrong, little brother."],
  [21.3, 23.8, 0, "I've been trying for ages!"],
  [24.25, 26.45, 1, 'Here. Let me show you.'],
  [27.35, 29.7, 1, 'Water goes here.'],
  [32, 34.9, 1, 'Lava goes on the other side.'],
  [36, 39.5, 1, 'And this is where the cobblestone forms.'],
  [41.6, 44.5, 0, 'OHHH! It actually works!'],
  [46.1, 49, 1, 'See? Not that difficult.'],
  [54.2, 55.85, 0, 'Thanks, bro!'],
  [56, 58.55, 1, 'Anytime, little brother.'],
]
function animate(t) {
  const K = (list) => keys(t, list),
    third = t >= 57.5
  foliage.position.x = 0.046 * sin(t * 1.7) + 0.02 * sin(t * 3.1)
  clouds.forEach((m, i) => {
    m.position.x = 40 * sin(i * 45) + t * 0.12
  })
  motes.forEach(([m, x, y, z], i) =>
    m.position.set(x + 0.5 * sin(t + i), y + 0.35 * sin(i + t * 0.65), z),
  )
  generator(t)
  const x = K([
    [0, 0.1],
    [17, 0.1],
    [19, 2.1],
    [21, 3.25],
    [22.4, 3],
    [25, -0.92],
    [29, -0.92],
    [32, 0.6],
    [35, 0.6],
    [37, 0],
  ])
  const z = K([
    [0, 7],
    [10, 7],
    [12, 5.05],
    [17, 5.05],
    [19, 3.6],
    [21, 1.2],
    [23, -2],
    [25, -2.05],
    [37, -1.82],
  ])
  const walk =
      pulse(t, 10, 11.7) +
      pulse(t, 17, 24.7) +
      pulse(t, 29, 31.7) +
      pulse(t, 35, 36.7),
    stride = sin(t * 8) * walk
  const point = pulse(t, 26, 29) + pulse(t, 30, 34) + pulse(t, 35.7, 39)
  hero.root.position.set(x, Math.abs(stride) * 0.065, z)
  hero.root.rotation.y = K([
    [0, PI],
    [16.8, PI],
    [18, 2.2],
    [19.3, 2.9],
    [21, 3.8],
    [23, 4.85],
    [25.2, 6.35],
    [29, 6.35],
    [31, 6.1],
    [37, 6.28],
  ])
  hero.legs.forEach((l, i) => (l.rotation.x = (i ? 1 : -1) * stride * 0.66))
  hero.arms[0].rotation.x =
    stride * 0.56 -
    point * 1.12 -
    0.21 * pulse(t, 12, 13) -
    0.6 * pulse(t, 45.9, 47) -
    0.9 * pulse(t, 56, 57.3) -
    0.15 * sin(t * 4) * point
  hero.arms[1].rotation.x =
    -0.56 * stride - 0.09 * sin(t * 2) - 0.45 * pulse(t, 18, 19.5)
  const talk = lines.some(([a, b, h]) => h && a <= t && t < b)
  hero.head.rotation.x =
    0.055 +
    0.7 * pulse(t, 20, 23.7) +
    0.62 * pulse(t, 25.6, 44.8) +
    0.51 * pulse(t, 49, 53.4) +
    0.35 * pulse(t, 58, 59.6) +
    (talk ? 0.075 : 0.018) * sin(t * 6)
  hero.head.rotation.y = 0.09 * sin(t * 1.8) - 0.65 * pulse(t, 18.3, 20.4)
  const hit = [
    1.5, 3.35, 4.55, 5, 8.5, 9, 50.45, 50.85, 51.3, 51.63, 52,
  ].reduce((v, a) => v + pulse(t, a - 0.17, a, 0.16), 0)
  pick.visible = t >= 49.65 && t < 53.52
  pick.rotation.z = 0.91 * hit
  pick.position.set(0.31 - 0.1 * hit, -0.17 + 0.1 * hit, -0.73)
  buckets[0].visible = t >= 27 && t < 28.35
  buckets[1].visible = t >= 31.8 && t < 33.4
  hand.visible = !third
  hand.position.set(0.49 - 0.06 * hit, -0.54 + 0.06 * hit, -0.04)
  hand.rotation.set(1.82 + 0.28 * hit, 0.19 + 0.06 * hit, 0, 'YXZ')
  steve.root.visible = third
  steve.root.position.set(-0.42, 0, 2.52)
  steve.root.rotation.y = PI - 0.1
  steve.arms[1].rotation.x = 0
  steve.head.rotation.y = 0
  steve.head.rotation.x = 0.2 + 0.18 * sin(t * 2)
  steve.arms[0].rotation.x = -0.34 - 0.15 * sin(t * 3)
  if (third) {
    const q = (t - 57.5) / 2.5
    camera.position.set(-4.6 - q * 1.2, 2.25 + q * 1.5, 3.1 - q * 1.65)
    camera.lookAt(0, 0.54, 0.27)
  } else {
    const follow =
      pulse(t, 10.65, 24.7, 1.12) +
      pulse(t, 44.7, 48.45, 0.9) +
      pulse(t, 53.25, 58, 0.85)
    const yaw = K([
      [0, -0.25],
      [1.55, -0.35],
      [3.4, 0.04],
      [5, -0.6],
      [6, -0.58],
      [7, 0.12],
      [8.55, 0],
      [9, -0.4],
      [10.5, -0.13],
      [25, 0],
      [28, -0.58],
      [30, -0.2],
      [33, 0.36],
      [35, 0.25],
      [37, -0.08],
      [40, 0],
      [42, -0.15],
      [43, 0.21],
      [44.6, 0],
      [50, 0],
    ])
    const target = Math.atan2(x, 2.52 - z)
    const pitch = K([
      [0, -0.25],
      [1.5, -0.61],
      [4, -0.54],
      [5, -0.49],
      [7, -0.71],
      [9, -0.52],
      [10.6, -0.49],
      [25, -0.37],
      [28, -0.48],
      [32, -0.43],
      [36, -0.41],
      [40, -0.64],
      [42, -0.48],
      [44, -0.59],
      [50, -0.66],
      [52, -0.7],
      [53, -0.55],
    ])
    const jump = pulse(t, 14.9, 15.18, 0.24)
    camera.position.set(
      -0.06 * sin(t * 1.8),
      1.62 + 0.017 * sin(t * 2.4) + jump * 0.32,
      2.52 + 0.33 * jump - 0.27 * pulse(t, 49.3, 53),
    )
    camera.rotation.set(
      pitch * (1 - follow) +
        follow * (-0.055 + 0.085 * jump) +
        0.012 * sin(t * 2.1) -
        hit * 0.047,
      -(yaw * (1 - follow) + target * follow) + 0.013 * sin(t * 1.6),
      0.095 * pulse(t, 6.4, 8) + 0.13 * jump + 0.006 * sin(t),
      'YXZ',
    )
  }
  renderer.render(scene, camera)
}
const output = document.createElement('canvas'),
  ctx = output.getContext('2d')
await document.fonts.load('32px Pixel')
const caption = document.querySelector('#caption')
function draw(frame, exporting = false) {
  const t = frame / 60
  animate(t)
  const line = lines.find(([a, b]) => a <= t && t < b),
    color = line?.[2] ? '#a5ffff' : 'white'
  if (!exporting) {
    caption.textContent = line?.[3] || ''
    caption.style.color = color
    return
  }
  ctx.drawImage(canvas, 0, 0)
  if (line) {
    const w = canvas.width
    ctx.font = `${w * 0.028}px Pixel`
    ctx.textAlign = 'center'
    ctx.lineWidth = w * 0.004
    ctx.lineJoin = 'round'
    ctx.strokeStyle = 'black'
    ctx.fillStyle = color
    const args = [line[3], w / 2, canvas.height * 0.905]
    ctx.strokeText(...args)
    ctx.fillText(...args)
  }
  if (exporting === 'canvas') return output
  return output.toDataURL('image/jpeg', 0.95).split(',')[1]
}
window.size = (w) => {
  renderer.setSize(w, (w * 9) / 16, false)
  output.width = w
  output.height = (w * 9) / 16
}
window.size(1280)
window.draw = draw
draw(0)
// A live opening pose for the player, outside the film's 3,600 frames.
export function cover() {
  animate(59)
  camera.position.set(-0.65, 1.68, 3.02)
  camera.lookAt(-0.48, 0.9, -0.2)
  hero.root.position.set(0.73, 0.24, -0.92)
  hero.root.rotation.y = -0.48
  hero.head.rotation.set(0.14, 0.26, 0)
  hero.arms[0].rotation.x = -0.86
  steve.root.position.set(-1.8, 0.24, -0.92)
  steve.root.rotation.y = 0.5
  steve.head.rotation.set(0.17, -0.23, 0)
  steve.arms[1].rotation.x = -1
  renderer.render(scene, camera)
}
export { output }
