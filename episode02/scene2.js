import { part, heldItem, skinBox } from '../models.js'
import { subtitle } from '../captions.js'
import { frozenLake } from '../reflection.js'
import { valleyMist } from '../twilight.js'
import { twilight2 } from './twilight2.js'
import * as T from 'three'

// BigBrotherMC Episode 02 v2 · "I'm Not Scared of the Dark" · 150 s · 60 fps.
// Rebuilt around three notes: (1) the story continues Episode 1's final set
// (cobblestone generator + snowman + campfire), (2) Steve is a full third-
// person character (no POV arm) whose reflection shows a white right eye,
// (3) the shelter is never built on camera — storm exterior hard-cuts to a
// finished interior. No dialogue audio; 12 caption-only lines for creator
// voices. Animation is animator-style: every pose value is an absolute
// function of t (smoothstep ramps, eased swings, damped head turns).
const canvas = document.querySelector('canvas'),
  renderer = new T.WebGLRenderer({ canvas, antialias: false, preserveDrawingBuffer: true })
const scene = new T.Scene(),
  camera = new T.PerspectiveCamera(62, 9 / 16, 0.05, 220)
scene.add(camera)
camera.layers.enable(1)
const { sin, cos, PI } = Math,
  clamp01 = (x) => Math.max(0, Math.min(1, x)),
  smooth = (x) => { x = clamp01(x); return x * x * (3 - 2 * x) },
  smoother = (x) => { x = clamp01(x); return x * x * x * (x * (x * 6 - 15) + 10) }
const ramp = (t, a, b) => smooth((t - a) / (b - a)),
  pulse = (t, a, b, d = 0.35) => ramp(t, a, a + d) - ramp(t, b, b + d)
function keys(t, list) {
  let prev = list[0]
  for (const k of list.slice(1)) {
    if (t <= k[0]) return prev[1] + (k[1] - prev[1]) * smoother((t - prev[0]) / (k[0] - prev[0]))
    prev = k
  }
  return prev[1]
}
function keysV(t, list) {
  let prev = list[0]
  for (const k of list.slice(1)) {
    if (t <= k[0]) {
      const u = smoother((t - prev[0]) / (k[0] - prev[0]))
      return prev.slice(1).map((v, i) => v + (k[i + 1] - v) * u)
    }
    prev = k
  }
  return prev.slice(1)
}
// Shortest-path angle interpolation between keyframed headings.
function keysA(t, list) {
  let prev = list[0]
  for (const k of list.slice(1)) {
    if (t <= k[0]) {
      let d = ((k[1] - prev[1] + PI * 3) % (PI * 2)) - PI
      return prev[1] + d * smoother((t - prev[0]) / (k[0] - prev[0]))
    }
    prev = k
  }
  return prev[1]
}
const lerpA = (a, b, u) => {
  let d = ((b - a + PI * 3) % (PI * 2)) - PI
  return a + d * u
}
let seed = 987654321
const rand = () => (seed = (seed * 16807) % 2147483647) / 2147483647
const cube = new T.BoxGeometry(), plane = new T.PlaneGeometry()
function mesh(geo, mat, x, y, z, parent = scene) {
  const m = new T.Mesh(geo, mat)
  m.position.set(x, y, z)
  parent.add(m)
  return m
}
function box(mat, x, y, z, w = 1, h = 1, d = 1, parent) {
  const m = mesh(cube, mat, x, y, z, parent)
  m.scale.set(w, h, d)
  m.castShadow = m.receiveShadow = true
  return m
}
const flat = (color) => new T.MeshBasicMaterial({ color }),
  lit = (map, color = 0xffffff, opts = {}) => new T.MeshLambertMaterial({ map, color, ...opts })
const tex = {}, loader = new T.TextureLoader()
async function loadTex(name, path) {
  const m = (tex[name] = await loader.loadAsync(path || 'textures/' + name + '.png'))
  m.colorSpace = T.SRGBColorSpace
  m.magFilter = m.minFilter = T.NearestFilter
  m.generateMipmaps = false
  return m
}
await Promise.all(
  'generic_5 splash_1 ice spruce_log spruce_leaves powder campfire_fire campfire_log campfire_log_lit torch flame big_smoke_2 snow grass grass_block_snow winter_ground oak_leaves_side oak_leaves_top oak_planks spruce_planks glass iron_pickaxe Steve herobrine dirt stone cobblestone oak_log oak_log_top water_still lava_still lava_flow destroy_stage_0 snow_golem short_grass stone_bricks mossy_cobblestone'.split(' ').map((n) => loadTex(n)),
)
await Promise.all(
  ['furnace_front_on', 'furnace_side', 'furnace_top', 'crafting_table_front', 'crafting_table_side', 'crafting_table_top', 'spruce_door_top', 'spruce_door_bottom', 'white_wool', 'lantern', 'packed_ice', 'gravel', 'bed_down', 'white_bed_foot_up'].map((n) => loadTex(n, 'episode02/textures/' + n + '.png')),
)

// ------------------------------------------------------------------ lights
scene.background = new T.Color(0x86caff)
scene.fog = new T.Fog(0xd6c8db, 5, 88)
const hemi = new T.HemisphereLight(0xc5d8ff, 0xffc5be, 1.54),
  amb = new T.AmbientLight(0xffcfbb, 0.24)
scene.add(amb, hemi)
const sun = new T.DirectionalLight(0xffbf86, 4.6)
sun.position.set(-8, 13, 5)
scene.add(sun)
renderer.shadowMap.enabled = true
renderer.shadowMap.type = T.PCFShadowMap
sun.castShadow = true
Object.assign(sun.shadow.camera, { left: -32, right: 32, bottom: -32, top: 32, near: 0.1, far: 110 })
sun.shadow.camera.updateProjectionMatrix()
sun.shadow.mapSize.set(2048, 2048)
sun.shadow.normalBias = 0.024
sun.shadow.bias = -0.00012
sun.target.position.set(-2, 0, 2)
scene.add(sun.target)

// ------------------------------------------------------------------ layout
// +x east, -z north. All story ground is y=0 (set pieces flattened):
// generator clearing (-14,0) with snowman (-11,2.2) + campfire (-12.3,-1.8),
// frozen lake centred (10,-10) radii 9x7, shelter hill west (-17,10).
const LAKE = (x, z) => ((x - 10) / 9) ** 2 + ((z + 10) / 7) ** 2 < 1
const LAKE_RIM = (x, z) => ((x - 10) / 10.1) ** 2 + ((z + 10) / 8.1) ** 2 < 1 && !LAKE(x, z)
const HILL = (x, z) => Math.hypot(x + 17, z - 10) < 8.2
const ROOM = (cx, cz) => cx >= -19 && cx <= -15 && cz >= 8 && cz <= 12
const TUNNEL = (cx, cz) => cx >= -14 && cx <= -9 && cz >= 10 && cz <= 11
function noise2(x, z) {
  return sin(x * 0.31 + 1.7) * cos(z * 0.27 - 0.6) * 0.5 + sin(x * 0.12 - 2.1) * sin(z * 0.17 + 3.2) * 0.5
}
function cellTop(cx, cz) {
  const x = cx + 0.5, z = cz + 0.5
  if (LAKE(x, z)) return 0
  if (ROOM(cx, cz) || TUNNEL(cx, cz)) return 0
  let h = Math.round(noise2(x, z) * 1.4)
  // Shelter mound dome.
  const dh = Math.hypot(x + 17, z - 10)
  if (dh < 8.2) h = Math.max(h, Math.round(4.6 * (1 - (dh / 8.2) ** 2)))
  // Flatten the door approach corridor on the mound's east face.
  const cor = smooth((x + 8) / 2.5) * (1 - smooth((x + 16.5) / 2))
  const inz = 1 - smooth((Math.abs(z - 10.5) - 1.6) / 1.6)
  if (x > -17 && x < -7) h = Math.round(h * (1 - cor * inz))
  // Flatten set-piece clearings.
  const flat0 = (px, pz, r) => { const d = Math.hypot(x - px, z - pz); return 1 - smooth((d - r * 0.55) / (r * 0.6)) }
  h = Math.round(h * (1 - Math.max(flat0(-13.5, 0.5, 7), flat0(4.5, -3.5, 6), flat0(-11, 9.5, 5) * (x < -7 ? 1 : 0))))
  if (LAKE_RIM(x, z)) h = 0
  return Math.max(-1, Math.min(5, h))
}
const TOP = new Map()
for (let cx = -32; cx < 32; cx++) for (let cz = -32; cz < 32; cz++) TOP.set(cx + ',' + cz, cellTop(cx, cz))
const topAt = (cx, cz) => TOP.get(cx + ',' + cz) ?? 0

// Terrain mesher: merged quads per material (top + exposed sides), 1 UV per face.
const topSnow = lit(tex.winter_ground, 0xdfe9f7),
  sideGrass = lit(tex.grass_block_snow),
  dirtM = lit(tex.dirt),
  stoneM = lit(tex.stone),
  iceM = lit(tex.ice, 0xeaf4ff),
  packedM = lit(tex.packed_ice, 0xdcecfb),
  gravelM = lit(tex.gravel),
  snowSideM = lit(tex.snow)
