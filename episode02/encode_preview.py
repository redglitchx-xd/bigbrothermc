"""Encode the 270x480 60 fps preview: frames + burned-in captions (Episode 1 placement) + SFX + final fade.
Usage: python encode_preview.py     (requires renders/low/f00001..f06840.png and sfx_episode02.wav)"""
import json, os, subprocess, imageio_ffmpeg
from PIL import Image
ff = imageio_ffmpeg.get_ffmpeg_exe()
ROOT = "/home/user/bigbrothermc/episode02"
caps = json.load(open(f"{ROOT}/captions/captions.json"))
W, H = 270, 480
x = round(0.0658 * W)
bottom = round(H * (1 - 0.255))
inputs = ["-framerate", "60", "-start_number", "1", "-i", f"{ROOT}/renders/low/f%05d.png", "-i", f"{ROOT}/sfx_episode02.wav"]
chain = []
prev = "[0:v]"
for i, c in enumerate(caps):
    im = Image.open(c["png"])
    y = bottom - im.height
    inputs += ["-loop", "1", "-framerate", "60", "-i", c["png"]]
    idx = i + 2
    chain.append(f"{prev}[{idx}:v]overlay={x}:{y}:enable='between(t,{c['start_s']},{c['end_s']})':format=auto[v{i}]")
    prev = f"[v{i}]"
FADE0 = 112.8
chain.append(f"{prev}fade=t=out:st={FADE0}:d=1.2,format=yuv420p[vout]")
chain.append(f"[1:a]afade=t=out:st={FADE0}:d=1.2,aformat=sample_rates=44100:channel_layouts=stereo[aout]")
out = f"{ROOT}/BIGBROTHERMC_Episode_02_270x480_PREVIEW_captions_sfx.mp4"
cmd = [ff, "-y", *inputs, "-filter_complex", ";".join(chain),
       "-map", "[vout]", "-map", "[aout]", "-t", "114",
       "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-r", "60",
       "-c:a", "aac", "-b:a", "192k", "-ar", "44100", "-ac", "2", "-movflags", "+faststart", out]
subprocess.run(cmd, check=True)
print("ENCODED", out, os.path.getsize(out))
