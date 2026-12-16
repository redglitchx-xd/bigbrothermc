"""Interior/night/ending scene blocking, not a final edited or approved episode."""
import math,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bpy
from mathutils import Vector
from materials import textured,solid
from characters import build_hero,pivot,skin_part,linearize
from shelter import build_shelter
from environment import shared_box,block
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'BIGBROTHERMC_EP02'/'previews'/'scene-06-08';OUT.mkdir(parents=True,exist_ok=True)
bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
s=bpy.context.scene;s.name='06-08 - Shelter night and ending WIP';s.frame_start=8701;s.frame_end=12600;s.render.fps=60
s.render.engine='CYCLES';s.cycles.samples=8;s.cycles.use_denoising=True
s.render.resolution_x=360;s.render.resolution_y=640;s.render.resolution_percentage=100;s.render.image_settings.file_format='PNG';s.view_settings.view_transform='AgX'
s.world.use_nodes=True;s.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.10,.14,.23,1);s.world.node_tree.nodes['Background'].inputs['Strength'].default_value=.35
build_shelter()
# A real hinged door closes the former empty opening. Pivot is on the left jamb.
wood=textured('Door spruce plank','textures/spruce_planks.png'); iron=solid('Door handle iron',(.12,.13,.14))
# Two leaves span the full 3-block opening, with hinges on the jambs.
door_mesh=shared_box('Door mesh',wood);handle_mesh=shared_box('Door handle mesh',iron)
for side in (-1,1):
    door_pivot=pivot('Door hinge left' if side<0 else 'Door hinge right',None,(side*1.49,-2.48,0))
    door=block('Shelter door leaf',door_mesh,(0,0,0),(1.48,.12,1.95));door.parent=door_pivot;door.location=(-side*.74,0,.975)
    handle=block('Door handle',handle_mesh,(0,0,0),(.08,.10,.12));handle.parent=door_pivot;handle.location=(-side*1.30,-.10,1.0)
    for frame,angle in ((8701,side*1.1),(9000,0),(12600,0)):
        door_pivot.rotation_euler.z=angle;door_pivot.keyframe_insert('rotation_euler',frame=frame)
hero=build_hero(textured('Herobrine skin','textures/herobrine.png'),solid('Herobrine eyes',(.9,.95,1),.35),solid('Hat red',(.5,.015,.02)))
# Hero starts near fire, then lies on the left bed; interpolation is blocking.
poses=[(8701,(-.9,1.3,0),.4,0),(9800,(-.9,1.3,0),.4,0),(10300,(-1.45,1.1,0),0,0),(10600,(-1.45,1.0,.68),0,-math.pi/2),(11990,(-1.45,1.0,.68),0,-math.pi/2),(12240,(-1.45,1.1,0),0,0),(12600,(-1.45,1.1,0),0,0)]
for f,loc,yaw,rx in poses:
    hero['root'].location=loc;hero['root'].rotation_euler=(rx,0,yaw);hero['root'].keyframe_insert('location',frame=f);hero['root'].keyframe_insert('rotation_euler',frame=f)
# Head and forearm gestures for the brothers' conversation.
for f,a in ((8701,0),(9600,.12),(10000,0),(10600,.10),(10900,-.08),(11200,.08),(11600,0),(12000,0),(12240,-.25),(12600,-.25)):
    hero['head'].rotation_euler.z=a;hero['head'].keyframe_insert('rotation_euler',index=2,frame=f)
    hero['head'].location.y=(-.09 if 10600<=f<=12000 else 0);hero['head'].keyframe_insert('location',frame=f)
# Small, word-timed nods and sympathetic movement make the sleeping exchange live.
# Key individual Euler components so the dialogue turns above do not overwrite nods.
for f,a in ((10500,0),(10800,.04),(10900,0),(11200,0),(11225,-.55),(11270,.26),(11335,0),(11500,0),(11510,-.46),(11565,.22),(11635,0),(12000,0),(12240,0),(12310,0),(12335,-.25),(12365,.12),(12410,0),(12600,0)):
    hero['head'].rotation_euler.x=a;hero['head'].keyframe_insert('rotation_euler',index=0,frame=f)
for f,a in ((10500,0),(11200,0),(11225,.12),(11270,-.06),(11335,0),(11500,0),(11510,.10),(11565,-.05),(11635,0),(12000,0)):
    hero['head'].rotation_euler.y=a;hero['head'].keyframe_insert('rotation_euler',index=1,frame=f)
for f,a in ((8701,0),(9400,-.35),(9600,0),(10500,0),(11000,-.35),(11300,0),(12000,0),(12200,-.6),(12600,-.6)):
    hero['arms'][0].rotation_euler.x=a;hero['arms'][0].keyframe_insert('rotation_euler',frame=f)
    hero['elbows'][0].rotation_euler.x=a*.45;hero['elbows'][0].keyframe_insert('rotation_euler',frame=f)
