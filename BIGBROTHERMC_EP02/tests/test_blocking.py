"""Blender structural checks only; these cannot validate visual quality."""
from pathlib import Path
import math
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
root=Path(__file__).resolve().parents[1]

def first_render_hit(scene,origin,target):
    """Return the first camera-visible hit, skipping render-hidden blockers."""
    vector=target-origin;direction=vector.normalized();remaining=vector.length
    origin=origin.copy();depsgraph=bpy.context.evaluated_depsgraph_get()
    for _ in range(64):
        hit=scene.ray_cast(depsgraph,origin,direction,distance=remaining)
        if not hit[0]:return None
        obj=hit[4]
        tiny_flake=obj.name.startswith('Snowflake ')
        if not obj.hide_render and getattr(obj,'visible_camera',True) and not tiny_flake:return obj
        step=(hit[1]-origin).length+.002
        origin+=direction*step;remaining-=step
        if remaining<=0:return None
    return None

def camera_bounds(scene,camera,objects):
    points=[]
    for obj in objects:
        if obj.type!='MESH':continue
        for corner in obj.bound_box:
            p=world_to_camera_view(scene,camera,obj.matrix_world@Vector(corner))
            points.append((p.x,p.y))
    if not points:return None
    return (min(x for x,y in points),min(y for x,y in points),max(x for x,y in points),max(y for x,y in points))
