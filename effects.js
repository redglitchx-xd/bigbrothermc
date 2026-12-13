import * as T from 'three'
import { gait } from './walk.js'
// Footfall times are also used in sound.py. Pre-place each print on its
// own side of the path, so a seek doesn't depend on previous frames.
const contacts = [
  10.46,
  11,
  11.54,
  ...Array.from({ length: 16 }, (_, i) => 17.44 + (i * 7.12) / 15),
  29.65,
  30.5,
  31.35,
  34.8,
  35.39,
  51.67,
  52.16,
  55.06,
  55.57,
  56.12,
  56.66,
]
export function effects(scene, hero, tex, ramp) {
  const plane = new T.PlaneGeometry(0.18, 0.24)
  const prints = contacts.map((time, i) => {
    const { x, z, heading } = gait(time),
      side = i % 2 ? 0.12 : -0.12
    const print = new T.Mesh(
      plane,
      new T.MeshBasicMaterial({
        color: 0x464770,
        transparent: true,
        depthWrite: false,
      }),
    )
    print.position.set(
      x + side * Math.cos(heading),
      0.004,
      z - side * Math.sin(heading),
    )
    print.rotation.set(-Math.PI / 2, heading, 0, 'YXZ')
    scene.add(print)
    return { time, print }
  })
  function sprite(map, parent = scene) {
    const s = new T.Sprite(new T.SpriteMaterial({ map, depthWrite: false }))
    parent.add(s)
    return s
  }
  const breath = Array.from({ length: 4 }, () =>
    sprite(tex.big_smoke_2, hero.head),
  )
  const flakes = Array.from({ length: 7 }, () => sprite(tex.generic_5)),
    drops = Array.from({ length: 12 }, () => sprite(tex.splash_1))
  return (t) => {
    let foot = null,
      age = Infinity
    for (const { time, print } of prints) {
      const dt = t - time
      print.visible = dt >= 0 && dt < 5
      print.material.opacity = 0.21 * (1 - ramp(dt, 1.4, 5))
      if (dt >= 0) {
        foot = print
        age = dt
      }
    }
    flakes.forEach((s, i) => {
      s.visible = age < 0.37
      if (!s.visible) return
      s.position.copy(foot.position)
      s.position.x += 0.6 * age * Math.cos(i)
      s.position.y += age * (0.8 + i * 0.14) - 4 * age * age
      s.position.z += 0.52 * age * Math.sin(i)
      s.scale.setScalar(0.044)
      s.material.opacity = 0.71 * (1 - age / 0.37)
    })
    breath.forEach((s, i) => {
      const a = ((t + 2.1 - i * 0.088) % 3.35) / 0.83
      s.visible = a < 1
      s.position.set(0.076 * a, 0.07 + 0.16 * a, 0.286 + 0.316 * a)
      s.material.opacity = 0.115 * Math.sin(Math.PI * a)
      s.scale.setScalar(0.086 + 0.25 * a)
    })
    drops.forEach((s, i) => {
      const a = t - (t >= 28 ? 28.29 : 5.23) - i * 0.016
      s.visible = a >= 0 && a < 0.54
      s.position.set(
        -2 + 0.78 * a * Math.sin(i),
        -0.14 + a * (1.73 + i * 0.074) - 4.8 * a * a,
        0.64 * a * Math.cos(i),
      )
      s.scale.setScalar(0.058)
      s.material.color.setHex(0x95caff)
    })
  }
}
