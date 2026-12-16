"""WIP: physically model lake mystery, storm and animated shelter construction.

Extends the real camp .blend. This is blocking, not final approved animation.
The mystery object exists in 3D; there is no fake Steve body or image overlay.
"""
import math, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
import bpy
from mathutils import Vector, Matrix
from environment import shared_box, block
from materials import solid,textured
from characters import pivot,linearize
ROOT=Path(__file__).resolve().parents[2];OUT=ROOT/'BIGBROTHERMC_EP02'/'previews'/'scene-03-05';OUT.mkdir(parents=True,exist_ok=True)
source=ROOT/'BIGBROTHERMC_EP02'/'previews'/'scene-02'/'scene-02.blend'
if not source.exists():raise SystemExit('Build scene 02 first')
bpy.ops.wm.open_mainfile(filepath=str(source));s=bpy.context.scene;s.name='03-05 - Mystery storm and construction WIP';s.frame_start=3001;s.frame_end=8700
hero=bpy.data.objects['Herobrine root'];cam=s.camera
# Open a clear work perimeter only for the construction passage. The same trees
# remain present for the earlier forest and ice-reflection shots.
construction_tree_centers=((-4,8),(-7,11),(6,9),(9,12),(-4,14),(4,14),(-8,17),(8,17),(-3,19),(3,19),(4,5),(5,5),(-9,9),(-5,24),(5,24))
def key_hidden(obj,keys):
    for frame,hidden in keys:
        obj.hide_render=hidden;obj.keyframe_insert(data_path='hide_render',frame=frame)
for ob in s.objects:
    if ob.name.startswith('Spruce trunk block'):
        x,y=ob.location.x,ob.location.y
        if any(abs(x-cx)<1e-4 and abs(y-cy)<1e-4 for cx,cy in construction_tree_centers):
            key_hidden(ob,((6000,False),(6001,True)))
    elif ob.name.startswith(('Spruce bough block','Snow on bough')):
        x,y,z=ob.location
        if z>=2.0 and any((x-cx)**2+(y-cy)**2<=2.7**2 for cx,cy in construction_tree_centers):
            key_hidden(ob,((6000,False),(6001,True)))
# Scenes 3–5 use third-person blocking. Hide the inherited camera-parented
# forearm throughout this scene so it cannot intrude at the frame edges.
pov_forearm=bpy.data.objects.get('Steve visible forearm')
if pov_forearm:key_hidden(pov_forearm,((3001,True),(8700,True)))
# The lantern frame and its point light combine into an unintended pale F-shaped
# glyph on the polished lake. Keep the practical visible to the camera, but
# exclude all lantern components from glossy rays in this scene; there are no
# other polished surfaces where the lost lantern reflection is needed.
lantern_parts=[ob for ob in hero.children_recursive if ob.name.startswith('Lantern ')]
for ob in lantern_parts:ob.visible_glossy=False
# Remove old scene-specific animation before inserting new frame ranges.
for name in ('Herobrine root','Steve POV','Left hip','Right hip','Left shoulder','Right shoulder','Left elbow','Right elbow'):
    ob=bpy.data.objects.get(name)
    if ob and ob.animation_data:ob.animation_data_clear()
# Real specular ice responds to scene geometry; the shot needs visual review.
ice=bpy.data.materials.get('Frozen lake texture')
if ice:
    shader=ice.node_tree.nodes.get('Principled BSDF')
    if 'Coat Weight' in shader.inputs:shader.inputs['Coat Weight'].default_value=.65
    if 'Coat Roughness' in shader.inputs:shader.inputs['Coat Roughness'].default_value=.04
    # The mystery beat uses dielectric, near-polished ice with a clear coat.
    # Frost returns after the shot; the metallic shortcut made the reflection muddy.
    for frame,roughness,metallic,coat,coat_roughness in ((3001,.34,0.0,.18,.18),(3150,.34,0.0,.18,.18),(3151,.018,0.0,.88,.015),(3650,.018,0.0,.88,.015),(3651,.42,0.0,.22,.22),(6001,.42,0.0,.22,.22),(8700,.42,0.0,.22,.22)):
        shader.inputs['Roughness'].default_value=roughness;shader.inputs['Metallic'].default_value=metallic
        shader.inputs['Coat Weight'].default_value=coat;shader.inputs['Coat Roughness'].default_value=coat_roughness
        for input_name in ('Roughness','Metallic','Coat Weight','Coat Roughness'):
            ice.node_tree.keyframe_insert(data_path=f'nodes["Principled BSDF"].inputs["{input_name}"].default_value',frame=frame)
    if 'Specular IOR Level' in shader.inputs:shader.inputs['Specular IOR Level'].default_value=1.0
