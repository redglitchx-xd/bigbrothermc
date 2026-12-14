import * as T from 'three'
// Split both skin layers exactly at row six. Use the original face UVs on each half.
function joint(pivot, offset) {
  const hinge = new T.Group()
  hinge.position.y = offset
  for (const mesh of [...pivot.children]) {
    if (!mesh.isMesh || !(mesh.geometry.parameters?.height >= 0.74)) continue
    const half = mesh.clone()
    mesh.geometry = mesh.geometry.clone()
    half.geometry = half.geometry.clone()
    for (const [part, lower] of [
      [mesh, false],
      [half, true],
    ]) {
      const g = part.geometry,
        uv = g.attributes.uv
      g.scale(1, (g.parameters.height - 0.375) / g.parameters.height, 1)
      for (const face of [0, 1, 4, 5])
        for (let i = 0; i < 2; i++) {
          const j = face * 4 + i
          uv.setY(j + (lower ? 0 : 2), (uv.getY(j) + uv.getY(j + 2)) / 2)
        }
      part.position.y = (lower ? 0 : offset) + (lower ? -0.1875 : 0.1875)
    }
    hinge.add(half)
  }
  pivot.add(hinge)
  return hinge
}
export function articulate(hero) {
  const elbows = hero.arms.map((a) => joint(a, -0.285)),
    knees = hero.legs.map((l) => joint(l, -0.375))
  return {
    elbows,
    knees,
    reset() {
      for (const j of [...elbows, ...knees]) j.rotation.set(0, 0, 0)
    },
  }
}
export function settle(hero, joints, t, R, P, ox, oz) {
  const sit = R(129.27, 130.35),
    recline = R(130.35, 132.14),
    turn = R(128.68, 129.43),
    angle = (-recline * Math.PI) / 2
  const root = hero.root
  // Sit on the edge, then recline around the hip rather than rotating at the ankles.
  root.rotation.set(angle, 1.99 * (1 - turn), 0, 'YXZ')
  root.position
    .set(
      ox - 0.33 - 0.67 * turn,
      0.75 - 0.058 * settleWeight(sit),
      oz - 0.34 - 0.41 * turn - 0.13 * recline,
    )
    .sub(new T.Vector3(0, 0.75, 0).applyQuaternion(root.quaternion))
  for (let i = 0; i < 2; i++) {
    const l = hero.legs[i]
    l.rotation.set(-1.43 * (sit - recline), 0, 0)
    l.scale.y = 1
    l.position.y = 0.75 + 0.09 * Math.sin(turn * Math.PI) * (i ? 1 : 0)
    joints.knees[i].rotation.x = 1.24 * (sit - recline)
    hero.arms[i].rotation.x = 0.43 * P(129.2, 130.7, 0.55) - 0.04 * recline
    hero.arms[i].rotation.z =
      (i ? 1 : -1) * (0.12 + 0.27 * P(129, 130.6, 0.61) - 0.1 * recline)
    joints.elbows[i].rotation.x = -0.21 * P(129.15, 130, 0.62)
  }
  const listen = R(132.12, 133.1) - R(145.92, 147.34)
  hero.head.rotation.set(
    0.13 + 0.38 * P(129, 130.43, 0.6) + recline * (0.28 + 0.12 * listen),
    0.21 * (1 - turn) + 1.21 * listen,
    1.05 * listen,
    'YXZ',
  )
}
function settleWeight(u) {
  return u + 0.18 * Math.sin(2 * Math.PI * u) * u
}
