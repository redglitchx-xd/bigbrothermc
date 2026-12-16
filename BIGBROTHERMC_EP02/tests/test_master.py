"""Structural regression check for draft master; NOT a visual/audio approval."""
from pathlib import Path
import os
import bpy
root=Path(__file__).resolve().parents[1]
path=Path(os.environ.get('EP02_MASTER_BLEND',str(root/'previews'/'master'/'episode-02-master-WIP.blend'))).expanduser().resolve()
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
titles=[x for x in s.sequence_editor.strips if x.type=='IMAGE' and x.channel==6]
assert len(titles)==2 and [(t.frame_final_start,t.frame_final_end) for t in titles]==[(1,145),(12480,12601)]
captions=[x for x in s.sequence_editor.strips if x.type=='IMAGE' and x.channel==3]
assert len(captions)==31
subtitle_dir=(root/'assets'/'subtitles').resolve()
assert all(x.elements and Path(bpy.path.abspath(x.directory)).resolve()==subtitle_dir for x in captions)
assert all((subtitle_dir/element.filename).is_file() for caption in captions for element in caption.elements)
print('PASS: 4 continuous scene strips, 31 packed provisional voice strips, 31 Minecraft-atlas subtitle overlays, two atlas title overlays, and provisional FX')
print('NOT CHECKED: visual continuity, motion, sound sync/mix, subtitles, final output')
