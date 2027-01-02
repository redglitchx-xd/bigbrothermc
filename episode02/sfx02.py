"""Episode 2 environmental sound design (no music, no voices, dialogue slots left empty).
Procedural synthesis in the spirit of the repo's sound.py: filtered noise, decays, short transients.
Run `python3 sfx02.py` from this directory. Outputs sfx_episode02.wav (44.1 kHz stereo),
mix_episode02.mp3 / mix_episode02.m4a (preview/export) and sfx_log.json describing each cue."""
import json, os, subprocess, wave, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
R = 44100
DUR = 114.0
N = int(round(DUR * R))
rng = np.random.default_rng(2026)
L = np.zeros(N); Rch = np.zeros(N)
log = []
def put(t, sig, pan=0.0, gain=1.0):
    i = int(round(t * R))
    if i >= N or i < 0:
        return
    s = sig[: N - i] * gain
    g = (1 - pan) / 2, (1 + pan) / 2
    L[i:i + len(s)] += s * g[0]
    Rch[i:i + len(s)] += s * g[1]
def lp(x, w):
    k = np.ones(w) / w
    return np.convolve(x, k, "same")
def env_arr(t0, t1, a=0.02, d=0.2):
    n = int((t1 - t0) * R)
    x = np.arange(n) / R
    return np.minimum(1, x / a) * np.minimum(1, (t1 - t0 - x) / d)
# ---- wind: slowly moving low noise, storm swell from 42 s, sheltered (quieter) after the door closes
t = np.arange(N) / R
w = lp(rng.normal(size=N), 60)
w = w / (np.max(np.abs(w)) + 1e-9)
gust = 0.10 + 0.05 * np.sin(t * 0.37) + 0.03 * np.sin(t * 1.1)
storm = np.clip((t - 42) / 11, 0, 1) * 0.7
indoor = np.clip((t - 99.2) / 2, 0, 1) * 0.92
wind_env = (gust + storm) * (1 - 0.8 * indoor)
L += w * wind_env * 0.9; Rch += np.roll(w, 3000) * wind_env * 0.9
log.append({"cue": "wind", "span_s": [0, 114], "note": "gusts, storm swell from 42 s, sheltered after 99.2 s"})
# ---- snowfall: sparse soft ticks, only outdoors
for tt in rng.uniform(0, 88, 2600):
    v = np.arange(int(0.012 * R)) / R
    s = np.exp(-v * 500) * rng.normal(size=len(v)) * 0.012
    put(tt, s, pan=rng.uniform(-0.6, 0.6))
log.append({"cue": "snowfall", "span_s": [0, 88], "note": "sparse soft ticks"})
# ---- footsteps in snow (outdoor) and on the wooden floor (indoor)
def footstep(t0, indoor=False):
    n = int(0.14 * R); v = np.arange(n) / R
    if indoor:
        s = np.exp(-v * 60) * lp(rng.normal(size=n), 6) * 0.35
    else:
        s = np.exp(-v * 35) * lp(rng.normal(size=n), 14) * 0.45
    put(t0, s, pan=rng.uniform(-0.2, 0.2))
for a, b, ind in [(0.5, 15.0, False), (16.0, 24.0, False), (42.0, 52.0, False), (75.0, 85.0, False), (85.5, 89, True), (89.5, 93.5, True)]:
    for tt in np.arange(a, b, 0.46):
        footstep(tt + rng.uniform(-0.02, 0.02), ind)
    log.append({"cue": "footsteps", "span_s": [a, b], "surface": "wooden floor" if ind else "snow"})
# ---- ice ambience: creaks and pings on the frozen lake, 17-42 s
for tt in np.sort(rng.uniform(17, 42, 16)):
    f = rng.uniform(900, 2200); v = np.arange(int(0.6 * R)) / R
    s = np.sin(2 * np.pi * f * v * (1 - 0.3 * v)) * np.exp(-v * 9) * 0.035
    put(tt, s, pan=rng.uniform(-0.8, 0.8))
log.append({"cue": "ice_ambience", "span_s": [17, 42], "note": "lake creaks and pings"})
# ---- campfire crackle, 16-40 s
for tt in np.sort(rng.uniform(16, 40, 90)):
    n = int(0.03 * R); v = np.arange(n) / R
    put(tt, np.exp(-v * 160) * rng.normal(size=n) * 0.11, pan=0.3)
