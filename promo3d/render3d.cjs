// Renders the 3D Herobrine promo shots (pfp / wideR / wideL / poster) at final sizes.
const c = require('@sparticuz/chromium')
const { chromium } = require('playwright')
const fs = require('node:fs')
const { once } = require('node:events')
const assert = require('node:assert/strict')
const server = require('../server.cjs')()

const SHOTS = [
  ['tilt', 1024, 1024],
  ['wideTR', 2560, 1440],
  ['wideTL', 2560, 1440],
  ['posterT', 1080, 1920],
]

async function main() {
  const exe = await c.executablePath()
  try {
    server.listen(0, '127.0.0.1')
    await once(server, 'listening')
    const port = server.address().port
    const only = process.env.SHOTS ? process.env.SHOTS.split(',') : null
    for (const [name, w, h] of SHOTS) {
      if (only && !only.includes(name)) continue
      const browser = await chromium.launch({ args: c.args, executablePath: exe })
      const page = await browser.newPage({ viewport: { width: w, height: h } })
      const errors = []
      page.on('pageerror', (e) => errors.push(e.message))
      page.on('console', (m) => { if (m.type() === 'error') errors.push(m.text()) })
      await page.goto(`http://127.0.0.1:${port}/promo3d/scene3d.html?shot=${name}`)
      await page.waitForFunction(() => window.__ready === true, null, { timeout: 30000 })
      await page.waitForTimeout(400)
      const out = `promo3d/raw/${name}.png`
      await page.screenshot({ path: out })
      console.log(name, w + 'x' + h, fs.statSync(out).size, errors.length ? 'ERRORS: ' + errors.join(' | ') : 'ok')
      assert.equal(errors.length, 0, name + ' page errors')
      await page.close()
      await browser.close()
    }
  } finally {
    server.close()
  }
}
main().catch((e) => { console.error(e); process.exit(1) })