const buckets = new Map()
function quad(mat, a, b, c, d) {
  // Four corners in CCW order seen from outside the face.
  if (!buckets.has(mat)) buckets.set(mat, { p: [], n: [], u: [], i: [] })
  const bk = buckets.get(mat), base = bk.p.length / 3
  for (const v of [a, b, c, d]) bk.p.push(...v)
  const ux = b[0] - a[0], uy = b[1] - a[1], uz = b[2] - a[2],
    vx = d[0] - a[0], vy = d[1] - a[1], vz = d[2] - a[2]
  let nx = uy * vz - uz * vy, ny = uz * vx - ux * vz, nz = ux * vy - uy * vx
  const l = Math.hypot(nx, ny, nz) || 1
  nx /= l; ny /= l; nz /= l
  bk.n.push(nx, ny, nz, nx, ny, nz, nx, ny, nz, nx, ny, nz)
  bk.u.push(0, 0, 1, 0, 1, 1, 0, 1)
  bk.i.push(base, base + 1, base + 2, base, base + 2, base + 3)
}
for (let cx = -32; cx < 32; cx++) {
  for (let cz = -32; cz < 32; cz++) {
    const t = topAt(cx, cz), x0 = cx, x1 = cx + 1, z0 = cz, z1 = cz + 1, x = cx + 0.5, z = cz + 0.5
    const inLake = LAKE(x, z), inHill = HILL(x, z)
    const topMat = inLake
      ? (Math.sin(cx * 12.9898 + cz * 78.233) * 43758.5453) % 1 > 0.62 ? packedM : iceM
      : Math.hypot(x + 13.5, z - 0.5) < 3.2 && !ROOM(cx, cz) ? gravelM : topSnow
    quad(topMat, [x0, t, z1], [x1, t, z1], [x1, t, z0], [x0, t, z0])
    const sideFor = (lo) => (lo === t - 1 && !inHill && !inLake ? sideGrass : lo >= 1 ? dirtM : stoneM)
    const nN = topAt(cx, cz - 1), nS = topAt(cx, cz + 1), nW = topAt(cx - 1, cz), nE = topAt(cx + 1, cz)
    for (let lo = nN; lo < t; lo++) quad(sideFor(lo), [x1, lo, z0], [x0, lo, z0], [x0, lo + 1, z0], [x1, lo + 1, z0])
    for (let lo = nS; lo < t; lo++) quad(sideFor(lo), [x0, lo, z1], [x1, lo, z1], [x1, lo + 1, z1], [x0, lo + 1, z1])
    for (let lo = nW; lo < t; lo++) quad(sideFor(lo), [x0, lo, z0], [x0, lo, z1], [x0, lo + 1, z1], [x0, lo + 1, z0])
    for (let lo = nE; lo < t; lo++) quad(sideFor(lo), [x1, lo, z1], [x1, lo, z0], [x1, lo + 1, z0], [x1, lo + 1, z1])
  }
}
const landscapeMaterials = []
for (const [mat, b] of buckets) {
  const g = new T.BufferGeometry()
  g.setAttribute('position', new T.Float32BufferAttribute(b.p, 3))
  g.setAttribute('normal', new T.Float32BufferAttribute(b.n, 3))
  g.setAttribute('uv', new T.Float32BufferAttribute(b.u, 2))
  g.setIndex(b.i)
  const m = new T.Mesh(g, mat)
  m.receiveShadow = true
  scene.add(m)
  landscapeMaterials.push(mat)
}
valleyMist(landscapeMaterials)
const leafM = lit(tex.spruce_leaves, 0xbcccdc),
  plantM = lit(tex.short_grass, 0xffffff, { alphaTest: 0.5, side: T.DoubleSide })
const dusk = twilight2(scene, renderer, sun, [], [plantM]) // leaves are plain meshes; wind sway shader needs instancing (grass only)

// Frozen lake planar reflection over the ice cells (Episode 1 reflection.js).
const iceCells = []
for (let cx = -32; cx < 32; cx++)
  for (let cz = -32; cz < 32; cz++)
    if (LAKE(cx + 0.5, cz + 0.5)) iceCells.push(new T.Matrix4().setPosition(cx + 0.5, -0.02, cz + 0.5))
frozenLake(scene, iceCells, tex.ice)

// ------------------------------------------------------------------ halo
const haze = document.createElement('canvas')
haze.width = haze.height = 64
const hctx = haze.getContext('2d'),
  grad = hctx.createRadialGradient(32, 32, 2, 32, 32, 32)
grad.addColorStop(0, 'rgba(255,255,255,1)')
grad.addColorStop(0.4, 'rgba(255,255,255,0.42)')
grad.addColorStop(1, 'rgba(255,255,255,0)')
hctx.fillStyle = grad
hctx.fillRect(0, 0, 64, 64)
const haloMap = new T.CanvasTexture(haze)
function glow(x, y, z, width, color, opacity, parent = scene) {
  const m = new T.Sprite(new T.SpriteMaterial({ map: haloMap, color, transparent: true, opacity, depthWrite: false }))
  m.position.set(x, y, z)
  m.scale.setScalar(width)
  parent.add(m)
  return m
}

// ------------------------------------------------------- generator clearing
const cobbleM = lit(tex.cobblestone), stoneBlockM = lit(tex.stone)
const genG = new T.Group()
genG.position.set(-14.8, 0.55, -0.9)
box(cobbleM, -0.25, -0.82, -0.5, 5.4, 0.6, 4.4, genG)
genG.rotation.y = 0.42
scene.add(genG)
for (let ix = -2; ix <= 2; ix++)
  for (let iz = -2; iz <= 1; iz++) box(cobbleM, ix, -0.06, iz, 1, 0.12, 1, genG)
for (let ix = -2; ix <= 1; ix++) {
  for (const iz of [-1, 1]) box(stoneBlockM, ix, -0.5, iz, 1, 1, 1, genG)
  box(stoneBlockM, ix, ix === -1 ? -2.5 : -1.5, 0, 1, 1, 1, genG)
}
for (let ix of [-3, 2]) box(dirtM, ix, -0.5, 0, 1, 1, 1, genG)
const waterMat = lit(tex.water_still, 0x3186fc, { transparent: true, emissive: 0x0f4089, opacity: 0.89 }),
  lavaMat = lit(tex.lava_still, 0xffd3ab, { emissive: 0xff6108, emissiveMap: tex.lava_still })
const genWater = box(waterMat, -2, -0.55, 0, 1, 1, 1, genG),
  genFlow = box(waterMat, -1, -1, 0, 1, 1, 1, genG),
  genLava = box(lavaMat, 1, -0.55, 0, 1, 1, 1, genG),
  genRock = box(cobbleM, 0, -0.5, 0, 1, 1, 1, genG)
const lavaTongue = mesh(new T.BoxGeometry(0.48, 1, 1), lit(tex.lava_flow, 0xffcc9c, { emissive: 0xff6600, emissiveMap: tex.lava_flow, emissiveIntensity: 0.58 }), 0.48, -0.62, 0, genG)
{
  const v = lavaTongue.geometry.attributes.position
  for (let i = 0; i < v.count; i++) if (v.getY(i) > 0) v.setY(i, v.getX(i) < 0 ? 0.18 : 0.5)
  lavaTongue.geometry.computeVertexNormals()
}
const genCracks = Array.from({ length: 5 }, (_, i) =>
  box(new T.MeshBasicMaterial({ map: tex['destroy_stage_' + i * 2], alphaTest: 0.1, color: 0x393331 }), 0, -0.5, 0, 1.01, 1.01, 1.01, genG))
const genPickup = box(cobbleM, 0.35, 0.08, 0.85, 0.16, 0.16, 0.16, genG)
const genFire = new T.PointLight(0xff7620, 2, 4)
genFire.position.set(1, 0.35, 0)
genG.add(genFire)
const genHalo = glow(1, 0.12, 0, 2.1, 0xff6810, 0.38, genG)

// Snowman (Episode 1 golem parts, no hat) beside the generator.
const snowG = new T.Group()
snowG.position.set(-12.6, 0, 0.8)
snowG.rotation.y = -0.85
scene.add(snowG)
const snowSkin = new T.MeshLambertMaterial({ map: tex.snow_golem, alphaTest: 0.5 })
function snowPart(parent, u, v, w, h, d, y) {
  const m = new T.Mesh(skinBox(u, v, w, h, d), snowSkin)
  m.position.y = y
  m.castShadow = m.receiveShadow = true
  parent.add(m)
  return m
}
snowPart(snowG, 0, 36, 12, 12, 12, 6 / 16)
snowPart(snowG, 0, 16, 10, 10, 10, 17 / 16)
const snowHeadG = new T.Group()
snowHeadG.position.y = 22 / 16
snowG.add(snowHeadG)
snowPart(snowHeadG, 0, 0, 8, 8, 8, 0.25)
for (const s of [-1, 1]) {
  const twig = box(lit(tex.oak_log), 0.55 * s, 1.28, 0, 0.85, 0.07, 0.07, snowG)
  twig.rotation.z = s * 0.5
}

