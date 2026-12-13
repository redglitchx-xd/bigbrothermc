const { execFileSync } = require('node:child_process'),
  assert = require('node:assert/strict'),
  fs = require('node:fs')
const file = 'episode-01.mp4'
function verify() {
  const probe = process.env.FFPROBE || require('ffprobe-static').path
  const { streams, format } = JSON.parse(
    execFileSync(probe, [
      '-v',
      'error',
      '-show_streams',
      '-show_format',
      '-of',
      'json',
      file,
    ]),
  )
  const v = streams.find((s) => s.codec_type === 'video'),
    a = streams.find((s) => s.codec_type === 'audio')
  assert.equal(v.codec_name, 'h264')
  assert.equal(a.codec_name, 'aac')
  assert.equal(v.avg_frame_rate, '60/1')
  assert.equal(v.r_frame_rate, '60/1')
  assert.equal(+v.nb_frames, 3600)
  assert.equal(+v.duration, 60)
  assert.equal(+format.duration, 60)
  assert.ok(Math.abs(+a.duration - 60) < 0.025)
  assert.equal(v.width * 16, v.height * 9)
  // Check every displayed timestamp, not just the header's nominal frame rate.
  const rows = execFileSync(
    probe,
    [
      '-v',
      'error',
      '-select_streams',
      'v:0',
      '-show_entries',
      'packet=pts_time',
      '-of',
      'csv=p=0',
      file,
    ],
    { encoding: 'utf8' },
  )
    .trim()
    .split('\n')
    .map(Number)
    .sort((x, y) => x - y)
  assert.equal(rows.length, 3600)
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
  fs.writeFileSync('episode-01.json', JSON.stringify(report))
}
module.exports = verify
if (require.main === module) verify()
