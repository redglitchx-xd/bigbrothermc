import { model } from './props.js'
import { horizon } from './horizon.js'
import { forest as plantForest } from './forest.js'
import { steps, settle } from './motion.js'
import * as T from 'three'
import { stage } from '../scene.js'
import { heldItem } from '../models.js'
import { subtitle } from '../captions.js'
import { snowman, campfire } from '../winter.js'
const {
  scene,
  camera: C,
  renderer,
  hero: H,
  steve: S,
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
} = stage
const { sin, cos, PI } = Math,
  V = (...p) => new T.Vector3(...p),
  rand = T.MathUtils.seededRandom
const lines = await (await fetch('episode2/lines.json')).json()
await Promise.all(
  'diamond_pickaxe red_wool blue_wool oak_door_top oak_door_bottom glass furnace_front_on furnace_side furnace_top crafting_table_front crafting_table_side crafting_table_top'
    .split(' ')
    .map(async (n) => {
      let t = (tex[n] = await new T.TextureLoader().loadAsync(
        'episode2/' + n + '.png',
      ))
      t.colorSpace = T.SRGBColorSpace
      t.minFilter = t.magFilter = T.NearestFilter
    }),
)
window.draw(3599)
const canvas = renderer.domElement
renderer.shadowMap.enabled = true
renderer.shadowMap.type = T.PCFSoftShadowMap
const wrist = new T.Group()
wrist.position.y = -0.285
H.arms[0].add(wrist)
const beds = await Promise.all(
  ['blue_bed_head', 'blue_bed_foot', 'red_bed_head', 'red_bed_foot'].map(model),
)
// Camera-facing kick from the snowy ground separates dark silhouettes.
const rim = new T.DirectionalLight(0x9dceff, 0.58)
rim.position.set(3, 4, 3)
scene.add(rim, sun.target)
sun.target.position.set(-3, 0, -12)
// Separate reflection-only eyes for the low ice insert; they never appear in the direct view.
const mirror = scene.children.find(
  (o) => o.isReflector && o.material.uniforms.frost,
)
mirror.camera.layers.enable(3)

// Keep emissive eyes legible during the ice insert without making the ice a mirror.
const insert = { value: 0 }
mirror.material.uniforms.insert = insert
mirror.material.fragmentShader =
  'uniform float insert;\n' +
  mirror.material.fragmentShader.replace(
    'reflected*.125,strength',
    'reflected*.125,mix(strength*(1.-insert),.94,smoothstep(2.3,5.8,reflected.r))',
  )
mirror.material.needsUpdate = true
const reflectionEyes = [-0.125, 0.125].map((dx) => {
  const eye = box(
    new T.MeshBasicMaterial({ color: new T.Color(4, 4, 4), fog: false }),
    dx,
    1.72,
    0.27,
    0.15,
    0.125,
    0.012,
    H.root,
  )
  return eye
})
const oldSnow = scene.children.find((o) => o.isPoints),
  sky = scene.children.find((o) => o.renderOrder === -100),
  hemi = scene.children.find((o) => o.isHemisphereLight)
oldSnow.visible = false
// Let opaque surfaces reject sky pixels before running the cloud shader.
sky.renderOrder = 100
sky.material.vertexShader = sky.material.vertexShader.replace(
  '1.);}',
  '1.);gl_Position.z=gl_Position.w;}',
)
// Render near opaque fragments before distant terrain on software WebGL.
renderer.setOpaqueSort(
  (a, b) =>
    a.groupOrder - b.groupOrder ||
    a.renderOrder - b.renderOrder ||
    a.z - b.z ||
    a.id - b.id,
)
let sequential = false
window.sceneWidth = (width) => {
  sequential = true
  renderer.setSize(width, (width * 16) / 9, false)
  renderer.shadowMap.autoUpdate = false
  renderer.shadowMap.needsUpdate = true
}

const night = { value: 0 },
  whiteout = { value: 0 }
Object.assign(sky.material.uniforms, { night, whiteout })
sky.material.fragmentShader =
  'uniform float night,whiteout;\n' +
  sky.material.fragmentShader.replace(
    'gl_FragColor=vec4(c,1.);',
    `vec2 moon=abs(d.xy-vec2(-.15,.34));
 vec3 blue=mix(vec3(.019,.045,.119),vec3(.001,.002,.018),smoothstep(.0,.6,y));
 if(hash(floor(cell))>.987 && length(fract(cell)-.5)<.115)blue+=.61*smoothstep(.08,.32,y);
 if(d.z<0.){blue+=vec3(.24,.42,.68)*exp(-length(moon)*11.)*smoothstep(.7,1.,night);if(max(moon.x,moon.y)<.052)blue=mix(blue,vec3(.88,.96,1.),smoothstep(.7,1.,night));}
 gl_FragColor=vec4(mix(mix(c,blue,night),vec3(.098,.157,.252),whiteout),1.);`,
  )
