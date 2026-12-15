"""Interior/night/ending scene blocking, not a final edited or approved episode."""
import math,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bpy
from mathutils import Vector
from materials import textured,solid
from characters import build_hero,pivot,skin_part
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
door_pivot=pivot('Door hinge',None,(-.94,-2.48,0))
door=block('Shelter door',shared_box('Door mesh',wood),(0,0,0),(1.80,.12,1.95));door.parent=door_pivot;door.location=(.9,0,.975)
handle=block('Door handle',shared_box('Door handle mesh',iron),(0,0,0),(.08,.10,.12));handle.parent=door_pivot;handle.location=(1.55,-.10,1.0)
for frame,angle in ((8701,-1.25),(9000,0),(12600,0)):
    door_pivot.rotation_euler.z=angle;door_pivot.keyframe_insert('rotation_euler',frame=frame)
hero=build_hero(textured('Herobrine skin','textures/herobrine.png'),solid('Herobrine eyes',(.9,.95,1),.35),solid('Hat red',(.5,.015,.02)))
# Hero starts near fire, then lies on the left bed; interpolation is blocking.
poses=[(8701,(-.9,1.3,0),.4,0),(9800,(-.9,1.3,0),.4,0),(10300,(-1.45,1.1,0),0,0),(10600,(-1.45,1.0,.57),0,-math.pi/2),(11990,(-1.45,1.0,.57),0,-math.pi/2),(12240,(-1.45,1.1,0),0,0),(12600,(-1.45,1.1,0),0,0)]
for f,loc,yaw,rx in poses:
    hero['root'].location=loc;hero['root'].rotation_euler=(rx,0,yaw);hero['root'].keyframe_insert('location',frame=f);hero['root'].keyframe_insert('rotation_euler',frame=f)
# Head and forearm gestures for the brothers' conversation.
for f,a in ((8701,0),(9600,.12),(10000,0),(10600,.10),(10900,-.08),(11200,.08),(11600,0),(12000,0),(12240,-.25),(12600,-.25)):
    hero['head'].rotation_euler.z=a;hero['head'].keyframe_insert('rotation_euler',frame=f)
for f,a in ((8701,0),(9400,-.35),(9600,0),(10500,0),(11000,-.35),(11300,0),(12000,0),(12200,-.6),(12600,-.6)):
    hero['arms'][0].rotation_euler.x=a;hero['arms'][0].keyframe_insert('rotation_euler',frame=f)
    hero['elbows'][0].rotation_euler.x=a*.45;hero['elbows'][0].keyframe_insert('rotation_euler',frame=f)
bpy.ops.object.camera_add();cam=bpy.context.object;cam.name='Steve POV';cam.data.lens=22;s.camera=cam
shots=[(8701,(0,-1.85,1.62),(0,2.4,1.2)),(9800,(0,-1.15,1.62),(-.9,1.3,1.35)),(10500,(1.35,1.0,1.1),(-1.45,2.55,.8)),(11980,(1.35,1.0,.9),(-1.45,2.55,.8)),(12100,(1.45,1.1,.9),(0,-2.4,1.3)),(12600,(1.45,1.1,.9),(0,-2.4,1.3))]
for f,loc,target in shots:
    cam.location=loc;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler();cam.keyframe_insert('location',frame=f);cam.keyframe_insert('rotation_euler',frame=f)
arm=pivot('Steve POV arm rig',cam,(.29,-.39,-1.1));arm.rotation_euler=(math.pi/2,0,-.12);arm.scale=(.52,.52,.52)
skin_part('Steve visible forearm',arm,(0,0,0),(40,22),(4,6,4),textured('Steve skin','textures/Steve.png'))
bpy.ops.object.light_add(type='AREA',location=(0,0,2.65));bounce=bpy.context.object;bounce.name='Soft bounce';bounce.data.energy=45;bounce.data.color=(1,.73,.5);bounce.data.size=3
# Temporary ending title; it is in camera space and must be replaced by final 2D type.
bpy.ops.object.text_add();title=bpy.context.object;title.name='Ending title placeholder';title.data.body='TO BE\nCONTINUED';title.data.align_x='CENTER';title.data.align_y='CENTER';title.parent=cam;title.location=(0,.05,-1.6);title.scale=(.085,.085,.085);title.data.materials.append(solid('Ending title white',(.96,.96,.96),.8))
for frame,hide in ((8701,True),(12449,True),(12450,False),(12600,False)):
    title.hide_render=hide;title.keyframe_insert('hide_render',frame=frame)
# Provisional isolated lines; scene 7 takes are individually recorded.
seq=s.sequence_editor_create()
for filename,f in [('scene06-steve-a.wav',9000),('scene06-hero-a.wav',9200),('scene06-steve-b.wav',9380),('scene06-hero-b.wav',9650),('lines/07-steve-01.wav',10800),('lines/07-hero-01.wav',10900),('lines/07-steve-02.wav',11000),('lines/07-hero-02.wav',11240),('lines/07-steve-03.wav',11400),('lines/07-hero-03.wav',11510),('scene08-steve.wav',12120),('scene08-hero.wav',12360)]:
    strip=seq.strips.new_sound(name=filename,filepath=str(ROOT/'BIGBROTHERMC_EP02'/'audio'/filename),channel=1,frame_start=f);strip.sound.pack()
s.render.use_sequencer=False
s.frame_set(8701);s.render.filepath=str(OUT/'draft_');bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'scene-06-08.blend'))
for f in (9100,10800,12250):
    s.frame_set(f);s.render.filepath=str(OUT/f'draft_{f}.png');bpy.ops.render.render(write_still=True)
print('Scenes 6–8 blocked; camera continuity, sleep pose, door, dialogue and final title need revision.')
