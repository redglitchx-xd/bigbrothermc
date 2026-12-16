"""Second scene rough blocking: shared forest, frozen lake, campfire and snowman.

Builds an editable 1500-frame Blender scene and three preview stills. No final
voice, snowstorm, scene transition or approved animation in this prototype.
"""
import math,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bpy
from mathutils import Vector
from materials import solid,textured
from characters import build_hero,pivot,skin_part,linearize
from environment import build_forest,shared_box,block
from props import lantern as build_lantern

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'BIGBROTHERMC_EP02'/'previews'/'scene-02';OUT.mkdir(parents=True,exist_ok=True)
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
s=bpy.context.scene;s.name='02 - Camp and frozen lake WIP'
s.frame_start=1501;s.frame_end=3000;s.render.fps=60;s.render.engine='CYCLES';s.cycles.samples=8;s.cycles.use_denoising=True
s.render.resolution_x=360;s.render.resolution_y=640;s.render.resolution_percentage=100;s.render.image_settings.file_format='PNG';s.view_settings.view_transform='AgX'
s.world.use_nodes=True;world=s.world.node_tree.nodes['Background'];world.inputs['Color'].default_value=(.09,.14,.24,1);world.inputs['Strength'].default_value=.6
build_forest()
# Turn a region of the shared flat ground into the frozen lake.
for ob in list(bpy.context.scene.objects):
    if ob.name.startswith('Snow ground block') and 1<=ob.location.x<=6 and 6<=ob.location.y<=11:
        bpy.data.objects.remove(ob,do_unlink=True)
ice=textured('Frozen lake texture','textures/ice.png'); ice_bsdf=ice.node_tree.nodes.get('Principled BSDF');ice_bsdf.inputs['Roughness'].default_value=.32
icebox=shared_box('Frozen lake',ice)
for x in range(1,7):
    for y in range(6,12):block('Lake ice block',icebox,(x,y,-.5))
# Snowman made of block forms. Face is directed towards the main path (-Y).
white=solid('Snowman snow',(.77,.84,.9));brown=solid('Snowman branches',(.19,.09,.035));black=solid('Snowman eyes',(.015,.015,.02));orange=solid('Snowman carrot',(.9,.25,.03))
wm=shared_box('Snowman snow',white);bm=shared_box('Snowman branches',brown);km=shared_box('Snowman eyes',black);om=shared_box('Snowman carrot',orange)
block('Snowman base',wm,(3,5.35,.38),(.76,.76,.76));block('Snowman torso',wm,(3,5.35,.94),(.6,.6,.5));block('Snowman head',wm,(3,5.35,1.43),(.5,.5,.5))
for x in (2.89,3.11):block('Snowman eye',km,(x,5.093,1.48),(.06,.02,.06))
block('Snowman carrot',om,(3,5.0,1.38),(.1,.22,.1))
for side in (-1,1):block('Snowman arm',bm,(3+side*.5,5.35,1),(.55,.075,.075))
# Campfire flame uses existing sprite map and a warm point light. Static for now.
logs=textured('Campfire log','textures/campfire_log.png');flame=textured('Campfire sprite','textures/campfire_fire.png',alpha=True,emission=1.2);logmesh=shared_box('Campfire log',logs)
for dx in (-.27,.27):block('Campfire logs',logmesh,(-2+dx,6,.12),(.3,.75,.24))
flames=[]
for angle in (0,math.pi/2):
    bpy.ops.mesh.primitive_plane_add(size=1,location=(-2,6,.58),rotation=(math.pi/2,0,angle));o=bpy.context.object;o.name='Campfire flame';o.scale=(.75,.75,.75);o.data.materials.append(flame);flames.append((o,angle))
    for uv in o.data.uv_layers.active.data:uv.uv.y=.875+uv.uv.y*.125
fire=bpy.data.lights.new('Campfire glow','POINT');fire.energy=80;fire.color=(1,.4,.1);fire.shadow_soft_size=1
ob=bpy.data.objects.new('Campfire glow',fire);bpy.context.collection.objects.link(ob);ob.location=(-2,5.8,.7)
# A restrained 2 Hz ember flicker gives the static sprite/light a continuous cue.
for frame in range(1501,3001,6):
    energy=78+12*math.sin(frame*.17)+7*math.sin(frame*.39)+3*math.sin(frame*.73)
    fire.energy=max(52,energy);fire.keyframe_insert(data_path='energy',frame=frame)
    for i,(obj,angle) in enumerate(flames):
        scale=.75*(1+.08*math.sin(frame*.21+i*1.7))
        obj.scale=(scale,.75,scale);obj.keyframe_insert('scale',frame=frame)
        obj.rotation_euler.z=angle+.025*math.sin(frame*.31+i);obj.keyframe_insert('rotation_euler',index=2,frame=frame)
linearize(fire);linearize(ob);[linearize(obj) for obj,_ in flames]
hero=build_hero(textured('Herobrine skin','textures/herobrine.png'),solid('Eyes',(.9,.95,1),.35),solid('Hat red',(.5,.015,.02)))
build_lantern(hero['hand'])
# The camp approach keeps scene-1's endpoint, but uses a speed-matched 1.2 s
# gait and real knee flex instead of a low-amplitude straight-leg shuffle.
WALK_START,WALK_END=2221,2551
WALK_PERIOD=72;STEP_FRAMES=WALK_PERIOD/2;LEG_LENGTH=.75

def smooth(t):
    t=max(0.0,min(1.0,t));return t*t*(3.0-2.0*t)

