const el = (id) => document.getElementById(id),
  audio = document.querySelector('audio'),
  play = el('play'),
  seek = el('seek'),
  player = el('player'),
  status = el('status')
const playIcon = play.innerHTML
let opening = true,
  busy = false,
  playing = false,
  animation,
  frame = 0
const { cover } = await import('./scene.js').catch((e) => {
  el('loading').textContent = 'Scene unavailable. Check WebGL 2 and reload.'
  throw e
})
el('loading').hidden = true
cover()
function show(n) {
  opening = false
  frame = n
  seek.value = n
  seek.style.setProperty('--p', n / 36 + '%')
  el('time').textContent =
    n === 3600 ? '1:00' : '0:' + String(Math.floor(n / 60)).padStart(2, '0')
  window.draw(Math.min(n, 3599))
}
function tick() {
  if (!playing) return
  const n = Math.min(3600, Math.floor(audio.currentTime * 60))
  if (n !== frame) show(n)
  animation = requestAnimationFrame(tick)
}
function pause() {
  playing = false
  audio.pause()
  cancelAnimationFrame(animation)
  play.innerHTML = playIcon
}
async function start(restart = false) {
  if (busy) return
  pause()
  if (restart || frame === 3600 || opening) {
    audio.currentTime = 0
    show(0)
  }
  playing = true
  play.innerHTML =
    '<svg viewBox="0 0 20 20"><path d="M3 2h5v16H3zM12 2h5v16h-5z"/></svg>Pause'
  try {
    await audio.play()
    if (playing) tick()
  } catch (e) {
    if (e.name !== 'AbortError') {
      pause()
      status.textContent = 'Cannot play soundtrack. Reload to retry.'
    }
  }
}
play.onclick = document.querySelector('section').onclick = () =>
  playing ? pause() : start()
el('restart').onclick = () => start(true)
audio.onended = () => {
  pause()
  show(3600)
}
seek.oninput = () => {
  audio.currentTime = +seek.value / 60
  show(+seek.value)
}
el('sound').onclick = function () {
  audio.muted = !audio.muted
  this.title = audio.muted ? 'Unmute' : 'Mute'
  this.setAttribute('aria-label', this.title)
  this.style.opacity = audio.muted ? 0.42 : 1
}
el('cc').onclick = function () {
  const c = el('caption')
  c.hidden = !c.hidden
  this.setAttribute('aria-pressed', String(!c.hidden))
}
el('full').onclick = async () => {
  if (document.fullscreenElement) return document.exitFullscreen()
  if (player.classList.contains('expanded'))
    return player.classList.remove('expanded')
  try {
    await player.requestFullscreen()
  } catch {
    player.classList.add('expanded')
  }
}
document.onkeydown = (e) => {
  if (e.code === 'Escape') player.classList.remove('expanded')
  if (e.code === 'Space' && e.target.tagName !== 'BUTTON') {
    e.preventDefault()
    play.click()
  }
}
el('export').onclick = async function () {
  if (busy) return
  pause()
  busy = true
  status.textContent = 'Preparing MP4…'
  const controls = document.querySelectorAll('button,input')
  controls.forEach((b) => (b.disabled = true))
  try {
    const { exportVideo } = await import('./export.js')
    await exportVideo((percent) => {
      status.textContent = `Rendering 1080p · ${percent}% — keep this tab open`
    })
    status.textContent = 'MP4 ready · Download started'
  } catch (e) {
    console.error(e)
    status.textContent =
      'Export needs WebCodecs H.264. Use Chrome over HTTPS or run npm run render.'
  } finally {
    window.size(1280)
    if (opening) {
      el('caption').textContent = ''
      cover()
    } else show(frame)
    busy = false
    controls.forEach((b) => (b.disabled = false))
  }
}
