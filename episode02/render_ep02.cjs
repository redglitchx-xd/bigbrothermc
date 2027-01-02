// Offline rendering for Episode 02, patterned on Episode 1's render.cjs:
// Chromium draws one requested frame at a time and the encoder applies
// 60 Hz timestamps independently of wall clock time or GPU throughput.
//
// Modes (env MODE):
//   test    WIDTH=360 default: deterministic seek/caption smoke test
//   stills  FRAMES=0,600,... WIDTH=540 OUT=dir: dump PNG frames for QA
//   full    WIDTH=1080: render all 9000 frames -> episode-02.mp4 (+audio)
//   shard   START..END WIDTH=1080: render one range -> episode-02-part.mp4
//           (video only; publish job concatenates parts and adds audio)
const c = require('@sparticuz/chromium')
const { chromium } = require('playwright')
const fs = require('node:fs')
const { spawn } = require('node:child_process')
const { once } = require('node:events')
const assert = require('node:assert/strict')
const server = require('../server.cjs')()
const verify = require('./verify_ep02.cjs')

const TOTAL = 9000 // 150 s at 60 fps (scene2.js timeline)
const PAGE = 'episode02.html'

async function main() {
  const mode = process.env.MODE || 'full'
  const width = Number(
    process.env.WIDTH || (mode === 'test' ? 360 : mode === 'stills' ? 540 : 1080),
  )
  assert.ok(width > 0 && width % 18 === 0, 'WIDTH must be a positive multiple of 18')
  const browser = await chromium.launch({
    args: c.args,
    executablePath: await c.executablePath(),
  })
  let enc
  try {
    server.listen(0, '127.0.0.1')
    await once(server, 'listening')
    const page = await browser.newPage()
    const errors = []
    page.on('pageerror', (e) => errors.push(e.message))
    page.on('console', (message) => {
      if (message.type() === 'error') errors.push(message.text())
    })
    await page.goto(`http://127.0.0.1:${server.address().port}/${PAGE}`)
    await page.waitForSelector('#loading', { state: 'hidden' })
    await page.evaluate((w) => window.size(w), width)
    const sample = (i) => page.evaluate((i) => window.draw(i, true), i)

    if (mode === 'test') {
      const hash = (s) => {
        let h = 0
        for (let i = 0; i < s.length; i += 997) h = (h * 31 + s.charCodeAt(i)) | 0
        return h + ':' + s.length
      }
      const eqFrame = async (a, b, label) => {
        const ha = hash(a),
          hb = hash(b)
        console.log(label, ha, hb, ha === hb ? 'OK' : 'MISMATCH')
        assert.equal(ha, hb, label)
      }
      const first = await sample(0)
      const lake = await sample(1900)
      const ending = await sample(8999)
      await page.evaluate(() => window.draw(1062))
      assert.equal(
        await page.locator('#caption').textContent(),
        'Still at the generator, little brother?',
      )
      await eqFrame(await sample(8999), ending, 'Ending must be seekable')
      assert.deepEqual(
        await page.evaluate(() => [
          document.querySelector('canvas').width,
          document.querySelector('canvas').height,
        ]),
        [width, (width * 16) / 9],
      )
      assert.ok(first.length > 2000)
      for (const i of [600, 1500, 2000, 2700, 3300, 4200, 4800, 5520, 6300, 7200, 8400, 8999])
        assert.notEqual(await sample(i), first)
      await eqFrame(await sample(0), first, 'Scene must be independent of render order')
      await page.evaluate(() => window.draw(6168))
      assert.equal(
        await page.locator('#caption').textContent(),
        'Happy New Year, little brother.',
      )
      await eqFrame(await sample(1900), lake, 'Lake changed after seeking')
      assert.deepEqual(errors, [])
      console.log('Episode 02 WebGL scene, seek, captions and repeat rendering passed')
      return
    }

    if (mode === 'stills') {
      const out = process.env.OUT || 'episode02/stills'
      fs.mkdirSync(out, { recursive: true })
      const frames = (process.env.FRAMES || '0,600,1300,2000,3200,4000,5000,5800,6600').split(',').map(Number)
      for (const i of frames) {
        const buf = Buffer.from(await sample(i), 'base64')
        fs.writeFileSync(`${out}/f${String(i).padStart(5, '0')}.png`, buf)
        console.log('still', i, buf.length)
      }
      if (errors.length) throw Error(errors.join('\n'))
      return
    }

    const isShard = mode === 'shard'
    const start = isShard ? Number(process.env.START || 1) : 0
    const end = isShard ? Number(process.env.END || TOTAL - 1) : TOTAL - 1
    const outFile = isShard
      ? process.env.OUT || 'episode-02-part.mp4'
      : process.env.OUT || 'episode-02.mp4'
    const audioFile = process.env.AUDIO || 'episode02/mix_episode02.m4a'
    fs.rmSync('episode-02.json', { force: true })
    const ffmpegArgs = [
      '-loglevel', 'error',
      '-y',
      '-f', 'image2pipe',
      '-framerate', '60',
      '-vcodec', 'png',
      '-i', '-',
    ]
    if (!isShard) ffmpegArgs.push('-i', audioFile)
    ffmpegArgs.push(
      '-c:v', 'libx264',
      '-threads', process.env.THREADS || '2',
      '-preset', 'medium',
      '-crf', '15',
      '-pix_fmt', 'yuv420p',
    )
    if (!isShard) ffmpegArgs.push('-c:a', 'copy')
    ffmpegArgs.push('-movflags', '+faststart', outFile)
    enc = spawn(process.env.FFMPEG || 'ffmpeg', ffmpegArgs, {
      stdio: ['pipe', 'inherit', 'inherit'],
    })
    const done = once(enc, 'exit')
    await once(enc, 'spawn')
    const t0 = Date.now()
    for (let i = start; i <= end; i++) {
      const buf = Buffer.from(await sample(i), 'base64')
      if (errors.length) throw Error(errors.join('\n'))
      if (enc.exitCode !== null) throw Error('FFmpeg exited before render finished')
      if (!enc.stdin.write(buf)) await once(enc.stdin, 'drain')
      if ((i - start) % 120 === 0)
        console.log(
          `${i - start}/${end - start + 1} frames (${i}), ${Math.round((Date.now() - t0) / 1000)}s`,
        )
    }
    enc.stdin.end()
    assert.equal((await done)[0], 0)
    if (!isShard) verify(outFile)
    console.log('wrote', outFile)
  } finally {
    enc?.kill()
    server.close()
    await browser.close()
  }
}
main().catch((e) => {
  console.error(e)
  process.exitCode = 1
})

// Full renders run in four parallel CI shards - see .github/workflows/episode02.yml
