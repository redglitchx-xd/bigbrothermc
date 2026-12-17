"""Diagnostic: render frame(s) from candidate cut-away cameras placed outside the shelter entrance.
Does not modify the saved .blend. Usage: python diag_cut.py -- FRAME"""
import bpy, os, sys
bpy.ops.wm.open_mainfile(filepath="/home/user/bigbrothermc/episode02/BIGBROTHERMC_Episode_02.blend")
sc = bpy.context.scene
frame = int(sys.argv[sys.argv.index("--") + 1])
out = "/home/user/bigbrothermc/episode02/renders/diag_cut"
os.makedirs(out, exist_ok=True)
CANDS = {
    "c1": ((0.5, -5.0, 2.4), (0.5, -9.3, 0.4)),
    "c2": ((0.5, -4.2, 3.4), (0.5, -9.0, 0.2)),
    "c3": ((0.5, -6.0, 3.0), (0.5, -9.5, 0.3)),
    "c4": ((0.5, -3.5, 2.2), (0.5, -9.3, 0.5)),
}
door = bpy.data.objects.get("door_lower"), bpy.data.objects.get("door_upper")
sc.frame_set(frame)
for name, (p, tgt) in CANDS.items():
    empty = bpy.data.objects.new("T_" + name, None)
    empty.location = tgt
    bpy.context.collection.objects.link(empty)
    cd = bpy.data.cameras.new("C_" + name)
    cd.lens = 13.3; cd.sensor_fit = "VERTICAL"; cd.sensor_height = 24.0; cd.clip_start = 0.02; cd.clip_end = 160
    cam = bpy.data.objects.new("C_" + name, cd)
    cam.location = p
    bpy.context.collection.objects.link(cam)
    con = cam.constraints.new("TRACK_TO"); con.target = empty
    con.track_axis = "TRACK_NEGATIVE_Z"; con.up_axis = "UP_Y"
    sc.camera = cam
    sc.render.filepath = os.path.join(out, f"{name}_f{frame:05d}.png")
    bpy.ops.render.render(write_still=True)
    print("DONE", name, flush=True)
