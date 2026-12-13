import { twilight } from './twilight.js'
import { subtitle } from './captions.js'
import * as T from 'three'
const canvas = document.querySelector('canvas'),
  renderer = new T.WebGLRenderer({
    canvas,
    antialias: false,
    preserveDrawingBuffer: true,
  })
const scene = new T.Scene(),
  camera = new T.PerspectiveCamera(84, 9 / 16, 0.02, 85)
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
  'spruce_planks glowstone bricks glass stone_bricks spruce_log mossy_cobblestone azure_bluet iron_pickaxe water_bucket lava_bucket Steve herobrine grass_block_top grass_block_side grass_block_side_overlay dirt stone cobblestone oak_log oak_log_top oak_leaves oak_planks short_grass poppy dandelion cornflower water_still lava_still destroy_stage_4 destroy_stage_8'
    .split(' ')
    .map(async (n) => {
      const m = (tex[n] = await loader.loadAsync('textures/' + n + '.png'))
      m.colorSpace = T.SRGBColorSpace
      m.magFilter = m.minFilter = T.NearestFilter
      m.generateMipmaps = false
    }),
)
// Keep the supplied oak pattern but give the open texels a shaded inner canopy.
const canopy = document.createElement('canvas')
canopy.width = canopy.height = 16
const brush = canopy.getContext('2d')
brush.fillStyle = '#626262'
brush.fillRect(0, 0, 16, 16)
brush.drawImage(tex.oak_leaves.image, 0, 0)
tex.oak_leaves.image = canopy
tex.oak_leaves.needsUpdate = true
const grass = lit(tex.grass_block_top, 0x94ce5e),
  leaf = lit(tex.oak_leaves, 0x7bb358),
  dirt = lit(tex.dirt),
  stone = lit(tex.stone),
  wood = lit(tex.oak_planks),
  log = lit(tex.oak_log),
  end = lit(tex.oak_log_top),
  cobble = lit(tex.cobblestone)
const side = lit(tex.grass_block_side),
  fringe = lit(tex.grass_block_side_overlay, 0x94ce5e, {
    alphaTest: 0.5,
    polygonOffset: true,
    polygonOffsetFactor: -1,
    polygonOffsetUnits: -1,
  })
