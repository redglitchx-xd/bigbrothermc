"""Burn Episode 1-style captions and the SFX-only mix into rendered frames.

Usage:
    FRAMES=renders/low python3 encode_preview.py
    FRAMES=/path/to/frames W=540 H=960 OUT=episode-02.mp4 python3 encode_preview.py

Expects frames f00001.png ... f06840.png at 60 fps (114 s) in FRAMES, plus
sfx_episode02.wav and captions/captions.json. Captions use Episode 1's placement
(x = 6.58% of width, bottom = 74.5% of height) and scale with frame width.
No dialogue audio is added: voices are supplied by the creator.
"""
import json
import os
import subprocess
from PIL import Image

try:
    import imageio_ffmpeg
    ff = imageio_ffmpeg.get_ffmpeg_exe()
except ImportError:
    ff = "ffmpeg"

HERE = os.path.dirname(os.path.abspath(__file__))
CAPS = json.load(open(os.path.join(HERE, "captions", "captions.json")))
W = int(os.environ.get("W", "270"))
H = int(os.environ.get("H", "480"))
FRAMES = os.environ.get("FRAMES", os.path.join(HERE, "renders", "low"))
OUT = os.environ.get("OUT", os.path.join(HERE, f"BIGBROTHERMC_Episode_02_{W}x{H}_60fps_sounds_captions.mp4"))
SCALE = W / 270.0
x = round(0.0658 * W)
bottom = round(H * (1 - 0.255))
FADE0 = 112.8

inputs = ["-framerate", "60", "-start_number", "1", "-i", os.path.join(FRAMES, "f%05d.png"),
          "-i", os.path.join(HERE, "sfx_episode02.wav")]
chain = []
prev = "[0:v]"
for i, c in enumerate(CAPS):
    cap = Image.open(c["png"])
    cw, ch = round(cap.width * SCALE), round(cap.height * SCALE)
    if cw != cap.width or ch != cap.height:
        path = os.path.join(HERE, "captions", f"{c['id']}_{W}.png")
        cap.resize((cw, ch), Image.NEAREST).save(path)
    else:
        path = c["png"]
    y = bottom - ch
    idx = i + 2
    inputs += ["-loop", "1", "-framerate", "60", "-i", path]
    chain.append(f"{prev}[{idx}:v]overlay={x}:{y}:enable='between(t,{c['start_s']},{c['end_s']})':format=auto[v{i}]")
    prev = f"[v{i}]"
chain.append(f"{prev}fade=t=out:st={FADE0}:d=1.2,format=yuv420p[vout]")
chain.append(f"[1:a]afade=t=out:st={FADE0}:d=1.2,aformat=sample_rates=44100:channel_layouts=stereo[aout]")
cmd = [ff, "-y", *inputs, "-filter_complex", ";".join(chain),
       "-map", "[vout]", "-map", "[aout]", "-t", "114",
       "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-r", "60",
       "-c:a", "aac", "-b:a", "160k", "-ar", "44100", "-ac", "2", "-movflags", "+faststart", OUT]
subprocess.run(cmd, check=True)
print("ENCODED", OUT, os.path.getsize(OUT))
