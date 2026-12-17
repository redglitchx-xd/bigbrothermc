#!/usr/bin/env python3
"""Package a prior GitHub Actions validation artifact with a verified motion MP4."""
from __future__ import annotations
import argparse, hashlib, json, shutil, subprocess
from pathlib import Path
from PIL import Image, ImageStat


def digest(p: Path) -> str:
    h=hashlib.sha256()
    with p.open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):
            h.update(block)
    return h.hexdigest()


def image_info(p: Path) -> dict:
    with Image.open(p) as im:
        im.load()
        rgb=im.convert('RGB')
        stats=ImageStat.Stat(rgb)
        extrema=rgb.getextrema()
        return {'path':p.name,'width':im.width,'height':im.height,
                'bytes':p.stat().st_size,'sha256':digest(p),
                'mean_rgb':[round(x,3) for x in stats.mean],
                'stddev_rgb':[round(x,3) for x in stats.stddev],
                'extrema':extrema,
                'nonblack':any(hi>2 for lo,hi in extrema)}


def main():
    ap=argparse.ArgumentParser()
    ap.add_argument('--input',type=Path,required=True)
    ap.add_argument('--output',type=Path,required=True)
    ap.add_argument('--run-id',required=True)
    args=ap.parse_args()
    files=list(args.input.rglob('episode02-validation.json'))
    if not files:
        raise SystemExit(f'No machine report in downloaded artifact: {args.input}')
    report_path=files[0]
    report=json.loads(report_path.read_text())
    if report.get('blender_version')!='5.0.1':
        raise SystemExit(f"Unexpected Blender version: {report.get('blender_version')}")
    if report.get('status')!='passed':
        raise SystemExit(f"Project validation did not pass: {report.get('status')}")
    projects=report.get('projects',[])
    if len(projects)!=6 or any(p.get('open_status')!='opened' or not p.get('input_hash_preserved') for p in projects):
        raise SystemExit('One or more of the six project opens or hash checks failed.')
    stills=list((report_path.parent/'stills').glob('*.png'))
    if len(stills)<5:
        raise SystemExit(f'Expected five master stills; found {len(stills)}')
    still_report=[image_info(p) for p in sorted(stills)]
    if any(not x['nonblack'] for x in still_report):
        raise SystemExit('A still is fully black or blank.')
    if any((x['width'],x['height'])!=(540,960) for x in still_report):
        raise SystemExit('Unexpected still resolution.')
    motion_dirs=list(report_path.parent.rglob('motion_frames'))
    if not motion_dirs:
        raise SystemExit('Motion frames missing from validation artifact.')
    source_frames=sorted(motion_dirs[0].glob('*.png'))
    if len(source_frames)!=180:
        raise SystemExit(f'Expected 180 rendered frames, found {len(source_frames)}: {[p.name for p in source_frames[:6]]}')
    args.output.mkdir(parents=True,exist_ok=True)
    # Preserve the original artifact tree, including the six compressed source
    # files and six reconstructed copies, then add a normalized frame sequence.
    for item in args.input.iterdir():
        dest=args.output/item.name
        if item.is_dir(): shutil.copytree(item,dest,dirs_exist_ok=True)
        else: shutil.copy2(item,dest)
    sequence=args.output/'motion_sequence'
    sequence.mkdir(exist_ok=True)
    motion_infos=[]
    for i,p in enumerate(source_frames,1):
        with Image.open(p) as im:
            im.load()
            if im.size!=(270,480):
                raise SystemExit(f'Motion frame dimension mismatch at {p.name}: {im.size}')
        target=sequence/f'frame_{i:04d}.png'
        shutil.copy2(p,target)
        if i in (1,45,90,91,135,180):
            motion_infos.append(image_info(target))
    clip=args.output/'episode02-master-motion-test-270x480-60fps.mp4'
    cmd=['ffmpeg','-hide_banner','-loglevel','error','-y','-framerate','60','-start_number','1',
         '-i',str(sequence/'frame_%04d.png'),'-frames:v','180','-an','-c:v','libx264',
         '-preset','veryfast','-crf','20','-pix_fmt','yuv420p','-movflags','+faststart',str(clip)]
    proc=subprocess.run(cmd,text=True,capture_output=True)
    if proc.returncode:
        raise SystemExit(f'FFmpeg failed ({proc.returncode}): {proc.stderr}')
    probe=subprocess.run(['ffprobe','-v','error','-count_frames','-select_streams','v:0',
      '-show_entries','stream=width,height,r_frame_rate,avg_frame_rate,nb_frames,nb_read_frames',
      '-show_entries','format=duration','-of','json',str(clip)],text=True,capture_output=True,check=True)
    probe_data=json.loads(probe.stdout); stream=probe_data['streams'][0]
    if (stream.get('width'),stream.get('height'),stream.get('r_frame_rate'),stream.get('avg_frame_rate'))!=(270,480,'60/1','60/1'):
        raise SystemExit(f'Unexpected encoded motion stream: {stream}')
    if int(stream.get('nb_read_frames',stream.get('nb_frames',0)))!=180:
        raise SystemExit(f'Unexpected encoded frame count: {stream}')
    motion_report={
      'result':'passed','source_actions_run_id':args.run_id,
      'blender_version':report['blender_version'],
      'master':next(p for p in projects if 'master' in p['path']),
      'projects':[{k:p.get(k) for k in ('path','sha256_before','sha256_after','open_status','input_hash_preserved','scene_count','object_count','collection_count','materials_count','images_count','actions_count','scenes','master_vse')} for p in projects],
      'still_images':still_report,
      'motion_test':{**report.get('motion_test',{}),'encoded_file':clip.name,
                     'encoded_sha256':digest(clip),'encoded_bytes':clip.stat().st_size,
                     'ffprobe':probe_data,'sampled_frames':motion_infos},
      'source_validation_report_sha256':digest(report_path),
    }
    (args.output/'episode02-finalized-validation.json').write_text(json.dumps(motion_report,indent=2,ensure_ascii=False)+'\n')
    (args.output/'motion-test-ffprobe.json').write_text(json.dumps(probe_data,indent=2)+'\n')
    print('VALIDATION_PACKAGE_OK')
    print(json.dumps({'project_opens':len(projects),'stills':len(still_report),
                      'motion_frames':stream.get('nb_read_frames'),'resolution':[stream['width'],stream['height']],
                      'fps':stream['avg_frame_rate'],'duration':probe_data['format'].get('duration'),
                      'mp4_sha256':digest(clip),'artifact_report':str(args.output/'episode02-finalized-validation.json')},indent=2))

if __name__=='__main__': main()
