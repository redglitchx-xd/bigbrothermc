import { part, heldItem, skinBox } from '../models.js'
import { makeGait, makeTrack } from './walk2.js'
import { subtitle } from '../captions.js'
import { frozenLake } from '../reflection.js'
import { valleyMist } from '../twilight.js'
import { twilight2 } from './twilight2.js'
import * as T from 'three'

// BigBrotherMC Episode 02 · "I'm Not Scared of the Dark" · 114 s · 60 fps.
// Native Three.js rebuild in Episode 1's exact pipeline: same rigs
// (models.js), terrain face batching, twilight sky, valley mist, planar
// frozen-lake reflection, campfire/snowfall, gait animation and bitmap
// captions (captions.js). No dialogue audio: the 10 lines below are
// caption-only; voices are supplied by the creator.
const canvas = document.querySelector('canvas'),
  renderer = new T.WebGLRenderer({ canvas, antialias: false, preserveDrawingBuffer: true })
const scene = new T.Scene(),
  camera = new T.PerspectiveCamera(90, 9 / 16, 0.02, 155)
scene.add(camera)
camera.layers.enable(1)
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
function keysV(t, list) {
  // list: [[t, x, y, z], ...]
  let prev = list[0]
  for (const k of list.slice(1)) {
    if (t <= k[0]) {
      const u = ramp(t, prev[0], k[0])
      return prev.slice(1).map((v, i) => v + (k[i + 1] - v) * u)
    }
    prev = k
  }
  return prev.slice(1)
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
  const m = mesh(cube, mat, x, y, z, parent)
  m.scale.set(w, h, d)
  m.castShadow = m.receiveShadow = true
  return m
}
const flat = (color) => new T.MeshBasicMaterial({ color }),
  lit = (map, color = 0xffffff, opts = {}) => new T.MeshLambertMaterial({ map, color, ...opts })
const tex = {},
  loader = new T.TextureLoader()
async function loadTex(name, path) {
  const m = (tex[name] = await loader.loadAsync(path || 'textures/' + name + '.png'))
  m.colorSpace = T.SRGBColorSpace
  m.magFilter = m.minFilter = T.NearestFilter
  m.generateMipmaps = false
  return m
}
await Promise.all(
  'santa snow_golem generic_5 splash_1 ice spruce_log spruce_leaves powder campfire_fire campfire_log campfire_log_lit torch flame big_smoke_2 snow grass grass_block_snow winter_ground oak_leaves_side oak_leaves_top iron_pickaxe Steve herobrine dirt stone cobblestone oak_log oak_log_top spruce_planks stone_bricks'.split(' ').map((n) => loadTex(n)),
)
await Promise.all(
  ['furnace_front_on', 'furnace_side', 'furnace_top', 'crafting_table_front', 'crafting_table_side', 'crafting_table_top', 'spruce_door_top', 'spruce_door_bottom', 'white_wool', 'lantern'].map((n) => loadTex(n, 'episode02/textures/' + n + '.png')),
)

// ------------------------------------------------------------------ lights
// Episode 1 base rig (scene.js): mist fog, warm ambient 0.24, hemisphere
// 1.54, sun 0xffbf86 (intensity driven by twilight2). Storm/night beats
// dim the same rig; shelter lamps take over indoors.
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
renderer.shadowMap.autoUpdate = true
renderer.shadowMap.needsUpdate = true
sun.castShadow = true
Object.assign(sun.shadow.camera, { left: -24, right: 24, bottom: -24, top: 24, near: 0.1, far: 110 })
sun.shadow.camera.updateProjectionMatrix()
sun.shadow.mapSize.set(2048, 2048)
sun.shadow.normalBias = 0.024
sun.shadow.bias = -0.00012
sun.target.position.set(-2, 0, 4)
scene.add(sun.target)

// ------------------------------------------------------------------ layout
// World: +x east, -z north (Episode 1 forward), ground y=0.
// Forest corridor along x=0 (z +34 -> -4), campfire west at (-2,-1.5),
// frozen lake NE centred (7,-8) r=6.5x6, snowman far shore (3.5,-15.5),
// shelter hill west (cells x -16..-8, z -4..5), cavity x -11..-8, z -2..1.
const LAKE = (x, z) => ((x - 7) / 6.5) ** 2 + ((z + 8) / 6) ** 2 < 1
const HILL = (cx, cz) => cx >= -16 && cx <= -8 && cz >= -4 && cz <= 5
function hillTop(cx, cz) {
  const edge = Math.min(cx + 16, -8 - cx, cz + 4, 5 - cz)
  return edge >= 1 ? 5 : 4
}
// Dig schedule (timeline.json): 29 cells, contacts every 0.68 s from 55.0.
const DIG3 = []
{
  const rows = [
    [-8, [[0, 1], [0, 0]]],
    [-9, [[0, 2], [0, 1], [0, 0], [-1, 2], [-1, 1], [-1, 0], [1, 2], [1, 1], [1, 0]]],
    [-10, [[0, 2], [0, 1], [0, 0], [-1, 2], [-1, 1], [-1, 0], [1, 2], [1, 1], [1, 0]]],
    [-11, [[0, 2], [0, 1], [0, 1], [-1, 2], [-1, 1], [-1, 0], [1, 2], [1, 1], [1, 0]]],
  ]
  let n = 0
  for (const [j, cells] of rows)
    for (const [i, k] of cells) {
      const cz = -i - 1 // three.js cell z (blender i -> -i-1)
      DIG3.push({ cx: j, cz, k, t: 55.0 + n * 0.68, x: j + 0.5, y: k + 0.5, z: cz + 0.5 })
      n++
    }
  // fix the one intentionally asymmetric cell above to the timeline order
  DIG3[20].k = 0
  DIG3[20].y = 0.5
}
const digSet = new Set(DIG3.map((d) => `${d.cx},${d.cz},${d.k}`))
function heightCell(cx, cz) {
  const x = cx + 0.5,
    z = cz + 0.5
  if (LAKE(x, z)) return 0
  if (HILL(cx, cz)) return hillTop(cx, cz)
  if (Math.abs(x) < 6.5 && z > -17 && z < 39) return 0
  const r = Math.hypot(x, z - 10)
  const ridge =
    0.53 +
    0.19 * cos(0.15 * x + 0.062 * z) +
    0.13 * sin(0.28 * x - 0.17 * z) +
    0.07 * cos(0.39 * z + 0.53 * x)
  const valley = ramp(Math.abs(x - 0.16 * (z - 10)), 3, 23)
  const hills = Math.min(6, Math.max(0, r - 8) * (0.06 + 0.25 * valley) * ridge)
  return Math.floor(hills + ramp(r, 20, 70) * (8 + valley * 23) * ridge)
}
const grass = lit(tex.winter_ground, 0xcad7e9),
  crown = lit(tex.oak_leaves_top, 0xffffff, { alphaTest: 0.5, side: T.DoubleSide }),
  leaf = lit(tex.oak_leaves_side, 0xffffff, { alphaTest: 0.5, side: T.DoubleSide }),
  dirtM = lit(tex.dirt),
  stoneM = lit(tex.stone),
  logM = lit(tex.oak_log),
  endM = lit(tex.oak_log_top),
  cobbleM = lit(tex.cobblestone),
  sideM = lit(tex.grass_block_snow),
  iceM = lit(tex.ice, 0x93bee9),
  powderM = lit(tex.powder, 0xd8e5ff),
  firM = lit(tex.spruce_leaves, 0x538283, { alphaTest: 0.46, side: T.DoubleSide }),
  barkM = lit(tex.spruce_log),
  plantM = lit(tex.grass, 0xffffff, { alphaTest: 0.5, side: T.DoubleSide })
