"""Render contiguous low-resolution review reels across every episode scene.

This is for human movement/framing review only. It is silent, not final quality,
and never unlocks the continuous full-resolution render.
"""
from pathlib import Path
import os,subprocess,shutil
import bpy
from PIL import Image,ImageDraw
import imageio_ffmpeg

root=Path(__file__).resolve().parents[1]
out=root/'previews'/'scene-review';out.mkdir(parents=True,exist_ok=True)
master=root/'previews'/'master'/'episode-02-master-WIP.blend'
bpy.ops.wm.open_mainfile(filepath=str(master))
s=bpy.context.scene
s.render.resolution_x=160;s.render.resolution_y=284;s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG';s.render.use_sequencer=True
for scene in bpy.data.scenes:
    scene.render.resolution_x=160;scene.render.resolution_y=284;scene.render.resolution_percentage=100
    if scene!=s:
        scene.render.engine='CYCLES';scene.cycles.samples=4;scene.cycles.use_denoising=True
for strip in s.sequence_editor.strips:
    if strip.type=='TEXT':strip.font_size=7

reels=[
    ('01-walk',105,194),
    ('02-camp-approach',2221,2310),
    ('03-ice-reflection',3250,3339),
    ('04-storm-shield',4600,4689),
    ('05-construction',6100,6189),
    ('05-frame-8400',8360,8449),
    ('06-shelter-entry',8701,8790),
    ('07-sleeping-exchange',11200,11289),
    ('08-door-reaction',12280,12369),
]
requested={label for label in os.environ.get('REVIEW_ONLY','').split(',') if label}
if requested:
    unknown=requested-{label for label,_,_ in reels}
    if unknown:raise SystemExit('Unknown review reel(s): '+', '.join(sorted(unknown)))
    reels=[item for item in reels if item[0] in requested]
ffmpeg=imageio_ffmpeg.get_ffmpeg_exe()
for label,start,end in reels:
    frames=out/(label+'-frames');frames.mkdir(exist_ok=True)
    for i,frame in enumerate(range(start,end+1)):
        s.frame_set(frame);s.render.filepath=str(frames/f'{i:04d}.png')
        bpy.ops.render.render(write_still=True)
    mp4=out/(label+'.mp4')
    subprocess.run([ffmpeg,'-y','-loglevel','error','-framerate','60','-i',str(frames/'%04d.png'),
                    '-c:v','libx264','-preset','slow','-crf','20','-pix_fmt','yuv420p',str(mp4)],check=True)
    sample_count=12
    samples=[]
    for j in range(sample_count):
        index=round(j*(end-start)/(sample_count-1))
        with Image.open(frames/f'{index:04d}.png') as im:samples.append((start+index,im.convert('RGB').copy()))
    sheet=Image.new('RGB',(4*160,3*304),(24,26,32));draw=ImageDraw.Draw(sheet)
    for j,(frame,im) in enumerate(samples):
        x=(j%4)*160;y=(j//4)*304
        sheet.paste(im,(x,y+20));draw.text((x+3,y+3),str(frame),fill=(255,226,120))
    sheet.save(out/(label+'-filmstrip.jpg'),quality=90)
    shutil.rmtree(frames)
    print(f'REVIEW {label} frames {start}-{end} ({end-start+1} contiguous frames)',flush=True)
print(f'{len(reels)} silent contiguous review reels and sampled filmstrips rendered. Human review required; no readiness flag is changed.')
