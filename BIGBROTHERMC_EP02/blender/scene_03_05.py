"""WIP: physically model lake mystery, storm and animated shelter construction.

Extends the real camp .blend. This is blocking, not final approved animation.
The mystery object exists in 3D; there is no fake Steve body or image overlay.
"""
import math, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bpy
from mathutils import Vector
from environment import shared_box, block
from materials import solid,textured
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'BIGBROTHERMC_EP02'/'previews'/'scene-03-05';OUT.mkdir(parents=True,exist_ok=True)
source=ROOT/'BIGBROTHERMC_EP02'/'previews'/'scene-02'/'scene-02.blend'
if not source.exists():raise SystemExit('Build scene 02 first')
bpy.ops.wm.open_mainfile(filepath=str(source));s=bpy.context.scene;s.name='03-05 - Mystery storm and construction WIP';s.frame_start=3001;s.frame_end=8700
hero=bpy.data.objects['Herobrine root'];cam=s.camera
# Remove old scene-specific animation before inserting new frame ranges.
for name in ('Herobrine root','Steve POV','Left hip','Right hip','Left shoulder','Right shoulder','Left elbow','Right elbow'):
    ob=bpy.data.objects.get(name)
    if ob and ob.animation_data:ob.animation_data_clear()
# Real specular ice responds to scene geometry; the shot needs visual review.
ice=bpy.data.materials.get('Frozen lake texture')
if ice:
    shader=ice.node_tree.nodes.get('Principled BSDF');shader.inputs['Roughness'].default_value=.08;shader.inputs['Metallic'].default_value=.75
# World-based shape at a distance in the direction of the lake, not a screen overlay.
# Opaque ice means this remains a physical distant silhouette, not a promised reflection.
shadow=solid('Mysterious silhouette material',(.008,.012,.025));mesh=shared_box('Shadow figure',shadow)
figure=block('Distant mysterious figure',mesh,(2.30,9.6,.85),(.50,.35,1.7))
head=block('Distant mysterious head',mesh,(2.30,9.6,1.85),(.48,.38,.48))
glint=solid('Mysterious figure eye glint',(.65,.8,1),1.0);eye_mesh=shared_box('Glint',glint)
eyes=[block('Mysterious eye',eye_mesh,(2.30+dx,9.4,1.90),(.09,.02,.055)) for dx in (-.12,.12)]
for ob in (figure,head,*eyes):
    for f,hidden in ((3001,True),(3200,True),(3201,False),(3540,False),(3541,True)):
        ob.hide_render=hidden;ob.keyframe_insert('hide_render',frame=f)
# Real geometry flakes. Their movement repeats through the storm; hidden elsewhere.
snow=solid('Falling snow',(.8,.9,1),.18);snowmesh=shared_box('Snowflake blocks',snow)
import random
rng=random.Random(287)
for i in range(100):
    x=rng.uniform(-6,6);y=rng.uniform(3,20);z=rng.uniform(.4,5)
    flake=block('Snowflake %03d'%i,snowmesh,(x,y,z),(.045,.045,.045))
    for f,hidden in ((3001,True),(4490,True),(4600,False),(8500,False),(8600,True)):
        flake.hide_render=hidden;flake.keyframe_insert('hide_render',frame=f)
    for k in range(8):
        f=4501+k*600;flake.location=(x+(k%2)*.4,y,z)
        flake.keyframe_insert('location',frame=f);flake.location=(x+1.1+(k%2)*.4,y-.35,z-4.5);flake.keyframe_insert('location',frame=f+599)
    for fc in flake.animation_data.action.fcurves if hasattr(flake.animation_data.action,'fcurves') else []:
        for key in fc.keyframe_points:key.interpolation='LINEAR'
# Shelter construction consists of individual physical blocks carried into place.
stone=textured('Construction stone','textures/stone.png');dirt=textured('Construction dirt','textures/dirt.png')
sm=shared_box('Construction stone',stone);dm=shared_box('Construction dirt',dirt)
targets=[]
# Same footprint and material layers as shelter.build_shelter(), translated
# by (0, 13.5, 0): front at y=11, rear at y=18, side walls x=±3.5.
for z in range(3):
    for x in range(-3,4):
        targets.append((x,18,z+.5))
        if abs(x)>1 or z==2:targets.append((x,11,z+.5))
    for y in range(11,18):
        for x in (-3.5,3.5):targets.append((x,y+.5,z+.5))
for x in range(-3,4):
    for y in range(11,18):targets.append((x,y+.5,3.5))
# Build adjacent blocks in each layer instead of jumping from front to back.
ordered=[];cursor=Vector((-3.5,9.5,0))
for height in (.5,1.5,2.5,3.5):
    remaining=[p for p in targets if p[2]==height]
    while remaining:
        choice=min(remaining,key=lambda p:(Vector(p)-cursor).length)
        remaining.remove(choice);ordered.append(choice);cursor=Vector(choice)
targets=ordered
# Left wrist gives a world-space contact point; the right hand keeps the lantern.
wrist=bpy.data.objects.new('Construction left hand',None);bpy.context.collection.objects.link(wrist)
wrist.parent=bpy.data.objects['Left elbow'];wrist.location=(0,0,-.375)
blocks=[]
for i,pos in enumerate(targets):
    obj=block('Building block %03d'%i,dm if pos[2]>2.0 else sm,pos)
    blocks.append((obj,pos))