# One continuous, slightly submerged, polished ice sheet joins the tiled pond.
bpy.ops.mesh.primitive_plane_add(size=1,location=(2.5,8.5,.003))
mirror=bpy.context.object;mirror.name='Continuous reflective frozen lake';mirror.scale=(9.0,6.0,1);mirror.data.materials.append(ice);mirror.data.update()
# World-based shape at a distance in the direction of the lake, not a screen overlay.
# Opaque ice means this remains a physical distant silhouette, not a promised reflection.
shadow=solid('Mysterious silhouette material',(.012,.026,.065),.02);shadow_bsdf=shadow.node_tree.nodes.get('Principled BSDF');shadow_bsdf.inputs['Roughness'].default_value=.62
if 'Emission Color' in shadow_bsdf.inputs:
    shadow_bsdf.inputs['Emission Color'].default_value=(.018,.045,.12,1)
    shadow_bsdf.inputs['Emission Strength'].default_value=1.1
head_shadow=solid('Mysterious head material',(.025,.052,.11),.02);head_bsdf=head_shadow.node_tree.nodes.get('Principled BSDF');head_bsdf.inputs['Roughness'].default_value=.58
if 'Emission Color' in head_bsdf.inputs:
    head_bsdf.inputs['Emission Color'].default_value=(.035,.075,.17,1)
    head_bsdf.inputs['Emission Strength'].default_value=.9
mesh=shared_box('Shadow figure',shadow);head_mesh=shared_box('Shadow head',head_shadow)
# Separate head, shoulders, torso and legs read as a person rather than one pale rectangle.
figure=block('Distant mysterious figure',mesh,(2.30,13.0,1.12),(.62,.34,1.05))
head=block('Distant mysterious head',head_mesh,(2.30,13.0,1.98),(.66,.42,.66))
limbs=[block('Distant figure arm',mesh,(2.30+dx,13.0,1.10),(.22,.32,.96)) for dx in (-.51,.51)]
limbs += [block('Distant figure leg',mesh,(2.30+dx,13.0,.34),(.24,.34,.68)) for dx in (-.17,.17)]
glint=solid('Mysterious figure eye glint',(.38,.58,.92),.30);eye_mesh=shared_box('Glint',glint)
eyes=[block('Mysterious eye',eye_mesh,(2.30+dx,12.78,2.00),(.105,.025,.075)) for dx in (-.17,.17)]
reflection_parts=(figure,head,*limbs,*eyes)
for ob in reflection_parts:
    # Exclude the actual body from primary camera rays only. Cycles glossy rays
    # can still strike the real geometry and produce its ice reflection.
    ob.visible_camera=False;ob.visible_glossy=True
    for f,hidden in ((3001,True),(3150,True),(3151,False),(3650,False),(3651,True)):
        ob.hide_render=hidden;ob.keyframe_insert('hide_render',frame=f)
