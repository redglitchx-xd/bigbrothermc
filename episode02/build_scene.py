"""BIGBROTHERMC Episode 02 - Blender scene builder (Cycles, Minecraft-style voxel world).

Run with the bpy environment:
    python build_scene.py            -> writes BIGBROTHERMC_Episode_02.blend and timeline.json

World units: 1 unit = 1 Minecraft block. Blender Z is up. Characters are 2 blocks tall,
matching the Episode 1 Three.js rig proportions (models.js / scene.js, 16 px per block).
Characters face -Y in Blender (their model front is +Z in Three.js coordinates, mapped by
(x, y, z) -> (x, -z, y)).
"""
import bpy, math, os, json, random
from mathutils import Vector

ROOT = os.path.dirname(os.path.abspath(__file__))
TEX = os.path.join(ROOT, "textures")
BLEND_OUT = os.path.join(ROOT, "BIGBROTHERMC_Episode_02.blend")
TIMELINE_OUT = os.path.join(ROOT, "timeline.json")
FPS = 60
END_T = 114.0
END_F = int(round(END_T * FPS))
RNG = random.Random(2026)


def F(t):
    return int(round(t * FPS))


# ----------------------------------------------------------------- story timing
# Shot list (seconds). Dialogue timing lives in DIALOGUE; audio is left empty.
SHOTS = [
    ("S1_forest_walk", 0, 16),
    ("S2_campfire_lake_approach", 16, 27),
    ("S3_strange_reflection", 27, 42),
    ("S4_storm_walk_to_hill", 42, 53),
    ("S5_shelter_construction", 53, 75),
    ("S6_inside_shelter", 75, 87),
    ("S7_night_conversation", 87, 104),
    ("S8_cliffhanger", 104, 114),
]
DIALOGUE = [
    # id, speaker, start, end, text
    ("D01", "HEROBRINE", 1.0, 9.5, "Look up at the treetops. The snow is picking up, and those clouds are coming in fast. We should head back before this turns into a storm."),
    ("D02", "STEVE", 10.5, 14.5, "It's just a little snow, relax. I'm not scared of the dark."),
    ("D03", "HEROBRINE", 17.5, 21.0, "Fine. Let's warm up by the fire first. Then you can look at the lake."),
    ("D04", "STEVE", 30.5, 34.0, "Herobrine! Come here, quick. Did you see that in the ice?"),
    ("D05", "HEROBRINE", 35.5, 38.0, "See what? I'm right here, little brother. Take a breath."),
    ("D06", "STEVE", 39.0, 42.0, "My reflection didn't move right. Just for a second."),
    ("D07", "HEROBRINE", 43.5, 52.0, "It's probably the light on the ice. We can't go back through the forest in this. There's a hill past the trees. We'll dig in, and you stay close to me."),
    ("D08", "STEVE", 90.0, 94.5, "I was scared back there. At the lake, I really was."),
    ("D09", "HEROBRINE", 96.0, 103.0, "I know. It's okay to be scared. I'm here for you, little brother. Now get some sleep."),
    ("D10", "STEVE", 103.5, 105.0, "Night, Herobrine."),
]
# Pickaxe contact times (seconds) and the cell each one removes. Filled in below.
SOUND_CUES = []


# ----------------------------------------------------------------- basics
def clear_scene():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for coll in list(bpy.data.collections):
        bpy.data.collections.remove(coll)
    for m in list(bpy.data.meshes):
        bpy.data.meshes.remove(m)
    for m in list(bpy.data.materials):
        bpy.data.materials.remove(m)
    for l in list(bpy.data.lights):
        bpy.data.lights.remove(l)
    for c in list(bpy.data.cameras):
        bpy.data.cameras.remove(c)


COLL = {}


def coll(name):
    if name not in COLL:
        c = bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(c)
        COLL[name] = c
    return COLL[name]


def put(obj, cname):
    coll(cname).objects.link(obj)
    return obj


_img = {}


def image(name):
    if name not in _img:
        _img[name] = bpy.data.images.load(os.path.join(TEX, name), check_existing=True)
    return _img[name]


MATS = {}


def mat(key, tex=None, tint=(1, 1, 1), cutout=False, emit=0.0, rough=0.92,
        glossy=False, color=(0.8, 0.8, 0.8), emit_color=None, alpha_only=False):
    if key in MATS:
        return MATS[key]
    m = bpy.data.materials.new(key)
    m.use_nodes = True
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    N.clear()
    out = N.new("ShaderNodeOutputMaterial")
    out.location = (700, 0)
    bsdf = N.new("ShaderNodeBsdfPrincipled")
    bsdf.location = (300, 0)
    bsdf.inputs["Roughness"].default_value = 0.03 if glossy else rough
    if glossy:
        bsdf.inputs["IOR"].default_value = 1.31
        bsdf.inputs["Specular IOR Level"].default_value = 0.8
    else:
        bsdf.inputs["Specular IOR Level"].default_value = 0.2
    img_node = None
    if tex:
        img_node = N.new("ShaderNodeTexImage")
        img_node.image = image(tex)
        img_node.interpolation = "Closest"
        img_node.extension = "CLIP"
        img_node.location = (-500, 0)
        mix = N.new("ShaderNodeMixRGB")
        mix.blend_type = "MULTIPLY"
        mix.inputs["Fac"].default_value = 1.0
        mix.inputs["Color2"].default_value = (*tint, 1.0)
        mix.location = (-200, 0)
        L.new(img_node.outputs["Color"], mix.inputs["Color1"])
        L.new(mix.outputs["Color"], bsdf.inputs["Base Color"])
        if emit:
            L.new(img_node.outputs["Color"], bsdf.inputs["Emission Color"])
            bsdf.inputs["Emission Strength"].default_value = emit
    else:
        bsdf.inputs["Base Color"].default_value = (*color, 1.0)
        if emit:
            bsdf.inputs["Emission Color"].default_value = (*(emit_color or color), 1.0)
            bsdf.inputs["Emission Strength"].default_value = emit
    if cutout and img_node is not None:
        mixs = N.new("ShaderNodeMixShader")
        tr = N.new("ShaderNodeBsdfTransparent")
        mixs.location = (500, 0)
        L.new(img_node.outputs["Alpha"], mixs.inputs["Fac"])
        L.new(tr.outputs["BSDF"], mixs.inputs[1])
        L.new(bsdf.outputs["BSDF"], mixs.inputs[2])
        L.new(mixs.outputs["Shader"], out.inputs["Surface"])
    else:
        L.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    MATS[key] = m
    return m


