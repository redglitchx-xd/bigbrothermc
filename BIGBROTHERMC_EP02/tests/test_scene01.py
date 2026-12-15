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
for n in ['Herobrine root','Left elbow','Right elbow','Left leg','Right leg','Steve POV arm rig','Lantern warm light']:
    assert bpy.data.objects.get(n),f'missing {n}'
assert bpy.data.objects['Left leg'].parent.name=='Left hip'
assert bpy.data.objects['Right leg'].parent.name=='Right hip'
assert bpy.data.objects['Lantern glowing glass'].parent.name=='Lantern attachment'
assert s.sequence_editor and len(s.sequence_editor.strips)==4
last=0
for strip in sorted(s.sequence_editor.strips,key=lambda x:x.frame_final_start):
    assert strip.type=='SOUND' and strip.frame_final_start>=last and strip.frame_final_end<=1501
    assert strip.sound and strip.sound.packed_file
    last=strip.frame_final_end
print('PASS: scene 1 structure, frames, camera, props and four packed non-overlapping audio takes')
print('NOT CHECKED: visual quality, contact, animation, subtitles, final mix or other scenes')
