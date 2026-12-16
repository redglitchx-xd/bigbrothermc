"""Verify the physical reflected figure is visible only to glossy rays.
This proves geometry/material/camera setup, not final visual quality.
"""
from pathlib import Path
import bpy
from mathutils import Vector
from bpy_extras.object_utils import world_to_camera_view
root=Path(__file__).resolve().parents[1]
path=root/'previews'/'scene-03-05'/'scene-03-05.blend'
if not path.is_file():raise SystemExit('Build scenes 3–5 first')
bpy.ops.wm.open_mainfile(filepath=str(path));s=bpy.context.scene;s.frame_set(3400)
parts=[bpy.data.objects.get(name) for name in ('Distant mysterious figure','Distant mysterious head','Distant figure arm','Distant figure leg','Mysterious eye')]
assert all(parts), 'Physical figure geometry missing'
assert all(not ob.visible_camera and ob.visible_glossy for ob in parts), 'Figure must be hidden from direct camera rays and available to glossy reflection rays'
lantern_parts=[ob for ob in bpy.data.objects if ob.name.startswith('Lantern ')]
lantern_meshes=[ob for ob in lantern_parts if ob.type=='MESH']
assert lantern_parts and lantern_meshes, 'Character lantern components missing'
for frame in (3001,3150,3400,3650,3900):
    s.frame_set(frame);bpy.context.view_layer.update()
    assert all(ob.visible_camera for ob in lantern_meshes), f'Lantern mesh should remain direct-camera visible at {frame}'
    assert all(not ob.visible_glossy for ob in lantern_parts), f'Lantern reflections must not contaminate the ice shot at {frame}'
s.frame_set(3400);bpy.context.view_layer.update()
plane=bpy.data.objects.get('Continuous reflective frozen lake')
assert plane and plane.data.materials and plane.data.materials[0].node_tree
ice=plane.data.materials[0].node_tree.nodes.get('Principled BSDF')
assert ice and ice.inputs['Roughness'].default_value<=.04
camera=s.camera
hero=bpy.data.objects['Herobrine root']
forearm=bpy.data.objects.get('Steve visible forearm')
for frame in (3001,3150,3400,3650):
    s.frame_set(frame);bpy.context.view_layer.update()
    assert forearm and forearm.hide_render, f'Third-person ice framing must not include the camera-parented forearm at {frame}'
    projected=[]
    for ob in hero.children_recursive:
        if ob.type!='MESH':continue
        for corner in ob.bound_box:
            point=world_to_camera_view(s,camera,ob.matrix_world@Vector(corner))
            projected.append((point.x,point.y))
    assert projected, 'Protagonist geometry missing from the ice shot'
    bounds=(min(x for x,y in projected),min(y for x,y in projected),max(x for x,y in projected),max(y for x,y in projected))
    assert bounds[0]>.03 and bounds[2]<.97 and bounds[1]>.03 and bounds[3]<.97, (frame,bounds)
s.frame_set(3400);bpy.context.view_layer.update()
head=bpy.data.objects['Distant mysterious head']
head_position=head.matrix_world.translation.copy()
lake_z=plane.matrix_world.translation.z
# Reflect the actual raised head across the lake surface and check that its
# image remains in frame below the feet at the water plane.
reflected_head=world_to_camera_view(s,camera,Vector((head_position.x,head_position.y,2*lake_z-head_position.z)))
reflected_feet=world_to_camera_view(s,camera,Vector((head_position.x,head_position.y,lake_z)))
assert 0<reflected_head.x<1 and 0<reflected_head.y<1
assert 0<reflected_feet.x<1 and 0<reflected_feet.y<1
assert reflected_head.y < reflected_feet.y, 'Image of the raised head should be below the feet in the horizontal water reflection'
# The mirror-reveal beat must not hold on an entirely frozen reflected figure.
s.frame_set(3390);bpy.context.view_layer.update();start=head.matrix_world.translation.copy()
start_view=world_to_camera_view(s,camera,Vector((start.x,start.y,2*lake_z-start.z)))
assert all(not ob.hide_render for ob in parts), 'Reflection geometry should be render-enabled at the start of the glide'
s.frame_set(3413);bpy.context.view_layer.update();end=head.matrix_world.translation.copy()
end_view=world_to_camera_view(s,camera,Vector((end.x,end.y,2*lake_z-end.z)))
assert all(not ob.hide_render for ob in parts), 'Reflection geometry should be render-enabled at the end of the glide'
assert .50 <= end.x-start.x <= .60, f'Expected a clear lateral reflection beat; moved {end.x-start.x:.3f} units'
for projected in (start_view,end_view):
    assert 0<projected.x<1 and 0<projected.y<1, f'Reflected figure should stay framed during its glide: {tuple(projected)}'
print('PASS: real figure meshes are excluded from direct view, visible to glossy rays; smooth reflective ice and inverted virtual image are framed.')
print(f'PASS: the reflected figure glides laterally through the formerly frozen review interval ({end.x-start.x:.2f} units over 23 frames).')
print('NOT CHECKED: visual continuity outside the reflection beat, human artistic approval, pacing, timing or final render.')