# A measured lateral glide in the hidden physical figure animates only its
# glossy mirror image, so the reflection-reveal beat reads as alive without
# showing a body in direct camera rays.
for ob in reflection_parts:
    rest_x=ob.location.x
    for frame,dx in ((3151,0.0),(3390,0.0),(3413,.55),(3440,.55),(3500,0.0),(3650,0.0)):
        ob.location.x=rest_x+dx;ob.keyframe_insert('location',index=0,frame=frame)
    if ob.animation_data:
        action=ob.animation_data.action;bag=action.layers[0].strips[0].channelbag(ob.animation_data.action_slot)
        for curve in bag.fcurves:
            if curve.data_path=='location' and curve.array_index==0:
                for key in curve.keyframe_points:key.interpolation='LINEAR'
# Restrained blue self-illumination keeps the physically reflected silhouette
# readable through the dark ice without using an image or screen overlay.
# Real geometry flakes. Their movement repeats through the storm; hidden elsewhere.
snow=solid('Falling snow',(.8,.9,1),.18);snowmesh=shared_box('Snowflake blocks',snow)
import random
rng=random.Random(287)
for i in range(240):
    x=rng.uniform(-6,6);y=rng.uniform(3,20);period=rng.randint(180,300);phase0=rng.randrange(period)
    flake=block('Snowflake %03d'%i,snowmesh,(x,y,5.0),(.075,.075,.075))
    for f,hidden in ((3001,True),(4490,True),(4501,False),(8600,True)):
        flake.hide_render=hidden;flake.keyframe_insert('hide_render',frame=f)
    # Staggered sawtooth fall cycles distribute resets in time so the gust does
    # not visibly pop 240 flakes back to the cloud layer on one shared frame.
    for f in range(4501,8701,5):
        t=((f-4501+phase0)%period)/period
        drift=.24*math.sin(2.0*math.pi*t+i*.41)
        flake.location=(x+drift,y-.65*t,5.0-4.5*t)
        flake.keyframe_insert('location',frame=f)
    action=flake.animation_data.action;bag=action.layers[0].strips[0].channelbag(flake.animation_data.action_slot)
    for fc in bag.fcurves:
        if fc.data_path=='location':
            for key in fc.keyframe_points:key.interpolation='LINEAR'
"""Temporary broad cool key on the outdoor shelter site. It is staged high and
outside the doorway so block construction reads in the winter dusk rather than
falling into the unlit tree shadows.
"""
bpy.ops.object.light_add(type='AREA',location=(0,7,7));site_fill=bpy.context.object;site_fill.name='Shelter construction moon fill';site_fill.data.energy=1800;site_fill.data.color=(.56,.70,1);site_fill.data.shape='DISK';site_fill.data.size=8
site_fill.rotation_euler=(Vector((0,14,.8))-site_fill.location).to_track_quat('-Z','Y').to_euler()
for f,hidden in ((3001,True),(6000,True),(6001,False),(8700,False)):
    site_fill.hide_render=hidden;site_fill.keyframe_insert('hide_render',frame=f)
# A soft interior bounce reaches the worker under the growing roof instead of
# leaving frame 8400 as a silhouette beneath the dark ceiling.
bpy.ops.object.light_add(type='AREA',location=(0,14,2.45));interior_fill=bpy.context.object
interior_fill.name='Shelter construction interior bounce';interior_fill.data.energy=1050
interior_fill.data.color=(.78,.86,1.0);interior_fill.data.shape='DISK';interior_fill.data.size=5.0
for f,hidden in ((3001,True),(6000,True),(6001,False),(8700,False)):
    interior_fill.hide_render=hidden;interior_fill.keyframe_insert('hide_render',frame=f)
# Shelter construction consists of individual physical blocks carried into place.
stone=textured('Construction stone','textures/stone.png');dirt=textured('Construction dirt','textures/dirt.png')
sm=shared_box('Construction stone',stone);dm=shared_box('Construction dirt',dirt)
# A temporary height-three work deck lets the worker's upper body clear the
# roof plane during the cutaway coverage. It is removed before door fitting.
scaffold_mat=textured('Temporary spruce work platform','textures/spruce_planks.png')
scaffold_mesh=shared_box('Temporary spruce platform mesh',scaffold_mat)
scaffold=[]
for x in (-2.5,-1.5,-.5,.5,1.5,2.5):
    for y in range(12,18):
        plank=block('Temporary construction scaffold deck plank',scaffold_mesh,(x,y,2.99),(1,1,.02))
        scaffold.append(plank)
