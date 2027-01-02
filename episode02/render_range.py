"""Render an inclusive frame range from the assembled .blend (used by CI shards).

Usage: blender --background --python render_range.py -- 1 1140
Env: W=270 H=480 SPP=2
"""
import os
import sys
import time
import bpy

HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
args = sys.argv[sys.argv.index("--") + 1:]
start, end = int(args[0]), int(args[1])
W, H, SPP = int(os.environ.get("W", "270")), int(os.environ.get("H", "480")), int(os.environ.get("SPP", "2"))
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, "BIGBROTHERMC_Episode_02.blend"))
sc = bpy.context.scene
sc.render.resolution_x, sc.render.resolution_y, sc.render.resolution_percentage = W, H, 100
sc.cycles.samples = SPP
sc.render.image_settings.file_format = "PNG"
out = os.path.join(HERE, "renders", "low")
os.makedirs(out, exist_ok=True)
t0 = time.time()
for f in range(start, end + 1):
    sc.frame_set(f)
    sc.render.filepath = os.path.join(out, f"f{f:05d}.png")
    bpy.ops.render.render(write_still=True)
    if (f - start + 1) % 100 == 0 or f == end:
        print(f"SHARD {start}-{end} frame {f} elapsed_s {round(time.time() - t0)}", flush=True)
print("SHARD_DONE", start, end, round(time.time() - t0), flush=True)
