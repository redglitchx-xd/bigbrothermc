import { winter } from './winter2.js'
import { gaitH, gaitS } from './walk2.js'
import { part, heldItem } from '../models.js'
import { waterSurface, frozenLake } from '../reflection.js'
import { effects } from './effects2.js'
import { twilight, valleyMist, nightMix } from '../twilight.js'
import { subtitle } from '../captions.js'
import * as T from 'three'
const canvas = document.querySelector('canvas'),
  renderer = new T.WebGLRenderer({
    canvas,
    antialias: false,
    preserveDrawingBuffer: true,
  })
const scene = new T.Scene(),
  camera = new T.PerspectiveCamera(84, 9 / 16, 0.02, 155)
scene.add(camera)
// Only the POV camera sees reflection overlays. Virtual cameras stay on layer 0.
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
  'santa snow_golem generic_5 splash_1 ice spruce_log spruce_leaves powder campfire_fire campfire_log campfire_log_lit lava_flow torch flame big_smoke_2 snow grass grass_block_snow winter_ground oak_leaves_side oak_leaves_top iron_pickaxe water_bucket lava_bucket Steve herobrine dirt stone cobblestone oak_log oak_log_top water_still lava_still destroy_stage_0 destroy_stage_1 destroy_stage_2 destroy_stage_3 destroy_stage_4 destroy_stage_5 destroy_stage_6 destroy_stage_7 destroy_stage_8 destroy_stage_9 oak_planks spruce_planks cake_side cake_top cake_bottom cake_inner glass'
    .split(' ')
    .map(async (n) => {
      const m = (tex[n] = await loader.loadAsync('textures/' + n + '.png'))
      m.colorSpace = T.SRGBColorSpace
      m.magFilter = m.minFilter = T.NearestFilter
      m.generateMipmaps = false
    }),
)
const grass = lit(tex.winter_ground, 0xcad7e9),
  crown = lit(tex.oak_leaves_top, 0xffffff, {
    alphaTest: 0.5,
    side: T.DoubleSide,
  }),
  leaf = lit(tex.oak_leaves_side, 0xffffff, {
    alphaTest: 0.5,
    side: T.DoubleSide,
  }),
  dirt = lit(tex.dirt),
  stone = lit(tex.stone),
  log = lit(tex.oak_log),
  end = lit(tex.oak_log_top),
  cobble = lit(tex.cobblestone)
const side = lit(tex.grass_block_snow)
scene.background = new T.Color(0x86caff)
scene.fog = new T.Fog(0xd6c8db, 5, 88)
const amb = new T.AmbientLight(0xffcfbb, 0.24),
  hemi = new T.HemisphereLight(0xc5d8ff, 0xffc5be, 1.54)
scene.add(amb, hemi)
const sun = new T.DirectionalLight(0xffbf86, 4.6)
sun.position.set(-8, 13, 5)
scene.add(sun)
renderer.shadowMap.enabled = true
renderer.shadowMap.type = T.PCFShadowMap
renderer.shadowMap.autoUpdate = true
renderer.shadowMap.needsUpdate = true
sun.castShadow = true
Object.assign(sun.shadow.camera, {
  left: -18,
  right: 18,
  bottom: -14,
  top: 14,
  near: 0.1,
  far: 86,
})
sun.shadow.camera.updateProjectionMatrix()
sun.shadow.mapSize.set(2048, 2048)
sun.shadow.normalBias = 0.024
sun.shadow.bias = -0.00012
// Batch exposed voxel faces by material.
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
// 257 x 257 valley, with low sightlines toward the setting sun.
const ice = lit(tex.ice, 0x93bee9),
  powder = lit(tex.powder, 0xd8e5ff),
  fir = lit(tex.spruce_leaves, 0x538283, {
    alphaTest: 0.46,
    side: T.DoubleSide,
  }),
  bark = lit(tex.spruce_log)
function frozen(x, z) {
  return (
    ((x + 5) / 8) ** 2 + ((z + 17) / 5) ** 2 < 1 ||
    (z < -17 && Math.abs(x + 6 - 4 * sin(z * 0.16)) < 2)
  )
}
function height(x, z) {
  const r = Math.hypot(x, z)
  if (r <= 7) return 0
  const ridge =
    0.53 +
    0.19 * cos(0.15 * x + 0.062 * z) +
    0.13 * sin(0.28 * x - 0.17 * z) +
    0.07 * cos(0.39 * z + 0.53 * x)
  const valley = ramp(Math.abs(x - 0.16 * z), 3, 23)
  const hills = Math.min(6, (r - 7) * (0.06 + 0.25 * valley) * ridge)
  const y0 = hills + ramp(r, 19, 73) * (8 + valley * 23) * ridge
  // Herobrine's house shelf: a flat terrace (top y = 3) cut into the
  // mountain above the lake; its apron slopes down to the ice.
  const pd = ((x + 12.5) / 6) ** 2 + ((z + 22) / 5) ** 2
  if (pd < 1.6) {
    const k = ramp(pd, 0.55, 1.6)
    return Math.round(y0 * k + 3 * (1 - k))
  }
  if (frozen(x, z)) return 0
  return Math.floor(y0)
}
// Smooth ground height for actors: the same field without the voxel
// rounding, so the run up the terrace apron climbs without popping.
function heightSmooth(x, z) {
  const pd = ((x + 12.5) / 6) ** 2 + ((z + 22) / 5) ** 2
  if (pd >= 1.6) return height(x, z)
  const r = Math.hypot(x, z)
  if (r <= 7) return 0
  const ridge =
    0.53 +
    0.19 * cos(0.15 * x + 0.062 * z) +
    0.13 * sin(0.28 * x - 0.17 * z) +
    0.07 * cos(0.39 * z + 0.53 * x)
  const valley = ramp(Math.abs(x - 0.16 * z), 3, 23)
  const hills = Math.min(6, (r - 7) * (0.06 + 0.25 * valley) * ridge)
  const y0 = hills + ramp(r, 19, 73) * (8 + valley * 23) * ridge
  const k = ramp(pd, 0.55, 1.6)
  return y0 * k + 3 * (1 - k)
}
const plants = [
  lit(tex.grass, 0xffffff, { alphaTest: 0.5, side: T.DoubleSide }),
]
const dirs = [
    [0, 1],
    [1, 0],
    [0, -1],
    [-1, 0],
  ],
  trees = [
    [-7, 0, -3],
    [7, 0, -4],
    [-8, 0, 6],
    [5, 0, 4],
  ]
