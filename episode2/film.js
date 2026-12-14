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
  'diamond_pickaxe lantern red_bed_head_up red_bed_foot_up blue_bed_head_up blue_bed_foot_up red_wool blue_wool oak_door_top oak_door_bottom glass furnace_front_on furnace_side furnace_top crafting_table_front crafting_table_side crafting_table_top'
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
const fast = location.search.includes('draft'),
  canvas = renderer.domElement
if (fast) renderer.shadowMap.enabled = false
// Camera-facing kick from the snowy ground separates dark silhouettes.
const rim = new T.DirectionalLight(0x9dceff, 0.58)
rim.position.set(3, 4, 3)
scene.add(rim)
// Separate reflection-only eyes for the low ice insert; they never appear in the direct view.
const mirror = scene.children.find(
  (o) => o.isReflector && o.material.uniforms.frost,
)
mirror.camera.layers.enable(3)
const reflectionEyes = [-0.125, 0.125].map((dx) => {
  const eye = box(
    new T.MeshBasicMaterial({ color: 0xffffff }),
    dx,
    1.72,
    0.27,
    0.15,
    0.093,
    0.012,
    H.root,
  )
  return eye
})
const oldSnow = scene.children.find((o) => o.isPoints),
  sky = scene.children.find((o) => o.renderOrder === -100),
  hemi = scene.children.find((o) => o.isHemisphereLight)
oldSnow.visible = false
const night = { value: 0 },
  whiteout = { value: 0 }
Object.assign(sky.material.uniforms, { night, whiteout })
sky.material.fragmentShader =
  'uniform float night,whiteout;\n' +
  sky.material.fragmentShader.replace(
    'gl_FragColor=vec4(c,1.);',
    `vec2 moon=abs(d.xy-vec2(-.15,.34));
 vec3 blue=mix(vec3(.108,.178,.315),vec3(.004,.009,.046),smoothstep(.0,.6,y));
 if(hash(floor(cell))>.987 && length(fract(cell)-.5)<.115)blue+=.61*smoothstep(.08,.32,y);
 if(d.z<0.){blue+=vec3(.24,.42,.68)*exp(-length(moon)*11.)*smoothstep(.7,1.,night);if(max(moon.x,moon.y)<.052)blue=mix(blue,vec3(.88,.96,1.),smoothstep(.7,1.,night));}
 gl_FragColor=vec4(mix(mix(c,blue,night),vec3(.44,.58,.78),whiteout),1.);`,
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
const golem = new T.Group()
scene.add(golem)
const pose = snowman(golem, tex, ramp)
pose(60)
const snowbody = golem.children[0]
snowbody.position.set(0, 0, 0)
const lantern = heldItem(tex.lantern, H.arms[0], 7.5, 2, 0.64)
lantern.position.set(0, -0.554, 0.095)
const lamp = new T.PointLight(0xffab51, 4, 4)
lantern.add(lamp)
lamp.position.set(0, -8, 1)
glow(0, -8, 0, 31, 0xff9928, 0.64, lantern)
const tool = heldItem(tex.diamond_pickaxe, H.arms[0], 3, 13, 0.91)
tool.position.set(0, -0.568, 0.03)
tool.rotation.set(0, -PI / 2, -0.81, 'YXZ')
tool.castShadow = true
// The POV model has its own projection and pivot. Never show the empty hand through the grip.
C.add(pick)
pick.layers.set(2)
C.layers.enable(2)
pick.scale.setScalar(0.48 / 16)
sidePick.visible = false
const mat = (n) => lit(tex[n], 0xffffff, { alphaTest: 0.34 }),
  wood = mat('spruce_log'),
  leaves = lit(tex.spruce_leaves, 0x427376, { alphaTest: 0.45 }),
  snow = mat('powder')
function pine(parent, x, z) {
  for (let y = 0; y < 7; y++)
    box(wood, x, y + 0.5, z, 1, 1, 1, parent).castShadow = true
  for (let j = 0; j < 4; j++) {
    const w = 2.7 - j * 0.64
    box(leaves, x, 3.4 + j, z, w, 1, w, parent)
    box(snow, x, 3.95 + j, z, w, 0.12, w, parent)
  }
}
const originalGolem = scene.children.find(
  (o) => o.isGroup && o.position.z === -5.35,
)
const woods = new T.Group()
scene.add(woods)
for (const [x, z] of [
  [-6, -6],
  [2, -7],
  [-7, -13],
  [1, -15],
])
  pine(woods, x, z)
const nearTrees = new T.Group()
scene.add(nearTrees)
for (const z of [-1.86, 1.86]) pine(nearTrees, 0, z)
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
  return a
}
for (let x = -5; x <= 5; x++)
  for (let z = -4; z <= 2; z++) {
    const top = (4 - Math.max(0, Math.abs(x) - 3) * 0.78) | 0
    for (let y = 0; y < top; y++) {
      if (Math.abs(x) < 3 && z > -4 && z < 2 && y < 3) continue
      if (z === 2 && Math.abs(x) < 3 && y < 3) {
        if (!((x === 0 && y < 2) || (x === 1 && y === 1)))
          setProp(block(dirt, x, y + 0.5, z), 112.15)
        continue
      }
      if (z === 2 && ((x === 0 && y < 2) || (x === 1 && y === 1))) continue
      block(y < 2 && z < 2 ? stone : dirt, x, y + 0.5, z)
    }
    block(snow, x, top + 0.08, z, 1, 0.16, 1)
  }