// Campfire between snowman and generator.
const campG = new T.Group()
campG.position.set(-12.4, 0, -1.9)
scene.add(campG)
for (let i = 0; i < 4; i++) {
  const log = box(lit(tex.campfire_log), 0.3 * cos(i * PI / 2 + 0.4), 0.16, 0.3 * sin(i * PI / 2 + 0.4), 0.62, 0.18, 0.18, campG)
  log.rotation.y = -i * PI / 2 - 0.4
  log.rotation.z = 0.12
}
box(lit(tex.campfire_log_lit), 0, 0.14, 0, 0.4, 0.22, 0.4, campG)
const campFlames = []
for (const ry of [0, PI / 2]) {
  const fm = new T.MeshBasicMaterial({ map: tex.campfire_fire, transparent: true, side: T.DoubleSide, depthWrite: false, alphaTest: 0.05 })
  const f = mesh(new T.PlaneGeometry(0.62, 0.62), fm, 0, 0.55, 0, campG)
  f.rotation.y = ry
  campFlames.push(fm)
}
const campLight = new T.PointLight(0xff862a, 3, 4.2)
campLight.position.set(0, 0.7, 0)
campG.add(campLight)
const campHalo = glow(0, 0.5, 0, 1.7, 0xff9a3a, 0.4, campG)
const campWisps = Array.from({ length: 6 }, () => {
  const s = new T.Sprite(new T.SpriteMaterial({ map: tex.big_smoke_2, transparent: true, opacity: 0.3, depthWrite: false }))
  campG.add(s)
  return s
})

// ------------------------------------------------------------------ shelter
const room = new T.Group()
scene.add(room)
const planksM = lit(tex.oak_planks), sprucePlankM = lit(tex.spruce_planks)
for (let ix = -18; ix <= -16; ix++)
  for (let iz = 9; iz <= 12; iz++) {
    box(planksM, ix, 0.03, iz, 1, 0.06, 1, room)
    box(planksM, ix, 2.97, iz, 1, 0.06, 1, room)
  }
// Walls (inner faces x=-18.5/-15.5, z=8.5/12.5), east wall split by the door.
box(planksM, -18.75, 1.5, 10.5, 0.5, 3, 4.5, room)
box(planksM, -17, 1.5, 8.25, 4, 3, 0.5, room)
box(planksM, -17, 1.5, 12.75, 4, 3, 0.5, room)
box(planksM, -15.25, 1.5, 9.25, 0.5, 3, 1.5, room)
box(planksM, -15.25, 1.5, 11.75, 0.5, 3, 1.5, room)
box(planksM, -15.25, 2.45, 10.5, 0.5, 1.1, 1, room)
// Door tunnel lining (floor + side posts).
for (let ix = -15; ix <= -12; ix++) box(gravelM, ix, 0.02, 10.5, 1, 0.05, 2, room)
box(sprucePlankM, -14.9, 1, 9.9, 0.18, 2, 0.18, room)
box(sprucePlankM, -14.9, 1, 11.1, 0.18, 2, 0.18, room)
const doorPivot = new T.Group()
doorPivot.position.set(-15.45, 0, 10.02)
room.add(doorPivot)
const doorMats = [sprucePlankM, sprucePlankM, sprucePlankM, sprucePlankM,
  lit(tex.spruce_door_bottom), lit(tex.spruce_door_top)]
{
  const top = mesh(new T.BoxGeometry(0.07, 0.95, 0.96), doorMats, 0, 1.42, 0.48, doorPivot)
  const bot = mesh(new T.BoxGeometry(0.07, 0.95, 0.96), doorMats, 0, 0.48, 0.48, doorPivot)
  top.castShadow = bot.castShadow = true
}
// Beds along the west wall.
function bedG(z, blanketColor) {
  const g = new T.Group()
  g.position.set(-18.1, 0, z)
  room.add(g)
  box(sprucePlankM, 0, 0.28, 0, 0.95, 0.3, 2.0, g)
  box(lit(tex.white_wool), 0, 0.45, 0, 0.88, 0.14, 1.9, g)
  box(lit(tex.white_bed_foot_up), 0, 0.55, -0.72, 0.7, 0.12, 0.42, g)
  box(new T.MeshLambertMaterial({ map: tex.white_wool, color: blanketColor }), 0, 0.53, 0.42, 0.9, 0.08, 1.05, g)
  return g
}
bedG(9.4, 0x9c3226)
bedG(11.6, 0x33548c)
// Furnace (SE corner, front facing into the room).
const furnaceG = new T.Group()
furnaceG.position.set(-15.95, 0, 12.05)
furnaceG.rotation.y = 2.35
room.add(furnaceG)
{
  const side = lit(tex.furnace_side), top = lit(tex.furnace_top),
    front = lit(tex.furnace_front_on, 0xffffff, { emissive: 0xff7722, emissiveMap: tex.furnace_front_on, emissiveIntensity: 0.55 })
  const m = mesh(new T.BoxGeometry(0.95, 0.95, 0.95), [side, side, top, side, front, side], 0, 0.48, 0, furnaceG)
  m.castShadow = m.receiveShadow = true
}
const furnaceLight = new T.PointLight(0xff8c3a, 0, 5.5)
furnaceLight.position.set(-16.3, 0.9, 11.7)
room.add(furnaceLight)
const furnaceGlow = glow(-16.15, 0.62, 11.62, 0.85, 0xff9526, 0, room)
// Crafting table (SW corner).
const craftG = new T.Group()
craftG.position.set(-18.0, 0, 12.1)
room.add(craftG)
{
  const side = lit(tex.crafting_table_side), top = lit(tex.crafting_table_top), front = lit(tex.crafting_table_front)
  const m = mesh(new T.BoxGeometry(0.9, 0.85, 0.9), [side, side, top, side, front, side], 0, 0.43, 0, craftG)
  m.castShadow = m.receiveShadow = true
}
// Chest (NE corner) — the cake comes from here.
const chestG = new T.Group()
chestG.position.set(-15.95, 0, 8.95)
chestG.rotation.y = -0.5
room.add(chestG)
box(sprucePlankM, 0, 0.3, 0, 0.9, 0.55, 0.6, chestG)
box(lit(tex.oak_log), 0, 0.62, 0, 0.94, 0.16, 0.64, chestG)
box(flat(0x8a8f96), 0, 0.52, 0.33, 0.12, 0.18, 0.04, chestG)
// Dining table.
const tableG = new T.Group()
tableG.position.set(-17.0, 0, 10.55)
room.add(tableG)
box(sprucePlankM, 0, 0.76, 0, 1.7, 0.08, 0.95, tableG)
for (const dx of [-0.72, 0.72]) for (const dz of [-0.36, 0.36])
  box(lit(tex.oak_log), dx, 0.36, dz, 0.12, 0.72, 0.12, tableG)
// Carpet, lantern, wall torch, frosty window.
box(new T.MeshLambertMaterial({ map: tex.white_wool, color: 0x7e2a20 }), -17.0, 0.08, 10.55, 2.6, 0.04, 3.2, room)
const lanternG = new T.Group()
lanternG.position.set(-17.0, 2.95, 10.55)
room.add(lanternG)
box(flat(0x2b2b30), 0, -0.16, 0, 0.05, 0.32, 0.05, lanternG)
const lanternMesh = mesh(new T.BoxGeometry(0.3, 0.36, 0.3), lit(tex.lantern, 0xffffff, { emissive: 0xffb45e, emissiveMap: tex.lantern, emissiveIntensity: 0.7 }), 0, -0.5, 0, lanternG)
lanternMesh.castShadow = true
const lanternLight = new T.PointLight(0xffc36b, 0, 6)
lanternLight.position.set(-17.0, 2.35, 10.55)
room.add(lanternLight)
const lanternGlow = glow(-17.0, 2.42, 10.55, 1.15, 0xffbe5a, 0, room)
const torchG = new T.Group()
torchG.position.set(-15.62, 1.95, 9.55)
torchG.rotation.z = 0.28
room.add(torchG)
box(lit(tex.oak_log), 0, -0.28, 0, 0.07, 0.55, 0.07, torchG)
const torchFlame = new T.Sprite(new T.SpriteMaterial({ map: tex.flame, depthWrite: false, transparent: true }))
torchFlame.scale.setScalar(0.26)
torchFlame.position.y = 0.12
torchG.add(torchFlame)
const torchLight = new T.PointLight(0xff932f, 0, 5)
torchLight.position.set(-15.85, 2.0, 9.55)
room.add(torchLight)
const winG = new T.Group()
winG.position.set(-15.48, 1.95, 11.9)
winG.rotation.y = -PI / 2
room.add(winG)
mesh(plane, flat(0x27334d), 0, 0, -0.02, winG).scale.set(1.05, 0.85, 1)
mesh(plane, new T.MeshLambertMaterial({ map: tex.glass, transparent: true, opacity: 0.55, color: 0xcfe4ff }), 0, 0, 0, winG).scale.set(1.05, 0.85, 1)
box(lit(tex.oak_log), 0, 0.47, 0.01, 1.2, 0.09, 0.05, winG)
box(lit(tex.oak_log), 0, -0.47, 0.01, 1.2, 0.09, 0.05, winG)
box(lit(tex.oak_log), -0.57, 0, 0.01, 0.09, 1.0, 0.05, winG)
box(lit(tex.oak_log), 0.57, 0, 0.01, 0.09, 1.0, 0.05, winG)

