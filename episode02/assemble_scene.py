"""Assemble BIGBROTHERMC Episode 02: characters, Steve's first-person camera, lights,
snow, corruption reflection cue, keyframed animation, render settings, and the .blend.

Usage:  python assemble_scene.py
Writes: BIGBROTHERMC_Episode_02.blend, timeline.json
"""
import bpy, math, json, os, random, sys
from mathutils import Vector
# Blender --python mode does not put the script's directory on sys.path; add it so
# `import build_scene` works when assembling from the command line / CI.
_HERE = os.path.dirname(os.path.abspath(__file__)) if "__file__" in globals() else os.getcwd()
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)
import build_scene as bs
from build_scene import (F, FPS, END_F, END_T, DIG, DIRS, SHOTS, DIALOGUE, TIMELINE_OUT, BLEND_OUT,
                         seg_pos, smooth, key, linearize, empty, mesh_object, box_quads, coll, put,
                         mat, cube_obj, UV_FULL, swing_angle, pickaxe_object, torch_object,
                         build_character, build_steve_first_person)

RNG = random.Random(7)
SNOW_CUBE = None

# ---------------------------------------------------------------- paths
STEVE_SEGS = [
    (0, 15.5, (-34.0, 0.0), (-2.2, 0.0)),
    (16, 24, (-2.2, 0.0), (3.2, 1.4)),
    (42, 53, (3.2, 1.4), (0.5, -4.2)),
    (75, 85, (0.5, -4.2), (0.5, -7.3)),
    (85.0, 96.0, (0.5, -7.3), (0.5, -7.3)),  # holds at the threshold for the interior cut-away
    (96.0, 98.0, (0.5, -7.3), (0.5, -8.4)),  # steps in after the cut-away, before the door closes

    (100.0, 108.0, (0.5, -8.4), (0.5, -8.9)),  # steps back between furnace and table for the doorway
    (108.0, 110.0, (0.5, -8.9), (0.5, -9.5)),  # pulls back so the furnace, table and door share the frame
]
HERO_WALK_SEGS = [
    (0, 15.5, (-30.0, 0.0), (1.0, -0.4)),
    (29, 35, (1.0, -0.4), (1.6, 0.6)),
    (42, 52, (1.6, 0.6), (0.5, -6.5)),
    (87.5, 89.0, (0.5, -10.6), (0.5, -10.6)),  # hold at the aisle end (no jump)
]


def dig_hero_segs():
    segs = []
    prev_y = -6.5
    last_row = None
    for cell, tc, sy in DIG:
        j = cell[1]
        if j != last_row:
            t0 = tc - 0.9
            t1 = tc - 0.4
            segs.append((t0, t1, (0.5, prev_y), (0.5, sy)))
            prev_y = sy
            last_row = j
    return segs


HERO_DIG_SEGS = dig_hero_segs()


HERO_AISLE_END = (0.5, -10.6)


def hero_xy(t):
    # Dig from the entrance into the cavity (52-74.6 s), then step back to the aisle end
    # (74.6-76 s) so the furnace, crafting table and beds are clear for Steve's shelter shots.
    if t < 52.0:
        return seg_pos(t, HERO_WALK_SEGS)
    if t < 74.6:
        return seg_pos(t, HERO_DIG_SEGS)
    if t < 76.0:
        return seg_pos(t, [(74.6, 76.0, (0.5, -9.5), HERO_AISLE_END)])
    if t < 87.5:
        return HERO_AISLE_END
    return seg_pos(t, HERO_WALK_SEGS)


def steve_xy(t):
    return seg_pos(t, STEVE_SEGS)


# ---------------------------------------------------------------- scene pieces
def build_pov_camera():
    rig = empty("STEVE_POV_RIG", "CAMERAS", location=(-34, 0, 1.75))
    look = empty("STEVE_POV_LOOK", "CAMERAS", location=(0, 0, 1.3))
    cam_data = bpy.data.cameras.new("STEVE_POV_CAMERA_DATA")
    cam_data.sensor_fit = "VERTICAL"
    cam_data.sensor_height = 24.0
    cam_data.lens = 13.3  # ~84 degree vertical FOV, matching Episode 1 (PerspectiveCamera 84)
    cam_data.clip_start = 0.02
    cam_data.clip_end = 160
    cam = bpy.data.objects.new("STEVE_POV_CAMERA", cam_data)
    cam.parent = rig
    put(cam, "CAMERAS")
    con = cam.constraints.new("TRACK_TO")
    con.target = look
    con.track_axis = "TRACK_NEGATIVE_Z"
    con.up_axis = "UP_Y"
    bpy.context.scene.camera = cam
    return rig, look, cam


