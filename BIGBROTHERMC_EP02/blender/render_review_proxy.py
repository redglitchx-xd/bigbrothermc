"""Full-duration review-only proxy; this is not a final render.

Proposed review compromise: 540x960, 60 fps, all 12,600 frames, 8 Cycles
samples with denoising, H.264/AAC. It preserves timing, full episode coverage,
scene transitions, captions, and the full mix. It is lower spatial/sample quality
than the 1080x1920/32-sample release output and cannot approve fine lighting or
texture detail. Run only after the user explicitly approves this profile.

The script never saves the master or changes readiness flags. It replaces the
legacy spoken shock.wav strip in memory with the sample-free procedural ice cue
for this review copy.
"""
from pathlib import Path
import json
import os
import sys
import time

import bpy

PROJECT=Path(__file__).resolve().parents[1]
ROOT=PROJECT.parent
sys.path.insert(0,str(PROJECT/'blender'))
from final_settings import apply_final_picture_settings,apply_final_video_output
from procedural_fx import write_ice_reveal_wav

WIDTH=540
HEIGHT=960
FPS=60
SAMPLES=8
START=1
END=12600

if os.environ.get('EP02_REVIEW_PROXY_ACK')!='YES':
    raise SystemExit(
        'No render started. Proposed REVIEW ONLY settings are 540x960, 60 fps, '
        '12,600 frames, 8 Cycles samples with denoising. Set '
        'EP02_REVIEW_PROXY_ACK=YES only after approving this profile.'
    )
backend=os.environ.get('EP02_CYCLES_BACKEND','OPTIX').upper()
from cycles_device import enable_cycles_gpu

master_path=Path(os.environ.get('EP02_MASTER_BLEND',str(PROJECT/'previews'/'master'/'episode-02-master-WIP.blend'))).expanduser().resolve()
if not master_path.is_file():
    raise SystemExit(f'Missing review master: {master_path}')
bpy.ops.wm.open_mainfile(filepath=str(master_path))
master=bpy.context.scene
if (master.frame_start,master.frame_end,master.render.fps)!=(START,END,FPS) or not master.render.use_sequencer:
    raise SystemExit('Master timeline differs from the required complete 210-second review.')
apply_final_picture_settings(bpy,master)

# A 2D proxy may be watched at full duration, but every scene still uses the
# same GPU backend; only the explicitly approved review dimensions/samples differ.
for scene in bpy.data.scenes:
    scene.render.resolution_x=WIDTH
    scene.render.resolution_y=HEIGHT
    scene.render.resolution_percentage=100
    if scene is not master:
        scene.cycles.samples=SAMPLES
        scene.cycles.use_denoising=True

devices=enable_cycles_gpu(bpy,backend)
seq=master.sequence_editor
legacy=[strip for strip in seq.strips
        if strip.type=='SOUND' and strip.name=='FX ice mystery cue']
procedural=[strip for strip in seq.strips
            if strip.type=='SOUND' and strip.name.startswith('FX procedural ice reveal shimmer')]
if len(legacy)==1 and not procedural:
    # Current WIP only: remove its packed spoken shock.wav take in memory, then
    # replace it with the deterministic cue. Never save this modified scene.
    seq.strips.remove(legacy[0])
    fx_path=write_ice_reveal_wav(PROJECT/'assets'/'procedural'/'ice-reveal.wav')
    cue=seq.strips.new_sound(name='FX procedural ice reveal shimmer (review copy)',
                             filepath=str(fx_path),channel=4,frame_start=3210)
    cue.sound.pack()
    cue.volume=.12
    cue.frame_final_end=3290
elif not legacy and len(procedural)==1:
    # A future candidate master built from the updated sound design already has
    # the replacement; preserve it without adding a duplicate cue.
    cue=procedural[0]
    if (cue.frame_final_start,cue.frame_final_end)!=(3210,3290):
        raise SystemExit('Candidate procedural ice cue has unexpected frame bounds.')
else:
    raise SystemExit(f'Expected one legacy cue or one replacement cue; found {len(legacy)} legacy and {len(procedural)} procedural.')

out=Path(os.environ.get('EP02_REVIEW_PROXY_OUT',str(PROJECT/'previews'/'full-review'))).resolve()
out.mkdir(parents=True,exist_ok=True)
path=out/'episode-02-review-proxy-540x960-60fps-8samples.mp4'
apply_final_video_output(master,path)
master.frame_set(START)
print('REVIEW PROXY ONLY; no final render, no master save, no readiness change.',flush=True)
print({'resolution':[WIDTH,HEIGHT],'fps':FPS,'frames':END-START+1,'samples':SAMPLES,
       'backend':backend,'devices':devices,'output':str(path)},flush=True)
started=time.monotonic()
bpy.ops.render.render(animation=True)
elapsed=time.monotonic()-started
if not path.is_file() or path.stat().st_size==0:
    raise SystemExit('Review-only proxy output missing or empty.')
report={
    'status':'REVIEW ONLY; not final output and not release approval',
    'resolution':[WIDTH,HEIGHT],
    'fps':FPS,
    'frames':END-START+1,
    'program_seconds':(END-START+1)/FPS,
    'cycles_samples':SAMPLES,
    'denoising':True,
    'gpu_backend':backend,
    'gpu_devices':devices,
    'elapsed_seconds':round(elapsed,3),
    'output':str(path),
    'output_bytes':path.stat().st_size,
    'master_saved_or_modified':False,
    'readiness_flags_changed':False,
    'final_render_started':False,
}
(out/'review-proxy-report.json').write_text(json.dumps(report,indent=2)+'\n')
print('Review proxy complete; human beginning-to-end playback and notes are still required.',flush=True)
