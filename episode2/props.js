import * as T from 'three'
import { mappedBox } from '../winter.js'
// Use the supplied pack's block templates and face UVs, including hidden faces.
const dir = 'episode2/blocks/'
const load = async (n) => (await fetch(dir + n + '.json')).json()
const maps = new Map()
function texture(name) {
  if (!maps.has(name))
    maps.set(
      name,
      new T.TextureLoader().loadAsync(dir + name + '.png').then((m) => {
        m.colorSpace = T.SRGBColorSpace
        m.minFilter = m.magFilter = T.NearestFilter
        m.generateMipmaps = false
        return m
      }),
    )
  return maps.get(name)
}
export async function model(name) {
  const bed = name.includes('bed'),
    [source, base] = await Promise.all([
      bed ? load(name) : { textures: { lantern: 'lantern' } },
      load(bed ? 'template_bed_' + name.split('_').at(-1) : 'template_lantern'),
    ])
  const group = new T.Group(),
    mats = {},
    order = ['east', 'west', 'up', 'down', 'south', 'north']
  await Promise.all(
    Object.entries({ ...base.textures, ...source.textures })
      .filter(([k]) => k !== 'particle')
      .map(async ([key, path]) => {
        const map = await texture(path.split('/').at(-1))
        mats[key] = new T.MeshLambertMaterial({ map, alphaTest: 0.4 })
        if (!bed) {
          map.repeat.y = map.image.width / map.image.height
          Object.assign(mats[key], {
            emissiveMap: map,
            emissive: new T.Color(0xffb666),
            emissiveIntensity: 1.7,
          })
          group.userData.atlas = map
        }
      }),
  )
  for (const e of base.elements) {
    const size = e.to.map((v, i) => v - e.from[i]),
      materials = order.map(
        (face) =>
          mats[e.faces[face]?.texture.slice(1)] || Object.values(mats)[0],
      )
    const mesh = mappedBox(size, materials, e.faces, [16, 16])
    order.forEach((face, i) => {
      if (!e.faces[face]) mesh.geometry.groups[i].count = 0
    })
    mesh.position.fromArray(
      e.from.map(
        (v, i) => (v + size[i] / 2 - (i === 1 ? (bed ? 0 : 11) : 8)) / 16,
      ),
    )
    if (e.rotation) mesh.rotation.y = T.MathUtils.degToRad(e.rotation.angle)
    mesh.castShadow = bed
    group.add(mesh)
  }
  return group
}
