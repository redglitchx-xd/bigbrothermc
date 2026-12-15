"""Build the first 25-second Blender scene and render three QC stills.

WIP: no final sound, synced subtitles, storm or subsequent scenes. This is not a
finished episode. Blender object/keyframe data is saved in a real .blend file.
"""
import math, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bpy
from mathutils import Vector
from materials import textured,solid
from characters import build_hero,pivot,skin_part
from environment import build_forest

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'BIGBROTHERMC_EP02'/'previews'/'scene-01'; OUT.mkdir(parents=True,exist_ok=True)
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
s=bpy.context.scene;s.name='01 - Forest Walk WIP'
s.frame_start=1;s.frame_end=1500;s.render.fps=60
s.render.engine='CYCLES';s.cycles.samples=8;s.cycles.use_denoising=True
s.render.resolution_x=360;s.render.resolution_y=640;s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG';s.view_settings.view_transform='AgX'
s.world.use_nodes=True
back=s.world.node_tree.nodes['Background'];back.inputs['Color'].default_value=(.14,.19,.27,1);back.inputs['Strength'].default_value=.65
build_forest()
skin=textured('Herobrine character skin','textures/herobrine.png')
steve=textured('Steve POV skin','textures/Steve.png')
eyes=solid('Herobrine eyes',(.9,.95,1),.35);red=solid('Hat red',(.5,.015,.02))
hero=build_hero(skin,eyes,red)
# Keyframes authored across the 25 seconds: walk, stop and two looks to Steve.
def progress(frame):
    if frame<75:return 0
    if frame<530:return (frame-75)/455*2.15
    if frame<780:return 2.15
    if frame<1290:return 2.15+(frame-780)/510*2.45
    return 4.6

def turn(frame):
    # Facing away while walking, then looking toward Steve while stopped.
    if frame<500:return math.pi
    if frame<570:return math.pi*(1-(frame-500)/70)
    if frame<720:return 0
    if frame<790:return math.pi*(frame-720)/70
    if frame<1260:return math.pi
    if frame<1340:return math.pi*(1-(frame-1260)/80)
    return 0
for frame in range(1,1501,10):
    moving = 75 <= frame < 500 or 790 <= frame < 1260
    phase=(frame-75)*math.pi/26
    stride=.38*math.sin(phase) if moving else 0
    # Straight legs only, with a small root adjustment for block-foot clearance.
    lift=max(0,.75*math.cos(stride)+.125*abs(math.sin(stride))-.75)
    hero['root'].location=(0,progress(frame)+1.2,lift)
    hero['root'].rotation_euler.z=turn(frame)
    hero['root'].keyframe_insert('location',frame=frame);hero['root'].keyframe_insert('rotation_euler',frame=frame)
    for i,leg in enumerate(hero['legs']):
        leg.rotation_euler.x=stride*(1 if i==0 else -1);leg.keyframe_insert('rotation_euler',frame=frame)
    for i,arm in enumerate(hero['arms']):
        arm.rotation_euler.x=-stride*.55*(1 if i==0 else -1);arm.keyframe_insert('rotation_euler',frame=frame)
    for i,elbow in enumerate(hero['elbows']):
        elbow.rotation_euler.x=(-.12 if i==0 else -.38);elbow.keyframe_insert('rotation_euler',frame=frame)
# Test prop: geometry follows the forearm; this remains a placeholder for the pack lantern.
lantern_mat=solid('Lantern luminous core',(1,.37,.05),1.7)
bpy.ops.mesh.primitive_cube_add(size=1);lantern=bpy.context.object;lantern.name='Temporary lantern';lantern.parent=hero['hand'];lantern.location=(0,0,-.13);lantern.scale=(.13,.13,.20);lantern.data.materials.append(lantern_mat)
light_data=bpy.data.lights.new('Lantern glow','POINT');light_data.energy=10;light_data.color=(1,.48,.2);light_data.shadow_soft_size=.5
light=bpy.data.objects.new('Lantern glow',light_data);bpy.context.collection.objects.link(light);light.parent=hero['hand'];light.location=(0,-.05,-.13)
# POV camera advances with Herobrine, without a separate visible Steve body.
bpy.ops.object.camera_add();cam=bpy.context.object;cam.name='Steve POV';s.camera=cam;cam.data.lens=30
for frame in range(1,1501,10):
    cam.location=(.16,progress(frame)-3.1,1.61)
    target=Vector((0,progress(frame)+1.2,1.38))
    cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.keyframe_insert('location',frame=frame);cam.keyframe_insert('rotation_euler',frame=frame)
# Steve arm parented in camera coordinates, not a duplicate third-person body.
arm=pivot('Steve POV arm rig',cam,(.29,-.33,-1.08));arm.rotation_euler=(math.pi/2,0,-.12);arm.scale=(.7,.7,.7)
skin_part('Steve visible forearm',arm,(0,0,0),(40,22),(4,6,4),steve)
for frame in range(1,1501,10):
    moving=75 <= frame < 500 or 790 <= frame < 1260
    arm.rotation_euler.x=math.pi/2+(.04*math.sin((frame-75)*math.pi/26) if moving else 0)
    arm.keyframe_insert('rotation_euler',frame=frame)
bpy.ops.object.light_add(type='AREA',location=(-3,-4,8));sun=bpy.context.object;sun.name='Evening sky fill';sun.data.energy=850;sun.data.size=9;sun.data.color=(.65,.76,1)
# Source dialogue tracks for scene 1. The individual files are genuine takes;
# timings are provisional and need review against final animation and subtitles.
sequence=s.sequence_editor_create()
for filename,frame in [('01-hero-01.wav',151),('01-steve-01.wav',331),('01-hero-02.wav',511),('01-steve-02.wav',691)]:
    strip=sequence.strips.new_sound(name=filename,filepath=str(ROOT/'BIGBROTHERMC_EP02'/'audio'/'lines'/filename),channel=1,frame_start=frame)
    strip.sound.pack()
# Keep still previews sourced from the 3D scene, not an otherwise empty VSE.
s.render.use_sequencer=False
# Save frame-accurate editable scene before rendering any previews.
s.frame_set(1);s.render.filepath=str(OUT/'forest_')
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'scene-01.blend'))
for frame in (120,630,1100):
    s.frame_set(frame);s.render.filepath=str(OUT/f'forest_{frame:04d}.png');bpy.ops.render.render(write_still=True)
print('WIP scene 1: 1500 frames authored, three QA stills rendered',flush=True)
