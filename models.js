import * as T from 'three'

// 64x64 classic skin atlas. The character faces +Z: the wearer's right is
// world -X, not +X. UVs start at the top left of each six-face strip.
export function skinBox(u, v, w, h, d, inflate = 0) {
  const g = new T.BoxGeometry(...[w, h, d].map((n) => (n + 2 * inflate) / 16))
  const faces = [
    [d + w, d, d, h],
    [0, d, d, h],
    [d, 0, w, d],
    [d + w, d, w, -d],
    [d, d, w, h],
    [2 * d + w, d, w, h],
  ]
  faces.forEach(([x, y, sw, sh], i) => {
    for (let j = 0; j < 4; j++)
      g.attributes.uv.setXY(
        4 * i + j,
        (u + x + (j % 2) * sw) / 64,
        1 - (v + y + (j >> 1) * sh) / 64,
      )
  })
  return g
}
// Base origin -> outer origin: hat, jacket, R/L sleeves, R/L trousers.
const overlays = {
  '0,0': [32, 0],
  '16,16': [16, 32],
  '40,16': [40, 32],
  '32,48': [48, 48],
  '0,16': [0, 32],
  '16,48': [0, 48],
}
export function part(parent, skin, x, y, z, u, v, w, h, d) {
  const pivot = new T.Group()
  parent.add(pivot)
  pivot.position.set(x / 16, y / 16, z / 16)
  const head = u === 0 && v === 0
  for (const outer of [false, true]) {
    const [a, b] = outer ? overlays[[u, v]] : [u, v]
    const material = outer ? skin.clone() : skin
    if (outer) material.alphaTest = 0.5
    const body = new T.Mesh(
      skinBox(a, b, w, h, d, outer ? (head ? 0.5 : 0.25) : 0),
      material,
    )
    body.position.y = ((head ? 1 : -1) * h) / 32
    body.receiveShadow = true
    pivot.add(body)
  }
  return pivot
}

// Extrude the actual item sprite by one texel. Each cube reads one texel
// from the original pack on every face, including edges seen during a swing.
export function heldItem(texture, parent, gripX, gripY, size) {
  const ctx = document.createElement('canvas').getContext('2d')
  ctx.drawImage(texture.image, 0, 0)
  const data = ctx.getImageData(0, 0, 16, 16).data
  const geo = new T.BufferGeometry(),
    positions = [],
    normals = [],
    uv = []
  const cube = new T.BoxGeometry().toNonIndexed()
  const opaque = (x, y) =>
    x >= 0 && x < 16 && y >= 0 && y < 16 && data[(x + y * 16) * 4 + 3] > 0
  for (let y = 0; y < 16; y++)
    for (let x = 0; x < 16; x++)
      if (opaque(x, y)) {
        const { position: p, normal: n } = cube.attributes
        for (let i = 0; i < p.count; i++) {
          if (!n.getZ(i) && opaque(x + n.getX(i), y - n.getY(i))) continue
          positions.push(
            x - gripX + p.getX(i),
            gripY - y + p.getY(i),
            p.getZ(i),
          )
          normals.push(n.getX(i), n.getY(i), n.getZ(i))
          uv.push((x + 0.5) / 16, 1 - (y + 0.5) / 16)
        }
      }
  cube.dispose()
  for (const [name, array, count] of [
    ['position', positions, 3],
    ['normal', normals, 3],
    ['uv', uv, 2],
  ])
    geo.setAttribute(name, new T.Float32BufferAttribute(array, count))
  const item = new T.Mesh(geo, new T.MeshLambertMaterial({ map: texture }))
  item.scale.setScalar(size / 16)
  parent.add(item)
  return item
}
