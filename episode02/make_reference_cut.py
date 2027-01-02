"""Build a lightweight captions + SFX reference cut for Episode 02.

The final 3D frames are rendered separately with Blender (see README); this cut pairs
the exact Episode 1-style caption tiles and the SFX-only soundtrack with a quiet
winter-twilight slate so the timing, colours and sound design can be reviewed before
voices are added. No dialogue audio is present.
"""
import json
import os
import subprocess
import numpy as np
from PIL import Image, ImageDraw

try:
    import imageio_ffmpeg
    ff = imageio_ffmpeg.get_ffmpeg_exe()
except ImportError:
    ff = "ffmpeg"

HERE = os.path.dirname(os.path.abspath(__file__))
W, H, FPS = 270, 480, 30
CAPS = json.load(open(os.path.join(HERE, "captions", "captions.json")))
OUT = os.environ.get("OUT", os.path.join(HERE, "captions_sfx_reference.mp4"))
FADE0 = 112.8

# Winter twilight slate echoing Episode 1's warm horizon -> indigo sky palette.
y = np.linspace(0, 1, H)[:, None]
top = np.array([0.055, 0.075, 0.18])
mid = np.array([0.24, 0.16, 0.25])
low = np.array([0.09, 0.11, 0.20])
upper = top + (mid - top) * np.clip(y / 0.62, 0, 1)[:, :, None]
lower = mid + (low - mid) * np.clip((y - 0.62) / 0.38, 0, 1)[:, :, None]
grad = np.where((y < 0.62)[:, :, None], upper, lower)
bg = np.repeat(np.clip(grad, 0, 1) * 255, W, axis=1).astype(np.uint8)
rng = np.random.default_rng(2)
for _ in range(90):  # sparse snow specks
    sx, sy = int(rng.integers(0, W)), int(rng.integers(0, H))
    v = int(rng.integers(150, 235))
    bg[max(0, sy - 1):sy + 2, max(0, sx - 1):sx + 2] = (v, v, min(255, v + 12))
im = Image.fromarray(bg, "RGB")
d = ImageDraw.Draw(im)
d.text((18, 22), "BIGBROTHERMC  -  EPISODE 02", fill=(225, 220, 235))
d.text((18, 36), "I'M NOT SCARED OF THE DARK", fill=(154, 249, 255))
d.text((18, 56), "SOUNDS + CAPTIONS  |  VOICES BY CREATOR", fill=(170, 175, 195))
bg_path = os.path.join(HERE, "captions", "_slate.png")
im.save(bg_path)

x = round(0.0658 * W)
bottom = round(H * (1 - 0.255))
inputs = ["-loop", "1", "-framerate", str(FPS), "-i", bg_path,
          "-i", os.path.join(HERE, "sfx_episode02.wav")]
chain = ["[0:v]noise=alls=3:allf=t+u,format=rgba[slate]"]
prev = "[slate]"
for i, c in enumerate(CAPS):
    cap_h = c["height"]
    y_pos = bottom - cap_h
    idx = i + 2
    inputs += ["-loop", "1", "-framerate", str(FPS), "-i", c["png"]]
    chain.append(f"{prev}[{idx}:v]overlay={x}:{y_pos}:enable='between(t,{c['start_s']},{c['end_s']})':format=auto[v{i}]")
    prev = f"[v{i}]"
chain.append(f"{prev}fade=t=out:st={FADE0}:d=1.2,format=yuv420p[vout]")
chain.append(f"[1:a]afade=t=out:st={FADE0}:d=1.2,aformat=sample_rates=44100:channel_layouts=stereo[aout]")
cmd = [ff, "-y", *inputs, "-filter_complex", ";".join(chain),
       "-map", "[vout]", "-map", "[aout]", "-t", "114",
       "-c:v", "libx264", "-preset", "medium", "-crf", "23", "-pix_fmt", "yuv420p", "-r", str(FPS),
       "-c:a", "aac", "-b:a", "160k", "-ar", "44100", "-ac", "2", "-movflags", "+faststart", OUT]
subprocess.run(cmd, check=True)
os.remove(bg_path)
print("REFERENCE CUT", OUT, os.path.getsize(OUT))