LOOK_ANCHORS = [
    # (t_start, target(t) -> (x,y,z) ) ; target callables use hero/fixed points
]


def steve_eye_height(t):
    if t < 93:
        return 1.75
    return 1.75 - 0.6 * smooth((t - 93) / 1.5)


def look_target(t, hero):
    hx, hy = hero_xy(t)
    lake = (5.6, 4.4, -0.35)
    fire = (1.5, -2.0, 0.7)
    anchors = [
        (0.0, (hx, hy, 1.3)),
        (17.0, fire),
        (22.0, (6.2, 4.5, 0.2)),
        (28.0, lake),
        (36.0, (hx, hy, 1.3)),
        (39.5, lake),
        (44.0, (hx, hy, 1.4)),
        (52.0, (0.5, -8.2, 1.2)),
        (56.0, (0.5, -8.3, 1.1)),
        (76.0, (0.5, -10.0, 1.0)),
        (84.0, (0.5, -10.0, 1.0)),
        # Interior cut-away 85-96 s: wide lens from the threshold frames the whole room
        # (furnace, both beds, crafting table, Herobrine at the aisle end).
        (85.6, (0.5, -9.2, 0.6)),
        (95.4, (0.5, -9.2, 0.6)),
        (97.0, (0.5, -10.6, 1.0)),
        (100.0, (0.5, -10.6, 1.0)),
        (109.0, (0.5, -7.92, 1.3)),
        (113.0, (0.5, -7.92, 1.3)),
    ]
    return _anchor(t, anchors)


def _anchor(t, anchors):
    if t <= anchors[0][0]:
        return anchors[0][1]
    for (t0, p0), (t1, p1) in zip(anchors, anchors[1:]):
        if t0 <= t < t1:
            s = smooth((t - t0) / (t1 - t0))
            return tuple(a + (b - a) * s for a, b in zip(p0, p1))
    return anchors[-1][1]


def cutaway_amount(t):
    """0 -> 1 -> 0 envelope of the interior cut-away (ramps 84.8-85.8 s and 95.2-96.4 s)."""
    up = smooth((t - 84.8) / 1.0)
    down = 1.0 - smooth((t - 95.2) / 1.2)
    return max(0.0, min(1.0, min(up, down)))


def animate_pov(rig, look, cam, steve_hands):
    prev = None
    phase = 0.0
    frames = list(range(1, END_F + 1, 2))
    if frames[-1] != END_F:
        frames.append(END_F)
    for f in frames:
        t = (f - 1) / FPS
        x, y = steve_xy(t)
        if prev is not None:
            phase += math.hypot(x - prev[0], y - prev[1]) / 1.25
        moving = prev is not None and math.hypot(x - prev[0], y - prev[1]) > 1e-4
        prev = (x, y)
        bob = 0.035 * abs(math.sin(2 * math.pi * phase)) if moving else 0.0
        sway = 0.02 * math.sin(2 * math.pi * phase * 0.5) if moving else 0.0
        z = steve_eye_height(t) + bob
        # Slight inertia: the head lags the body by one frame of motion.
        # 109-111 s: a small natural reaction to the sound from outside (head bob and turn)
        bump = 0.035 * math.sin(math.pi * (t - 109.5) / 1.2) if 109.5 <= t <= 110.7 else 0.0
        key(rig, "location", f, x + sway + bump * 0.6, 0)
        key(rig, "location", f, y, 1)
        key(rig, "location", f, z + bump, 2)
        tx, ty, tz = look_target(t, None)
        key(look, "location", f, tx, 0)
        key(look, "location", f, ty, 1)
        key(look, "location", f, tz, 2)
        # Lens: 13.3 mm normally; widens to 7.5 mm for the 85-96 s interior cut-away.
        key(cam.data, "lens", f, 13.3 - (13.3 - 7.5) * cutaway_amount(t))
    linearize(rig)
    linearize(look)
    linearize(cam.data)


