import bpy
bpy.ops.wm.open_mainfile(filepath="/home/user/bigbrothermc/episode02/BIGBROTHERMC_Episode_02.blend")
sc = bpy.context.scene
for name in ["STEVE_TORCH_LIGHT", "SHELTER_TORCH_LIGHT", "FURNACE_LIGHT", "SHELTER_CEILING_LIGHT"]:
    o = bpy.data.objects.get(name)
    if o is None:
        print(name, "MISSING"); continue
    for f in [6241, 6541, 6781]:
        sc.frame_set(f)
        print(name, f, "energy", round(o.data.energy, 2), "hide_render", o.hide_render, "parent", o.parent.name if o.parent else None, "loc", tuple(round(v,2) for v in o.matrix_world.translation))
hands = [o for o in bpy.data.objects if o.name.startswith("steve_fp")]
for f in [6541]:
    sc.frame_set(f)
    for o in hands + [bpy.data.objects.get("steve_torch")]:
        if o: print(o.name, "hide_render", o.hide_render, "loc", tuple(round(v,2) for v in o.matrix_world.translation))
cam = bpy.data.objects["STEVE_POV_CAMERA"]
print("cam", tuple(round(v,2) for v in cam.matrix_world.translation))
