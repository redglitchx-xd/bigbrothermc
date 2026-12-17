import bpy, sys, time, os
bpy.ops.wm.open_mainfile(filepath="/home/user/bigbrothermc/episode02/BIGBROTHERMC_Episode_02.blend")
sc = bpy.context.scene
spp = int(os.environ.get("SPP", "4"))
sc.cycles.samples = spp
outdir = os.environ.get("OUT", "/home/user/bigbrothermc/episode02/renders/test")
os.makedirs(outdir, exist_ok=True)
frames = [int(x) for x in sys.argv[sys.argv.index("--")+1].split(",")]
for f in frames:
    sc.frame_set(f)
    sc.render.filepath = os.path.join(outdir, f"f{f:05d}.png")
    t = time.time()
    bpy.ops.render.render(write_still=True)
    print("frame", f, "sec", round(time.time()-t, 1), flush=True)