# Episode 1 lighting reference (scene.js / twilight.js), carried into Episode 2:
#   sky/valley mist fill 0xd6c8db, warm ambient 0xffcfbb (0.24),
#   hemisphere sky 0xc5d8ff / ground 0xffc5be, key sun 0xffbf86 (3.95 - 0.01*t)
#   from (-0.175, 0.344, -1) in Three.js Y-up, i.e. (-0.175, 1, 0.344) in Blender Z-up.
# The opening of Episode 2 uses that same winter twilight; the storm and night beats
# only dim the key and fill, so lighting never jumps to a different visual theme.
EP1_FOG = (0.839, 0.784, 0.859)      # 0xd6c8db
EP1_AMBIENT = (1.0, 0.812, 0.733)    # 0xffcfbb
EP1_SUN = (1.0, 0.749, 0.525)        # 0xffbf86
EP1_SUN_ENERGY = 3.95
EP1_SUN_DIR = Vector((0.175, -1.0, -0.344)).normalized()  # light travel direction, Z-up


def build_lights():
    lights = {}
    world = bpy.context.scene.world
    if world is None:
        world = bpy.data.worlds.new("World")
        bpy.context.scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes["Background"]
    bg.inputs["Color"].default_value = (*EP1_FOG, 1.0)
    bg.inputs["Strength"].default_value = 0.8
    sun_data = bpy.data.lights.new("SUN_WINTER", "SUN")
    sun_data.energy = EP1_SUN_ENERGY
    sun_data.color = EP1_SUN
    sun_data.angle = math.radians(4)
    sun = bpy.data.objects.new("SUN_WINTER", sun_data)
    sun.rotation_euler = EP1_SUN_DIR.to_track_quat("-Z", "Y").to_euler()
    put(sun, "LIGHTS")
    lights["sun"] = sun
    # Warm ambient fill matching scene.js AmbientLight(0xffcfbb, 0.24) + hemisphere ground bounce.
    amb_data = bpy.data.lights.new("EP1_WARM_FILL", "SUN")
    amb_data.energy = 0.24
    amb_data.color = EP1_AMBIENT
    amb_data.use_shadow = False
    amb = bpy.data.objects.new("EP1_WARM_FILL", amb_data)
    amb.rotation_euler = (0.0, 0.0, 0.0)
    put(amb, "LIGHTS")
    lights["ambient"] = amb
    fire_data = bpy.data.lights.new("CAMPFIRE_LIGHT", "POINT")
    fire_data.energy = 90
    fire_data.color = (1.0, 0.56, 0.24)
    fire_data.shadow_soft_size = 0.3
    fire = bpy.data.objects.new("CAMPFIRE_LIGHT", fire_data)
    fire.location = (1.5, -2.0, 0.9)
    put(fire, "LIGHTS")
    lights["fire"] = fire
    furn_data = bpy.data.lights.new("FURNACE_LIGHT", "POINT")
    furn_data.energy = 20
    furn_data.color = (1.0, 0.6, 0.3)
    furn = bpy.data.objects.new("FURNACE_LIGHT", furn_data)
    furn.location = (-0.5, -8.2, 0.9)
    put(furn, "LIGHTS")
    lights["furnace"] = furn
    sh_data = bpy.data.lights.new("SHELTER_TORCH_LIGHT", "POINT")
    sh_data.energy = 22
    sh_data.color = (1.0, 0.6, 0.28)
    sh_data.shadow_soft_size = 0.25
    sh = bpy.data.objects.new("SHELTER_TORCH_LIGHT", sh_data)
    sh.location = (0.5, -10.85, 1.05)
    put(sh, "LIGHTS")
    lights["shelter"] = sh
    # warm area light under the ceiling: lights both beds, furnace and crafting table
    ce_data = bpy.data.lights.new("SHELTER_CEILING_LIGHT", "AREA")
    ce_data.shape = "RECTANGLE"
    ce_data.size = 2.4
    ce_data.size_y = 2.4
    ce_data.energy = 0.0
    ce_data.color = (1.0, 0.74, 0.46)
    ce = bpy.data.objects.new("SHELTER_CEILING_LIGHT", ce_data)
    ce.location = (0.5, -9.5, 2.9)
    put(ce, "LIGHTS")
    lights["ceiling"] = ce
    return lights


