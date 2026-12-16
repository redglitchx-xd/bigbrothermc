"""Short, reduced-resolution Blender VSE H.264/AAC export diagnostic.

This file is a disposable technical test, not a final edit or quality approval.
"""
from pathlib import Path
import os
import bpy,subprocess,imageio_ffmpeg,json
root=Path(__file__).resolve().parents[1];out=root/'previews'/'encoder-qc';out.mkdir(parents=True,exist_ok=True)
master=Path(os.environ.get('EP02_MASTER_BLEND',str(root/'previews'/'master'/'episode-02-master-WIP.blend'))).expanduser().resolve()
bpy.ops.wm.open_mainfile(filepath=str(master))
s=bpy.context.scene;s.frame_start=150;s.frame_end=209;s.frame_set(150)
for sc in bpy.data.scenes:
 sc.render.resolution_x=120;sc.render.resolution_y=216;sc.render.resolution_percentage=100
 if sc is not s:sc.render.engine='CYCLES';sc.cycles.samples=1;sc.cycles.use_denoising=False
for x in s.sequence_editor.strips:
 if x.type=='TEXT':x.font_size=7
 if x.type=='IMAGE' and x.channel==6:x.transform.scale_x=1/9;x.transform.scale_y=1/9
s.render.image_settings.media_type='VIDEO';s.render.image_settings.file_format='FFMPEG';s.render.image_settings.color_mode='RGB'
s.render.ffmpeg.format='MPEG4';s.render.ffmpeg.codec='H264';s.render.ffmpeg.constant_rate_factor='HIGH'
s.render.ffmpeg.audio_codec='AAC';s.render.ffmpeg.audio_channels='STEREO';s.render.ffmpeg.audio_mixrate=48000;s.render.ffmpeg.audio_bitrate=192
s.render.ffmpeg.use_autosplit=False;s.render.use_sequencer=True;s.render.fps=60
path=out/'blender-native-encoder-check.mp4';s.render.filepath=str(path)
bpy.ops.render.render(animation=True)
if not path.is_file() or path.stat().st_size<4096:raise SystemExit('Blender native output is missing or empty')
ff=imageio_ffmpeg.get_ffmpeg_exe()
probe=subprocess.run([ff,'-hide_banner','-i',str(path),'-f','null','-'],capture_output=True,text=True)
log=probe.stderr;print(log)
if probe.returncode or 'Video: h264' not in log or 'yuv420p' not in log or 'Audio: aac' not in log or 'stereo' not in log:
 raise SystemExit('Blender VSE export does not have the required H.264/yuv420p/AAC-stereo streams')
print('PASS: Blender renders one contiguous 60-frame VSE MP4 with H.264/yuv420p and AAC stereo.')
print('NOT CHECKED: full-resolution sync, loudness, story, picture quality, licensing, final render feasibility.')