sky.material.needsUpdate = true
for (const mat of landscapeMaterials) {
  const prior = mat.onBeforeCompile
  mat.onBeforeCompile = (shader, r) => {
    prior.call(mat, shader, r)
    shader.fragmentShader = shader.fragmentShader.replace(
      'gl_FragColor.rgb=mix(gl_FragColor.rgb,veil,density);',
      '#include <fog_fragment>',
    )
  }
  mat.needsUpdate = true
}
const chunks = scene.children.filter((o) => o.isInstancedMesh)
for (const o of chunks) o.computeBoundingSphere()
const visibility = horizon(stage, chunks)
const golem = new T.Group()
scene.add(golem)
const pose = snowman(golem, tex, ramp)
pose(60)
const snowbody = golem.children[0]
snowbody.position.set(0, 0, 0)
const lantern = await model('template_lantern')
wrist.add(lantern)
lantern.position.set(0, -0.34, 0.105)
lantern.scale.setScalar(0.82)
const lamp = new T.PointLight(0xffa642, 5, 5.8)
lantern.add(lamp)
lamp.position.set(0, -0.45, 0.04)
glow(0, -0.43, 0.02, 1.8, 0xff9831, 0.48, lantern)
const tool = heldItem(tex.diamond_pickaxe, wrist, 3, 13, 0.85)
tool.position.set(0, -0.27, 0.022)
tool.rotation.set(0, -PI / 2, -0.81, 'YXZ')
tool.castShadow = true
// The POV model has its own projection and pivot. Never show the empty hand through the grip.
C.add(pick)
pick.layers.set(2)
C.layers.enable(2)
pick.scale.setScalar(0.56 / 16)
sidePick.visible = false
const mat = (n) => lit(tex[n], 0xffffff, { alphaTest: 0.34 }),
  wood = mat('spruce_log'),
  leaves = lit(tex.spruce_leaves, 0x427376, { alphaTest: 0.45 }),
  snow = mat('powder')
const originalGolem = scene.children.find(
  (o) => o.isGroup && o.position.z === -5.35,
)
const nearTrees = new T.Group()
scene.add(nearTrees)
plantForest(nearTrees, wood, leaves, snow, [
  [-6, -6, 8],
  [2, -7, 10],
  [-8, -13, 9],
  [1, -15, 7],
  [3, 1, 9],
  [3, -5, 7],
  [2, -10, 8],
  [-9, -2, 10],
  [-9, -9, 7],
  [0, -20, 10],
  [-10, -21, 9],
  [-9, -16, 7],
  [-1, -29, 8, 4],
  [-7, -28, 9, 5],
  [-4, -29, 7, 4],
])
// A five-by-five hollow at the far shore. Local coordinates keep its floor level.
const hill = new T.Group()
hill.position.set(-5, 0, -24)
scene.add(hill)
const dirt = mat('dirt'),
  stone = mat('stone'),
  plank = mat('oak_log'),
  furnishings = [],
  dig = []
function block(m, x, y, z, w = 1, h = 1, d = 1) {
  const a = box(m, x, y, z, w, h, d, hill)
  a.castShadow = a.receiveShadow = true
  if ((m === dirt || m === stone) && h === 1) {
    // Ambient contact at floor, ceiling and wall corners, interpolated per vertex.
    a.geometry = a.geometry.clone()
    const colors = [],
      v = a.geometry.attributes.position
    for (let j = 0; j < v.count; j++) {
      const X = x + v.getX(j),
        Y = y + v.getY(j),
        Z = z + v.getZ(j)
      const k =
        (Y < 0.1 || Y === 3 ? 0.76 : 1) *
        (Math.abs(X) === 2.5 ? 0.74 : 1) *
        (Z === -3.5 || Z === 1.5 ? 0.79 : 1)
      colors.push(k, k, k)
    }
    a.geometry.setAttribute('color', new T.Float32BufferAttribute(colors, 3))
    m.vertexColors = true
  }
  return a
}
for (let x = -5; x <= 5; x++)
  for (let z = -4; z <= 2; z++) {
    const top = Math.floor(
      4 -
        Math.max(0, Math.abs(x) - 3) * 0.78 +
        Math.max(0, 1 - z) * 0.47 +
        0.48 * cos(x * 1.53 + z * 0.7),
    )
    const summit =
      Math.max(top, Math.abs(x) <= 3 ? 4 : 1) +
      (z === 2 && (x === -2 || x === 3) ? 1 : 0)
    for (let y = 0; y < summit; y++) {
      if (Math.abs(x) < 3 && z > -4 && z < 2 && y < 3) continue
      if (z === 2 && Math.abs(x) < 3 && y < 3) {
        if (!((x === 0 && y < 2) || (x === 1 && y === 1)))
          setProp(
            block(dirt, x, y + 0.5, z),
            111.83 + (x + 2) * 0.071 + y * 0.042,
          )
        continue
      }
      if (z === 2 && ((x === 0 && y < 2) || (x === 1 && y === 1))) continue
      block(y < 2 && z < 2 ? stone : dirt, x, y + 0.5, z)
    }
    const cap = z === 2 ? 0.125 * (1 + Math.abs(x % 3)) : 0.16
    block(snow, x, summit + cap / 2, z, 1, cap, 1)
  }
for (let z = 1; z >= -3; z--)
  for (let x of [0, -1, 1, -2, 2])
    for (let y of [1, 0, 2])
      dig.push(
        block(
          z === 1 && y + (x === 1 || x === -2 ? 0 : 1) > 0 ? dirt : stone,
          x,
          y + 0.5,
          z,
        ),
      )
for (let x = -2; x <= 2; x++)
  for (let z = -3; z <= 1; z++) block(stone, x, -0.485, z)
for (let x = -6; x <= 6; x++)
  for (let z = -4; z <= 3; z++) {
    if (Math.abs(x) < 3 || (z < 3 && Math.abs(x) < 6)) continue
    const layers = Math.max(
      0,
      6 - Math.abs(x) + Math.round(1.2 * cos(x * 0.8 - z)),
    )
    for (let y = 0; y < layers; y++) block(dirt, x, y + 0.5, z)
    if (layers) block(snow, x, layers + 0.08, z, 1, 0.16, 1)
  }