# Physical stock/scaffolding, visible only during construction. Final contact and
# path planning still require visual review and improvement.
for x in (-5,-4,-3):
    for z in range(4):
        obj=block('Material stockpile',sm,(x,9.5,z+.5))
        for f,hide in ((3001,True),(6000,True),(6001,False)):
            obj.hide_render=hide;obj.keyframe_insert('hide_render',frame=f)
# Narrow the lens for the reflective-ice shot. The physical figure remains in
# the world, outside the cropped camera view; only reflected rays reach camera.
for f,lens in ((3001,28),(3200,28),(3340,70),(3550,70),(3900,28),(8700,28)):
    cam.data.lens=lens;cam.data.keyframe_insert('lens',frame=f)
# Keyframed POV and hero beats. Camera angles interpolate smoothly.
shots=[
(3001,(.16,3.8,1.61),(3,8,.2),(0,8.1,0),math.pi),
(3400,(.16,3.8,1.61),(1.10,6.2,.05),(0,8.1,0),math.pi),
(3900,(.16,3.8,1.61),(0,8.1,1.4),(0,8.1,0),0),
(4501,(.16,3.8,1.61),(0,8.1,1.4),(0,8.1,0),0),
(5200,(.16,5.5,1.61),(0,10,1.4),(0,10,0),math.pi),
(6001,(.16,7.5,1.61),(0,13,1.4),(0,11,0),math.pi),
(6900,(.16,2.5,1.7),(0,13,1.6),(-.8,11,0),math.pi),
(7900,(.16,2.5,1.7),(0,13,1.8),(-.8,11,0),math.pi),
(8700,(.16,8.5,1.61),(0,13,1.4),(-.8,11,0),math.pi)]
for frame,loc,target,hloc,yaw in shots:
    cam.location=loc;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler();cam.keyframe_insert('location',frame=frame);cam.keyframe_insert('rotation_euler',frame=frame)
    hero.location=hloc;hero.rotation_euler.z=yaw;hero.keyframe_insert('location',frame=frame);hero.keyframe_insert('rotation_euler',frame=frame)
# Each moving block follows the wrist with a consistent grip offset during
# its carry. Explicit keys make this editable; feet, return path and overhead
# scaffolding are still WIP and should not be described as finished animation.
shoulder=bpy.data.objects['Left shoulder'];elbow=bpy.data.objects['Left elbow']
for i,(obj,pos) in enumerate(blocks):
    start=6040+i*20;end=start+16
    x,y,z=pos
    # Near face of a block, reachable by the wrist; top courses need support.
    base=1.0 if z>3 else 0.0
    wrist_z=min(base+2.10,max(base+.80,z))
    theta=math.acos(max(-1,min(1,(1.46-(wrist_z-base))/.75)))
    # Root turns away from the camera: local shoulder x=-.375 -> world +.375.
    forward=.75*math.sin(theta)
    pickup=(x-.65,y-.25,z)
    for f,point in ((start,pickup),(end,pos)):
        hero.location=(point[0]-.375,point[1]+forward,base)
        hero.rotation_euler=(0,0,math.pi)
        hero.keyframe_insert('location',frame=f);hero.keyframe_insert('rotation_euler',frame=f)
        shoulder.rotation_euler.x=theta;shoulder.keyframe_insert('rotation_euler',frame=f)
        elbow.rotation_euler.x=0;elbow.keyframe_insert('rotation_euler',frame=f)
        obj.location=point;obj.keyframe_insert('location',frame=f)
    obj.location=pos;obj.keyframe_insert('location',frame=8700)
    for f,hide in ((3001,True),(start-1,True),(start,False)):
        obj.hide_render=hide;obj.keyframe_insert('hide_render',frame=f)
    # Linear carry keys ensure wrist and block follow the same straight path.
    action=obj.animation_data.action;bag=action.layers[0].strips[0].channelbag(obj.animation_data.action_slot)
    for fc in bag.fcurves:
        if fc.data_path=='location':
            for key in fc.keyframe_points:key.interpolation='LINEAR'
# Short rigid-leg strides while moving between placements. No knee joints.
for f in range(6040,6040+len(blocks)*20+16,5):
    phase=(f-6040)*math.pi/10
    for sign,name in ((1,'Left hip'),(-1,'Right hip')):
        leg=bpy.data.objects[name];leg.rotation_euler.x=.26*math.sin(phase)*sign
        leg.keyframe_insert('rotation_euler',frame=f)
# The same interpolation on the carrier removes Bézier overshoot while holding.
for part in (hero,shoulder,elbow):
    action=part.animation_data.action;bag=action.layers[0].strips[0].channelbag(part.animation_data.action_slot)
    for fc in bag.fcurves:
        for key in fc.keyframe_points:
            if key.co.x>=6001:key.interpolation='LINEAR'
s.frame_set(3001);s.render.filepath=str(OUT/'draft_');bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'scene-03-05.blend'))
for f in (3400,5200,6900,8400):
    s.frame_set(f);s.render.filepath=str(OUT/f'draft_{f}.png');bpy.ops.render.render(write_still=True)
print('Built scenes 3–5: wrist-linked carry blocking; staging, gait, scaffold and reflection remain WIP.')