for (let z = 1; z >= -3; z--)
  for (let x of [0, -1, 1, -2, 2])
    for (let y of [1, 0, 2])
      dig.push(block(z === 1 ? dirt : stone, x, y + 0.5, z))
for (let x = -5; x <= 5; x++)
  for (let z = -4; z <= 9; z++)
    block(z <= 1 && Math.abs(x) < 3 ? stone : snow, x, -0.49, z)
for (let x of [-4, 3.9]) pine(hill, x, 4.7)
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
  const color = i < 0 ? 'blue' : 'red',
    cloth = mat(color + '_wool')
  for (let j of [0, 1]) {
    const up = mat(color + '_bed_' + (j ? 'foot' : 'head') + '_up')
    setProp(
      block(
        [cloth, cloth, up, cloth, cloth, cloth],
        i,
        0.39,
        j - 2,
        1,
        0.36,
        1,
      ),
      i < 0 ? 111.1 : 111.6,
    )
    for (let a of [-1, 1])
      setProp(
        block(
          plank,
          i + 0.39 * a,
          0.115,
          j - 2 + (j ? 0.39 : -0.39),
          0.18,
          0.23,
          0.18,
        ),
        i < 0 ? 111.1 : 111.6,
      )
  }
}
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
const placement = box(dirt, 0, -0.53, 0.15, 0.29, 0.29, 0.29, H.arms[0])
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
    size: 0.066,
    opacity: 0.77,
    transparent: true,
    depthWrite: false,
  }),
)
storm.frustumCulled = false
scene.add(storm)
const prints = Array.from({ length: 46 }, () => {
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
const marks = [
  ...Array.from({ length: 16 }, (_, i) => 27.5 + i * 0.43),
  ...Array.from({ length: 15 }, (_, i) => 42.4 + i * 0.46),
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
  rim.intensity = inside ? 0.09 : 0.52
  night.value = nightfall
  whiteout.value = gust * 0.76
  dusk(59 + t)
  season(60 + t, stride + 0.6 * gust)
  generator(60 + t)
  sun.color.set(0xffbf86).lerp(new T.Color(0x9bbfff), nightfall)
  sun.intensity = inside ? 0 : 3.2 - 2.31 * nightfall
  sun.position.set(-10, 16, -30)
  hemi.intensity = inside ? 0.32 : 1.48 - 0.45 * nightfall
  hemi.color.set(0xc5d8ff).lerp(new T.Color(0x819fea), nightfall)
  scene.fog.color
    .set(0xedb3ae)
    .lerp(new T.Color(0x385880), nightfall)
    .lerp(new T.Color(0xb0c7e4), gust)
  scene.fog.near = 2.2 - 1.7 * gust
  scene.fog.far = inside
    ? 19
    : 55 - 25 * nightfall - 22 * gust - 5.8 * P(63.75, 66.15, 0.95)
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
  woods.visible = t >= 27 && !home && !forest
  nearTrees.visible = forest
  hill.visible = home
  C.layers.disable(1)
  if (t < 15 || (t >= 49 && t < 89)) C.layers.enable(1)
  if (fast && !(t > 76 && t < 81)) C.layers.disable(1)
  const h = H.root,
    head = H.head,
    arms = H.arms,
    legs = H.legs
  h.visible = true
  h.position.set(-1.12, 0, -1.54)
  h.rotation.set(0, 0.24, 0)
  head.rotation.set(0.08 + speech, 0.07, 0.045 * sin(t * 2))
  season.hat.rotation.x = gust * 0.11 + 0.026 * sin(t * 4)
  S.root.visible = forest
  S.root.position.set(x, bob + 0.04 * walk, z)
  S.root.rotation.y = PI
  S.head.rotation.set(0.1, 0.39, 0.03)
  for (let i = 0; i < 2; i++) {
    let sign = i ? 1 : -1
    arms[i].rotation.set(-0.11 + sign * 0.48 * stride, 0, sign * (0.1 + idle))
    legs[i].rotation.set(-sign * 0.58 * stride, 0, 0.034 * sign)
    S.arms[i].rotation.set(0.53 * sign * stride, 0, 0.1 * sign)
    S.legs[i].rotation.set(-0.61 * sign * stride, 0, 0.028 * sign)
  }
  lantern.visible = t >= 26.68 && t < 96.96
  tool.visible = t >= 97 && t < 109.42
  lamp.intensity = lantern.visible ? 3.4 + 0.18 * sin(t * 9) : 0
  if (lantern.visible) {
    arms[0].rotation.x = -0.95 + stride * 0.15
    arms[0].rotation.z = -0.25
    lantern.rotation.set(
      -arms[0].rotation.x + stride * 0.21,
      0.48,
      0.2 + 0.13 * sin(t * 4),
      'XYZ',
    )
  }
  placement.visible = false
  for (const actor of [S, H])
    for (const leg of actor.legs) {
      leg.scale.y = 1
      leg.position.y = 0.75
      leg.position.z = 0
      leg.position.x = leg === actor.legs[0] ? -0.125 : 0.125
    }
  // Each planted foot moves back in local space exactly as far as the hip advances.
  function steps(actor, distance, weight, stepLength = 0.52) {
    const cycle = distance / stepLength
    actor.legs.forEach((leg, i) => {
      const phase = (cycle + i) % 2,
        plant = phase < 1,
        u = phase % 1
      const travel =
        (plant ? 0.5 - u : u * u * (3 - 2 * u) - 0.5) * stepLength * weight
      const lift = plant ? 0 : 0.145 * weight * sin(u * PI) ** 2
      const y = 0.75 + actor.root.position.y - lift
      leg.rotation.set(-Math.atan2(travel, y), 0, 0)
      leg.scale.y = Math.hypot(travel, y) / 0.75
    })
  }
  if (forest) steps(S, 2 - z, walk)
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
      arms[i].rotation.x -= fold * (1.02 + 0.3 * i) + flinch * 1.6
      arms[i].rotation.z += (i ? -1 : 1) * fold * 1.04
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
      const side = t < 40 ? 1 : -1,
        u = t < 40 ? (t - 29) / 4.8 : (t - 43) / 3.55
      look(
        x + 7.7,
        1.06 + u * 0.61,
        z + side * (1.9 - u * 1.75),
        x - 0.5,
        1.11,
        z - 1.12,
      )
      fov = 61
      nearTrees.position
        .copy(cam)
        .add(aim.clone().sub(cam).multiplyScalar(0.44))
      nearTrees.position.y = 0
      nearTrees.position.z += 1.1 * (u - 0.5)
    } else {
      const search = P(46.68, 48.3, 0.56) + P(52.2, 53.22, 0.33)
      look(
        x + 0.039 * stride,
        1.61 + idle + bob,
        z,
        h.position.x + 0.93 * search,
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
      down = P(76.71, 79.14, 0.77),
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
      x + sin(turn),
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
      0.58 * R(96.66, 97.4) +
      digturn * (0.69 + 0.64 * cos(((t - 101.4) * PI) / 0.307))
    tool.rotation.y = -0.66 - 0.91 * digturn
    tool.rotation.z = -0.19 - 0.62 * digturn
    tool.scale.setScalar(0.057 * R(97, 97.21))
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
    const done = Math.max(0, Math.min(75, Math.floor((t - 101.4) / 0.108) + 1))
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
      fov = 83 + 11 * d
    } else {
      const lie = R(130.12, 132.05),
        tour = R(112.58, 115.62),
        pull = R(146.33, 150.54),
        sit = R(128.83, 130.11)
      h.position.set(
        ox - 0.33 - 0.67 * sit,
        0.055 * sin(sit * PI) + 0.79 * lie,
        oz - 0.67 + 0.49 * lie,
      )
      h.rotation.set((-lie * PI) / 2, 1.99 * (1 - lie), 0, 'YXZ')
      head.rotation.set(
        0.12 + 1.31 * lie + speech,
        0.24 + 0.87 * lie,
        0.046 * sin(t * 3),
      )
      arms[0].rotation.x =
        -0.28 - 1.15 * P(122.85, 124.19, 0.39) - 0.94 * P(128, 129, 0.3)
      placement.visible = t >= 122.46 && t < 123.85
      placement.material = dirt
      if (t < 130.12) steps(H, 0.67 * sit, P(128.83, 129.87, 0.24), 0.34)
      head.rotation.z +=
        0.103 * P(117, 119, 0.42) -
        0.16 * P(121, 122.6, 0.45) +
        0.14 * P(126.4, 128.2, 0.45)
      arms[1].rotation.x -= 0.71 * P(116.84, 119, 0.57)
      arms[1].rotation.z += 0.39 * P(116.84, 119, 0.57)
      const focusBlock = P(122.77, 128.92, 0.61)
      look(
        ox + 0.7 + 0.29 * tour,
        1.62 - 0.68 * lie + idle,
        oz + 1.22 - 2.73 * tour + pull * 8.36,
        ox - 0.33 * tour,
        1.04 + 0.53 * tour - 0.59 * lie - 0.88 * focusBlock,
        oz - 1.49 + 0.84 * tour - 0.83 * focusBlock - 0.92 * lie,
      )
      cam.y += 0.56 * pull
      fov = 96 - 17 * lie
      aim.x += 1.19 * pull
      aim.y += 0.42 * pull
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
  golem.visible = t >= 150.48
  const arrive = R(150.5, 153.1)
  golem.position.set(
    -2.07 - 2.48 * arrive,
    0.06 * Math.abs(sin(t * 9)) * (1 - arrive),
    -19.25 - 1.85 * arrive,
  )
  snowbody.rotation.y = PI + 0.77 * (1 - arrive) - 2.57 * R(155.69, 157.32)
  snowbody.children[3].rotation.set(
    0,
    1.26 * arrive,
    -0.34 - 0.32 * sin(t * 17) * P(153, 154, 0.22),
  )
  const hit =
    hits.reduce((sum, a) => sum + P(a - 0.115, a, 0.114), 0) +
    P(100.85, 109.61, 0.24) * (0.5 + 0.5 * cos(((t - 101.4) * 2 * PI) / 0.614))
  pick.position.set(
    0.282 - 0.21 * hit,
    -0.34 +
      0.085 * hit -
      0.55 * P(1.55, 6, 0.45) -
      0.47 * R(13, 14.9) * (1 - R(99, 100)) +
      idle,
    -0.58 - 0.07 * hit,
  )
  pick.rotation.set(-0.18, 0.13, 1.64 + 0.88 * hit, 'YXZ')
  hand.position.set(0.26, -0.58, -0.04)
  hand.rotation.set(1.95 + 0.34 * P(85, 87, 0.52), 0.32, 0)
  let impact =
    [...breaks, ...dig.map((o, i) => 101.4 + i * 0.108), 128.55]
      .filter((a) => a <= t)
      .at(-1) ?? -1
  let age = t - impact,
    origin =
      impact < 90
        ? V(0, 0.04, 0)
        : impact > 120
          ? V(-5, 0.8, -25.5)
          : dig[Math.round((impact - 101.4) / 0.108)].position
              .clone()
              .add(hill.position)
  particles.forEach((o, i) => {
    o.visible = age < 0.43
    o.material =
      impact < 90 ? rock.material : impact > 120 || impact < 103 ? dirt : stone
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
  const reveal = t >= 77.12 && t < 79.61
  H.root.traverse((o) => o.layers.set(reveal ? 3 : 0))
  reflectionEyes.forEach((o) => (o.visible = reveal))
  if (reveal) {
    lantern.visible = false
    head.rotation.x = 0.69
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
    o.material.opacity = 0.38 * (1 - ramp(u, 2, 8))
    o.position.set(
      -0.08 -
        2.31 * ramp(a, 27, 30) -
        1.23 * ramp(a, 43, 50) -
        (i % 2 ? 1.05 : 0) +
        0.139 * (i % 4 < 2 ? 1 : -1),
      0.014,
      path(a) - (i % 2 ? 2.33 : 0),
    )
  })
  const exhale = head.localToWorld(V(0, 0.088, 0.27))
  breath.forEach((o, i) => {
    const u = (t * 0.52 + i * 0.031) % 1
    o.visible = h.visible && !inside && u < 0.41
    o.position
      .copy(exhale)
      .add(
        V(0.19 * u * sin(i) + gust * u, 0.45 * u, 0.76 * u * cos(h.rotation.y)),
      )
    o.scale.setScalar(0.025 + 0.13 * u)
    o.material.opacity = 0.21 * (1 - u / 0.41)
  })
  // Keep the visible doorway clear, with storm particles outdoors only.
  const count = Math.floor(412 + 2250 * gust)
  storm.visible = !inside
  snowGeo.setDrawRange(0, count)
  for (let i = 0; i < count; i++) {
    const [a, b, c, v] = seeds[i],
      px =
        ((a + 120 + t * v * 0.45 + 1.9 * sin(t * 0.77 + i) + gust * 3 - cam.x) %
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
  for (const o of chunks)
    o.visible =
      !home &&
      o.boundingSphere.center.distanceTo(cam) <
        o.boundingSphere.radius + Math.min(scene.fog.far, fast ? 20 : 60)
  renderer.render(scene, C)
  ctx.drawImage(canvas, 0, 0)
  const w = output.width,
    y = output.height
  if (talk) {
    let tile = subtitle(talk),
      s = w / 148
    ctx.imageSmoothingEnabled = false
    ctx.drawImage(
      tile,
      Math.round(11 * s),
      Math.round(0.756 * y - tile.height * s),
      Math.round(tile.width * s),
      Math.round(tile.height * s),
    )
  }
  const veil = 0.84 * P(63.77, 65.05, 0.76) + 0.49 * P(81.37, 81.68, 0.18)
  ctx.fillStyle = `rgba(218,232,255,${veil})`
  ctx.fillRect(0, 0, w, y)
  ctx.fillStyle = `rgba(0,0,0,${R(157.42, 157.97)})`
  ctx.fillRect(0, 0, w, y)
}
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
