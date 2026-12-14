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
    await p.waitForFunction(() => window.render2 !== undefined, null, {
      timeout: 20000,
    })
    await p.evaluate((w) => size(+w), WIDTH)
    const frame = async (i) =>
      Buffer.from(await p.evaluate((i) => render2(i), i), 'base64')
    if (CHECK) {
      for (const t of CHECK.split(','))
        fs.writeFileSync('/tmp/e' + t + '.png', await frame(Math.round(t * 60)))
      if (errors.length) throw Error(errors[0])
      return
    }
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
        '-crf',
        fast ? '17' : '15',
        '-preset',
        fast ? 'veryfast' : 'medium',
        '-c:a',
        'aac',
        '-b:a',
        '256k',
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
    }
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
