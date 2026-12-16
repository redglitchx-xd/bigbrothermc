"""One-job continuous final export, intentionally locked until QC is completed.

This script renders the actual Blender scene strips in one animation render,
not frame ranges or pre-rendered clips. It must not be unlocked until each QC
item is genuinely complete and execution limits support the whole job. It requires
an explicit OPTIX or CUDA device and has no silent CPU fallback. EP02_MASTER_BLEND
may point to a new approved candidate without overwriting the current WIP master.
"""
import json
import os
import sys
from pathlib import Path
import bpy
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'blender'))
from cycles_device import enable_cycles_gpu
from final_settings import apply_final_picture_settings, apply_final_video_output
checks=json.loads((root/'render_readiness.json').read_text())
required=('approved','animation_and_motion_qc','lighting_and_visual_qc',
          'dialogue_sound_and_subtitles_qc','asset_permissions_checked','continuous_runtime_feasible')
missing=[key for key in required if checks.get(key) is not True]
if missing:
    raise SystemExit('Final render blocked: unmet QA checks: '+', '.join(missing))
master=Path(os.environ.get('EP02_MASTER_BLEND',str(root/'previews'/'master'/'episode-02-master-WIP.blend'))).expanduser().resolve()
if not master.is_file():raise SystemExit('Master scene missing; build an approved candidate and re-check first.')
bpy.ops.wm.open_mainfile(filepath=str(master))
s=bpy.context.scene
if (s.frame_start,s.frame_end,s.render.fps)!=(1,12600,60) or not s.render.use_sequencer:
    raise SystemExit('Unexpected master timeline; refusing to render.')
# Preserve the exact target picture/audio settings, and require an explicitly
# selected NVIDIA GPU backend. There is deliberately no CPU fallback.
apply_final_picture_settings(bpy,s)
backend=os.environ.get('EP02_CYCLES_BACKEND','OPTIX').upper()
devices=enable_cycles_gpu(bpy,backend)
print('Cycles backend:',backend,'devices:',devices,flush=True)
out=root/'output';out.mkdir(exist_ok=True)
apply_final_video_output(s,out/'episode-02-pending.mp4')
print('Starting ONE continuous render. Pending file is not a validated deliverable.',flush=True)
bpy.ops.render.render(animation=True)
print('Render finished; verify codecs, duration, playback, sync and integrity before publication.',flush=True)