// Stepped, snowy outcrops merge the shelter front into the bank.
for (const [x, z, n] of [
  [-3, 4, 2],
  [-2, 3, 2],
  [2, 3, 1],
  [3, 4, 2],
  [4, 4, 1],
  [-4, 4, 1],
  [-3, 5, 1],
]) {
  for (let k = 0; k < n; k++) block(k ? dirt : stone, x, k + 0.5, z)
  block(snow, x, n + 0.105, z, 1, 0.21, 1)
}
// Irregular snow shelf above the door, with a low stone seam on the right.
for (const [x, y] of [
  [-2, 3],
  [-1, 3],
  [2, 2],
  [2, 1],
]) {
  block(y === 3 ? dirt : stone, x, y + 0.5, 3)
  if (y !== 1) block(snow, x, y + 1.1, 3, 1, 0.2, 1)
}
function setProp(a, t) {
  furnishings.push([a, t])
  return a
}
const pane = setProp(block(mat('glass'), 1, 1.5, 2, 1, 1, 0.06), 112.1)
const door = new T.Group()
hill.add(door)
door.position.set(-0.5, 0, 2.45)
for (let j = 0; j < 2; j++)
  box(
    mat(j ? 'oak_door_top' : 'oak_door_bottom'),
    0.5,
    j + 0.5,
    0,
    1,
    1,
    0.11,
    door,
  )
const torch = season.torch.clone()
hill.add(torch)
torch.position.set(1, 1.72, -3.32)
torch.rotation.x = 0.32
const heat = new T.PointLight(0xff983a, 2.2, 4)
hill.add(heat)
heat.position.set(-1.82, 0.8, 0.02)
for (let i of [-1, 1]) {
  const n = i < 0 ? 'furnace' : 'crafting_table',
    s = mat(n + '_side'),
    front = mat(n + '_front' + (i < 0 ? '_on' : ''))
  if (i < 0) {
    front.emissiveMap = front.map
    front.emissive.set(0xff9843)
  }
  setProp(
    block([s, s, mat(n + '_top'), s, front, s], i * 2, 0.51, -1),
    i < 0 ? 110.6 : 110.1,
  )
  for (let j = 0; j < 2; j++) {
    const bed = beds[(i < 0 ? 0 : 2) + j]
    hill.add(bed)
    bed.position.set(i, 0.015, j - 2)
    setProp(bed, i < 0 ? 111.1 : 111.6)
  }
}
const blanket = block(mat('red_wool'), 1, 0.69, -1.35, 0.84, 0.24, 1.51)
const hearth = new T.Group()
hill.add(hearth)
const flicker = campfire(hearth, tex, glow)
hearth.position.set(-3, 0, 1)
const bounce = new T.PointLight(0xffb664, 0, 5.3)
hill.add(bounce)
bounce.position.set(0.33, 2.56, 0.16)
const matTable = mat('crafting_table_front'),
  matFurnace = mat('furnace_front_on'),
  matBlue = mat('blue_wool'),
  matRed = mat('red_wool')
const placement = box(dirt, 0, -0.264, 0.17, 0.29, 0.29, 0.29, wrist)
const roomLight = new T.PointLight(0xffb25a, 0, 5)
roomLight.position.set(0, 1.45, -2.29)
hill.add(roomLight)
const divider = block(dirt, 0, 0.51, -1.5),
  particles = Array.from({ length: 32 }, () =>
    box(stone, 0, 0, 0, 0.05, 0.05, 0.05),
  )
// All snow positions are evaluated analytically: seeking cannot change the wind.
rand(829)
const seeds = Array.from({ length: 2800 }, () => [
  rand() * 12,
  rand() * 6,
  rand() * 12,
  rand() + 0.5,
])
const snowGeo = new T.BufferGeometry(),
  pos = new T.BufferAttribute(new Float32Array(seeds.length * 3), 3)
snowGeo.setAttribute('position', pos)
const storm = new T.Points(
  snowGeo,
  new T.PointsMaterial({
    map: tex.snow,
    size: 0.049,
    opacity: 0.77,
    transparent: true,
    depthWrite: false,
  }),
)
storm.layers.set(2)
storm.frustumCulled = false
scene.add(storm)
const prints = Array.from({ length: 88 }, () => {
  let o = box(
    new T.MeshBasicMaterial({
      color: 0x294874,
      transparent: true,
      depthWrite: false,
    }),
    0,
    0.012,
    0,
    0.19,
    0.004,
    0.31,
  )
  return o
})
const breath = Array.from({ length: 8 }, () =>
  box(
    new T.MeshBasicMaterial({
      color: 0xe9faff,
      transparent: true,
      depthWrite: false,
    }),
    0,
    0,
    0,
  ),
)
const hits = [0.43, 0.78, 1.13, 7.38, 7.73, 8.08, 11.97, 12.32, 12.67],
  breaks = [1.13, 8.08, 12.67]
const path = (t) =>
  2 -
  7.1 * ramp(t, 27, 34.9) -
  6.65 * ramp(t, 42, 49.6) -
  1.64 * ramp(t, 51, 54.8) -
  3.7 * ramp(t, 59.8, 66.8)