def animate_lights(L):
    for f in range(1, END_F + 1, 6):
        t = (f - 1) / FPS
        # Opening matches Episode 1's twilight ramp (3.95 - 0.01*t); storm builds at 42 s,
        # night falls at 86 s and the shelter lights take over.
        sun_e = EP1_SUN_ENERGY - 0.01 * min(t, 42.0)
        if t >= 42:
            sun_e = sun_e * (1 - 0.62 * smooth((t - 42) / 11))
        if t >= 86:
            sun_e = max(0.0, sun_e * (1 - smooth((t - 86) / 2.0)))
        L["sun"].data.energy = sun_e
        key(L["sun"].data, "energy", f, sun_e)
        amb_e = 0.24
        if t >= 42:
            amb_e *= 1 - 0.55 * smooth((t - 42) / 11)
        if t >= 86:
            amb_e *= 1 - 0.85 * smooth((t - 86) / 2.0)
        key(L["ambient"].data, "energy", f, amb_e)
        bg_s = 0.8 - 0.25 * smooth((t - 42) / 11) if t >= 42 else 0.8
        if t >= 86:
            bg_s = bg_s * (1 - 0.8 * smooth((t - 86) / 2.0))
        world = bpy.context.scene.world
        bgnode = world.node_tree.nodes["Background"]
        bgnode.inputs["Strength"].default_value = bg_s
        bgnode.inputs["Strength"].keyframe_insert("default_value", frame=f)
        flick = 1 + 0.10 * math.sin(t * 9.1) + 0.06 * math.sin(t * 23.7 + 1.3)
        key(L["fire"].data, "energy", f, 90 * flick)
        key(L["shelter"].data, "energy", f, 60 * (1 + 0.04 * math.sin(t * 13.0)) * (1 if t > 76 else 0.0))
        if t < 75.0:
            ce_e = 0.0
        elif t < 100.0:
            ce_e = 140.0
        elif t < 104.0:
            ce_e = 140.0 * (0.25 + 0.75 * abs(math.sin(t * 37.0)))
        else:
            ce_e = 0.0
        key(L["ceiling"].data, "energy", f, ce_e)
    linearize_light_anims(L)


def linearize_light_anims(L):
    for o in [L["sun"], L["ambient"], L["fire"], L["shelter"], L["ceiling"]]:
        linearize(o.data)
    linearize(bpy.context.scene.world)


def build_snow():
    global SNOW_CUBE
    cube = bpy.data.meshes.new("snowflake_mesh")
    sz = 0.03
    verts = [(-sz, -sz, -sz), (sz, -sz, -sz), (sz, sz, -sz), (-sz, sz, -sz),
             (-sz, -sz, sz), (sz, -sz, sz), (sz, sz, sz), (-sz, sz, sz)]
    faces = [(0, 1, 2, 3), (4, 5, 6, 7), (0, 1, 5, 4), (2, 3, 7, 6), (1, 2, 6, 5), (0, 3, 7, 4)]
    cube.from_pydata(verts, [], faces)
    cube.materials.append(bpy.data.materials["snow_flake"])
    SNOW_CUBE = bpy.data.objects.new("snowflake", cube)
    put(SNOW_CUBE, "WEATHER_PARTICLES")
    SNOW_CUBE.location = (0, 0, -500)  # instance source far below the scene

    emitter_me = bpy.data.meshes.new("snow_emitter_mesh")
    emitter_me.from_pydata([(-45, -45, 0), (45, -45, 0), (45, 45, 0), (-45, 45, 0)], [], [(0, 1, 2, 3)])
    em = bpy.data.objects.new("SNOW_EMITTER", emitter_me)
    em.location = (0, 0, 13.0)
    em.visible_camera = False  # emitter itself is invisible; particles still render
    put(em, "WEATHER_PARTICLES")

    bpy.ops.object.effector_add(type="WIND", location=(0, 0, 6.0))
    wind_data = bpy.context.active_object
    wind_data.name = "WIND_FIELD"
    for c in list(wind_data.users_collection):
        c.objects.unlink(wind_data)
    put(wind_data, "WEATHER_PARTICLES")
    wind_data.empty_display_size = 1.0
    wind_data.rotation_euler = (0, math.radians(90), 0)  # field +Z pushes along +X
    wind_data.field.strength = 0.35
    wind_data.field.flow = 0.0
    wind_data.field.noise = 0.25
    for f in range(1, END_F + 1, 30):
        t = (f - 1) / FPS
        s = 0.35 + 1.6 * smooth((t - 42) / 11)
        wind_data.field.strength = s
        wind_data.keyframe_insert(data_path="field.strength", frame=f)
    fc = wind_data.animation_data.action.fcurves
    for c in fc:
        for kp in c.keyframe_points:
            kp.interpolation = "LINEAR"

    def system(name, count, start, life_s, gravity_z, wind):
        p = bpy.data.particles.new(name)
        p.type = "EMITTER"
        p.count = count
        p.frame_start = start
        p.frame_end = END_F
        p.lifetime = life_s * FPS
        p.lifetime_random = 0.25
        p.emit_from = "FACE"
        p.normal_factor = -1.45
        p.factor_random = 0.25
        p.brownian_factor = 0.08
        p.effector_weights.gravity = 0.0
        p.effector_weights.wind = wind
        p.render_type = "OBJECT"
        p.instance_object = SNOW_CUBE
        p.particle_size = 1.0
        p.use_rotations = True
        p.rotation_factor_random = 1.0
        mod = em.modifiers.new(name, "PARTICLE_SYSTEM")
        mod.particle_system.settings = p
        mod.show_render = True
        return p

    system("SnowLight", 2600, 1, 7.4, -1.45, 1.0)
    system("SnowStorm", 3400, F(41.5), 7.4, -1.6, 1.4)
    for o in [em, wind_data]:
        pass
    return em, wind_data


