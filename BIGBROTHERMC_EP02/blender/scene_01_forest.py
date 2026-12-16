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
from characters import build_hero,pivot,skin_part,linearize
from environment import build_forest
from props import lantern as build_lantern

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
# The first and second walk use a 1.2 s alternating-step cycle. Smooth travel,
# visibly articulated knees and speed-matched stride arcs keep the cautious walk legible.
WALKS=((75,530,2.15),(790,1290,2.45))
WALK_PERIOD=72
STEP_FRAMES=WALK_PERIOD/2
LEG_LENGTH=.75

def smooth(t):
    t=max(0.0,min(1.0,t));return t*t*(3.0-2.0*t)

def segment(frame,start,end,distance):
    t=max(0.0,min(1.0,(frame-start)/(end-start)))
    p=distance*smooth(t)
    speed=distance*6.0*t*(1.0-t)*60.0/(end-start)
    peak=1.5*distance*60.0/(end-start)
    activity=speed/peak if peak else 0.0
    phase=2.0*math.pi*(frame-start)/WALK_PERIOD
    step_length=speed*STEP_FRAMES/60.0
    amplitude=math.asin(min(.95,step_length/(2.0*LEG_LENGTH)))*1.45
    return p,phase,activity,amplitude

def progress(frame):
    if frame<75:return 0.0
    if frame<=530:return segment(frame,75,530,2.15)[0]
    if frame<790:return 2.15
    if frame<=1290:return 2.15+segment(frame,790,1290,2.45)[0]
    return 4.6

def walk_state(frame):
    for start,end,distance in WALKS:
        if start<=frame<=end:return segment(frame,start,end,distance)
    return 0.0,0.0,0.0,0.0

def turn(frame):
    # Facing away while walking, then looking toward Steve between the walks.
    if frame<500:return math.pi
    if frame<570:return math.pi*(1-(frame-500)/70)
    if frame<720:return 0
    if frame<790:return math.pi*(frame-720)/70
    if frame<1260:return math.pi
    if frame<1340:return math.pi*(1-(frame-1260)/80)
    return 0
for frame in range(1,1501):
    _,phase,activity,amplitude=walk_state(frame)
    left_wave=math.sin(phase);right_wave=-left_wave
    stride_l=amplitude*left_wave;stride_r=amplitude*right_wave
    lift=.035*activity*(1.0-math.cos(2.0*phase))
    hero['root'].location=(0,progress(frame)+1.2,lift)
    hero['root'].rotation_euler.z=turn(frame)
    hero['root'].keyframe_insert('location',frame=frame)
    hero['root'].keyframe_insert('rotation_euler',index=2,frame=frame)
    hero['body'].rotation_euler.x=.025*activity*math.sin(2.0*phase)
    hero['body'].rotation_euler.z=.018*activity*left_wave
    hero['body'].keyframe_insert('rotation_euler',index=0,frame=frame)
    hero['body'].keyframe_insert('rotation_euler',index=2,frame=frame)
    hero['head'].rotation_euler.x=-.4*hero['body'].rotation_euler.x
    hero['head'].keyframe_insert('rotation_euler',index=0,frame=frame)
    for i,(leg,knee,wave) in enumerate(zip(hero['legs'],hero['knees'],(left_wave,right_wave))):
        angle=amplitude*wave
        leg.rotation_euler.x=angle;leg.keyframe_insert('rotation_euler',index=0,frame=frame)
        bend=.82*activity*max(0.0,-wave)
        knee.rotation_euler.x=bend;knee.keyframe_insert('rotation_euler',index=0,frame=frame)
    hero['arms'][0].rotation_euler.x=-stride_l*1.10
    hero['arms'][1].rotation_euler.x=-stride_r*.65
    for i,arm in enumerate(hero['arms']):
        arm.keyframe_insert('rotation_euler',index=0,frame=frame)
    for i,elbow in enumerate(hero['elbows']):
        elbow.rotation_euler.x=(-.12 if i==0 else -.38)
        elbow.keyframe_insert('rotation_euler',index=0,frame=frame)
# Block geometry and point light share the animated hand pivot.
build_lantern(hero['hand'])
# POV camera advances with Herobrine, without a separate visible Steve body.
bpy.ops.object.camera_add();cam=bpy.context.object;cam.name='Steve POV';s.camera=cam;cam.data.lens=30
for frame in range(1,1501):
    _,phase,activity,_=walk_state(frame)
    cam.location=(-2.0+.018*activity*math.sin(phase),progress(frame)-3.1,
                  1.61+.025*activity*(1.0-math.cos(2.0*phase)))
    target=Vector((0,progress(frame)+1.2,1.38))
    cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.keyframe_insert('location',frame=frame);cam.keyframe_insert('rotation_euler',frame=frame)
# Steve arm parented in camera coordinates, not a duplicate third-person body.
arm=pivot('Steve POV arm rig',cam,(.29,-.39,-1.1));arm.rotation_euler=(math.pi/2,0,-.12);arm.scale=(.52,.52,.52)
skin_part('Steve visible forearm',arm,(0,0,0),(40,22),(4,6,4),steve)
for frame in range(1,1501):
    _,phase,activity,_=walk_state(frame)
    arm.rotation_euler.x=math.pi/2+.065*activity*math.sin(phase)
    arm.keyframe_insert('rotation_euler',index=0,frame=frame)
bpy.ops.object.light_add(type='AREA',location=(-3,-4,8));sun=bpy.context.object;sun.name='Evening sky fill';sun.data.energy=850;sun.data.size=9;sun.data.color=(.65,.76,1)
# Source dialogue tracks for scene 1. The individual files are genuine takes;
# timings are provisional and need review against final animation and subtitles.
sequence=s.sequence_editor_create()
for filename,frame in [('01-hero-01.wav',151),('01-steve-01.wav',331),('01-hero-02.wav',511),('01-steve-02.wav',691)]:
    strip=sequence.strips.new_sound(name=filename,filepath=str(ROOT/'BIGBROTHERMC_EP02'/'audio'/'lines'/filename),channel=1,frame_start=frame)
    strip.sound.pack()
    strip.volume={'01-hero-01.wav':3.45,'01-hero-02.wav':3.95}.get(filename,1.0)
# These two Herobrine takes were recorded much quieter than the companion
# tracks; bring their peaks to roughly -5 dBFS without clipping.
# Keep authored cycles at the native 60 fps without Bézier easing between samples.
for obj in (hero['root'],hero['body'],hero['head'],*hero['legs'],*hero['knees'],*hero['arms'],*hero['elbows'],cam,arm):
    linearize(obj)
# Keep still previews sourced from the 3D scene, not an otherwise empty VSE.
s.render.use_sequencer=False
# Save frame-accurate editable scene before rendering any previews.
s.frame_set(1);s.render.filepath=str(OUT/'forest_')
bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'scene-01.blend'))
for frame in (120,630,1100):
    s.frame_set(frame);s.render.filepath=str(OUT/f'forest_{frame:04d}.png');bpy.ops.render.render(write_still=True)
print('WIP scene 1: 1500 frames authored, three QA stills rendered',flush=True)