for y in range(12,18):
    plank=block('Temporary construction scaffold deck plank',scaffold_mesh,(-4.0,y,2.99),(1,1,.02))
    scaffold.append(plank)
post_mesh=shared_box('Temporary spruce post mesh',scaffold_mat)
for x in (-2.5,0,2.5):
    for y in (12,14.5,17):
        scaffold.append(block('Temporary construction scaffold post',post_mesh,(x,y,1.5),(.18,.18,3)))
for y in (12,14.5,17):
    scaffold.append(block('Temporary construction scaffold post',post_mesh,(-4.0,y,1.5),(.18,.18,3)))
for ob in scaffold:
    key_hidden(ob,((3001,True),(7599,True),(7600,False),(8580,True)))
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
# Keep the entrance close-up contiguous: install its side pillar, then the three
# lintel blocks, before the final far-side roof run. This avoids a roof-to-door teleport.
lintel=[p for p in targets if abs(p[1]-11.0)<1e-6 and abs(p[2]-2.5)<1e-6 and abs(p[0])<=1]
entrance_target=(2,11,1.5)
base=[p for p in targets if p not in lintel and p!=entrance_target]
targets=base[:118]+[entrance_target]+lintel+base[118:]
# Keep the entire 7x7 roof plane open over the temporary deck until roofing
# begins. A southeast-to-northwest snake leaves the camera-facing edge open until
# the end, so the roof closes behind the worker instead of over his head.
roof_aperture={(x,y,3.5) for x in range(-3,4) for y in (11.5,12.5,13.5,14.5,15.5,16.5,17.5)}
aperture_targets=[p for p in targets if p in roof_aperture]
if len(aperture_targets)!=49:raise RuntimeError(f'Expected 49 roof-aperture blocks, found {len(aperture_targets)}')
roof_rows=sorted({p[1] for p in aperture_targets})
aperture_targets=[]
for row_index,y in enumerate(roof_rows):
    xs=sorted(p[0] for p in roof_aperture if p[1]==y)
    if row_index%2==0:xs.reverse()
    aperture_targets.extend((x,y,3.5) for x in xs)
targets=[p for p in targets if p not in roof_aperture]+aperture_targets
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
for f,lens in ((3001,28),(3150,34),(3340,34),(3550,34),(3650,34),(3900,28),
               (4501,30),(5200,30),(5900,30),(6000,30),(6001,16),(6040,24),(6100,52),
               (7100,52),(7180,48),(7440,48),(7520,52),
               (7800,52),(7950,44),(8010,44),(8130,52),
               (8260,52),(8370,44),(8610,44),(8690,52),(8700,52)):
    cam.data.lens=lens;cam.data.keyframe_insert('lens',frame=f)
# Keyframed POV and hero beats. Camera angles interpolate smoothly.
# Recenter the protagonist on the left third and hold the physical reflection to
# the right; the wider lens avoids clipping the body or inherited camera geometry.
shots=[
(3001,(.16,3.8,1.61),(.5,8,.9),(0,8.1,0),math.pi),
(3150,(.16,3.8,1.61),(.5,8,.9),(0,8.1,0),math.pi),
(3400,(.16,3.8,1.61),(.5,8,.9),(0,8.1,0),math.pi),
(3650,(.16,3.8,1.61),(.5,8,.9),(0,8.1,0),math.pi),
(3900,(.16,3.8,1.61),(0,8.1,1.4),(0,8.1,0),0),
(4501,(.16,3.8,1.61),(0,8.1,1.4),(0,8.1,0),0),
(5200,(.16,5.5,1.61),(0,10,1.4),(0,10,0),math.pi),
# Wide overhead establishing key; a smooth, damped no-cut follow begins as
# the first block is carried, keeping the worker and active installation together.
(6001,(-.5,14.5,12),(-.5,14.5,0),(0,11,0),math.pi)]
for frame,loc,target,hloc,yaw in shots:
    cam.location=loc;cam.rotation_euler=(Vector(target)-cam.location).to_track_quat('-Z','Y').to_euler();cam.keyframe_insert('location',frame=frame);cam.keyframe_insert('rotation_euler',frame=frame)
    # The camera list only establishes character blocking before construction.
    # Thereafter the hand-linked carry path owns the hero root; an extra 8050 or
    # end-shot key here used to yank him between placements.
    if frame<=6001:
        hero.location=hloc;hero.rotation_euler.z=yaw;hero.keyframe_insert('location',frame=frame);hero.keyframe_insert('rotation_euler',frame=frame)
