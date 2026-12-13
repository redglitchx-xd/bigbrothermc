// The supplied resource pack stores ASCII as 8x8 bitmap cells. Build the
// spacing table from occupied pixels and cache each complete dialogue tile.
const atlas = new Image()
atlas.src = 'textures/ascii.png'
await atlas.decode()
function surface(w, h) {
  const c = document.createElement('canvas')
  c.width = w
  c.height = h
  return c.getContext('2d', { willReadFrequently: true })
}
const source = surface(128, 128)
source.drawImage(atlas, 0, 0)
const glyphs = Array.from({ length: 128 }, (_, n) => {
  const x = (n % 16) * 8,
    y = Math.floor(n / 16) * 8,
    p = source.getImageData(x, y, 8, 8).data
  let width = 0
  for (let i = 0; i < 64; i++)
    if (p[i * 4 + 3]) width = Math.max(width, (i % 8) + 1)
  return { x, y, width: width || 3 }
})
const glyph = (c) => glyphs[c.charCodeAt(0)]
const measure = (text) =>
  [...text].reduce((sum, c) => sum + glyph(c).width + 1, 0)
const cache = new Map()
export function subtitle(line) {
  if (cache.has(line)) return cache.get(line)
  // Balance the lines by pixel width, avoiding one-word orphans.
  const words = line[3].split(' ')
  function wrap(start) {
    if (start === words.length) return { cost: 0, rows: [] }
    let best = { cost: Infinity }
    for (let n = start + 1; n <= words.length; n++) {
      const text = words.slice(start, n).join(' '),
        size = measure(text)
      if (size > 120) break
      const rest = wrap(n),
        cost = (120 - size) ** 2 + rest.cost
      if (cost < best.cost) best = { cost, rows: [text, ...rest.rows] }
    }
    return best
  }
  const { rows } = wrap(0)
  const ctx = surface(126, rows.length * 11 + 2)
  rows.forEach((text, i) => {
    let left = Math.round((126 - measure(text)) / 2)
    for (const c of text) {
      const { x, y, width } = glyph(c)
      ctx.drawImage(atlas, x, y, 8, 8, left, 2 + i * 11, 8, 8)
      left += width + 1
    }
  })
  const mask = surface(126, ctx.canvas.height)
  for (let x = -1; x <= 1; x++)
    for (let y = -1; y <= 2; y++) mask.drawImage(ctx.canvas, x, y)
  mask.globalCompositeOperation = 'source-in'
  mask.fillStyle = '#150e12'
  mask.fillRect(0, 0, 126, mask.canvas.height)
  ctx.globalCompositeOperation = 'source-in'
  ctx.fillStyle = line[2] ? '#9af9ff' : '#ffffff'
  ctx.fillRect(0, 0, 126, ctx.canvas.height)
  mask.globalCompositeOperation = 'source-over'
  mask.drawImage(ctx.canvas, 0, 0)
  cache.set(line, mask.canvas)
  return mask.canvas
}