// Cake builder (geometry over pack textures): plate, white sponge, cherries, candles.
function makeCake() {
  const g = new T.Group()
  const plate = mesh(new T.CylinderGeometry(0.4, 0.34, 0.05, 18), lit(tex.oak_log_top), 0, 0.025, 0, g)
  const spongeSide = lit(tex.white_wool, 0xf5ead2)
  const spongeTop = lit(tex.white_bed_foot_up, 0xfff6e0)
  const sponge = mesh(new T.CylinderGeometry(0.33, 0.33, 0.24, 18), [spongeSide, spongeTop, spongeSide], 0, 0.17, 0, g)
  sponge.castShadow = true
  const cherryM = new T.MeshLambertMaterial({ color: 0xb02318 })
  for (let i = 0; i < 6; i++) {
    const a = i * PI / 3
    mesh(new T.SphereGeometry(0.045, 8, 6), cherryM, cos(a) * 0.2, 0.3, sin(a) * 0.2, g).castShadow = true
  }
  const flames = []
  for (const [cx, cz] of [[0, 0], [0.13, 0.07], [-0.13, -0.07]]) {
    mesh(new T.CylinderGeometry(0.018, 0.018, 0.11, 6), lit(tex.white_wool), cx, 0.34, cz, g)
    const f = new T.Sprite(new T.SpriteMaterial({ map: tex.flame, depthWrite: false, transparent: true }))
    f.scale.setScalar(0.13)
    f.position.set(cx, 0.45, cz)
    g.add(f)
    flames.push(f)
  }
  g.userData.flames = flames
  return g
}
function makeBittenCake() {
  const g = makeCake()
  g.remove(g.children[2])
  const spongeSide = lit(tex.white_wool, 0xf5ead2), spongeTop = lit(tex.white_bed_foot_up, 0xfff6e0)
  const geo = new T.CylinderGeometry(0.33, 0.33, 0.24, 18, 1, false, 0.7, PI * 1.62)
  const m = mesh(geo, [spongeSide, spongeTop, spongeSide], 0, 0.17, 0, g)
  m.castShadow = true
  return g
}
const carryCake = makeCake()
scene.add(carryCake)
const tableCake = makeCake()
tableCake.position.set(-17.0, 0.8, 10.55)
scene.add(tableCake)
const bittenCake = makeBittenCake()
bittenCake.position.copy(tableCake.position)
bittenCake.rotation.y = 3.4
scene.add(bittenCake)
const candleLight = new T.PointLight(0xffc36b, 0, 3.2)
candleLight.position.set(-17.0, 1.35, 10.55)
scene.add(candleLight)

// ------------------------------------------------------------------ forest
function spruce(x, z, s) {
  const g = new T.Group()
  g.position.set(x, topAt(Math.floor(x), Math.floor(z)), z)
  g.rotation.y = rand() * PI * 2
  g.scale.setScalar(s)
  scene.add(g)
  box(lit(tex.spruce_log), 0, 1.6, 0, 0.32, 3.2, 0.32, g)
  const layers = [[2.5, 0.9, 2.9], [2.0, 0.85, 3.7], [1.5, 0.8, 4.5], [0.95, 0.75, 5.25]]
  for (const [w, h, y] of layers) box(leafM, 0, y, 0, w, h, w, g)
  box(lit(tex.snow), 0, 5.72, 0, 0.7, 0.22, 0.7, g)
  return g
}
let planted = 0, guard = 0
while (planted < 44 && guard++ < 600) {
  const x = -30 + rand() * 60, z = -30 + rand() * 60
  if (LAKE(x, z) || LAKE_RIM(x, z) || HILL(x, z)) continue
  if (Math.hypot(x + 13.5, z - 0.5) < 8 || Math.hypot(x - 4.5, z + 3.5) < 5) continue
  if (x > -16 && x < -6 && z > 7 && z < 14) continue
  if (x > -10 && x < 12 && z > -5 && z < 8) continue
  spruce(x, z, 0.85 + rand() * 0.5)
  planted++
}
for (let i = 0; i < 10; i++) {
  const x = -28 + rand() * 56, z = -28 + rand() * 56
  if (LAKE(x, z) || HILL(x, z) || Math.hypot(x + 13.5, z) < 6) continue
  const g = new T.Group()
  g.position.set(x, Math.max(0, topAt(Math.floor(x), Math.floor(z))), z)
  scene.add(g)
  box(cobbleM, 0, 0.25, 0, 0.9, 0.5, 0.8, g)
  box(cobbleM, 0.5, 0.55, 0.2, 0.55, 0.4, 0.5, g).rotation.y = 0.6
}
// Grass tufts (instanced crossed planes).
{
  const pg = new T.BufferGeometry()
  const quadA = new T.PlaneGeometry(0.7, 0.55).translate(0, 0.27, 0)
  const quadB = quadA.clone().rotateY(PI / 2)
  const pos = [], nor = [], uv = [], idx = []
  for (const q of [quadA, quadB]) {
    const base = pos.length / 3
    pos.push(...q.attributes.position.array)
    nor.push(...q.attributes.normal.array)
    uv.push(...q.attributes.uv.array)
    for (const i of q.index.array) idx.push(i + base)
  }
  pg.setAttribute('position', new T.Float32BufferAttribute(pos, 3))
  pg.setAttribute('normal', new T.Float32BufferAttribute(nor, 3))
  pg.setAttribute('uv', new T.Float32BufferAttribute(uv, 2))
  pg.setIndex(idx)
  const inst = new T.InstancedMesh(pg, plantM, 340)
  const m4 = new T.Matrix4(), e = new T.Euler(), q = new T.Quaternion(), v = new T.Vector3(), sc = new T.Vector3()
  let placed = 0, tries = 0
  while (placed < 340 && tries++ < 3000) {
    const x = -30 + rand() * 60, z = -30 + rand() * 60
    if (LAKE(x, z) || LAKE_RIM(x, z) || ROOM(Math.floor(x), Math.floor(z))) continue
    if (Math.hypot(x + 13.5, z - 0.5) < 6.5 || (x > -11 && x < 11 && z > 2 && z < 7.5)) continue
    e.set(0, rand() * PI, 0); q.setFromEuler(e)
    v.set(x, topAt(Math.floor(x), Math.floor(z)), z)
    const s = 0.42 + rand() * 0.38
    sc.set(s, s, s)
    m4.compose(v, q, sc)
    inst.setMatrixAt(placed++, m4)
  }
  inst.count = placed
  inst.receiveShadow = true
  scene.add(inst)
}

// Falling snow + blizzard streaks (storm).
const SNOW_N = 850
const snowGeo = new T.BufferGeometry()
const snowPos = new Float32Array(SNOW_N * 3)
const snowSeed = []
for (let i = 0; i < SNOW_N; i++) snowSeed.push([rand() * 56 - 28, rand() * 15, rand() * 56 - 28, 0.6 + rand() * 0.8])
snowGeo.setAttribute('position', new T.BufferAttribute(snowPos, 3))
const snowPoints = new T.Points(snowGeo, new T.PointsMaterial({ map: tex.generic_5, color: 0xffffff, size: 0.09, transparent: true, opacity: 0.85, depthWrite: false, sizeAttenuation: true }))
snowPoints.frustumCulled = false
scene.add(snowPoints)
function updateSnow(t, storm) {
  const arr = snowGeo.attributes.position.array
  const drift = storm * 6
  for (let i = 0; i < SNOW_N; i++) {
    const [x, y, z, sp] = snowSeed[i]
    let px = (x + t * (0.7 + drift) * sp + 28) % 56 - 28
    let py = (y - t * (1.1 + storm * 2.2) * sp) % 15
    if (py < 0) py += 15
    arr[i * 3] = px
    arr[i * 3 + 1] = py
    arr[i * 3 + 2] = z + 0.4 * sin(t * 0.9 + i)
  }
  snowGeo.attributes.position.needsUpdate = true
}
const streakMesh = new T.InstancedMesh(new T.BoxGeometry(0.022, 0.022, 0.6), new T.MeshBasicMaterial({ color: 0xeef4ff, transparent: true, opacity: 0 }), 620)
streakMesh.frustumCulled = false
scene.add(streakMesh)
const streakSeed = []
for (let i = 0; i < 620; i++) streakSeed.push([rand() * 52 - 26, rand() * 8 + 0.3, rand() * 52 - 26, 0.75 + rand() * 0.7])
const streakQuat = new T.Quaternion().setFromUnitVectors(new T.Vector3(0, 0, 1), new T.Vector3(7.5, -2.4, 1.6).normalize())
const _m4 = new T.Matrix4(), _v = new T.Vector3(), _s = new T.Vector3(1, 1, 1)
function updateStreaks(t, storm) {
  streakMesh.material.opacity = 0.55 * storm
  streakMesh.visible = storm > 0.03
  if (!streakMesh.visible) return
  for (let i = 0; i < 620; i++) {
    const [x, y, z, sp] = streakSeed[i]
    const px = ((x + t * 7.5 * sp + 26) % 52) - 26
    let py = (y - t * 2.4 * sp) % 8.3
    if (py < 0) py += 8.3
    const pz = ((z + t * 1.6 * sp + 26) % 52) - 26
    _v.set(px, py + 0.15, pz)
    _s.set(1, 1, 0.8 + sp * 0.7)
    _m4.compose(_v, streakQuat, _s)
    streakMesh.setMatrixAt(i, _m4)
  }
  streakMesh.instanceMatrix.needsUpdate = true
}

