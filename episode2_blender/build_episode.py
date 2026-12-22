"""Build the editable, silent Episode 02 Blender master.

The scene is generated from actual meshes, materials, lights, keyframes and
camera animation. The H.264 render contains no audio; the user will add it.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import random
from pathlib import Path

import bpy
from mathutils import Euler, Matrix, Vector
from PIL import Image, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
PROJECT = Path(__file__).resolve().parent
TEXTURES = ROOT / "textures"
OUTPUT_DIR = Path(os.environ.get("EP02_OUTPUT_DIR", str(PROJECT / "build")))
FPS = 60
FRAME_END = 12600
WIDTH, HEIGHT = 1080, 1920
OVERLAY_REFERENCE_LENS = 20.0
CAMERA_LENS_KEYS = ((1,24.0),(900,24.0),(1200,20.0),(FRAME_END,20.0))
CAPTION_POSITIONS = {
    # The storm cues sit in a higher, deliberately clear band after the camera
    # pull-back; dialogue text and timing remain untouched draft material.
    "We build a little shelter, just until the storm passes.": "top_safe",
    "Right. Sounds easy.": "top_safe",
    "Did you hear that?": "top",
    "Stay here.": "top",
}

COLLECTIONS = {}
COLLECTION_ORDER = (
    "ENVIRONMENT",
    "CHARACTERS",
    "STEVE_FIRST_PERSON",
    "PROPS",
    "LIGHTS",
    "CAMERAS",
    "WEATHER_PARTICLES",
    "CAPTIONS",
    "FX_CORRUPTION",
    "RENDER_HELPERS",
)

# Caption timing is kept in one source of truth for both the burned-in cards
# and the handoff SRT/cue sheet. All audio is intentionally omitted.
def read_srt(path: Path):
    raw = path.read_text(encoding="utf-8").strip()
    cues = []
    for block in raw.split("\n\n"):
        lines = block.splitlines()
        if len(lines) < 3 or "-->" not in lines[1]:
            continue
        left, right = [part.strip() for part in lines[1].split("-->", 1)]
        def seconds(value):
            h, m, rest = value.replace(",", ".").split(":")
            return int(h) * 3600 + int(m) * 60 + float(rest)
        cues.append((int(lines[0]), seconds(left), seconds(right), " ".join(lines[2:])))
    return cues


def frame_at(seconds: float) -> int:
    return max(1, round(seconds * FPS) + 1)


def create_scene_collections(scene):
    """Create named, top-level collections matching the production stages."""
    global COLLECTIONS
    COLLECTIONS = {}
    for name in COLLECTION_ORDER:
        collection = bpy.data.collections.new(name)
        scene.collection.children.link(collection)
        COLLECTIONS[name] = collection


def collection_for(obj):
    if obj.type == "LIGHT":
        return "LIGHTS"
    if obj.type == "CAMERA":
        return "CAMERAS"
    name = obj.name.lower()
    if "caption" in name or "title card" in name:
        return "CAPTIONS"
    if "corruption" in name or "reflection ripple" in name or ("reflection" in name and "distortion" in name):
        return "FX_CORRUPTION"
    if "snow particle" in name or "storm flake" in name:
        return "WEATHER_PARTICLES"
    if "herobrine" in name:
        return "CHARACTERS"
    if "steve" in name or "pov" in name or "pickaxe" in name:
        return "STEVE_FIRST_PERSON"
    if any(word in name for word in ("shelter", "door", "bed", "furnace", "crafting", "interior")):
        return "PROPS"
    return "ENVIRONMENT"


def link_object(obj, collection=None):
    target = collection or COLLECTIONS.get(collection_for(obj)) or bpy.context.scene.collection
    target.objects.link(obj)
    return obj


def empty(name: str, parent=None, location=(0, 0, 0)):
    obj = bpy.data.objects.new(name, None)
    link_object(obj)
    if parent is not None:
        obj.parent = parent
    obj.location = location
    obj.empty_display_type = "PLAIN_AXES"
    obj.empty_display_size = 0.12
    return obj


def _shader_output(mat):
    nodes = mat.node_tree.nodes
    out = nodes.new("ShaderNodeOutputMaterial")
    out.location = (520, 20)
    return out


def image_material(name: str, filename: str, *, roughness=0.82, tint=(1, 1, 1, 1),
                   alpha=False, emission=0.0, coordinates="Generated", metallic=0.0,
                   ior=None, specular=0.5):
    path = TEXTURES / filename
    if not path.is_file():
        raise FileNotFoundError(f"Required Episode 1 texture missing: {path}")
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = tint
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    nodes.clear()
    out = _shader_output(mat)
    tex = nodes.new("ShaderNodeTexImage")
    tex.location = (-620, 50)
    tex.image = bpy.data.images.load(str(path), check_existing=True)
    tex.image.colorspace_settings.name = "sRGB"
    tex.interpolation = "Closest"
    tex.extension = "REPEAT"
    tc = nodes.new("ShaderNodeTexCoord")
    tc.location = (-850, 50)
    mat.node_tree.links.new(tc.outputs[coordinates], tex.inputs["Vector"])
    principled = nodes.new("ShaderNodeBsdfPrincipled")
    principled.location = (-120, 80)
    if tuple(tint[:3]) != (1,1,1):
        multiply = nodes.new("ShaderNodeMixRGB")
        multiply.blend_type = "MULTIPLY"
        multiply.inputs[0].default_value = 1.0
        multiply.inputs[2].default_value = tint
        multiply.location = (-360, 80)
        mat.node_tree.links.new(tex.outputs["Color"], multiply.inputs[1])
        mat.node_tree.links.new(multiply.outputs[0], principled.inputs["Base Color"])
    else:
        mat.node_tree.links.new(tex.outputs["Color"], principled.inputs["Base Color"])
    principled.inputs["Roughness"].default_value = roughness
    if "Metallic" in principled.inputs:
        principled.inputs["Metallic"].default_value = metallic
    if "IOR" in principled.inputs and ior is not None:
        principled.inputs["IOR"].default_value = ior
    if "Specular IOR Level" in principled.inputs:
        principled.inputs["Specular IOR Level"].default_value = specular
    elif "Specular" in principled.inputs:
        principled.inputs["Specular"].default_value = specular
    if "Emission Color" in principled.inputs and emission:
        mat.node_tree.links.new(tex.outputs["Color"], principled.inputs["Emission Color"])
        principled.inputs["Emission Strength"].default_value = emission
    if alpha:
        transparent = nodes.new("ShaderNodeBsdfTransparent")
        transparent.location = (-100, -140)
        mix = nodes.new("ShaderNodeMixShader")
        mix.location = (240, 20)
        mat.node_tree.links.new(tex.outputs["Alpha"], mix.inputs[0])
        mat.node_tree.links.new(transparent.outputs[0], mix.inputs[1])
        mat.node_tree.links.new(principled.outputs[0], mix.inputs[2])
        mat.node_tree.links.new(mix.outputs[0], out.inputs["Surface"])
        if hasattr(mat, "surface_render_method"):
            mat.surface_render_method = "DITHERED"
    else:
        mat.node_tree.links.new(principled.outputs[0], out.inputs["Surface"])
    return mat


def solid_material(name: str, color, *, roughness=0.82, emission=0.0, alpha=1.0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color[:3], alpha)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    nodes.clear()
    out = _shader_output(mat)
    if alpha < 0.999:
        transparent = nodes.new("ShaderNodeBsdfTransparent")
        shader = nodes.new("ShaderNodeBsdfPrincipled")
        shader.inputs["Base Color"].default_value = (*color[:3], 1)
        shader.inputs["Roughness"].default_value = roughness
        shader.inputs["Alpha"].default_value = alpha
        if emission and "Emission Color" in shader.inputs:
            shader.inputs["Emission Color"].default_value = (*color[:3], 1)
            shader.inputs["Emission Strength"].default_value = emission
        mix = nodes.new("ShaderNodeMixShader")
        mix.inputs[0].default_value = alpha
        mat.node_tree.links.new(transparent.outputs[0], mix.inputs[1])
        mat.node_tree.links.new(shader.outputs[0], mix.inputs[2])
        mat.node_tree.links.new(mix.outputs[0], out.inputs["Surface"])
    else:
        shader = nodes.new("ShaderNodeBsdfPrincipled")
        shader.inputs["Base Color"].default_value = (*color[:3], 1)
        shader.inputs["Roughness"].default_value = roughness
        if emission and "Emission Color" in shader.inputs:
            shader.inputs["Emission Color"].default_value = (*color[:3], 1)
            shader.inputs["Emission Strength"].default_value = emission
        mat.node_tree.links.new(shader.outputs[0], out.inputs["Surface"])
    return mat


def cube_mesh(name: str, size, *, material=None, parent=None, location=(0, 0, 0), rotation=(0, 0, 0), collection=None, tile_uv=False, uv_offset=(0.0,0.0)):
    sx, sy, sz = [float(v) for v in size]
    verts = [
        (-sx/2, -sy/2, -sz/2), (sx/2, -sy/2, -sz/2),
        (sx/2, sy/2, -sz/2), (-sx/2, sy/2, -sz/2),
        (-sx/2, -sy/2, sz/2), (sx/2, -sy/2, sz/2),
        (sx/2, sy/2, sz/2), (-sx/2, sy/2, sz/2),
    ]
    faces = [(0,1,5,4), (2,3,7,6), (1,2,6,5), (3,0,4,7), (4,5,6,7), (0,3,2,1)]
    mesh = bpy.data.meshes.new(name + "Mesh")
    mesh.from_pydata(verts, [], faces)
    mesh.update()
    if tile_uv:
        # Minecraft block textures repeat once per world block instead of
        # stretching a 16x16 atlas across the full tree crown or trunk.
        uv_layer = mesh.uv_layers.new(name="Per-block repeating texture UV")
        axes = ((0,2),(0,2),(1,2),(1,2),(0,1),(0,1))
        dimensions = (sx,sy,sz)
        for poly, (u_axis,v_axis) in zip(mesh.polygons, axes):
            for loop_index in poly.loop_indices:
                co = mesh.vertices[mesh.loops[loop_index].vertex_index].co
                uv_layer.data[loop_index].uv = (
                    float(co[u_axis]) + dimensions[u_axis]/2 + uv_offset[0],
                    float(co[v_axis]) + dimensions[v_axis]/2 + uv_offset[1],
                )
    obj = bpy.data.objects.new(name, mesh)
    link_object(obj, collection)
    if parent is not None:
        obj.parent = parent
    obj.location = location
    obj.rotation_euler = rotation
    if material:
        obj.data.materials.append(material)
    for poly in obj.data.polygons:
        poly.use_smooth = False
    return obj


def skin_box(name, material, parent, location, uv_origin, pixel_size, inflate=0.0):
    """Classic 64x64 Minecraft skin cuboid; UV layout mirrors models.js."""
    u0, v0 = uv_origin
    wp, hp, dp = pixel_size
    sx, sy, sz = wp/16 + 2*inflate, dp/16 + 2*inflate, hp/16 + 2*inflate
    verts = [
        (-sx/2, -sy/2, -sz/2), (sx/2, -sy/2, -sz/2),
        (sx/2, sy/2, -sz/2), (-sx/2, sy/2, -sz/2),
        (-sx/2, -sy/2, sz/2), (sx/2, -sy/2, sz/2),
        (sx/2, sy/2, sz/2), (-sx/2, sy/2, sz/2),
    ]
    face_specs = [
        ((0,1,5,4), (u0+dp, v0+dp, wp, hp), 0, -sx/2, sx/2, 2, -sz/2, sz/2, True),
        ((2,3,7,6), (u0+2*dp+wp, v0+dp, wp, hp), 0, sx/2, -sx/2, 2, -sz/2, sz/2, True),
        ((1,2,6,5), (u0+dp+wp, v0+dp, dp, hp), 1, -sy/2, sy/2, 2, -sz/2, sz/2, True),
        ((3,0,4,7), (u0, v0+dp, dp, hp), 1, sy/2, -sy/2, 2, -sz/2, sz/2, True),
        ((4,5,6,7), (u0+dp, v0, wp, dp), 0, -sx/2, sx/2, 1, -sy/2, sy/2, False),
        ((0,3,2,1), (u0+dp+wp, v0+dp, wp, -dp), 0, -sx/2, sx/2, 1, -sy/2, sy/2, False),
    ]
    mesh = bpy.data.meshes.new(name + "Mesh")
    mesh.from_pydata(verts, [], [spec[0] for spec in face_specs])
    mesh.update()
    uv_layer = mesh.uv_layers.new(name="Minecraft 64x64 Skin UV")
    for poly, spec in zip(mesh.polygons, face_specs):
        _, rect, u_axis, u_min, u_max, v_axis, v_min, v_max, reverse_v = spec
        ru, rv, rw, rh = rect
        for loop_index in poly.loop_indices:
            vertex = mesh.vertices[mesh.loops[loop_index].vertex_index].co
            tu = (float(vertex[u_axis]) - u_min) / (u_max - u_min)
            tv = (float(vertex[v_axis]) - v_min) / (v_max - v_min)
            if reverse_v:
                tv = 1.0 - tv
            px = ru + tu * rw
            py = rv + tv * rh
            uv_layer.data[loop_index].uv = (px / 64.0, 1.0 - py / 64.0)
    obj = bpy.data.objects.new(name, mesh)
    link_object(obj)
    obj.parent = parent
    obj.location = location
    obj.data.materials.append(material)
    return obj


def add_skin_part(parent, skin_material, origin, dims, loc, outer_origin=None, name="Skin Part"):
    base = skin_box(name, skin_material, parent, loc, origin, dims)
    if outer_origin is not None:
        overlay_mat = skin_material.copy()
        overlay_mat.name = name + " outer layer material"
        # The packed image retains its alpha; the transparent shader in the
        # material makes only the outer hat/sleeve/jacket pixels visible.
        skin_box(name + " outer layer", overlay_mat, parent, loc, outer_origin, dims, inflate=0.012)
    return base


def set_key(obj, frame, *, location=None, rotation=None, scale=None):
    if location is not None:
        obj.location = location
        obj.keyframe_insert(data_path="location", frame=frame)
    if rotation is not None:
        obj.rotation_euler = rotation
        obj.keyframe_insert(data_path="rotation_euler", frame=frame)
    if scale is not None:
        obj.scale = scale
        obj.keyframe_insert(data_path="scale", frame=frame)


def action_curves(obj):
    action = getattr(getattr(obj, "animation_data", None), "action", None)
    if action is None:
        return []
    curves = []
    try:
        curves.extend(list(action.fcurves))
    except Exception:
        pass
    if not curves:
        for layer in getattr(action, "layers", []):
            for strip in getattr(layer, "strips", []):
                slot = getattr(obj.animation_data, "action_slot", None)
                try:
                    bag = strip.channelbag(slot)
                except Exception:
                    bag = None
                if bag:
                    curves.extend(list(bag.fcurves))
    return curves


def smooth_animation(obj):
    for curve in action_curves(obj):
        for point in curve.keyframe_points:
            if curve.data_path == "hide_render":
                point.interpolation = "CONSTANT"
            else:
                point.interpolation = "BEZIER"
                point.handle_left_type = "AUTO_CLAMPED"
                point.handle_right_type = "AUTO_CLAMPED"
        curve.update()


def constant_visibility(obj):
    for curve in action_curves(obj):
        if curve.data_path == "hide_render":
            for point in curve.keyframe_points:
                point.interpolation = "CONSTANT"
            curve.update()


def animate_visibility(obj, start_frame: int, end_frame: int, *, visible=True):
    hidden = not visible
    obj.hide_render = True
    obj.keyframe_insert(data_path="hide_render", frame=max(1, start_frame-1))
    obj.hide_render = hidden
    obj.keyframe_insert(data_path="hide_render", frame=start_frame)
    obj.hide_render = hidden
    obj.keyframe_insert(data_path="hide_render", frame=end_frame)
    obj.hide_render = True
    obj.keyframe_insert(data_path="hide_render", frame=end_frame+1)
    constant_visibility(obj)


def visibility_spans(obj, spans):
    """Show an object only in the requested inclusive frame intervals."""
    obj.hide_render = True
    obj.keyframe_insert(data_path="hide_render", frame=1)
    for start, end in spans:
        if start > 1:
            obj.hide_render = True
            obj.keyframe_insert(data_path="hide_render", frame=start-1)
        obj.hide_render = False
        obj.keyframe_insert(data_path="hide_render", frame=start)
        obj.hide_render = False
        obj.keyframe_insert(data_path="hide_render", frame=end)
        obj.hide_render = True
        obj.keyframe_insert(data_path="hide_render", frame=end+1)
    constant_visibility(obj)


def visibility_spans_recursive(obj, spans):
    """Apply render visibility to an object and every mesh/light child."""
    visibility_spans(obj, spans)
    for child in obj.children_recursive:
        visibility_spans(child, spans)


def add_area_light(name, location, target, energy, color, size, *, light_type="AREA"):
    data = bpy.data.lights.new(name, light_type)
    data.energy = energy
    data.color = color[:3]
    if light_type == "AREA":
        data.shape = "DISK"
        data.size = size
    elif light_type == "POINT":
        data.shadow_soft_size = size
    obj = bpy.data.objects.new(name, data)
    link_object(obj)
    obj.location = location
    obj.rotation_euler = (Vector(target)-obj.location).to_track_quat("-Z", "Y").to_euler()
    return obj


def add_plane(name, location, size, material, *, parent=None, rotation=(0,0,0)):
    sx, sy = size
    verts = [(-sx/2,-sy/2,0), (sx/2,-sy/2,0), (sx/2,sy/2,0), (-sx/2,sy/2,0)]
    mesh = bpy.data.meshes.new(name + "Mesh")
    mesh.from_pydata(verts, [], [(0,1,2,3)])
    mesh.update()
    uv = mesh.uv_layers.new(name="UVMap")
    for loop in mesh.loops:
        co = mesh.vertices[loop.vertex_index].co
        uv.data[loop.index].uv = ((co.x/sx)+0.5, (co.y/sy)+0.5)
    obj = bpy.data.objects.new(name, mesh)
    link_object(obj)
    if parent is not None:
        obj.parent = parent
    obj.location = location
    obj.rotation_euler = rotation
    obj.data.materials.append(material)
    return obj


def create_ground_and_forest(mats):
    # Tile the Episode 1 ground atlas once per block instead of stretching a
    # single generated-coordinate texture over a 100 m plane.
    ground = add_plane("Continuous Episode 1-textured snow field", (0,17,-.04), (100,100), mats["snow_ground"])
    uv_layer = ground.data.uv_layers.active
    for loop in ground.data.loops:
        co = ground.data.vertices[loop.vertex_index].co
        uv_layer.data[loop.index].uv = (co.x+50,co.y+50)
    patch_positions = [(-4,0), (4,1), (-5,7), (5,9), (-7,14), (7,16), (-6,23), (7,27), (-5,34), (6,38)]
    for i, (x,y) in enumerate(patch_positions):
        cube_mesh(f"Snow drift {i:02d}", (2.8, 2.4, .18), material=mats["snow"], location=(x,y,.02))
    # Stable route-side positions retain the same geography, with small
    # deterministic offsets so the forest does not read as mirrored rows.
    positions = [
        (-6,-3), (7,-2), (-8,3), (8,5), (-7,10), (7,11), (-8,18), (9,19),
        (-7,25), (8,27), (-8,32), (8,35), (-6,41), (7,44), (-12,8), (12,10),
        (-12,19), (13,22), (-12,30), (12,32), (-10,40), (11,42), (-4,46), (5,48),
        (-3.25,29.5), (3.25,29.5),
    ]
    # Uneven branch whorls keep recognizable Minecraft spruce silhouettes
    # without giving every tree the same six horizontal stripes.
    tier_profiles = (
        (2.90,2.20,2.55,1.85,2.15,1.25,1.50),
        (2.65,2.45,2.75,1.90,2.25,1.40,.95),
        (3.05,2.35,2.65,2.00,1.75,1.55,1.05),
        (2.80,2.15,2.50,2.10,2.00,1.25,.90),
    )
    # The source leaf atlas is a 16x16 grayscale texture. Use restrained green
    # tints, per-block UV tiling and a deterministic texture phase per bough;
    # repeated UV origins made every branch line up like a banded barcode.
    foliage_variants = []
    for variant_index, tint in enumerate(((.28,.65,.22,1),(.34,.74,.25,1),(.39,.79,.29,1),(.31,.70,.24,1))):
        foliage = mats["spruce"].copy()
        foliage.name = f"Episode 1 spruce foliage variation {variant_index+1}"
        tint_node = next((node for node in foliage.node_tree.nodes if node.bl_idname == "ShaderNodeMixRGB"),None)
        if tint_node:
            tint_node.inputs[2].default_value = tint
        foliage.diffuse_color = tint
        foliage_variants.append(foliage)
    for idx, (base_x,base_y) in enumerate(positions):
        tree_rng = random.Random(8100+idx)
        x = base_x + tree_rng.uniform(-.82,.82)
        y = base_y + tree_rng.uniform(-.95,.95)
        crown_scale = tree_rng.uniform(.84,1.18)
        tier_widths = tree_rng.choice(tier_profiles)
        first_tier_z = tree_rng.uniform(1.62,2.02)
        tier_step = tree_rng.uniform(.56,.73)
        trunk_height = first_tier_z + tier_step*(len(tier_widths)-1)
        cube_mesh(f"Spruce trunk {idx:02d}", (.55,.55,trunk_height), material=mats["bark"],
                  location=(x,y,trunk_height/2-.02), tile_uv=True)
        for level, base_width in enumerate(tier_widths):
            width = base_width*crown_scale*tree_rng.uniform(.84,1.16)
            depth = width*tree_rng.uniform(.70,.99)
            thickness = tree_rng.uniform(.46,.68)
            z = first_tier_z + level*tier_step + tree_rng.uniform(-.13,.13)
            offset_x = tree_rng.uniform(-.25,.25)
            offset_y = tree_rng.uniform(-.22,.22)
            rotation = tree_rng.uniform(-.13,.13)
            uv_offset = (tree_rng.random(),tree_rng.random())
            cube_mesh(f"Spruce bough tier {idx:02d}-{level:02d}",
                      (width,depth,thickness), material=foliage_variants[(idx+level)%len(foliage_variants)],
                      location=(x+offset_x,y+offset_y,z), rotation=(0,0,rotation),
                      tile_uv=True, uv_offset=uv_offset)
            # A few lopsided branch tips break the continuous shelf silhouette.
            if level in (1,3,5) and tree_rng.random() < .72:
                branch_count = 1 + int(tree_rng.random() < .22)
                for branch_index in range(branch_count):
                    angle = tree_rng.uniform(0,2*math.pi)
                    reach = width*tree_rng.uniform(.28,.46)
                    branch_width = tree_rng.uniform(.55,.92)
                    branch_depth = branch_width*tree_rng.uniform(.72,1.08)
                    branch_height = tree_rng.uniform(.38,.62)
                    cube_mesh(f"Spruce bough tip {idx:02d}-{level:02d}-{branch_index:02d}",
                              (branch_width,branch_depth,branch_height),
                              material=foliage_variants[tree_rng.randrange(len(foliage_variants))],
                              location=(x+offset_x+math.cos(angle)*reach,
                                        y+offset_y+math.sin(angle)*reach,
                                        z+tree_rng.uniform(-.12,.12)),
                              rotation=(0,0,angle+tree_rng.uniform(-.16,.16)),
                              tile_uv=True, uv_offset=(tree_rng.random(),tree_rng.random()))
            # Sparse irregular snow patches break up the crown without turning
            # every tier into the same white-edged slab.
            if level < len(tier_widths)-1 and tree_rng.random() < .46:
                patch_count = 1 + int(tree_rng.random() < .25)
                for patch_index in range(patch_count):
                    side = tree_rng.choice((-1,1))
                    patch = tree_rng.uniform(.34,.54)
                    cube_mesh(f"Spruce snow patch {idx:02d}-{level:02d}-{patch_index:02d}",
                              (patch,patch,.065), material=mats["snow"],
                              location=(x+offset_x+side*width*.24,
                                        y+offset_y-side*depth*.20,z+thickness/2+.026))


def create_campfire(mats):
    x, y = -3.0, 14.0
    cube_mesh("Campfire log 1", (.32,1.15,.25), material=mats["log"], location=(x,y,.19), rotation=(0,0,.38))
    cube_mesh("Campfire log 2", (.32,1.15,.25), material=mats["log"], location=(x,y,.22), rotation=(0,0,-.38))
    # Blocky layered flame, using a transparent pixel sprite and emissive core.
    flame_mat = mats["flame"]
    for idx, (dx, dz, sx, sz) in enumerate(((-.13,.58,.42,.70),(.10,.63,.38,.78),(0,.78,.25,.92))):
        plane = add_plane(f"Campfire flame sprite {idx}", (x+dx,y-.04,.05+dz), (sx,sz), flame_mat, rotation=(math.pi/2,0,0))
        plane.rotation_euler.z = .12*idx
        for frame in range(1501,3001,12):
            flicker = 1.0 + .07*math.sin(frame*.11+idx) + .035*math.sin(frame*.29+idx*2)
            plane.scale = (flicker, flicker, 1)
            plane.keyframe_insert(data_path="scale", frame=frame)
    firelight = add_area_light("Campfire practical glow", (x,y-.25,1.0), (x,y+1,0), 95, (1.0,.31,.08), .8, light_type="POINT")
    for frame in range(1501,3001,10):
        firelight.data.energy = 82 + 11*math.sin(frame*.17) + 5*math.sin(frame*.39)
        firelight.data.keyframe_insert(data_path="energy", frame=frame)
    return firelight


def santa_accessory_box(name, material, parent, center, dimensions, face_uvs):
    """Build one textured OptiFine hat cube with a per-face UV map."""
    sx, sy, sz = dimensions
    verts = [
        (-sx/2,-sy/2,-sz/2),(sx/2,-sy/2,-sz/2),
        (sx/2,sy/2,-sz/2),(-sx/2,sy/2,-sz/2),
        (-sx/2,-sy/2,sz/2),(sx/2,-sy/2,sz/2),
        (sx/2,sy/2,sz/2),(-sx/2,sy/2,sz/2),
    ]
    face_specs = (
        ((0,1,5,4),"south",0,2), ((2,3,7,6),"north",0,2),
        ((1,2,6,5),"east",1,2), ((3,0,4,7),"west",1,2),
        ((4,5,6,7),"up",0,1), ((0,3,2,1),"down",0,1),
    )
    mesh = bpy.data.meshes.new(name + "Mesh")
    mesh.from_pydata(verts, [], [spec[0] for spec in face_specs])
    mesh.update()
    uv_layer = mesh.uv_layers.new(name="Episode 1 Santa accessory UV")
    sizes = (sx,sy,sz)
    for poly, spec in zip(mesh.polygons, face_specs):
        _, side, u_axis, v_axis = spec
        rect = face_uvs.get(side)
        if rect is None:
            continue
        u0,v0,u1,v1 = [float(value) for value in rect]
        for loop_index in poly.loop_indices:
            vertex = mesh.vertices[mesh.loops[loop_index].vertex_index].co
            tu = (float(vertex[u_axis]) + sizes[u_axis]/2) / sizes[u_axis]
            tv = (float(vertex[v_axis]) + sizes[v_axis]/2) / sizes[v_axis]
            if side in {"north","south","east","west"}:
                tv = 1.0 - tv
            px = u0 + tu*(u1-u0)
            py = v0 + tv*(v1-v0)
            uv_layer.data[loop_index].uv = (px/64.0, 1.0-py/32.0)
    obj = bpy.data.objects.new(name, mesh)
    link_object(obj)
    obj.parent = parent
    obj.location = center
    obj.data.materials.append(material)
    return obj


def create_episode1_santa_hat(parent, name, mats, location=(0,0,0), scale=1.0, *, tilt_scale=1.0, vertical_offset=0.0):
    """Port the original Episode 1 hat, with optional fit correction for heads."""
    model_data = json.loads((TEXTURES/"santa.json").read_text(encoding="utf-8"))
    model = model_data["models"][0]
    tx,ty,tz = model.get("translate",(0,0,0))
    hat = empty(f"{name} Episode 1 Santa hat", parent=parent,
                location=(location[0]+tx/16, location[1], location[2]-ty/16+tz/16+vertical_offset))
    hat.rotation_euler.z = math.pi
    hat.scale = (scale,scale,scale)
    basis = Matrix.Rotation(math.pi/2,3,"X")
    for part_index, part in enumerate(model.get("submodels",())):
        joint = empty(f"{name} Santa hat section {part_index+1:02d}", parent=hat)
        rx,ry,rz = part.get("rotate",(0,0,0))
        if tilt_scale != 1.0:
            # Damp the original bent-tip angles without changing their axis or
            # flipping 350-degree values into a large positive rotation.
            def damp_angle(degrees):
                signed = (float(degrees)+180.0)%360.0-180.0
                return signed*tilt_scale
            rx,ry,rz = (damp_angle(value) for value in (rx,ry,rz))
        rotation_three = Euler((math.radians(rx),math.radians(-ry),math.radians(-rz)),"ZYX").to_matrix()
        rotation_blender = basis @ rotation_three @ basis.transposed()
        joint.rotation_mode = "QUATERNION"
        joint.rotation_quaternion = rotation_blender.to_quaternion()
        for box_index, box in enumerate(part.get("boxes",())):
            x,y,z,w,h,d = [float(value) for value in box["coordinates"]]
            face_uvs = {
                side: box["uv"+side.capitalize()]
                for side in ("north","south","east","west","up","down")
                if "uv"+side.capitalize() in box
            }
            center = ((x+w/2)/16, -(z+d/2)/16, -(y+h/2)/16)
            dimensions = (w/16,d/16,h/16)
            santa_accessory_box(
                f"{name} Santa hat box {part_index+1:02d}-{box_index+1:02d}",
                mats["santa_skin"],joint,center,dimensions,face_uvs,
            )
    return hat


def create_snowman(mats):
    root = empty("Snowman root", location=(3.4,17.8,0))
    skin = mats["snow_golem_skin"]
    # Actual 64x64 Snow Golem skin, matching the project resource pack.
    add_skin_part(root, skin, (0,36), (12,12,12), (0,0,.375), name="Snowman base")
    add_skin_part(root, skin, (0,16), (10,10,10), (0,0,1.05), name="Snowman torso")
    add_skin_part(root, skin, (0,0), (8,8,8), (0,0,1.68), name="Snowman head", outer_origin=(32,0))
    cube_mesh("Snowman carrot nose", (.10,.30,.10), material=mats["carrot"], parent=root, location=(0,-.30,1.70))
    for side in (-1,1):
        cube_mesh(f"Snowman twig arm {side}", (.70,.08,.08), material=mats["bark"], parent=root, location=(.65*side,0,1.12), rotation=(0,0,.18*side), tile_uv=True)
    create_episode1_santa_hat(root, "Snowman", mats, location=(0,0,1.71), scale=1.12)
    return root


def create_lake_and_corruption(mats):
    lake = cube_mesh("Frozen lake slab", (11,8,.16), material=mats["ice"], location=(4.7,22.5,-.02))
    lake.name = "Episode 1-textured reflective frozen lake"
    water = cube_mesh("Subtle deep-water edge", (11,8,.08), material=mats["water"], location=(4.7,22.5,-.13))
    water.name = "Water under the lake ice"

    # The reflected scene comes from Cycles' actual reflection rays on the
    # glossy ice. These fixed, shallow pixel fissures create a restrained
    # parallax-like corruption cue in Steve's lake view; they are not eyes,
    # a second character, or a screen-space overlay, and never slide around.
    segments = (
        (3.86,21.18,.82,.042,.18),
        (4.30,21.31,.48,.038,.72),
        (4.54,21.49,.36,.038,-.62),
        (4.72,21.64,.30,.035,.26),
        (4.97,21.69,.27,.034,-.78),
        (4.34,21.02,.31,.032,-.44),
    )
    cue = []
    for index, (x,y,w,h,angle) in enumerate(segments, start=1):
        ob = cube_mesh(
            f"Steve lake-reflection distortion pixel {index:02d}",
            (w,h,.008), material=mats["corruption"], location=(x,y,.064),
            rotation=(0,0,angle),
        )
        visibility_spans(ob, [(3190,3650)])
        cue.append(ob)
    return lake, cue


def create_storm(mats):
    rng = random.Random(2357)
    flakes = []

    # A light, steady snowfall is present from the walk through the lake beat.
    # Each flake moves diagonally with the same prevailing wind direction.
    for i in range(112):
        x, y, z = rng.uniform(-9,9), rng.uniform(-4,28), rng.uniform(2,8)
        size = rng.uniform(.010,.023)
        flake = cube_mesh(
            f"Light snow particle {i:03d}", (size,size,size),
            material=mats["flake"], location=(x,y,z),
        )
        animate_visibility(flake, 1, 4500)
        flake.location = (x,y,z)
        flake.keyframe_insert(data_path="location", frame=1)
        flake.location = (x-1.5,y-.8,z-4.5)
        flake.keyframe_insert(data_path="location", frame=4500)
        smooth_animation(flake)
        flakes.append(flake)

    # The storm ramps up over the lake/forest transition. Particles are kept
    # outside the planned shelter volume (front wall at y=32) so no snow can
    # drift through the closed interior during the later shots.
    for i in range(160):
        x, y, z = rng.uniform(-9,9), rng.uniform(19,30.9), rng.uniform(1,8)
        size = rng.uniform(.012,.028)
        start = rng.randint(3900,4550)
        end = 8650
        flake = cube_mesh(
            f"Storm flake {i:03d}", (size,size,size),
            material=mats["flake"], location=(x,y,z),
        )
        visibility_spans(flake, [(start,end)])
        flake.location = (x,y,z)
        flake.keyframe_insert(data_path="location", frame=start)
        flake.location = (x-3.0,y-.8,z-5.5)
        flake.keyframe_insert(data_path="location", frame=end)
        smooth_animation(flake)
        flakes.append(flake)
    return flakes


def create_shelter(mats):
    """Build the hillside shelter as ordered, individually animated blocks."""
    parts = []
    front_y = 32.0
    block_index = 0

    # The hill face is present before the brothers arrive. Steve's camera-held
    # pickaxe then removes six doorway blocks exactly at the swing contacts.
    dig_contacts = {
        (0,1.5): 6140,
        (0,.5): 6280,
        (-1,.5): 6440,
        (1,.5): 6620,
        (-1,1.5): 6920,
        (1,1.5): 7140,
    }
    for z_level in (.5,1.5,2.5):
        for x in (-2,-1,0,1,2):
            face = cube_mesh(
                f"Undug snow hillside face block x{x} z{z_level}",
                (1,.28,1), material=mats["snow"],
                location=(x,front_y-.22,z_level),
            )
            contact = dig_contacts.get((x,z_level))
            if contact is not None:
                face.hide_render = False
                face.keyframe_insert(data_path="hide_render", frame=1)
                face.hide_render = False
                face.keyframe_insert(data_path="hide_render", frame=contact-1)
                face.hide_render = True
                face.keyframe_insert(data_path="hide_render", frame=contact)
                constant_visibility(face)

    def install(name, size, loc, material, rank):
        nonlocal block_index
        obj = cube_mesh(name, size, material=material, location=loc)
        start = min(8560, 6040 + rank*65 + (block_index % 5)*4)
        target = Vector(loc)
        # A short, visible handoff from the near-side work area to the final
        # grid position makes the build read as placement, not a set popping in.
        source = target + Vector((-.52,-.42,.12))
        obj.hide_render = True
        obj.keyframe_insert(data_path="hide_render", frame=max(1,start-1))
        obj.location = source
        obj.keyframe_insert(data_path="location", frame=start)
        obj.hide_render = False
        obj.keyframe_insert(data_path="hide_render", frame=start)
        obj.location = target
        obj.keyframe_insert(data_path="location", frame=start+15)
        obj.location = target
        obj.keyframe_insert(data_path="location", frame=FRAME_END)
        obj.hide_render = False
        obj.keyframe_insert(data_path="hide_render", frame=FRAME_END)
        obj.hide_render = True
        obj.keyframe_insert(data_path="hide_render", frame=FRAME_END+1)
        constant_visibility(obj)
        smooth_animation(obj)
        parts.append((obj, start, loc))
        block_index += 1
        return obj
    # Low stone foundation / floor appears first.
    for x in (-2,-1,0,1,2):
        for y in (32.5,33.5,34.5,35.5,36.5,37.5):
            install("Shelter stone floor block", (1,.95,.16), (x,y,.02), mats["stone"], 0)
    # Exterior walls with a two-block entrance kept open in the center.
    for z_level in (.5,1.5,2.5):
        rank = 4 + int(z_level*2)
        for x in (-2,-1,0,1,2):
            if z_level <= 1.5 and x in (-1,0,1):
                continue
            install("Shelter front wall block", (1,.32,1), (x,front_y,z_level), mats["planks"], rank)
        for y in (32.5,33.5,34.5,35.5,36.5,37.5):
            install("Shelter left wall block", (.34,1,1), (-2.5,y,z_level), mats["stone"], rank+2)
            install("Shelter right wall block", (.34,1,1), (2.5,y,z_level), mats["stone"], rank+2)
        for x in (-2,-1,0,1,2):
            install("Shelter rear wall block", (1,.34,1), (x,37.5,z_level), mats["planks"], rank+3)
    # The roof is laid from the back toward the entrance, leaving the work area
    # visible until the last course; no particle goes through the finished roof.
    for z in (3.15,):
        for y in (37.5,36.5,35.5,34.5,33.5,32.5):
            for x in (-2,-1,0,1,2):
                rank = 24 + int((37.5-y)*2.8) + (2-abs(x))
                install("Shelter roof block", (1,1,.35), (x,y,z), mats["roof_snow"] if y>=35.5 else mats["planks"], rank)
    # Door frame and two hinged leaves. It stays visibly open during entry.
    for side in (-1,1):
        install("Door jamb", (.25,.25,2.1), (side*1.55,front_y-.02,1.05), mats["planks"], 29)
    install("Door lintel", (2.9,.25,.25), (0,front_y-.02,2.18), mats["planks"], 30)
    door_root = empty("Shelter two-leaf door hinge", location=(0,front_y-.20,0))
    leaves = []
    for side in (-1,1):
        hinge = empty(f"Door hinge {side}", parent=door_root, location=(side*1.0,0,0))
        leaf = cube_mesh(f"Shelter door leaf {side}", (1.0,.12,2.0), material=mats["planks"], parent=hinge, location=(-side*.5,0,1.0))
        animate_visibility(leaf, 8610, FRAME_END)
        leaves.append((hinge, side))
    for hinge, side in leaves:
        for frame, angle in ((8610,0.0),(8780,side*.95),(10500,side*.95),(10501,0.0),(12600,0.0)):
            hinge.rotation_euler.z = angle
            hinge.keyframe_insert(data_path="rotation_euler", frame=frame)
        smooth_animation(hinge)
    # Interior objects: two beds, furnace, crafting table, lantern and torch.
    for idx, x in enumerate((-1.25,1.25)):
        bed_base = install(f"Minecraft bed frame {idx+1}", (1.0,2.05,.22), (x,35.0,.18), mats["wood_dark"], 31)
        mattress = install(f"Minecraft bed mattress {idx+1}", (1.0,1.95,.20), (x,35.0,.39), mats["bed_blue" if idx == 0 else "bed_red"], 32)
        install(f"Minecraft bed pillow {idx+1}", (.78,.40,.16), (x,34.30,.53), mats["snow"], 33)
    install("Furnace block", (.85,.85,.9), (-1.95,36.8,.48), mats["stone"], 33)
    install("Crafting table block", (.85,.85,.9), (1.95,36.8,.48), mats["planks"], 33)
    torch = cube_mesh("Interior wall torch", (.10,.12,.42), material=mats["torch"], location=(-1.8,34.5,1.8))
    animate_visibility(torch, 8720, FRAME_END)
    torch_light = add_area_light("Shelter warm practical", (-1.65,34.5,2.0), (0,35.2,1.0), 90, (1.0,.55,.25), .8, light_type="POINT")
    torch_light.data.energy = 0
    for frame, energy in ((8700,0),(8720,90),(10500,82),(12000,72),(12600,64)):
        torch_light.data.energy = energy
        torch_light.data.keyframe_insert(data_path="energy", frame=frame)
    # A broad soft bounce keeps faces, beds and the voxel room readable while
    # retaining the small warm torch as the visible practical source.
    shelter_fill = add_area_light("Shelter warm ceiling bounce", (0,35.0,2.70), (0,35.0,.15), 150,
                                  (1.0,.73,.50), 3.4)
    visibility_spans(shelter_fill, [(8720,FRAME_END)])
    # A voxel hillside rises behind and around the built room while leaving its
    # opening and roof line readable from the continuous POV camera.
    for x in (-4,-3,3,4):
        for y in (33,35,37,39):
            h = 1.6 + .3*((x+y)%3)
            install("Hillside snow block", (1.05,1.05,h), (x,y,h/2), mats["snow"], 34)
    for x in (-3,-2,-1,0,1,2,3):
        install("Hillside upper snow block", (1.05,1.1,1.0), (x,38.5,3.2), mats["roof_snow"], 35)
    return parts, door_root


def make_caption_png(text: str, path: Path, *, title=False, position="bottom"):
    atlas = Image.open(TEXTURES / "ascii.png").convert("RGBA")
    def glyph(ch):
        code = ord(ch)
        if code >= 128:
            ch = "?"
            code = ord(ch)
        x, y = (code % 16)*8, (code // 16)*8
        return atlas.crop((x,y,x+8,y+8))
    # Wrap at the same 8x8 pixel glyph grid as the Episode 1 caption renderer.
    rows, current = [], ""
    max_width = 118
    for word in text.split():
        candidate = (current + " " + word).strip()
        width = sum(max(3, (g.getchannel("A").getbbox() or (0,0,3,8))[2]) + 1 for g in (glyph(c) for c in candidate))
        if current and width > max_width:
            rows.append(current)
            current = word
        else:
            current = candidate
    if current:
        rows.append(current)
    scale = 6 if not title else 8
    gap = 11 if not title else 14
    cells = []
    for row in rows:
        line_width = sum(max(3, (glyph(c).getchannel("A").getbbox() or (0,0,3,8))[2])+1 for c in row) - 1
        line = Image.new("L", (max(1,line_width),8), 0)
        x = 0
        for ch in row:
            g = glyph(ch)
            alpha = g.getchannel("A")
            bbox = alpha.getbbox()
            width = max(3, bbox[2] if bbox else 3)
            line.paste(alpha, (x,0))
            x += width+1
        cells.append(line.resize((line.width*scale,line.height*scale), Image.Resampling.NEAREST))
    pad_x, pad_y = 24, 18
    box_w = max(line.width for line in cells) + 2*pad_x
    box_h = sum(line.height for line in cells) + max(0,len(cells)-1)*gap + 2*pad_y
    overlay = Image.new("RGBA", (WIDTH,HEIGHT), (0,0,0,0))
    mask = Image.new("L", (box_w,box_h),0)
    y = pad_y
    for line in cells:
        x = (box_w-line.width)//2
        mask.paste(line,(x,y))
        y += line.height+gap
    # Dark pixel outline remains legible over both snow and dark spruce.
    stroke = mask.filter(ImageFilter.MaxFilter(7))
    panel = Image.new("RGBA", (box_w,box_h), (0,0,0,220))
    panel.putalpha(stroke.point(lambda p: min(230, round(p*.92))))
    fg = Image.new("RGBA", (box_w,box_h), (255,255,255,255))
    fg.putalpha(mask)
    panel.alpha_composite(fg)
    x = (WIDTH-box_w)//2
    # Keep dialogue cards in a clear screen-safe area instead of over the
    # subject. The storm captions use a higher band; other top cues retain the
    # established offset, and the opening title stays below the top edge.
    if title:
        y = 130
    elif position == "top_safe":
        y = 72
    elif position == "top":
        y = 190
    else:
        y = 1540
    overlay.alpha_composite(panel,(x,y))
    overlay.save(path)


def create_caption_material(image, name):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    nodes.clear()
    tex = nodes.new("ShaderNodeTexImage")
    tex.image = image
    tex.interpolation = "Closest"
    out = _shader_output(mat)
    emission = nodes.new("ShaderNodeEmission")
    transparent = nodes.new("ShaderNodeBsdfTransparent")
    mix = nodes.new("ShaderNodeMixShader")
    mat.node_tree.links.new(tex.outputs["Alpha"], mix.inputs[0])
    mat.node_tree.links.new(transparent.outputs[0], mix.inputs[1])
    mat.node_tree.links.new(emission.outputs[0], mix.inputs[2])
    mat.node_tree.links.new(tex.outputs["Color"], emission.inputs["Color"])
    mat.node_tree.links.new(mix.outputs[0], out.inputs["Surface"])
    if hasattr(mat, "surface_render_method"):
        mat.surface_render_method = "DITHERED"
    return mat


def attach_captions(camera, scene):
    cues = read_srt(PROJECT / "captions.srt")
    # Blender's camera frame rectangle is used to size a near-camera overlay,
    # so the bitmap text occupies the same normalized phone-safe area in every shot.
    frame = camera.data.view_frame(scene=scene)
    depth_ref = max(1e-5, abs(frame[0].z))
    min_x = min(v.x for v in frame); max_x = max(v.x for v in frame)
    min_y = min(v.y for v in frame); max_y = max(v.y for v in frame)
    overlay_depth = .35
    width = (max_x-min_x) / depth_ref * overlay_depth
    height = (max_y-min_y) / depth_ref * overlay_depth
    cue_dir = OUTPUT_DIR / "caption-cards"
    cue_dir.mkdir(parents=True, exist_ok=True)
    for number, start_s, end_s, text in cues:
        image_path = cue_dir / f"caption-{number:02d}.png"
        make_caption_png(text, image_path, position=CAPTION_POSITIONS.get(text, "bottom"))
        image = bpy.data.images.load(str(image_path), check_existing=True)
        image.pack()
        mat = create_caption_material(image, f"Caption {number:02d} material")
        plane = add_plane(f"Caption {number:02d}: {text}", (0,0,-overlay_depth), (width,height), mat, parent=camera)
        start = frame_at(start_s)
        end = max(start, frame_at(end_s)-1)  # SRT end time is exclusive.
        animate_visibility(plane, start, end)
        fit_camera_overlay_to_lens(plane)


def fit_camera_overlay_to_lens(plane):
    """Keep camera-space text on the same normalized phone-safe area while zooming."""
    for frame, lens in CAMERA_LENS_KEYS:
        scale = OVERLAY_REFERENCE_LENS / lens
        plane.scale = (scale,scale,1.0)
        plane.keyframe_insert(data_path="scale", frame=frame)
    smooth_animation(plane)


def attach_title(camera, scene):
    title_dir = OUTPUT_DIR / "caption-cards"
    title_dir.mkdir(parents=True, exist_ok=True)
    image_path = title_dir / "episode-title.png"
    make_caption_png("I'M NOT SCARED OF THE DARK", image_path, title=True)
    image = bpy.data.images.load(str(image_path), check_existing=True)
    image.pack()
    mat = create_caption_material(image, "Episode title bitmap material")
    frame = camera.data.view_frame(scene=scene)
    depth_ref = max(1e-5, abs(frame[0].z))
    title_depth = .35
    width = (max(v.x for v in frame)-min(v.x for v in frame))/depth_ref*title_depth
    height = (max(v.y for v in frame)-min(v.y for v in frame))/depth_ref*title_depth
    title = add_plane("Opening title card", (0,0,-title_depth), (width,height), mat, parent=camera)
    # Start at frame 1 without a duplicate visibility key at the same frame.
    # The generic helper adds a pre-roll key at frame 1 too, which left the
    # opening title visible later in the rejected review proxy.
    title.hide_render = False
    title.keyframe_insert(data_path="hide_render", frame=1)
    title.hide_render = False
    title.keyframe_insert(data_path="hide_render", frame=150)
    title.hide_render = True
    title.keyframe_insert(data_path="hide_render", frame=151)
    constant_visibility(title)
    fit_camera_overlay_to_lens(title)
    return title


def build_character(name: str, skin_filename: str, location, *, herobrine=False, mats=None):
    skin = image_material(name + " classic skin", skin_filename, roughness=.86, alpha=True, coordinates="UV")
    root = empty(name + " root", location=location)
    body = empty(name + " body pivot", parent=root, location=(0,0,1.125))
    head = empty(name + " head pivot", parent=root, location=(0,0,1.50))
    limbs = {"legs":[], "arms":[]}
    overlays = {
        "head": ((0,0),(32,0)), "body": ((16,16),(16,32)),
        "right_arm": ((40,16),(40,32)), "left_arm": ((32,48),(48,48)),
        "right_leg": ((0,16),(0,32)), "left_leg": ((16,48),(0,48)),
    }
    body_uv, body_outer = overlays["body"]
    add_skin_part(body, skin, body_uv, (8,12,4), (0,0,0), outer_origin=body_outer, name=name+" torso")
    head_uv, head_outer = overlays["head"]
    add_skin_part(head, skin, head_uv, (8,8,8), (0,0,.25), outer_origin=head_outer, name=name+" head")
    for side, limb_name in ((-1,"right"),(1,"left")):
        leg = empty(name+f" {limb_name} leg pivot", parent=root, location=(side*.125,0,.75))
        leg_uv, leg_outer = overlays[limb_name+"_leg"]
        add_skin_part(leg, skin, leg_uv, (4,12,4), (0,0,-.375), outer_origin=leg_outer, name=name+f" {limb_name} leg")
        limbs["legs"].append(leg)
        arm = empty(name+f" {limb_name} arm pivot", parent=root, location=(side*.375,0,1.47))
        arm_uv, arm_outer = overlays[limb_name+"_arm"]
        add_skin_part(arm, skin, arm_uv, (4,12,4), (0,0,-.375), outer_origin=arm_outer, name=name+f" {limb_name} arm")
        limbs["arms"].append(arm)
    if herobrine:
        eye_mat = solid_material("Herobrine established soft white eye glow", (.88,.95,1.0), roughness=.3, emission=1.4)
        for side in (-1,1):
            # Episode 1 eye planes are two-by-one skin pixels; keep that exact
            # footprint and a restrained neutral-white emissive treatment.
            cube_mesh("Herobrine established white eye", (.125,.008,.0625), material=eye_mat, parent=head, location=(side*.125,-.253,.21875))
        create_episode1_santa_hat(head, name, mats or {}, scale=.94, tilt_scale=.45, vertical_offset=-.04)
    lantern_root = empty(name+" lantern grip", parent=limbs["arms"][0], location=(0,-.04,-.70))
    cube_mesh(name+" lantern dark frame", (.20,.18,.25), material=(mats or {}).get("lantern_frame"), parent=lantern_root, location=(0,0,0))
    cube_mesh(name+" lantern warm core", (.105,.055,.15), material=(mats or {}).get("lantern_glow"), parent=lantern_root, location=(0,-.095,.01))
    cube_mesh(name+" lantern handle", (.18,.035,.035), material=(mats or {}).get("lantern_frame"), parent=lantern_root, location=(0,0,.16))
    lantern_data = bpy.data.lights.new(name+" lantern practical light", "POINT")
    lantern_data.energy = 18.0
    lantern_data.color = (1.0,.46,.17)
    lantern_data.shadow_soft_size = .42
    lantern_light = bpy.data.objects.new(name+" lantern practical spill", lantern_data)
    link_object(lantern_light)
    lantern_light.parent = lantern_root
    lantern_light.location = (0,-.12,.01)
    return {"root":root,"body":body,"head":head,"limbs":limbs,"lantern":lantern_root,"lantern_light":lantern_light}


def add_camera_and_lights(scene, mats):
    bpy.ops.object.camera_add()
    camera = bpy.context.object
    camera.name = "Steve POV Camera"
    for owner in list(camera.users_collection):
        owner.objects.unlink(camera)
    link_object(camera)
    camera.data.name = "Steve POV 9x16 camera"
    # Match Episode 1's 84-degree vertical POV field of view: on a portrait
    # frame Blender uses the 36 mm sensor edge vertically, so 20 mm is the
    # corresponding wide phone-camera lens.
    camera.data.lens = 20
    camera.data.sensor_width = 36
    camera.data.sensor_fit = "VERTICAL"
    camera.data.clip_start = .05
    camera.data.clip_end = 140
    scene.camera = camera
    # Episode 1 balances a warm low sun with bright winter-sky fill. The old
    # Episode 2 all-area setup fell off before the shelter and read too blue;
    # a broad warm sun now carries the look consistently along the whole route.
    scene.world.use_nodes = True
    background = scene.world.node_tree.nodes.get("Background")
    background.inputs["Color"].default_value = (.30,.39,.56,1)
    background.inputs["Strength"].default_value = .72
    sun = add_area_light("Warm winter sun", (-12,4,19), (0,25,0), 3.4,
                         (1.0,.73,.52), 0, light_type="SUN")
    sun.data.angle = math.radians(16)
    add_area_light("Soft cool winter key", (-8,8,13), (0,18,0), 340, (.62,.75,1.0), 13)
    add_area_light("Blue snow bounce", (9,22,9), (0,22,0), 190, (.62,.75,1.0), 11)
    # Warm clearing bounce ties the campfire and lantern to the sunset key.
    add_area_light("Warm clearing bounce", (-2,13,5), (0,18,0), 170, (1.0,.64,.40), 7)
    return camera


def add_camera_path(camera):
    # One continuous geography: forest -> camp/lake -> storm -> hillside shelter.
    # A separate local camera offset adds head motion without making the hands
    # detach from Steve's camera character rig.
    rig = empty("Steve POV motion rig")
    camera.parent = rig
    camera.location = (0,0,0)
    camera.rotation_euler = (0,0,0)
    shots = [
        # A modest downward tilt keeps portrait exterior frames grounded instead
        # of leaving a large blank band of sky above the forest path.
        (1, (0,-4.2,1.62), (0,4.5,.35)),
        (360, (0,-2.4,1.62), (0,6.2,.35)),
        (900, (0,.2,1.62), (0,8.0,.35)),
        (1500, (0,4.6,1.62), (0,11.8,.35)),
        (1501, (0,4.62,1.62), (0,11.82,.35)),
        (1760, (0,5.7,1.62), (-3,14,.55)),
        (2050, (-.35,7.1,1.62), (0,11.4,1.0)),
        (2250, (0,8.4,1.62), (0,12.1,1.0)),
        (2550, (-.5,8.8,1.62), (1.2,13.3,1.0)),
        (2581, (-.3,9.0,1.62), (1.25,13.35,1.05)),
        (2700, (.4,10.8,1.62), (2.0,15.4,.95)),
        (2840, (2.0,13.8,1.5), (3.1,18.1,.65)),
        (3000, (3.9,17.0,1.38), (4.9,22.1,.08)),
        (3001, (3.9,17.0,1.38), (4.9,22.1,.08)),
        (3180, (4.0,17.8,1.20), (4.7,22.3,.08)),
        (3650, (4.0,18.1,1.18), (4.6,22.3,.05)),
        (3900, (3.8,18.6,1.58), (3.5,20.7,1.52)),
        (4200, (3.6,18.8,1.58), (3.5,20.7,1.52)),
        (4500, (3.4,19.0,1.62), (3.5,20.7,1.52)),
        (4501, (3.4,19.0,1.62), (3.5,20.7,1.52)),
        (4780, (1.7,20.4,1.68), (0,25.5,1.00)),
        (5200, (0.0,21.5,1.68), (0,29.5,.35)),
        (5700, (0.0,24.8,1.68), (0,29.6,.75)),
        (6000, (0.0,27.5,1.68), (-1.2,31.0,.90)),
        (6001, (0.0,27.5,1.68), (-1.2,31.0,.90)),
        (6250, (-.25,27.8,1.62), (-1.0,31.0,1.05)),
        (7000, (-.25,27.7,1.62), (-1.0,30.8,.90)),
        (7700, (.40,25.5,1.62), (-1.2,30.3,.90)),
        (8041, (.40,25.5,1.62), (-1.2,30.3,.90)),
        (8400, (.25,26.1,1.62), (-1.0,30.6,.90)),
        # Hold outside the doorway instead of entering it with the lens. The
        # preview's old 2:27 waypoint put the door leaf across Steve's face.
        (8700, (0.0,26.2,1.62), (0,31.7,1.48)),
        (8701, (0.0,26.2,1.62), (0,31.7,1.48)),
        (9000, (0.0,28.0,1.62), (0,33.4,1.45)),
        (9300, (0.0,31.4,1.62), (0,35.3,1.50)),
        (9600, (0.0,32.8,1.62), (0,35.8,1.35)),
        (10500, (0.0,32.8,1.62), (1.25,35.8,.85)),
        (10501, (0.0,32.8,1.62), (1.25,35.0,.85)),
        # Steve settles onto his own mattress and looks across at Herobrine.
        # Move to a raised, more side-on angle so the whole face-up silhouette,
        # pillow, mattress edges and both bed outlines read cleanly in portrait.
        (10560, (-.80,32.7,2.25), (1.25,35.0,.65)),
        (10650, (-1.90,33.1,2.55), (1.25,35.0,.65)),
        (10900, (-1.90,33.1,2.55), (1.25,35.0,.65)),
        (11990, (-1.90,33.1,2.55), (1.25,35.0,.65)),
        (12000, (-1.90,33.1,2.55), (1.25,35.0,.65)),
        (12001, (-1.90,33.1,2.55), (1.25,35.0,.65)),
        # On the outside sound, Steve turns toward the shut front door. Move
        # behind the beds toward the room center, then lower the aim so the full
        # rising figure and doorway share the frame without a bed filling the
        # foreground or a face-filling close-up.
        (12020, (-.50,34.6,1.30), (0,31.9,1.5)),
        (12060, (.60,36.7,1.95), (.70,32.4,1.00)),
        (12120, (0.0,37.1,2.10), (.60,32.2,.45)),
        (12360, (0.0,37.1,2.10), (.60,32.2,.45)),
        (12600, (0.0,37.1,2.10), (.60,32.2,.45)),
    ]
    for frame, location, target in shots:
        rig.location = location
        rig.rotation_euler = (Vector(target)-Vector(location)).to_track_quat("-Z", "Y").to_euler()
        rig.keyframe_insert(data_path="location", frame=frame)
        rig.keyframe_insert(data_path="rotation_euler", frame=frame)
    smooth_animation(rig)
    return rig


def animate_camera_lens(camera):
    """Gently tighten the opening exterior to reduce dead sky and snowfield."""
    for frame, lens in CAMERA_LENS_KEYS:
        camera.data.lens = lens
        camera.data.keyframe_insert(data_path="lens", frame=frame)
    smooth_animation(camera.data)


def animate_camera_head_motion(camera):
    """Small, motivated head bob only while Steve is actually moving."""
    spans = (
        (1,1500,.026), (1501,2050,.018), (2100,2550,.016),
        (4501,6000,.038), (6001,6500,.012), (8400,9000,.018),
        (9001,9300,.014), (12001,12360,.022),
    )
    for start, end, amplitude in spans:
        frames = list(range(start,end+1,6))
        if not frames or frames[-1] != end:
            frames.append(end)
        if start > 1:
            camera.location = (0,0,0)
            camera.rotation_euler = (0,0,0)
            camera.keyframe_insert(data_path="location", frame=start-1)
            camera.keyframe_insert(data_path="rotation_euler", frame=start-1)
        for frame in frames:
            phase = 2*math.pi*(frame-start)/72
            camera.location = (.008*math.sin(phase), amplitude*(.5-.5*math.cos(2*phase)), 0)
            camera.rotation_euler = (.004*math.sin(phase), 0, .003*math.sin(phase))
            camera.keyframe_insert(data_path="location", frame=frame)
            camera.keyframe_insert(data_path="rotation_euler", frame=frame)
        camera.location = (0,0,0)
        camera.rotation_euler = (0,0,0)
        camera.keyframe_insert(data_path="location", frame=end+1)
        camera.keyframe_insert(data_path="rotation_euler", frame=end+1)
    smooth_animation(camera)


def animate_hero(hero):
    root = hero["root"]
    head = hero["head"]
    body = hero["body"]
    legs = hero["limbs"]["legs"]
    arms = hero["limbs"]["arms"]
    # Walk and turn: short key spacing plus eased curves gives stable, seekable
    # movement without foot-sliding or an instant 180-degree snap.
    for f in range(1,1501,8):
        t=(f-1)/(1499)
        y=2.0+7.0*t
        phase=2*math.pi*f/72
        root.location=(0,y,.025*(1-math.cos(2*phase)))
        if f < 430:
            facing = math.pi
        elif f < 475:
            facing = math.pi*(1-(f-430)/45)
        elif f < 610:
            facing = 0.0
        elif f < 655:
            facing = math.pi*(f-610)/45
        else:
            facing = math.pi
        root.rotation_euler=(0,0,facing)
        root.keyframe_insert(data_path="location",frame=f)
        root.keyframe_insert(data_path="rotation_euler",frame=f)
        for i,leg in enumerate(legs):
            leg.rotation_euler.x=.43*math.sin(phase+(math.pi if i else 0))
            leg.keyframe_insert(data_path="rotation_euler",index=0,frame=f)
        for i,arm in enumerate(arms):
            arm.rotation_euler.x=.30*math.sin(phase+(0 if i else math.pi))
            arm.keyframe_insert(data_path="rotation_euler",index=0,frame=f)
    for frame,loc,yaw in [
        (1501,(0,9.1,0),math.pi), (1800,(0,10.3,0),math.pi),
        (2024,(0,10.3,0),math.pi), (2100,(0,11.2,0),math.pi),
        (2250,(0,11.7,0),math.pi), (2550,(1.2,13.0,0),math.pi),
        (2840,(3.1,18.5,.08),math.pi), (3000,(4.7,24.5,.08),math.pi),
        (3001,(4.7,24.5,.08),math.pi), (3650,(4.7,24.5,.08),math.pi),
        (3900,(3.5,20.7,0),0), (4200,(3.5,20.7,0),0),
        (4350,(3.5,20.7,0),math.pi*.5), (4500,(3.5,20.7,0),math.pi),
        (4501,(3.5,20.7,0),math.pi), (4780,(1.7,23.0,0),math.pi),
        (5200,(0,26.0,0),math.pi), (5700,(0,29.0,0),0),
        (5850,(-.6,29.65,0),0), (6000,(-1.2,30.3,0),0),
        (6001,(-1.2,30.3,0),0), (6080,(-1.2,30.3,0),math.pi),
        (6200,(-1.2,30.3,0),math.pi), (7000,(-1.2,30.3,0),math.pi),
        (8000,(-1.2,30.3,0),math.pi), (8400,(-1.0,30.6,0),math.pi),
        (8500,(-.8,31.0,0),math.pi), (8700,(-.8,31.0,0),0),
        (8701,(-.8,31.0,0),0), (9000,(1.1,33.4,0),0),
        (9300,(0,36.1,0),0), (10400,(0,36.1,0),0),
        (10500,(1.25,35.8,.75),0), (10501,(1.25,35.8,.75),0),
        (10600,(1.25,35.8,.75),0), (11990,(1.25,35.8,.75),0),
        (12000,(1.25,35.8,.75),0), (12001,(1.25,35.8,.75),0),
        (12120,(.40,34.7,0),0), (12240,(.40,33.45,0),0),
        (12360,(.40,33.35,0),0), (12600,(.40,33.25,0),0),
    ]:
        set_key(root,frame,location=loc,rotation=(0,0,yaw))
    # Repeat grounded block-character gait only over actual travel segments;
    # pause the feet while the brothers talk, inspect the lake, or build.
    walk_spans = (
        (1501,1800), (2025,3000), (3650,3900), (4501,6000),
        (8400,9300), (12001,12360),
    )
    for start,end in walk_spans:
        if start > 1:
            for limb in [*legs,*arms]:
                limb.rotation_euler.x = 0
                limb.keyframe_insert(data_path="rotation_euler",index=0,frame=start-1)
        for frame in range(start,end+1,8):
            phase = 2*math.pi*frame/72
            for index,leg in enumerate(legs):
                leg.rotation_euler.x = .43*math.sin(phase+(math.pi if index else 0))
                leg.keyframe_insert(data_path="rotation_euler",index=0,frame=frame)
            for index,arm in enumerate(arms):
                arm.rotation_euler.x = .30*math.sin(phase+(0 if index else math.pi))
                arm.keyframe_insert(data_path="rotation_euler",index=0,frame=frame)
        for limb in [*legs,*arms]:
            limb.rotation_euler.x = 0
            limb.keyframe_insert(data_path="rotation_euler",index=0,frame=end+1)
    # Gentle listening turns, small nods, and a protective final movement.
    for frame, angle in ((1501,0),(1760,.12),(2050,0),(3180,.08),(3500,-.08),(3900,0),
                         (4700,-.18),(5100,0),(6200,.12),(6800,0),(9000,.06),(9600,-.08),
                         (10501,.04),(10900,-.06),(11990,0),(12001,.08),(12360,0),(12600,-.12)):
        head.rotation_euler.x=angle
        head.keyframe_insert(data_path="rotation_euler",index=0,frame=frame)
    # Protective arm gesture in the storm, followed by relaxed posture indoors.
    for frame, angle in ((4501,0),(4660,-.48),(4900,-.35),(5200,-.60),(5700,-.28),(6000,0),
                         (6001,0),(7000,-.2),(8400,0),(8700,0),(8701,0),(10501,0),(12001,0),(12360,-.25),(12600,0)):
        arms[1].rotation_euler.x=angle
        arms[1].keyframe_insert(data_path="rotation_euler",index=0,frame=frame)
    # Herobrine settles face-up along the right mattress, then gets clear of
    # it and steps into the aisle before approaching the front door. This keeps
    # his feet on the floor for the cliffhanger instead of making him appear to
    # stand on the bed in the tight rear-camera view.
    bed_action = (
        (10400,(0,36.1,0),(0,0,0)),
        (10420,(0,36.1,.02),(-.08,0,.12)),
        (10440,(.20,36.08,.10),(-.25,0,.45)),
        (10460,(.55,36.02,.27),(-.62,0,1.0)),
        (10480,(.95,36.0,.48),(-1.15,0,2.2)),
        (10500,(1.25,36.05,.615),(-math.pi/2,0,math.pi)),
        (10501,(1.25,36.05,.615),(-math.pi/2,0,math.pi)),
        (10600,(1.25,36.05,.615),(-math.pi/2,0,math.pi)),
        (11990,(1.25,36.05,.615),(-math.pi/2,0,math.pi)),
        (12000,(1.25,36.05,.615),(-math.pi/2,0,math.pi)),
        (12001,(1.25,36.05,.615),(-math.pi/2,0,math.pi)),
        (12060,(1.25,35.45,.40),(-.75,0,math.pi)),
        (12120,(.40,34.70,0),(0,0,0)),
        (12180,(.40,33.55,0),(0,0,0)),
        (12240,(.40,33.45,0),(0,0,0)),
        (12360,(.40,33.35,0),(0,0,0)),
        (12600,(.40,33.25,0),(0,0,0)),
    )
    for frame,location,rotation in bed_action:
        set_key(root,frame,location=location,rotation=rotation)
    head_settle = (
        (10400,(0,0,1.5)), (10420,(0,-.02,1.5)), (10440,(0,-.05,1.5)),
        (10460,(0,-.10,1.5)), (10480,(0,-.18,1.5)), (10500,(0,-.245,1.5)),
        (10501,(0,-.245,1.5)), (10600,(0,-.245,1.5)), (11990,(0,-.245,1.5)),
        (12000,(0,-.245,1.5)), (12001,(0,-.245,1.5)), (12060,(0,-.12,1.5)),
        (12120,(0,0,1.5)), (12180,(0,0,1.5)), (12240,(0,0,1.5)),
        (12360,(0,0,1.5)), (12600,(0,0,1.5)),
    )
    for frame,location in head_settle:
        head.location = location
        head.keyframe_insert(data_path="location",frame=frame)
    for obj in [root,head,body,*legs,*arms]:
        smooth_animation(obj)


def create_first_person_hands(camera, mats):
    skin = image_material("Steve established POV skin", "Steve.png", roughness=.85, alpha=True, coordinates="UV")
    hand_group = empty("Steve POV hands rig", parent=camera, location=(0,0,0))
    right = empty("Steve right hand mount", parent=hand_group, location=(.16,-.22,-.62))
    right.rotation_euler.x = -math.pi/2
    right.scale = (.42,.42,.42)
    add_skin_part(right, skin, (40,16), (4,12,4), (0,0,-.36), name="Steve right forearm")
    left = empty("Steve left hand mount", parent=hand_group, location=(-.16,-.23,-.62))
    left.rotation_euler.x = -math.pi/2
    left.scale = (.38,.38,.38)
    add_skin_part(left, skin, (32,48), (4,12,4), (0,0,-.36), name="Steve left forearm")
    # Hands remain out of frame during ordinary travel; they enter only for
    # first-person tool work, matching the camera character rig.
    visibility_spans_recursive(right, [(6080,8650)])
    visibility_spans_recursive(left, [(6080,8650)])
    # Steve's pickaxe is held in the right hand only during the build montage.

    tool = empty("Steve POV pickaxe grip", parent=right, location=(0,0,-.54))
    handle = cube_mesh("Pickaxe wooden handle", (.055,.055,.60), material=mats["wood_dark"], parent=tool, location=(0,0,-.08))
    head = cube_mesh("Pickaxe iron head", (.48,.06,.12), material=mats["iron"], parent=tool, location=(0,0,.22))
    visibility_spans_recursive(tool, [(6080,8650)])
    for frame, angle in ((6080,0),(6120,-.9),(6160,.15),(6210,0),(6260,-.95),(6300,.12),
                         (6360,0),(6420,-.9),(6460,.10),(6520,0),(6600,-.95),(6640,.10),
                         (6800,0),(6900,-.85),(6940,.05),(7080,0),(7120,-.9),(7160,.1),
                         (7420,0),(7460,-.88),(7500,.1),(7780,0),(7820,-.9),(7860,.1),
                         (8100,0),(8140,-.82),(8180,.08),(8400,0),(8440,-.85),(8480,0)):
        tool.rotation_euler.x=angle
        tool.keyframe_insert(data_path="rotation_euler",index=0,frame=frame)
    smooth_animation(tool)
    return {"right":right,"left":left,"pickaxe":tool}


def create_herobrine_pickaxe(hero, mats):
    """Give Herobrine his own held pickaxe for the initial hillside mining."""
    arm = hero["limbs"]["arms"][1]
    grip = empty("Herobrine pickaxe grip", parent=arm, location=(0,-.04,-.70))
    cube_mesh("Herobrine pickaxe wooden handle", (.055,.055,.60), material=mats["wood_dark"], parent=grip, location=(0,0,-.08))
    cube_mesh("Herobrine pickaxe iron head", (.48,.06,.12), material=mats["iron"], parent=grip, location=(0,0,.22))
    visibility_spans_recursive(grip, [(6080,7140)])
    for frame, angle in ((6080,0),(6120,-.9),(6160,.15),(6210,0),(6260,-.95),(6300,.12),
                         (6360,0),(6420,-.9),(6460,.10),(6520,0),(6600,-.95),(6640,.10),
                         (6800,0),(6900,-.85),(6940,.05),(7080,0),(7120,-.9),(7160,.1)):
        grip.rotation_euler.x = angle
        grip.keyframe_insert(data_path="rotation_euler",index=0,frame=frame)
    smooth_animation(grip)
    return grip


def configure_render(scene, samples=8):
    scene.frame_start = 1
    scene.frame_end = FRAME_END
    scene.render.fps = FPS
    scene.render.fps_base = 1.0
    scene.render.resolution_x = WIDTH
    scene.render.resolution_y = HEIGHT
    scene.render.resolution_percentage = 100
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = samples
    scene.cycles.use_denoising = True
    scene.render.threads_mode = "FIXED"
    scene.render.threads = max(1, min(8, os.cpu_count() or 2))
    scene.render.image_settings.file_format = "FFMPEG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.ffmpeg.constant_rate_factor = "HIGH"
    scene.render.ffmpeg.ffmpeg_preset = "GOOD"
    scene.render.ffmpeg.gopsize = FPS
    try:
        scene.render.ffmpeg.audio_codec = "NONE"
    except Exception:
        pass
    scene.render.use_sequencer = False
    scene.render.film_transparent = False
    scene.view_settings.view_transform = "AgX"
    try:
        scene.view_settings.look = "AgX - Medium High Contrast"
    except Exception:
        pass
    scene.view_settings.exposure = 0.0
    scene.view_settings.gamma = 1.0
    scene.render.use_file_extension = True
    scene.camera.data.type = "PERSP"
    scene.camera.data.lens = 20
    scene.camera.data.sensor_fit = "VERTICAL"


def assert_character_framed(scene, camera, root, frame, *, margin=.02, extra_objects=(), max_height=None):
    """Fail if Herobrine or named props leave the portrait or fill it unintentionally."""
    from bpy_extras.object_utils import world_to_camera_view

    scene.frame_set(frame)
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    points = []
    for obj in (root, *root.children_recursive, *extra_objects):
        if obj.type != "MESH" or obj.hide_render:
            continue
        evaluated = obj.evaluated_get(depsgraph)
        for corner in evaluated.bound_box:
            projected = world_to_camera_view(scene, camera, evaluated.matrix_world @ Vector(corner))
            if projected.z > 0:
                points.append((projected.x, projected.y))
    if not points:
        raise RuntimeError(f"Herobrine has no visible camera-space geometry at frame {frame}")
    bounds = (
        min(x for x,_ in points), min(y for _,y in points),
        max(x for x,_ in points), max(y for _,y in points),
    )
    if bounds[0] < margin or bounds[1] < margin or bounds[2] > 1-margin or bounds[3] > 1-margin:
        raise RuntimeError(
            f"Herobrine or a named prop is cropped at frame {frame}: normalized camera bounds "
            f"x=[{bounds[0]:.3f},{bounds[2]:.3f}], y=[{bounds[1]:.3f},{bounds[3]:.3f}]"
        )
    height = bounds[3] - bounds[1]
    if max_height is not None and height > max_height:
        raise RuntimeError(
            f"Herobrine is framed too tightly at frame {frame}: normalized height={height:.3f}, "
            f"maximum={max_height:.3f}"
        )


def build_episode(output_path: Path, samples=8):
    output_path.parent.mkdir(parents=True, exist_ok=True)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    scene = bpy.context.scene
    scene.name = "BIGBROTHERMC EP02 — silent picture WIP"
    create_scene_collections(scene)
    scene.render.engine = "CYCLES"
    scene.render.resolution_percentage = 100
    scene.view_settings.view_transform = "AgX"
    scene.world = bpy.data.worlds.new("Winter twilight world")
    scene.world.use_nodes = True

    # Episode 1 source textures: exact project skins and original pack textures.
    mats = {
        "snow": image_material("Minecraft snow block", "powder.png", roughness=.95, tint=(.87,.92,1,1)),
        "snow_ground": image_material("Tiled Episode 1 winter ground", "winter_ground.png", roughness=.94, tint=(.88,.91,.98,1), coordinates="UV"),
        "roof_snow": image_material("Snow-covered spruce planks", "grass_block_snow.png", roughness=.92),
        "spruce": image_material("Toned Episode 1 spruce foliage", "spruce_leaves.png", roughness=.96, tint=(.34,.78,.26,1), coordinates="UV"),
        "bark": image_material("Episode 1 spruce bark", "spruce_log.png", roughness=.92, coordinates="UV"),
        "log": image_material("Campfire spruce log", "campfire_log.png", roughness=.92),
        "stone": image_material("Shelter stone", "stone.png", roughness=.9),
        "planks": image_material("Shelter spruce planks", "spruce_planks.png", roughness=.88),
        "wood_dark": image_material("Dark spruce wood", "oak_log.png", roughness=.9),
        "ice": image_material("Episode 1 lake ice with restrained ray-traced reflections", "ice.png", roughness=.16, tint=(.60,.78,1,1), ior=1.31, specular=1.0),
        "water": image_material("Water beneath frozen lake", "water_still.png", roughness=.18, tint=(.42,.63,.91,1)),
        "flame": image_material("Pixel flame sprite", "flame.png", roughness=.5, alpha=True, emission=1.7),
        "snow_golem_skin": image_material("Minecraft snow golem atlas", "snow_golem.png", roughness=.9, alpha=True, coordinates="UV"),
        "santa_skin": image_material("Episode 1 textured Santa hat atlas", "santa.png", roughness=.94, alpha=True, coordinates="UV"),
        "lantern_frame": solid_material("Lantern iron frame", (.11,.16,.19), roughness=.55),
        "lantern_glow": solid_material("Warm lantern glass", (1,.49,.16), roughness=.25, emission=2.5),
        "carrot": solid_material("Pixel carrot", (.95,.31,.035), roughness=.75),
        "corruption": solid_material("Subtle desaturated blue-gray lake reflection distortion", (.13,.34,.43), roughness=.34, emission=.08, alpha=.48),
        "flake": solid_material("Snow particle", (.91,.97,1), roughness=.45, emission=.36),
        "bed_blue": solid_material("Blue wool bed", (.07,.20,.64), roughness=.9),
        "bed_red": solid_material("Red wool bed", (.62,.045,.045), roughness=.9),
        "torch": image_material("Minecraft torch texture", "torch.png", roughness=.6, emission=.55),
        "iron": solid_material("Iron pickaxe", (.48,.57,.62), roughness=.42),
    }

    create_ground_and_forest(mats)
    create_campfire(mats)
    create_snowman(mats)
    create_lake_and_corruption(mats)
    create_storm(mats)
    shelter_parts, door = create_shelter(mats)
    hero = build_character("Herobrine", "herobrine.png", (0,2,0), herobrine=True, mats=mats)
    create_herobrine_pickaxe(hero, mats)
    camera = add_camera_and_lights(scene, mats)
    configure_render(scene, samples=samples)
    hands = create_first_person_hands(camera, mats)
    add_camera_path(camera)
    animate_camera_lens(camera)
    animate_camera_head_motion(camera)
    animate_hero(hero)
    # Size camera-space text against the standard 20 mm composition; only the
    # opening exterior uses the tighter animated lens.
    scene.frame_set(FRAME_END)
    title_card = attach_title(camera, scene)
    attach_captions(camera, scene)
    scene.frame_set(1)

    # Outside is cool and readable; the shelter practical takes over inside.
    scene.render.image_settings.color_mode = "RGB"
    # Assert the opening title is visible only in its opening window. This
    # catches visibility-curve regressions before a multi-hour render starts.
    for frame, expected_visible in ((1,True),(150,True),(151,False),(720,False),(5200,False)):
        scene.frame_set(frame)
        if (not title_card.hide_render) != expected_visible:
            raise RuntimeError(
                f"Opening title visibility regression at frame {frame}: "
                f"hide_render={title_card.hide_render}"
            )
    # Protect the exact problem beats from another accidental edge crop.
    for frame in (720,2581,5200,5580,8041,9361,12450):
        assert_character_framed(scene,camera,hero["root"],frame)
    # The preview revealed face-filling shots at the doorway and final sound.
    # Keep the full figure below 90% of frame height at both revised beats.
    for frame in (8820,12180):
        assert_character_framed(scene,camera,hero["root"],frame,max_height=.90)
    bed_props = tuple(bpy.data.objects.get(name) for name in (
        "Minecraft bed frame 2", "Minecraft bed mattress 2", "Minecraft bed pillow 2",
    ))
    if any(obj is None for obj in bed_props):
        raise RuntimeError("Herobrine's bed, mattress or pillow is missing")
    # Audit the character and complete bed assembly together: the old doorway
    # angle cut the right mattress edge, so the new side view must clear margins.
    assert_character_framed(scene,camera,hero["root"],11341,extra_objects=bed_props)
    # Reset before packing/saving so the saved project opens on its first frame.
    scene.frame_set(1)
    # The fire and interior sources flicker subtly without pulsing exposure.
    scene.render.filepath = str((OUTPUT_DIR/"episode-02-silent").resolve())
    # Pack every image so the blend is self-contained on the GitHub runner and
    # in the user's delivered project package.
    for image in bpy.data.images:
        try:
            if image.source == "FILE" and not image.packed_file:
                image.pack()
        except Exception:
            pass
    bpy.ops.wm.save_as_mainfile(filepath=str(output_path))
    return scene


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=OUTPUT_DIR/"episode-02-silent.blend")
    parser.add_argument("--samples", type=int, default=int(os.environ.get("EP02_SAMPLES", "8")))
    args = parser.parse_args()
    build_episode(args.output.resolve(), samples=args.samples)
    print(f"Built editable silent Episode 2 Blender master: {args.output}", flush=True)


if __name__ == "__main__":
    main()