linearize(cam,first_frame=7600);linearize(cam.data,first_frame=7600)
# Gusts now lift both arms inward at the shoulders, with elbows bent toward the
# face; local-Y lift (not just a fore/aft X swing) makes the shield read on camera.
storm_poses=((4501,0.0,0.00,0.00),(4560,.38,.08,.06),(4660,.92,.10,.08),
             (4740,.55,-.08,-.10),(4810,.32,-.10,.12),(4900,.78,.08,.08),
             (4950,1.02,.10,-.12),(5100,.56,.06,.10),(5250,.98,.12,.08),
             (5400,.42,-.08,-.10),(5550,.84,.08,.12),(5700,.48,-.04,-.08),
             (5850,.96,.10,.10),(6001,0.0,0.0,0.0))
for frame,lift,lean,head_dip in storm_poses:
    hero.rotation_euler.x=lean;hero.keyframe_insert('rotation_euler',index=0,frame=frame)
    hero.rotation_euler.y=.04*math.sin((frame-4501)*math.pi/95);hero.keyframe_insert('rotation_euler',index=1,frame=frame)
    head=bpy.data.objects['Head pivot'];head.rotation_euler.x=head_dip;head.keyframe_insert('rotation_euler',index=0,frame=frame)
    for i,(arm_name,elbow_name) in enumerate((('Left shoulder','Left elbow'),('Right shoulder','Right elbow'))):
        sign=-1 if i==0 else 1
        arm=bpy.data.objects[arm_name];arm.rotation_euler.y=sign*lift;arm.rotation_euler.x=.10*lean
        arm.keyframe_insert('rotation_euler',index=0,frame=frame);arm.keyframe_insert('rotation_euler',index=1,frame=frame)
        elbow=bpy.data.objects[elbow_name];elbow.rotation_euler.x=-.78 if lift>.25 else -.08
        elbow.keyframe_insert('rotation_euler',index=0,frame=frame)
# Keep the storm camera at human height through the shield beat instead of
# easing into the construction overhead for the final third of the storm. A
# short crane starts only as the gust ends, arriving at the existing 6001 setup.
crane_start,crane_end=5940,6000
for frame in range(4501,6001):
    s.frame_set(frame);bpy.context.view_layer.update()
    root_position=hero.matrix_world.translation.copy()
    low_location=root_position+Vector((.2,-4.5,1.65))
    high_location=root_position+Vector((-.6,0,14.0))
    t=max(0.0,min(1.0,(frame-crane_start)/(crane_end-crane_start)))
    weight=t*t*(3.0-2.0*t)
    location=low_location.lerp(high_location,weight)
    target=root_position+Vector((0,0,1.25))
    rotation=(target-location).to_track_quat('-Z','Y').to_euler()
    cam.location=location;cam.rotation_euler=rotation
    cam.keyframe_insert('location',frame=frame);cam.keyframe_insert('rotation_euler',frame=frame)