// Rotate the dining table so its long axis runs north-south.
tableG.rotation.y = PI / 2

// ------------------------------------------------------------------ actors
function actor(name) {
  const root = new T.Group(),
    skin = lit(tex[name])
  scene.add(root)
  const head = part(root, skin, 0, 24, 0, 0, 0, 8, 8, 8)
  if (name === 'herobrine')
    for (const x of [-0.125, 0.125]) {
      mesh(plane, flat(0xffffff), x, 0.21875, 0.251, head).scale.set(0.125, 0.0625, 1)
      mesh(
        plane,
        new T.MeshBasicMaterial({ map: haloMap, color: 0xc9faff, transparent: true, opacity: 0.32, blending: T.AdditiveBlending, depthWrite: false }),
        x, 0.21875, 0.252, head,
      ).scale.set(0.218, 0.133, 1)
    }
  part(root, skin, 0, 24, 0, 16, 16, 8, 12, 4)
  const arms = [
    part(root, skin, -6, 24, 0, 40, 16, 4, 12, 4),
    part(root, skin, 6, 24, 0, 32, 48, 4, 12, 4),
  ]
  const legs = [
    part(root, skin, -2, 12, 0, 0, 16, 4, 12, 4),
    part(root, skin, 2, 12, 0, 16, 48, 4, 12, 4),
  ]
  for (const arm of arms) {
    arm.position.y -= 0.09
    for (const m of arm.children) m.position.y += 0.09
  }
  root.traverse((o) => { if (o.isMesh && o.material.isMeshLambertMaterial) o.castShadow = true })
  return { root, arms, legs, head }
}
const hero = actor('herobrine'), steve = actor('Steve')
for (const a of [hero, steve]) {
  const shadow = mesh(plane, new T.MeshBasicMaterial({ map: haloMap, depthWrite: false, color: 0x17142b, transparent: true, opacity: 0.87 }), 0.02, 0.009, 0.02, a.root)
  shadow.rotation.x = -PI / 2
  shadow.scale.set(1.74, 1.34, 1)
  a.shadow = shadow
}
// Steve's right eye (white): a surface plane on his right eye (head-local -X,
// the wearer's right for a +Z-facing rig). Shown only in his lake reflection
// (his real face is turned away from camera then) and for real at the twist.
const steveEye = mesh(plane, flat(0xffffff), -0.125, 0.21875, 0.253, steve.head)
steveEye.scale.set(0.125, 0.0625, 1)
steveEye.visible = false
const steveEyeGlow = mesh(plane, new T.MeshBasicMaterial({ map: haloMap, color: 0xd8f4ff, transparent: true, opacity: 0, blending: T.AdditiveBlending, depthWrite: false }), -0.125, 0.21875, 0.254, steve.head)
steveEyeGlow.scale.set(0.2, 0.13, 1)
const reflCanvas = document.createElement('canvas'); reflCanvas.width = reflCanvas.height = 128
const rc = reflCanvas.getContext('2d')
const px = (x, y, w, h, c) => { rc.fillStyle = c; rc.fillRect(x * 16, y * 16, w * 16, h * 16) }
for (let y = 0; y < 8; y++) for (let x = 0; x < 8; x++) px(x, y, 1, 1, '#b0825a')
for (let x = 0; x < 8; x++) { px(x, 0, 1, 1, '#2e2119'); px(x, 1, 1, 1, '#3a2a1c') }
px(0, 2, 1, 1, '#3a2a1c'); px(7, 2, 1, 1, '#3a2a1c'); px(0, 3, 1, 1, '#3a2a1c'); px(7, 3, 1, 1, '#3a2a1c')
px(1, 3, 2, 1, '#ffffff')
px(5, 3, 1, 1, '#463c8a'); px(6, 3, 1, 1, '#ffffff')
px(3, 4, 2, 1, '#9a6f4b'); px(3, 5, 2, 1, '#6e4a33'); px(2, 5, 1, 1, '#8a5f42'); px(5, 5, 1, 1, '#8a5f42')
rc.globalCompositeOperation = 'destination-in'; rc.beginPath(); rc.roundRect(2, 2, 124, 124, 26); rc.fill()
const reflFaceTex = new T.CanvasTexture(reflCanvas); reflFaceTex.wrapT = T.RepeatWrapping; reflFaceTex.repeat.y = -1; reflFaceTex.offset.y = 1
const reflFace = mesh(new T.PlaneGeometry(0.62, 0.62).rotateX(-PI / 2), new T.MeshBasicMaterial({ map: reflFaceTex, color: 0xdcebf8, transparent: true, opacity: 0, depthWrite: false }), 6.15, 0.025, -5.1)
reflFace.rotation.y = -0.73; reflFace.renderOrder = 4
// Pickaxe gripped on Herobrine's right hand (Episode 1 grip: handle at (3,12)).
const heroPick = heldItem(tex.iron_pickaxe, hero.arms[0], 3, 12, 0.72)
heroPick.position.set(0, -0.64, 0.04)
heroPick.rotation.set(-0.9, 0.75, 0.35)

// ------------------------------------------------------------------ movers
function makeMover(list) {
  const segs = []
  let total = 0
  for (let i = 1; i < list.length; i++) {
    const [t0, x0, z0] = list[i - 1], [t1, x1, z1] = list[i]
    const len = Math.hypot(x1 - x0, z1 - z0)
    segs.push({ t0, t1, x0, z0, x1, z1, len, before: total })
    total += len
  }
  return function mover(t) {
    let s = segs.find((v) => t <= v.t1) || segs.at(-1)
    const u = clamp01((t - s.t0) / Math.max(0.001, s.t1 - s.t0))
    const eu = smoother(u)
    const x = s.x0 + (s.x1 - s.x0) * eu, z = s.z0 + (s.z1 - s.z0) * eu
    const travelled = s.before + s.len * eu
    const phase = (travelled / 1.1) * PI
    const speed = s.len / Math.max(0.001, s.t1 - s.t0)
    const env = Math.sin(PI * clamp01(u)) ** 0.6
    const amp = 0.5 * Math.min(1, speed / 1.5) * (s.len > 0.04 ? env : 0)
    const moving = s.len > 0.04 && u > 0.01 && u < 0.99 && speed > 0.08
    let heading = Math.atan2(s.x1 - s.x0, s.z1 - s.z0)
    if (s.len < 0.04) {
      const p = segs.filter((v) => v.len >= 0.04 && v.t1 <= s.t0).at(-1)
      heading = p ? Math.atan2(p.x1 - p.x0, p.z1 - p.z0) : heading
    }
    return {
      x, z, heading, speed, moving,
      stride: (amp * Math.asin(0.96 * sin(phase))) / Math.asin(0.96),
      swingFoot: -cos(phase) * env * Math.min(1, speed),
      lift: moving ? 0.042 * sin(phase) ** 2 * env : 0,
      phase,
    }
  }
}
const steveMover = makeMover([
  [0, -13.2, 1.6], [9, -12.7, 1.2], [16, -12.7, 1.2], [29, 3.8, -3.0], [35, 3.8, -3.0],
  [38, 6.8, -5.8], [46, 6.8, -5.8], [50, -0.5, 2.8], [55, -7.5, 8.6], [60, -11.8, 10.3],
  [63.5, -15.9, 10.6], [67, -15.95, 10.9], [92, -15.95, 10.9], [96, -15.9, 11.15], [100, -15.95, 10.55],
  [118, -15.95, 10.55], [123, -16.95, 11.1], [150, -16.95, 11.1],
])
const heroMover = makeMover([
  [0, -16.5, -9.5], [9, -12.9, -0.9], [16, -12.9, -0.9], [29, 7.0, -3.9], [46, 7.0, -3.9],
  [50.5, -1.0, 3.2], [55.5, -7.8, 8.8], [60, -12.0, 10.3], [63.5, -16.3, 11.0],
  [65, -15.85, 9.3], [67, -17.9, 9.4], [92, -17.9, 9.4], [94, -18.25, 10.35], [96, -17.25, 11.2], [98.5, -17.05, 11.2],
  [101.5, -17.0, 11.2], [104, -17.0, 11.2], [108, -18.25, 10.35], [112, -17.9, 9.4], [150, -17.9, 9.4],
])
const steveFace = (t) => keysA(t, [
  [0, 2.5], [8.5, 2.5], [11, 3.02], [29, 1.15], [38, 2.41], [46, 2.41], [63, -2.2],
  [67, -2.23], [92, -2.23], [100, -1.57], [118, -1.57], [123, -0.6], [130, -0.6], [136, 2.14], [150, 2.14],
])
const heroFace = (t) => keysA(t, [
  [0, 0.8], [9, -0.12], [14, -0.12], [16, 1.95], [29, 1.95], [32, -1.98], [44, -1.98], [46, 2.6],
  [63, -2.04], [67, 0.75], [92, 0.75], [98.5, -2.8], [101, -2.9], [104, -3.0], [112, 1.84], [150, 1.84],
])
function facingOf(mv, t, faceFn) {
  const idle = faceFn(t)
  const blend = clamp01(mv.speed / 0.9) * (mv.moving ? 1 : 0.25)
  return lerpA(idle, mv.heading, blend * 0.85)
}

