"""Measure ONE draft frame at the target resolution, not a final render."""
from pathlib import Path
import json, time
import bpy
root=Path(__file__).resolve().parents[1]
scene_file=root/'previews'/'scene-01'/'scene-01.blend'
if not scene_file.exists():raise SystemExit('Build the draft scene first: '+str(scene_file))
bpy.ops.wm.open_mainfile(filepath=str(scene_file))
s=bpy.context.scene;s.render.engine='CYCLES';s.cycles.samples=8;s.cycles.use_denoising=True
s.render.resolution_x=1080;s.render.resolution_y=1920;s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG';s.render.use_sequencer=False;s.frame_set(630)
s.render.filepath=str(root/'previews'/'scene-01'/'native-benchmark.png')
t=time.monotonic();bpy.ops.render.render(write_still=True);elapsed=time.monotonic()-t
result={'frame':630,'resolution':[1080,1920],'samples':8,'engine':'CYCLES','elapsed_seconds':round(elapsed,2),'projection_12600_frames_hours':round(elapsed*12600/3600,1),'warning':'ONE local draft frame only. Other scenes, machines, quality levels and frames may vary. This is NOT a final render.'}
(root/'previews'/'scene-01'/'native-benchmark.json').write_text(json.dumps(result,indent=2))
print(json.dumps(result),flush=True)