scene.background = new T.Color(0x86caff)
scene.fog = new T.FogExp2(0xffab92, 0.029)
scene.add(
  new T.AmbientLight(0xffcfbb, 0.24),
  new T.HemisphereLight(0xc5d8ff, 0xffc5be, 1.54),
)
const sun = new T.DirectionalLight(0xffbf86, 4.6)
sun.position.set(-8, 13, 5)
scene.add(sun)
renderer.shadowMap.enabled = true
renderer.shadowMap.type = T.PCFShadowMap
renderer.shadowMap.autoUpdate = false
renderer.shadowMap.needsUpdate = true
sun.castShadow = true
Object.assign(sun.shadow.camera, {
  left: -12,
  right: 12,
  bottom: -12,
  top: 12,
  near: 0.1,
  far: 54,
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
// 65 x 65 valley, with low sightlines toward the setting sun and the cabin.
function height(x, z) {
  const r = Math.hypot(x, z)
  if (r <= 7 || (Math.abs(x - 4) <= 5 && z >= 7 && z <= 16)) return 0
  const valley = Math.min(1, Math.abs(x - 0.25 * z) / 10)
  return Math.floor(
    Math.max(0, r - 7) *
      (0.09 + valley * (0.2 + 0.09 * sin(x * 0.52) + 0.08 * cos(z * 0.54))),
  )
}
const plants = [
  'short_grass',
  'poppy',
  'dandelion',
  'cornflower',
  'azure_bluet',
].map((n, i) =>
  lit(tex[n], i ? 0xffffff : 0x94d858, { alphaTest: 0.45, side: T.DoubleSide }),
)
const dirs = [
    [0, 1],
    [1, 0],
    [0, -1],
    [-1, 0],
  ],
  trees = [
    [-7, 0, -3],
    [7, 0, -4],
    [-5, 0, 5],
    [5, 0, 4],
  ]
for (let x = -32; x <= 32; x++)
  for (let z = -32; z <= 32; z++) {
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
      r > 7 &&
      r < 25 &&
      Math.abs(x - 0.25 * z) > 3.8 &&
      !(z > 5 && z < 18 && x > -3 && x < 11) &&
      rand() < 0.042 &&
      trees.every(([a, b]) => Math.hypot(x - a, z - b) > 3.6)
    )
      trees.push([x, y, z])
    else if (
      r > 3.6 &&
      r < 13 &&
      !(Math.abs(x) < 1.5 && z > 0) &&
      rand() < 0.46
    ) {
      const p = plants[rand() < 0.64 ? 0 : 1 + Math.floor(rand() * 4)]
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
// Timber cottage on the far side of the clearing, with lit divided windows.
const roof = lit(tex.spruce_planks),
  timber = lit(tex.spruce_log),
  brick = lit(tex.bricks),
  masonry = lit(tex.stone_bricks),
  moss = lit(tex.mossy_cobblestone)
const lamp = lit(tex.glowstone, 0xffda7a, {
  emissive: 0xff872b,
  emissiveIntensity: 1.6,
  emissiveMap: tex.glowstone,
})
const pane = lit(tex.glass, 0xffce84, { alphaTest: 0.5 })
function block(mat, x, y, z) {
  dirs.forEach(([dx, dz], i) =>
    face(mat, x + 0.5 * dx, y, z + 0.5 * dz, (i * PI) / 2),
  )
  face(mat, x, y + 0.5, z, 0, -PI / 2)
  face(mat, x, y - 0.5, z, 0, PI / 2)
}
const haze = document.createElement('canvas')
haze.width = haze.height = 64
const hctx = haze.getContext('2d'),
  falloff = hctx.createRadialGradient(32, 32, 0, 32, 32, 32)
falloff.addColorStop(0, '#fff')
falloff.addColorStop(0.24, '#ffffff70')
falloff.addColorStop(1, '#ffffff00')
hctx.fillStyle = falloff
hctx.fillRect(0, 0, 64, 64)
const haloMap = new T.CanvasTexture(haze)
function glow(x, y, z, width, color, opacity, parent = scene) {
  const m = new T.Sprite(
    new T.SpriteMaterial({
      map: haloMap,
      transparent: true,
      color,
      opacity,
      depthWrite: false,
      blending: T.AdditiveBlending,
    }),
  )
  m.position.set(x, y, z)
  m.scale.setScalar(width)
  parent.add(m)
  return m
}
for (let i = -3; i <= 3; i++)
  for (let j = 0; j < 4; j++) {
    const window = Math.abs(i) === 2 && [1, 2].includes(j)
    const mat = window
      ? lamp
      : Math.abs(i) === 3
        ? timber
        : j === 0
          ? moss
          : i === 0
            ? roof
            : wood
    block(mat, 5 + i, j + 0.5, 10)
    if (window) {
      glow(5 + i, j + 0.5, 9.32, 3, 0xff811c, 0.46)
      face(pane, 5 + i, j + 0.5, 9.49, PI)
      box(timber, 5 + i, j + 0.5, 9.45, 0.08, 1, 0.08)
      box(timber, 5 + i, j + 0.5, 9.45, 1, 0.08, 0.08)
    }
    for (let z = 11; z <= 14; z++)
      if (Math.abs(i) === 3 || z === 14)
        block(j ? wood : masonry, 5 + i, j + 0.5, z)
  }
for (let i = -4; i <= 4; i++) {
  const eave = 6 - Math.floor(Math.abs(i) * 0.75)
  for (let z = 9; z <= 15; z++) block(roof, 5 + i, eave + 0.5, z)
  for (let y = 4; y < eave; y++)
    block(i === 0 && y === 4 ? lamp : wood, 5 + i, y + 0.5, 10)
}
for (let y = 5; y < 8; y++) block(brick, 7, y + 0.5, 13)
for (const x of [-3, 2])
  for (const z of [-3, 3]) {
    if (z === 3) continue
    glow(x, 1.17, z + 0.18, 1.72, 0xff8b28, 0.65)
    box(timber, x, 0.46, z, 0.18, 0.92, 0.18)
    box(roof, x, 0.93, z, 0.38, 0.12, 0.38)
    box(lamp, x, 1.13, z, 0.29, 0.32, 0.29)
    box(roof, x, 1.34, z, 0.36, 0.1, 0.36)
  }
// Frustum-cull chunks independently; the distant terrain shouldn't cost a full
// valley's worth of triangles for every portrait close-up.
for (const [mat, ms] of batches) {
  const chunks = new Map()
  for (const m of ms) {
    const key =
      Math.floor(m.elements[12] / 10) + ',' + Math.floor(m.elements[14] / 10)
    if (!chunks.has(key)) chunks.set(key, [])
    chunks.get(key).push(m)
  }
  for (const list of chunks.values()) {
    const obj = new T.InstancedMesh(plane, mat, list.length)
    list.forEach((m, i) => obj.setMatrixAt(i, m))
    scene.add(obj)
    obj.receiveShadow =
      mat === grass || mat === leaf || mat === log || mat === side
    obj.castShadow = mat === leaf || mat === log || mat === side || mat === roof
  }
}
// Recessed channel, with a deeper drain immediately downstream of the water.
for (let x = -2; x <= 1; x++) {
  for (let z of [-1, 1]) box(dirt, x, -0.501, z)
  box(stone, x, x === -1 ? -2.5 : -1.5, 0)
}
for (const z of [-1, 1]) box(stone, -1, -1.5, z)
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
// Broad dappled shade breaks up the flat grass between the trees.
grass.onBeforeCompile = (s) => {
  s.vertexShader =
    'varying vec3 vGround;\n' +
    s.vertexShader.replace(
      '#include <begin_vertex>',
      `#include <begin_vertex>
 vGround=(instanceMatrix*vec4(position,1.)).xyz;`,
    )
  s.fragmentShader =
    'varying vec3 vGround;\n' +
    s.fragmentShader.replace(
      '#include <opaque_fragment>',
      `vec2 p=vGround.xz;
 float shade=smoothstep(-.75,1.35,sin(p.x*1.65-p.y*.44)+.64*cos(p.y*2.3+p.x)+.4*sin(4.*p.x));
 outgoingLight*=mix(vec3(.5,.54,.77),vec3(1.22,1.16,1.),shade);
 #include <opaque_fragment>`,
    )
}
const dusk = twilight(scene, renderer, sun, leaf, plants, waterMat, lavaMat)
const water = box(waterMat, -2, -0.55, 0),
  flow = box(waterMat, -1, -1, 0),
  lava = box(lavaMat, 1, -0.55, 0),
  tongue = box(lavaMat, 0.48, -0.62, 0),
  rock = box(cobble, 0, -0.5, 0)
const pickup = box(cobble, 0, 0, 0)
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
const flameHalo = glow(1, 0.09, 0, 1.96, 0xff6810, 0.4)
const embers = Array.from({ length: 12 }, () =>
  glow(1, 0, 0, 0.09, 0xff9828, 0.95),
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
      glow(x, 0.22, 0.264, 0.235, 0xb0ffff, 0.34, head)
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
// Extrude the nontransparent pixels of the pack's pickaxe around a grip pivot.
const pick = new T.Group()
camera.add(pick)
const image = document.createElement('canvas').getContext('2d')
image.drawImage(tex.iron_pickaxe.image, 0, 0)
const pixels = image.getImageData(0, 0, 16, 16).data
for (let i = 0; i < 256; i++)
  if (pixels[i * 4 + 3]) {
    const [r, g, b] = pixels.slice(i * 4, i * 4 + 3)
    box(
      lit(null, (r << 16) + (g << 8) + b),
      (i % 16) - 3,
      12 - (i >> 4),
      0,
      1,
      1,
      1.1,
      pick,
    )
  }
const pours = [box(waterMat, 0, 0, 0), box(lavaMat, 0, 0, 0)]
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
// Soft edged shadows grounding the posts, tree bases and stepping stones.
for (const [x, y, z] of [
  ...trees.filter(([x, y, z]) => Math.hypot(x, z) < 10),
  [-3, 0, -1],
  [-3, 0, 1],
  [2, 0, -1],
  [2, 0, 1],
  [-3, 0, -3],
  [2, 0, -3],
]) {
  const patch = mesh(
    plane,
    new T.MeshBasicMaterial({
      map: haloMap,
      color: 0x20142a,
      opacity: 0.83,
      transparent: true,
      depthWrite: false,
    }),
    x,
    y + 0.008,
    z,
  )
  patch.rotation.x = -PI / 2
  patch.scale.set(2.54, 2.54, 1)
}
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
  mistakes[0].visible = t >= 0.32 && t < 26.7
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
  fire.intensity = 3 * lava.scale.y
  flameHalo.material.opacity = lava.scale.y * (0.46 + 0.07 * sin(6 * t))
  embers.forEach((e, i) => {
    let phase = (t * 0.62 + i * 0.381) % 1
    e.visible = lava.visible
    e.position.set(
      1 + 0.39 * sin(i * 2) + phase * 0.1,
      phase * 0.82,
      0.28 * sin(i * 5),
    )
    e.material.opacity = 1 - phase
  })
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
  // A dropped cobblestone spins up from the break and flies into the inventory.
  const collect = clamp((t - 52) / 1.14)
  pickup.visible = t >= 52 && t < 53.14
  pickup.rotation.set(0.32, collect * 6, 0.14)
  pickup.position.set(
    0.18 * collect,
    0.22 + sin(collect * PI) * 0.76,
    collect ** 3 * 2.4,
  )
  pickup.scale.setScalar(0.24 * (1 - ramp(collect, 0.74, 1)))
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
  dusk(t)
  motes.forEach(([m, x, y, z], i) =>
    m.position.set(x + 0.5 * sin(t + i), y + 0.35 * sin(i + t * 0.65), z),
  )
  generator(t)
  // Pop a few splinters out of the channel on the first, misplaced plank.
  if (t < 0.86) {
    const u = t - 0.32
    debris.forEach((m, i) => {
      m.visible = u >= 0 && i < 14
      m.position.set(
        -1 + 0.44 * sin(i * 5) + u * sin(i),
        u * (1.5 + (i % 3)) - 8 * u * u,
        0.43 * cos(i * 7),
      )
      m.rotation.x = 8 * u + i
    })
  }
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
  // Slow the arc through the shoulder before the bucket tips.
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
    0.57 * pulse(t, 12, 13) -
    0.6 * pulse(t, 45.9, 47) -
    0.9 * pulse(t, 56, 57.3) -
    0.15 * sin(t * 4) * point
  hero.arms[1].rotation.x =
    -0.56 * stride - 0.09 * sin(t * 2) - 0.45 * pulse(t, 18, 19.5)
  const talk = lines.some(([a, b, h]) => h && a <= t && t < b)
  hero.head.rotation.x =
    0.055 +
    0.43 * pulse(t, 20, 23.7) +
    0.42 * pulse(t, 25.6, 44.8) +
    0.51 * pulse(t, 49, 53.4) +
    0.35 * pulse(t, 58, 59.6) +
    (talk ? 0.075 : 0.018) * sin(t * 6)
  hero.head.rotation.y = 0.09 * sin(t * 1.8) - 0.65 * pulse(t, 18.3, 20.4)
  hero.head.rotation.z =
    0.145 * pulse(t, 12.1, 14.2, 0.5) -
    0.12 * pulse(t, 45.9, 48, 0.5) +
    0.08 * pulse(t, 56, 57, 0.3)
  hero.arms[0].rotation.z = -0.07 - 0.24 * point + 0.4 * pulse(t, 31, 34)
  hero.arms[1].rotation.z =
    0.08 + 0.28 * pulse(t, 12, 14) + 0.34 * pulse(t, 46, 47.6)
  const hit = [
    0.32, 3.35, 4.55, 5, 8.5, 9, 50.45, 50.85, 51.3, 51.63, 52,
  ].reduce((v, a) => v + pulse(t, a - 0.17, a, 0.16), 0)
  pick.visible = t >= 49.65 && t < 53.52
  buckets[0].visible = t >= 27 && t < 28.73
  buckets[1].visible = t >= 31.8 && t < 33.75
  buckets.forEach((bucket, i) => {
    const at = i ? 33 : 28,
      tilt = pulse(t, at - 0.38, at + 0.33, 0.3)
    bucket.rotation.set(1.22, 0, tilt * 0.94)
    const top = bucket.getWorldPosition(new T.Vector3()),
      bottom = new T.Vector3(i ? 1 : -2, -0.27, 0)
    const stream = pours[i],
      length = top.distanceTo(bottom)
    stream.visible = tilt > 0
    stream.position.lerpVectors(top, bottom, 0.5)
    stream.scale.set(0.21 * tilt, length, 0.21 * tilt)
    stream.quaternion.setFromUnitVectors(
      new T.Vector3(0, 1, 0),
      top.sub(bottom).normalize(),
    )
  })
  const breath = 0.01 * sin(t * 2.4)
  hand.visible = !third
  // Attach the tool's grip point to the fist, rotating the head around it.
  hand.position.set(0.39 - 0.08 * hit, -0.645 + 0.065 * hit + breath, -0.02)
  hand.rotation.set(1.86 + 0.25 * hit, 0.225 + 0.1 * hit, 0, 'YXZ')
  pick.scale.setScalar(0.027)
  pick.rotation.set(0.05, -0.16, 0.94 + 1.01 * hit)
  pick.position.set(0, -0.69, 0).applyEuler(hand.rotation).add(hand.position)
  steve.root.visible = third
  steve.root.position.set(-0.42, 0, 2.52)
  steve.root.rotation.y = PI - 0.1
  steve.arms[1].rotation.x = 0
  steve.head.rotation.z = 0
  steve.head.rotation.y = 0
  steve.head.rotation.x = 0.2 + 0.18 * sin(t * 2)
  steve.arms[0].rotation.x = -0.34 - 0.15 * sin(t * 3)
  const follow =
    pulse(t, 10.65, 24.7, 1.12) +
    pulse(t, 44.7, 48.45, 0.9) +
    pulse(t, 53.25, 58, 0.85)
  const jump = pulse(t, 14.9, 15.18, 0.24)
  const mining = pulse(t, 49, 53.1, 0.55)
  const reveal = pulse(t, 11.6, 16.8, 0.65)
  const close = pulse(t, 44.8, 48.3, 0.7) + pulse(t, 53.4, 57.6, 0.75)
  const demo = pulse(t, 26.1, 29.4, 0.65) + pulse(t, 31.1, 34.2, 0.65)
  const contact = pulse(t, 39.1, 41.3, 0.75)
  const start = 1 - ramp(t, 0.48, 1.96)
  const aim = K([
    [0, -1],
    [1, -1],
    [3.3, 0],
    [5, -1.84],
    [6, -1.84],
    [7.1, 0.4],
    [8.5, 0],
    [9.1, -1],
    [10.5, -0.65],
    [25, -0.35],
    [28, -1.54],
    [30, -0.72],
    [33, 0.78],
    [35, 0.64],
    [37, -0.38],
    [40, -0.4],
    [42, -0.52],
    [43, 0.11],
    [44.6, -0.24],
    [50, 0],
  ])
  const pitch = K([
    [0, -0.71],
    [0.4, -0.65],
    [2, -0.155],
    [3.35, -0.42],
    [5, -0.46],
    [7, -0.58],
    [9, -0.37],
    [10.6, -0.31],
    [25, -0.16],
    [28, -0.3],
    [32, -0.29],
    [36, -0.25],
    [40, -0.37],
    [42, -0.23],
    [44, -0.38],
    [50, -0.51],
    [52, -0.52],
    [53, -0.31],
  ])
  const camZ =
    3.72 -
    1.2 * follow -
    1.85 * start -
    1.26 * mining +
    0.23 * jump -
    0.91 * demo -
    0.63 * contact
  const camX =
    -0.45 * (1 - follow) -
    0.42 * start +
    0.41 * mining -
    0.039 * sin(t * 1.8) +
    0.47 * close
  const yaw = Math.atan2(aim - camX, camZ),
    target = Math.atan2(x - camX, camZ - z)
  camera.fov =
    94 -
    17 * start -
    31 * follow -
    9 * reveal -
    20 * close +
    6 * jump -
    5 * mining
  if (third) {
    const q = (t - 57.5) / 2.5
    camera.fov = 69
    camera.position.set(-3.4 + q * 0.68, 2.21 + q * 1.44, 7.62 + q * 0.4)
    steve.root.rotation.y = PI - 0.6
    camera.lookAt(-0.38, 0.99, 0.12)
  } else {
    camera.position.set(
      camX,
      1.62 +
        breath +
        jump * 0.29 +
        0.27 * mining +
        0.48 * demo +
        0.52 * contact,
      camZ,
    )
    camera.rotation.set(
      pitch * (1 - follow) -
        0.13 * demo -
        0.12 * contact +
        follow * (-0.128 + 0.085 * jump) +
        0.009 * sin(t * 2.1) -
        hit * 0.038,
      -(yaw * (1 - follow) + target * follow) + 0.009 * sin(t * 1.6),
      0.075 * pulse(t, 6.4, 8) + 0.095 * jump + 0.004 * sin(t),
      'YXZ',
    )
  }
  camera.updateProjectionMatrix()
  renderer.render(scene, camera)
}
const output = document.createElement('canvas'),
  ctx = output.getContext('2d')
const caption = document.querySelector('#caption')
function draw(frame, exporting = false) {
  const t = frame / 60
  animate(t)
  const line = lines.find(([a, b]) => a <= t && t < b)
  if (!exporting) {
    if (caption.textContent !== (line?.[3] || '')) {
      caption.replaceChildren()
      if (line) {
        const image = subtitle(line)
        image.textContent = line[3]
        caption.append(image)
      }
    }
    return
  }
  ctx.drawImage(canvas, 0, 0)
  if (line) {
    const tile = subtitle(line),
      scale = canvas.width / 132
    ctx.imageSmoothingEnabled = false
    ctx.drawImage(
      tile,
      Math.round(9 * scale),
      Math.round(canvas.height * 0.745 - tile.height * scale),
      Math.round(tile.width * scale),
      Math.round(tile.height * scale),
    )
  }
  if (exporting === 'canvas') return output
  return output.toDataURL('image/jpeg', 0.95).split(',')[1]
}
window.size = (w) => {
  renderer.setSize(w, (w * 16) / 9, false)
  output.width = w
  output.height = (w * 16) / 9
}
window.size(540)
window.draw = draw
draw(0)
export function cover() {
  animate(59)
  camera.fov = 80
  camera.updateProjectionMatrix()
  camera.position.set(-0.7, 1.45, 3.06)
  camera.lookAt(-0.45, 1.02, 0)
  hero.root.position.set(0.28, 0.24, -0.92)
  hero.root.rotation.y = -0.48
  hero.head.rotation.set(0.14, 0.26, -0.09)
  hero.arms[0].rotation.x = -0.86
  steve.root.position.set(-1.27, 0.24, -0.92)
  steve.root.rotation.y = 0.5
  steve.head.rotation.set(0.17, -0.23, 0.08)
  steve.arms[1].rotation.x = -1
  renderer.render(scene, camera)
}
export { output }