# ----------------------------------------------------------------- geometry helpers
DIRS = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
AXES = {
    (1, 0, 0): ((0, 1, 0), (0, 0, 1)),
    (-1, 0, 0): ((0, 0, 1), (0, 1, 0)),
    (0, 1, 0): ((0, 0, 1), (1, 0, 0)),
    (0, -1, 0): ((1, 0, 0), (0, 0, 1)),
    (0, 0, 1): ((1, 0, 0), (0, 1, 0)),
    (0, 0, -1): ((0, 1, 0), (1, 0, 0)),
}
UV_FULL = ((0, 0), (1, 0), (1, 1), (0, 1))


def _add(a, b, s=1.0):
    return (a[0] + b[0] * s, a[1] + b[1] * s, a[2] + b[2] * s)


def quad_points(center, n, u, v, hu, hv):
    pts = []
    for a, b in [(-1, -1), (1, -1), (1, 1), (-1, 1)]:
        p = _add(center, n, 0)
        p = _add(p, u, a * hu)
        p = _add(p, v, b * hv)
        pts.append(p)
    return pts


def box_quads(c, half, faces, xf=None):
    """Axis-aligned box centred at c with half extents `half`.
    faces: dict dir -> (matkey, (u0, v0, u1, v1)); uv rect in 0..1 image space.
    xf: optional point transform applied to every corner."""
    out = []
    for d in DIRS:
        key, uvr = faces.get(d, faces.get("all"))
        u, v = AXES[d]
        hu = half[0] if u[0] or u[1] and False else None
        # half extents along the face axes
        hx, hy, hz = half
        ext = {(1, 0, 0): (hy, hz), (-1, 0, 0): (hz, hy), (0, 1, 0): (hz, hx),
               (0, -1, 0): (hx, hz), (0, 0, 1): (hx, hy), (0, 0, -1): (hy, hx)}[d]
        n = (d[0] * half[0] if d[0] else 0, d[1] * half[1] if d[1] else 0, d[2] * half[2] if d[2] else 0)
        center = _add(c, n, 1)
        pts = quad_points(center, (0, 0, 0), u, v, ext[0], ext[1])
        if xf:
            pts = [xf(p) for p in pts]
        u0, v0, u1, v1 = uvr
        uvs = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
        out.append((key, pts, uvs))
    return out


def voxel_quads(cells, matfn, skip=None):
    """Exposed faces of unit cells. cells: set of (i,j,k) with cell spanning [i,i+1]...
    matfn(cell, dir) -> matkey."""
    out = []
    for c in cells:
        for d in DIRS:
            nb = (c[0] + d[0], c[1] + d[1], c[2] + d[2])
            if nb in cells:
                continue
            u, v = AXES[d]
            center = (c[0] + 0.5 + 0.5 * d[0], c[1] + 0.5 + 0.5 * d[1], c[2] + 0.5 + 0.5 * d[2])
            pts = quad_points(center, (0, 0, 0), u, v, 0.5, 0.5)
            out.append((matfn(c, d), pts, UV_FULL))
    return out


def mesh_object(name, quads, cname, parent=None, location=(0, 0, 0)):
    me = bpy.data.meshes.new(name)
    verts, faces, uvs, slot_of, mats = [], [], [], {}, []
    for key, pts, uv in quads:
        if key not in slot_of:
            slot_of[key] = len(mats)
            mats.append(key)
        base = len(verts)
        verts.extend(pts)
        faces.append((base, base + 1, base + 2, base + 3))
        uvs.append((key, uv))
    me.from_pydata(verts, [], faces)
    me.update()
    for k in mats:
        me.materials.append(MATS[k])
    uvl = me.uv_layers.new(name="UVMap")
    li = 0
    for fi, (key, uv) in enumerate(uvs):
        me.polygons[fi].material_index = slot_of[key]
        for j in range(4):
            uvl.data[li].uv = uv[j]
            li += 1
    obj = bpy.data.objects.new(name, me)
    obj.location = location
    if parent is not None:
        obj.parent = parent
    put(obj, cname)
    return obj


def empty(name, cname, location=(0, 0, 0), parent=None, rot=(0, 0, 0)):
    o = bpy.data.objects.new(name, None)
    o.empty_display_type = "PLAIN_AXES"
    o.empty_display_size = 0.2
    o.location = location
    o.rotation_euler = rot
    if parent is not None:
        o.parent = parent
    put(o, cname)
    return o


# ----------------------------------------------------------------- keyframing
def key(obj, path, frame, value, index=-1):
    if path == "hide_render":
        obj.hide_render = bool(value)
    elif index >= 0:
        getattr(obj, path)[index] = value
    else:
        setattr(obj, path, value)
    if index >= 0:
        obj.keyframe_insert(data_path=path, index=index, frame=frame)
    else:
        obj.keyframe_insert(data_path=path, frame=frame)


