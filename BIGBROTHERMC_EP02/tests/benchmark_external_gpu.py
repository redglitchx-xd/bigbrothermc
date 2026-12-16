"""External-GPU feasibility probe; never the final export.

Run with native Blender 5.0.1 on the proposed GPU host. It keeps the exact final
1080x1920, 60 fps, 32-Cycles-sample, denoising, H.264/AAC settings. Only the
benchmark time window is shortened: eight 5-frame scene samples plus one 240-frame
continuous end-scene probe. It does not edit or save the WIP .blend and does not
change readiness flags.

Required explicit acknowledgement prevents accidental execution:
  EP02_GPU_BENCHMARK_ACK=YES EP02_CYCLES_BACKEND=OPTIX blender -b \
    --python BIGBROTHERMC_EP02/tests/benchmark_external_gpu.py
"""
from pathlib import Path
import hashlib
import json
import os
import platform
import shutil
import subprocess
import sys
import time

import bpy

PROJECT=Path(__file__).resolve().parents[1]
ROOT=PROJECT.parent
sys.path.insert(0,str(PROJECT/'blender'))
from cycles_device import enable_cycles_gpu
from final_settings import apply_final_picture_settings,apply_final_video_output

if os.environ.get('EP02_GPU_BENCHMARK_ACK')!='YES':
    raise SystemExit('Benchmark not started. Set EP02_GPU_BENCHMARK_ACK=YES explicitly.')
if tuple(bpy.app.version[:3])!=(5,0,1):
    raise SystemExit(f'Expected Blender 5.0.1, found {bpy.app.version_string}; refusing mismatched benchmark.')

master_path=PROJECT/'previews'/'master'/'episode-02-master-WIP.blend'
if not master_path.is_file():
    raise SystemExit(f'Missing WIP master: {master_path}')
out=Path(os.environ.get('EP02_GPU_BENCHMARK_OUT',str(PROJECT/'previews'/'external-gpu-benchmark'))).resolve()
out.mkdir(parents=True,exist_ok=True)
backend=os.environ.get('EP02_CYCLES_BACKEND','OPTIX').upper()

nvidia_smi=shutil.which('nvidia-smi')
if not nvidia_smi:
    raise SystemExit('nvidia-smi is unavailable; this is not a verifiable NVIDIA GPU benchmark host.')
gpu_probe=subprocess.run([nvidia_smi,'--query-gpu=name,memory.total,driver_version','--format=csv,noheader'],
                         capture_output=True,text=True,check=True)
gpu_lines=[line.strip() for line in gpu_probe.stdout.splitlines() if line.strip()]
if not gpu_lines:
    raise SystemExit('nvidia-smi found no visible GPU.')

bpy.ops.wm.open_mainfile(filepath=str(master_path))
master=bpy.context.scene
if (master.frame_start,master.frame_end,master.render.fps)!=(1,12600,60) or not master.render.use_sequencer:
    raise SystemExit('WIP master timeline does not match the 1–12600, 60 fps VSE target.')
apply_final_picture_settings(bpy,master)
devices=enable_cycles_gpu(bpy,backend)

# Five adjacent full-resolution frames per story scene. These provide a spread
# of actual scene costs without substituting for full-scene visual review.
scene_windows=(
    ('scene-01',630,1500),
    ('scene-02',2220,1500),
    ('scene-03',3400,1500),
    ('scene-04',5200,1500),
    ('scene-05',7400,2700),
    ('scene-06',9100,1800),
    ('scene-07',11200,1500),
    ('scene-08',12290,600),
)
master.render.image_settings.media_type='IMAGE'
master.render.image_settings.file_format='PNG'
master.render.image_settings.color_mode='RGB'
per_scene=[]
for label,center,frame_count in scene_windows:
    values=[]
    for frame in range(center-2,center+3):
        master.frame_set(frame)
        master.render.filepath=str(out/f'{label}-{frame:05}.png')
        started=time.monotonic()
        bpy.ops.render.render(write_still=True)
        elapsed=time.monotonic()-started
        values.append(elapsed)
        print('STILL',label,frame,round(elapsed,3),flush=True)
    per_scene.append({
        'scene':label,
        'frames':[center-2,center+2],
        'seconds_each': [round(value,3) for value in values],
        'mean_seconds_per_frame':sum(values)/len(values),
        'max_seconds_per_frame':max(values),
        'timeline_frames':frame_count,
    })

