"""Full-length PCM mix and timing diagnostics; not a substitute for listening."""
from pathlib import Path
import os
import sys
import wave
import numpy as np
import bpy

root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'blender'))
from dialogue import audible_window
out=root/'previews'/'audio-qc';out.mkdir(parents=True,exist_ok=True)
master=Path(os.environ.get('EP02_MASTER_BLEND',str(root/'previews'/'master'/'episode-02-master-WIP.blend'))).expanduser().resolve()
bpy.ops.wm.open_mainfile(filepath=str(master))
s=bpy.context.scene;s.frame_start=1;s.frame_end=12600
p=out/'episode-02-vse-review.wav'
bpy.ops.sound.mixdown(filepath=str(p),container='WAV',codec='PCM',channels='STEREO',mixrate=48000,format='S16')
with wave.open(str(p),'rb') as f:
    channels,rate,width,count=f.getnchannels(),f.getframerate(),f.getsampwidth(),f.getnframes()
    raw=f.readframes(count)
if width!=2:raise SystemExit('Expected signed 16-bit PCM')
samples=np.frombuffer(raw,dtype='<i2')
peak=int(np.max(np.abs(samples))) if samples.size else 0
rms=float(np.sqrt(np.mean(samples.astype(np.float64)**2))) if samples.size else 0.0
clipped=int(np.count_nonzero(np.abs(samples)>=32760))
duration=count/rate
peak_db=20*np.log10(max(peak/32768,1e-12));rms_db=20*np.log10(max(rms/32768,1e-12))
print({'channels':channels,'rate':rate,'width':width,'frames':count,'seconds':round(duration,3),
       'peak':peak,'peak_dBFS':round(float(peak_db),2),'rms_dBFS':round(float(rms_db),2),
       'near_full_scale_samples':clipped})
expected=12600/60
if channels!=2 or rate!=48000 or width!=2 or abs(duration-expected)>.05:
    raise SystemExit('Full VSE audio mix has wrong format or duration')
if peak==0 or rms<2 or clipped:
    raise SystemExit('Full VSE audio mix is silent or clipped')

# Check all dialogue strips against actual audible regions, then verify that a
# corresponding atlas caption begins near voice onset and ends near voice offset.
strips=list(s.sequence_editor.strips)
dialogue=[x for x in strips if x.type=='SOUND' and x.channel==2]
captions=[x for x in strips if x.type=='IMAGE' and x.name.startswith('Minecraft subtitle: ')]
if len(dialogue)!=31 or len(captions)!=31:
    raise SystemExit(f'Expected 31 dialogue/caption pairs; got {len(dialogue)}/{len(captions)}')
report=[];timing_failures=[]
for audio in sorted(dialogue,key=lambda x:x.frame_final_start):
    source=Path(bpy.path.abspath(audio.sound.filepath))
    if not source.is_file():
        # Packed strips use their original absolute path in this project.
        timing_failures.append((audio.name,'source path unavailable'));continue
    first,last=audible_window(source)
    start=float(audio.frame_final_start);audible_start=start+first*60;audible_end=start+last*60
    candidates=[c for c in captions if c.frame_final_start>=start-1 and c.frame_final_start<audio.frame_final_end+1]
    if len(candidates)!=1:
        timing_failures.append((audio.name,f'{len(candidates)} overlapping subtitle candidates'));continue
    cap=candidates[0];onset_error=cap.frame_final_start-audible_start;tail_error=cap.frame_final_end-audible_end
    if abs(onset_error)>4 or tail_error < -3 or tail_error > 12:
        timing_failures.append((audio.name,round(onset_error,2),round(tail_error,2)))
    report.append({'dialogue':audio.name,'caption':cap.name,
                   'audible_start_frame':round(audible_start,2),'caption_start_frame':cap.frame_final_start,
                   'audible_end_frame':round(audible_end,2),'caption_end_frame':cap.frame_final_end,
                   'start_error_frames':round(onset_error,2),'tail_frames':round(tail_error,2),
                   'gain':round(audio.volume,3)})
# Dialogue shouldn't overlap itself; SFX are intentionally allowed underneath.
for previous,current in zip(sorted(dialogue,key=lambda x:x.frame_final_start),sorted(dialogue,key=lambda x:x.frame_final_start)[1:]):
    if current.frame_final_start < previous.frame_final_end:
        timing_failures.append((previous.name,current.name,'overlapping dialogue strips'))
if timing_failures:
    raise SystemExit('Dialogue/subtitle timing needs review: '+repr(timing_failures[:12]))

from json import dumps
(out/'dialogue-subtitle-audit.json').write_text(dumps(report,indent=2)+'\n')
print(f'PASS: full {duration:.2f}s stereo PCM mix is non-silent and unclipped; {len(report)} captions follow measured active-speech bounds.')
print('NOT CHECKED: human intelligibility, exact wording/word sync, subjective balance, rights, or final encoded MP4.')