def linearize(obj):
    ad = obj.animation_data
    if ad and ad.action:
        for fc in ad.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = "LINEAR"


def smooth(x):
    x = max(0.0, min(1.0, x))
    return x * x * (3 - 2 * x)


def seg_pos(t, segs):
    """Piecewise path with holds. segs: list of (t0, t1, p0, p1) in order."""
    last = segs[0][2]
    for t0, t1, p0, p1 in segs:
        if t < t0:
            return last
        if t <= t1:
            s = (t - t0) / (t1 - t0)
            s = smooth(s) * 0.35 + s * 0.65  # gentle ease at both ends
            return (p0[0] + (p1[0] - p0[0]) * s, p0[1] + (p1[1] - p0[1]) * s)
        last = p1
    return last


STEVE_SEGS = [
    (0, 15.5, (-34.0, 0.0), (-2.2, 0.0)),
    (16, 24, (-2.2, 0.0), (3.2, 1.4)),
    (42, 53, (3.2, 1.4), (0.5, -4.2)),
    (75, 85, (0.5, -4.2), (0.5, -7.3)),
    (85.5, 89, (0.5, -7.3), (0.5, -8.4)),
]
HERO_SEGS = [
    (0, 15.5, (-30.0, 0.0), (1.0, -0.4)),
    (29, 35, (1.0, -0.4), (1.6, 0.6)),
    (42, 52, (1.6, 0.6), (0.5, -6.5)),
]


def dig_rows():
    """Interior cavity layout (cell indices). Entrance faces +Y at Y=-7."""
    rows = []
    rows.append((-8, [(0, 1), (0, 0)]))  # entrance cells: 2 cells, top first
    rows.append((-9, [(0, k) for k in (2, 1, 0)] + [(-1, k) for k in (2, 1, 0)] + [(1, k) for k in (2, 1, 0)]))
    rows.append((-10, [(0, k) for k in (2, 1, 0)] + [(-1, k) for k in (2, 1, 0)] + [(1, k) for k in (2, 1, 0)]))
    rows.append((-11, [(0, k) for k in (2, 1, 0)] + [(-1, k) for k in (2, 1, 0)] + [(1, k) for k in (2, 1, 0)]))
    return rows


SWING_T0 = 55.0
SWING_DT = 0.68


def dig_schedule():
    """List of (cell(i,j,k), contact_time, stand_Y) in order."""
    out = []
    n = 0
    for j, cells in dig_rows():
        for (i, k) in cells:
            tc = SWING_T0 + n * SWING_DT
            out.append(((i, j, k), tc, j + 1.5))
            n += 1
    return out


DIG = dig_schedule()
DIG_CELLS = {c for c, _, _ in DIG}


# ----------------------------------------------------------------- world
HILL_C = (0, -12)  # used for documentation only; hill cells defined below
LAKE_C, LAKE_R = (8.0, 7.0), 6.5
CLEAR_C, CLEAR_R = (2.0, 0.0), 4.5
SNOWMAN = (15.5, 3.5)


def hill_top(i, j):
    if -5 <= i <= 4 and -16 <= j <= -8:
        edge = min(i + 5, 4 - i, j + 16, -8 - j)
        return 5 if edge >= 1 else 4
    return None


def build_world():
    cells = {}  # (i,j,k) -> kind
    lake = set()
    for i in range(-42, 42):
        for j in range(-42, 42):
            cx, cy = i + 0.5, j + 0.5
            if math.hypot(cx - LAKE_C[0], cy - LAKE_C[1]) < LAKE_R:
                lake.add((i, j))
    for i in range(-42, 42):
        for j in range(-42, 42):
            top = 0
            kind = "ground"
            if (i, j) in lake:
                top = -1
                kind = "lake"
            ht = hill_top(i, j)
            if ht is not None:
                top = ht
                kind = "hill"
            if j in (-1, 0) and -42 <= i <= 4 and kind == "ground":
                kind = "path"
            for k in range(-2, top):
                cells[(i, j, k)] = kind
    # Hill cavity: removed from the mound, supplied as dig cubes.
    for c in DIG_CELLS:
        cells.pop(c, None)
    ground = {c: kd for c, kd in cells.items()}

    def ground_mat(c, d):
        kind = cells.get(c, "ground")
        if d == (0, 0, 1):
            if kind == "path":
                return "path_top"
            return "ground_top"
        if d == (0, 0, -1):
            return "dirt"
        if c[2] == max(kk for (ii, jj, kk) in [c] ) and False:
            return "dirt"
        top = {"lake": -1, "hill": 5}.get(kind, 0)
        if kind == "path":
            top = 0
        if c[2] == top - 1:
            return "path_side" if kind == "path" else "ground_side"
        return "dirt"

    quads = voxel_quads(set(ground.keys()), ground_mat)
    # Ice on lake columns (top at z=-0.35)
    ice = []
    for (i, j) in lake:
        pts = [(i, j, -0.35), (i + 1, j, -0.35), (i + 1, j + 1, -0.35), (i, j + 1, -0.35)]
        ice.append(("ice", pts, UV_FULL))
    return quads, ice