// ------------------------------------------------------------------ captions
const lines = [
  [2.0, 5.5, 1, 'Still at the generator, little brother?'],
  [6.5, 9.0, 0, 'The snowman missed you.'],
  [10.8, 14.2, 1, "Storm's coming. To the lake, quick."],
  [23.5, 26.5, 1, 'First snow on the ice. Look closer.'],
  [40.3, 43.2, 0, 'Herobrine... my reflection. My eye is white.'],
  [43.8, 46.2, 1, 'I see it. Stay close to me.'],
  [47.5, 50.5, 1, "Inside. Now, don't let go!"],
  [70.5, 74.0, 0, 'I lied before. I was scared.'],
  [78.5, 82.5, 1, "I know, little brother. I'm here."],
  [103.8, 107.3, 1, 'Happy New Year, little brother.'],
  [108.8, 111.3, 0, 'Happy New Year, Herobrine.'],
  [123.5, 126.5, 0, 'Best storm ever, huh?'],
]
const talkH = (t) => lines.reduce((v, [a, b, h]) => v + h * pulse(t, a, Math.max(a + 0.01, b - 0.3), 0.15), 0)
const talkS = (t) => lines.reduce((v, [a, b, h]) => v + (1 - h) * pulse(t, a, Math.max(a + 0.01, b - 0.3), 0.15), 0)

// Footprints from sampled mover contacts (deterministic).
function collectPrints(mover, faceFn) {
  const out = []
  let prevPhase = mover(0).phase, pos = mover(0)
  for (let t = 0.1; t < 60; t += 0.05) {
    const p = mover(t)
    if (p.moving && Math.floor(p.phase / PI) !== Math.floor(prevPhase / PI)) {
      out.push({ time: t, x: p.x, z: p.z, heading: p.heading })
    }
    prevPhase = p.phase
  }
  return out
}
const printLists = [collectPrints(steveMover), collectPrints(heroMover)]
const printMeshes = []
for (const list of printLists)
  for (const pr of list) {
    const m = mesh(plane, new T.MeshBasicMaterial({ color: 0x9db4cc, transparent: true, opacity: 0, depthWrite: false }), pr.x, 0.015, pr.z)
    m.rotation.x = -PI / 2
    m.rotation.z = pr.heading + PI
    m.scale.set(0.24, 0.34, 1)
    m.visible = false
    printMeshes.push({ m, ...pr })
  }
// Breath puffs (world-anchored at each head, absolute every frame).
function makeBreath() {
  const arr = []
  for (let i = 0; i < 2; i++) {
    const s = new T.Sprite(new T.SpriteMaterial({ map: tex.splash_1, transparent: true, opacity: 0, depthWrite: false }))
    s.scale.setScalar(0.2)
    scene.add(s)
    arr.push(s)
  }
  return arr
}
const breathS = makeBreath(), breathH = makeBreath()
// Ice chips + shock rings for the two pickaxe taps.
const TAPS = [31.6, 34.4]
const chips = []
for (let i = 0; i < 16; i++) {
  const m = box(iceM, 0, -5, 0, 0.07, 0.05, 0.07)
  m.visible = false
  chips.push(m)
}
const rings = TAPS.map(() => {
  const m = mesh(new T.RingGeometry(0.1, 0.3, 28), new T.MeshBasicMaterial({ color: 0xdff2ff, transparent: true, opacity: 0, depthWrite: false, side: T.DoubleSide }), 6.22, 0.03, -4.23)
  m.rotation.x = -PI / 2
  m.visible = false
  return m
})

// Lightning: double-pulse flashes, deterministic.
const FLASHES = [50.3, 57.9, 63.0, 131.0, 137.6]
function lightning(t) {
  let f = 0
  for (const ft of FLASHES) {
    const dt = t - ft
    if (dt > 0 && dt < 1.4) f += Math.exp(-dt * 10) + 0.65 * Math.exp(-Math.max(0, dt - 0.17) * 13) * (dt > 0.17 ? 1 : 0)
  }
  return Math.min(1.4, f)
}

// ------------------------------------------------------------------ cameras
const SHOTS = [
  [0, 16, [[0, -6.2, 2.35, 8.4], [16, -9.4, 2.15, 6.0]], [[0, -13.4, 1.05, 0.0], [16, -12.9, 1.0, 0.5]], 62],
  [16, 30, [[16, -9.0, 2.6, 5.4], [23, -4.6, 2.35, 2.6], [30, 2.6, 2.0, 0.2]], [[16, -11.8, 1.1, 0.3], [23, -1.8, 1.05, -2.0], [30, 4.9, 1.0, -4.3]], 60],
  [30, 35.5, [[30, 8.6, 1.7, -1.0], [35.5, 8.1, 1.6, -1.6]], [[30, 5.9, 0.9, -4.3], [35.5, 5.8, 0.9, -4.2]], 58],
  [35.5, 46, [[35.5, 3.5, 1.75, -2.2], [41, 3.9, 1.62, -2.6], [46, 4.0, 1.6, -2.7]], [[35.5, 6.2, 0.05, -5.3], [46, 6.3, 0.05, -5.35]], 66],
  [46, 60, [[46, 8.8, 2.0, -0.5], [52, 1.5, 2.2, 5.5], [57, -6.0, 2.1, 11.5], [60, -10.8, 1.9, 13.6]], [[46, 5.2, 1.1, -4.6], [52, -1.5, 1.1, 2.5], [57, -8.5, 1.1, 9.0], [60, -13, 1.2, 10.5]], 64],
  [60, 66, [[60, -17.6, 2.1, 8.85], [66, -17.5, 2.0, 9.0]], [[60, -16.2, 1.05, 10.5], [66, -16.3, 1.05, 10.7]], 62],
  [66, 80, [[66, -15.95, 1.85, 8.9], [80, -16.0, 1.8, 9.05]], [[66, -15.95, 1.32, 10.85], [80, -16.0, 1.34, 10.9]], 50],
  [80, 92, [[80, -15.9, 2.0, 11.9], [92, -15.95, 1.95, 11.8]], [[80, -17.9, 1.25, 9.45], [92, -17.95, 1.28, 9.5]], 58],
  [92, 118, [[92, -16.05, 2.05, 8.95], [105, -16.1, 2.0, 9.1], [118, -16.15, 1.95, 9.2]], [[92, -17.15, 1.0, 10.6], [105, -17.1, 0.95, 10.65], [118, -17.1, 1.0, 10.65]], 60],
  [118, 150, [[118, -15.85, 2.05, 11.25], [132, -15.9, 1.95, 10.9], [139, -15.75, 1.88, 10.45], [150, -15.72, 1.88, 10.35]], [[118, -16.7, 1.05, 11.0], [132, -16.85, 1.2, 11.1], [139, -16.9, 1.48, 11.15], [150, -16.9, 1.48, 11.15]], [[118, 56], [139, 52], [150, 52]]],
]
const _look = new T.Vector3()
function applyCamera(t, storm) {
  const shot = SHOTS.find(([a, b]) => t >= a && t < b) || SHOTS.at(-1)
  const [a, b, camK, lookK, fov] = shot
  let p, l
  if (t >= 46 && t < 60) {
    const sm = steveMover(t), hm = heroMover(t)
    const dx = Math.sin(sm.heading), dz = Math.cos(sm.heading)
    const rx = Math.cos(sm.heading), rz = -Math.sin(sm.heading)
    p = [sm.x - dx * 3.6 + rx * 2.0, 1.78, sm.z - dz * 3.6 + rz * 2.0]
    l = [(sm.x + hm.x) / 2 + dx * 1.1, 1.02, (sm.z + hm.z) / 2 + dz * 1.1]
  } else {
    p = keysV(t, camK); l = keysV(t, lookK)
  }
  if (t < 60 && storm > 0.05) {
    const g = storm * 0.035
    p[0] += g * (sin(t * 7.3) + 0.6 * sin(t * 13.7))
    p[1] += g * (sin(t * 9.1 + 2) + 0.6 * sin(t * 17.3))
  }
  camera.position.set(p[0], p[1], p[2])
  _look.set(l[0], l[1], l[2])
  camera.lookAt(_look)
  camera.fov = Array.isArray(fov) ? keys(t, fov) : fov
  camera.updateProjectionMatrix()
}