for (let x = -128; x <= 128; x++)
  for (let z = -128; z <= 128; z++) {
    const y = height(x, z),
      r = Math.hypot(x, z)
    if (z === 0 && x >= -2 && x <= 1) continue
    const lake = frozen(x, z)
    face(lake ? ice : grass, x, y, z, 0, -PI / 2)
    if (!lake && r > 6 && r < 22 && sin(x * 0.8) + cos(z * 0.6) > 1.34) {
      const depth = sin(x * 0.8) + cos(z * 0.6) > 1.72 ? 0.25 : 0.125
      face(powder, x, y + depth, z, 0, -PI / 2)
      dirs.forEach(([dx, dz], i) => {
        face(
          powder,
          x + 0.5 * dx,
          y + depth / 2,
          z + 0.5 * dz,
          (i * PI) / 2,
          0,
          depth,
        )
      })
    }
    for (const [i, [dx, dz]] of dirs.entries())
      for (let h = height(x + dx, z + dz); h < y; h++) {
        let args = [x + dx * 0.5, h + 0.5, z + dz * 0.5, (i * PI) / 2]
        face(y > 3 ? stone : h === y - 1 ? side : dirt, ...args)
      }
    if (
      r > 7 &&
      r < 46 &&
      !lake &&
      Math.abs(x - 0.25 * z) > 3.8 &&
      rand() < (r > 21 ? 0.019 : 0.048) &&
      trees.every(([a, b]) => Math.hypot(x - a, z - b) > 3.6) &&
      ((x + 12.5) / 7) ** 2 + ((z + 22) / 6) ** 2 > 1
    )
      trees.push([x, y, z])
    else if (
      !lake &&
      r > 4.4 &&
      r < 13 &&
      !(Math.abs(x) < 1.5 && z > 0) &&
      rand() < 0.14 &&
      !(x > 0 && z > -7 && z < 3 && x < 5)
    ) {
      const p = plants[0]
      face(p, x, y + 0.5, z, 0.78)
      face(p, x, y + 0.5, z, -0.78)
    }
  }
for (let [x, y, z] of trees) {
  const spruce = Math.hypot(x, z) > 14 || x === -7 || x === 5
  let h = (spruce ? 6 : 4) + Math.floor(rand() * 3)
  for (let i = 0; i < h; i++)
    dirs.forEach(([dx, dz], j) =>
      face(
        spruce ? bark : log,
        x + 0.5 * dx,
        y + i + 0.5,
        z + 0.5 * dz,
        (j * PI) / 2,
      ),
    )
  face(end, x, y + h, z, 0, -PI / 2)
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
            face(powder, xx, yy + 1, zz, 0, -PI / 2)
          face(fir, xx, yy, zz, 0, PI / 2)
          dirs.forEach(([dx, dz], i) => {
            if (
              Math.max(Math.abs(a + dx), Math.abs(c + dz)) > w ||
              Math.abs(a + dx) + Math.abs(c + dz) > w + 1 ||
              a === 0 ||
              c === 0
            )
              face(fir, xx + 0.5 * dx, yy + 0.5, zz + 0.5 * dz, (i * PI) / 2)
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
              face(leaf, xx + 0.5 * dx, yy, zz + 0.5 * dz, (i * PI) / 2)
          })
          if (!inside(a, b + 1, c))
            face(b >= 1 ? powder : crown, xx, yy + 0.5, zz, 0, -PI / 2)
          if (!inside(a, b - 1, c)) face(leaf, xx, yy - 0.5, zz, 0, PI / 2)
        }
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
    list.forEach((m, i) => {
      obj.setMatrixAt(i, m)
      if (mat === grass) {
        const [x, y, z] = m.elements.slice(12, 15)
        const walls = dirs.reduce(
          (v, [a, b]) => v + Number(height(x + a, z + b) > y),
          0,
        )
        obj.setColorAt(i, new T.Color().setScalar(1 - 0.11 * walls))
      }
    })
    scene.add(obj)
    obj.receiveShadow =
      mat === powder ||
      mat === ice ||
      mat === fir ||
      mat === bark ||
      mat === grass ||
      mat === crown ||
      mat === leaf ||
      mat === log ||
      mat === side
    obj.castShadow =
      [crown, leaf, log, side, fir, bark, powder].includes(mat) &&
      list.some((m) => Math.hypot(m.elements[12], m.elements[14] + 9) < 27)
  }
}
const lakeSurface = frozenLake(scene, batches.get(ice), tex.ice)
// Episode 02's night lake: the planar reflection carries the twist, so
// it is strengthened past Episode 1's grazing-only fade (constant all
// episode, so seeking stays deterministic).
lakeSurface.material.uniforms.uBoost.value = 4
const landscapeMaterials = [...batches.keys()]
batches.clear()
// Recessed channel, with a deeper drain immediately downstream of the water.
for (let x = -2; x <= 1; x++) {
  for (let z of [-1, 1]) box(side, x, -0.501, z)
  box(stone, x, x === -1 ? -2.5 : -1.5, 0)
}
for (const z of [-1, 1]) box(stone, -1, -1.5, z)
for (let x of [-3, 2]) box(side, x, -0.501, 0)
// Wrong dirt blocks temporarily close the drain and formation cell.
const mistakes = [box(dirt, -1, -0.5, 0), box(dirt, 0, -0.5, 0)]
const reflect = waterSurface(scene)
const waterMat = lit(tex.water_still, 0x3186fc, {
    transparent: true,
    emissive: 0x0f4089,
    opacity: 0.89,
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
 outgoingLight*=mix(vec3(.59,.68,.88),vec3(.92,.91,.96),shade);
 #include <opaque_fragment>`,
    )
}
const dusk = twilight(scene, renderer, sun, [leaf, crown, fir], plants, lavaMat)
valleyMist(landscapeMaterials)
const water = box(waterMat, -2, -0.55, 0),
  flow = box(waterMat, -1, -1, 0),
  lava = box(lavaMat, 1, -0.55, 0),
  tongue = box(lavaMat, 0.48, -0.62, 0),
  rock = box(cobble, 0, -0.5, 0)
// Hide the internal wall between adjacent transparent cells.
for (const [cell, inside] of [
  [water, 0],
  [flow, 1],
]) {
  cell.geometry = cube.clone()
  cell.geometry.groups[inside].count = 0
  cell.material = Array(6).fill(waterMat)
}
const pickup = box(cobble, 0, 0, 0)
tongue.geometry = cube.clone()
const vertices = tongue.geometry.attributes.position
for (let i = 0; i < vertices.count; i++)
  if (vertices.getY(i) > 0) vertices.setY(i, vertices.getX(i) < 0 ? 0.18 : 0.5)