def build_corruption_cue():
    """Steve-linked corruption cue: a dark voxel cluster placed above the lake. It is
    visible only in glossy reflection rays (camera, diffuse and shadow rays cannot see it)."""
    cname = "FX_CORRUPTION"
    root = empty("CORRUPTION_CUE_ROOT", cname, location=(6.0, 5.0, 1.0))
    parts = []
    for i, (x, y, z) in enumerate([(0, 0, 0), (0.55, 0, 0), (0, 0.55, 0), (0.55, 0.55, 0.55)]):
        o = cube_obj(f"corruption_block_{i}", cname, (x - 0.27, y - 0.27, z - 0.27), (0.25, 0.25, 0.25),
                     ["corruption"] * 6, parent=root)
        o.visible_camera = False
        o.visible_diffuse = False
        o.visible_shadow = False
        o.visible_transmission = False
        o.visible_glossy = True
        parts.append(o)
    # Flicker only during 31.0-33.2 s, frame by frame.
    for o in parts:
        o.hide_render = True
        o.keyframe_insert("hide_render", frame=1)
        for f in range(F(31.0), F(33.2) + 1, 1):
            t = f / FPS
            on = (31.0 <= t < 31.22) or (31.36 <= t < 32.5)
            o.hide_render = not on
            o.keyframe_insert("hide_render", frame=f)
        o.hide_render = True
        o.keyframe_insert("hide_render", frame=F(33.2) + 1)
        o.keyframe_insert("hide_render", frame=END_F)
    return root


def key_hide(obj, frame, hidden):
    obj.hide_render = hidden
    obj.keyframe_insert("hide_render", frame=frame)


def animate_hero(H):
    prev = None
    phase = 0.0
    face = 0.0
    frames = list(range(1, END_F + 1, 2))
    if frames[-1] != END_F:
        frames.append(END_F)
    for f in frames:
        t = (f - 1) / FPS
        hx, hy = hero_xy(t)
        moving = False
        if prev is not None:
            d = math.hypot(hx - prev[0], hy - prev[1])
            phase += d / 1.25
            moving = d > 1e-4
            if moving:
                face = math.atan2(hx - prev[0], -(hy - prev[1]))
        prev = (hx, hy)
        # Lying down in the bed between 92 s and 93 s.
        lie = 0.0  # Herobrine stays on his feet in the central aisle; he never lies across bed A
        z = 0.0 + (0.72 - 0.0) * lie
        yaw = face * (1 - lie) + math.pi * lie
        pitch = -math.pi / 2 * lie
        key(H["root"], "location", f, hx, 0)
        key(H["root"], "location", f, hy, 1)
        key(H["root"], "location", f, z, 2)
        key(H["root"], "rotation_euler", f, pitch, 0)
        key(H["root"], "rotation_euler", f, 0.0, 1)
        key(H["root"], "rotation_euler", f, yaw, 2)
        leg = (0.55 * math.sin(2 * math.pi * phase)) if moving else 0.0
        leg *= (1 - lie)
        key(H["leg_R"], "rotation_euler", f, leg, 0)
        key(H["leg_L"], "rotation_euler", f, -leg, 0)
        digging = 55.0 <= t < 75.0
        if digging:
            ang = -0.25
            for cell, tc, sy in DIG:
                if tc - 0.45 <= t <= tc + 0.42:
                    ang = swing_angle(t, tc)
                    break
            key(H["arm_R"], "rotation_euler", f, ang, 0)
        else:
            key(H["arm_R"], "rotation_euler", f, -leg * 0.8, 0)
        key(H["arm_L"], "rotation_euler", f, -0.35 * (1 - lie) + 0.0, 0)
    for o in [H["root"], H["leg_R"], H["leg_L"], H["arm_R"], H["arm_L"]]:
        linearize(o)


