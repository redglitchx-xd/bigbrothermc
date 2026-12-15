"""Build an actual Blender scene and render a first-pass walk/lantern test.

This is not the episode. It deliberately renders only three QC frames by default.
Run from repo root: python BIGBROTHERMC_EP02/blender/preview_walk.py
Requires the bpy Python package or Blender's bundled Python.
"""
import sys, math, os
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import bpy
from mathutils import Vector
from materials import textured, solid
from characters import build_hero

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'BIGBROTHERMC_EP02'/'previews'/'walk-test'
OUT.mkdir(parents=True,exist_ok=True)
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
s=bpy.context.scene
print('Blender:',bpy.app.version_string,flush=True)
s.render.engine='CYCLES';s.cycles.samples=4;s.cycles.use_denoising=True
s.render.resolution_x=270;s.render.resolution_y=480;s.render.resolution_percentage=100
s.render.fps=60;s.frame_start=1;s.frame_end=121
s.render.image_settings.file_format='PNG';s.render.film_transparent=False
s.world.use_nodes=True
s.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.055,.095,.17,1)
s.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.65
skin=textured('Herobrine skin','textures/herobrine.png')
# snow.png is a particle atlas, not a snow-block texture. Use a white material for this first pass.
snow=solid('Snow test material',(.65,.78,.90));log=textured('Spruce bark','textures/spruce_log.png')
leaves=solid('Spruce test material',(.025,.13,.11))
red=solid('Hat red',(.5,.015,.02));white=solid('Eyes',(1,1,1),.4)
lightmat=solid('Lantern warm glass',(1,.48,.08),2)

def block(name, position, dimensions, material):
    bpy.ops.mesh.primitive_cube_add(size=1, location=position)
    o=bpy.context.object;o.name=name;o.dimensions=dimensions
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    o.data.materials.append(material)
    return o
block('Snow ground',(0,0,-.2),(18,22,.4),snow)
for x in [-5,-3.2,3.2,5]:
    for y in [-1,2,5,8]:
        block('Spruce trunk',(x,y,2),(.4,.4,4),log)
        for z,w in [(1.8,2.2),(2.4,1.8),(3,1.4),(3.6,1)]:
            block('Spruce leaves',(x,y,z),(w,w,.48),leaves)
            block('Snow layer',(x,y,z+.26),(w,w,.04),snow)
hero=build_hero(skin,white,red)
# Frame 1 and 121 are both authored poses; travel is coupled to alternating strides.
for frame in range(1,122,10):
    phase=(frame-1)*math.pi/20
    hero['root'].location=(0,2.5-(frame-1)*.012,0)
    hero['root'].keyframe_insert('location',frame=frame)
    for i,leg in enumerate(hero['legs']):
        leg.rotation_euler.x=math.sin(phase+i*math.pi)*.44
        leg.keyframe_insert('rotation_euler',frame=frame)
    for i,arm in enumerate(hero['arms']):
        arm.rotation_euler.x=math.sin(phase+i*math.pi+math.pi)*.25
        arm.keyframe_insert('rotation_euler',frame=frame)
    # The carrying arm bends gently, while its prop follows the forearm pivot.
    for i,elbow in enumerate(hero['elbows']):
        elbow.rotation_euler.x = (-.12 if i == 0 else -.48) - .12*math.sin(phase+i*math.pi)
        elbow.keyframe_insert('rotation_euler', frame=frame)
lantern=block('Lantern warm core', (0,0,0),(.13,.13,.19),lightmat)
lantern.parent=hero['hand'];lantern.location=(0,0,-.14)
metal=solid('Lantern frame',(.13,.09,.07))
for x,y,z,dim in [(0,0,-.04,(.18,.18,.04)),(0,0,-.25,(.18,.18,.04)),(-.08,-.08,-.14,(.025,.025,.19)),(.08,-.08,-.14,(.025,.025,.19)),(-.08,.08,-.14,(.025,.025,.19)),(.08,.08,-.14,(.025,.025,.19))]:
    piece=block('Lantern frame', (0,0,0),dim,metal);piece.parent=hero['hand'];piece.location=(x,y,z)
# Camera is Steve's POV; no Steve body is present in the scene.
bpy.ops.object.camera_add(location=(.2,-3.6,1.55));cam=bpy.context.object
cam.name='Steve POV camera';cam.rotation_euler=(Vector((0,1.8,1.2))-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.lens=32;s.camera=cam
bpy.ops.object.light_add(type='AREA',location=(0,-4,7));bpy.context.object.data.energy=600;bpy.context.object.data.size=8;bpy.context.object.data.color=(.55,.7,1)
bpy.ops.object.light_add(type='POINT',location=(1,-.2,1.2));bpy.context.object.data.energy=90;bpy.context.object.data.color=(1,.55,.25);bpy.context.object.data.shadow_soft_size=1.5
# Verify the object hierarchy and exact grip distance over animated poses.
for frame in (1, 11, 21, 31, 41, 51, 61):
    s.frame_set(frame)
    bpy.context.view_layer.update()
    assert lantern.parent == hero['hand']
    assert hero['hand'].parent == hero['elbows'][1]
    assert all(leg.parent == hero['root'] for leg in hero['legs'])
    assert abs((lantern.matrix_world.translation - hero['hand'].matrix_world.translation).length - .14) < 1e-5
print('PASS: parented lantern and rigid leg hierarchy at 7 sampled frames', flush=True)
s.view_settings.view_transform='AgX'
s.render.filepath=str(OUT/'frame_')
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'walk-test.blend'))
# Small, inspectable frame sequence; avoid claiming a motion preview without frames.
for frame in (range(1, 62) if os.environ.get('MOTION_TEST') == '1' else [1,31,61]):
    s.frame_set(frame);s.render.filepath=str(OUT/f'frame_{frame:04d}.png')
    bpy.ops.render.render(write_still=True)
print('Wrote QC scene and three frames to',OUT,flush=True)
