import * as T from 'three'
// Unit voxels preserve the original texel scale. Snow only rests on exposed boughs.
export function forest(group, wood, needles, powder, sites) {
  const batches = [[], [], []],
    tmp = new T.Object3D()
  function add(i, x, y, z, h = 1) {
    tmp.position.set(x, y + h / 2, z)
    tmp.scale.set(1, h, 1)
    tmp.updateMatrix()
    batches[i].push(tmp.matrix.clone())
  }
  for (const [x, z, height, base = 0] of sites) {
    const canopy = new Map()
    for (let y = 0; y < height - 2; y++) add(0, x, base + y, z)
    const radii = height >= 9 ? [0, 1, 1, 2, 1, 2, 2] : [0, 1, 1, 2, 1, 2]
    for (let row = 0; row < radii.length; row++) {
      const y = height - row,
        r = radii[row]
      if (y < 3) break
      for (let a = -r; a <= r; a++)
        for (let b = -r; b <= r; b++) {
          if (Math.abs(a) + Math.abs(b) > r + 1 || (!a && !b && y < height - 2))
            continue
          if (
            r === 2 &&
            Math.abs(a) + Math.abs(b) === 3 &&
            Math.sin(17 * x + 23 * z + 7 * a + 13 * b + 19 * y) > 0.24
          )
            continue
          add(1, x + a, base + y, z + b)
          const key = a + ',' + b
          if (!canopy.has(key)) add(2, x + a, base + y + 1, z + b, 0.125)
          canopy.set(key, y)
        }
    }
  }
  for (const [i, mat] of [wood, needles, powder].entries()) {
    const batch = new T.InstancedMesh(
      new T.BoxGeometry(),
      mat,
      batches[i].length,
    )
    batches[i].forEach((m, n) => batch.setMatrixAt(n, m))
    batch.castShadow = batch.receiveShadow = true
    batch.updateMatrix()
    batch.matrixAutoUpdate = false
    group.add(batch)
  }
}
