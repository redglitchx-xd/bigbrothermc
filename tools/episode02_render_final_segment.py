#!/usr/bin/env python3
"""Render a deterministic frame range from the existing Episode 02 master VSE."""
import argparse, hashlib, json, subprocess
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
 master.render.image_settings.file_format='PNG'
 master.render.image_settings.color_mode='RGB'
 master.render.filepath=str(out.parent/'frame_')
 out.parent.mkdir(parents=True,exist_ok=True)
 print('FINAL_SEGMENT_START',json.dumps({'range':[a.start,a.end],'fps':60,'resolution':[1440,2560],'scene_strips':len(scene_strips),'sound_strips':len(audio_strips),'source_sha256':source_hash,'path':str(out)}),flush=True)
 bpy.ops.render.render(animation=True,scene=master.name)
 frames=[out.parent/f'frame_{n:04d}.png' for n in range(a.start,a.end+1)]
 missing=[str(p) for p in frames if not p.is_file() or p.stat().st_size<10_000]
 if missing: raise RuntimeError(f'Missing/empty rendered PNG frames: {missing[:8]} (missing={len(missing)})')
 subprocess.run(['ffmpeg','-hide_banner','-loglevel','error','-y','-framerate','60','-start_number',str(a.start),'-i',str(out.parent/'frame_%04d.png'),'-frames:v',str(a.end-a.start+1),'-c:v','libx264','-preset','medium','-crf','18','-pix_fmt','yuv420p','-r','60','-an','-movflags','+faststart',str(out)],check=True)
 minimum_size=1_000 if a.end==a.start else 100_000
 if not out.is_file() or out.stat().st_size<minimum_size: raise RuntimeError(f'Segment MP4 missing or too small: required={minimum_size}, actual={out.stat().st_size if out.exists() else 0}')
 probe=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-select_streams','v:0','-show_entries','stream=width,height,r_frame_rate,avg_frame_rate,nb_read_frames','-show_entries','format=duration','-of','json',str(out)]))
 s=probe['streams'][0]
 if (s['width'],s['height'],s['r_frame_rate'],s['avg_frame_rate'],int(s['nb_read_frames']))!=(1440,2560,'60/1','60/1',a.end-a.start+1): raise RuntimeError(f'Encoded shard verification failed: {probe}')
 if len(frames)>1:
  for p in frames: p.unlink()
 report={'range':[a.start,a.end],'frames':a.end-a.start+1,'fps':60,'resolution':[1440,2560],'source_project':source.name,'source_sha256':source_hash,'segment':out.name,'segment_sha256':sha(out),'size_bytes':out.stat().st_size,'scene_strips':len(scene_strips),'sound_strips_preserved':len(audio_strips),'rendered_png_frames':len(frames),'encoded_probe':probe,'rendered_by':'Blender 5.0.1 VSE and FFmpeg libx264'}
 out.with_suffix('.json').write_text(json.dumps(report,indent=2)+'\n')
 print('FINAL_SEGMENT_COMPLETE',json.dumps(report),flush=True)
if __name__=='__main__': main()