def build_trees(exclude):
    trunk, leaves = set(), set()
    placed = []
    attempts = 0
    while len(placed) < 95 and attempts < 6000:
        attempts += 1
        x = RNG.uniform(-40, 40)
        y = RNG.uniform(-40, 40)
        if exclude(x, y):
            continue
        if any((x - px) ** 2 + (y - py) ** 2 < 4.2 for px, py in placed):
            continue
        placed.append((x, y))
        h = RNG.randint(7, 10)
        ix, iy = int(math.floor(x)), int(math.floor(y))
        for k in range(0, h):
            trunk.add((ix, iy, k))
        top = h
        for L, r in enumerate([3, 3, 2, 2, 1, 1, 0]):
            z = top - 6 + L
            for a in range(-r, r + 1):
                for b in range(-r, r + 1):
                    if abs(a) + abs(b) > r + 1:
                        continue
                    leaves.add((ix + a, iy + b, z))
    return trunk, leaves, placed


def tree_exclude(x, y):
    # clearing, path, lake, snowman, hill, and the route from the lake to the hill
    if math.hypot(x - CLEAR_C[0], y - CLEAR_C[1]) < CLEAR_R + 2:
        return True
    if abs(y) < 3.2 and x < 8:
        return True
    if math.hypot(x - LAKE_C[0], y - LAKE_C[1]) < LAKE_R + 3:
        return True
    if math.hypot(x - SNOWMAN[0], y - SNOWMAN[1]) < 3:
        return True
    if -10 < x < 10 and -22 < y < -3:
        return True
    # corridor from shore to hill
    for (ax, ay, bx, by) in [(3.2, 1.4, 0.5, -6.5)]:
        px, py = bx - ax, by - ay
        t = max(0, min(1, ((x - ax) * px + (y - ay) * py) / (px * px + py * py)))
        if math.hypot(ax + px * t - x, ay + py * t - y) < 3.2:
            return True
    return False


# ----------------------------------------------------------------- materials
def build_materials():
    mat("ground_top", "winter_ground.png", tint=(0.62, 0.70, 0.84))
    mat("ground_side", "grass_block_snow.png")
    mat("dirt", "dirt.png")
    mat("path_top", "dirt_path_top.png", tint=(0.8, 0.85, 0.95))
    mat("path_side", "dirt_path_side.png")
    mat("ice", "ice.png", tint=(0.85, 0.95, 1.0), glossy=True)
    mat("spruce_log", "spruce_log.png")
    mat("spruce_leaves", "spruce_leaves.png", tint=(0.33, 0.51, 0.52), cutout=True)
    mat("planks", "spruce_planks.png")
    mat("wool", "white_wool.png", tint=(0.92, 0.92, 0.95))
    mat("bed_top", "white_bed_head_up.png")
    mat("furnace_front", "furnace_front_on.png", emit=1.1)
    mat("furnace_side", "furnace_side.png")
    mat("furnace_top", "furnace_top.png")
    mat("table_front", "crafting_table_front.png")
    mat("table_side", "crafting_table_side.png")
    mat("table_top", "crafting_table_top.png")
    mat("campfire_log", "campfire_log.png")
    mat("campfire_log_lit", "campfire_log_lit.png")
    mat("flame", "campfire_fire.png", cutout=True, emit=6.0)
    mat("torch", "torch.png", cutout=True, emit=2.5)
    mat("door_bottom", "spruce_door_bottom.png", cutout=True)
    mat("door_top", "spruce_door_top.png", cutout=True)
    mat("steve_skin", "Steve.png", cutout=False)
    mat("steve_skin_o", "Steve.png", cutout=True)
    mat("hero_skin", "herobrine.png", cutout=False)
    mat("hero_skin_o", "herobrine.png", cutout=True)
    mat("golem", "snow_golem.png", cutout=True)
    mat("pickaxe", "iron_pickaxe.png", cutout=True)
    mat("hero_eye", color=(1, 1, 1), emit=9.0, emit_color=(1, 1, 1))
    mat("snow_flake", color=(0.95, 0.97, 1.0), emit=0.0)
    mat("ember", color=(1, 0.5, 0.15), emit=14.0, emit_color=(1, 0.5, 0.15))
    mat("corruption", "Steve.png", tint=(0.12, 0.12, 0.14), rough=0.8)
    mat("snowflake_cube", color=(0.96, 0.98, 1.0))


# ----------------------------------------------------------------- props
def cube_obj(name, cname, center, half, mats, parent=None):
    faces = {}
    for d, m in zip(DIRS, mats):
        faces[d] = (m, (0, 0, 1, 1))
    return mesh_object(name, box_quads(center, half, faces), cname, parent=parent)


def build_props():
    # Campfire: crossed logs, flame cards and embers (campfire model from repo textures/campfire.json)
    fire = empty("CAMPFIRE_ROOT", "PROPS", location=(1.5, -2.0, 0.0))
    for n, ang in enumerate([0.5, -0.8]):
        logs = []
        for i in range(2):
            logs.append(cube_obj(f"campfire_log_{n}_{i}", "PROPS", (0, 0, 0.12 + 0.12 * n), (0.6, 0.12, 0.09),
                                 ["campfire_log"] * 4 + ["campfire_log_lit", "campfire_log"], parent=fire))
        logs[0].rotation_euler = (0, 0, ang)
        logs[1].rotation_euler = (0, 0, ang + 0.6)
    flames = []
    for n in range(4):
        pl = bpy.data.meshes.new(f"flame_{n}")
        q = [(-0.25, 0, 0), (0.25, 0, 0), (0.25, 0, 0.6), (-0.25, 0, 0.6)]
        ow = mesh_object(f"campfire_flame_{n}", [("flame", q, [(0, 1), (1, 1), (1, 0), (0, 0)])], "PROPS", parent=fire)
        ow.location = (0, 0, 0.2)
        ow.rotation_euler = (0, 0, n * math.pi / 4)
        flames.append(ow)
    embers = []
    for n in range(8):
        e = cube_obj(f"ember_{n:02d}", "PROPS", (0, 0, 0), (0.03, 0.03, 0.03), ["ember"] * 6, parent=fire)
        embers.append(e)
    return fire, flames, embers