# Each moving block follows the wrist with a consistent grip offset during
# its carry. Explicit keys make this editable; feet, return path and overhead
# scaffolding are still WIP and should not be described as finished animation.
shoulder=bpy.data.objects['Left shoulder'];elbow=bpy.data.objects['Left elbow']
def hand_approach(pos):
    x,y,z=pos
    if z>3:
        # Roof work is reached from inside the walls, standing on the temporary deck.
        options=((y-11.5,(0,-1)),(17.5-y,(0,1)),(x+3,(-1,0)),(3-x,(1,0)))
        return Vector(min(options,key=lambda item:item[0])[1])
    if abs(y-11.0)<1e-5:return Vector((0,1))
    if abs(y-18.0)<1e-5:return Vector((0,-1))
    if abs(x+3.5)<1e-5:return Vector((1,0))
    if abs(x-3.5)<1e-5:return Vector((-1,0))
    return Vector((0,1))
def worker_pose(point,target_z,base,direction):
    wrist_z=min(base+2.10,max(base+.80,target_z))
    theta=math.acos(max(-1,min(1,(1.46-(wrist_z-base))/.75)))
    yaw=math.atan2(-direction.x,direction.y)
    # In local space the left wrist sits at (-.375, .75*sin(theta)); rotate
    # that vector with the hero so every wall face is approached from its open side.
    wrist_offset=Matrix.Rotation(yaw,3,'Z') @ Vector((-.375,.75*math.sin(theta),0))
    root_location=(point[0]-wrist_offset.x,point[1]-wrist_offset.y,base)
    return root_location,yaw,theta
for i,(obj,pos) in enumerate(blocks):
    start=6040+i*20;end=start+16
    x,y,z=pos
    base=3.0 if z>3 else 0.0
    direction=hand_approach(pos)
    carry_distance=1.05 if z>3 else .65
    # Upper wall blocks leave at chest height so the carried block does not
    # eclipse the worker's head; roof blocks are lifted above the roof plane.
    pickup_z=z+1.0 if z>3 else (z-1.0 if z>=2.5 else z)
    pickup=(x-direction.x*carry_distance,y-direction.y*carry_distance,pickup_z)
    # Carry the upper wall course at its lower face. The wrist cannot reach the
    # block center at z=2.5 while the worker stands on the ground; using a 0.4 m
    # lower-face contact offset at both ends keeps the grip stable without
    # raising the pickup into the worker's face.
    contact_offset=.4 if 2.0<z<=3.0 else 0.0
    for f,point in ((start,pickup),(end,pos)):
        hero.location,yaw,theta=worker_pose(point,point[2]-contact_offset,base,direction)
        hero.rotation_euler=(0,0,yaw)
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
# Carry and install the two door leaves, using the same hinges and dimensions
# as the interior at the scene transition. Motion remains subject to QA.
door_wood=textured('Exterior door spruce','textures/spruce_planks.png');door_mesh=shared_box('Exterior door mesh',door_wood)
door_iron=solid('Exterior door hardware',(.12,.13,.14));handle_mesh=shared_box('Exterior door handle',door_iron)
for j,side in enumerate((-1,1)):
    start=6040+len(blocks)*20+j*20;end=start+16
    hinge=pivot('Exterior door hinge',None,(side*1.49,11.02,0))
    leaf=block('Exterior door leaf',door_mesh,(0,0,0),(1.48,.12,1.95));leaf.parent=hinge;leaf.location=(-side*.74,0,.975)
    handle=block('Exterior door handle',handle_mesh,(0,0,0),(.08,.10,.12));handle.parent=hinge;handle.location=(-side*1.30,-.10,1.0)
    center=(side*1.49-side*.74,11.02,.975)
    door_direction=Vector((0,1))
    pickup=(center[0]-door_direction.x*.65,center[1]-door_direction.y*.65,center[2])
    for f,point in ((start,pickup),(end,center)):
        dx=point[0]-center[0];dy=point[1]-center[1]
        hinge.location=(side*1.49+dx,11.02+dy,0);hinge.keyframe_insert('location',frame=f)
        hero.location,yaw,theta=worker_pose(point,center[2],0,door_direction)
        hero.rotation_euler=(0,0,yaw);hero.keyframe_insert('location',frame=f);hero.keyframe_insert('rotation_euler',frame=f)
        shoulder.rotation_euler.x=theta;shoulder.keyframe_insert('rotation_euler',frame=f)
        elbow.rotation_euler.x=0;elbow.keyframe_insert('rotation_euler',frame=f)
    for piece in (leaf,handle):
        for f,hide in ((3001,True),(start-1,True),(start,False)):
            piece.hide_render=hide;piece.keyframe_insert('hide_render',frame=f)
    for f,angle in ((end,0),(8660,0),(8700,side*1.1)):
        hinge.rotation_euler.z=angle;hinge.keyframe_insert('rotation_euler',frame=f)
    bag=hinge.animation_data.action.layers[0].strips[0].channelbag(hinge.animation_data.action_slot)
    for curve in bag.fcurves:
        if curve.data_path=='location':
            for key in curve.keyframe_points:key.interpolation='LINEAR'
