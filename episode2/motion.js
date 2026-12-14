import * as T from 'three'

// Classic six rigid parts. No mesh splitting, elbow joints or scaling.
export function steps(actor, distance, weight, stepLength = 0.52) {
  const phase = distance / stepLength
  let lowest = 0
  for (let i = 0; i < 2; i++) {
    const leg = actor.legs[i],
      u = (phase + i) % 2
    // Heel sweeps back at ground speed. A cubic return matches speed at both ends.
    const stride =
      u < 1 ? 0.5 - u : -0.5 - (u - 1) + 2 * (u - 1) ** 2 * (5 - 2 * u)
    const angle = -Math.asin((stride * stepLength * weight) / 0.75)
    leg.rotation.set(angle, 0, 0)
    const corner = 0.75 * Math.cos(angle) + 0.125 * Math.abs(Math.sin(angle))
    lowest = Math.max(lowest, corner)
  }
  actor.root.position.y = lowest - 0.75
  actor.shadow.position.y = 0.011 - actor.root.position.y
}

export function settle(hero, R, P, ox, oz) {
  const sit = R(129.25, 130.34),
    lie = R(130.36, 132.17),
    turn = R(128.72, 129.41)
  const root = hero.root
  const x = ox - 0.33 - 0.67 * turn
  // Feet point toward the footboard. Rotate the body around the seated hip.
  root.rotation.set((-lie * Math.PI) / 2, 1.99 * (1 - turn), 0, 'YXZ')
  root.position
    .set(x, 0.765 - 0.062 * sit, oz - 0.34 - 0.38 * turn - 0.52 * lie)
    .sub(new T.Vector3(0, 0.75, 0).applyQuaternion(root.quaternion))
  const listen = R(132.12, 133.1) - R(145.92, 147.34)
  for (let i = 0; i < 2; i++) {
    hero.legs[i].rotation.set(-1.54 * (sit - lie), 0, 0)
    hero.arms[i].rotation.set(
      0.36 * P(129, 130.7, 0.51) - 0.03 * lie,
      0,
      (i ? 1 : -1) * (0.11 + 0.26 * P(129, 130.6, 0.61) - 0.1 * lie),
    )
  }
  hero.head.rotation.set(
    0.12 + 0.32 * P(129, 130.43, 0.6) + lie * (0.27 + 0.16 * listen),
    0.21 * (1 - turn) + 1.13 * listen,
    0.89 * listen,
    'YXZ',
  )
}