def build_snowman():
    root = empty("SNOWMAN_ROOT", "ENVIRONMENT", location=(SNOWMAN[0], SNOWMAN[1], 0.0), rot=(0, 0, -0.37))
    m = "golem"
    # Episode 1 snowman proportions (winter.js): head 8px at 22px, middle 10px, base 12px.
    parts = [
        ("head", (0, 0, 1.625), (0.25, 0.25, 0.25), (0, 0, 8, 8, 8)),
        ("middle", (0, 0, 1.0625), (0.3125, 0.3125, 0.3125), (0, 16, 10, 10, 10)),
        ("base", (0, 0, 0.375), (0.375, 0.375, 0.375), (0, 36, 12, 12, 12)),
    ]
    for name, c, h, (u, v, w, hh, d) in parts:
        faces = uv_faces(m, u, v, w, hh, d)
        mesh_object(f"snowman_{name}", box_quads(c, h, faces), "ENVIRONMENT", parent=root)
    for side in (-1, 1):
        faces = uv_faces(m, 32, 0, 12, 2, 2)
        mesh_object(f"snowman_arm_{side}", box_quads((side * 0.585, 0, 1.15), (0.375, 0.0625, 0.0625), faces),
                    "ENVIRONMENT", parent=root)
    return root


def uv_faces(key, u, v, w, h, d, over=None):
    """Classic 64x64 skin UV layout (models.js skinBox), returned as face -> (matkey, uv rect)."""
    spec = {
        (1, 0, 0): (d + w, d, d, h),
        (-1, 0, 0): (0, d, d, h),
        (0, 1, 0): (d, 0, w, d),
        (0, -1, 0): (d + w, d, w, -d),
        (0, 0, 1): (d, d, w, h),
        (0, 0, -1): (2 * d + w, d, w, h),
    }
    out = {}
    for dd, (x, y, sw, sh) in spec.items():
        x0, y0 = u + x, v + y
        x1, y1 = x0 + sw, y0 + sh
        out[dd] = (key, (x0 / 64.0, 1 - y0 / 64.0, x1 / 64.0, 1 - y1 / 64.0))
    return out


def plane_tiles(mat_key, o, u, v, nu, nv):
    """Split a rectangle o + s*u + t*v (s,t in 0..1) into nu x nv one-block quads."""
    out = []
    for a in range(nu):
        for b in range(nv):
            def p(s, t):
                return tuple(o[i] + u[i] * s + v[i] * t for i in range(3))
            s0, s1 = a / nu, (a + 1) / nu
            t0, t1 = b / nv, (b + 1) / nv
            out.append((mat_key, [p(s0, t0), p(s1, t0), p(s1, t1), p(s0, t1)], UV_FULL))
    return out


def build_shelter_props():
    cname = "PROPS"
    # beds (wool top, planks base) at the back of the cavity. Bed A X[-1,0], bed B X[1,2], Y[-11,-9]
    beds = {}
    for name, x0 in (("bed_herobrine", -1.0), ("bed_steve", 1.0)):
        c = (x0 + 0.5, -10.0, 0.22)
        h = (0.5, 1.0, 0.22)
        faces = {d: ("planks", (0, 0, 1, 1)) for d in DIRS}
        faces[(0, 0, 1)] = ("wool", (0, 0, 1, 1))
        beds[name] = mesh_object(name, box_quads(c, h, faces), cname)
    # furnace (lit) and crafting table
    furn = mesh_object("furnace", box_quads((-0.5, -8.5, 0.5), (0.5, 0.5, 0.5),
                                            {(0, -1, 0): ("furnace_front", (0, 0, 1, 1)),
                                             (0, 0, 1): ("furnace_top", (0, 0, 1, 1)),
                                             "all": ("furnace_side", (0, 0, 1, 1))}), cname)
    table = mesh_object("crafting_table", box_quads((1.5, -8.5, 0.5), (0.5, 0.5, 0.5),
                                                    {(0, -1, 0): ("table_front", (0, 0, 1, 1)),
                                                     (0, 0, 1): ("table_top", (0, 0, 1, 1)),
                                                     "all": ("table_side", (0, 0, 1, 1))}), cname)
    # Spruce-plank lining of the dug cavity (x -1..2, y -11..-8, z 0..3), one 1-block tile per quad.
    # Inset by EPS into the cavity so it sits inside the dig cubes until they are removed.
    lining = []
    E = 0.01
    lining += plane_tiles("planks", (-1, -11, E), (3, 0, 0), (0, 3, 0), 3, 3)          # floor
    lining += plane_tiles("planks", (-1, -11, 3 - E), (3, 0, 0), (0, 3, 0), 3, 3)      # ceiling
    lining += plane_tiles("planks", (-1 + E, -11, 0), (0, 3, 0), (0, 0, 3), 3, 3)      # west wall
    lining += plane_tiles("planks", (2 - E, -11, 0), (0, 3, 0), (0, 0, 3), 3, 3)       # east wall
    lining += plane_tiles("planks", (-1, -11 + E, 0), (3, 0, 0), (0, 0, 3), 3, 3)      # back wall
    lining += plane_tiles("planks", (-1, -8 - E, 0), (1, 0, 0), (0, 0, 3), 1, 3)       # front wall, west of door
    lining += plane_tiles("planks", (1, -8 - E, 0), (1, 0, 0), (0, 0, 3), 1, 3)        # front wall, east of door
    floor = mesh_object("cavity_lining", lining, cname)
    # torch on the floor, middle column
    torch_root = empty("shelter_torch_root", cname, location=(0.5, -10.85, 0.0))
    stick = cube_obj("shelter_torch_stick", cname, (0, 0, 0.42), (0.06, 0.06, 0.42), ["torch"] * 6, parent=torch_root)
    flame = mesh_object("shelter_torch_flame", [("torch", [(-0.06, 0, 0.86), (0.06, 0, 0.86), (0.06, 0, 1.0), (-0.06, 0, 1.0)],
                                                UV_FULL)], cname, parent=torch_root)
    # door: 1 wide, 2 high, hinged on the X=0 edge, rotated open at first
    door = empty("entrance_door", cname, location=(0.0, -7.92, 0.0))
    dpanel_lo = mesh_object("door_lower", box_quads((0.5, 0, 0.5), (0.5, 0.05, 0.5),
                                                     {"all": ("door_bottom", (0, 0, 1, 1))}), cname, parent=door)
    dpanel_hi = mesh_object("door_upper", box_quads((0.5, 0, 1.5), (0.5, 0.05, 0.5),
                                                     {"all": ("door_top", (0, 0, 1, 1))}), cname, parent=door)
    return beds, furn, table, torch_root, door


