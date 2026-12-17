#!/usr/bin/env python3
"""Apply output-resolution corrections to an existing Episode 02 master and render review-only stills.

Does not rebuild scenes or rigs, does not overwrite the input .blend, and does
not render the full episode. Scene-strip sources are raised to match the master
frame size, fixing the verified centered 360x640-in-540x960 black matte.
"""
from __future__ import annotations
import argparse, hashlib, json, sys
from pathlib import Path
import bpy
from PIL import Image


def sha256(path: Path) -> str:
    h=hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):
            h.update(block)
    return h.hexdigest()


def set_render_size(scene: bpy.types.Scene, width: int, height: int) -> None:
    scene.render.resolution_x=width
    scene.render.resolution_y=height
    scene.render.resolution_percentage=100
    scene.render.fps=60
    scene.render.fps_base=1.0


def nonblack_bounds(path: Path) -> tuple[int,int,int,int]:
    with Image.open(path) as source:
        im=source.convert('RGB')
        w,h=im.size
        pix=im.load()
        xs=[]; ys=[]
        for y in range(h):
            if any(max(pix[x,y])>5 for x in range(w)): ys.append(y)
        for x in range(w):
            if any(max(pix[x,y])>5 for y in range(h)): xs.append(x)
        if not xs or not ys: return (0,0,0,0)
        return (min(xs),min(ys),max(xs)+1,max(ys)+1)


