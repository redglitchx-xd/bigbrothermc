"""Measure Cycles CPU frame time: RX=270 RY=480 SPP=2 python3 render_speed.py"""
import os
import time
import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, "BIGBROTHERMC_Episode_02.blend"))
sc = bpy.context.scene
sc.render.resolution_x = int(os.environ["RX"])
sc.render.resolution_y = int(os.environ["RY"])
sc.cycles.samples = int(os.environ["SPP"])
sc.render.image_settings.file_format = "PNG"
for f in [1800, 5000]:
    sc.frame_set(f)
    sc.render.filepath = f"/tmp/speed_{f}.png"
    t = time.time()
    bpy.ops.render.render(write_still=True)
    print("RES", sc.render.resolution_x, sc.render.resolution_y, "SPP", sc.cycles.samples,
          "frame", f, round(time.time() - t, 2), flush=True)