def build_dig_cubes():
    cubes = {}
    for (cell, tc, _) in DIG:
        i, j, k = cell
        c = (i + 0.5, j + 0.5, k + 0.5)
        o = mesh_object(f"dig_{i}_{j}_{k}", box_quads(c, (0.499, 0.499, 0.499),
                                                       {"all": ("ground_side", (0, 0, 1, 1))}), "ENVIRONMENT")
        cubes[cell] = (o, tc)
    return cubes


# ----------------------------------------------------------------- characters
def M(p):
    """Three.js model space (x right, y up, z front) -> Blender (x, -z, y)."""
    return (p[0], -p[2], p[1])


def char_model(prefix, skin, over_mat, eye=False):  # skin / over_mat are material keys
    """Returns dict of pivot objects. Skin layout from models.js (classic 64x64, outer layer)."""
    root = empty(f"{prefix}_root", "CHARACTERS", location=(0, 0, 0))
    body = empty(f"{prefix}_body", "CHARACTERS", parent=root, location=(0, 0, 0))
    head = empty(f"{prefix}_head_pivot", "CHARACTERS", parent=root, location=M((0, 1.5, 0)))
    arm_r = empty(f"{prefix}_arm_R_pivot", "CHARACTERS", parent=root, location=M((-0.375, 1.5, 0)))
    arm_l = empty(f"{prefix}_arm_L_pivot", "CHARACTERS", parent=root, location=M((0.375, 1.5, 0)))
    leg_r = empty(f"{prefix}_leg_R_pivot", "CHARACTERS", parent=root, location=M((-0.125, 0.75, 0)))
    leg_l = empty(f"{prefix}_leg_L_pivot", "CHARACTERS", parent=root, location=M((0.125, 0.75, 0)))

    def part(name, piv_obj, piv3, center3, w, h, d, u, v, infl=0.0):
        # base and overlay (classic outer layer) as two meshes
        for layer, (uu, vv, ii) in (("", (u, v, 0.0), ), ):
            pass
        faces = uv_faces(skin, u, v, w, h, d)
        half = ((w + 2 * 0) / 32.0, (h) / 32.0, (d) / 32.0)
        xf = lambda p, pv=piv3: M((p[0] - pv[0], p[1] - pv[1], p[2] - pv[2]))
        mesh_object(f"{prefix}_{name}", box_quads(center3, half, faces, xf=xf), "CHARACTERS", parent=piv_obj)
        ofaces = uv_faces(over_mat, u + 0, v + 0, w, h, d)
        ofaces = {dd: (over_mat, rect) for dd, (_, rect) in ofaces.items()}
        if infl:
            pass
        # overlay uses the second layer rectangle (+32 in v for body/legs, +32 in u for head, etc.)
        return

    # Body (static to root). Three coords: center y=18px.
    def sk(name, pivot3, center3, size, uvpos, piv_obj):
        w, h, d = size
        u, v = uvpos
        base = uv_faces(skin, u, v, w, h, d)
        xf = lambda p, pv=pivot3: M((p[0] - pv[0], p[1] - pv[1], p[2] - pv[2]))
        half = (w / 32.0, h / 32.0, d / 32.0)
        mesh_object(f"{prefix}_{name}", box_quads(center3, half, base, xf=xf), "CHARACTERS", parent=piv_obj)
        # overlay: inflated box with alpha, uv from the second layer
        ov_pos = OVERLAY[(u, v)]
        ov = uv_faces(over_mat, ov_pos[0], ov_pos[1], w, h, d)
        infl = 0.5 / 16 if (u, v) == (0, 0) else 0.25 / 16
        half2 = (half[0] + infl, half[1] + infl, half[2] + infl)
        mesh_object(f"{prefix}_{name}_overlay", box_quads(center3, half2, ov, xf=xf), "CHARACTERS", parent=piv_obj)

    sk("body", (0, 0, 0), (0, 18 / 16, 0), (8, 12, 4), (16, 16), body)
    sk("head", (0, 1.5, 0), (0, 28 / 16, 0), (8, 8, 8), (0, 0), head)
    sk("arm_R", (-0.375, 1.5, 0), (-0.375, 18 / 16, 0), (4, 12, 4), (40, 16), arm_r)
    sk("arm_L", (0.375, 1.5, 0), (0.375, 18 / 16, 0), (4, 12, 4), (32, 48), arm_l)
    sk("leg_R", (-0.125, 0.75, 0), (-0.125, 6 / 16, 0), (4, 12, 4), (0, 16), leg_r)
    sk("leg_L", (0.125, 0.75, 0), (0.125, 6 / 16, 0), (4, 12, 4), (16, 48), leg_l)
    return dict(root=root, body=body, head=head, arm_R=arm_r, arm_L=arm_l, leg_R=leg_r, leg_L=leg_l)


