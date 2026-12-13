import {
  BufferSource,
  BufferTarget,
  CanvasSource,
  EncodedAudioPacketSource,
  EncodedPacketSink,
  Input,
  MP4,
  Mp4OutputFormat,
  Output,
  canEncodeVideo,
} from './node_modules/mediabunny/dist/bundles/mediabunny.min.mjs'
import { output } from './scene.js'

export async function exportVideo(progress) {
  // Prefer the verified local render when present. Never use it for preview playback.
  const file = await fetch('episode-01.mp4', { method: 'HEAD' })
  const ready = file.ok
    ? await fetch('episode-01.json', { cache: 'no-store' })
    : null
  if (
    ready?.ok &&
    file.headers.get('content-type')?.includes('video/mp4') &&
    Number(file.headers.get('content-length')) === (await ready.json()).bytes
  ) {
    download('episode-01.mp4')
    return
  }
  const options = {
    width: 1080,
    height: 1920,
    bitrate: 32000000,
    frameRate: 60,
  }
  if (!(await canEncodeVideo('avc', options))) throw Error('AVC unavailable')
  window.size(1080)
  const target = new BufferTarget(),
    mux = new Output({
      target,
      format: new Mp4OutputFormat({ fastStart: 'in-memory' }),
    })
  const video = new CanvasSource(output, {
      codec: 'avc',
      bitrate: options.bitrate,
    }),
    audio = new EncodedAudioPacketSource('aac')
  mux.addVideoTrack(video, { frameRate: 60 })
  mux.addAudioTrack(audio)
  const input = new Input({
    formats: [MP4],
    source: new BufferSource(await (await fetch('mix.m4a')).arrayBuffer()),
  })
  const track = await input.getPrimaryAudioTrack(),
    decoderConfig = await track.getDecoderConfig()
  await mux.start()
  async function soundtrack() {
    for await (const packet of new EncodedPacketSink(track).packets()) {
      if (packet.timestamp >= 0 && packet.timestamp < 60)
        await audio.add(packet, { decoderConfig })
    }
    audio.close()
  }
  async function picture() {
    for (let i = 0; i < 3600; i++) {
      window.draw(i, 'canvas')
      await video.add(i / 60, 1 / 60)
      if (i % 36 === 0) progress(i / 36)
    }
    video.close()
  }
  await Promise.all([picture(), soundtrack()])
  await mux.finalize()
  input.dispose()
  const url = URL.createObjectURL(
    new Blob([target.buffer], { type: 'video/mp4' }),
  )
  download(url)
  setTimeout(() => URL.revokeObjectURL(url), 60000)
}
function download(href) {
  const a = document.createElement('a')
  a.href = href
  a.download = 'BigBrotherMC-Episode-01.mp4'
  a.click()
}
