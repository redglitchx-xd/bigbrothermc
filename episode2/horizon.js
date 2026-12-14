import * as T from 'three'
// A continuous 512 block skyline. The full-resolution inner valley ends at ±128.
// Coarser ring cells have overlapping vertical skirts to keep the skyline watertight.
export function horizon({ scene, camera, height, grass, trees, tex }, chunks) {
  camera.far = 410
  const mountains = [],
    firs = [],
    tmp = new T.Object3D()
  function push(list, x, y, z, w, h) {
    tmp.position.set(x, y - h / 2, z)
    tmp.scale.set(w, h, w)
    tmp.updateMatrix()
    list.push(tmp.matrix.clone())
  }
  for (const [inner, outer, d] of [
    [128, 176, 4],
    [176, 256, 8],
  ]) {
    for (let x = -outer; x < outer; x += d)
      for (let z = -outer; z < outer; z += d) {
        const a = x + d / 2,
          b = z + d / 2,
          r = Math.max(Math.abs(a), Math.abs(b))
        if (r < inner) continue
        const ridge = Math.abs(
          Math.sin(a * 0.034 + b * 0.011) * Math.cos(b * 0.039 - a * 0.016),
        )
        const y = height(a, b) + Math.floor((r - 128) * (0.16 + 0.48 * ridge))
        push(mountains, a, y, b, d, y + 4)
        if (r < 170 && Math.sin(a * 89 + b * 17) > 0.22)
          push(firs, a, y + 6, b, 2.4, 6)
      }
  }
  function batch(list, color) {
    const m = new T.InstancedMesh(
      new T.BoxGeometry(),
      new T.MeshLambertMaterial({ color }),
      list.length,
    )
    list.forEach((a, i) => m.setMatrixAt(i, a))
    scene.add(m)
    return m
  }
  // Replace distant, alpha-tested spruce faces with two stepped silhouettes
  // rooted at the same seeded tree positions. Keep full-detail valley terrain.
  const crowns = [],
    stems = []
  for (const [x, y, z] of trees) {
    if (Math.hypot(x, z) < 56) continue
    push(stems, x, y + 4, z, 1, 4)
    push(crowns, x, y + 6, z, 4, 3)
    push(crowns, x, y + 8, z, 2, 2)
  }
  const mid = [batch(crowns, 0x244e52), batch(stems, 0x43312c)]
  const detailed = chunks.filter((o) => {
    const { x, z } = o.boundingSphere.center
    return (
      Math.hypot(x, z) < 56 ||
      ![tex.spruce_leaves, tex.spruce_log, tex.powder].includes(o.material.map)
    )
  })
  for (const o of chunks) o.visible = false
  const far = [batch(mountains, 0xa0bbdc), batch(firs, 0x234963)]
  // Vertex AO per tile, not a flat, per-face tint. Add tree roots as occluders.
  const trunks = new Set(trees.map(([x, , z]) => x + ',' + z))
  for (const o of chunks) {
    if (o.material !== grass) continue
    const data = new Float32Array(o.count * 4)
    o.geometry = o.geometry.clone()
    for (let i = 0; i < o.count; i++) {
      const [x, y, z] = o.instanceMatrix.array.subarray(
        16 * i + 12,
        16 * i + 15,
      )
      const oc = (dx, dz) =>
        Number(
          height(x + dx, z + dz) > y || trunks.has(x + dx + ',' + (z + dz)),
        )
      for (let k = 0; k < 4; k++) {
        const a = k % 2 ? 1 : -1,
          b = k < 2 ? -1 : 1
        data[i * 4 + k] =
          1 - 0.2 * (oc(a, 0) + oc(0, b)) - 0.13 * oc(a, b) - 0.35 * oc(0, 0)
      }
    }
    o.geometry.setAttribute('corner', new T.InstancedBufferAttribute(data, 4))
  }
  const prev = grass.onBeforeCompile
  grass.onBeforeCompile = (s, r) => {
    prev(s, r)
    s.vertexShader =
      'attribute vec4 corner;\n' +
      s.vertexShader.replace(
        '#include <color_vertex>',
        `#include <color_vertex>
 #ifdef USE_INSTANCING_COLOR
 vColor.rgb*=mix(mix(corner.z,corner.w,uv.x),mix(corner.x,corner.y,uv.x),uv.y);
 #endif`,
      )
  }
  grass.needsUpdate = true
  return (cam, range) => {
    for (const o of far) o.visible = range > 120
    for (const o of mid) o.visible = range > 36
    for (const o of detailed)
      o.visible =
        o.boundingSphere.center.distanceTo(cam) <
        o.boundingSphere.radius + range
  }
}