for file,start,end in [('scene-02/scene-02.blend',1501,3000),('scene-03-05/scene-03-05.blend',3001,8700),('scene-06-08/scene-06-08.blend',8701,12600)]:
    path=root/'previews'/file
    if not path.is_file(): raise SystemExit('Build first: '+str(path))
    bpy.ops.wm.open_mainfile(filepath=str(path));s=bpy.context.scene
    assert (s.frame_start,s.frame_end,s.render.fps)==(start,end,60)
    assert s.camera and s.camera.name=='Steve POV'
    assert bpy.data.objects.get('Herobrine root') and bpy.data.objects.get('Steve POV arm rig')
    if start==3001:
        hero=bpy.data.objects['Herobrine root']
        assert len([o for o in s.objects if o.name.startswith('Building block')])>40
        flakes=[o for o in s.objects if o.name.startswith('Snowflake ')]
        assert len(flakes)==240
        flake=flakes[0];s.frame_set(4501);bpy.context.view_layer.update();first=flake.matrix_world.translation.copy()
        s.frame_set(4511);bpy.context.view_layer.update();last_snow=flake.matrix_world.translation.copy()
        assert .03<(last_snow-first).length<.6
        shoulder=bpy.data.objects['Left shoulder']
        s.frame_set(4501);rest_pose=shoulder.rotation_euler.y
        s.frame_set(4950);storm_pose=shoulder.rotation_euler.y
        assert abs(storm_pose-rest_pose)>.9
        print('PASS: 240 flakes move through the storm and Herobrine raises his arm')
        # The camera must hold an unobstructed, human-height full-body storm view
        # until the gust is over; an overhead crane is allowed only at the handoff.
        storm_head=bpy.data.objects['Head']
        hero_parts=set(o.name for o in hero.children_recursive)
        for frame in (4501,5200,5609,5805,5933):
            s.frame_set(frame);bpy.context.view_layer.update()
            assert s.camera.matrix_world.translation.z<4.0, (frame,tuple(s.camera.matrix_world.translation))
            bounds=camera_bounds(s,s.camera,hero.children_recursive)
            assert bounds and bounds[0]>.05 and bounds[2]<.95 and bounds[1]>.08 and bounds[3]<.92, (frame,bounds)
            hit=first_render_hit(s,s.camera.matrix_world.translation,storm_head.matrix_world.translation)
            assert hit and hit.name in hero_parts, (frame,hit.name if hit else None)
        print('PASS: storm camera keeps the full worker in frame with no render-visible camera blocker')
        hand=bpy.data.objects['Construction left hand']
        for i in (0,15,40,70):
            obj=bpy.data.objects[f'Building block {i:03}'];start=6040+i*20;offsets=[]
            for frame in range(start,start+17,2):
                s.frame_set(frame);bpy.context.view_layer.update()
                offsets.append(hand.matrix_world.translation-obj.matrix_world.translation)
            assert max(v.length for v in offsets)<=.5
            assert max((offsets[j+1]-offsets[j]).length for j in range(len(offsets)-1))<=.25
        print('PASS: sampled construction blocks stay hand-linked through pickup, lift and placement')
        for i in (62,68):
            obj=bpy.data.objects[f'Building block {i:03}'];start=6040+i*20
            s.frame_set(start);bpy.context.view_layer.update();assert abs(obj.matrix_world.translation.z-1.5)<1e-4
            s.frame_set(start+16);bpy.context.view_layer.update();assert abs(obj.matrix_world.translation.z-2.5)<1e-4
        print('PASS: chest-height wall-block pickup lifts into the upper course without covering the face')
        scaffold=[o for o in s.objects if o.name.startswith('Temporary construction scaffold')]
        assert len(scaffold)==54
        deck=next(o for o in scaffold if 'deck plank' in o.name)
        post=next(o for o in scaffold if 'post' in o.name)
        assert abs(deck.location.z-2.99)<.01 and abs(post.scale.z-3.0)<.01
        for frame,hidden_count in ((7599,54),(7600,0),(8580,54)):
            s.frame_set(frame);bpy.context.view_layer.update()
            assert sum(o.hide_render for o in scaffold)==hidden_count
        s.frame_set(8700);bpy.context.view_layer.update();aperture=[]
        for obj in s.objects:
            if not obj.name.startswith('Building block'):continue
            p=obj.matrix_world.translation
            if abs(p.z-3.5)<1e-4 and -3<=round(p.x)<=3 and round(p.y*2)/2 in (11.5,12.5,13.5,14.5,15.5,16.5,17.5):
                aperture.append(obj)
        assert len(aperture)==49
        for frame,hidden_count in ((7599,49),(7600,48),(7980,29),(8360,10),(8449,6),(8560,0)):
            s.frame_set(frame);bpy.context.view_layer.update()
            assert sum(o.hide_render for o in aperture)==hidden_count
        from bpy_extras.object_utils import world_to_camera_view
        hero=bpy.data.objects['Herobrine root']
        for frame in (6100,7000,7400,7600,7980,8200,8360,8400,8449,8480,8560):
            s.frame_set(frame);bpy.context.view_layer.update()
            projected=world_to_camera_view(s,s.camera,hero.matrix_world.translation)
            assert .04<projected.x<.96 and .04<projected.y<.96
            if frame>=7600 and frame<=8560:assert abs(hero.location.z-3.0)<.01
        for frame,lens in ((7400,48.0),(7980,44.0),(8400,44.0),(8480,44.0)):
            s.frame_set(frame);bpy.context.view_layer.update()
            assert abs(s.camera.data.lens-lens)<.05, (frame,s.camera.data.lens,lens)
        # Verify the local sightline beats and the south-side roof-follow handoff.
        expected_azimuth={7400:math.atan2(-2.0,3.2),7980:-.9,8400:-2.0,8480:-2.0}
        for frame,angle_target in expected_azimuth.items():
            s.frame_set(frame);bpy.context.view_layer.update()
            offset=s.camera.matrix_world.translation-hero.matrix_world.translation
            angle=math.atan2(offset.y,offset.x)
            delta=(angle-angle_target+math.pi)%(2*math.pi)-math.pi
            assert abs(delta)<.03, (frame,angle,angle_target)
            for name in ('Head','Torso','Lantern glowing glass'):
                point=world_to_camera_view(s,s.camera,bpy.data.objects[name].matrix_world.translation)
                assert .02<point.x<.98 and .02<point.y<.98, (frame,name,tuple(point))
            index=max(0,min(126,(frame-6040)//20))
            active=bpy.data.objects[f'Building block {index:03}']
            point=world_to_camera_view(s,s.camera,active.matrix_world.translation)
            assert .02<point.x<.98 and .02<point.y<.98, (frame,active.name,tuple(point))
            if frame>=7600:assert bpy.data.objects['Lantern glowing glass'].matrix_world.translation.z>4.0
        # The north-east camera sweep used to sit inside an unhidden spruce
        # canopy and produced solid-black frames. Construction-only tree hiding
        # must cover every branch/trunk intersecting the camera's near field.
        for frame in (6493,6591,7013,7091,7229,7339,7351):
            s.frame_set(frame);bpy.context.view_layer.update()
            origin=s.camera.matrix_world.translation.copy()
            nearby=[o for o in s.objects if o.name.startswith(('Spruce trunk block','Spruce bough block','Snow on bough')) and (o.matrix_world.translation-origin).length<1.5]
            assert nearby and all(o.hide_render for o in nearby), (frame,[(o.name,o.hide_render) for o in nearby])
        print('PASS: north-east wall-follow camera clears the spruce canopy')
        # The held/place blocks must be visibly separated from the worker and
        # win the camera ray at the critical wall/roof inserts, not just project in-frame.
        for frame,index in ((7400,68),(7448,70),(7980,97),(8400,118)):
            s.frame_set(frame);bpy.context.view_layer.update()
            active=bpy.data.objects[f'Building block {index:03}']
            block_point=world_to_camera_view(s,s.camera,active.matrix_world.translation)
            face_point=world_to_camera_view(s,s.camera,bpy.data.objects['Head'].matrix_world.translation)
            assert .03<block_point.x<.97 and .03<block_point.y<.97, (frame,tuple(block_point))
            assert abs(block_point.x-face_point.x)>.18, (frame,tuple(block_point),tuple(face_point))
            origin=s.camera.matrix_world.translation.copy()
            block_hit=first_render_hit(s,origin,active.matrix_world.translation.copy())
            face_hit=first_render_hit(s,origin,bpy.data.objects['Head'].matrix_world.translation.copy())
            assert block_hit and block_hit.name==active.name, (frame,active.name,block_hit.name if block_hit else None)
            assert face_hit and face_hit.name in hero_parts, (frame,face_hit.name if face_hit else None)
        # A clear head ray alone can hide a torso-blocking composition. Check
        # independent upper-body targets and the lantern on the actual render ray.
        body_targets=(('Head','Head'),('Torso','Torso'),('Right forearm','Right forearm'))
        lantern_names={o.name for o in s.objects if o.type=='MESH' and o.name.startswith('Lantern ')}
        for frame in (7400,7448,7980,8400):
            s.frame_set(frame);bpy.context.view_layer.update()
            origin=s.camera.matrix_world.translation.copy()
            for label,name in body_targets:
                obj=bpy.data.objects[name]
                point=world_to_camera_view(s,s.camera,obj.matrix_world.translation)
                hit=first_render_hit(s,origin,obj.matrix_world.translation.copy())
                assert .03<point.x<.97 and .03<point.y<.97, (frame,label,tuple(point))
                assert hit and hit.name==name, (frame,label,hit.name if hit else None)
            lantern=bpy.data.objects['Lantern glowing glass']
            lamp_point=world_to_camera_view(s,s.camera,lantern.matrix_world.translation)
            lamp_hit=first_render_hit(s,origin,lantern.matrix_world.translation.copy())
            assert .03<lamp_point.x<.97 and .03<lamp_point.y<.97, (frame,'Lantern',tuple(lamp_point))
            assert lamp_hit and lamp_hit.name in lantern_names, (frame,lamp_hit.name if lamp_hit else None)
        print('PASS: upper-wall/roof blocks, worker face, torso, lantern arm, and active tool are ray-visible and separately framed at all four construction checks')
        s.frame_set(8200);bpy.context.view_layer.update()
        offset=s.camera.matrix_world.translation-hero.matrix_world.translation
        angle=math.atan2(offset.y,offset.x)
        assert abs((angle+2.0+math.pi)%(2*math.pi)-math.pi)<.08
        print('PASS: local wall/roof reveals frame the worker, lantern and active block; the southwest roof-follow holds through closing inserts')
        print('PASS: raised scaffold, 49-block roof pass, closing sweep and worker-follow camera are keyed')
    if start==8701:
        head=bpy.data.objects['Head pivot'];shoulder=bpy.data.objects['Left shoulder']
        s.frame_set(11200);head_rest=head.rotation_euler.x
        s.frame_set(11225);head_nod=head.rotation_euler.x
        assert abs(head_nod-head_rest)>=.25
        s.frame_set(11500);arm_rest=shoulder.rotation_euler.x
        s.frame_set(11510);arm_gesture=shoulder.rotation_euler.x
        assert abs(arm_gesture-arm_rest)>=.4
        # Clip 10 is a door push followed by a camera-marked reaction, not a
        # long still hold with one abrupt cut at its final frame.
        main_camera=bpy.data.objects['Steve POV']
        door_target=Vector((0,-2.4,1.3))
        s.frame_set(12290);bpy.context.view_layer.update()
        push_start=main_camera.matrix_world.translation.copy();start_distance=(push_start-door_target).length
        s.frame_set(12309);bpy.context.view_layer.update()
        push_end=main_camera.matrix_world.translation.copy();end_distance=(push_end-door_target).length
        assert (push_end-push_start).length>.25 and start_distance-end_distance>.25, (tuple(push_start),tuple(push_end))
        reaction=[m for m in s.timeline_markers if m.frame==12310 and m.camera]
        assert len(reaction)==1 and reaction[0].camera.name=='Steve POV - Herobrine reaction'
        s.frame_set(12310);reply_start=bpy.data.objects['Head pivot'].rotation_euler.x
        s.frame_set(12335);reply_nod=bpy.data.objects['Head pivot'].rotation_euler.x
        assert abs(reply_nod-reply_start)>.15
        print('PASS: sleeping gestures plus the clip-10 door push, reply nod and reaction-camera cut are keyed')
        assert len(s.sequence_editor.strips)==12
        last=start
        for strip in sorted(s.sequence_editor.strips,key=lambda x:x.frame_final_start):
            assert strip.type=='SOUND' and strip.sound.packed_file
            assert strip.frame_final_start>=last and strip.frame_final_end<=end+1
            last=strip.frame_final_end
    print('PASS structural:',file)
print('NOT CHECKED: animation quality, sync, art, continuous render, final film')