def main() -> None:
    ap=argparse.ArgumentParser()
    ap.add_argument('--blend',type=Path,required=True)
    ap.add_argument('--support-root',type=Path,required=True)
    ap.add_argument('--output',type=Path,required=True)
    ap.add_argument('--review-stills',type=Path,required=True)
    args=ap.parse_args()
    source=args.blend.resolve(); support=args.support_root.resolve()
    final_project=args.output.resolve(); still_dir=args.review_stills.resolve()
    if tuple(bpy.app.version[:3])!=(5,0,1): raise SystemExit(f'Requires Blender 5.0.1, got {bpy.app.version_string}')
    source_hash=sha256(source)
    result=bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False)
    if 'FINISHED' not in result: raise SystemExit(f'Could not open existing master: {result}')
    blender_support=support/'BIGBROTHERMC_EP02'/'blender'
    sys.path.insert(0,str(blender_support))
    try:
        from dialogue import CAPTIONS,CUES
        from title_graphics import create_title_assets,subtitle_asset
        create_title_assets()
        for cue in CUES: subtitle_asset(cue[4])
        for caption in CAPTIONS.values(): subtitle_asset(caption)
    except Exception as exc:
        raise SystemExit(f'Could not prepare the project's existing VSE title/subtitle assets: {type(exc).__name__}: {exc}')
    master=bpy.data.scenes.get('Episode 02 - Master WIP')
    if not master or not master.sequence_editor: raise SystemExit('Existing master VSE scene is missing')
    scenes=list(bpy.data.scenes)
    if int(master.render.fps)!=60 or float(master.render.fps_base)!=1.0:
        raise SystemExit(f'Master timeline is not 60 fps: {master.render.fps}/{master.render.fps_base}')
    scene_strips=sorted((s for s in master.sequence_editor.strips if s.type=='SCENE'),key=lambda s:s.frame_final_start)
    if len(scene_strips)<4: raise SystemExit(f'Expected four established scene sections, found {len(scene_strips)}')
    for sc in scenes:
        set_render_size(sc,1440,2560)
    master.render.use_sequencer=True
    master.render.image_settings.file_format='FFMPEG'
    master.render.ffmpeg.format='MPEG4'
    master.render.ffmpeg.codec='H264'
    master.render.ffmpeg.constant_rate_factor='HIGH'
    master.render.ffmpeg.audio_codec='AAC'
    master.render.ffmpeg.audio_bitrate=320
    master.render.ffmpeg.audio_mixrate=48000
    master.render.filepath='//episode-02-final.mp4'
    final_project.parent.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(final_project),copy=True)
    if sha256(source)!=source_hash: raise SystemExit('Input Blender project changed; aborting')

    # Reopen the saved native-delivery settings, then make review-size proxy stills
    # from the existing master VSE only. No scene animation is rebuilt.
    r=bpy.ops.wm.open_mainfile(filepath=str(final_project),load_ui=False)
    if 'FINISHED' not in r: raise SystemExit('Could not reopen corrected project copy')
    master=bpy.data.scenes['Episode 02 - Master WIP']
    scenes=list(bpy.data.scenes)
    scene_strips=sorted((s for s in master.sequence_editor.strips if s.type=='SCENE'),key=lambda s:s.frame_final_start)
    for sc in bpy.data.scenes: set_render_size(sc,540,960)
    master.render.use_sequencer=True
    master.render.image_settings.file_format='PNG'
    master.render.image_settings.color_mode='RGB'
    master.render.image_settings.color_depth='8'
    master.render.filepath=''
    still_dir.mkdir(parents=True,exist_ok=True)
    choices=[('snowy_forest',scene_strips[0],0.28),
             ('herobrine',scene_strips[0],0.62),
             ('frozen_lake',scene_strips[1],0.42),
             ('shelter_interior',scene_strips[-1],0.36),
             ('shelter_entrance',scene_strips[-1],0.91)]
    rows=[]
    for label,strip,fraction in choices:
        start,end=int(strip.frame_final_start),int(strip.frame_final_end)
        frame=max(start,min(end-1,start+int((end-start)*fraction)))
        master.frame_set(frame)
        target=still_dir/f'{label}_resolution-fixed_f{frame:05d}.png'
        master.render.filepath=str(target.with_suffix(''))
        bpy.ops.render.render(write_still=True,scene=master.name)
        if not target.is_file(): raise SystemExit(f'No review render was produced for {label}')
        bounds=nonblack_bounds(target)
        with Image.open(target) as image: dimensions=image.size
        if dimensions!=(540,960): raise SystemExit(f'Unexpected resolution {dimensions} for {label}')
        # Require content to fill the output canvas, preventing the old center matte.
        if bounds!=(0,0,540,960):
            raise SystemExit(f'{label} still still has a black matte: content bounds {bounds}')
        rows.append({'label':label,'frame':frame,'strip':strip.name,'source_scene':strip.scene.name if strip.scene else None,'path':target.name,'resolution':list(dimensions),'content_bounds':list(bounds),'size_bytes':target.stat().st_size,'sha256':sha256(target)})
        print(f'FIXED_STILL_OK {label} frame={frame} content_bounds={bounds}',flush=True)
    if sha256(source)!=source_hash: raise SystemExit('Input Blender project changed after review rendering')
    # Restore native final-output settings in-memory and save the corrected copy.
    for sc in bpy.data.scenes: set_render_size(sc,1440,2560)
    master=bpy.data.scenes['Episode 02 - Master WIP']
    master.render.use_sequencer=True
    master.render.image_settings.file_format='FFMPEG'
    master.render.ffmpeg.format='MPEG4'; master.render.ffmpeg.codec='H264'
    master.render.ffmpeg.constant_rate_factor='HIGH'; master.render.ffmpeg.audio_codec='AAC'
    master.render.ffmpeg.audio_bitrate=320; master.render.ffmpeg.audio_mixrate=48000
    master.render.filepath='//episode-02-final.mp4'
    bpy.ops.wm.save_as_mainfile(filepath=str(final_project),copy=False)
    report={'status':'review_fixed','blender_version':bpy.app.version_string,'source_sha256':source_hash,'source_unchanged':sha256(source)==source_hash,'fixed_project':final_project.name,'fixed_project_sha256':sha256(final_project),'scene_count':len(scenes),'scene_strips':[{'name':s.name,'start':int(s.frame_final_start),'end':int(s.frame_final_end),'source_scene':s.scene.name if s.scene else None} for s in scene_strips],'output':{'width':1440,'height':2560,'aspect':'9:16','fps':60,'video_codec':'H.264','container':'MP4','audio_codec':'AAC','background_music':'none added','audio_strips_preserved':sum(1 for s in master.sequence_editor.strips if s.type=='SOUND')},'review_stills':rows,'full_episode_rendered':False}
    report_path=still_dir/'resolution-fix-report.json'
    report_path.write_text(json.dumps(report,indent=2)+'\n')
    print('RESOLUTION_FIX_REPORT '+json.dumps(report),flush=True)

if __name__=='__main__': main()
