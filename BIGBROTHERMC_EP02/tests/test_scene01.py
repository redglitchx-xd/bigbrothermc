"""Structural checks for saved scene 1. This is not visual-quality validation."""
from pathlib import Path
import bpy
root=Path(__file__).resolve().parents[1]
p=root/'previews'/'scene-01'/'scene-01.blend'
if not p.is_file():raise SystemExit('Build scene 1 first: '+str(p))
bpy.ops.wm.open_mainfile(filepath=str(p))
s=bpy.context.scene
assert (s.frame_start,s.frame_end,s.render.fps)==(1,1500,60)
assert s.camera and s.camera.name=='Steve POV'
for n in ['Herobrine root','Left elbow','Right elbow','Left leg','Right leg','Left knee','Right knee','Left shin','Right shin','Steve POV arm rig','Lantern warm light']:
    assert bpy.data.objects.get(n),f'missing {n}'
# The upgraded rig has an alternating articulated gait rather than one static leg block.
samples=[]
for frame in (210,246):
    s.frame_set(frame);bpy.context.view_layer.update()
    left=bpy.data.objects['Left hip'].rotation_euler.x
    right=bpy.data.objects['Right hip'].rotation_euler.x
    left_knee=bpy.data.objects['Left knee'].rotation_euler.x
    right_knee=bpy.data.objects['Right knee'].rotation_euler.x
    assert left*right<0 and left_knee+right_knee>.2
    samples.append((left,right))
assert samples[0][0]*samples[1][0]<0
assert bpy.data.objects['Left leg'].parent.name=='Left hip'
assert bpy.data.objects['Right leg'].parent.name=='Right hip'
assert bpy.data.objects['Lantern glowing glass'].parent.name=='Lantern attachment'
assert s.sequence_editor and len(s.sequence_editor.strips)==4
last=0
for strip in sorted(s.sequence_editor.strips,key=lambda x:x.frame_final_start):
    assert strip.type=='SOUND' and strip.frame_final_start>=last and strip.frame_final_end<=1501
    assert strip.sound and strip.sound.packed_file
    last=strip.frame_final_end
print('PASS: scene 1 structure, articulated alternating leg/knee keys, props and four packed non-overlapping audio takes')
print('NOT CHECKED: natural foot contact, visual quality, other scenes, subtitles or final mix')