for f,a in ((11300,0),(11500,0),(11510,-.46),(11570,-.25),(11635,0),(12000,0)):
    hero['arms'][0].rotation_euler.x=a;hero['arms'][0].keyframe_insert('rotation_euler',frame=f)
    hero['elbows'][0].rotation_euler.x=a*.55;hero['elbows'][0].keyframe_insert('rotation_euler',frame=f)
bpy.ops.object.camera_add();cam=bpy.context.object;cam.name='Steve POV';cam.data.lens=22;s.camera=cam
shots=[
    (8701,(0,-5.65,1.62),(0,.5,1.2)),
    (8800,(0,-3.35,1.62),(0,1.8,1.2)),
    (8900,(0,-1.85,1.62),(0,2.4,1.2)),
    (9000,(0,-1.85,1.62),(0,2.4,1.2)),
    (9800,(0,-1.15,1.62),(-.9,1.3,1.35)),
    (10500,(1.05,1.15,1.85),(-1.45,2.65,.73)),
    (11980,(1.05,1.15,1.85),(-1.45,2.65,.73)),
    (12100,(1.45,1.1,.9),(0,-2.4,1.3)),
    (12250,(1.45,1.1,.9),(0,-2.4,1.3)),
    # Hold through the setup, then push in during the exact motion-QC interval
    # before cutting to Herobrine's reply at frame 12310.
    (12290,(1.42,1.02,.91),(0,-2.4,1.3)),
    (12309,(1.23,.56,.96),(0,-2.4,1.3)),
    (12410,(1.45,1.1,.9),(0,-2.4,1.3)),
    (12600,(1.45,1.1,.9),(0,-2.4,1.3)),
]
for f,loc,target in shots:
    cam.location=loc;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler();cam.keyframe_insert('location',frame=f);cam.keyframe_insert('rotation_euler',frame=f)
# Use intentional POV cuts for the final exchange rather than flying the camera
# four metres across the room and back in under two seconds.
bpy.ops.object.camera_add();reaction=bpy.context.object;reaction.name='Steve POV - Herobrine reaction';reaction.data.lens=22
reaction.location=(.30,-1.5,1.65);reaction.rotation_euler=(Vector((-1.45,1.1,1.55))-reaction.location).to_track_quat('-Z','Y').to_euler()
s.camera=cam
for frame,label,camera in ((8701,'Enter through open shelter door',cam),(12100,'Listen at closed door',cam),(12310,'Herobrine answers',reaction),(12410,'Return to the door',cam)):
    marker=s.timeline_markers.new(label,frame=frame);marker.camera=camera
arm=pivot('Steve POV arm rig',cam,(.29,-.39,-1.1));arm.rotation_euler=(math.pi/2,0,-.12);arm.scale=(.52,.52,.52)
skin_part('Steve visible forearm',arm,(0,0,0),(40,22),(4,6,4),textured('Steve skin','textures/Steve.png'))
bpy.ops.object.light_add(type='AREA',location=(0,0,2.65));bounce=bpy.context.object;bounce.name='Soft bounce';bounce.data.energy=45;bounce.data.color=(1,.73,.5);bounce.data.size=3
# Provisional isolated lines; scene 7 takes are individually recorded.
seq=s.sequence_editor_create()
dialogue_gains={'scene06-steve-a.wav':1.08,'scene06-hero-a.wav':.72,'scene06-steve-b.wav':.88,'scene06-hero-b.wav':.74,
                'lines/07-steve-01.wav':.92,'lines/07-hero-01.wav':3.84,'lines/07-steve-02.wav':.87,
                'lines/07-hero-02.wav':.76,'lines/07-steve-03.wav':.94,'lines/07-hero-03.wav':.67,
                'scene08-steve.wav':1.29,'scene08-hero.wav':.74}
for filename,f in [('scene06-steve-a.wav',9000),('scene06-hero-a.wav',9200),('scene06-steve-b.wav',9380),('scene06-hero-b.wav',9650),('lines/07-steve-01.wav',10800),('lines/07-hero-01.wav',10900),('lines/07-steve-02.wav',11000),('lines/07-hero-02.wav',11240),('lines/07-steve-03.wav',11400),('lines/07-hero-03.wav',11510),('scene08-steve.wav',12120),('scene08-hero.wav',12360)]:
    strip=seq.strips.new_sound(name=filename,filepath=str(ROOT/'BIGBROTHERMC_EP02'/'audio'/filename),channel=1,frame_start=f)
    strip.sound.pack();strip.volume=dialogue_gains[filename]
s.render.use_sequencer=False
s.frame_set(8701);s.render.filepath=str(OUT/'draft_');bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'scene-06-08.blend'))
for f in (9100,10800,12250):
    s.frame_set(f);s.render.filepath=str(OUT/f'draft_{f}.png');bpy.ops.render.render(write_still=True)
print('Scenes 6–8 blocked; camera continuity, sleep pose, door, dialogue and final title need revision.')
