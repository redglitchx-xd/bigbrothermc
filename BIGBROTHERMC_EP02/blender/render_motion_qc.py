"""Render ten short genuine Blender motion checks; NOT final-quality output.

Run after building master. Outputs silent review clips, not episode segments. The
final deliverable must be rendered separately in one continuous animation job.
"""
from pathlib import Path
import subprocess, shutil
import bpy
from PIL import Image,ImageDraw
import imageio_ffmpeg
root=Path(__file__).resolve().parents[1];out=root/'previews'/'motion-qc';out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(root/'previews'/'master'/'episode-02-master-WIP.blend'))
s=bpy.context.scene;s.render.resolution_x=120;s.render.resolution_y=216;s.render.resolution_percentage=100;s.render.image_settings.file_format='PNG'
for scene in bpy.data.scenes:
    if scene==s:continue
    scene.render.resolution_x=120;scene.render.resolution_y=216;scene.render.resolution_percentage=100
    scene.render.engine='CYCLES';scene.cycles.samples=1;scene.cycles.use_denoising=False
for item in s.sequence_editor.strips:
    if item.type=='TEXT':item.font_size=7
# Each clip is 24 contiguous frames at 60 fps; short but real motion, never final.
starts=[180,625,1900,2400,3390,5180,6905,8390,9090,10800]
thumbs=[]
for i,start in enumerate(starts,1):
    d=out/f'clip-{i:02d}-frames';d.mkdir(exist_ok=True)
    for j in range(24):
        s.frame_set(start+j);s.render.filepath=str(d/f'{j:04d}.png');bpy.ops.render.render(write_still=True)
    ffmpeg=imageio_ffmpeg.get_ffmpeg_exe();dest=out/f'clip-{i:02d}.mp4'
    subprocess.run([ffmpeg,'-y','-loglevel','error','-framerate','60','-i',str(d/'%04d.png'),'-c:v','libx264','-pix_fmt','yuv420p',str(dest)],check=True)
    row=[]
    for j in (0,11,23):
        with Image.open(d/f'{j:04d}.png') as im:row.append(im.convert('RGB').copy())
    thumbs.append((start,row));shutil.rmtree(d)
    print(f'QC {i}/10 frames {start}–{start+23}',flush=True)
# Contact sheet supplements the clips; it is NOT a substitute for watching motion.
sheet=Image.new('RGB',(360,236*len(thumbs)),(30,30,30));draw=ImageDraw.Draw(sheet)
for i,(start,row) in enumerate(thumbs):
    y=236*i;draw.text((4,y+2),f'{i+1}: frames {start}–{start+23}',fill='white')
    for j,im in enumerate(row):sheet.paste(im,(120*j,y+20))
sheet.save(out/'contact.png')
print('Ten silent 0.4 s Blender clips rendered; playback inspection remains required.')