// ------------------------------------------------------------------ animate
const FOG_DAY = new T.Color(0xd6c8db), FOG_STORM = new T.Color(0x767f96), FOG_NIGHT = new T.Color(0x10182c)
const fadeEl = document.querySelector('#fade')
function limbs(a, mv, facing, t, o = {}) {
  const amp = o.amp ?? 1
  a.legs.forEach((leg, i) => {
    const ang = (i ? 1 : -1) * mv.stride * amp
    const side = i ? 1 : -1
    const lateral = -mv.stride * sin(mv.heading - facing)
    leg.rotation.x = ang * cos(mv.heading - facing) + (o.legAdd?.[i] || 0)
    leg.rotation.z = side * 0.78 * Math.max(0, lateral)
    const full = Math.hypot(leg.rotation.x, leg.rotation.z)
    leg.position.y = 0.75 - mv.lift - 0.75 * (1 - cos(full)) + 0.105 * Math.abs(sin(full)) + 0.052 * Math.max(0, side * mv.swingFoot) ** 2
  })
  a.arms[0].rotation.x = mv.stride * 0.91 * amp + (o.arm0 || 0)
  a.arms[1].rotation.x = -mv.stride * 0.91 * amp + (o.arm1 || 0)
  a.arms[0].rotation.z = o.arm0z ?? -0.07
  a.arms[1].rotation.z = o.arm1z ?? 0.08
}
function tapPose(t) {
  let raise = 0, strike = 0
  for (const t0 of TAPS) {
    if (t >= t0 - 1.15 && t < t0) raise = Math.max(raise, smoother((t - t0 + 1.15) / 1.15))
    else if (t >= t0 && t < t0 + 0.16) { raise = 1; strike = Math.max(strike, smoother((t - t0) / 0.16)) }
    else if (t >= t0 + 0.16 && t < t0 + 0.8) { strike = Math.max(strike, 1 - smoother((t - t0 - 0.16) / 0.64)) }
  }
  return { raise, strike }
}
function animate(t) {
  const storm = ramp(t, 44, 52)
  const night = ramp(t, 57, 67)
  const flash = lightning(t)
  dusk(t, storm, night, flash)
  hemi.intensity = 1.54 * (1 - 0.42 * storm) * (1 - 0.86 * night)
  amb.intensity = 0.24 * (1 - 0.5 * storm) * (1 - 0.8 * night) + 0.02 + flash * 0.22 * (t < 66 ? 1 : 0.12)
  scene.fog.color.copy(FOG_DAY).lerp(FOG_STORM, storm).lerp(FOG_NIGHT, night)
  scene.fog.near = 5 - 2 * storm - 1.5 * night
  scene.fog.far = 88 - 52 * storm - 30 * night
  updateSnow(t, storm)
  snowPoints.visible = t < 61
  updateStreaks(t, t < 62 ? storm : 0)

  const sp = steveMover(t), hp = heroMover(t)
  const sFace = facingOf(sp, t, steveFace), hFace = facingOf(hp, t, heroFace)
  const th = talkH(t), ts = talkS(t)

  // ---- Steve pose
  {
    const bow = clamp01(ramp(t, 36.8, 38.6) - ramp(t, 43.9, 45.6) + (ramp(t, 36.8, 38.6) - ramp(t, 36.8, 38.6))) // 0..1 via ramps below
    const bowAmt = ramp(t, 36.8, 38.6) * (1 - ramp(t, 43.9, 45.6))
    const runLean = 0.17 * storm * (sp.moving && t < 64 ? 1 : 0)
    const bite = pulse(t, 112.3, 115.0, 0.45)
    steve.root.position.set(sp.x, sp.lift - 0.05 * bowAmt, sp.z)
    steve.root.rotation.set(0.5 * bowAmt + runLean, sFace + 0.09 * sp.stride, 0.025 * sin(t * 0.9))
    steve.shadow.position.y = 0.009 - sp.lift + 0.05 * bowAmt
    limbs(steve, sp, sFace, t, {
      amp: (1 - bowAmt) * (t >= 46 && t < 64 ? 1.15 : 1),
      arm0: 0.55 * bowAmt - 0.05 * sin(t * 1.7) * (sp.moving ? 0 : 1),
      arm1: 0.55 * bowAmt - 1.85 * bite,
      arm0z: -0.07 - 0.1 * bowAmt,
      arm1z: 0.08 + 0.08 * bowAmt,
    })
    steve.head.rotation.set(
      0.1 + 0.3 * bowAmt + 0.3 * bite + (0.014 + 0.05 * ts) * sin(t * 6.2 + 2) + 0.05 * th * (0.5 + 0.5 * sin(t * 3.3)),
      0.09 * sin(t * 1.6) - 0.18 * pulse(t, 70.5, 74, 0.5),
      0.045 * sin(t * 1.3),
    )
  }
  // ---- Herobrine pose
  {
    const tap = tapPose(t)
    const carry = ramp(t, 97.6, 98.4) * (1 - ramp(t, 101.7, 102.5))
    const bendP = pulse(t, 96.3, 97.7, 0.4)
    const placeP = pulse(t, 101.1, 102.4, 0.35)
    const point = pulse(t, 47.3, 50.3, 0.4)
    const runLean = 0.15 * storm * (hp.moving && t < 64 ? 1 : 0)
    hero.root.position.set(hp.x, hp.lift, hp.z)
    hero.root.rotation.set(0.3 * bendP + 0.28 * placeP + 0.24 * tap.strike - 0.07 * tap.raise + runLean, hFace + 0.09 * hp.stride, 0.025 * sin(t * 0.85 + 1))
    hero.shadow.position.y = 0.009 - hp.lift
    const arm0base = hp.stride * 0.91 * (t >= 46 && t < 64 ? 1.15 : 1)
    const arm0tap = arm0base * (1 - tap.raise) * (1 - tap.strike) + (-2.25) * tap.raise * (1 - tap.strike) + (-0.52) * tap.strike
    limbs(hero, hp, hFace, t, {
      amp: t >= 46 && t < 64 ? 1.15 : 1,
      arm0: arm0tap - arm0base - 0.5 * bendP,
      arm1: -1.35 * point - 0.06 * sin(t * 1.9) * (hp.moving ? 0.3 : 1),
      arm0z: -0.07 - 0.22 * carry,
      arm1z: 0.08 + 0.22 * carry + 0.15 * point,
    })
    // Carry pose blends both arms forward under the cake.
    if (carry > 0) {
      hero.arms[0].rotation.x = arm0tap * (1 - carry) + (-0.92) * carry
      hero.arms[1].rotation.x = hero.arms[1].rotation.x * (1 - carry) + (-0.92) * carry
    }
    hero.head.rotation.set(
      0.05 + 0.34 * tap.strike - 0.12 * tap.raise + (0.014 + 0.05 * th) * sin(t * 6) + 0.09 * pulse(t, 47.3, 50.3, 0.4) * sin(t * 4),
      0.07 * sin(t * 1.8) + 0.5 * pulse(t, 140.3, 144, 1.1) + 0.35 * pulse(t, 133.2, 135.8, 0.7),
      0.07 * pulse(t, 78.5, 82.5, 0.5),
    )
    heroPick.visible = t >= 15 && t < 46.5
  }
  // Ice chips + rings at tap strikes.
  TAPS.forEach((t0, ti) => {
    const age = t - t0
    const show = age >= 0 && age < 0.55
    rings[ti].visible = show
    if (show) {
      const s = 1 + age * 6.5
      rings[ti].scale.set(s, s, 1)
      rings[ti].material.opacity = 0.5 * (1 - age / 0.55)
    }
    for (let i = 0; i < 8; i++) {
      const c = chips[ti * 8 + i]
      c.visible = show
      if (!show) continue
      const a = i * 2.39996
      c.position.set(6.22 + cos(a) * age * 1.7, 0.05 + age * (1.5 + (i % 4) * 0.35) - 5.2 * age * age, -4.23 + sin(a) * age * 1.7)
      c.rotation.set(i + age * 11, i * 2, age * 7)
    }
  })
  // White-eye beats.
  const reflEye = t >= 40.2 && t < 44.0 && !(t >= 41.3 && t < 41.45) && !(t >= 42.8 && t < 42.95)
  const twistEye = t >= 139.35 && t < 141.9 && !(t >= 140.05 && t < 140.18) && !(t >= 141.05 && t < 141.16)
  steveEye.visible = reflEye || twistEye
  steveEyeGlow.visible = steveEye.visible
  steveEyeGlow.material.opacity = twistEye ? 0.4 : reflEye ? 0.22 : 0
  reflFace.material.opacity = reflEye ? 0.68 : 0
  // Breath puffs.
  const breath = (arr, mv, face, off) => {
    arr.forEach((s, i) => {
      const a = (((t + off - i * 0.42) % 3.35) + 3.35) % 3.35 / 0.83
      const on = a >= 0 && a < 1
      s.visible = on && t < 62
      if (!on) return
      const fx = sin(face), fz = cos(face)
      s.position.set(mv.x + fx * (0.3 + 0.34 * a), 1.58 + 0.14 * a, mv.z + fz * (0.3 + 0.34 * a))
      s.material.opacity = (t < 62 ? 0.11 : 0.03) * sin(PI * a)
      s.scale.setScalar(0.09 + 0.24 * a)
    })
  }
  breath(breathS, sp, sFace, 0.4)
  breath(breathH, hp, hFace, 1.7)
  // Footprints.
  for (const pr of printMeshes) {
    const dt = t - pr.time
    const op = dt >= 0 && dt < 5.5 ? 0.2 * (1 - ramp(dt, 2, 5.5)) : 0
    pr.m.visible = op > 0.01
    if (pr.m.visible) pr.m.material.opacity = op
  }
  // Snowman watches the beats.
  snowHeadG.rotation.set(
    0.22 * pulse(t, 45, 53, 1.5),
    0.42 * pulse(t, 2, 9.5, 1.4) - 0.8 * pulse(t, 38.5, 45.5, 1.5) + 0.05 * sin(t * 0.8),
    0.1 * pulse(t, 38.5, 45.5, 1.2),
  )
  snowG.rotation.z = 0.015 * sin(t * 1.1)
  // Generator cycle (6 s): form, crack, break, pickup pops out.
  {
    const cyc = t % 6
    const s = Math.max(0.001, ramp(cyc, 0.15, 1.3))
    genRock.visible = cyc < 5.7
    genRock.scale.y = s
    genRock.position.y = -1 + 0.5 * s
    const stage = cyc >= 4.4 && cyc < 5.7 ? Math.min(4, Math.floor(((cyc - 4.4) / 1.3) * 5)) : -1
    genCracks.forEach((m, i) => { m.visible = i === stage && genRock.visible })
    genPickup.visible = cyc >= 5.7
    if (genPickup.visible) {
      const u = clamp01((cyc - 5.7) / 0.3)
      genPickup.position.set(0.35, 0.06 + 0.4 * sin(u * PI * 0.5), 0.85 + 0.25 * u)
      genPickup.rotation.y = t * 2.2
    }
    tex.lava_still.offset.y = -((t * 0.045) % 1)
    lavaMat.emissiveIntensity = 0.48 + 0.16 * sin(t * 5)
    genFire.intensity = 1.5 + 0.25 * sin(t * 7) + 0.15 * sin(t * 13)
    genHalo.material.opacity = 0.32 + 0.05 * sin(t * 6)
  }
  // Campfire dies as the storm arrives.
  {
    const alive = 1 - ramp(t, 45, 50)
    tex.campfire_fire.repeat.y = 1 / 8
    tex.campfire_fire.offset.y = 1 - (1 + (Math.floor(t * 10) % 8)) / 8
    campG.visible = alive > 0.02
    campLight.intensity = alive * (3.2 + 0.4 * sin(t * 15) + 0.26 * sin(t * 23))
    campHalo.material.opacity = alive * (0.36 + 0.05 * sin(t * 6))
    campFlames.forEach((m) => { m.opacity = alive })
    campWisps.forEach((m, i) => {
      const a = (t * 0.28 + i / 6) % 1
      m.visible = alive > 0.05
      m.position.set(0.3 * sin(i * 7 + t * 0.9) + a * 0.7, 0.65 + 2.1 * a, 0.12 * cos(i * 3 + t * 0.7))
      m.scale.setScalar(0.2 + a * 0.6)
      m.material.opacity = alive * 0.4 * sin(a * PI)
    })
  }
  // Door, interior lights, cake.
  {
    const openAmt = ramp(t, 60.4, 61.4) * (1 - ramp(t, 64.3, 65.3))
    let ang = -1.85 * openAmt
    const dt = t - 133.5
    const gust = ramp(t, 133.2, 133.8) * (1 - ramp(t, 134.6, 135.6))
    if (dt > 0 && dt < 0.9) ang += 0.05 * sin(dt * 42) * Math.exp(-dt * 5.5)
    doorPivot.rotation.y = ang
    const inRoom = ramp(t, 59.6, 60.8)
    const flick = 1 + 0.07 * sin(t * 13.7) + 0.045 * sin(t * 29.3)
    const dip = clamp01(ramp(t, 138.8, 139.3) - ramp(t, 140.9, 141.7))
    const mul = inRoom * (1 - 0.8 * dip)
    lanternLight.intensity = 2.7 * flick * mul
    lanternGlow.material.opacity = 0.42 * flick * mul
    lanternG.rotation.z = 0.04 * sin(t * 1.4) + 0.12 * gust * sin(t * 9)
    lanternG.rotation.x = 0.03 * pulse(t, 133.2, 135.6, 0.4) * sin(t * 7.7)
    furnaceLight.intensity = 1.8 * flick * mul
    furnaceGlow.material.opacity = 0.45 * flick * mul
    torchLight.intensity = 1.5 * flick * mul
    torchFlame.scale.setScalar((0.24 + 0.03 * sin(t * 23)) * Math.max(0.2, mul))
    // Cake: carried in Herobrine's hands, placed, candle lit, bitten.
    carryCake.visible = t >= 97.8 && t < 102.3
    if (carryCake.visible) {
      const fx = sin(hFace), fz = cos(hFace)
      carryCake.position.set(hp.x + fx * 0.46, 0.92 + 0.02 * sin(t * 4), hp.z + fz * 0.46)
      carryCake.rotation.y = hFace
      carryCake.userData.flames.forEach((f) => { f.visible = false })
    }
    tableCake.visible = t >= 102.3 && t < 115.2
    bittenCake.visible = t >= 115.2
    const lit = ramp(t, 102.8, 103.4)
    tableCake.userData.flames.forEach((f, i) => {
      f.visible = lit > 0 && tableCake.visible
      if (f.visible) f.scale.setScalar(0.12 + 0.018 * sin(t * 23 + i * 2))
    })
    bittenCake.userData.flames.forEach((f, i) => {
      f.visible = t >= 115.2
      if (f.visible) f.scale.setScalar(0.12 + 0.018 * sin(t * 23 + i * 2))
    })
    candleLight.intensity = 0.85 * lit * flick * (1 - 0.8 * dip)
  }

  applyCamera(t, storm)
  renderer.render(scene, camera)
  return t
}

