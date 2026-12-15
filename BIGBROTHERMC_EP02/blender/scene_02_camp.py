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
from characters import build_hero,pivot,skin_part
from environment import build_forest,shared_box,block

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
for angle in (0,math.pi/2):
    bpy.ops.mesh.primitive_plane_add(size=1,location=(-2,6,.58),rotation=(math.pi/2,0,angle));o=bpy.context.object;o.name='Campfire flame';o.scale=(.75,.75,.75);o.data.materials.append(flame)
    for uv in o.data.uv_layers.active.data:uv.uv.y=.875+uv.uv.y*.125
fire=bpy.data.lights.new('Campfire glow','POINT');fire.energy=80;fire.color=(1,.4,.1);fire.shadow_soft_size=1
ob=bpy.data.objects.new('Campfire glow',fire);bpy.context.collection.objects.link(ob);ob.location=(-2,5.8,.7)
hero=build_hero(textured('Herobrine skin','textures/herobrine.png'),solid('Eyes',(.9,.95,1),.35),solid('Hat red',(.5,.015,.02)))
lantern_mat=solid('Temporary lantern light',(1,.37,.05),1.4)
bpy.ops.mesh.primitive_cube_add(size=1);lantern=bpy.context.object;lantern.name='Temporary lantern';lantern.parent=hero['hand'];lantern.location=(0,0,-.13);lantern.scale=(.13,.13,.20);lantern.data.materials.append(lantern_mat)
ld=bpy.data.lights.new('Lantern glow','POINT');ld.energy=10;ld.color=(1,.48,.2);ld.shadow_soft_size=.5;lo=bpy.data.objects.new('Lantern glow',ld);bpy.context.collection.objects.link(lo);lo.parent=hero['hand'];lo.location=(0,-.05,-.13)
# Continuous world positions at the join with scene 1; turning and path are draft.
for frame in range(1501,3001,10):
    t=frame-1501
    y=5.8 if t<720 else 5.8+min(1,(t-720)/570)*2.3
    walking=720<t<1290;stride=.34*math.sin((t-720)*math.pi/26) if walking else 0
    hero['root'].location=(0,y,max(0,.75*math.cos(stride)+.125*abs(math.sin(stride))-.75))
    if t<70:yaw=math.pi*(1-t/70)
    elif t<630:yaw=0
    elif t<720:yaw=math.pi*(t-630)/90
    else:yaw=math.pi
    hero['root'].rotation_euler.z=yaw;hero['root'].keyframe_insert('location',frame=frame);hero['root'].keyframe_insert('rotation_euler',frame=frame)
    for i,leg in enumerate(hero['legs']):leg.rotation_euler.x=stride*(1 if i==0 else -1);leg.keyframe_insert('rotation_euler',frame=frame)
    for i,arm in enumerate(hero['arms']):arm.rotation_euler.x=-stride*.5*(1 if i==0 else -1);arm.keyframe_insert('rotation_euler',frame=frame)
    hero['elbows'][1].rotation_euler.x=-.38;hero['elbows'][1].keyframe_insert('rotation_euler',frame=frame)
# Steve sees fire and snowman in the same world, then looks toward the lake.
bpy.ops.object.camera_add();cam=bpy.context.object;cam.name='Steve POV';cam.data.lens=28;s.camera=cam
for frame in range(1501,3001,10):
    t=frame-1501;progress=0 if t<720 else min(1,(t-720)/570)*2.3
    cam.location=(.16,1.5+progress,1.61)
    a=max(0,min(1,(t-1250)/150));target=Vector((a*3.0,5.8+progress+a*2,1.3*(1-a)+.1*a))
    cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler();cam.keyframe_insert('location',frame=frame);cam.keyframe_insert('rotation_euler',frame=frame)
arm=pivot('Steve POV arm rig',cam,(.29,-.33,-1.08));arm.rotation_euler=(math.pi/2,0,-.12);arm.scale=(.7,.7,.7)
skin_part('Steve visible forearm',arm,(0,0,0),(40,22),(4,6,4),textured('Steve skin','textures/Steve.png'))
bpy.ops.object.light_add(type='AREA',location=(-2,1,8));key=bpy.context.object;key.name='Dusk fill';key.data.energy=700;key.data.color=(.6,.73,1);key.data.size=9
s.frame_set(1501);s.render.filepath=str(OUT/'camp_');bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'scene-02.blend'))
for frame in (1700,2200,2850):
    s.frame_set(frame);s.render.filepath=str(OUT/f'camp_{frame:04d}.png');bpy.ops.render.render(write_still=True)
print('WIP scene 2 saved and three QA stills rendered')
