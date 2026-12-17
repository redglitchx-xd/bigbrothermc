import bpy, os
bpy.ops.wm.open_mainfile(filepath="/home/user/bigbrothermc/episode02/BIGBROTHERMC_Episode_02.blend")
sc = bpy.context.scene
sc.render.resolution_x = 270; sc.render.resolution_y = 480
sc.render.resolution_percentage = 100
sc.cycles.samples = 2
sc.render.image_settings.file_format = "PNG"
out = "/home/user/bigbrothermc/episode02/renders/low"
os.makedirs(out, exist_ok=True)
import time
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