tongue.geometry.computeVertexNormals()
tongue.material = lit(tex.lava_flow, 0xffcc9c, {
  emissive: 0xff6600,
  emissiveMap: tex.lava_flow,
  emissiveIntensity: 0.58,
})
const cracks = Array.from({ length: 10 }, (_, i) => i).map((i) =>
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
function actor(name) {
  const root = new T.Group(),
    skin = lit(tex[name])
  scene.add(root)
  const head = part(root, skin, 0, 24, 0, 0, 0, 8, 8, 8)
  if (name === 'herobrine')
    for (const x of [-0.125, 0.125]) {
      // Surface-aligned light cannot billboard through the sides of the head.
      mesh(plane, flat(0xffffff), x, 0.21875, 0.251, head).scale.set(
        0.125,
        0.0625,
        1,
      )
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
  return { root, arms, legs, head }
}
const hero = actor('herobrine'),
  steve = actor('Steve'),
  hand = part(camera, lit(tex.Steve), 0, 0, 0, 40, 16, 4, 12, 4)
const details = effects(scene, hero, tex, ramp)
const season = winter(scene, hero, tex, ramp, glow)
const sidePick = heldItem(tex.iron_pickaxe, steve.arms[0], 3, 12, 0.58)
sidePick.position.set(0, -0.64, 0.04)
sidePick.rotation.set(-0.58, 1.13, 0.52)
const pick = heldItem(tex.iron_pickaxe, hand, 3, 12, 0.54)
pick.position.set(0, -0.7, -0.039)
for (const actor of [hero, steve]) {
  const shadow = mesh(
    plane,
    new T.MeshBasicMaterial({
      map: haloMap,
      depthWrite: false,
      color: 0x17142b,
      transparent: true,
      opacity: 0.87,
    }),
    0.02,
    0.009,
    0.02,
    actor.root,
  )
  shadow.rotation.x = -PI / 2
  shadow.scale.set(1.74, 1.34, 1)
  actor.shadow = shadow
}
const debris = Array.from({ length: 28 }, () =>
  box(cobble, 0, 0, 0, 0.08, 0.08, 0.08),
)
const steam = Array.from({ length: 22 }, (_, i) => {
  const m = new T.Sprite(
    new T.SpriteMaterial({
      map: i % 3 ? tex.big_smoke_2 : tex.generic_5,
      depthWrite: false,
      color: 0xf6e9df,
    }),
  )
  scene.add(m)
  return m
})
// Contact shading only under actual trees.
for (const [x, y, z] of trees.filter(([x, y, z]) => Math.hypot(x, z) < 10)) {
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
function fill(obj, k, h = 0.91) {
  obj.visible = k > 0
  obj.scale.y = Math.max(0.001, k * h)
  obj.position.y = -1 + obj.scale.y / 2
}
function generator(t) {
  // Episode 02 opens after Episode 1: the machine already works.
  tex.water_still.repeat.y = 1 / 32
  tex.water_still.offset.y = 1 - (1 + (Math.floor(t * 10) % 32)) / 32
  tex.lava_still.repeat.y = 1 / 20
  tex.lava_still.offset.y =
    1 - (1 + 19 - Math.abs(19 - (Math.floor(t * 10) % 38))) / 20
  lavaMat.emissiveIntensity = 0.45 + 0.18 * sin(t * 5)
  mistakes.forEach((m) => (m.visible = false))
  fill(water, 1)
  fill(lava, 1)
  // The generator still runs after Episode 1. When they leave for the
  // lake (70s) nobody tends it, and the water column drains away.
  const drainK = ramp(t, 70, 77)
  flow.visible = drainK < 1
  flow.scale.set(1, 1.91 * (1 - drainK), 1)
  flow.position.set(-1, -1.045 - 0.955 * drainK, 0)
  reflect(
    t,
    -2.5,
    -0.5,
    water.position.y + water.scale.y / 2,
    true,
  )
  fire.intensity = 1.72
  flameHalo.material.opacity = 0.27 + 0.05 * sin(6 * t)
  embers.forEach((e, i) => {
    const phase = (t * 0.62 + i * 0.381) % 1
    e.position.set(
      1 + 0.39 * sin(i * 2) + phase * 0.1,
      phase * 0.82,
      0.28 * sin(i * 5),
    )
    e.material.opacity = 1 - phase
  })
  tongue.visible = false
  rock.visible = true
  cracks.forEach((m) => (m.visible = false))
  pickup.visible = false
  steam.forEach((m, i) => {
    const k = (t * 0.45 + i * 0.037) % 1
    m.visible = true
    m.scale.setScalar(0.12 + 0.3 * k)
    m.material.opacity = 0.32 * (1 - k) ** 2
    m.position.set(0.4 * sin(i * 7) + k * 0.3, -0.08 + k * 0.8, 0.35 * cos(i * 9))
  })
  debris.forEach((m) => (m.visible = false))
}

const lines = [
  [2.5, 5.0, 0, 'Come on... just a little more.'],
  [16.3, 19.1, 1, 'Still at the generator, little brother?'],
  [19.4, 21.4, 0, 'The snowman missed you.'],
  [38.0, 40.3, 1, "Storm's coming. To the lake, quick."],
  [49.0, 51.3, 0, 'First snow on the ice. Look closer.'],
  [52.0, 55.6, 0, 'Herobrine... my reflection. My eye is white.'],
  [56.0, 58.4, 1, 'I see it. Stay close to me.'],
  [63.5, 65.8, 0, 'Herobrine! Wait up!'],
  [75.5, 78.8, 1, 'I built this place. For nights like this.'],
  [84.0, 86.6, 0, 'I lied before. I was scared.'],
  [87.0, 89.8, 1, "I know, little brother. I'm here."],
  [101.5, 104.2, 1, 'Happy New Year, little brother.'],
  [107.0, 109.8, 0, 'Happy New Year, Herobrine.'],
  [121.5, 123.8, 1, 'Eat up, little brother.'],
  [126.0, 128.6, 1, 'Best storm ever, huh?'],
  [133.0, 135.6, 0, 'The storm stopped...'],
]

// --- Episode 02 props, built in Episode 1's voxel language ---
const _a = new T.Vector3(),
  _b = new T.Vector3(),
  _c = new T.Vector3(),
  _up = new T.Vector3(0, 1, 0)
const skyDay = new T.Color(0x86caff),
  skyStorm = new T.Color(0x2c3550),
  skyFlash = new T.Color(0xdfe8ff),
  skyDawn = new T.Color(0xf2c9a8),
  fogDay = new T.Color(0xd6c8db),
  fogStorm = new T.Color(0x39415c),
  skyNight = new T.Color(0x0a0f22),
  fogNight = new T.Color(0x101728)
// Lightning flashes, synced to the mix thunder cues.
const FLASHES = [47.5, 57.5, 63.0, 70.8, 131.0, 137.6]

// Steve's white-eye glow, surface-aligned like Herobrine's eyes in actor().
const steveEyeWhite = new T.MeshBasicMaterial({
    color: 0xffffff,
    transparent: true,
    opacity: 0,
    depthWrite: false,
  }),
  steveEyeHalo = new T.MeshBasicMaterial({
    map: haloMap,
    color: 0xc9faff,
    transparent: true,
    opacity: 0,
    blending: T.AdditiveBlending,
    depthWrite: false,
  })
mesh(plane, steveEyeWhite, -0.125, 0.21875, 0.251, steve.head).scale.set(
  0.125,
  0.0625,
  1,
)
const steveEyeHaloMesh = mesh(plane, steveEyeHalo, -0.125, 0.21875, 0.252, steve.head)
steveEyeHaloMesh.scale.set(
  0.218,
  0.133,
  1,
)
// Frozen test block beside the generator drain; Steve taps it twice.
const iceBlock = box(ice, 1.05, 0.225, 1.3, 0.9, 0.45, 0.9)
iceBlock.castShadow = iceBlock.receiveShadow = true
const tapSpray = Array.from({ length: 12 }, () => {
  const s = new T.Sprite(
    new T.SpriteMaterial({ map: tex.generic_5, depthWrite: false }),
  )
  s.visible = false
  scene.add(s)
  return s
})
// Herobrine's house: a finished cabin on a mountain shelf above the lake,
// built long before the storm. Pack textures only (oak/spruce/cobble/glass).
const oakPlanks = lit(tex.oak_planks),
  sprucePlanks = lit(tex.spruce_planks),
  glassMat = lit(tex.glass, 0xffffff, {
    alphaTest: 0.5,
    emissive: 0xffca7a,
    emissiveMap: tex.glass,
    emissiveIntensity: 0,
  })
function houseBox(mat, x, y, z, w, h, d) {
  const m = box(mat, x, y, z, w, h, d)
  m.castShadow = m.receiveShadow = true
  return m
}
// Cobble foundation and oak floor on the terrace (top y = 3).
houseBox(cobble, -12.5, 2.65, -22, 5.6, 0.7, 5.6)
houseBox(oakPlanks, -12.5, 3.06, -22, 5.0, 0.12, 5.0)
// Walls to y = 5.6; the south wall carries the door gap (x -13..-12, y 3..5).
houseBox(sprucePlanks, -12.5, 4.3, -24.35, 5.0, 2.6, 0.3)
houseBox(sprucePlanks, -14.25, 4.3, -19.65, 2.5, 2.6, 0.3)
houseBox(sprucePlanks, -10.75, 4.3, -19.65, 2.5, 2.6, 0.3)
houseBox(sprucePlanks, -12.5, 5.3, -19.65, 1.0, 0.6, 0.3)
houseBox(sprucePlanks, -14.85, 4.3, -22, 0.3, 2.6, 5.0)
houseBox(sprucePlanks, -10.15, 4.3, -22, 0.3, 2.6, 5.0)
// Corner logs.
for (const [cx, cz] of [
  [-14.85, -24.35],
  [-10.15, -24.35],
  [-14.85, -19.65],
  [-10.15, -19.65],
])
  houseBox(bark, cx, 4.3, cz, 0.38, 2.6, 0.38)
// Windows (warm lamplight spills out at night).
for (const [wx, wy, wz, ww, wh, wd] of [
  [-12.5, 4.6, -24.35, 1.3, 1.1, 0.34],
  [-14.3, 4.6, -19.65, 1.0, 1.1, 0.34],
  [-10.7, 4.6, -19.65, 1.0, 1.1, 0.34],
  [-14.85, 4.6, -20.8, 0.34, 1.1, 1.3],
  [-10.15, 4.6, -22, 0.34, 1.1, 1.3],
])
  houseBox(glassMat, wx, wy, wz, ww, wh, wd)
// Steep plank roof, stepped gables, cobble chimney.
const roofS = houseBox(sprucePlanks, -12.5, 6.25, -20.65, 5.8, 0.16, 3.1)
roofS.rotation.x = 0.51
const roofN = houseBox(sprucePlanks, -12.5, 6.25, -23.35, 5.8, 0.16, 3.1)
roofN.rotation.x = -0.51
houseBox(bark, -12.5, 7.02, -22, 5.9, 0.22, 0.3)
for (const gx of [-14.85, -10.15])
  for (const [gy, gw] of [
    [5.85, 4.4],
    [6.35, 2.9],
    [6.82, 1.3],
  ])
    houseBox(sprucePlanks, gx, gy, -22, 0.3, 0.55, gw)
houseBox(cobble, -14.55, 6.25, -22.4, 0.72, 2.3, 0.72)
houseBox(cobble, -14.55, 7.45, -22.4, 0.95, 0.18, 0.95)
// Oak door on a hinge pivot (swings inward for the run, shut by the wind).
const doorPivot = new T.Group()
doorPivot.position.set(-13.0, 3.0, -19.65)
scene.add(doorPivot)
const doorSlab = box(oakPlanks, 0.5, 1.0, 0, 1.0, 2.0, 0.12, doorPivot)
doorSlab.castShadow = doorSlab.receiveShadow = true
box(bark, 0.88, 1.0, 0.1, 0.12, 0.22, 0.08, doorPivot)
// Interior: plank table for the cake, chest, log stools.
houseBox(oakPlanks, -12.8, 3.55, -21.9, 1.6, 0.14, 1.0)
for (const [lx, lz] of [
  [-13.45, -22.25],
  [-12.15, -22.25],
  [-13.45, -21.55],
  [-12.15, -21.55],
])
  houseBox(oakPlanks, lx, 3.28, lz, 0.14, 0.42, 0.14)
houseBox(oakPlanks, -14.3, 3.32, -23.9, 1.1, 0.5, 0.6)
houseBox(bark, -14.3, 3.62, -23.9, 1.16, 0.12, 0.66)
for (const [sx, sz] of [
  [-13.85, -21.9],
  [-11.75, -21.9],
])
  houseBox(log, sx, 3.2, sz, 0.55, 0.4, 0.55)
// Stone fireplace on the west wall, behind Herobrine's stool; always lit.
houseBox(cobble, -14.6, 3.85, -23.05, 0.55, 1.7, 0.36)
houseBox(cobble, -14.6, 3.85, -21.75, 0.55, 1.7, 0.36)
houseBox(cobble, -14.6, 4.88, -22.4, 0.55, 0.36, 1.7)
houseBox(cobble, -14.5, 3.08, -22.4, 0.85, 0.16, 2.0)
box(bark, -14.68, 3.22, -22.4, 0.14, 0.14, 0.7)
box(bark, -14.66, 3.32, -22.4, 0.12, 0.12, 0.6)
box(
  lit(tex.lava_still, 0xffffff, {
    emissive: 0xff6a1a,
    emissiveMap: tex.lava_still,
    emissiveIntensity: 1.6,
  }),
  -14.72,
  3.26,
  -22.4,
  0.18,
  0.2,
  0.85,
)
const hearthGlow = glow(-14.35, 3.55, -22.4, 1.8, 0xff8a30, 0.45)
const hearthLight = new T.PointLight(0xff8a30, 2.6, 12, 1.5)
hearthLight.position.set(-14.0, 4.05, -22.4)
scene.add(hearthLight)
const tableLight = new T.PointLight(0xffb36b, 0.85, 7, 1.8)
tableLight.position.set(-12.1, 4.7, -20.9)
scene.add(tableLight)
// Chimney smoke.
const chimneySmoke = Array.from({ length: 5 }, () => {
  const s = new T.Sprite(
    new T.SpriteMaterial({
      map: tex.big_smoke_2,
      depthWrite: false,
      color: 0xcfd4dd,
    }),
  )
  scene.add(s)
  return s
})
// Cake: real resource-pack block textures (cake_side/top/bottom/inner).
const cakeGlow = { emissive: 0xffffff, emissiveIntensity: 0.14 }
const cakeSide = lit(tex.cake_side, 0xffffff, {
  ...cakeGlow,
  emissiveMap: tex.cake_side,
}),
  cakeSideBitten = lit(tex.cake_inner, 0xffffff, {
    ...cakeGlow,
    emissiveMap: tex.cake_inner,
  }),
  cakeTop = lit(tex.cake_top, 0xffffff, {
    ...cakeGlow,
    emissiveMap: tex.cake_top,
  }),
  cakeBase = lit(tex.cake_bottom),
  cakeChoc = lit(tex.cake_inner, 0xffffff, {
    ...cakeGlow,
    emissiveMap: tex.cake_inner,
  })
const cakeGeo = new T.BoxGeometry(0.875, 0.5, 0.875)
const cakeGroup = new T.Group()
scene.add(cakeGroup)
const cakeWhole = new T.Mesh(cakeGeo, [cakeSide, cakeSide, cakeTop, cakeBase, cakeSide, cakeSide])
cakeWhole.position.y = 0.25
cakeWhole.castShadow = cakeWhole.receiveShadow = true
cakeGroup.add(cakeWhole)
const cakeBitten = new T.Mesh(cakeGeo, [cakeSideBitten, cakeSide, cakeTop, cakeBase, cakeSideBitten, cakeSide])
cakeBitten.position.y = 0.25
cakeBitten.castShadow = cakeBitten.receiveShadow = true
cakeBitten.visible = false
cakeGroup.add(cakeBitten)
const notch = box(cakeChoc, 0.36, 0.25, 0.31, 0.37, 0.51, 0.39)
notch.visible = false
notch.rotation.y = 0.4
cakeGroup.add(notch)
const slice = new T.Mesh(new T.BoxGeometry(0.34, 0.5, 0.36), [
  cakeChoc,
  cakeSide,
  cakeTop,
  cakeBase,
  cakeSide,
  cakeSide,
])
slice.castShadow = true
scene.add(slice)
// Storm rain: seeded streak points, pure function of t (Episode 1 snowfall style).
const rainSeeds = (() => {
  const rng = T.MathUtils.seededRandom
  rng(7)
  return Array.from({ length: 800 }, () => [
    rng() * 30 - 16,
    rng() * 10,
    rng() * 26 - 18,
  ])
})()
const rainGeo = new T.BufferGeometry()
rainGeo.setAttribute(
  'position',
  new T.BufferAttribute(new Float32Array(800 * 3), 3),
)
const rainMat = new T.PointsMaterial({
  color: 0xbfd4ff,
  size: 0.06,
  transparent: true,
  opacity: 0,
  depthWrite: false,
})
const rain = new T.Points(rainGeo, rainMat)
rain.frustumCulled = false
rain.visible = false
scene.add(rain)
// End fade, parented to the camera like the POV hand.
const fadeQuad = mesh(
  new T.PlaneGeometry(4, 4),
  new T.MeshBasicMaterial({
    color: 0x000000,
    transparent: true,
    opacity: 0,
    depthWrite: false,
    depthTest: false,
  }),
  0,
  0,
  -0.4,
  camera,
)
fadeQuad.renderOrder = 999
const endCardCanvas = document.createElement('canvas')
endCardCanvas.width = endCardCanvas.height = 1024
const ecg = endCardCanvas.getContext('2d')
ecg.fillStyle = '#ffffff'
ecg.font = 'bold 86px monospace'
ecg.textAlign = 'center'
ecg.fillText('Happy New Year,', 512, 470)
ecg.fillText('everyone!', 512, 580)
const endCardTex = new T.CanvasTexture(endCardCanvas)
endCardTex.colorSpace = T.SRGBColorSpace
const endCard = mesh(
  new T.PlaneGeometry(0.42, 0.42),
  new T.MeshBasicMaterial({
    map: endCardTex,
    transparent: true,
    opacity: 0,
    depthWrite: false,
    depthTest: false,
  }),
  0,
  0,
  -0.38,
  camera,
)
endCard.renderOrder = 1000

function animate(t) {
  const K = (list) => keys(t, list)
  const thirdLake = t >= 48 && t < 62
  const thirdShelter = t >= 82
  const third = thirdLake || thirdShelter
  const povWalk = (t >= 40.5 && t < 48) || (t >= 62 && t < 82)
  // Episode 1 twilight drives the base dusk; the storm rides over it.
  const storm =
    ramp(t, 38, 54) * (1 - ramp(t, 124, 142)) + 0.1 * ramp(t, 142, 150)
  const flash = FLASHES.reduce(
    (v, L) =>
      v +
      ramp(t, L, L + 0.045) -
      ramp(t, L + 0.09, L + 0.5) +
      0.45 * (ramp(t, L + 0.17, L + 0.21) - ramp(t, L + 0.27, L + 0.7)),
    0,
  )
  dusk(Math.min(t * 1.35, 60))
  sun.intensity = sun.intensity * (1 - 0.84 * storm) + flash * 5.5
  amb.intensity = 0.24 * (1 - 0.5 * storm) + flash * 0.22
  hemi.intensity = 1.54 * (1 - 0.6 * storm) + flash * 0.35
  const dawn = ramp(t, 140, 150)
  scene.background
    .copy(skyDay)
    .lerp(skyStorm, storm * 0.88)
    .lerp(skyFlash, Math.min(1, flash) * 0.4)
    .lerp(skyDawn, dawn * 0.3 * (1 - storm))
  scene.fog.color
    .copy(fogDay)
    .lerp(fogStorm, storm * 0.85)
    .lerp(skyFlash, Math.min(1, flash) * 0.25)
  scene.fog.near = 5 - 2.2 * storm
  scene.fog.far = 88 - 40 * storm
  // True night falls across the storm run and the house (56s-80s): the
  // day sky never comes back, but hearth, windows and lightning still
  // light every close-up. Episode 1's dusk dome rides underneath.
  const night = smooth((t - 42) / 32)
  const dark = Math.max(night, storm * 0.75)
  if (dark > 0) {
    sun.intensity *= 1 - 0.8 * dark
    hemi.intensity *= 1 - 0.55 * dark
    amb.intensity *= 1 - 0.35 * dark
    scene.background.lerp(skyNight, dark)
    scene.fog.color.lerp(fogNight, dark)
    scene.fog.near = 5 - 2.2 * storm + (2.0 - (5 - 2.2 * storm)) * dark
    scene.fog.far = 88 - 40 * storm + (30 - (88 - 40 * storm)) * dark
  }
  nightMix.value = Math.max(night, storm)
  glassMat.emissiveIntensity = 1.15 * night
  generator(t)
  // Ice-test spray at the two pickaxe taps.
  ;[33.0, 35.8].forEach((tap, ti) => {
    const age = t - tap
    tapSpray.forEach((s, i) => {
      const k = age - i * 0.012
      s.visible = k >= 0 && k < 0.5
      if (!s.visible) return
      const a = i * 2.4 + ti * 1.7
      s.position.set(
        1.05 + Math.cos(a) * 0.44 * k,
        0.45 + k * 1.5 - 3.2 * k * k,
        1.3 + Math.sin(a) * 0.44 * k,
      )
      s.scale.setScalar(0.05 + 0.06 * k)
      s.material.opacity = 0.75 * (1 - k / 0.5)
    })
  })
  // Storm rain streaks.
  rainMat.opacity = 0.55 * storm
  rain.visible = storm > 0.02
  if (rain.visible) {
    const pos = rain.geometry.attributes.position
    rainSeeds.forEach(([x, y, z], i) => {
      pos.setXYZ(
        i,
        x + storm * (((t * 0.9) % 3) - 1.5),
        9 - ((y + t * 7.5) % 9),
        z,
      )
    })
    pos.needsUpdate = true
  }
  // ---- Herobrine: Episode 1 gait solve over Episode 02 routes ----
  const hg = gaitH(t)
  const sitH = ramp(t, 78, 84)
  hero.root.position.set(hg.x, heightSmooth(hg.x, hg.z) + hg.lift - 0.42 * sitH, hg.z)
  hero.shadow.position.y = 0.009 - hg.lift + 0.42 * sitH
  const facing = K([
    [0, 2.6],
    [9, 2.6],
    [14.5, 1.6],
    [16.3, 0.55],
    [19.4, 0.7],
    [21.5, 1.32],
    [38, 1.32],
    [40.5, 3.43],
    [48, 3.2],
    [62, 3.28],
    [64, 4.32],
    [69, 4.08],
    [74, 3.82],
    [78, 1.57],
    [150, 1.57],
  ])
  hero.root.rotation.y = facing + 0.09 * hg.stride
  hero.legs.forEach((leg, i) => {
    const a = (i ? 1 : -1) * hg.stride
    // Keep a side-step outside the other leg, never through it.
    const side = i ? 1 : -1,
      lateral = -hg.stride * sin(hg.heading - facing)
    leg.rotation.x = a * cos(hg.heading - facing)
    leg.rotation.z = side * 0.78 * Math.max(0, lateral)
    const angle = Math.hypot(leg.rotation.x, leg.rotation.z)
    leg.position.y =
      0.75 -
      hg.lift -
      0.75 * (1 - cos(angle)) +
      0.105 * Math.abs(sin(angle)) +
      0.052 * Math.max(0, side * hg.swingFoot) ** 2
    if (sitH > 0) {
      leg.rotation.x += (-1.32 - leg.rotation.x) * sitH
      leg.rotation.z += (side * 0.3 - leg.rotation.z) * sitH
    }
  })
  const talk = lines.reduce(
    (v, [a, b, h]) => v + h * pulse(t, a, b - 0.16, 0.16),
    0,
  )
  const point = pulse(t, 38.0, 40.2),
    reach = pulse(t, 58.0, 61.0, 0.5),
    produce = pulse(t, 93.5, 96.2, 0.4),
    place = pulse(t, 97.0, 100.0, 0.4),
    bite = pulse(t, 111.2, 113.8, 0.35),
    laugh = pulse(t, 114.5, 127, 1.2)
  hero.arms[0].rotation.x =
    hg.stride * 0.91 -
    point * 1.05 -
    reach * 0.55 -
    place * 0.75 -
    bite * 0.62 -
    0.3 * sitH -
    0.12 * laugh * Math.abs(sin(t * 9)) -
    0.06 * sin(t * 2)
  hero.arms[1].rotation.x =
    -0.91 * hg.stride -
    0.06 * sin(t * 2) +
    produce * 0.85 -
    0.35 * pulse(t, 19.4, 21.4, 0.5) -
    0.3 * sitH -
    0.12 * laugh * Math.abs(sin(t * 9 + 1))
  hero.head.rotation.x =
    0.055 +
    0.4 * pulse(t, 49, 58, 0.8) +
    0.5 * bite +
    0.3 * pulse(t, 38, 40.3, 0.4) -
    0.18 * pulse(t, 139.2, 143, 0.6) +
    (0.016 + 0.04 * talk) * sin(t * 6) +
    0.06 * laugh * sin(t * 11)
  hero.head.rotation.y =
    0.07 * sin(t * 1.8) +
    0.35 * pulse(t, 19.4, 21.4, 0.5) -
    0.65 * bite -
    0.4 * place
  hero.head.rotation.z =
    0.1 * pulse(t, 101.5, 104.2, 0.5) + 0.08 * laugh * sin(t * 7.3)
  hero.arms[0].rotation.z = -0.07 - 0.3 * point + 0.2 * place
  hero.arms[1].rotation.z = 0.08 + 0.3 * produce
  details(t)
  season(t, hg.stride, storm)
  // ---- Steve ----
  const sg = gaitS(t)
  steve.root.visible = third
  sidePick.visible = thirdShelter
  const sitS = ramp(t, 78, 84)
  if (third) {
    const steveFacing = thirdLake
      ? 3.31
      : K([
          [82, 0.51],
          [86, -1.57],
          [150, -1.57],
        ])
    steve.root.position.set(sg.x, heightSmooth(sg.x, sg.z) + sg.lift - 0.42 * sitS, sg.z)
    steve.root.rotation.y = steveFacing + 0.09 * sg.stride * (thirdLake ? 1 : 0)
    steve.legs.forEach((leg, i) => {
      const a = (i ? 1 : -1) * sg.stride
      const side = i ? 1 : -1,
        lateral = -sg.stride * sin(sg.heading - steveFacing)
      leg.rotation.x = a * cos(sg.heading - steveFacing)
      leg.rotation.z = side * 0.78 * Math.max(0, lateral)
      const angle = Math.hypot(leg.rotation.x, leg.rotation.z)
      leg.position.y =
        0.75 -
        sg.lift -
        0.75 * (1 - cos(angle)) +
        0.105 * Math.abs(sin(angle)) +
        0.052 * Math.max(0, side * sg.swingFoot) ** 2
      if (sitS > 0) {
        leg.rotation.x += (-1.32 - leg.rotation.x) * sitS
        leg.rotation.z += (side * 0.3 - leg.rotation.z) * sitS
      }
    })
    steve.shadow.position.y = 0.009 - sg.lift + 0.42 * sitS
    steve.arms[0].rotation.x =
      -0.08 -
      0.85 * pulse(t, 53.4, 57.6, 0.45) -
      0.7 * pulse(t, 139.3, 142.2, 0.4) -
      0.5 * pulse(t, 118, 124, 0.6) -
      0.25 * sitS
    steve.arms[1].rotation.x = -0.08 - 0.25 * sitS + 0.1 * sin(t * 2.2)
    steve.arms[0].rotation.z = -0.07
    steve.arms[1].rotation.z = 0.07
    steve.head.rotation.x =
      (thirdLake ? 0.52 * pulse(t, 49.5, 58.5, 0.8) : 0.12) +
      0.3 * pulse(t, 111.2, 113.8, 0.35) +
      0.18 * pulse(t, 139.3, 143, 0.6) +
      -0.3 * pulse(t, 38, 40.3, 0.4) +
      0.02 * sin(t * 5)
    steve.head.rotation.y =
      0.3 * pulse(t, 101.5, 104.2, 0.5) +
      0.5 * pulse(t, 117.5, 124, 0.6) +
      0.5 * pulse(t, 52.5, 58.5, 0.7) +
      0.35 * pulse(t, 139.3, 143, 0.6) +
      0.05 * sin(t * 1.7)
    steve.head.rotation.z = 0.12 * sitS + 0.05 * sin(t * 3)
  }
  // Steve's eye flashes white at the lake, then again at the twist.
  const eyeK = clamp(
    ramp(t, 53.4, 54.3) -
      ramp(t, 57.4, 58.3) +
      ramp(t, 139.3, 139.8) -
      ramp(t, 141.6, 142.4),
  )
  steveEyeWhite.opacity = eyeK * 0.95
  steveEyeHalo.opacity = eyeK * 0.75
  // ---- Cake: produced from behind his back, placed, then bitten ----
  const placeK = ramp(t, 97, 100)
  cakeGroup.visible = t >= 96.4
  const bittenNow = t >= 113.9
  cakeWhole.visible = !bittenNow
  cakeBitten.visible = bittenNow
  notch.visible = bittenNow
  if (cakeGroup.visible) {
    cakeGroup.position.set(-14.45, 3.7, -21.6).lerp(_c.set(-12.85, 3.62, -21.95), placeK)
    cakeGroup.rotation.y = 0.5 * (1 - placeK) + 0.12 * placeK
  }
  slice.visible = t >= 96.4 && t < 113.9
  if (slice.visible) {
    _b.set(0.34, 0.25, 0.3).applyAxisAngle(_up, cakeGroup.rotation.y)
    _b.add(cakeGroup.position)
    if (t < 111.2) {
      slice.position.copy(_b)
      slice.rotation.set(0, cakeGroup.rotation.y + 0.4, 0)
      slice.scale.setScalar(1)
    } else {
      hero.head.localToWorld(_a.set(0, 0, 0.38))
      slice.position.copy(_b).lerp(_a, ramp(t, 111.2, 112.4))
      slice.rotation.set(
        0.3 * ramp(t, 111.2, 112.4),
        cakeGroup.rotation.y + 0.4,
        0,
      )
      slice.scale.setScalar(1 - 0.85 * ramp(t, 113.2, 113.9))
    }
  }
  // Door, chimney smoke and hearth: the house breathes behind them.
  doorPivot.rotation.y =
    t >= 71.2
      ? 1.2 * Math.exp(-(t - 71.2) / 2.2) * Math.cos((t - 71.2) * 5)
      : 0
  chimneySmoke.forEach((s, i) => {
    const f = (((t * 0.09 + i / 5) % 1) + 1) % 1
    s.position.set(-14.55 + f * 0.8, 7.6 + f * 2.3, -22.4)
    s.scale.setScalar(0.45 + f * 1.7)
    s.material.opacity = 0.36 * (1 - f)
  })
  hearthLight.intensity =
    2.6 + 0.55 * Math.sin(t * 11) + 0.3 * Math.sin(t * 23 + 1.7)
  hearthGlow.material.opacity = 0.45 + 0.09 * Math.sin(t * 13 + 0.6)
  tableLight.intensity = 0.85 + 0.15 * Math.sin(t * 9 + 1)
  // ---- POV hand + pickaxe (Episode 1 rig, Ep2 tap times) ----
  const hit = [33.0, 35.8].reduce(
    (v, a) => v + pulse(t, a - 0.2, a + 0.05, 0.15),
    0,
  )
  const wind = [33.0, 35.8].reduce(
    (v, a) => v + pulse(t, a - 0.42, a - 0.24, 0.12),
    0,
  )
  const breath = 0.01 * sin(t * 2.4),
    bob = povWalk ? 0.05 * sg.stride : 0
  hand.visible = !third || thirdLake
  pick.visible = !third || thirdLake
  hand.position.set(
    0.409 - 0.135 * hit,
    -0.724 + 0.03 * hit + breath + bob,
    -0.02,
  )
  if (thirdLake) hand.position.y -= 0.12
  hand.rotation.set(1.86 + 0.25 * hit, 0.225 + 0.14 * hit, 0, 'YXZ')
  if (hit > 0.01 || wind > 0.01) {
    // Attach the tool's grip point to the fist, rotating the head around it.
    hand.position.set(
      0.435 - 0.056 * hit,
      -0.69 + 0.065 * wind + 0.232 * hit + breath,
      -0.036 - 0.08 * hit,
    )
    hand.rotation.set(1.79 + 0.1 * wind, 0.235 + 0.1 * hit, 0, 'YXZ')
    const swing = new T.Euler(
      -0.18 - 0.6 * hit,
      0.12,
      1.47 - 0.27 * wind + 0.52 * hit,
      'YXZ',
    )
    pick.quaternion
      .copy(hand.quaternion)
      .invert()
      .multiply(new T.Quaternion().setFromEuler(swing))
  } else {
    pick.quaternion.set(0, 0, 0, 1)
  }
  // ---- Camera: POV opening, lake wide, POV walks, shelter finale ----
  if (thirdLake) {
    // Steve's view from the ice, over his LEFT shoulder: he stands
    // BEHIND Herobrine (2m ahead) looking down at both reflections in
    // the ice. At 54s he leans in — camera sinks between them and
    // steepens so his reflected white eye (53.4-58.3s) fills the ice.
    const press = Math.exp(-(((t - 54) / 4.5) ** 2))
    const gy = heightSmooth(sg.x, sg.z)
    camera.position.set(
      sg.x - 1.05 + press * 0.3,
      gy + 2.85 - press * 0.4 + 0.012 * Math.sin(t * 1.9),
      sg.z + 2.3 - press * 0.6,
    )
    camera.lookAt(
      -4.8,
      0.55 - press * 0.45,
      -15.4 + press * 1.1,
    )
    camera.fov = 86
  } else if (thirdShelter) {
    // Inside Herobrine's house: wide two-shot from the door corner with
    // the fireplace behind Herobrine, then closer on the cake, then the
    // held close frame for the twist.
    if (t < 96) {
      camera.position.set(-10.7, 4.48, -20.05)
      camera.lookAt(-13.05, 4.0, -22.4)
      camera.fov = 93 - 11 * ramp(t, 82, 83.5)
    } else if (t < 124) {
      camera.position.set(-11.0, 4.32, -20.2)
      camera.lookAt(-12.9, 3.92, -21.95)
      camera.fov = 82 - 6 * ramp(t, 96, 97.5)
    } else {
      const k = ramp(t, 124, 129)
      camera.position.set(
        -11.0 - 1.8 * k,
        4.32 + 0.03 * k,
        -20.2 + 0.25 * k,
      )
      camera.lookAt(-12.8, 3.95, -22.3)
      camera.fov = 76 + 14 * k
    }
  } else if (povWalk) {
    const run = t >= 62
    const sideK = t > 60 ? 1 - ramp(t, 68, 72.5) : 1
    camera.position.set(
      sg.x - sideK * (0.85 * cos(sg.heading) + 0.7 * sin(sg.heading)),
      heightSmooth(sg.x, sg.z) + 1.62 + sg.lift * 1.4 + 0.01 * sin(t * 2.4),
      sg.z + sideK * (0.85 * sin(sg.heading) - 0.7 * cos(sg.heading)),
    )
    // Slip through the doorway into the wide two-shot anchor.
    const doorK = ramp(t, 73.5, 76.5)
    if (doorK > 0)
      camera.position.lerp(_c.set(-10.7, 4.48, -20.05), doorK)
    _a.set(
      sg.x + sin(sg.heading) * 7,
      heightSmooth(sg.x, sg.z) + 1.25,
      sg.z + cos(sg.heading) * 7,
    )
    _b.set(hg.x, heightSmooth(hg.x, hg.z) + 1.4, hg.z)
    _a.lerp(_b, run ? 0.35 + 0.35 * ramp(t, 70, 74) : 0.5)
    camera.lookAt(_a)
    if (run) camera.rotateZ(0.022 * sin(t * 8.5))
    camera.fov = run ? 93 : 90
  } else {
    const aim = K([
      [0, 0],
      [9, 0],
      [12, -0.55],
      [16, -1.25],
      [19.4, -1.25],
      [20.5, 0.55],
      [21.6, 0.55],
      [23, -0.4],
      [26.5, -0.62],
      [28, 0.15],
      [30, 0.7],
      [32.5, 0.05],
      [36, 0.1],
      [38.5, -0.3],
      [40.5, -0.55],
    ])
    const pitchK = K([
      [0, -0.7],
      [9, -0.66],
      [16, -0.38],
      [21, -0.48],
      [26, -0.34],
      [30, -0.48],
      [32.7, -0.72],
      [33.6, -0.54],
      [35.5, -0.72],
      [36.4, -0.54],
      [40.5, -0.46],
    ])
    const lean = pulse(t, 15.6, 18.5, 0.6)
    const camX = 0.03 * sin(t * 1.8),
      camZ = 1.78 - 0.2 * lean + 0.1 * hit
    camera.position.set(
      camX,
      1.62 + breath + 0.1 * pulse(t, 32.8, 33.2, 0.15),
      camZ,
    )
    const yaw = Math.atan2(aim - camX, camZ)
    camera.rotation.set(
      pitchK - 0.03 * hit + 0.009 * sin(t * 2.1),
      -yaw + 0.009 * sin(t * 1.6),
      0.008 * sin(t),
      'YXZ',
    )
    camera.fov = 90 - 7 * pulse(t, 15.8, 18.5, 0.5) - 3 * hit
  }
  fadeQuad.material.opacity = ramp(t, 146.5, 149.6)
  endCard.material.opacity = ramp(t, 147.5, 149.3)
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
draw(0)
export function cover() {
  animate(59)
  camera.fov = 80
  camera.updateProjectionMatrix()
  camera.position.set(-0.7, 1.45, 3.06)
  camera.lookAt(-0.45, 1.02, 0)
  hero.shadow.position.y = 0.009
  hero.root.position.set(0.28, 0, -0.92)
  hero.root.rotation.y = -0.48
  hero.head.rotation.set(0.14, 0.26, -0.09)
  hero.arms[0].rotation.x = -0.86
  steve.root.position.set(-1.27, 0, -0.92)
  steve.root.rotation.y = 0.5
  steve.head.rotation.set(0.17, -0.23, 0.08)
  steve.arms[1].rotation.x = -1
  details(0)
  sidePick.visible = false
  season(0, 0)
  renderer.render(scene, camera)
}
export { output }
