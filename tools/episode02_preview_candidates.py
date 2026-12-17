#!/usr/bin/env python3
"""Low-resolution diagnostic frame sampler; candidate renders are not deliverables."""
import bpy,sys
from pathlib import Path
src=Path(sys.argv[-1]); out=Path('evidence/episode02-visual-review/candidates'); out.mkdir(parents=True,exist_ok=True)
if 'FINISHED' not in bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False): raise SystemExit('open failed')
master=bpy.data.scenes.get('Episode 02 - Master WIP')
if not master or not master.sequence_editor: raise SystemExit('master missing')
for s in bpy.data.scenes:
 s.render.resolution_x=360;s.render.resolution_y=640;s.render.resolution_percentage=100
master.render.use_sequencer=True;master.render.image_settings.file_format='PNG';master.render.image_settings.color_mode='RGB'
frames=[('hero',600),('hero',931),('hero',1200),('lake',1530),('lake',1800),('lake',1950),('lake',2131),('lake',2400),('lake',2700),('shelter',8800),('shelter',9000),('shelter',9800),('shelter',10105),('shelter',10300),('shelter',10500),('shelter',12100),('shelter',12250)]
for label,frame in frames:
 master.frame_set(frame); master.render.filepath=str(out/f'{label}_f{frame:05d}'); bpy.ops.render.render(write_still=True,scene=master.name); print('CANDIDATE',label,frame,flush=True)