def build_hero_and_items():
    H = build_character("hero", "hero_skin", "hero_skin_o", eye=True)
    pick = pickaxe_object(H["arm_R"], "CHARACTERS")
    pick.location = (0.0, -0.12, -0.72)
    pick.rotation_euler = (0.0, 0.0, 0.0)
    torch = torch_object(H["arm_L"], "PROPS", name="herobrine_torch")
    torch.location = (0.0, -0.12, -0.72)
    tl_data = bpy.data.lights.new("HERO_TORCH_LIGHT", "POINT")
    tl_data.energy = 14
    tl_data.color = (1.0, 0.6, 0.3)
    tl = bpy.data.objects.new("HERO_TORCH_LIGHT", tl_data)
    tl.parent = torch
    tl.location = (0, 0, 0.75)
    put(tl, "LIGHTS")
    return H, pick, torch


def build_steve_hands(cam):
    pr, pl = build_steve_first_person(cam)
    torch = torch_object(pl, "STEVE_FIRST_PERSON", name="steve_torch")
    torch.location = (0.0, -0.1, -0.7)
    st_data = bpy.data.lights.new("STEVE_TORCH_LIGHT", "POINT")
    st_data.energy = 0.0
    st_data.color = (1.0, 0.62, 0.32)
    st_data.shadow_soft_size = 0.15
    st = bpy.data.objects.new("STEVE_TORCH_LIGHT", st_data)
    # Fixed inside the cavity, just in front of Steve's camera: the hand torch's glow on the door side
    st.location = (0.5, -8.7, 1.4)
    put(st, "LIGHTS")
    for f in range(1, END_F + 1, 6):
        t = (f - 1) / FPS
        e = (45.0 * (1 + 0.1 * math.sin(t * 17.0))) if t >= 93.0 else 0.0
        st_data.energy = e
        st_data.keyframe_insert("energy", frame=f)
    linearize(st_data)
    for o in [pr, pl]:
        o.hide_render = True
        o.keyframe_insert("hide_render", frame=1)
    for o in [pr, pl]:
        o.hide_render = False
        o.keyframe_insert("hide_render", frame=F(53.0))
    # arms are only needed during construction and in the shelter; hide afterwards
    for o in [pr, pl]:
        o.hide_render = True
        o.keyframe_insert("hide_render", frame=F(88.0))
    # hands return holding the torch for the final sequence
    for o in [pr, pl]:
        o.hide_render = False
        o.keyframe_insert("hide_render", frame=F(93.0))
    return pr, pl, torch


def animate_dig(cubes):
    for cell, (o, tc) in cubes.items():
        o.hide_render = False
        o.keyframe_insert("hide_render", frame=1)
        o.hide_render = True
        o.keyframe_insert("hide_render", frame=F(tc))
        o.keyframe_insert("hide_render", frame=END_F)
        o.hide_viewport = False
    for cell, (o, tc) in cubes.items():
        pass


def animate_door(door):
    door.rotation_euler = (0, 0, math.radians(90))
    door.keyframe_insert("rotation_euler", index=2, frame=1)
    door.keyframe_insert("rotation_euler", index=2, frame=F(97.8))
    door.rotation_euler = (0, 0, 0)
    door.keyframe_insert("rotation_euler", index=2, frame=F(99.2))
    door.keyframe_insert("rotation_euler", index=2, frame=END_F)
    # Cliffhanger door sequence: 109 s sound from outside (no visible motion), 111 s latch lifts and drops,
    # 112 s a slow creak as the door gives a few degrees, then held until the cut to black at 114 s.
    for tt, ang in [(110.9, 0.0), (111.15, 0.10), (111.45, 0.04), (111.75, 0.0), (112.0, 0.0),
                    (112.9, 0.06), (113.98, 0.07)]:
        door.rotation_euler = (0, 0, ang)
        door.keyframe_insert("rotation_euler", index=2, frame=F(tt))
    door.rotation_euler = (0, 0, 0)
    # Door closes 97.8-99.2 s, after Steve has stepped inside (96-98 s) and the interior cut-away.
    for c in door.animation_data.action.fcurves:
        for kp in c.keyframe_points:
            kp.interpolation = "BEZIER"