OVERLAY = {(0, 0): (32, 0), (16, 16): (16, 32), (40, 16): (40, 32), (32, 48): (48, 48),
           (0, 16): (0, 32), (16, 48): (0, 48)}


def build_character(prefix, skin_key, over_key, eye=False):
    rig = char_model(prefix, skin_key, over_key)
    if eye:
        # Two emissive eye quads on the head front (-Y in Blender): same placement as scene.js (Episode 1).
        ex = []
        for sx in (-0.125, 0.125):
            c3 = (sx, 0.21875, 0.251)
            p = M(c3)
            pts = [(p[0] - 0.0625, p[1], p[2] - 0.03125), (p[0] + 0.0625, p[1], p[2] - 0.03125),
                   (p[0] + 0.0625, p[1], p[2] + 0.03125), (p[0] - 0.0625, p[1], p[2] + 0.03125)]
            ex.append(("hero_eye", pts, UV_FULL))
        mesh_object(f"{prefix}_eyes", ex, "CHARACTERS", parent=rig["head"])
    return rig


def build_steve_first_person(cam):  # hands only, attached to the camera rig
    # Right and left hands attached to the camera rig. Only arms, no torso.
    pr = empty("steve_fp_arm_R", "STEVE_FIRST_PERSON", parent=cam, location=(0.36, -0.52, -0.48))
    pl = empty("steve_fp_arm_L", "STEVE_FIRST_PERSON", parent=cam, location=(-0.38, -0.5, -0.5))
    for piv, nm, uvpos in ((pr, "R", (40, 16)), (pl, "L", (32, 48))):
        faces = uv_faces("steve_skin", uvpos[0], uvpos[1], 4, 12, 4)
        half = (4 / 32.0 * 0.5, 12 / 32.0 * 0.5, 4 / 32.0 * 0.5)
        half = (2 / 16.0, 6 / 16.0, 2 / 16.0)
        xf = lambda p: (p[0], -p[2], p[1])  # arm hangs from pivot
        mesh_object(f"steve_fp_{nm}", box_quads((0, 0, -0.3), (0.125, 0.375, 0.125), faces), "STEVE_FIRST_PERSON",
                    parent=piv)
    return pr, pl


def pickaxe_object(parent, cname):
    """Extruded 16x16 pickaxe sprite (models.js heldItem), gripped at pixel (2, 14)."""
    img = image("iron_pickaxe.png")
    W, H = img.size
    pix = list(img.pixels)

    def alpha(x, y):  # image rows are bottom-up in Blender
        row = H - 1 - y
        return pix[(row * W + x) * 4 + 3]
    opaque = lambda x, y: 0 <= x < 16 and 0 <= y < 16 and alpha(x, y) > 0.01
    quads = []
    size = 1.0
    gx, gy = 2, 14
    for y in range(16):
        for x in range(16):
            if not opaque(x, y):
                continue
            cx = (x - gx + 0.5) / 16 * size
            cz = -(y - gy + 0.5) / 16 * size
            s = size / 16 / 2
            uvc = ((x + 0.5) / 16, 1 - (y + 0.5) / 16)
            cu = [uvc] * 4
            for d in [(0, 0, 1), (0, 0, -1)]:
                center = (cx, d[2] * 0.5 / 16 * size * 1.0, cz)
                center = (cx, d[2] * (0.5 / 16) * size, cz)
                pts = [(cx - s, center[1], cz - s), (cx + s, center[1], cz - s), (cx + s, center[1], cz + s), (cx - s, center[1], cz + s)]
                quads.append(("pickaxe", pts, cu))
            for dx in (-1, 1):
                if opaque(x + dx, y):
                    continue
                xx = cx + dx * s
                pts = [(xx, -(0.5 / 16) * size, cz - s), (xx, (0.5 / 16) * size, cz - s), (xx, (0.5 / 16) * size, cz + s), (xx, -(0.5 / 16) * size, cz + s)]
                quads.append(("pickaxe", pts, cu))
            for dz in (-1, 1):
                if opaque(x, y + dz):
                    continue
                zz = cz + dz * s
                pts = [(cx - s, -(0.5 / 16) * size, zz), (cx + s, -(0.5 / 16) * size, zz), (cx + s, (0.5 / 16) * size, zz), (cx - s, (0.5 / 16) * size, zz)]
                quads.append(("pickaxe", pts, cu))
    obj = mesh_object("herobrine_pickaxe", quads, cname, parent=parent)
    return obj


def torch_object(parent, cname, name="torch_item"):
    root = empty(name + "_root", cname, parent=parent)
    stick = cube_obj(name + "_stick", cname, (0, 0, 0.3), (0.035, 0.035, 0.3), ["torch"] * 6, parent=root)
    flame = mesh_object(name + "_flame", [("torch", [(-0.05, -0.05, 0.62), (0.05, -0.05, 0.62), (0.05, 0.05, 0.62), (-0.05, 0.05, 0.62)], UV_FULL)], cname, parent=root)
    return root


