import bpy, sys, time
bpy.ops.wm.open_mainfile(filepath="/home/user/bigbrothermc/episode02/BIGBROTHERMC_Episode_02.blend")
sc = bpy.context.scene
print("camera:", sc.camera.name if sc.camera else None, "engine:", sc.render.engine)
frames = [int(x) for x in sys.argv[sys.argv.index("--")+1].split(",")]
for f in frames:
    sc.frame_set(f)
    sc.render.filepath = f"/home/user/bigbrothermc/episode02/renders/test/f{f:05d}.png"
    t = time.time()
    bpy.ops.render.render(write_still=True)
    print("frame", f, "sec", round(time.time()-t, 1), flush=True)
