const { execFileSync } = require('node:child_process')
const assert = require('node:assert/strict')
const fs = require('node:fs')
const TOTAL = 9000 // 150 s at 60 fps
function verify(file = 'episode-02.mp4') {
  const probe = process.env.FFPROBE || require('ffprobe-static').path
  const { streams, format } = JSON.parse(
    execFileSync(probe, ['-v', 'error', '-show_streams', '-show_format', '-of', 'json', file]),
  )
  const v = streams.find((s) => s.codec_type === 'video'),
    a = streams.find((s) => s.codec_type === 'audio')
  assert.equal(v.codec_name, 'h264')
  assert.equal(a.codec_name, 'aac')
  assert.equal(v.avg_frame_rate, '60/1')
  assert.equal(v.r_frame_rate, '60/1')
  assert.equal(+v.nb_frames, TOTAL)
  assert.equal(+v.duration, 150)
  assert.equal(+format.duration, 150)
  assert.ok(Math.abs(+a.duration - 150) < 0.025)
  assert.equal(v.width * 16, v.height * 9)
  const rows = execFileSync(
    probe,
    [
      '-v', 'error',
      '-select_streams', 'v:0',
      '-show_entries', 'packet=pts_time',
      '-of', 'csv=p=0',
      file,
    ],
    { encoding: 'utf8' },
  )
    .trim()
    .split('\n')
    .map(Number)
    .sort((x, y) => x - y)
  assert.equal(rows.length, TOTAL)
  rows.forEach((t, i) =>
    assert.ok(Math.abs(t - i / 60) < 0.000002, `Bad timestamp at frame ${i}`),
  )
  const report = {
    width: v.width,
    height: v.height,
    fps: 60,
    frames: rows.length,
    duration: +format.duration,
    video: v.codec_name,
    audio: a.codec_name,
    bytes: fs.statSync(file).size,
  }
  console.log(report)
  fs.writeFileSync('episode-02.json', JSON.stringify(report))
}
module.exports = verify
if (require.main === module) verify(process.argv[2] || 'episode-02.mp4')
