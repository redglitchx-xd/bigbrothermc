"""Verify the Episode 02 sounds + captions cut (no voices, no music)."""
import json
import os
import subprocess
import wave
import numpy as np
from PIL import Image

try:
    import imageio_ffmpeg
    ff = imageio_ffmpeg.get_ffmpeg_exe()
except ImportError:
    ff = "ffmpeg"

HERE = os.path.dirname(os.path.abspath(__file__))
tl = json.load(open(os.path.join(HERE, "timeline.json")))
caps = json.load(open(os.path.join(HERE, "captions", "captions.json")))
sfx_log = json.load(open(os.path.join(HERE, "sfx_log.json")))

assert tl["fps"] == 60 and tl["duration_s"] == 114.0 and tl["frames"] == 6840
assert len(tl["dialogue"]) == len(caps) == 10
for d, c in zip(tl["dialogue"], caps):
    assert (d["id"], d["speaker"], d["start_s"], d["end_s"], d["text"]) == (
        c["id"], c["speaker"], c["start_s"], c["end_s"], c["text"])
    assert d["audio"] is None, "voices are not part of this cut"
    assert c["end_s"] > c["start_s"]
    path = c["png"]
    assert os.path.isfile(path), path
    with Image.open(path) as im:
        assert im.size == (c["width"], c["height"]) and im.mode == "RGBA"
for a, b in zip(caps, caps[1:]):
    assert a["end_s"] <= b["start_s"], "overlapping captions"

assert sfx_log["duration_s"] == 114.0 and sfx_log["music"] == "none"
assert "creator supplies voices" in sfx_log["dialogue"]
with wave.open(os.path.join(HERE, "sfx_episode02.wav")) as f:
    assert f.getnchannels() == 2 and f.getframerate() == 44100
    assert abs(f.getnframes() / 44100 - 114.0) < 0.01
    pcm = np.frombuffer(f.readframes(f.getnframes()), "<i2").astype(np.float32) / 32768
rms = float(np.sqrt(np.mean(pcm ** 2)))
assert rms > 0.005, "SFX must not be silent"
assert not [f for f in os.listdir(HERE) if f.lower().endswith((".wav", ".mp3", ".m4a"))
            and f not in ("sfx_episode02.wav", "mix_episode02.mp3", "mix_episode02.m4a")], \
    "no dialogue/voice audio files allowed in this cut"

for name in ("mix_episode02.m4a", "mix_episode02.mp3", "captions_sfx_reference.mp4"):
    p = os.path.join(HERE, name)
    assert os.path.isfile(p) and os.path.getsize(p) > 10000, p
    r = subprocess.run([ff, "-i", p], capture_output=True, text=True)
    assert "Duration: 00:01:54.00" in r.stderr, name
    assert "Audio:" in r.stderr, name

print(f"OK: 10 captions, {len(tl['sound_cues'])} sound cues, 114.0 s SFX (RMS {rms:.4f}), no voices")