# Short rigid-leg strides while moving between placements. No knee joints.
for f in range(6040,6040+len(blocks)*20+56,5):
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
# Lift the lantern clear of the finished roof plane during roof work. The worker
# keeps it out toward camera so the light/tool does not disappear below the blocks.
right_shoulder=bpy.data.objects['Right shoulder']
for frame,angle in ((7540,0.0),(7600,-1.25),(8576,-1.25),(8600,0.0)):
    right_shoulder.rotation_euler.x=angle
    right_shoulder.keyframe_insert('rotation_euler',index=0,frame=frame)
linearize(right_shoulder,first_frame=7540)
# One continuous construction take: the camera eases behind the worker instead
# of holding a site-wide overhead. A short follow lag keeps adjacent placements
# in frame without making the move snap at every block pickup.
follow=None;follow_alpha=.55;camera_outside=None;camera_path=[]
def smooth01(value):
    value=max(0.0,min(1.0,value))
    return value*value*(3.0-2.0*value)
def reveal_weight(frame,start,full_start,full_end,end):
    if frame<start or frame>end:return 0.0
    if frame<full_start:return smooth01((frame-start)/(full_start-start))
    if frame<=full_end:return 1.0
    return smooth01((end-frame)/(end-full_end))
# Sightline reveals keep the active wall/roof block and worker clear without
# lingering on steep overheads or swinging behind the worker while the roof closes.
camera_reveals=(
    # Hold a readable outside follow during the upper-wall installation.
    ((6080,6160,7480,7520),'relative',0.0,5.5,6.0,1.8),
    # Move slightly toward the open south approach to separate the carried block
    # from the worker's face and the east wall.
    ((7100,7180,7440,7520),'relative',math.atan2(-2.0,3.2),5.5,4.7,1.8),
    # Offset from the south follow just enough to show the worker's face and
    # active block separately at the roof-course insert around frame 7980.
    ((7800,7950,8010,8130),'relative',math.pi/2-.9,6.0,6.8,2.0),
    # Stay on a modest southwest angle through the closing roof pass: it keeps
    # the worker face and active block apart in frame while preserving a front view.
    ((8100,8200,8490,8610),'absolute',-2.0,6.0,6.8,2.0),
)
camera_frames=range(6001,8701)
door_start=6040+len(blocks)*20;handoff_start_angle=None
for frame in camera_frames:
    s.frame_set(frame);bpy.context.view_layer.update()
    root_position=hero.matrix_world.translation.copy()
    if follow is None:follow=root_position.copy()
    else:follow=follow.lerp(root_position,follow_alpha)
    if 6040<=frame<7520:
        active=min((frame-6040)//20,len(blocks)-1)
        work_direction=hand_approach(blocks[active][1])
        wanted_outside=Vector((-work_direction.x,-work_direction.y,0))
    elif 7520<=frame<7580:
        # Ease the handoff from the last wall placement to the open south-side
        # roof follow over a full second; the former short orbit was a whip pan.
        if handoff_start_angle is None:
            handoff_start_angle=math.atan2(camera_outside.y,camera_outside.x)
        handoff_t=smooth01((frame-7520)/60.0)
        south_delta=(-math.pi/2-handoff_start_angle+math.pi)%(2*math.pi)-math.pi
        handoff_angle=handoff_start_angle+south_delta*handoff_t
        wanted_outside=Vector((math.cos(handoff_angle),math.sin(handoff_angle),0))
    else:wanted_outside=Vector((0,-1,0))
    if camera_outside is None:camera_outside=wanted_outside
    else:
        current_angle=math.atan2(camera_outside.y,camera_outside.x)
        wanted_angle=math.atan2(wanted_outside.y,wanted_outside.x)
        delta=(wanted_angle-current_angle+math.pi)%(2*math.pi)-math.pi
        current_angle+=max(-.09,min(.09,delta))
        camera_outside=Vector((math.cos(current_angle),math.sin(current_angle),0))
    # Start the low, shoulder-readable framing before the wall-side insert rather
    # than dropping from an overhead at frame 7600 while roof work is underway.
    blend=max(0.0,min(1.0,(frame-7280)/80.0))
    camera_height=14.0-5.5*blend;horizontal_offset=.6+3.9*blend
    angle=math.atan2(camera_outside.y,camera_outside.x)
    radius=horizontal_offset;target_height=1.25;anchor=follow
    for window,mode,aim_angle,aim_radius,aim_height,aim_target_height in camera_reveals:
        weight=reveal_weight(frame,*window)
        if not weight:continue
        if mode=='positive-half-turn':
            # Take the east-side route through the open south approach, not
            # across the roof-facing north side.
            angle+=math.pi*weight
        elif mode=='relative':
            # Keep the base wall-follow direction, with a small local sideline.
            angle+=aim_angle*weight
        else:
            delta=(aim_angle-angle+math.pi)%(2*math.pi)-math.pi
            angle+=delta*weight
        radius+=(aim_radius-radius)*weight
        camera_height+=(aim_height-camera_height)*weight
        target_height+=(aim_target_height-target_height)*weight
        anchor=follow.lerp(root_position,weight)
    location=anchor+Vector((math.cos(angle),math.sin(angle),0))*radius
    location.z=camera_height
    target=root_position+Vector((0,0,target_height))
    rotation=(target-location).to_track_quat('-Z','Y').to_euler()
    cam.location=location;cam.rotation_euler=rotation
    cam.keyframe_insert('location',frame=frame);cam.keyframe_insert('rotation_euler',frame=frame)
    camera_path.append((frame,location.copy(),rotation.copy()))
# Directly write sampled values to layered-action keys. This avoids stale camera
# action evaluation replacing assignments while the construction path is baked.
action=cam.animation_data.action;slot=cam.animation_data.action_slot
for layer in action.layers:
    for strip in layer.strips:
        bag=strip.channelbag(slot)
        if not bag:continue
        for curve in bag.fcurves:
            if curve.data_path not in ('location','rotation_euler'):continue
            points={round(point.co.x):point for point in curve.keyframe_points}
            for frame,location,rotation in camera_path:
                values=location if curve.data_path=='location' else rotation
                point=points.get(frame)
                if point is None:
                    point=curve.keyframe_points.insert(frame,values[curve.array_index]);points[frame]=point
                point.co.y=values[curve.array_index]
            curve.update()
linearize(cam,first_frame=4501);linearize(cam.data,first_frame=4501)
s.frame_set(3001);s.render.filepath=str(OUT/'draft_');bpy.ops.wm.save_as_mainfile(filepath=str(OUT/'scene-03-05.blend'))
for f in (3400,5200,6900,8400):
    s.frame_set(f);s.render.filepath=str(OUT/f'draft_{f}.png');bpy.ops.render.render(write_still=True)
print('Built scenes 3–5: wrist-linked carry blocking; staging, gait, scaffold and reflection remain WIP.')