// ------------------------------------------------------------------ draw
const output = document.createElement('canvas'), ctx = output.getContext('2d')
const captionEl = document.querySelector('#caption')
function fadeAmt(t) {
  return ramp(t, 146.5, 150)
}
function draw(frame, exporting = false) {
  const t = frame / 60
  animate(t)
  const line = lines.find(([a, b]) => a <= t && t < b)
  if (!exporting) {
    if (captionEl.textContent !== (line?.[3] || '')) {
      captionEl.replaceChildren()
      if (line) {
        const image = subtitle(line)
        image.textContent = line[3]
        captionEl.append(image)
      }
    }
    if (fadeEl) fadeEl.style.opacity = String(fadeAmt(t))
    return
  }
  ctx.drawImage(canvas, 0, 0)
  if (line) {
    const tile = subtitle(line), scale = canvas.width / 152
    ctx.imageSmoothingEnabled = false
    ctx.drawImage(tile, Math.round(10 * scale), Math.round(canvas.height * 0.745 - tile.height * scale), Math.round(tile.width * scale), Math.round(tile.height * scale))
  }
  const fa = fadeAmt(t)
  if (fa > 0) {
    ctx.fillStyle = `rgba(0,0,0,${fa})`
    ctx.fillRect(0, 0, output.width, output.height)
  }
  if (exporting === 'canvas') return output
  return output.toDataURL('image/png').split(',')[1]
}
window.size = (w) => {
  renderer.setSize(w, (w * 16) / 9, false)
  output.width = w
  output.height = (w * 16) / 9
}
window.size(540)
window.draw = draw
window.__ep2 = { lines, taps: TAPS, total: 9000 }
draw(0)
export { output }
