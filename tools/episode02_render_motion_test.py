#!/usr/bin/env python3
"""Render only the missing Episode 02 master motion-test frames from the existing .blend."""
from __future__ import annotations
import argparse, hashlib, json, sys
from pathlib import Path
import bpy


def sha256(path: Path) -> str:
    h=hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):
            h.update(block)
    return h.hexdigest()


def main() -> None:
    ap=argparse.ArgumentParser()
    ap.add_argument('--blend',type=Path,required=True)
    ap.add_argument('--output',type=Path,required=True)
    ap.add_argument('--frames',type=int,default=180)
    ap.add_argument('--support-root',type=Path)
    args=ap.parse_args()
    blend=args.blend.resolve(); out=args.output.resolve()
    if tuple(bpy.app.version[:3])!=(5,0,1):
        raise SystemExit(f'Requires Blender 5.0.1, got {bpy.app.version_string}')
    before=sha256(blend)
    result=bpy.ops.wm.open_mainfile(filepath=str(blend),load_ui=False)
    if 'FINISHED' not in result:
        raise SystemExit(f'Could not open master: {result}')
    if args.support_root:
        support=args.support_root.resolve()/'BIGBROTHERMC_EP02'/'blender'
        sys.path.insert(0,str(support))
        try:
            from dialogue import CAPTIONS, CUES
            from title_graphics import create_title_assets, subtitle_asset
            create_title_assets()
            for cue in CUES: subtitle_asset(cue[4])
            for caption in CAPTIONS.values(): subtitle_asset(caption)
            print('Prepared existing VSE overlay assets from checked-out support scripts.',flush=True)
        except Exception as exc:
            print(f'Overlay setup warning: {type(exc).__name__}: {exc}',flush=True)
    master=bpy.data.scenes.get('Episode 02 - Master WIP') or bpy.context.scene
    if not master or not master.sequence_editor:
        raise SystemExit('Master scene or VSE is missing')
    strips=sorted((s for s in master.sequence_editor.strips if s.type=='SCENE'),key=lambda s:s.frame_final_start)
    if len(strips)<2:
        raise SystemExit(f'Expected multiple VSE scene strips, got {len(strips)}')
    if int(master.render.fps)!=60 or float(master.render.fps_base)!=1.0:
        raise SystemExit(f'Master is not native 60 fps: {master.render.fps}/{master.render.fps_base}')
    transition=int(strips[0].frame_final_end)
    first=max(int(strips[0].frame_final_start),transition-args.frames//2)
    last=first+args.frames-1
    if last>int(master.frame_end):
        last=int(master.frame_end); first=last-args.frames+1
    if first<int(master.frame_start) or last>int(master.frame_end):
        raise SystemExit(f'Cannot fit {args.frames} frames in master timeline')
    out.mkdir(parents=True,exist_ok=True)
    master.render.use_sequencer=True
    master.render.resolution_x=270; master.render.resolution_y=480
    master.render.resolution_percentage=100
    master.render.image_settings.file_format='PNG'
    master.render.image_settings.color_mode='RGB'
    master.render.image_settings.color_depth='8'
    if master.render.engine=='CYCLES':
        master.cycles.samples=8
        master.cycles.use_denoising=True
    rows=[]
    for i,frame in enumerate(range(first,last+1),1):
        master.frame_set(frame)
        # Assign a unique explicit path before each still render. Blender otherwise
        # reuses one still filepath and silently overwrites it for repeated calls.
        master.render.filepath=str(out/f'frame_{i:04d}')
        bpy.ops.render.render(write_still=True,scene=master.name)
        png=out/f'frame_{i:04d}.png'
        if not png.is_file() or png.stat().st_size<1000:
            raise SystemExit(f'Render did not write expected frame {png.name}')
        if i in (1,args.frames//4,args.frames//2,args.frames//2+1,3*args.frames//4,args.frames):
            rows.append({'index':i,'timeline_frame':frame,'active_strip':next((s.name for s in strips if s.frame_final_start<=frame<s.frame_final_end),None),'bytes':png.stat().st_size,'sha256':sha256(png)})
        if i%30==0 or i==args.frames:
            print(f'MOTION_RENDER_PROGRESS {i}/{args.frames}',flush=True)
    after=sha256(blend)
    if before!=after:
        raise SystemExit('Master .blend SHA-256 changed during read-only review rendering')
    report={'status':'rendered','blender_version':bpy.app.version_string,'source_project':str(blend),'source_sha256_before':before,'source_sha256_after':after,'source_unchanged':True,'fps':60,'resolution':[270,480],'requested_frames':args.frames,'actual_frames':len(list(out.glob('frame_*.png'))),'timeline_start':first,'timeline_end':last,'scene_transition_frame':transition,'samples':rows}
    (out/'motion-render-report.json').write_text(json.dumps(report,indent=2)+'\n')
    print('MOTION_RENDER_REPORT '+json.dumps(report),flush=True)

if __name__=='__main__': main()
