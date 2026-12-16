"""Measure representative frames at the planned 1080x1920/32-sample settings.
This estimates render feasibility; it does not render the episode or approve art.
"""
import bpy,json,time,os
from pathlib import Path
root=Path(__file__).resolve().parents[1];out=root/'previews'/'master-benchmark';out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(root/'previews'/'master'/'episode-02-master-WIP.blend'))
s=bpy.context.scene
for sc in bpy.data.scenes:
    sc.render.resolution_x=1080;sc.render.resolution_y=1920;sc.render.resolution_percentage=100
    if sc is not s:
        sc.render.engine='CYCLES';sc.cycles.samples=32;sc.cycles.use_denoising=True
for strip in s.sequence_editor.strips:
    if strip.type=='TEXT':strip.font_size*=3
    if strip.type=='IMAGE' and strip.channel==6:strip.transform.scale_x*=3;strip.transform.scale_y*=3
s.render.image_settings.file_format='PNG';result=[]
frames=[int(v) for v in os.environ.get('BENCH_FRAMES','630,3400,9100').split(',')]
for frame in frames:
    s.frame_set(frame);s.render.filepath=str(out/f'frame_{frame}.png');t=time.monotonic();bpy.ops.render.render(write_still=True)
    elapsed=time.monotonic()-t;result.append({'frame':frame,'elapsed_seconds':round(elapsed,2),'naive_12600_frame_hours':round(elapsed*12600/3600,1)})
    print('BENCHMARK',result[-1],flush=True)
(out/'results.json').write_text(json.dumps({'samples':32,'resolution':[1080,1920],'fps':60,'measurements':result,'note':'Three stills only; other frames and machines can vary.'},indent=2))