# ----------------------------------------------------------------- animation
def swing_angle(t, tc):
    """Right arm pitch (about X). Anticipation -> contact -> follow-through -> recovery."""
    a_up, a_hit, a_follow, a_rest = 2.1, -1.15, -1.3, -0.25
    if t < tc - 0.42:
        return a_rest
    if t < tc - 0.10:
        return a_rest + (a_up - a_rest) * smooth((t - (tc - 0.42)) / 0.32)
    if t < tc:
        return a_up + (a_hit - a_up) * smooth((t - (tc - 0.10)) / 0.10)
    if t < tc + 0.12:
        return a_hit + (a_follow - a_hit) * smooth((t - tc) / 0.12)
    if t < tc + 0.40:
        return a_follow + (a_rest - a_follow) * smooth((t - tc - 0.12) / 0.28)
    return a_rest


def hero_stand_pos_for(t):
    """Herobrine root position while digging (stays X=0.5, steps inward per row)."""
    return None


def animate_characters(H, S, hero_eye=True):
    """Herobrine and Steve root motion, gait and digging. Sampled every 2-3 frames, linear."""
    last = None
    phase = 0.0
    prev_pos = None
    frames = list(range(1, END_F + 1, 2))
    if frames[-1] != END_F:
        frames.append(END_F)
    for f in frames:
        t = (f - 1) / FPS
        hx, hy = seg_pos(t, HERO_SEGS)
        # digging stand positions override the path inside the hill
        dig_stand = None
        for cell, tc, sy in DIG:
            pass
        if 55.0 <= t < 75.0:
            # standing Y follows the row being dug
            cur = None
            for cell, tc, sy in DIG:
                if tc - 0.4 <= t:
                    cur = sy
            if cur is not None:
                hy = cur
                hx = 0.5
        if t >= 75.0:
            hx, hy = 0.5, -9.4
        if t >= 75.5 and t < 80:
            hx, hy = 0.5, -9.6
        sx, sy_ = seg_pos(t, STEVE_SEGS)
        # Herobrine walking gait
        if prev_pos is not None:
            d = math.hypot(hx - prev_pos[0], hy - prev_pos[1])
            phase += d / 1.25
        prev_pos = (hx, hy)
        moving = False
        if f >= 2:
            ta = (f - 2) / FPS
            hxb, hyb = seg_pos(ta, HERO_SEGS)
            moving = math.hypot(hx - hxb, hy - hyb) > 1e-3
        face = 0.0
        if moving:
            dx = hx - (seg_pos(t - 0.1, HERO_SEGS)[0])
            dy = hy - (seg_pos(t - 0.1, HERO_SEGS)[1])
            face = math.atan2(dx, -dy)
        key(H["root"], "location", f, (hx, hy, 0.0), 0)
        key(H["root"], "location", f, (hx, hy, 0.0), 1)
        key(H["root"], "location", f, (0.0, 0.0, 0.0), 2)
        key(H["root"], "rotation_euler", f, (0.0, 0.0, face if moving else H.get("_face", 0.0)), 2)
        H["_face"] = face if moving else H.get("_face", 0.0)
        amp = 0.9 if moving else 0.0
        leg = amp * math.sin(2 * math.pi * phase / 1.0)
        key(H["leg_R"], "rotation_euler", f, leg, 0)
        key(H["leg_L"], "rotation_euler", f, -leg, 0)
        # arm swing unless digging
        digging = 55.0 <= t < 75.0
        if digging:
            ang = None
            for cell, tc, sy in DIG:
                if tc - 0.45 <= t <= tc + 0.42:
                    ang = swing_angle(t, tc)
                    break
            if ang is None:
                ang = -0.25
            key(H["arm_R"], "rotation_euler", f, ang, 0)
            key(H["arm_L"], "rotation_euler", f, -0.2, 0)
        else:
            key(H["arm_R"], "rotation_euler", f, -leg * 0.8, 0)
            key(H["arm_L"], "rotation_euler", f, leg * 0.8, 0)
        # Steve (camera root) -- only the camera rig needs values; computed in animate_pov
        if f == 1:
            pass
    linearize(H["root"])
    return


def hero_sleep_pose(H, f):
    """Herobrine lies in bed A (X=-0.5, Y -9..-11)."""
    key(H["root"], "location", f, (-0.5, -9.0, 0.72), 0)
    key(H["root"], "location", f, (-0.5, -9.0, 0.72), 1)
    key(H["root"], "location", f, (-0.5, -9.0, 0.72), 2)


def main():
    clear_scene()
    scene = bpy.context.scene
    for cname in ["ENVIRONMENT", "CHARACTERS", "STEVE_FIRST_PERSON", "PROPS", "LIGHTS", "CAMERAS",
                  "WEATHER_PARTICLES", "AUDIO", "CAPTIONS", "FX_CORRUPTION", "RENDER_HELPERS"]:
        coll(cname)
    build_materials()
    quads, ice = build_world()
    mesh_object("ENV_TERRAIN", quads, "ENVIRONMENT")
    mesh_object("ENV_ICE", ice, "ENVIRONMENT")
    trunk, leaves, trees = build_trees(tree_exclude)
    mesh_object("ENV_TREE_TRUNKS", voxel_quads(trunk, lambda c, d: "spruce_log"), "ENVIRONMENT")
    mesh_object("ENV_TREE_LEAVES", voxel_quads(leaves, lambda c, d: "spruce_leaves"), "ENVIRONMENT")
    build_snowman()
    fire, flames, embers = build_props()
    beds, furn, table, torch_root, door = build_shelter_props()
    dig = build_dig_cubes()
    return dict(fire=fire, flames=flames, embers=embers, beds=beds, furn=furn, table=table,
                torch=torch_root, door=door, dig=dig, trees=trees)


if __name__ == "__main__":
    pass
