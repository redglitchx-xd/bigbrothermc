"""Render selected test frames: SPP=4 python3 render_test.py -- 421,2131,8800"""
import os
import sys
import time
import bpy

HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, "BIGBROTHERMC_Episode_02.blend"))
sc = bpy.context.scene
spp = int(os.environ.get("SPP", "4"))
sc.render.resolution_x = int(os.environ.get("W", str(sc.render.resolution_x)))
sc.render.resolution_y = int(os.environ.get("H", str(sc.render.resolution_y)))
sc.cycles.samples = spp
outdir = os.environ.get("OUT", os.path.join(HERE, "renders", "test"))
os.makedirs(outdir, exist_ok=True)
frames = [int(x) for x in sys.argv[sys.argv.index("--") + 1].split(",")]
for f in frames:
    sc.frame_set(f)
    sc.render.filepath = os.path.join(outdir, f"f{f:05d}.png")
    t = time.time()
    bpy.ops.render.render(write_still=True)
    print("frame", f, "sec", round(time.time() - t, 1), flush=True)