const batches = new Map(),
  dummy = new T.Object3D()
function face(mat, x, y, z, ry = 0, rx = 0, sy = 1) {
  if (!batches.has(mat)) batches.set(mat, [])
  dummy.position.set(x, y, z)
  dummy.rotation.set(rx, ry, 0)
  dummy.scale.set(1, sy, 1)
  dummy.updateMatrix()
  batches.get(mat).push(dummy.matrix.clone())
}
const dirs = [
  [0, 1],
  [1, 0],
  [0, -1],
  [-1, 0],
]
const trees = [
  [-5, 0, 26],
  [6, 0, 17],
  [-7, 0, 7],
]
const X0 = -34,
  X1 = 34,
  Z0 = -26,
  Z1 = 46
for (let cx = X0; cx <= X1; cx++)
  for (let cz = Z0; cz <= Z1; cz++) {
    const y = heightCell(cx, cz),
      x = cx + 0.5,
      z = cz + 0.5,
      r = Math.hypot(x, z - 10)
    const lake = LAKE(x, z)
    face(lake ? iceM : grass, x, y, z, 0, -PI / 2)
    if (!lake && r > 6 && r < 22 && sin(cx * 0.8) + cos(cz * 0.6) > 1.34 && !HILL(cx, cz)) {
      const depth = sin(cx * 0.8) + cos(cz * 0.6) > 1.72 ? 0.25 : 0.125
      face(powderM, x, y + depth, z, 0, -PI / 2)
    }
    for (const [i, [dx, dz]] of dirs.entries()) {
      const nh = heightCell(cx + dx, cz + dz)
      for (let h = nh; h < y; h++) {
        if (digSet.has(`${cx},${cz},${h}`)) continue
        face(
          HILL(cx, cz) ? (h === y - 1 ? sideM : dirtM) : y > 3 && h < y - 1 ? stoneM : h === y - 1 ? sideM : dirtM,
          x + dx * 0.5,
          h + 0.5,
          z + dz * 0.5,
          (i * PI) / 2,
        )
      }
    }
    const nearHill = cx >= -18 && cx <= -6 && cz >= -6 && cz <= 7
    if (
      r > 7 &&
      r < 46 &&
      !lake &&
      !nearHill &&
      Math.abs(x) > 3.4 &&
      !LAKE(x + (x < 7 ? -2 : 2), z) &&
      Math.hypot(x + 2, z + 1.5) > 4 &&
      Math.hypot(x - 6.5, z + 14) > 3 &&
      rand() < (r > 21 ? 0.02 : 0.05) &&
      trees.every(([a, b]) => Math.hypot(x - a, z - b) > 3.6)
    )
      trees.push([x, y, z])
    else if (
      !lake &&
      r > 4.4 &&
      r < 14 &&
      Math.abs(x) > 1.6 &&
      rand() < 0.12 &&
      !nearHill
    ) {
      face(plantM, x, y + 0.5, z, 0.78)
      face(plantM, x, y + 0.5, z, -0.78)
    }
  }
for (let [x, y, z] of trees) {
  const spruce = Math.hypot(x, z - 10) > 13 || x === -5 || x === 6
  let h = (spruce ? 6 : 4) + Math.floor(rand() * 3)
  for (let i = 0; i < h; i++)
    dirs.forEach(([dx, dz], j) =>
      face(spruce ? barkM : logM, x + dx * 0.5, y + i + 0.5, z + dz * 0.5, (j * PI) / 2),
    )
  face(endM, x, y + h, z, 0, -PI / 2)
  if (spruce) {
    for (let j = 0; j < 5; j++) {
      const w = [2, 1, 1, 1, 0][j]
      for (let a = -w; a <= w; a++)
        for (let c = -w; c <= w; c++) {
          if (w && Math.abs(a) + Math.abs(c) > w + 1) continue
          const yy = y + h - 3 + j,
            xx = x + a,
            zz = z + c
          if (Math.max(Math.abs(a), Math.abs(c)) >= [2, 1, 2, 1, 0][j])
            face(powderM, xx, yy + 1, zz, 0, -PI / 2)
          face(firM, xx, yy, zz, 0, PI / 2)
          dirs.forEach(([dx, dz], i) => {
            if (
              Math.max(Math.abs(a + dx), Math.abs(c + dz)) > w ||
              Math.abs(a + dx) + Math.abs(c + dz) > w + 1 ||
              a === 0 ||
              c === 0
            )
              face(firM, xx + dx * 0.5, yy + 0.5, zz + dz * 0.5, (i * PI) / 2)
          })
        }
    }
    continue
  }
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
          if (b === 0) face(leaf, xx, yy - 0.5, zz, 0, -PI / 2)
          if (Math.abs(c) <= 1) face(leaf, xx, yy, zz + 0.5)
          if (Math.abs(a) <= 1) face(leaf, xx + 0.5, yy, zz, PI / 2)
          dirs.forEach(([dx, dz], i) => {
            if (!inside(a + dx, b, c + dz))
              face(leaf, xx + dx * 0.5, yy + 0.5, zz + dz * 0.5, (i * PI) / 2)
          })
          if (!inside(a, b + 1, c))
            face(b >= 1 ? powderM : crown, xx, yy + 0.5, zz, 0, -PI / 2)
          if (!inside(a, b - 1, c)) face(leaf, xx, yy - 0.5, zz, 0, PI / 2)
        }
}
// halo sprites (Episode 1 glow())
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
    new T.SpriteMaterial({ map: haloMap, transparent: true, color, opacity, depthWrite: false, blending: T.AdditiveBlending }),
  )
  m.position.set(x, y, z)
  m.scale.setScalar(width)
  parent.add(m)
  return m
}
for (const [mat, ms] of batches) {
  const chunks = new Map()
  for (const m of ms) {
    const key = Math.floor(m.elements[12] / 10) + ',' + Math.floor(m.elements[14] / 10)
    if (!chunks.has(key)) chunks.set(key, [])
    chunks.get(key).push(m)
  }
  for (const list of chunks.values()) {
    const obj = new T.InstancedMesh(plane, mat, list.length)
    list.forEach((m, i) => {
      obj.setMatrixAt(i, m)
      if (mat === grass) {
        const [x, y, z] = m.elements.slice(12, 15)
        const cx = Math.floor(x),
          cz = Math.floor(z)
        const walls = dirs.reduce(
          (v, [a, b]) => v + Number(heightCell(cx + a, cz + b) > y),
          0,
        )
        obj.setColorAt(i, new T.Color().setScalar(1 - 0.11 * walls))
      }
    })
    scene.add(obj)
    obj.receiveShadow = true
    obj.castShadow =
      [crown, leaf, logM, sideM, firM, barkM, powderM, dirtM, stoneM].includes(mat) &&
      list.some((m) => Math.hypot(m.elements[12], m.elements[14] - 2) < 36)
  }
}
frozenLake(scene, batches.get(iceM), tex.ice)
const landscapeMaterials = [...batches.keys()]
batches.clear()
// Episode 1 ground dapple shader on the snow grass.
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
 outgoingLight*=mix(vec3(.59,.68,.88),vec3(.92,.91,.96),shade);
 #include <opaque_fragment>`,
    )
}
const dusk = twilight2(scene, renderer, sun, [leaf, crown, firM], [plantM])
valleyMist(landscapeMaterials)