def configure_render():
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 4
    sc.cycles.use_denoising = False
    sc.cycles.preview_samples = 1
    sc.cycles.max_bounces = 4
    sc.cycles.diffuse_bounces = 2
    sc.cycles.glossy_bounces = 4
    sc.cycles.transmission_bounces = 2
    sc.cycles.transparent_max_bounces = 8
    sc.cycles.caustics_reflective = False
    sc.cycles.caustics_refractive = False
    sc.cycles.use_adaptive_sampling = False
    sc.cycles.pixel_filter_type = "BOX"
    sc.cycles.filter_width = 1.0
    sc.render.resolution_x = 540
    sc.render.resolution_y = 960
    sc.render.resolution_percentage = 100
    sc.render.fps = FPS
    sc.render.fps_base = 1.0
    sc.frame_start = 1
    sc.frame_end = END_F
    sc.view_settings.view_transform = "Standard"
    sc.view_settings.look = "None"
    sc.view_settings.exposure = 0.0
    sc.view_settings.gamma = 1.0
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.render.use_motion_blur = False
    sc.render.film_transparent = False
    sc.render.use_persistent_data = True
    sc.render.filepath = "//frames/ep02_"


def write_timeline():
    cues = []
    for cell, tc, _ in DIG:
        cues.append({"t": round(tc, 3), "event": "pickaxe_contact_block_removed", "cell": list(cell)})
    doc = {
        "title": "I'M NOT SCARED OF THE DARK",
        "episode": "BIGBROTHERMC Episode 02",
        "fps": FPS,
        "duration_s": END_T,
        "frames": END_F,
        "resolution": [540, 960],
        "shots": [{"id": s, "start_s": a, "end_s": b} for s, a, b in SHOTS],
        "dialogue": [{"id": i, "speaker": sp, "start_s": a, "end_s": b, "text": tx,
                      "audio": None, "audio_status": "EMPTY - creator supplies voice; this cut is sounds + captions only"}
                     for i, sp, a, b, tx in DIALOGUE],
        "sound_cues": cues,
        "corruption_cue": {"start_s": 31.0, "end_s": 33.2, "visibility": "reflection-only (glossy rays)"},
        "storm": {"start_s": 41.5, "end_s": 53.0},
        "night": {"door_closed_s": 99.2, "noise_at_entrance_s": 109.0},
    }
    with open(TIMELINE_OUT, "w") as f:
        json.dump(doc, f, indent=2)


def main():
    scene_objs = bs.main()
    configure_render()
    H, pick, h_torch = build_hero_and_items()
    rig, look, cam = build_pov_camera()
    pr, pl, s_torch = build_steve_hands(cam)
    L = build_lights()
    animate_lights(L)
    em, wind = build_snow()
    cue = build_corruption_cue()
    animate_hero(H)
    animate_pov(rig, look, cam, (pr, pl))
    animate_dig(scene_objs["dig"])
    animate_door(scene_objs["door"])
    # campfire flames flicker, embers rise
    for n, fl in enumerate(scene_objs["flames"]):
        for f in range(1, END_F + 1, 4):
            s = 1 + 0.05 * math.sin(f * 0.37 + n)
            fl.scale = (s, 1, 1 + 0.08 * math.sin(f * 0.23 + n))
            fl.keyframe_insert("scale", frame=f)
        linearize(fl)
    for n, e in enumerate(scene_objs["embers"]):
        for f in range(1, END_F + 1, 12):
            t = (f - 1) / FPS
            ph = (t * 0.6 + n * 0.17) % 1.0
            e.location = (0.1 * math.sin(n * 2.1 + t), 0.1 * math.cos(n * 1.3 + t), 0.5 + 1.1 * ph)
            e.hide_render = ph > 0.92
            e.keyframe_insert("location", frame=f)
            e.keyframe_insert("hide_render", frame=f)
        linearize(e)
    # Herobrine's pickaxe and torch are constant; the pickaxe is visible from the start.
    write_timeline()
    bpy.ops.file.make_paths_relative()
    bpy.ops.wm.save_as_mainfile(filepath=BLEND_OUT)
    print("SAVED", BLEND_OUT)


if __name__ == "__main__":
    main()
