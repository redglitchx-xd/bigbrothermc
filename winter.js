import { skinBox } from './models.js'
import * as T from 'three'

// The OptiFine hat uses pixel UVs; Blockbench block models use a 16-unit grid.
const [hat, camp] = await Promise.all(
  ['santa', 'campfire'].map(async (name) =>
    (await fetch(`textures/${name}.json`)).json(),
  ),
)
export function mappedBox(size, material, faces, [w, h]) {
  const geo = new T.BoxGeometry(...size.map((x) => x / 16))
  ;['east', 'west', 'up', 'down', 'south', 'north'].forEach((name, i) => {
    const {
      uv: [u, v, x, y],
      rotation = 0,
    } = faces[name] || faces.north || Object.values(faces)[0]
    for (let j = 0; j < 4; j++) {
      let a = j % 2,
        b = j >> 1
      for (let r = 0; r < rotation; r += 90) [a, b] = [b, 1 - a]
      geo.attributes.uv.setXY(
        i * 4 + j,
        (u + (x - u) * a) / w,
        1 - (v + (y - v) * b) / h,
      )
    }
  })
  const mesh = new T.Mesh(geo, material)
  mesh.receiveShadow = true
  return mesh
}
function santa(head, tex) {
  const cap = new T.Group(),
    mat = new T.MeshLambertMaterial({ map: tex.santa })
  head.add(cap)
  cap.rotation.y = Math.PI
  const model = hat.models[0]
  cap.position.y = -model.translate[1] / 16
  for (const part of model.submodels) {
    const joint = new T.Group()
    cap.add(joint)
    const [x, y, z] = (part.rotate || [0, 0, 0]).map(T.MathUtils.degToRad)
    joint.rotation.set(x, -y, -z, 'ZYX')
    for (const box of part.boxes) {
      const faces = {}
      for (const key in box)
        if (key.startsWith('uv'))
          faces[key.slice(2).toLowerCase()] = { uv: box[key] }
      const [a, b, c, w, h, d] = box.coordinates,
        mesh = mappedBox([w, h, d], mat, faces, hat.textureSize)
      mesh.position.set(a + w / 2, -b - h / 2, c + d / 2).multiplyScalar(1 / 16)
      mesh.castShadow = true
      joint.add(mesh)
    }
  }
  return cap
}
function snowman(scene, tex, ramp) {
  const body = new T.Group(),
    head = new T.Group()
  scene.add(body)
  body.add(head)
  body.position.set(1.59, 0, -5.35)
  body.rotation.y = -0.37
  head.position.y = 22 / 16
  const skin = new T.MeshLambertMaterial({
    map: tex.snow_golem,
    alphaTest: 0.5,
  })
  function part(parent, u, v, w, h, d, y) {
    const mesh = new T.Mesh(skinBox(u, v, w, h, d), skin)
    parent.add(mesh)
    mesh.position.y = y
    mesh.castShadow = mesh.receiveShadow = true
    return mesh
  }
  part(head, 0, 0, 8, 8, 8, 0.25)
  part(body, 0, 16, 10, 10, 10, 17 / 16)
  part(body, 0, 36, 12, 12, 12, 6 / 16)
  const arms = [-1, 1].map((side) => {
    const pivot = new T.Group()
    body.add(pivot)
    pivot.position.set(0.275 * side, 1.15, 0)
    part(pivot, 32, 0, 12, 2, 2, 0).position.x = 0.31 * side
    return pivot
  })
  const cap = santa(body, tex)
  cap.scale.setScalar(1.12)
  return (t) => {
    const glance = ramp(t, 18, 23) - ramp(t, 31, 33),
      bend = ramp(t, 33, 35) - ramp(t, 38, 40),
      lift = ramp(t, 38.45, 41.98),
      seat = ramp(t, 41.98, 42.8),
      adjust = ramp(t, 44.7, 45.16) - ramp(t, 45.16, 45.79),
      peek = ramp(t, 58.82, 59.55)
    head.rotation.set(
      0.34 * bend - 0.11 * glance,
      0.27 * peek - 0.16 * glance,
      0.16 * glance - 0.11 * peek + 0.07 * adjust,
    )
    const wear = ramp(t, 42.8, 43.1)
    cap.visible = t >= 37.9
    cap.scale.setScalar(1.12 * ramp(t, 37.9, 38.41))
    const anchor = new T.Vector3(0, 0.37, 0)
      .applyQuaternion(head.quaternion)
      .add(head.position)
    cap.position
      .set(
        0.04,
        0.85 + 1.19 * lift - 0.295 * seat,
        0.64 - 0.64 * ramp(t, 41.6, 42.28),
      )
      .lerp(anchor, wear)
    cap.rotation.set(
      0,
      Math.PI + head.rotation.y * wear,
      0.23 - 0.15 * ramp(t, 45, 45.75) + 0.09 * adjust + head.rotation.z * wear,
    )
    arms.forEach((arm, i) => {
      const side = i ? 1 : -1,
        reach = ramp(t, 35.7, 38.5) - ramp(t, 42.85, 44.22) + (i ? adjust : 0)
      const target = cap.position.clone()
      target.x += 0.31 * side
      target.sub(arm.position).normalize()
      const dir = new T.Vector3(side, -0.57, 0.13)
        .normalize()
        .lerp(target, reach)
        .normalize()
      arm.quaternion.setFromUnitVectors(new T.Vector3(side, 0, 0), dir)
    })
  }
}
function campfire(scene, tex, glow) {
  const group = new T.Group()
  group.position.set(3, 0, -4)
  scene.add(group)
  const mats = {
    log: new T.MeshLambertMaterial({ map: tex.campfire_log }),
    lit_log: new T.MeshLambertMaterial({
      map: tex.campfire_log_lit,
      emissive: 0xff6622,
      emissiveMap: tex.campfire_log_lit,
    }),
    fire: new T.MeshBasicMaterial({
      map: tex.campfire_fire,
      alphaTest: 0.4,
      side: T.DoubleSide,
    }),
  }
  for (const e of camp.elements) {
    const size = e.to.map((n, i) => n - e.from[i]),
      key = Object.values(e.faces)[0].texture.slice(1)
    const m =
      key === 'fire'
        ? new T.Mesh(new T.PlaneGeometry(1.26, 1), mats.fire)
        : mappedBox(
            size,
            ['east', 'west', 'up', 'down', 'south', 'north'].map(
              (n) => mats[e.faces[n]?.texture.slice(1)] || mats.log,
            ),
            e.faces,
            [16, 16],
          )
    m.position.fromArray(
      e.from.map((n, i) => (n + size[i] / 2 - (i === 1 ? 0 : 8)) / 16),
    )
    group.add(m)
    if (e.rotation) m.rotation.y = size[0] ? Math.PI / 4 : -Math.PI / 4
  }
  const lamp = new T.PointLight(0xff862a, 3, 3.6)
  group.add(lamp)
  lamp.position.y = 0.66
  glow(0, 0.51, 0, 1.73, 0xff7521, 0.47, group)
  const wisps = Array.from({ length: 9 }, () => {
    const m = new T.Sprite(
      new T.SpriteMaterial({
        map: tex.big_smoke_2,
        depthWrite: false,
        color: 0xd5cad1,
      }),
    )
    group.add(m)
    return m
  })
  return (t) => {
    tex.campfire_fire.repeat.y = 1 / 8
    tex.campfire_fire.offset.y = 1 - (1 + (Math.floor(t * 10) % 8)) / 8
    tex.campfire_log_lit.repeat.y = 0.25
    tex.campfire_log_lit.offset.y = 1 - (1 + (Math.floor(t) % 4)) / 4
    lamp.intensity = 3.6 + 0.4 * Math.sin(t * 15) + 0.26 * Math.sin(t * 23)
    wisps.forEach((m, i) => {
      const a = (t * 0.31 + i / 9) % 1
      m.position.set(
        0.14 * Math.sin(i + t) + 0.7 * a * a,
        0.68 + 2.2 * a,
        0.09 * Math.cos(i),
      )
      m.scale.setScalar(0.19 + a * 0.62)
      m.material.opacity = 0.46 * Math.sin(a * Math.PI)
    })
  }
}
function snowfall(scene, map) {
  // Select a single cross-shaped flake from the environment atlas.
  map.repeat.set(5 / 64, 5 / 256)
  map.offset.set(22 / 64, 1 - 23 / 256)
  const geometry = new T.BufferGeometry(),
    positions = new T.BufferAttribute(new Float32Array(620 * 3), 3)
  geometry.setAttribute('position', positions)
  const snow = new T.Points(
    geometry,
    new T.PointsMaterial({
      map,
      size: 0.099,
      transparent: true,
      opacity: 0.82,
      depthWrite: false,
    }),
  )
  snow.frustumCulled = false
  scene.add(snow)
  const rng = T.MathUtils.seededRandom
  rng(93)
  const seeds = Array.from({ length: positions.count }, () => [
    rng() * 18 - 9,
    rng() * 7,
    rng() * 22 - 12,
    0.54 + rng() * 0.52,
  ])
  snow.material.onBeforeCompile = (s) => {
    s.vertexShader = s.vertexShader.replace(
      '#include <project_vertex>',
      `#include <project_vertex>
 if(-mvPosition.z<.85) gl_Position=vec4(2.,2.,2.,1.);`,
    )
  }
  return (t) => {
    seeds.forEach(([x, y, z, v], i) =>
      positions.setXYZ(
        i,
        x +
          (0.48 + 0.26 * Math.sin(t * 0.7)) * Math.sin(i + t * 0.76) +
          0.18 * Math.sin(z + t * 1.4),
        7 - ((y + t * v) % 7),
        z + 0.16 * Math.cos(t + i),
      ),
    )
    positions.needsUpdate = true
  }
}
export function winter(scene, hero, tex, ramp, glow) {
  const hat = santa(hero.head, tex),
    golem = snowman(scene, tex, ramp),
    fire = campfire(scene, tex, glow),
    snow = snowfall(scene, tex.snow)
  const shaft = mappedBox(
    [2, 10, 2],
    new T.MeshLambertMaterial({ map: tex.torch }),
    Object.fromEntries(
      ['east', 'west', 'up', 'down', 'south', 'north'].map((k) => [
        k,
        { uv: k === 'up' ? [7, 6, 9, 8] : [7, 6, 9, 16] },
      ]),
    ),
    [16, 16],
  )
  const torch = new T.Group()
  torch.add(shaft)
  scene.add(torch)
  shaft.position.y = 0.3125
  const light = new T.PointLight(0xff932f, 0, 3.3)
  light.position.y = 0.78
  torch.add(light)
  const halo = glow(0, 0.7, 0, 1.15, 0xff991e, 0.68, torch)
  const flame = new T.Sprite(
    new T.SpriteMaterial({ map: tex.flame, depthWrite: false }),
  )
  torch.add(flame)
  const smoke = new T.Sprite(
    new T.SpriteMaterial({
      map: tex.big_smoke_2,
      color: 0x544147,
      depthWrite: false,
    }),
  )
  torch.add(smoke)
  const wrist = new T.Vector3()
  const update = (t, stride) => {
    snow(t)
    hat.rotation.z = 0.028 * stride + 0.012 * Math.sin(3 * t)
    golem(t)
    fire(t)
    for (const joint of hat.children.slice(3)) {
      joint.position.set(
        0.07 + 0.015 * stride,
        0.062 + 0.023 * Math.sin(t * 7) * Math.abs(stride),
        -0.054,
      )
    }
    torch.visible = t >= 56.25
    const set = ramp(t, 57.14, 57.67)
    torch.scale.setScalar(ramp(t, 56.25, 56.42))
    hero.arms[0].localToWorld(wrist.set(0, -0.67, 0.08))
    torch.position.set(-2, 0, -1).lerp(wrist, 1 - set)
    light.intensity = (3.25 + 0.19 * Math.sin(21 * t)) * set
    halo.material.opacity = 0.42 + 0.24 * set
    flame.position.y = 0.69 + 0.02 * Math.sin(t * 23)
    flame.scale.setScalar(0.22 + 0.025 * Math.cos(t * 31))
    const age = (t * 1.7) % 1
    smoke.position.set(0.07 * age, 0.79 + 0.46 * age, 0)
    smoke.material.opacity = 0.5 * (1 - age)
    smoke.scale.setScalar(0.08 + 0.16 * age)
  }
  return Object.assign(update, { torch, hat })
}
export { snowman, campfire }
