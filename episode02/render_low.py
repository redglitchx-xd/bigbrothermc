"""Render all 6,840 low-res preview frames from the assembled .blend (Blender/bpy)."""
import os
import time
import bpy

HERE = os.path.dirname(os.path.abspath(__file__))
bpy.ops.wm.open_mainfile(filepath=os.path.join(HERE, "BIGBROTHERMC_Episode_02.blend"))
sc = bpy.context.scene
sc.render.resolution_x = 270
sc.render.resolution_y = 480
sc.render.resolution_percentage = 100
sc.cycles.samples = 2
sc.render.image_settings.file_format = "PNG"
out = os.path.join(HERE, "renders", "low")
os.makedirs(out, exist_ok=True)
t0 = time.time()
for f in range(1, sc.frame_end + 1):
    p = os.path.join(out, f"f{f:05d}.png")
    if os.path.exists(p) and os.path.getsize(p) > 0:
        continue
    sc.frame_set(f)
    sc.render.filepath = p
    bpy.ops.render.render(write_still=True)
    if f % 60 == 0:
        print("FRAME", f, "of", sc.frame_end, "elapsed_s", round(time.time() - t0), flush=True)
print("RENDER_DONE", flush=True)