log.append({"cue": "campfire", "span_s": [16, 40]})
# ---- pickaxe block removal, timed from the dig schedule (events in timeline.json)
tl = json.load(open(os.path.join(HERE, "timeline.json")))
hits = [c["t"] for c in tl["sound_cues"] if c["event"] == "pickaxe_contact_block_removed"]
for tt in hits:
    n = int(0.22 * R); v = np.arange(n) / R
    s = np.exp(-v * 22) * (0.5 * lp(rng.normal(size=n), 8) + np.sin(2 * np.pi * 380 * v)) * 0.3
    put(tt, s, pan=rng.uniform(-0.3, 0.3))
log.append({"cue": "pickaxe_dig", "times_s": hits})
# ---- door: wooden creak as it swings, latch thud at door_closed_s
creak = np.arange(int(1.2 * R)) / R
f = 180 + 120 * (creak / 1.2)
ph = 2 * np.pi * np.cumsum(f) / R
put(97.8, np.sin(ph) * np.exp(-creak * 1.5) * 0.12 * (0.5 + 0.5 * np.sin(creak * 27)))
put(99.2, np.exp(-np.arange(int(0.25 * R)) / R * 30) * lp(rng.normal(size=int(0.25 * R)), 4) * 0.4)
log.append({"cue": "door", "times_s": [97.8, 99.2]})
# ---- furnace & shelter ambience inside (crackle + low hum), 75-114 s
for tt in np.sort(rng.uniform(75, 113.5, 120)):
    n = int(0.02 * R); v = np.arange(n) / R
    put(tt, np.exp(-v * 200) * rng.normal(size=n) * 0.08, pan=-0.4)
hum = np.sin(2 * np.pi * 58 * t) * 0.012
inside = (t >= 75).astype(float) * np.clip((t - 75) / 2, 0, 1) * (1 - 0.6 * np.clip((t - 109) / 2, 0, 1))
L += hum * inside; Rch += hum * inside
log.append({"cue": "furnace_shelter_ambience", "span_s": [75, 114]})
# ---- storm: distant thunder rolls
for tt, amp in [(43.0, 0.5), (50.5, 0.35), (62.0, 0.6), (70.5, 0.45)]:
    n = int(3.5 * R); v = np.arange(n) / R
    s = lp(rng.normal(size=n), 900) * np.exp(-v * 1.1) * amp * np.minimum(1, v / 0.4)
    put(tt, s * 1.6, pan=-0.2)
log.append({"cue": "thunder", "times_s": [43.0, 50.5, 62.0, 70.5]})
# ---- doorway noise at the cliffhanger (unexplained; no comedic tag): a scrape, then one muffled knock
n = int(1.4 * R); v = np.arange(n) / R
scrape = lp(rng.normal(size=n), 30) * (0.5 + 0.5 * np.sin(v * 9)) * np.minimum(1, v / 0.2) * np.exp(-np.maximum(0, v - 1.0) * 6)
put(109.0, scrape * 0.22, pan=0.35)
put(110.6, np.exp(-np.arange(int(0.5 * R)) / R * 12) * np.sin(2 * np.pi * 70 * np.arange(int(0.5 * R)) / R) * 0.3, pan=0.35)
log.append({"cue": "doorway_noise", "times_s": [109.0, 110.6], "note": "unexplained scrape and a single knock, no tag"})
# ---- normalise and write
mix = np.stack([L, Rch], axis=1)
peak = np.max(np.abs(mix)) + 1e-9
mix = np.tanh(mix / peak * 1.4) * 0.6
pcm = (np.clip(mix, -1, 1) * 32767).astype("<i2")
wav = os.path.join(HERE, "sfx_episode02.wav")
with wave.open(wav, "wb") as f:
    f.setnchannels(2); f.setsampwidth(2); f.setframerate(R); f.writeframes(pcm.tobytes())
json.dump({"duration_s": DUR, "dialogue": "empty (creator supplies voices; this cut is sounds + captions only)",
           "music": "none", "cues": log}, open(os.path.join(HERE, "sfx_log.json"), "w"), indent=2)
# Compact distribution/export copies, matching Episode 1's mix.mp3 / mix.m4a convention.
ff = None
try:
    import imageio_ffmpeg
    ff = imageio_ffmpeg.get_ffmpeg_exe()
except ImportError:
    ff = "ffmpeg"
for ext, codec in [(".mp3", "libmp3lame"), (".m4a", "aac")]:
    out = os.path.join(HERE, "mix_episode02" + ext)
    subprocess.run([ff, "-loglevel", "error", "-y", "-i", wav,
                    "-c:a", codec, "-b:a", "160k", "-ar", "44100", "-ac", "2", out], check=True)
print("SFX written", N / R, "s")
