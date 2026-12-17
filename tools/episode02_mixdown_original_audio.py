#!/usr/bin/env python3
"""Export the existing VSE audio mix without replacing any dialogue or voice reference."""
import argparse,json
from pathlib import Path
import bpy

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--blend',type=Path,required=True);ap.add_argument('--output',type=Path,required=True);a=ap.parse_args()
 if tuple(bpy.app.version[:3])!=(5,0,1):raise RuntimeError('Blender 5.0.1 required')
 bpy.ops.wm.open_mainfile(filepath=str(a.blend.resolve()),load_ui=False)
 master=bpy.data.scenes.get('Episode 02 - Master WIP')
 if not master or not master.sequence_editor:raise RuntimeError('Master VSE missing')
 sounds=[s for s in master.sequence_editor.strips if s.type=='SOUND']
 if len(sounds)<100:raise RuntimeError(f'Expected original dialogue/effect strips, found {len(sounds)}')
 if master.render.fps!=60:raise RuntimeError('Master timeline fps changed')
 bpy.context.window.scene=master
 a.output.parent.mkdir(parents=True,exist_ok=True)
 result=bpy.ops.sound.mixdown(filepath=str(a.output),container='WAV',codec='PCM',format='S16',channels='STEREO',mixrate=48000)
 if 'FINISHED' not in result or not a.output.is_file():raise RuntimeError(f'VSE audio mixdown failed: {result}')
 report={'status':'original_vse_audio_mixed','source_blend':a.blend.name,'audio_strips':len(sounds),'timeline_frames':[master.frame_start,master.frame_end],'timeline_fps':60,'sample_rate':48000,'channels':2,'voice_substitution':False,'wav':str(a.output),'bytes':a.output.stat().st_size}
 a.output.with_suffix('.json').write_text(json.dumps(report,indent=2)+'\n');print('ORIGINAL_AUDIO_MIXDOWN',json.dumps(report),flush=True)
if __name__=='__main__':main()
