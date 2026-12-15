"""One-job continuous final export, intentionally locked until QC is completed.

This script renders the actual Blender scene strips in one animation render,
not frame ranges or pre-rendered clips. It must not be unlocked until each QC
item is genuinely complete and execution limits support the whole job.
"""
import json
from pathlib import Path
import bpy
root=Path(__file__).resolve().parents[1]
checks=json.loads((root/'render_readiness.json').read_text())
required=('approved','animation_and_motion_qc','lighting_and_visual_qc',
          'dialogue_sound_and_subtitles_qc','asset_permissions_checked','continuous_runtime_feasible')
missing=[key for key in required if checks.get(key) is not True]
if missing:
    raise SystemExit('Final render blocked: unmet QA checks: '+', '.join(missing))
master=root/'previews'/'master'/'episode-02-master-WIP.blend'
if not master.is_file():raise SystemExit('Master scene missing; rebuild and re-check first.')
bpy.ops.wm.open_mainfile(filepath=str(master))
s=bpy.context.scene
if (s.frame_start,s.frame_end,s.render.fps)!=(1,12600,60) or not s.render.use_sequencer:
    raise SystemExit('Unexpected master timeline; refusing to render.')
# Native vertical output, still rendered as one animation, with embedded audio.
for scene in bpy.data.scenes:
    scene.render.resolution_x=1080;scene.render.resolution_y=1920;scene.render.resolution_percentage=100
    if scene is not s:
        scene.render.engine='CYCLES';scene.cycles.samples=32;scene.cycles.use_denoising=True
for strip in s.sequence_editor.strips:
    if strip.type=='TEXT':strip.font_size*=3
s.render.image_settings.file_format='FFMPEG';s.render.image_settings.color_mode='RGB'
s.render.ffmpeg.format='MPEG4';s.render.ffmpeg.codec='H264';s.render.ffmpeg.constant_rate_factor='HIGH'
s.render.ffmpeg.audio_codec='AAC';s.render.ffmpeg.audio_channels='STEREO';s.render.ffmpeg.audio_mixrate=48000;s.render.ffmpeg.audio_bitrate=192
s.render.ffmpeg.use_autosplit=False
out=root/'output';out.mkdir(exist_ok=True)
s.render.filepath=str(out/'episode-02-pending.mp4')
print('Starting ONE continuous render. Pending file is not a validated deliverable.',flush=True)
bpy.ops.render.render(animation=True)
print('Render finished; verify codecs, duration, playback, sync and integrity before publication.',flush=True)