// Work in shot/reverse-shot bursts. One sound and burst per visible break.
const digTimes = dig.map(
  (_, i) => 101.4 + Math.floor(i / 3) * 0.324 + (i % 3) * 0.054,
)
const marks = [
  ...Array.from({ length: 16 }, (_, i) => 27.5 + i * 0.43),
  ...Array.from({ length: 15 }, (_, i) => 42.4 + i * 0.46),
  ...Array.from({ length: 13 }, (_, i) => 59.95 + 0.41 * i),
]
function frame(t) {
  const R = (a, b) => ramp(t, a, b),
    P = (a, b, d) => pulse(t, a, b, d),
    K = (...k) => keys(t, k),
    nightfall = R(14, 30),
    gust =
      P(20, 21.4, 0.55) +
      0.28 * P(26, 57, 4) +
      0.61 * R(58, 65) +
      0.39 * P(63, 66, 1.45) -
      0.27 * P(77, 88, 2),
    inside = t >= 112.45 && t < 148.15,
    home = t >= 92,
    forest = (t >= 29 && t < 33.8) || (t >= 43 && t < 46.55)
  const talk = lines.find(([a, b]) => a <= t && t < b),
    speech = talk?.[2] ? sin((t - talk[0]) * 13) * 0.047 : 0
  const step = ((2 - path(t)) * PI) / 0.52,
    walk =
      P(27.2, 33.85, 0.7) +
      P(42.1, 48.82, 0.7) +
      P(51, 54.2, 0.51) +
      P(59.86, 66, 0.58),
    stride = sin(step) * walk,
    bob = 0.028 * walk * cos(2 * step),
    idle = 0.012 * sin(t * 2.9)
  const fall = R(80.99, 81.63) - R(86.6, 88.31),
    z = path(t),
    x = -0.08 - 2.31 * R(27, 30) - 1.23 * R(43, 50) - 0.9 * R(60, 67)
  H.shadow.position.y = 0.011
  const indoorLight = R(110, 113) - R(147, 149.5)
  rim.intensity = 0.38 - 0.22 * nightfall - 0.065 * indoorLight
  night.value = nightfall
  whiteout.value = gust * 0.4
  dusk(59 + t)
  season(60 + t, stride + 0.6 * gust)
  generator(60 + t)
  sun.color.set(0xffbf86).lerp(new T.Color(0x9bbfff), nightfall)
  sun.intensity = 3.18 - 2.56 * nightfall
  sun.position.set(-13, 19, -41)
  hemi.intensity = 1.4 - 0.94 * nightfall - 0.1 * indoorLight
  hemi.color.set(0xc5d8ff).lerp(new T.Color(0x6989cf), nightfall)
  scene.fog.color
    .set(0xedb3ae)
    .lerp(new T.Color(0x1c355f), nightfall)
    .lerp(new T.Color(0x6683a9), gust)
  scene.fog.near = 4 - 3.55 * gust
  scene.fog.far = K(
    [0, 253],
    [16, 241],
    [21, 32],
    [24, 177],
    [42, 107],
    [57, 64],
    [62, 19],
    [65, 9.55],
    [67, 8],
    [74, 14],
    [80, 21],
    [91, 33],
    [110, 22],
    [150, 33],
  )
  if (originalGolem) {
    originalGolem.visible = t < 27
    const brace = P(20.11, 24, 0.39)
    for (let i of [3, 4]) {
      const arm = originalGolem.children[i]
      arm.quaternion.slerp(
        new T.Quaternion().setFromEuler(
          new T.Euler(0, 0, (i === 3 ? -1 : 1) * 1.61),
        ),
        brace,
      )
    }
  }
  hill.visible = true
  if (t < 92) {
    dig.forEach((o) => (o.visible = true))
    for (const [o] of furnishings) o.visible = false
    torch.visible = hearth.visible = door.visible = divider.visible = false
    roomLight.intensity = heat.intensity = bounce.intensity = 0
  }
  blanket.visible = t >= 147.32
  blanket.position.y =
    0.69 + 0.013 * sin(t * 3) + 0.083 * P(154.46, 155.1, 0.22)
  C.layers.enable(1)
  // Skip off-screen reflection passes only when the surfaces are out of the shot.
  mirror.visible = (t >= 24 && t < 104) || t >= 148
  for (const m of scene.children)
    if (m.isReflector && m !== mirror && t > 28) m.visible = false
  const h = H.root,
    head = H.head,
    arms = H.arms,
    legs = H.legs
  h.visible = true
  h.position.set(-1.12, 0, -1.54)
  h.rotation.set(0, 0.24, 0, 'XYZ')
  head.rotation.set(0.08 + speech, 0.07, 0.045 * sin(t * 2), 'XYZ')
  season.hat.rotation.x = gust * 0.11 + 0.026 * sin(t * 4)
  S.root.visible = false
  for (let i = 0; i < 2; i++) {
    let sign = i ? 1 : -1
    arms[i].rotation.set(-0.11 + sign * 0.48 * stride, 0, sign * (0.1 + idle))
    legs[i].rotation.set(-sign * 0.58 * stride, 0, 0.034 * sign)
  }
  lantern.visible = t >= 26.68 && t < 96.96
  tool.visible = t >= 97 && t < 109.42
  const atlas = lantern.userData.atlas
  atlas.offset.y =
    1 - (1 + (Math.floor(t * 2.5) % (1 / atlas.repeat.y))) * atlas.repeat.y
  lamp.intensity = lantern.visible ? 3.34 + 0.12 * sin(t * 8) : 0
  if (lantern.visible) {
    arms[0].rotation.set(-0.92 + stride * 0.18, 0, -0.22)

    lantern.quaternion
      .copy(wrist.quaternion)
      .invert()
      .multiply(arms[0].quaternion.clone().invert())
      .multiply(
        new T.Quaternion().setFromEuler(
          new T.Euler(0.16 * sin(step - 0.6) * walk, 0.32, 0.077 * sin(t * 3)),
        ),
      )
  }
  placement.visible = false
  for (const leg of H.legs) {
    leg.position.y = 0.75
    leg.position.z = 0
    leg.position.x = leg === H.legs[0] ? -0.125 : 0.125
  }
  const aim = V(),
    cam = C.position
  let roll = 0.008 * sin(t * 2.2),
    fov = 84
  hand.visible = false
  pick.visible = false
  const look = (cx, cy, cz, tx, ty, tz) => {
    cam.set(cx, cy, cz)
    aim.set(tx, ty, tz)
  }
  if (t < 27) {
    const up = K(
      [0, 0],
      [1.44, 0],
      [2.14, 1],
      [5.85, 1],
      [6.84, 0],
      [12.95, 0],
      [13.69, 1],
      [17, 1],
      [18, 1.23],
      [19.53, 1],
      [26.9, 1],
    )
    let flinch = P(20.38, 20.86, 0.39)
    look(
      0,
      1.61 + idle - 0.29 * flinch,
      1.91,
      -1.12 * up + 0.39 * flinch,
      -0.34 + 1.83 * up - 0.78 * flinch,
      0 - 1.49 * up,
    )
    roll += 0.106 * flinch
    fov -= 16 * up
    aim.x += 1.92 * P(20.67, 21.57, 0.47)
    aim.z -= 1.8 * P(20.67, 21.57, 0.47)
    head.rotation.x +=
      0.39 * P(13.4, 14.91, 0.54) - 0.52 * P(15.12, 17.52, 0.67) + 0.22 * flinch
    head.rotation.z += 0.18 * P(2, 4, 0.55)
    h.rotation.y -= 0.73 * P(15, 17.8, 0.7)
    const fold = P(1.38, 14.56, 0.58)
    for (let i = 0; i < 2; i++) {
      arms[i].rotation.x -= fold * (0.46 + 0.17 * i) + flinch * 1.6

      arms[i].rotation.z += (i ? -1 : 1) * fold * 0.39
    }
    const age = t - (breaks.filter((a) => a <= t).at(-1) ?? -2)
    rock.visible = age > 0.74
    pickup.visible = age < 0.41
    pickup.position.set(0, 0.12 + 0.53 * sin(age * 7), age * 2)
    pickup.rotation.y = age * 8
    pickup.scale.setScalar(0.19)
    tongue.visible = age < 0.74
    tongue.scale.x = Math.min(1, age * 2)
    tongue.position.x = 0.5 - tongue.scale.x / 2
    cracks.forEach(
      (m, i) =>
        (m.visible = breaks.some(
          (a) => Math.floor(((t - a + 0.88) * 10) / 0.88) === i,
        )),
    )
    pick.visible = t < 14.92
  } else if (t < 63.8) {
    let face = P(34, 41.27, 0.82) + P(48.29, 59.4, 0.74),
      close = P(51.58, 59.83, 1),
      dist = 2.33 - 0.91 * close
    h.position.set(
      x - 1.05 + 0.59 * face,
      0.042 * walk + bob,
      z - dist - 1.16 * (1 - R(27, 28.5)),
    )
    h.rotation.y = PI - 2.89 * face - 2.85 * (1 - R(27, 28.24))
    head.rotation.y = -0.52 + 0.5 * face
    head.rotation.z += 0.19 * P(39.11, 40.72, 0.36) - 0.17 * P(56.9, 59, 0.53)
    steps(H, 2 - z + 0.12, walk)
    if (forest) {
      const u = t < 40 ? (t - 29) / 4.8 : (t - 43) / 3.55
      // A fixed dolly rail in the world. No tree transforms depend on the camera.
      const rail = t < 40 ? [5.9, 1.18, -1.8] : [5.3, 1.47, -8.42]
      look(
        rail[0] + 0.9 - 0.66 * u,
        rail[1] + 0.18 * u,
        rail[2] - 0.84 * u,
        (h.position.x + x) / 2,
        1.14,
        h.position.z + 0.31,
      )
      fov = 39
    } else {
      const search = P(46.68, 48.3, 0.56) + P(52.2, 53.22, 0.33)
      look(
        x + 0.039 * stride,
        1.61 + idle + bob,
        z,
        h.position.x + 0.61 * search,
        1.44 + 0.12 * face - 0.38 * search + idle,
        h.position.z,
      )
      roll += 0.016 * stride + 0.081 * search
      fov = 78 - 9 * face
    }
  } else if (t < 92) {
    const turn = K(
        [63, 0],
        [66, 0],
        [67, 0.57],
        [69, -0.72],
        [71, 0.46],
        [73.5, 0.77],
        [74.28, 3.56],
        [75.2, 3.08],
        [76.5, 3.26],
        [78.98, 3.14],
        [79.9, 6.32],
        [80.7, 6.28],
        [81.52, 6.44],
        [84, 6.28],
      ),
      down = P(76.71, 79.14, 0.77) + 0.73 * P(63.74, 66.9, 0.88),
      near = R(79.25, 79.95),
      reach = P(84.1, 87.88, 0.84)
    h.visible = t >= 77.12
    h.position.set(
      x - 0.12,
      0,
      z -
        1.62 +
        0.47 * near -
        0.43 * fall +
        0.34 * reach +
        3.14 * (1 - R(79.19, 79.76)),
    )
    h.rotation.y = 0.1 + PI * (1 - R(79.21, 79.74))
    head.rotation.x = 0.16 + 0.55 * fall + speech
    head.rotation.z +=
      0.16 * P(80, 81, 0.28) + 0.115 * sin(t * 15) * P(82, 83.6, 0.3)
    arms[1].rotation.x -= 1.12 * reach + 0.52 * P(88.53, 90.3, 0.67)
    arms[1].rotation.z -= 0.31 * reach
    const y =
      1.61 + idle - 1.27 * fall + 0.09 * sin(19 * t) * P(81.48, 82, 0.18)
    look(
      x,
      y,
      z + 0.41 * fall,
      x + sin(turn) - 0.51 * P(63.74, 66.9, 0.88),
      y + 0.05 - 2.08 * down + 1.04 * fall + 0.18 * P(79.72, 80.9, 0.24),
      z + 0.41 * fall - cos(turn),
    )
    roll += 0.27 * fall + 0.071 * sin(t * 3) * P(64, 75, 1)
    fov = 85 + 12 * fall - 14 * P(79.65, 80.8, 0.26)
    hand.visible = t >= 85 && t < 89
  } else {
    const ox = -5,
      oz = -24
    h.position.set(ox - 0.88, 0, oz + 3.52)
    h.rotation.y = 0.62
    head.rotation.y = 0.21
    let digturn = R(99.42, 100.61)
    h.rotation.y += 2.23 * digturn
    arms[0].rotation.x -=
      0.29 * R(96.66, 97.4) +
      digturn * (0.69 + 0.64 * cos(((t - 101.4) * PI) / 0.324))
    tool.rotation.y = -2.69 + (2.69 - PI / 2) * digturn
    tool.rotation.z = -0.55 - 0.26 * digturn
    arms[0].rotation.z -= 0.34 * (1 - digturn) * R(96.55, 97.23)
    tool.scale.setScalar(0.053 * R(97, 97.21))
    const inwards = R(101.48, 109.74),
      build = R(109.4, 109.84)
    h.position.z -= 4.19 * inwards
    h.position.x += 0.55 * inwards
    h.rotation.y +=
      0.36 * inwards +
      build *
        K(
          [109.4, 0],
          [109.99, -0.98],
          [110.14, -0.98],
          [110.53, 0.95],
          [110.75, 0.95],
          [111.06, 0.48],
          [111.27, 0.48],
          [111.56, -0.62],
          [111.77, -0.62],
          [112.38, -2.27],
        )
    const swing = [109.88, 110.1, 110.6, 111.1, 111.6, 112.1, 112.31].reduce(
      (v, a) => v + P(a - 0.12, a, 0.11),
      0,
    )
    head.rotation.x += 0.38 * digturn + 0.16 * swing
    head.rotation.y *= 1 - digturn
    if (t >= 101.08 && t < 109.3) {
      const cycle = (t - 101.08) / 0.324,
        i = Math.floor(cycle),
        target = dig[Math.min(74, i * 3)].position
          .clone()
          .lerp(
            dig[Math.min(74, (i + 1) * 3)].position,
            ramp(cycle - i, 0.24, 0.98),
          )
      const yaw = Math.atan2(
        h.position.x - ox - target.x,
        Math.max(0.9, h.position.z - oz - target.z),
      )
      const weight = P(101, 109, 0.3)
      head.rotation.y += 0.56 * yaw * weight
      arms[0].rotation.y = 0.69 * yaw * weight
    }
    arms[0].rotation.x =
      arms[0].rotation.x * (1 - build) - build * (0.36 + 1.12 * swing)
    placement.visible = t >= 109.51 && t < 112.27
    placement.material =
      t < 110.1
        ? matTable
        : t < 110.6
          ? matFurnace
          : t < 111.1
            ? matBlue
            : t < 111.6
              ? matRed
              : dirt
    const strideIn = P(101.46, 109.22, 0.49)
    steps(H, 4.19 * inwards, strideIn)
    const pivot = P(99.43, 100.37, 0.27) + P(109.88, 112.32, 0.12)
    if (t < 112.45)
      legs.forEach((leg, i) => {
        const swingFoot = Math.max(0, (i ? -1 : 1) * sin(12 * t))
        leg.position.y += 0.12 * pivot * swingFoot
        const pivotOffset =
          pivot * (1 - swingFoot) * 0.28 * sin(12 * t + i * PI)
        leg.position.x *= cos(pivotOffset)
        leg.position.z = 0.125 * sin(pivotOffset)
      })
    roomLight.intensity = t >= 109.65 ? 1.4 + 0.2 * sin(t * 17) : 0
    hearth.visible = t >= 109.65
    flicker(t)
    bounce.intensity = t < 109.65 ? 0 : 1.31 + 0.14 * sin(t * 13)
    torch.children[1].intensity = 2.65
    const done = digTimes.filter((a) => a <= t).length
    dig.forEach((o, i) => (o.visible = i >= done))
    for (const [o, at] of furnishings) o.visible = t >= at
    door.visible = t >= 112.1
    door.rotation.y = -1.46 * (1 - R(112.12, 112.46))
    torch.visible = t >= 109.88
    heat.intensity = t >= 110.6 ? 2.95 + 0.28 * sin(t * 12) : 0
    divider.visible = t >= 123.85 && t < 128.55
    if (t < 112.45) {
      const d = R(99.3, 101),
        u = R(101, 110.3),
        enter = R(108.1, 111.86)
      look(
        ox + 0.83 - 0.32 * d + 0.45 * enter,
        1.59 + idle + 0.035 * strideIn * cos(inwards * 48),
        oz + 5.63 - u * 3.65 - enter * 0.92,
        ox - 0.91 + 0.71 * d + 0.26 * sin(t * 4) * strideIn,
        1.47 - 0.43 * d + 0.18 * sin(t * 6.8) * strideIn,
        oz + 3.54 - 3.46 * d - u * 1.47,
      )
      pick.visible = t > 100.1 && t < 109.89
      const buildLook = P(109.45, 112.15, 0.3)
      aim.x +=
        buildLook *
        K(
          [109.38, 0],
          [110.09, 1.3],
          [110.64, -1.44],
          [111.11, -0.75],
          [111.64, 0.78],
          [112.26, 0],
        )
      aim.y -= 0.34 * buildLook
      fov = 83 + 11 * d
    } else {
      const lie = R(130.12, 132.05),
        tour = R(112.58, 115.62),
        pull = R(146.33, 150.54),
        sit = R(128.83, 130.11)
      h.position.set(ox - 0.33, 0, oz - 0.34)
      h.rotation.set(0, 1.99, 0, 'YXZ')
      head.rotation.set(0.12 + speech, 0.21, 0.04 * sin(3 * t))
      arms[0].rotation.x =
        -0.28 - 1.15 * P(122.85, 124.19, 0.39) - 0.94 * P(128, 129, 0.3)
      placement.visible = t >= 122.46 && t < 123.85
      placement.material = dirt
      if (t >= 128.68) settle(H, R, P, ox, oz)
      head.rotation.z +=
        0.103 * P(117, 119, 0.42) -
        0.16 * P(121, 122.6, 0.45) +
        0.14 * P(126.4, 128.2, 0.45)
      arms[1].rotation.x -= 0.71 * P(116.84, 119, 0.57)
      arms[1].rotation.z += 0.39 * P(116.84, 119, 0.57)
      const focusBlock = P(122.77, 128.92, 0.61)
      look(
        ox + 0.7 + 0.29 * tour,
        1.62 - 0.34 * sit - 0.34 * lie + idle,
        oz + 1.22 - 2.73 * tour + pull * 8.36,
        ox - 0.33 * tour,
        1.04 + 0.53 * tour - 0.67 * lie - 0.88 * focusBlock,
        oz - 1.49 + 0.84 * tour - 0.83 * focusBlock - 0.92 * lie,
      )
      cam.y += 0.55 * R(146.33, 148.06)
      fov = 96 - 17 * lie
      aim.x += 0.38 * pull + 0.42 * P(134.46, 136.22, 0.53)
      aim.z -= 0.36 * lie
      aim.x -= 0.21 * lie * (1 - pull)
      aim.y += 0.42 * pull + 0.43 * P(134.46, 136.22, 0.53)
      if (t >= 150.54) {
        const u = R(150.54, 153.31)
        look(
          ox + 2.93 - u * 0.88,
          1.28 + 0.49 * u,
          oz + 7.5 - u * 1.26,
          ox + 0.47,
          1.3,
          oz + 3,
        )
        fov = 66 - 9 * R(153, 158)
      }
    }
  }
  H.shadow.visible = t < 130.1
  const cameo = P(31, 32.84, 0.39) + P(47, 48.31, 0.32)
  golem.visible = t >= 150.48 || cameo > 0
  const arrive = R(150.49, 153.11),
    knock = [153.24, 153.59, 153.97].reduce(
      (a, b) => a + P(b - 0.13, b, 0.118),
      0,
    )
  golem.position.set(-2.27 - 2.47 * arrive, 0.008, -19.11 - 1.735 * arrive)
  if (t < 150)
    golem.position.set(
      t < 40 ? -6.89 : -7.72,
      0.018,
      t < 40 ? -6.18 + 1.24 * cameo : -13.31 + 1.21 * cameo,
    )
  snowbody.rotation.y =
    t < 150 ? 1.18 : PI + 0.77 * (1 - arrive) - 2.48 * R(155.69, 157.32)
  snowbody.children[4].rotation.set(
    0,
    -0.62 * arrive - 0.94 * knock,
    0.29 - 0.37 * knock,
  )
  snowbody.children[0].rotation.z = -0.22 * R(156.19, 157.16)
  const hit =
    hits.reduce((sum, a) => sum + P(a - 0.115, a, 0.114), 0) +
    P(100.85, 109.61, 0.24) * (0.5 + 0.5 * cos(((t - 101.4) * 2 * PI) / 0.648))
  const swing = hit,
    lower =
      P(1.55, 6, 0.45) + R(13, 14.9) * (1 - R(99, 100)) + R(109.24, 109.83)
  const lens = Math.tan((fov * PI) / 360) / Math.tan((42 * PI) / 180)
  pick.position.set(
    (0.317 - 0.088 * swing) * lens,
    (-0.48 + 0.115 * swing) * lens - 0.63 * lower + idle,
    -0.58 - 0.17 * swing,
  )
  pick.rotation.set(-0.02 - 0.21 * swing, PI / 2, 0.34 - 0.78 * swing, 'YXZ')
  hand.visible =
    !forest && ((t >= 14.5 && t < 100.19) || (t >= 109.78 && t < 131))
  hand.traverse((o) => o.layers.set(2))
  const help = P(85.36, 87.62, 0.68),
    shield = P(20.47, 21.27, 0.31) + P(63.32, 65.8, 0.72),
    hide =
      1 - R(14.5, 15.04) + R(99.64, 100.18) - R(109.79, 110.21) + R(129.67, 131)
  hand.position.set(
    0.322 * lens + 0.113 + 0.018 * stride - 0.133 * help,
    -0.573 * lens -
      0.206 +
      idle +
      bob +
      0.16 * shield +
      0.12 * help -
      0.45 * hide,
    -0.012,
  )
  hand.rotation.set(
    1.96 + 0.24 * shield + 0.23 * help + 0.046 * stride,
    0.225 + 0.24 * shield,
    0,
    'YXZ',
  )
  if (pick.visible) {
    hand.visible = true
    hand.rotation.set(2.04 + 0.14 * swing, 0.36, 0, 'YXZ')
    hand.position
      .copy(pick.position)
      .sub(V(0, -0.635, -0.038).applyQuaternion(hand.quaternion))
  }
  let impact =
    [...breaks, ...digTimes, 128.55].filter((a) => a <= t).at(-1) ?? -1
  let age = t - impact,
    origin =
      impact < 90
        ? V(0, 0.04, 0)
        : impact > 120
          ? V(-5, 0.8, -25.5)
          : dig[digTimes.indexOf(impact)].position.clone().add(hill.position)
  particles.forEach((o, i) => {
    o.visible = age < 0.43
    o.material =
      impact < 90
        ? rock.material
        : impact > 120
          ? dirt
          : dig[digTimes.indexOf(impact)].material
    o.position
      .copy(origin)
      .add(
        V(
          sin(i) * age * 1.52,
          age * (i % 4) - age * age * 5,
          cos(i) * age * 1.59,
        ),
      )
    o.scale.setScalar(0.079 * (1 - R(impact + 0.16, impact + 0.43)))
  })
  insert.value = R(77.03, 77.47) - R(77.53, 78.25) - 0.34 * P(77.6, 78.99, 0.6)
  const reveal = t >= 77.12 && t < 79.61
  // First a glint, then a silhouette in the same reflection pass.
  mirror.camera.layers.disable(4)
  if (t >= 77.5 && reveal) mirror.camera.layers.enable(4)
  H.root.traverse((o) => o.layers.set(reveal ? 4 : 0))
  reflectionEyes.forEach((o) => {
    o.visible = reveal && t < 77.5
    o.layers.set(3)
    o.scale.x = 0.175 * R(77.12, 77.46)
  })
  if (t >= 88.4 && t < 92) {
    const u = R(88.4, 92)
    h.position.z -= 2.27 * u
    h.position.x -= 1.27 * u
    h.rotation.y += PI * R(88.6, 89.4)
    steps(H, 2.6 * u, P(88.48, 91.7, 0.29))
    cam.z -= 1.21 * u
    aim.lerp(h.position.clone().add(V(0, 1.43, 0)), u)
  }
  if (reveal) {
    lantern.visible = false
    lamp.intensity = 0
    head.rotation.x = 0.37
    head.rotation.y = 0
  }
  C.lookAt(aim)
  C.rotateZ(roll)
  C.fov = fov
  C.updateProjectionMatrix()
  C.updateMatrixWorld()
  prints.forEach((o, i) => {
    const a = marks[Math.floor(i / 2)],
      u = t - a
    o.visible = u >= 0 && u < 8 && !home
    o.material.opacity =
      a > 59 ? 0.55 * (1 - ramp(t, 64.61, 66.72)) : 0.38 * (1 - ramp(u, 2, 8))
    o.position.set(
      -0.08 -
        2.31 * ramp(a, 27, 30) -
        1.23 * ramp(a, 43, 50) -
        0.9 * ramp(a, 60, 67) -
        (i % 2 ? 1.05 : 0) +
        0.139 * (i % 4 < 2 ? 1 : -1),
      0.014,
      path(a) - (i % 2 ? 2.33 : 0),
    )
  })
  const exhale = head.localToWorld(V(0, 0.088, 0.27))
  breath.forEach((o, i) => {
    const u = (t * 0.52 + i * 0.031) % 1
    o.visible = h.visible && t < 109.4 && !reveal && u < 0.41
    o.position
      .copy(exhale)
      .add(
        V(0.19 * u * sin(i) + gust * u, 0.45 * u, 0.76 * u * cos(h.rotation.y)),
      )
    o.scale.setScalar(0.025 + 0.13 * u)
    o.material.opacity = 0.21 * (1 - u / 0.41)
  })
  // Keep the visible doorway clear, with storm particles outdoors only.
  const count = Math.floor(700 + 2040 * gust)
  storm.visible = !inside
  snowGeo.setDrawRange(0, count)
  for (let i = 0; i < count; i++) {
    const [a, b, c, v] = seeds[i],
      px =
        ((a +
          120 +
          t * v * 0.45 +
          1.2 * sin(t * 0.77 + i) +
          (Math.max(t - 58, 0) * 3.47 + gust * 2) * v -
          cam.x) %
          12) -
        6,
      py = 6 - ((b + t * v * 1.6) % 6),
      pz = ((c + 120 - cam.z) % 12) - 6
    pos.setXYZ(
      i,
      px + cam.x,
      (home && pz + cam.z < -21.48) || px * px + pz * pz < 0.36 ? 10 : py,
      pz + cam.z,
    )
  }
  pos.needsUpdate = true
  visibility(cam, inside ? 12 : scene.fog.far + 6)
  if (sequential) {
    // Cache the sun atlas between adjacent frames; always update during digging.
    if (Math.round(t * 60) % 2 === 0 || (t >= 101 && t < 112.5))
      renderer.shadowMap.needsUpdate = true
  }
  renderer.render(scene, C)
  ctx.imageSmoothingEnabled = canvas.width !== output.width
  ctx.drawImage(canvas, 0, 0, output.width, output.height)
  const w = output.width,
    y = output.height
  if (talk) {
    let tile = subtitle(talk),
      s = w / 148
    ctx.imageSmoothingEnabled = false
    ctx.drawImage(
      tile,
      Math.round(11 * s),
      Math.round(0.719 * y - tile.height * s),
      Math.round(tile.width * s),
      Math.round(tile.height * s),
    )
  }
  const veil = 0.13 * P(63.77, 65.05, 0.76) + 0.49 * P(81.37, 81.68, 0.18)
  ctx.fillStyle = `rgba(218,232,255,${veil})`
  ctx.fillRect(0, 0, w, y)
  ctx.fillStyle = `rgba(0,0,0,${R(157.42, 157.97)})`
  ctx.fillRect(0, 0, w, y)
}
window.poseAudit = () => ({
  trees: nearTrees.children.map((o) => o.getWorldPosition(V()).toArray()),
  steve: S.root.visible,
  lantern: lantern.children.length,
  beds: beds.map((b) => b.children.length),
  shadows: renderer.shadowMap.enabled,
  eye:
    reflectionEyes[0].visible ||
    (H.root.layers.isEnabled(4) && mirror.camera.layers.isEnabled(4)),
  camera: C.position.toArray(),
  grip: tool
    .getWorldPosition(V())
    .distanceTo(wrist.localToWorld(V(0, -0.27, 0.022))),
  handGrip: pick.visible
    ? pick
        .getWorldPosition(V())
        .distanceTo(hand.localToWorld(V(0, -0.635, -0.038)))
    : 0,
  pickYaw: pick.rotation.y,
  rigid: [H, S].every((actor) =>
    [...actor.arms, ...actor.legs].every((part) =>
      part.scale.equals(V(1, 1, 1)),
    ),
  ),
  feet: H.legs.map((leg) =>
    [
      leg.localToWorld(V(0, -0.75, -0.125)),
      leg.localToWorld(V(0, -0.75, 0.125)),
    ]
      .sort((a, b) => a.y - b.y)[0]
      .toArray(),
  ),
})
window.render2 = (i) => {
  frame(i / 60)
  return output.toDataURL('image/png').split(',')[1]
}
if (!location.search.includes('offline')) {
  canvas.replaceWith(output)
  let audio = document.querySelector('audio'),
    last = -1
  function show() {
    let i = Math.floor(audio.currentTime * 60)
    if (i !== last) {
      frame(i / 60)
      last = i
    }
    requestAnimationFrame(show)
  }
  show()
}