// ---------------------------------------------------------------- shelter
const planksM = lit(tex.spruce_planks),
  woolM = lit(tex.white_wool)
const room = new T.Group()
scene.add(room)
function roomBox(mat, x, y, z, w, h, d) {
  return box(mat, x, y, z, w, h, d, room)
}
roomBox(planksM, -9.5, -0.25, -0.5, 3.4, 0.5, 3.4) // floor, top y=0
roomBox(planksM, -9.5, 3.25, -0.5, 3.4, 0.5, 3.4) // ceiling, underside y=3
roomBox(planksM, -11.2, 1.5, -0.5, 0.4, 3, 3.4) // west wall (back)
roomBox(planksM, -9.5, 1.5, 1.2, 3.4, 3, 0.4) // north wall
roomBox(planksM, -9.5, 1.5, -2.2, 3.4, 3, 0.4) // south wall
roomBox(planksM, -8.05, 1.5, 0.65, 0.3, 3, 1.1) // east wall, north of door
roomBox(planksM, -8.05, 1.5, -1.55, 0.3, 3, 0.9) // east wall, south of door
roomBox(planksM, -8.05, 2.5, -0.5, 0.3, 1, 1.1) // lintel over door
// Door: hinge on the north jamb (z=0), closed along z -1..0 at x=-7.95.
const doorPivot = new T.Group()
doorPivot.position.set(-7.95, 0, 0)
room.add(doorPivot)
{
  const matsTop = [lit(tex.spruce_door_top), lit(tex.spruce_door_top), lit(tex.spruce_door_top), lit(tex.spruce_door_top), lit(tex.spruce_door_top), lit(tex.spruce_door_top)]
  const matsBot = matsTop.map(() => lit(tex.spruce_door_bottom))
  const upper = mesh(cube, matsTop, 0, 1.5, -0.5, doorPivot)
  upper.scale.set(0.09, 1, 1)
  const lower = mesh(cube, matsBot, 0, 0.5, -0.5, doorPivot)
  lower.scale.set(0.09, 1, 1)
  upper.castShadow = upper.receiveShadow = lower.castShadow = lower.receiveShadow = true
}
// Furnishings (placed during S6, scale-in like Episode 1's block beats).
function furnGroup() {
  const g = new T.Group()
  room.add(g)
  return g
}
const furnaceG = furnGroup()
{
  const mats = [lit(tex.furnace_side), lit(tex.furnace_side), lit(tex.furnace_top), lit(tex.furnace_side), lit(tex.furnace_side), lit(tex.furnace_front_on)]
  const m = mesh(cube, mats, -8.6, 0.5, 0.55, furnaceG)
  m.castShadow = m.receiveShadow = true
}
const tableG = furnGroup()
{
  const mats = [lit(tex.crafting_table_side), lit(tex.crafting_table_side), lit(tex.crafting_table_top), lit(tex.crafting_table_side), lit(tex.crafting_table_front), lit(tex.crafting_table_side)]
  const m = mesh(cube, mats, -8.6, 0.5, -1.55, tableG)
  m.castShadow = m.receiveShadow = true
  const lant = mesh(cube, lit(tex.lantern), -8.6, 1.12, -1.55, tableG)
  lant.scale.setScalar(0.24)
}
function bedG(z) {
  const g = furnGroup()
  box(planksM, -10, 0.2, z, 2, 0.4, 1, g)
  box(woolM, -10, 0.52, z, 1.9, 0.24, 0.92, g)
  box(woolM, -10.72, 0.7, z, 0.45, 0.16, 0.68, g)
  g.position.set(-10, 0, z)
  g.children.forEach((c) => c.position.sub(new T.Vector3(-10, 0, z)))
  return g
}
const bedS = bedG(-1.5),
  bedN = bedG(0.5)
const furnaceLight = new T.PointLight(0xff8c3a, 0, 5)
furnaceLight.position.set(-8.6, 0.9, 0.1)
room.add(furnaceLight)
const lanternLight = new T.PointLight(0xffc36b, 0, 4.5)
lanternLight.position.set(-8.6, 1.3, -1.55)
room.add(lanternLight)
const lanternGlow = glow(-8.6, 1.12, -1.55, 0.55, 0xffbe5a, 0, room)
// Wall torch (placed at 85 s, Episode 1 torch pattern from winter.js).
const wallTorch = new T.Group()
wallTorch.position.set(-10.9, 1.55, -0.5)
room.add(wallTorch)
{
  const shaft = box(lit(tex.torch), 0, 0.1, 0, 0.08, 0.55, 0.08, wallTorch)
  shaft.rotation.z = 0.18
}
const wallFlame = new T.Sprite(new T.SpriteMaterial({ map: tex.flame, depthWrite: false }))
wallFlame.position.set(0.08, 0.48, 0)
wallTorch.add(wallFlame)
const wallGlow = glow(0.08, 0.5, 0, 1.1, 0xff991e, 0, wallTorch)
const wallLight = new T.PointLight(0xff932f, 0, 7.5)
wallLight.position.set(0.3, 0.55, 0)
wallTorch.add(wallLight)
// Dig cubes + debris.
const digMats = [dirtM, dirtM, sideM, dirtM, dirtM, dirtM]
const digCubes = DIG3.map((d) => {
  const m = mesh(cube, digMats, d.x, d.y, d.z)
  m.castShadow = m.receiveShadow = true
  return m
})
const debris = Array.from({ length: 10 }, () => box(dirtM, 0, -10, 0, 0.09, 0.09, 0.09))
const debrisStones = Array.from({ length: 10 }, () => box(stoneM, 0, -10, 0, 0.07, 0.07, 0.07))