# One explicit continuous encoder/render probe, including the scene 7→8 seam,
# final-scene ambience and the start of the scene-08 dialogue. This is a 4 s
# benchmark segment, not a shortened deliverable.
probe_start,probe_end=11941,12180
master.frame_start=probe_start
master.frame_end=probe_end
probe_path=out/f'benchmark-only-{probe_start}-{probe_end}.mp4'
apply_final_video_output(master,probe_path)
master.frame_set(probe_start)
started=time.monotonic()
bpy.ops.render.render(animation=True)
probe_elapsed=time.monotonic()-started
actual_probe=probe_path if probe_path.exists() else None
if actual_probe is None:
    candidates=sorted(out.glob(f'benchmark-only-{probe_start}-{probe_end}*'))
    actual_probe=candidates[0] if candidates else None
if actual_probe is None or actual_probe.stat().st_size==0:
    raise SystemExit('Continuous H.264/AAC probe did not create a nonempty output file.')

weighted_mean=sum(row['mean_seconds_per_frame']*row['timeline_frames'] for row in per_scene)/12600
weighted_max=sum(row['max_seconds_per_frame']*row['timeline_frames'] for row in per_scene)/12600
continuous_seconds_per_frame=probe_elapsed/(probe_end-probe_start+1)
nominal_seconds_per_frame=max(weighted_mean,continuous_seconds_per_frame)
conservative_seconds_per_frame=max(weighted_max,continuous_seconds_per_frame)
report={
    'status':'BENCHMARK ONLY; not final render or release approval',
    'blender_version':bpy.app.version_string,
    'operating_system':platform.platform(),
    'cpu_count':os.cpu_count(),
    'gpu_backend':backend,
    'gpu_devices':devices,
    'nvidia_smi':gpu_lines,
    'master_sha256':hashlib.sha256(master_path.read_bytes()).hexdigest(),
    'settings':{
        'resolution':[1080,1920],
        'percentage':100,
        'fps':60,
        'frame_count':12600,
        'cycles_samples':32,
        'denoising':True,
        'output_video':'H.264 / MPEG-4, CRF HIGH',
        'output_audio':'AAC stereo, 48 kHz, 192 kb/s',
    },
    'scene_samples':per_scene,
    'continuous_probe':{
        'frame_range':[probe_start,probe_end],
        'frame_count':probe_end-probe_start+1,
        'expected_program_seconds':(probe_end-probe_start+1)/60,
        'elapsed_seconds':round(probe_elapsed,3),
        'observed_fps':round((probe_end-probe_start+1)/probe_elapsed,4),
        'output_file':str(actual_probe),
        'output_bytes':actual_probe.stat().st_size,
    },
    'projection':{
        'weighted_mean_frame_seconds':round(weighted_mean,3),
        'weighted_max_sample_frame_seconds':round(weighted_max,3),
        'continuous_probe_seconds_per_frame':round(continuous_seconds_per_frame,3),
        'nominal_hours':round(nominal_seconds_per_frame*12600/3600,2),
        'conservative_hours_plus_20_percent':round(conservative_seconds_per_frame*12600/3600*1.2,2),
        'caveat':'Linear extrapolation from short samples; long-run thermals, interruptions, peak memory, and complete encode integrity remain unproven.',
    },
    'readiness_flags_changed':False,
    'master_saved_or_modified':False,
    'final_render_started':False,
}
report_path=out/'external-gpu-benchmark.json'
report_path.write_text(json.dumps(report,indent=2)+'\n')
print('REPORT',report_path,flush=True)
print('PROJECTED HOURS',report['projection']['nominal_hours'],
      'conservative',report['projection']['conservative_hours_plus_20_percent'],flush=True)