def camp_walk(frame):
    if not WALK_START<=frame<=WALK_END:return 0.0,0.0,0.0,0.0
    t=(frame-WALK_START)/(WALK_END-WALK_START)
    speed=2.3*6.0*t*(1.0-t)*60.0/(WALK_END-WALK_START)
    peak=1.5*2.3*60.0/(WALK_END-WALK_START)
    activity=speed/peak if peak else 0.0
    phase=2.0*math.pi*(frame-WALK_START)/WALK_PERIOD
    stride=math.asin(min(.95,speed*STEP_FRAMES/(60.0*2.0*LEG_LENGTH)))*1.08
    return 2.3*smooth(t),phase,activity,stride

for frame in range(1501,3001):
    t=frame-1501;travel,phase,activity,amplitude=camp_walk(frame)
    y=5.8+travel;left_wave=math.sin(phase);right_wave=-left_wave
    stride_l=amplitude*left_wave;stride_r=amplitude*right_wave
    lift=.025*activity*(1.0-math.cos(2.0*phase))
    hero['root'].location=(0,y,lift)
    if t<70:yaw=math.pi*(1-t/70)
    elif t<630:yaw=0
    elif t<720:yaw=math.pi*(t-630)/90
    else:yaw=math.pi
    hero['root'].rotation_euler.z=yaw
    hero['root'].keyframe_insert('location',frame=frame);hero['root'].keyframe_insert('rotation_euler',index=2,frame=frame)
    hero['body'].rotation_euler.x=.025*activity*math.sin(2.0*phase)
    hero['body'].rotation_euler.z=.018*activity*left_wave
    hero['body'].keyframe_insert('rotation_euler',index=0,frame=frame);hero['body'].keyframe_insert('rotation_euler',index=2,frame=frame)
    hero['head'].rotation_euler.x=-.4*hero['body'].rotation_euler.x
    hero['head'].keyframe_insert('rotation_euler',index=0,frame=frame)
    for leg,knee,wave in zip(hero['legs'],hero['knees'],(left_wave,right_wave)):
        leg.rotation_euler.x=amplitude*wave;leg.keyframe_insert('rotation_euler',index=0,frame=frame)
        knee.rotation_euler.x=.62*activity*max(0.0,-wave);knee.keyframe_insert('rotation_euler',index=0,frame=frame)
    hero['arms'][0].rotation_euler.x=-stride_l*.85
    hero['arms'][1].rotation_euler.x=-stride_r*.35
    for arm in hero['arms']:arm.keyframe_insert('rotation_euler',index=0,frame=frame)
    for i,elbow in enumerate(hero['elbows']):
        elbow.rotation_euler.x=(-.12 if i==0 else -.38);elbow.keyframe_insert('rotation_euler',index=0,frame=frame)
for obj in (hero['root'],hero['body'],hero['head'],*hero['legs'],*hero['knees'],*hero['arms'],*hero['elbows']):
    linearize(obj)
# Steve sees fire and snowman in the same world, then looks toward the lake.
bpy.ops.object.camera_add();cam=bpy.context.object;cam.name='Steve POV';cam.data.lens=28;s.camera=cam
# Deliberate look toward fire, snowman and then the lake; camera returns to the
# shared starting pose at the cut before surveying the surroundings.
cam_shots=[
    (1501,(.16,1.5,1.61),(0,5.8,1.3)),
    (1800,(.16,1.5,1.61),(-2,6,.8)),
    (2070,(.16,1.5,1.61),(-2,6,.8)),
    # Start on the walker, widen through the approach, then finish the reveal on the snowman.
    (2221,(-.8,1.5,1.61),(0,5.8,1.15)),
    (2260,(-.8,1.5,1.61),(1.4,5.7,1.1)),
    (2300,(.16,1.5,1.61),(3,5.35,1.05)),
    (2500,(.16,2.1,1.61),(3,5.35,1.05)),
    (2700,(.16,3.4,1.61),(0,8,1.3)),
    (3000,(.16,3.8,1.61),(3,8,.2)),
]
for frame,location,target in cam_shots:
    cam.location=location
    cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler()
    cam.keyframe_insert('location',frame=frame);cam.keyframe_insert('rotation_euler',frame=frame)
# Follow the walker first, widen briefly to include the snowman, then settle on it.
for frame,lens in ((1501,28),(2070,28),(2221,24),(2260,16),(2300,24),(2500,28),(2700,28),(3000,28)):
    cam.data.lens=lens;cam.data.keyframe_insert(data_path='lens',frame=frame)
linearize(cam);linearize(cam.data)
arm=pivot('Steve POV arm rig',cam,(.29,-.39,-1.1));arm.rotation_euler=(math.pi/2,0,-.12);arm.scale=(.52,.52,.52)
skin_part('Steve visible forearm',arm,(0,0,0),(40,22),(4,6,4),textured('Steve skin','textures/Steve.png'))
bpy.ops.object.light_add(type='AREA',location=(-2,1,8));key=bpy.context.object;key.name='Dusk fill';key.data.energy=700;key.data.color=(.6,.73,1);key.data.size=9
s.frame_set(1501);s.render.filepath=str(OUT/'camp_');bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'scene-02.blend'))
for frame in (1900,2400,2850):
    s.frame_set(frame);s.render.filepath=str(OUT/f'camp_{frame:04d}.png');bpy.ops.render.render(write_still=True)
print('WIP scene 2 saved and three QA stills rendered')