// ------------------------------------------------------------- characters
function actor(name) {
  const root = new T.Group()
  scene.add(root)
  const skin = lit(tex[name])
  const head = part(root, skin, 0, 24, 0, 0, 0, 8, 8, 8)
  if (name === 'herobrine')
    for (const x of [-0.125, 0.125]) {
      mesh(plane, flat(0xffffff), x, 0.21875, 0.251, head).scale.set(0.125, 0.0625, 1)
      mesh(
        plane,
        new T.MeshBasicMaterial({
          map: haloMap,
          color: 0xc9faff,
          transparent: true,
          opacity: 0.32,
          blending: T.AdditiveBlending,
          depthWrite: false,
        }),
        x,
        0.21875,
        0.252,
        head,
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
  root.traverse((o) => {
    if (o.isMesh && o.material.isMeshLambertMaterial) o.castShadow = true
  })
  const shadow = mesh(
    plane,
    new T.MeshBasicMaterial({ map: haloMap, depthWrite: false, color: 0x17142b, transparent: true, opacity: 0.87 }),
    0.02,
    0.009,
    0.02,
    root,
  )
  shadow.rotation.x = -PI / 2
  shadow.scale.set(1.74, 1.34, 1)
  return { root, arms, legs, head, shadow }
}
const hero = actor('herobrine'),
  steve = actor('Steve'),
  hand = part(camera, lit(tex.Steve), 0, 0, 0, 40, 16, 4, 12, 4)
// Santa hat on Herobrine (winter.js pattern; continuity with Episode 1).
const hatData = await (await fetch('textures/santa.json')).json()
function mappedBox(size, material, faces, [w, h]) {
  const geo = new T.BoxGeometry(...size.map((x) => x / 16))
  ;['east', 'west', 'up', 'down', 'south', 'north'].forEach((name, i) => {
    const { uv: [u, v, x, y], rotation = 0 } = faces[name] || faces.north
    for (let j = 0; j < 4; j++) {
      let a = j % 2,
        b = j >> 1
      for (let r = 0; r < rotation; r += 90) [a, b] = [b, 1 - a]
      geo.attributes.uv.setXY(i * 4 + j, (u + (x - u) * a) / w, 1 - (v + (y - v) * b) / h)
    }
  })
  const m = new T.Mesh(geo, material)
  m.receiveShadow = true
  return m
}
function santa(parent) {
  const cap = new T.Group(),
    mat = new T.MeshLambertMaterial({ map: tex.santa })
  parent.add(cap)
  cap.rotation.y = Math.PI
  const model = hatData.models[0]
  cap.position.y = -model.translate[1] / 16
  for (const partDef of model.submodels) {
    const joint = new T.Group()
    cap.add(joint)
    const [x, y, z] = (partDef.rotate || [0, 0, 0]).map(T.MathUtils.degToRad)
    joint.rotation.set(x, -y, -z, 'ZYX')
    for (const bx of partDef.boxes) {
      const faces = {}
      for (const key in bx) if (key.startsWith('uv')) faces[key.slice(2).toLowerCase()] = { uv: bx[key] }
      const [a, b, c, w, h, d] = bx.coordinates,
        m = mappedBox([w, h, d], mat, faces, hatData.textureSize)
      m.position.set(a + w / 2, -b - h / 2, c + d / 2).multiplyScalar(1 / 16)
      m.castShadow = true
      joint.add(m)
    }
  }
  return cap
}
const heroHat = santa(hero.head)
const heroPick = heldItem(tex.iron_pickaxe, hero.arms[0], 3, 12, 0.58)
heroPick.position.set(0, -0.64, 0.04)
heroPick.rotation.set(-0.58, 1.13, 0.52)
// Steve's hand torch (storm walk + digging watch), Episode 1 held-item pattern.
const handTorch = new T.Group()
handTorch.position.set(0, -0.62, 0.05)
hand.add(handTorch)
{
  const shaft = mesh(cube, lit(tex.torch), 0, 0.16, 0, handTorch)
  shaft.scale.set(0.055, 0.62, 0.055)
  shaft.rotation.x = 0.22
}
const handFlame = new T.Sprite(new T.SpriteMaterial({ map: tex.flame, depthWrite: false }))
handFlame.position.set(0, 0.52, 0.06)
handTorch.add(handFlame)
const handGlowSprite = glow(0, 0.52, 0.06, 0.6, 0xff991e, 0.5, handTorch)
const handLight = new T.PointLight(0xff932f, 0, 6)
handLight.position.set(0, 0.55, 0.15)
handTorch.add(handLight)
// Dig-shot motivated fill: Steve's torch just outside the entrance.
const digFill = new T.PointLight(0xffb36b, 0, 7)
digFill.position.set(-7.2, 1.6, -0.5)
scene.add(digFill)

// --------------------------------------------------------------- snowman
const snowmanRoot = new T.Group()
snowmanRoot.position.set(6.5, 0, -14)
snowmanRoot.rotation.y = -0.4
scene.add(snowmanRoot)
const snowHead = new T.Group()
snowHead.position.y = 22 / 16
snowmanRoot.add(snowHead)
{
  const skin = new T.MeshLambertMaterial({ map: tex.snow_golem, alphaTest: 0.5 })
  const gp = (parent, u, v, w, h, d, y) => {
    const m = new T.Mesh(skinBox(u, v, w, h, d), skin)
    parent.add(m)
    m.position.y = y
    m.castShadow = m.receiveShadow = true
    return m
  }
  gp(snowHead, 0, 0, 8, 8, 8, 0.25)
  gp(snowmanRoot, 0, 16, 10, 10, 10, 17 / 16)
  gp(snowmanRoot, 0, 36, 12, 12, 12, 6 / 16)
  for (const s of [-1, 1]) {
    const pivot = new T.Group()
    pivot.position.set(0.275 * s, 1.15, 0)
    snowmanRoot.add(pivot)
    gp(pivot, 32, 0, 12, 2, 2, 0).position.x = 0.31 * s
    pivot.rotation.z = s * 0.35
  }
  const cap = santa(snowmanRoot)
  cap.scale.setScalar(1.12)
  cap.position.y = 1.83
  cap.rotation.set(0.12, PI - 0.37, 0.1)
}

// --------------------------------------------------------------- campfire
const campData = await (await fetch('textures/campfire.json')).json()
const campfireG = new T.Group()
campfireG.position.set(-2, 0, -1.5)
scene.add(campfireG)
const campLamp = new T.PointLight(0xff862a, 3, 3.6)
campLamp.position.y = 0.66
campfireG.add(campLamp)
glow(0, 0.51, 0, 1.73, 0xff7521, 0.47, campfireG)
{
  const mats = {
    log: new T.MeshLambertMaterial({ map: tex.campfire_log }),
    lit_log: new T.MeshLambertMaterial({ map: tex.campfire_log_lit, emissive: 0xff6622, emissiveMap: tex.campfire_log_lit }),
    fire: new T.MeshBasicMaterial({ map: tex.campfire_fire, alphaTest: 0.4, side: T.DoubleSide }),
  }
  for (const e of campData.elements) {
    const size = e.to.map((n, i) => n - e.from[i]),
      key = Object.values(e.faces)[0].texture.slice(1)
    const m =
      key === 'fire'
        ? new T.Mesh(new T.PlaneGeometry(1.26, 1), mats.fire)
        : mappedBox(
            size,
            ['east', 'west', 'up', 'down', 'south', 'north'].map((n) => mats[e.faces[n]?.texture.slice(1)] || mats.log),
            e.faces,
            [16, 16],
          )
    m.position.fromArray(e.from.map((n, i) => (n + size[i] / 2 - (i === 1 ? 0 : 8)) / 16))
    campfireG.add(m)
    if (e.rotation) m.rotation.y = size[0] ? Math.PI / 4 : -Math.PI / 4
  }
}
const campWisps = Array.from({ length: 9 }, () => {
  const m = new T.Sprite(new T.SpriteMaterial({ map: tex.big_smoke_2, depthWrite: false, color: 0xd5cad1 }))
  campfireG.add(m)
  return m
})

// --------------------------------------------------------------- snowfall
const SNOW_N = 900
const snowGeo = new T.BufferGeometry(),
  snowPos = new T.BufferAttribute(new Float32Array(SNOW_N * 3), 3)
snowGeo.setAttribute('position', snowPos)
const snowPoints = new T.Points(
  snowGeo,
  new T.PointsMaterial({ map: tex.snow, size: 0.099, transparent: true, opacity: 0.82, depthWrite: false }),
)
snowPoints.frustumCulled = false
scene.add(snowPoints)
tex.snow.repeat.set(5 / 64, 5 / 256)
tex.snow.offset.set(22 / 64, 1 - 23 / 256)
snowPoints.material.onBeforeCompile = (s) => {
  s.vertexShader = s.vertexShader.replace(
    '#include <project_vertex>',
    `#include <project_vertex>
 if(-mvPosition.z<.85) gl_Position=vec4(2.,2.,2.,1.);`,
  )
}
const snowSeeds = (() => {
  const rng = T.MathUtils.seededRandom
  rng(93)
  return Array.from({ length: SNOW_N }, () => [rng() * 34 - 17, rng() * 8, rng() * 54 - 20, 0.5 + rng() * 0.55])
})()
function updateSnow(t, storm) {
  const fall = 1 + storm * 2.0,
    drift = storm * 2.6
  for (let i = 0; i < SNOW_N; i++) {
    const [x, y, z, v] = snowSeeds[i]
    snowPos.setXYZ(
      i,
      x + (0.48 + 0.26 * sin(t * 0.7)) * sin(i + t * 0.76) + drift * ((t * 0.35 + i * 0.01) % 3) + 0.18 * sin(z + t * 1.4),
      8 - ((y + t * v * fall) % 8),
      z + 0.16 * cos(t + i) - drift * 0.4 * sin(t * 0.5 + i),
    )
  }
  snowPos.needsUpdate = true
  snowPoints.material.opacity = 0.82 + storm * 0.13
}

// ------------------------------------------------------- corruption cue
// Glossy-ray glitch on the ice at Herobrine's reflection spot (3.4,-6.4):
// brief additive rays, only during 31.0-33.2 s (flicker bursts).
const cueG = new T.Group()
cueG.position.set(1.5, 0.03, -5.0)
scene.add(cueG)
const cueRays = []
for (let i = 0; i < 8; i++) {
  const geo = new T.PlaneGeometry(0.03, 0.7 + (i % 3) * 0.22)
  const m = new T.Mesh(
    geo,
    new T.MeshBasicMaterial({ color: i % 2 ? 0x9af9ff : 0xffffff, transparent: true, opacity: 0.85, blending: T.AdditiveBlending, depthWrite: false, side: T.DoubleSide }),
  )
  m.rotation.set(-PI / 2, 0, (i * PI) / 4 + 0.3)
  m.position.set(cos(i * 2.4) * 0.16, 0.008 * i, sin(i * 2.4) * 0.16)
  cueG.add(m)
  cueRays.push(m)
}
const cueCore = glow(0, 0.06, 0, 0.7, 0xc9faff, 0, cueG)

// --------------------------------------------------- breath + footprints
const breathSprites = Array.from({ length: 4 }, () => {
  const s = new T.Sprite(new T.SpriteMaterial({ map: tex.big_smoke_2, depthWrite: false }))
  hero.head.add(s)
  return s
})
const kickFlakes = Array.from({ length: 7 }, () => {
  const s = new T.Sprite(new T.SpriteMaterial({ map: tex.generic_5, depthWrite: false }))
  scene.add(s)
  return s
})

// ------------------------------------------------------------------ lines
const lines = [
  [1.0, 4.2, 1, 'Look up at the treetops.'],
  [4.2, 7.0, 1, 'The snow is picking up, and those clouds are coming in fast.'],
  [7.0, 9.5, 1, 'We should head back before this turns into a storm.'],
  [10.5, 12.4, 0, "It's just a little snow, relax."],
  [12.4, 14.5, 0, "I'm not scared of the dark."],
  [17.5, 19.2, 1, "Fine. Let's warm up by the fire first."],
  [19.2, 21.0, 1, 'Then you can look at the lake.'],
  [30.5, 32.2, 0, 'Herobrine! Come here, quick.'],
  [32.2, 34.0, 0, 'Did you see that in the ice?'],
  [35.5, 36.8, 1, "See what? I'm right here, little brother."],
  [36.8, 38.0, 1, 'Take a breath.'],
  [39.0, 40.6, 0, "My reflection didn't move right."],
  [40.6, 42.0, 0, 'Just for a second.'],
  [43.5, 45.6, 1, "It's probably the light on the ice."],
  [45.6, 47.8, 1, "We can't go back through the forest in this."],
  [47.8, 49.9, 1, "There's a hill past the trees."],
  [49.9, 52.0, 1, "We'll dig in, and you stay close to me."],
  [90.0, 92.2, 0, 'I was scared back there.'],
  [92.2, 94.5, 0, 'At the lake, I really was.'],
  [96.0, 98.2, 1, "I know. It's okay to be scared."],
  [98.2, 100.6, 1, "I'm here for you, little brother."],
  [100.6, 103.0, 1, 'Now get some sleep.'],
  [103.5, 105.0, 0, 'Night, Herobrine.'],
]
const talkH = (t) => lines.reduce((v, [a, b, h]) => v + h * pulse(t, a, Math.max(a + 0.01, b - 0.16), 0.16), 0)
const talkS = (t) => lines.reduce((v, [a, b, h]) => v + (1 - h) * pulse(t, a, Math.max(a + 0.01, b - 0.16), 0.16), 0)

// ------------------------------------------------------------------ paths
// Animation maps, Episode 1 style: timed CatmullRom routes (walk2.gait) +
// smoothstep position tracks for the dig stances. Same table every seek.
const steveGait = makeGait([
  [0, 15.5, [[0, 32], [0.15, 22], [-0.2, 12], [0, 4.5], [0, 2.8]], 26],
  [16, 24, [[0, 2.8], [0.7, 0.8], [1.3, -0.8], [1.4, -2.6]]],
  [24, 27, [[1.4, -2.6], [1.9, -3.6], [2.2, -4.3]]],
  [42, 53, [[2.2, -4.3], [1.4, -3.5], [0.2, -2.6], [-1.6, -1.7], [-3.2, -1.0], [-4.4, -0.5]]],
  [75, 85, [[-4.4, -0.5], [-5.8, -0.5], [-7.3, -0.5]]],
  [85.5, 89, [[-7.3, -0.5], [-8.3, -0.5]]],
  [89, 90.5, [[-8.3, -0.5], [-9.35, -0.45]]],
  [108, 110, [[-9.35, -0.45], [-9.55, -0.5]]],
])
const heroGait = makeGait([
  [0, 15.5, [[-0.6, 29], [-1.0, 19], [-0.5, 9], [-0.5, -0.6]], 25],
  [16, 24, [[-0.5, -0.6], [-1.0, -1.5], [-0.9, -2.4]]],
  [29, 35, [[-0.9, -2.4], [-0.3, -3.5], [0.2, -4.2], [0.4, -4.6]]],
  [42, 52, [[0.4, -4.6], [-1.2, -3.6], [-3.4, -2.2], [-5.2, -1.2], [-6.2, -0.6]]],
])
const heroTrack = makeTrack([
  [52, -6.2, -0.6],
  [55, -6.5, -0.5],
  [56.4, -7.5, -0.5],
  [62.5, -8.5, -0.5],
  [68.7, -9.5, -0.5],
  [74.6, -9.5, -0.5],
  [76, -9.2, -0.2],
  [79, -9.2, -0.2],
  [81, -9.6, -1.0],
  [83, -9.8, 0.2],
  [85, -10.55, -0.5],
])
function heroPose(t) {
  if (t < 52) return heroGait(t)
  const tr = heroTrack(t)
  return {
    x: tr.x,
    z: tr.z,
    stride: tr.stride || 0,
    swingFoot: tr.moving ? sin(tr.phase) : 0,
    heading: -PI / 2,
    lift: tr.moving ? 0.042 * sin(tr.phase) ** 2 : 0,
    moving: tr.moving,
  }
}
const heroFacKeys = [
  [0, PI],
  [15.5, PI],
  [21, -0.9],
  [24, -0.9],
  [29, 2.35],
  [35, 2.35],
  [41, 2.35],
  [46, -2.2],
  [52, -PI / 2],
  [76, -PI / 2],
  [77.5, 0.7],
  [78.5, 0.7],
  [80, 2.7],
  [81, -PI / 2],
  [85, -PI / 2],
  [88, PI / 2],
  [114, PI / 2],
]
const steveFacKeys = [
  [0, PI],
  [15.5, PI],
  [24, 2.5],
  [27, 2.5],
  [42, 2.5],
  [48, -2.4],
  [53, -PI / 2],
  [85, -PI / 2],
  [96, -PI / 2],
  [100, -PI / 2],
  [109, PI / 2],
  [114, PI / 2],
]
// Footprints from Herobrine's contacts (Episode 1 effects.js pattern):
// precomputed from the gait table, so seeking never depends on past frames.
const heroContacts = (() => {
  const out = []
  let px = null,
    travelled = 0,
    step = 0
  for (let t = 0; t <= 52; t += 1 / 240) {
    const p = heroGait(t)
    if (px !== null) {
      travelled += Math.hypot(p.x - px.x, p.z - px.z)
      const s = Math.floor(travelled / 1.1)
      if (s > step) {
        step = s
        out.push({ time: t, x: p.x, z: p.z, heading: p.heading })
      }
    }
    px = p
  }
  return out
})()
const prints = heroContacts.map(({ time, x, z, heading }, i) => {
  const side = i % 2 ? 0.12 : -0.12
  const m = new T.Mesh(
    new T.PlaneGeometry(0.18, 0.24),
    new T.MeshBasicMaterial({ color: 0x464770, transparent: true, opacity: 0, depthWrite: false }),
  )
  m.position.set(x + side * cos(heading), 0.012, z - side * sin(heading))
  m.rotation.set(-PI / 2, heading, 0, 'YXZ')
  scene.add(m)
  return { time, m }
})

// ------------------------------------------------------------- storm beat
const THUNDER = [43.0, 50.5, 62.0, 70.5]
function lightning(t) {
  let f = 0
  for (const tc of THUNDER) {
    const dt = t - tc
    if (dt > 0 && dt < 0.6) f += Math.exp(-dt * 9) * (0.75 + 0.25 * sin(dt * 90))
  }
  return clamp(f)
}

// ---------------------------------------------------------------- camera
// POV targets (0-55 s), Episode 1 language: Steve's head camera, gaze keys.
const povTargets = [
  [0, -0.6, 1.3, 20],
  [2, -0.8, 2.4, 9],
  [6, -1.2, 3.4, 1],
  [9.5, -0.6, 1.4, 6],
  [12, 0.4, 0.3, 1],
  [15, -0.5, 1.3, -0.5],
  [18, -2, 0.7, -1.5],
  [21.5, -2, 0.55, -1.5],
  [24, 3, 0.5, -5],
  [27, 4.5, 0.1, -7],
  [30, 3.3, 0, -6.3],
  [33.2, 3.3, 0, -6.3],
  [33.8, 0.8, 1.2, -4.5],
  [35.5, 0.4, 1.45, -4.6],
  [38, 0.4, 1.4, -4.6],
  [39.5, 3.4, 0, -6.4],
  [42, 2, 0.9, -4.6],
  [44, 0, 1.1, -3],
  [47, -2.6, 1.2, -1.4],
  [50, -5, 1.2, -0.7],
  [53, -8, 1.3, -0.5],
  [55, -8, 1.2, -0.5],
]
const digCamKeys = [
  [55, -4.6, 1.75, 0.9],
  [58, -5.9, 1.7, 0.55],
  [64, -6.9, 1.68, 0.45],
  [70, -7.9, 1.66, 0.4],
  [75, -8.3, 1.66, 0.35],
]
const extCamKeys = [
  [75, -3.4, 2.0, 2.8],
  [78, -5.6, 1.72, -0.2],
  [80, -7.2, 1.66, -0.5],
  [82, -7.6, 1.66, -0.5],
  [84, -8.45, 1.78, 0.85],
  [87, -8.45, 1.9, 0.95],
]
const intCamKeys = [
  [87, -8.45, 1.9, 0.95],
  [95, -8.45, 1.88, 0.95],
  [97.5, -9.1, 1.85, 0.85],
  [100, -8.55, 1.88, 0.95],
  [104, -8.6, 1.85, 0.9],
  [108, -10.3, 2.1, 0.9],
  [114, -10.7, 2.2, 0.9],
]
const intLookKeys = [
  [87, -10.4, 1.05, -0.55],
  [95, -10.4, 1.05, -0.55],
  [97.5, -8, 1.25, -0.5],
  [100, -10.3, 1.05, -0.55],
  [104, -10.3, 1.05, -0.55],
  [108, -8.8, 1.1, -0.5],
  [114, -8.3, 1.15, -0.5],
]
const extLookKeys = [
  [75, -8.2, 1.2, -0.5],
  [78, -9.2, 1.05, -0.5],
  [82, -10.1, 1.0, -0.5],
  [84, -10.2, 1.0, -0.5],
  [87, -10.3, 1.0, -0.55],
]

function applyCamera(t, sp, hp) {
  const breath = 0.012 * sin(t * 2.4)
  if (t < 55) {
    // Steve POV (Episode 1 base: 90 deg FOV, breath bob, gaze targets).
    hand.visible = true
    steve.root.visible = false
    camera.fov = 90 - 6 * ramp(t, 42, 53)
    camera.position.set(sp.x, 1.62 + sp.lift * 0.7 + breath, sp.z)
    const tg = keysV(t, povTargets)
    // Reflection beat (30.6-33.6 s): drop to a low grazing angle across
    // the ice toward Herobrine so his reflection carries the cue.
    {
      const u = ramp(t, 30.6, 31.0) * (1 - ramp(t, 33.2, 33.6))
      if (u > 0) {
        camera.position.lerp(new T.Vector3(2.8, 0.75, -5.4), u)
        tg[0] += (0.4 - tg[0]) * u
        tg[1] += (0.95 - tg[1]) * u
        tg[2] += (-4.6 - tg[2]) * u
      }
    }
    const storm = ramp(t, 41.5, 50)
    if (storm > 0) tg[0] += sin(t * 6.3) * 0.12 * storm + sin(t * 15.7) * 0.05 * storm
    camera.lookAt(tg[0], tg[1], tg[2])
  } else if (t < 75) {
    // Dig cutaway: rides directly behind Herobrine along the centre
    // column (dug first in every row), so the pickaxe work stays framed.
    hand.visible = false
    steve.root.visible = true
    camera.fov = 72
    camera.position.set(hp.x + 1.9, 1.62, -0.35)
    camera.lookAt(hp.x - 1.6, 0.9, -0.55)
  } else if (t < 87) {
    hand.visible = false
    steve.root.visible = true
    camera.fov = 72 - 4 * ramp(t, 80, 87)
    const p = keysV(t, extCamKeys)
    camera.position.set(p[0], p[1], p[2])
    const l = keysV(t, extLookKeys)
    camera.lookAt(l[0], l[1], l[2])
  } else {
    hand.visible = false
    steve.root.visible = true
    camera.fov = 76 - 10 * ramp(t, 104, 114)
    const p = keysV(t, intCamKeys)
    camera.position.set(p[0], p[1], p[2])
    const l = keysV(t, intLookKeys)
    camera.lookAt(l[0], l[1], l[2])
  }
  camera.updateProjectionMatrix()
}

// ---------------------------------------------------------------- animate
const FOG_DAY = new T.Color(0xd6c8db),
  FOG_STORM = new T.Color(0x878ea3),
  FOG_NIGHT = new T.Color(0x11182e)
const fadeEl = document.querySelector('#fade')
function animate(t) {
  const storm = ramp(t, 41.5, 50) * (1 - ramp(t, 86, 95))
  const night = ramp(t, 74, 88)
  const flash = lightning(t)
  dusk(t, storm, night, flash)
  hemi.intensity = 1.54 * (1 - 0.45 * storm) * (1 - 0.86 * night)
  amb.intensity = 0.24 * (1 - 0.5 * storm) * (1 - 0.8 * night) + 0.02
  scene.fog.color.copy(FOG_DAY).lerp(FOG_STORM, storm).lerp(FOG_NIGHT, night)
  scene.fog.near = 5 - 2 * storm - 2 * night
  scene.fog.far = 88 - 33 * storm - 44 * night
  updateSnow(t, storm)
  snowPoints.visible = t < 87 && !(t >= 55 && t < 75)

  const sp = steveGait(t),
    hp = heroPose(t)
  const K = (list) => keys(t, list)
  const heroFacing = hp.moving && t < 52 ? hp.heading : K(heroFacKeys)
  const steveFacing = sp.moving && t < 53 ? sp.heading : K(steveFacKeys)

  // Herobrine (Episode 1 leg/arm system).
  hero.root.position.set(hp.x, hp.lift, hp.z)
  hero.shadow.position.y = 0.009 - hp.lift
  hero.root.rotation.y = heroFacing + 0.09 * hp.stride
  hero.legs.forEach((leg, i) => {
    const a = (i ? 1 : -1) * hp.stride
    const side = i ? 1 : -1,
      lateral = -hp.stride * sin(hp.heading - heroFacing)
    leg.rotation.x = a * cos(hp.heading - heroFacing)
    leg.rotation.z = side * 0.78 * Math.max(0, lateral)
    const angle = Math.hypot(leg.rotation.x, leg.rotation.z)
    leg.position.y = 0.75 - hp.lift - 0.75 * (1 - cos(angle)) + 0.105 * Math.abs(sin(angle)) + 0.052 * Math.max(0, side * hp.swingFoot) ** 2
  })
  const digSwing = DIG3.reduce((v, d) => v + pulse(t, d.t - 0.38, d.t + 0.04, 0.2), 0)
  const placeHits = [76.5, 79, 81.5, 83, 85].reduce((v, a) => v + pulse(t, a - 0.25, a + 0.35, 0.3), 0)
  hero.arms[0].rotation.x =
    hp.stride * 0.91 -
    digSwing * 0.85 -
    placeHits * 0.7 -
    1.15 * pulse(t, 53, 54.4, 0.4) -
    0.15 * sin(t * 4) * digSwing
  hero.arms[1].rotation.x = -0.91 * hp.stride - 0.06 * sin(t * 2) - digSwing * 0.3
  hero.arms[0].rotation.z = -0.07 + digSwing * 0.25
  hero.arms[1].rotation.z = 0.08 + placeHits * 0.2
  const th = talkH(t)
  const doorStare = ramp(t, 108.6, 109.4)
  hero.head.rotation.set(
    0.055 + 0.4 * th * (0.5 + 0.5 * sin(t * 3.1)) + (0.016 + 0.036 * th) * sin(t * 6),
    0.075 * sin(t * 1.8) - 0.3 * doorStare * (t > 104 ? 1 : 0),
    0.1 * pulse(t, 35.5, 38) + 0.17 * pulse(t, 96, 103, 0.4),
  )
  heroHat.rotation.z = 0.028 * hp.stride + 0.012 * sin(3 * t) + storm * 0.14 * sin(t * 5.3)
  for (const joint of heroHat.children.slice(3)) {
    joint.position.set(0.07 + 0.015 * hp.stride, 0.062 + 0.023 * sin(t * 7) * Math.abs(hp.stride), -0.054)
  }
  heroPick.visible = t >= 52 && t < 76

  // Steve (third-person rig; POV hand in first-person shots).
  steve.root.position.set(sp.x, sp.lift, sp.z)
  steve.shadow.position.y = 0.009 - sp.lift
  steve.root.rotation.y = steveFacing + 0.09 * sp.stride * (t >= 55 ? 1 : 0)
  steve.legs.forEach((leg, i) => {
    const a = (i ? 1 : -1) * sp.stride
    const side = i ? 1 : -1,
      lateral = -sp.stride * sin(sp.heading - steveFacing)
    leg.rotation.x = a * cos(sp.heading - steveFacing)
    leg.rotation.z = side * 0.78 * Math.max(0, lateral)
    const angle = Math.hypot(leg.rotation.x, leg.rotation.z)
    leg.position.y = 0.75 - sp.lift - 0.75 * (1 - cos(angle)) + 0.105 * Math.abs(sin(angle)) + 0.052 * Math.max(0, side * sp.swingFoot) ** 2
  })
  const torchHold = ramp(t, 41.6, 42.6) * (1 - ramp(t, 84.4, 85.4))
  const ts = talkS(t)
  steve.arms[0].rotation.x = -0.86 * torchHold + (sp.moving ? hp.stride * 0 : sp.stride * 0.91) * (1 - torchHold) - 0.1 * ts
  steve.arms[1].rotation.x = -0.91 * sp.stride * (1 - torchHold) - 0.06 * sin(t * 2 + 1)
  steve.head.rotation.set(
    0.14 + (0.016 + 0.04 * ts) * sin(t * 6 + 2),
    -0.42 * doorStare * (t > 104 ? 1 : 0) + 0.3 * pulse(t, 90, 94.5, 0.4),
    0.08 * sin(t * 1.7),
  )
  // Snowman head turns toward the lake during the corruption cue.
  snowHead.rotation.set(0.1, -0.55 * pulse(t, 30.8, 33.4, 0.5) + 0.35 * pulse(t, 108.8, 111, 0.5), 0.12 * pulse(t, 30.8, 33.2, 0.5))

  // Campfire (winter.js pattern).
  tex.campfire_fire.repeat.y = 1 / 8
  tex.campfire_fire.offset.y = 1 - (1 + (Math.floor(t * 10) % 8)) / 8
  tex.campfire_log_lit.repeat.y = 0.25
  tex.campfire_log_lit.offset.y = 1 - (1 + (Math.floor(t) % 4)) / 4
  campLamp.intensity = 3.6 + 0.4 * sin(t * 15) + 0.26 * sin(t * 23)
  campfireG.visible = t < 87
  campWisps.forEach((m, i) => {
    const a = (t * 0.31 + i / 9) % 1
    m.position.set(0.14 * sin(i + t) + 0.7 * a * a, 0.68 + 2.2 * a, 0.09 * cos(i))
    m.scale.setScalar(0.19 + a * 0.62)
    m.material.opacity = 0.46 * sin(a * PI)
  })

  // Dig cells, debris bursts.
  for (let i = 0; i < DIG3.length; i++) digCubes[i].visible = t < DIG3[i].t
  {
    const d = [...DIG3].reverse().find((c) => t >= c.t)
    const age = d ? t - d.t : Infinity
    const show = age >= 0 && age < 0.55
    debris.forEach((m, i) => {
      m.visible = show
      if (!show) return
      const a = age
      m.visible = a >= 0 && a < 0.55
      m.position.set(d.x + sin(i * 8 + d.t) * a * 2.2 + a * 0.5, d.y + a * (2 + (i % 4)) - 10 * a * a, d.z + cos(i * 9 + d.t) * a * 2.2)
      m.rotation.x = i + a * 9
      const s = debrisStones[i]
      s.visible = show
      s.position.set(d.x + cos(i * 6 + d.t) * a * 1.8, d.y + a * (1.6 + (i % 3)) - 10 * a * a, d.z + sin(i * 7 + d.t) * a * 1.8)
      s.rotation.x = i * 2 + a * 7
    })
  }

  // Furnishings scale-in (Episode 1 block-beat pattern).
  const place = (g, a, b, base = 1) => {
    const s = Math.max(0.001, base * ramp(t, a, b))
    g.visible = t >= a - 0.01
    g.scale.setScalar(s)
  }
  place(furnaceG, 76.5, 77.2)
  place(tableG, 79, 79.7)
  place(bedS, 81.5, 82.2)
  place(bedN, 83, 83.7)
  doorPivot.visible = t >= 74.8
  const doorClose = ramp(t, 97.8, 99.2)
  let doorAngle = 1.75 * (1 - doorClose)
  // knock rattle at 110.6 s
  {
    const dt = t - 110.6
    if (dt > 0 && dt < 0.7) doorAngle += 0.035 * sin(dt * 46) * Math.exp(-dt * 7)
  }
  doorPivot.rotation.y = doorAngle
  // Torch/lantern/furnace lights.
  const flick = 1 + 0.08 * sin(t * 13.7) + 0.05 * sin(t * 29.3)
  const scrapeDip = t > 108.8 && t < 109.6 ? 0.45 : 1
  wallTorch.visible = t >= 85
  wallLight.intensity = wallTorch.visible ? 3.4 * flick * scrapeDip : 0
  wallFlame.scale.setScalar(0.24 + 0.03 * sin(t * 23))
  wallFlame.position.y = 0.5 + 0.02 * sin(t * 19)
  wallGlow.material.opacity = wallTorch.visible ? 0.5 * flick * scrapeDip : 0
  furnaceLight.intensity = t >= 76.5 ? 1.5 * flick : 0
  lanternLight.intensity = t >= 79 ? 1.1 * flick : 0
  lanternGlow.material.opacity = t >= 79 ? 0.42 * flick : 0
  digFill.intensity = t >= 55 && t < 75 ? 2.6 * flick : 0
  if (t >= 55 && t < 75) digFill.position.set(hp.x + 1.9, 1.6, -0.5)
  // Hand torch.
  const handOn = t >= 41.8 && t < 85.2
  handTorch.visible = handOn && t < 55
  handLight.intensity = handTorch.visible ? (3.2 + 0.25 * sin(t * 21)) * (1 + storm * 0.3) : 0
  handFlame.scale.setScalar(0.2 + 0.035 * cos(t * 31))
  handGlowSprite.material.opacity = handTorch.visible ? 0.5 : 0
  // POV hand (Episode 1 grip/breath pattern). Pose is absolute every
  // frame (visibility is camera-driven in applyCamera) so seeking is
  // independent of render order.
  hand.position.set(0.37, -0.68 + 0.012 * sin(t * 2.4), -0.03)
  hand.rotation.set(1.78, 0.3, -0.12, 'YXZ')
  if (handTorch.visible) {
    hand.position.set(0.38, -0.68 + 0.02 * sin(t * 3.1) + storm * 0.03 * sin(t * 9), -0.04)
    hand.rotation.set(1.72 + storm * 0.08 * sin(t * 7), 0.2, 0, 'YXZ')
  }

  // Corruption cue rays (31.0-33.2 s, flicker bursts).
  const cueOn = (t >= 31.0 && t < 31.22) || (t >= 31.36 && t < 32.1) || (t >= 32.3 && t < 32.62)
  cueRays.forEach((m, i) => {
    m.visible = cueOn
    m.rotation.z = (i * PI) / 4 + 0.3 + t * 0.9
    m.material.opacity = cueOn ? 0.28 + 0.18 * sin(t * 31 + i) : 0
  })
  cueCore.material.opacity = cueOn ? 0.6 : 0
  cueG.visible = cueOn

  // Breath puffs + snow kicks + footprints (effects.js pattern).
  breathSprites.forEach((s, i) => {
    const a = ((t + 2.1 - i * 0.088) % 3.35) / 0.83
    s.visible = a >= 0 && a < 1 && t < 75
    s.position.set(0.076 * a, 0.07 + 0.16 * a, 0.286 + 0.316 * a)
    s.material.opacity = 0.115 * sin(PI * a)
    s.scale.setScalar(0.086 + 0.25 * a)
  })
  {
    let foot = null,
      age = Infinity
    for (const p of prints) {
      const dt = t - p.time
      p.m.material.opacity = dt >= 0 && dt < 5 ? 0.21 * (1 - ramp(dt, 1.4, 5)) : 0
      p.m.visible = p.m.material.opacity > 0
      if (dt >= 0) {
        foot = p
        age = dt
      }
    }
    kickFlakes.forEach((s, i) => {
      s.visible = age < 0.37 && foot
      if (!s.visible) return
      s.position.set(foot.m.position.x + 0.6 * age * cos(i), 0.05 + age * (0.8 + i * 0.14) - 4 * age * age, foot.m.position.z + 0.52 * age * sin(i))
      s.scale.setScalar(0.044)
      s.material.opacity = 0.71 * (1 - age / 0.37)
    })
  }

  applyCamera(t, sp, hp)
  renderer.render(scene, camera)
  return t
}

// ------------------------------------------------------------------ draw
const output = document.createElement('canvas'),
  ctx = output.getContext('2d')
const captionEl = document.querySelector('#caption')
function fadeAmt(t) {
  return ramp(t, 112.8, 114)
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
    const tile = subtitle(line),
      scale = canvas.width / 152
    ctx.imageSmoothingEnabled = false
    ctx.drawImage(
      tile,
      Math.round(10 * scale),
      Math.round(canvas.height * 0.745 - tile.height * scale),
      Math.round(tile.width * scale),
      Math.round(tile.height * scale),
    )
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
window.__ep2 = { lines, dig: DIG3, heroContacts: heroContacts.length }
draw(0)
export { output }
