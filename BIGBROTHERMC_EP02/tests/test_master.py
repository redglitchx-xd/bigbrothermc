"""Structural regression check for draft master; NOT a visual/audio approval."""
from pathlib import Path
import bpy
root=Path(__file__).resolve().parents[1]
path=root/'previews'/'master'/'episode-02-master-WIP.blend'
if not path.exists():raise SystemExit('Build master first')
bpy.ops.wm.open_mainfile(filepath=str(path))
s=bpy.context.scene
assert s.name=='Episode 02 - Master WIP'
assert (s.frame_start,s.frame_end,s.render.fps)==(1,12600,60)
assert s.render.use_sequencer
video=sorted((x for x in s.sequence_editor.strips if x.type=='SCENE'),key=lambda x:x.frame_final_start)
assert len(video)==4
expected=1
for x in video:
    assert x.frame_final_start==expected and x.scene and x.scene.camera
    assert x.scene.frame_start==x.frame_final_start
    expected=x.frame_final_end
assert expected==12601
all_sound=[x for x in s.sequence_editor.strips if x.type=='SOUND']
sound=sorted((x for x in all_sound if x.channel==2),key=lambda x:x.frame_final_start)
fx=[x for x in all_sound if x.channel in (4,5)]
assert len(fx)>25
assert all(x.sound and x.sound.packed_file for x in fx)
assert len(sound)==31
for x in sound:assert x.sound and x.sound.packed_file and 1<=x.frame_final_start<x.frame_final_end<=12601
for before,after in zip(sound,sound[1:]):assert before.frame_final_end<=after.frame_final_start
captions=[x for x in s.sequence_editor.strips if x.type=='TEXT']
assert len(captions)==31
print('PASS: 4 continuous scene strips, 31 packed provisional voice strips, 31 provisional captions, and provisional FX')
print('NOT CHECKED: visual continuity, motion, sound sync/mix, subtitles, final output')
