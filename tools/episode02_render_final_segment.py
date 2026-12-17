#!/usr/bin/env python3
"""Render a deterministic frame range from the existing Episode 02 master VSE."""
import argparse, hashlib, json
from pathlib import Path
import bpy

def sha(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for x in iter(lambda:f.read(1024*1024),b''): h.update(x)
 return h.hexdigest()

def main():
 ap=argparse.ArgumentParser(); ap.add_argument('--blend',type=Path,required=True); ap.add_argument('--output',type=Path,required=True); ap.add_argument('--start',type=int,required=True); ap.add_argument('--end',type=int,required=True); a=ap.parse_args()
 if tuple(bpy.app.version[:3])!=(5,0,1): raise RuntimeError('Blender 5.0.1 required')
 source=a.blend.resolve(); out=a.output.resolve(); source_hash=sha(source)
 bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False)
 master=bpy.data.scenes.get('Episode 02 - Master WIP')
 if not master or not master.sequence_editor: raise RuntimeError('Master VSE missing')
 if (a.start<master.frame_start or a.end>master.frame_end or a.end<a.start): raise RuntimeError(f'Invalid shard {a.start}..{a.end} for {master.frame_start}..{master.frame_end}')
 if master.render.fps!=60 or master.render.fps_base!=1.0: raise RuntimeError('Master must remain 60 fps')
 if not master.render.use_sequencer: raise RuntimeError('Master VSE compositor disabled')
 scene_strips=[s for s in master.sequence_editor.strips if s.type=='SCENE']
 audio_strips=[s for s in master.sequence_editor.strips if s.type=='SOUND']
 if len(scene_strips)<4 or len(audio_strips)<100: raise RuntimeError(f'Master content incomplete: scene={len(scene_strips)}, sound={len(audio_strips)}')
 for sc in bpy.data.scenes:
  sc.render.resolution_x=1440; sc.render.resolution_y=2560; sc.render.resolution_percentage=100; sc.render.fps=60; sc.render.fps_base=1.0
 master.frame_start=a.start; master.frame_end=a.end
 master.render.use_sequencer=True
 master.render.image_settings.file_format='FFMPEG'
 master.render.ffmpeg.format='MPEG4'; master.render.ffmpeg.codec='H264'; master.render.ffmpeg.audio_codec='NONE'
 master.render.ffmpeg.constant_rate_factor='HIGH'; master.render.ffmpeg.ffmpeg_preset='GOOD'
 master.render.filepath=str(out.with_suffix(''))
 out.parent.mkdir(parents=True,exist_ok=True)
 print('FINAL_SEGMENT_START',json.dumps({'range':[a.start,a.end],'fps':60,'resolution':[1440,2560],'scene_strips':len(scene_strips),'sound_strips':len(audio_strips),'source_sha256':source_hash,'path':str(out)}),flush=True)
 bpy.ops.render.render(animation=True,scene=master.name)
 if not out.is_file() or out.stat().st_size<100_000: raise RuntimeError('Segment MP4 missing or too small')
 report={'range':[a.start,a.end],'frames':a.end-a.start+1,'fps':60,'resolution':[1440,2560],'source_project':source.name,'source_sha256':source_hash,'segment':out.name,'segment_sha256':sha(out),'size_bytes':out.stat().st_size,'scene_strips':len(scene_strips),'sound_strips_preserved':len(audio_strips),'rendered_by':'Blender 5.0.1 VSE'}
 out.with_suffix('.json').write_text(json.dumps(report,indent=2)+'\n')
 print('FINAL_SEGMENT_COMPLETE',json.dumps(report),flush=True)
if __name__=='__main__': main()
