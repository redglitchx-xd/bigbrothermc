import { winter } from './winter.js'
import { gait } from './walk.js'
import { part, heldItem } from './models.js'
import { waterSurface, frozenLake } from './reflection.js'
import { effects } from './effects.js'
import { twilight, valleyMist } from './twilight.js'
import { subtitle } from './captions.js'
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
  'santa snow_golem generic_5 splash_1 ice spruce_log spruce_leaves powder campfire_fire campfire_log campfire_log_lit lava_flow torch flame big_smoke_2 snow grass grass_block_snow winter_ground oak_leaves_side oak_leaves_top iron_pickaxe water_bucket lava_bucket Steve herobrine dirt stone cobblestone oak_log oak_log_top water_still lava_still destroy_stage_0 destroy_stage_1 destroy_stage_2 destroy_stage_3 destroy_stage_4 destroy_stage_5 destroy_stage_6 destroy_stage_7 destroy_stage_8 destroy_stage_9'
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
scene.add(
  new T.AmbientLight(0xffcfbb, 0.24),
  new T.HemisphereLight(0xc5d8ff, 0xffc5be, 1.54),
)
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
  if (sequel && z < -19 && x >= -11 && x <= 2) return false
  return (
    ((x + 5) / 8) ** 2 + ((z + 17) / 5) ** 2 < 1 ||
    (z < -17 && Math.abs(x + 6 - 4 * sin(z * 0.16)) < 2)
  )
}
const sequel = location.pathname.endsWith('/episode2.html')
function height(x, z) {
  if (sequel && x >= -11 && x <= 2 && z >= -29 && z <= 0) return 0
  const r = Math.hypot(x, z)
  if (r <= 7 || frozen(x, z)) return 0
  const ridge =
    0.53 +
    0.19 * cos(0.15 * x + 0.062 * z) +
    0.13 * sin(0.28 * x - 0.17 * z) +
    0.07 * cos(0.39 * z + 0.53 * x)
  const valley = ramp(Math.abs(x - 0.16 * z), 3, 23)
  const hills = Math.min(6, (r - 7) * (0.06 + 0.25 * valley) * ridge)
  return Math.floor(hills + ramp(r, 19, 73) * (8 + valley * 23) * ridge)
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
    if (
      !(sequel && x >= -10 && x <= 1 && z < 0) &&
      !lake &&
      r > 6 &&
      r < 22 &&
      sin(x * 0.8) + cos(z * 0.6) > 1.34
    ) {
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
      trees.every(([a, b]) => Math.hypot(x - a, z - b) > 3.6)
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
  if (sequel && x >= -10 && x <= 6 && z >= -29 && z <= 1) continue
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
frozenLake(scene, batches.get(ice), tex.ice)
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
// The centerline of the handle in iron_pickaxe.png passes through (4,12).
// Both views pivot about that texel, inside the last two pixels of the fist.
const sidePick = heldItem(tex.iron_pickaxe, steve.arms[0], 4, 12, 0.8)
sidePick.position.set(-0.035, -0.55, 0.04)
sidePick.castShadow = sidePick.receiveShadow = true
const pick = heldItem(tex.iron_pickaxe, hand, 4, 12, 0.46)
pick.position.set(0, -0.655, -0.045)
const buckets = ['water_bucket', 'lava_bucket'].map((n) => {
  const item = heldItem(tex[n], hero.arms[0], 7.5, 5, 0.52)
  item.position.set(0, -0.65, 0.075)
  return item
})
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
  mistakes[0].visible = t >= 0.32 && t < 26.7
  mistakes[1].visible = t >= 3.35 && t < 8.5
  tex.water_still.repeat.y = 1 / 32
  tex.water_still.offset.y = 1 - (1 + (Math.floor(t * 10) % 32)) / 32
  tex.lava_still.repeat.y = 1 / 20
  tex.lava_still.offset.y =
    1 - (1 + 19 - Math.abs(19 - (Math.floor(t * 10) % 38))) / 20
  lavaMat.emissiveIntensity = 0.45 + 0.18 * sin(t * 5)
  fill(water, pulse(t, 5, 9, 0.5) + ramp(t, 28, 28.6))
  const width = ramp(t, 28.5, 29.6)
  flow.visible = width > 0
  flow.scale.set(Math.max(0.001, width), 1.91, 1)
  flow.position.set(-1.5 + width / 2, -1.045, 0)
  reflect(
    t,
    -2.5,
    -1.5 + width,
    water.position.y + water.scale.y / 2,
    water.visible,
  )
  fill(lava, ramp(t, 33, 34))
  fire.intensity = 1.72 * lava.scale.y
  flameHalo.material.opacity = lava.scale.y * (0.27 + 0.05 * sin(6 * t))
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
    ramp(t, 37.12, 38.2) -
    ramp(t, 38.2, 38.36) +
    ramp(t, 47.42, 48.42) -
    ramp(t, 48.42, 48.6)
  tongue.visible = progress > 0
  tex.lava_flow.repeat.y = 1 / 16
  tex.lava_flow.offset.y = 1 - (1 + (Math.floor((t * 20) / 3) % 16)) / 16
  tongue.scale.set(progress, 0.91, 1)
  tongue.position.y = -0.545
  tongue.position.x = 0.5 - progress / 2
  rock.visible = (t >= 38.2 && t < 47.42) || t >= 48.42
  cracks.forEach((m, i) => {
    m.visible = i === Math.floor(((t - 45.87) * 10) / 1.55)
  })
  // A dropped cobblestone spins up from the break and flies into the inventory.
  const collect = clamp((t - 47.42) / 1.14)
  pickup.visible = t >= 47.42 && t < 48.55
  pickup.rotation.set(0.32, collect * 6, 0.14)
  pickup.position.set(
    0.18 * collect,
    0.22 + sin(collect * PI) * 0.76,
    collect ** 3 * 2.4,
  )
  pickup.scale.setScalar(0.18 * (1 - ramp(collect, 0.74, 1)))
  const age = t - (t >= 48.42 ? 48.42 : 38.2)
  steam.forEach((m, i) => {
    let k = (age - i * 0.025) / 0.9
    m.visible = k >= 0 && k < 1
    m.scale.setScalar(0.13 + 0.44 * k)
    m.material.opacity = 0.74 * (1 - clamp(k)) ** 2
    m.position.set(0.4 * sin(i * 7) + k * 0.3, k * 1.2, 0.35 * cos(i * 9))
  })
  const dt = t - (t >= 47.42 ? 47.42 : t >= 26.7 ? 26.7 : 8.5)
  debris.forEach((m, i) => {
    m.material = t >= 47.42 ? cobble : dirt
    m.visible = dt >= 0 && dt < 0.55
    m.position.set(
      (t >= 26.7 && t < 47.42 ? -1 : 0) + sin(i * 8) * dt * 2,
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
  [32, 34.33, 1, 'Lava goes on the other side.'],
  [35.1, 37.46, 1, 'And this is where the cobblestone forms.'],
  [39.0, 40.93, 0, 'OHHH! It actually works!'],
  [42.0, 44.42, 1, 'See? Not that difficult.'],
  [48.95, 50.19, 0, 'Thanks, bro!'],
  [50.27, 52.28, 1, 'Anytime, little brother.'],
  [52.32, 54.78, 1, 'Oh, one more thing, little brother.'],
  [54.78, 56.61, 1, 'Water can freeze out here.'],
  [56.61, 58.46, 1, 'Just place a torch next to it,'],
  [58.46, 59.68, 1, "and you're good."],
]
function animate(t) {
  const K = (list) => keys(t, list),
    third = t >= 53.82
  dusk(t)
  generator(t)
  // Dirt particles from the misplaced block.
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
  const { x, z, stride, heading, lift, swingFoot } = gait(t)
  const point = pulse(t, 26, 29) + pulse(t, 30, 33.7) + pulse(t, 34.89, 37.12)
  hero.root.position.set(x, lift, z)
  hero.shadow.position.y = 0.009 - lift
  const facing = K([
    [0, PI],
    [16.55, PI],
    [17.52, 2.22],
    [19.8, 2.72],
    [21, 3.2],
    [22, 3.85],
    [23.6, 4.93],
    [24.9, 6.32],
    [26, 6.32],
    [27.7, 5.88],
    [29, 5.88],
    [30.4, 6.41],
    [32, 6.52],
    [33.7, 6.52],
    [35.77, 6.28],
    [50.8, 6.28],
    [51.98, 7.84],
    [52.37, 7.84],
    [53.41, 6.28],
    [56.66, 5.89],
  ])
  hero.root.rotation.y = facing + 0.09 * stride
  hero.legs.forEach((leg, i) => {
    const a = (i ? 1 : -1) * stride
    // Keep a side-step outside the other leg, never through it.
    const side = i ? 1 : -1,
      lateral = -stride * sin(heading - facing)
    leg.rotation.x = a * cos(heading - facing)
    leg.rotation.z = side * 0.78 * Math.max(0, lateral)
    const angle = Math.hypot(leg.rotation.x, leg.rotation.z)
    leg.position.y =
      0.75 -
      lift -
      0.75 * (1 - cos(angle)) +
      0.105 * Math.abs(sin(angle)) +
      0.052 * Math.max(0, side * swingFoot) ** 2
  })
  hero.arms[0].rotation.x =
    stride * 0.91 -
    point * 1.12 -
    0.57 * pulse(t, 12, 13) -
    0.6 * pulse(t, 41.87, 42.75) -
    0.68 * pulse(t, 50.23, 51.84) -
    0.94 * pulse(t, 55.81, 57.72, 0.46) -
    0.28 * pulse(t, 56.71, 57.25, 0.23) -
    0.15 * sin(t * 4) * point
  hero.arms[1].rotation.x =
    -0.91 * stride - 0.06 * sin(t * 2) - 0.45 * pulse(t, 18, 19.5)
  const talk = lines.reduce(
    (v, [a, b, h]) => v + h * pulse(t, a, b - 0.16, 0.16),
    0,
  )
  hero.head.rotation.x =
    0.055 +
    0.43 * pulse(t, 20, 23.7) +
    0.42 * pulse(t, 25.6, 41.13) +
    0.51 * pulse(t, 44.42, 48.79) +
    0.41 * pulse(t, 53.9, 58.44, 0.52) +
    (0.016 + 0.036 * talk) * sin(t * 6)
  hero.head.rotation.y =
    0.075 * sin(t * 1.8) +
    0.41 * pulse(t, 50.5, 51.52, 0.48) -
    0.76 * pulse(t, 52.09, 52.99, 0.43) +
    0.73 * pulse(t, 17.35, 20.2, 0.6) +
    0.49 * pulse(t, 23.15, 24.26, 0.68) -
    0.29 * pulse(t, 16.27, 16.97, 0.46) -
    0.32 * pulse(t, 52.49, 55.67, 0.41)
  hero.head.rotation.z =
    0.145 * pulse(t, 12.1, 14.2, 0.5) -
    0.12 * pulse(t, 41.87, 43.59, 0.5) +
    0.08 * pulse(t, 50.23, 51.2, 0.3) +
    0.17 * pulse(t, 52.26, 54.04, 0.26)
  hero.arms[0].rotation.z = -0.07 - 0.24 * point + 0.4 * pulse(t, 31, 33.7)
  hero.arms[1].rotation.z =
    0.08 + 0.28 * pulse(t, 12, 14) + 0.19 * pulse(t, 41.93, 43.25)
  details(t)
  season(t, stride)
  const strikes = [45.87, 46.27, 46.72, 47.05, 47.42]
  const hit = [0.32, 3.35, 5, 8.5, 9, ...strikes].reduce(
    (v, a) => v + pulse(t, a - 0.17, a, 0.16),
    0,
  )
  pick.visible = t >= 45.07 && !third
  buckets[0].visible = t >= 27 && t < 28.73
  buckets[1].visible = t >= 31.8 && t < 33.52
  buckets.forEach((bucket, i) => {
    const at = i ? 33.0 : 28,
      tilt = pulse(t, at - 0.38, at + 0.33, 0.3)
    // Vanilla placement: tip the bucket and set the source in its cell.
    // Do not stretch a solid beam from the hand into the ground.
    bucket.rotation.set(1.24, 0.46, tilt * (i ? -1 : 1))
  })
  const breath = 0.01 * sin(t * 2.4)
  hand.visible = !third
  // Attach the tool's grip point to the fist, rotating the head around it.
  hand.position.set(0.409 - 0.135 * hit, -0.724 + 0.03 * hit + breath, -0.02)
  hand.rotation.set(1.86 + 0.25 * hit, 0.225 + 0.14 * hit, 0, 'YXZ')
  hand.position.y -= 0.12 * sin(Math.PI * ramp(t, 10.65, 12))
  if (t < 45.07) hand.position.y -= 0.5 * ramp(t, 44.81, 45.07)
  // Bring the fist up from below frame. Follow through, rebound briefly,
  // then lower it clear of the newly regenerated cobblestone.
  if (pick.visible) {
    const wind = strikes.reduce(
      (v, a) => v + pulse(t, a - 0.29, a - 0.15, 0.12),
      0,
    )
    const recoil = strikes.reduce(
      (v, a) => v + pulse(t, a + 0.015, a + 0.085, 0.07),
      0,
    )
    const lower =
      1 -
      ramp(t, 45.07, 45.51) +
      0.52 * ramp(t, 47.64, 48.31) +
      0.48 * ramp(t, 48.42, 49.2)
    hand.position.set(
      0.432 - 0.055 * hit + 0.025 * wind,
      -0.66 +
        0.053 * wind +
        0.21 * hit -
        0.025 * recoil -
        0.57 * lower +
        breath,
      -0.105 - 0.115 * hit,
    )
    hand.rotation.set(
      1.84 + 0.035 * wind - 0.05 * hit,
      0.238 + 0.11 * hit,
      0,
      'YXZ',
    )
    const swing = new T.Euler(
      -0.24 - 0.58 * hit,
      0.14,
      1.49 - 0.24 * wind + 0.48 * hit + 0.09 * recoil + 0.2 * lower,
      'YXZ',
    )
    pick.quaternion
      .copy(hand.quaternion)
      .invert()
      .multiply(new T.Quaternion().setFromEuler(swing))
  }
  steve.root.visible = third
  sidePick.visible = third
  steve.root.position.set(-0.18, 0, 2.52)
  // Face the center of the trench, independently of the rear camera dolly.
  const towardSource = pulse(t, 54.94, 58.34, 0.72)
  const nod = pulse(t, 58.69, 59.05, 0.33)
  steve.root.rotation.y = Math.atan2(
    -0.5 - steve.root.position.x,
    -steve.root.position.z,
  )
  steve.head.rotation.set(
    0.26 + 0.125 * towardSource + 0.13 * nod + 0.014 * sin(t * 2),
    0.29 * towardSource,
    0.028 * towardSource,
  )
  steve.arms[1].rotation.x = -0.06 + 0.026 * sin(t * 2)
  steve.arms[0].rotation.set(
    -0.19 + 0.035 * sin(t * 2) - 0.045 * towardSource,
    0,
    -0.27,
  )
  // Local +Z is forward. Turn the tool away from the hip, not behind it.
  sidePick.rotation.set(0, -PI, -1.57 + 0.035 * sin(t * 2 - 0.4), 'YXZ')
  const follow =
    pulse(t, 10.65, 24.7, 1.12) +
    pulse(t, 41.07, 43.96, 0.9) +
    pulse(t, 48.65, 55.2, 0.85)
  const jump = pulse(t, 14.9, 15.18, 0.24)
  const mining = pulse(t, 44.42, 48.51, 0.55)
  const reveal = pulse(t, 11.6, 16.8, 0.65)
  const close = pulse(t, 41.13, 43.84, 0.7) + pulse(t, 48.79, 54.1, 0.75)
  const demo = pulse(t, 26.1, 29.4, 0.65) + pulse(t, 31.1, 33.84, 0.65)
  const contact = pulse(t, 37.19, 38.76, 0.75)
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
    [33.0, 0.78],
    [34.4, 0.64],
    [35.77, -0.38],
    [37.8, -0.4],
    [39.27, -0.52],
    [39.93, 0.11],
    [41.0, -0.24],
    [45.42, 0],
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
    [35.1, -0.25],
    [37.8, -0.37],
    [39.27, -0.23],
    [40.6, -0.38],
    [45.42, -0.51],
    [47.42, -0.52],
    [48.42, -0.31],
  ])
  const settle = pulse(t, 11.54, 11.88, 0.33)
  const camZ =
    3.72 -
    1.2 * follow -
    1.85 * start -
    1.26 * mining +
    0.23 * jump +
    0.16 * settle -
    0.91 * demo -
    0.63 * contact
  const camX =
    -0.45 * (1 - follow) -
    0.42 * start +
    0.41 * mining -
    0.039 * sin(t * 1.8) +
    0.32 * close
  const yaw = Math.atan2(aim - camX, camZ),
    target = Math.atan2(x - camX, camZ - z)
  // A small anticipatory glance, then a fast turn with a soft landing.
  const turn = ramp(t, 10.66, 11.94),
    snap = turn ** 2 * (3 - 2 * turn)
  const yawWeight = t < 12 ? snap : follow
  camera.fov =
    90 +
    4 * pulse(t, 10.62, 11.33, 0.49) -
    17 * start -
    23 * follow -
    (5 + 6 * ramp(t, 11.94, 13.5)) * reveal -
    13 * close +
    6 * jump -
    5 * mining
  if (third) {
    const q = ramp(t, 53.82, 60)
    camera.fov = 66 - 2 * q
    camera.position.set(-3.32 + q * 0.19, 2.65 + q * 0.95, 7.62 - q * 0.71)
    camera.lookAt(-0.13 - 0.055 * q, 0.99 - 0.08 * q, 0.12)
  } else {
    camera.position.set(
      camX,
      1.62 + breath + jump * 0.29 + 0.27 * mining + 0.4 * demo + 0.52 * contact,
      camZ,
    )
    camera.rotation.set(
      pitch * (1 - follow) -
        0.13 * demo -
        0.12 * contact +
        follow * (-0.128 + 0.085 * jump) +
        0.009 * sin(t * 2.1) +
        0.06 * settle -
        0.05 * sin(PI * snap) -
        hit * 0.038,
      -(yaw * (1 - yawWeight) + target * yawWeight) -
        0.11 * pulse(t, 40.8, 43.8, 0.85) +
        0.072 * pulse(t, 10.23, 10.69, 0.26) -
        0.055 * settle +
        0.009 * sin(t * 1.6),
      -0.056 * sin(PI * snap) +
        0.019 * settle +
        0.075 * pulse(t, 6.4, 8) +
        0.095 * jump +
        0.004 * sin(t),
      'YXZ',
    )
  }
  // Cut to the drain for the pause between the water and lava lines.
  // Aim down the reflected sightline to Herobrine as he changes sides.
  if (t >= 29.7 && t < 31.25) {
    const q = ramp(t, 29.7, 31.25)
    hand.visible = false
    camera.position.set(-2.03 - 0.16 * q, 1.25, 1.55 + 0.2 * q)
    camera.fov = 40
    camera.lookAt(-1.47 + 0.34 * q, -0.1, 0.03)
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

// Reuse the actual valley and rig meshes, not a recording of episode one.
export const stage = {
  height,
  grass,
  trees,
  scene,
  camera,
  renderer,
  hero,
  steve,
  hand,
  pick,
  sidePick,
  box,
  lit,
  tex,
  glow,
  season,
  dusk,
  generator,
  sun,
  rock,
  cracks,
  pickup,
  tongue,
  output,
  ctx,
  haloMap,
  ramp,
  pulse,
  keys,
  landscapeMaterials,
}
