import * as T from 'three'

// The OptiFine hat uses pixel UVs; Blockbench block models use a 16-unit grid.
const [hat, man] = await Promise.all(
  ['santa', 'snowman_full'].map(async (name) =>
    (await fetch(`textures/${name}.json`)).json(),
  ),
)
function mappedBox(size, material, faces, [w, h]) {
  const geo = new T.BoxGeometry(...size.map((x) => x / 16))
  ;['east', 'west', 'up', 'down', 'south', 'north'].forEach((name, i) => {
    const {
      uv: [u, v, x, y],
      rotation = 0,
    } = faces[name]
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
      joint.add(mesh)
    }
  }
  return cap
}
function snowman(scene, tex) {
  const body = new T.Group(),
    head = new T.Group()
  scene.add(body)
  body.add(head)
  body.position.set(1.95, 0, -5.6)
  body.rotation.y = 2.35
  head.position.y = 22 / 16
  for (const e of man.elements) {
    const size = e.to.map((n, i) => n - e.from[i]),
      key = e.faces.north.texture.slice(1)
    const map = tex[man.textures[key].split('/').pop()]
    const piece = mappedBox(
      size,
      new T.MeshLambertMaterial({ map, alphaTest: 0.5 }),
      e.faces,
      [16, 16],
    )
    const parent = key === '0' ? head : body
    const pivot = new T.Group()
    parent.add(pivot)
    const origin = e.rotation?.origin || [8, 0, 8]
    pivot.position
      .fromArray(origin)
      .sub(new T.Vector3(8, 0, 8))
      .multiplyScalar(1 / 16)
    if (parent === head) pivot.position.sub(head.position)
    if (e.rotation)
      pivot.rotation[e.rotation.axis] = T.MathUtils.degToRad(e.rotation.angle)
    piece.position.fromArray(
      e.from.map((n, i) => (n + size[i] / 2 - origin[i]) / 16),
    )
    pivot.add(piece)
  }
  return head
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
        x + 0.48 * Math.sin(i + t * 0.76) + 0.18 * Math.sin(z + t * 1.4),
        7 - ((y + t * v) % 7),
        z + 0.16 * Math.cos(t + i),
      ),
    )
    positions.needsUpdate = true
  }
}
export function winter(scene, hero, tex, ramp, glow) {
  const hat = santa(hero.head, tex),
    head = snowman(scene, tex),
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
  return (t, stride) => {
    snow(t)
    hat.rotation.z = 0.028 * stride + 0.012 * Math.sin(3 * t)
    const peek = ramp(t, 59.22, 59.74)
    head.rotation.y = -0.49 + 0.95 * peek
    head.rotation.z = -0.17 * peek
    torch.visible = t >= 58.38
    const set = ramp(t, 58.78, 59.15)
    torch.scale.setScalar(ramp(t, 58.38, 58.55))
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
}
