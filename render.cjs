// Offline rendering: Chromium draws one requested frame at a time and the encoder
// applies 60 Hz timestamps independently of wall clock time or GPU throughput.
const c = require('@sparticuz/chromium')
const { chromium } = require('playwright')
const fs = require('node:fs')
const { spawn } = require('node:child_process')
const { once } = require('node:events')
const assert = require('node:assert/strict')
const server = require('./server.cjs')()
const verify = require('./verify.cjs')
async function render() {
  const test = process.argv.includes('--test')
  const width = Number(process.env.WIDTH || (test ? 360 : 1080))
  assert.ok(
    width > 0 && width % 18 === 0,
    'WIDTH must be a positive multiple of 18',
  )
  const browser = await chromium.launch({
    args: c.args,
    executablePath: await c.executablePath(),
  })
  let enc
  try {
    server.listen(0, '127.0.0.1')
    await once(server, 'listening')
    const page = await browser.newPage()
    page.on('pageerror', console.error)
    await page.goto(`http://127.0.0.1:${server.address().port}/`)
    await page.waitForSelector('#loading', { state: 'hidden' })
    await page.evaluate((w) => window.size(w), width)
    if (test) {
      const sample = (i) => page.evaluate((i) => window.draw(i, true), i)
      const first = await sample(0)
      assert.deepEqual(
        await page.evaluate(() => [
          document.querySelector('canvas').width,
          document.querySelector('canvas').height,
        ]),
        [width, (width * 16) / 9],
      )
      assert.ok(first.length > 2000)
      for (const i of [810, 1170, 1680, 2000, 2450, 3060, 3140, 3220, 3599])
        assert.notEqual(await sample(i), first)
      assert.equal(
        await sample(0),
        first,
        'Scene must be independent of render order',
      )
      await page.evaluate(() => {
        const s = document.querySelector('#seek')
        s.value = 750
        s.oninput()
      })
      assert.equal(
        await page.locator('#caption').textContent(),
        'Having a little trouble?',
      )
      console.log('WebGL scene, seek, captions and repeat rendering passed')
      return
    }
    fs.rmSync('twilight.json', { force: true })
    enc = spawn(
      'ffmpeg',
      [
        '-loglevel',
        'error',
        '-y',
        '-f',
        'image2pipe',
        '-framerate',
        '60',
        '-vcodec',
        'mjpeg',
        '-i',
        '-',
        '-i',
        'mix.m4a',
        '-c:v',
        'libx264',
        '-threads',
        '2',
        '-preset',
        'veryfast',
        '-crf',
        '18',
        '-pix_fmt',
        'yuv420p',
        '-c:a',
        'copy',
        '-movflags',
        '+faststart',
        'twilight.mp4',
      ],
      { stdio: ['pipe', 'inherit', 'inherit'] },
    )
    const done = once(enc, 'exit')
    await once(enc, 'spawn')
    const start = Date.now()
    for (let i = 0; i < 3600; i++) {
      const buf = Buffer.from(
        await page.evaluate((i) => window.draw(i, true), i),
        'base64',
      )
      if (enc.exitCode !== null)
        throw Error('FFmpeg exited before render finished')
      if (!enc.stdin.write(buf)) await once(enc.stdin, 'drain')
      if (i % 120 === 0)
        console.log(
          `${i}/3600 frames, ${Math.round((Date.now() - start) / 1000)}s`,
        )
    }
    enc.stdin.end()
    assert.equal((await done)[0], 0)
    verify()
  } finally {
    enc?.kill()
    server.close()
    await browser.close()
  }
}
render().catch((e) => {
  console.error(e)
  process.exitCode = 1
})
