const c = require('@sparticuz/chromium'),
  fs = require('fs'),
  { once } = require('events'),
  { spawn } = require('child_process')
;(async () => {
  const b = await require('playwright').chromium.launch({
    args: c.args,
    executablePath: await c.executablePath(),
  })
  const server = require('../server.cjs')().listen(0)
  try {
    const p = await b.newPage()
    let errors = []
    p.on('pageerror', (e) => {
      console.error(e)
      errors.push(e.message)
      p.evaluate(() => (window.setupFailed = true)).catch(() => {})
    })
    p.on('console', (m) => {
      if (m.type() === 'error') {
        console.log(m.text())
        errors.push(m.text())
      }
    })
    const {
        WIDTH = 270,
        FPS = 15,
        START = 0,
        END = 158,
        OUT = 'episode-02-preview.mp4',
        CHECK,
      } = process.env,
      fast = WIDTH < 720
    await p.goto(
      'http://127.0.0.1:' +
        server.address().port +
        '/episode2.html?offline' +
        (fast ? '&draft' : ''),
    )
    await p.waitForFunction(
      () => window.setupFailed || window.render2 !== undefined,
      null,
      {
        timeout: 90000,
      },
    )
    if (errors.length) throw Error(errors[0])
    await p.evaluate((w) => size(+w), WIDTH)
    const frame = async (i) =>
      Buffer.from(await p.evaluate((i) => render2(i), i), 'base64')
    if (process.env.AUDIT) {
      const assert = require('node:assert/strict')
      let trees, initial
      for (const i of [
        0, 26, 1820, 1880, 2604, 2724, 2960, 3240, 3880, 4692, 4800, 5210, 5890,
        6230, 6600, 6880, 7790, 7920, 8330, 8910, 9220, 9479, 0,
      ]) {
        const img = await frame(i),
          pose = await p.evaluate(() => poseAudit())
        trees ??= pose.trees
        initial ??= img
        assert.deepEqual(pose.trees, trees)
        assert.equal(pose.steve, false)
        assert(pose.rigid)
        assert.equal(pose.pickYaw, Math.PI / 2)
        assert(pose.shadows)
        assert.deepEqual(pose.beds, [3, 3, 3, 3])
        assert(pose.lantern >= 6)
        assert(pose.grip < 0.00001 && pose.handGrip < 0.00001)
        assert(pose.camera.every(Number.isFinite))
        if (i === 4692) assert(pose.eye)
        if (i === 0)
          assert.ok(initial.equals(img), 'opening frame must survive seek')
        if (i > 1820 && i < 2740)
          assert(Math.min(...pose.feet.map((v) => Math.abs(v[1]))) < 0.03)
        console.log('verified frame', i)
      }
      if (errors.length) throw Error(errors[0])
      return
    }
    if (CHECK) {
      for (const t of CHECK.split(','))
        fs.writeFileSync('/tmp/e' + t + '.png', await frame(Math.round(t * 60)))
      if (errors.length) throw Error(errors[0])
      return
    }
    // All output frames are sampled at their exact film time. Only the 3D
    // backbuffer may be resized; text and the single encoder stay at WIDTH.
    const deadline = Number(process.env.RENDER_UNTIL || 0) * 1000
    const sizes = [1440, 1260, 1080, 900, 810, 720, 630, 540, 450, 360].filter(
      (w) => w <= WIDTH,
    )
    let level = 0,
      sampleStart = Date.now(),
      count = 0
    const log = []
    async function resize(i) {
      const w = sizes[level]
      await p.evaluate((w) => sceneWidth(w), w)
      log.push(`Frame ${i}: ${w} × ${(w * 16) / 9}`)
      console.log(log.at(-1))
    }
    if (deadline && sizes.length) await resize(START * FPS)
    const enc = spawn(
      'ffmpeg',
      [
        '-v',
        'error',
        '-y',
        '-f',
        'image2pipe',
        '-framerate',
        String(FPS),
        '-vcodec',
        'png',
        '-i',
        '-',
        ...(process.env.SILENT
          ? []
          : [
              '-ss',
              String(START),
              '-t',
              String(END - START),
              '-i',
              'episode2/mix.m4a',
            ]),
        '-c:v',
        'libx264',
        '-pix_fmt',
        'yuv420p',
        '-g',
        String(FPS),
        '-refs',
        '3',
        '-bf',
        '2',
        '-crf',
        fast ? '17' : '15',
        '-maxrate',
        '48M',
        '-bufsize',
        '48M',
        '-preset',
        'veryfast',
        '-c:a',
        'copy',
        '-movflags',
        '+faststart',
        OUT,
      ],
      { stdio: ['pipe', 'inherit', 'inherit'] },
    )
    const done = once(enc, 'close')
    for (let i = START * FPS; i < END * FPS; i++) {
      if (errors.length) throw Error(errors[0])
      if (!enc.stdin.write(await frame(Math.round((i * 60) / FPS))))
        await once(enc.stdin, 'drain')
      if (i % FPS === 0) console.log(`${i / FPS}s / ${END}s`)
      if (deadline && sizes.length && ++count >= (i < 120 ? 12 : 120)) {
        const now = Date.now(),
          remaining = END * FPS - i - 1
        const observed = (now - sampleStart) / count
        const budget = (deadline - now) / Math.max(remaining, 1)
        if (remaining > 120) {
          let next = level
          if (observed > budget * 1.06)
            next = Math.min(
              sizes.length - 1,
              level + (observed > budget * 1.65 ? 2 : 1),
            )
          else if (observed < budget * 0.66 && level > 0 && i >= 120)
            next = level - 1
          if (next !== level) {
            level = next
            await resize(i + 1)
          }
        }
        sampleStart = now
        count = 0
      }
    }
    if (log.length)
      fs.writeFileSync(
        'scene-resolution.txt',
        '3D render resolution changes (60 fps)\n' + log.join('\n') + '\n',
      )
    enc.stdin.end()
    if ((await done)[0]) throw Error('encode failed')
  } finally {
    server.close()
    await b.close()
  }
})().catch((e) => {
  console.error(e)
  process.exitCode = 1
})
