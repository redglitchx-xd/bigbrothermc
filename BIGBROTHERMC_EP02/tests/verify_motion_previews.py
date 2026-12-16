"""Decode every frame of the scene-specific low-resolution review clips.

Pixel movement is measured, not interpreted as artistic approval. Clips are
rendered directly from the separate scene blends, so this check does not need or
modify the WIP master.
"""
from pathlib import Path
import json
import subprocess
import sys

import imageio_ffmpeg
import numpy as np

root = Path(__file__).resolve().parents[1]
folder = root / 'previews' / 'motion-qc'
manifest_path = folder / 'motion-qc-manifest.json'
if not manifest_path.is_file():
    raise SystemExit(f'Missing review clip manifest {manifest_path}')
manifest = json.loads(manifest_path.read_text())
clips = manifest.get('clips', [])
expected_review_starts = {3390, 5190, 5598, 5928, 7390, 7436, 7970, 8390}
starts = {clip['start_frame'] for clip in clips}
if not expected_review_starts.issubset(starts):
    raise SystemExit(f'Missing targeted reflection/storm/construction clips: {expected_review_starts - starts}')
clip10 = next((clip for clip in clips if clip['clip'] == 10), None)
if not clip10 or (clip10['scene'], clip10['start_frame'], clip10['frame_count'], clip10['end_frame']) != ('06-08', 12290, 121, 12410):
    raise SystemExit(f'Clip 10 must cover the scene-08 door push, full reply nod, and return cut: {clip10}')

ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
reports = []
for clip in clips:
    path = folder / clip['file']
    if not path.is_file():
        raise SystemExit(f"Missing review clip {path}")
    process = subprocess.run([
        ffmpeg, '-hide_banner', '-loglevel', 'error', '-i', str(path),
        '-f', 'rawvideo', '-pix_fmt', 'gray', '-',
    ], capture_output=True, check=True)
    raw = np.frombuffer(process.stdout, dtype=np.uint8)
    width, height = manifest['resolution']
    pixels = width * height
    if raw.size % pixels:
        raise SystemExit(f"Clip {clip['clip']} has a truncated decoded frame")
    frames = raw.reshape((-1, height, width))
    expected_frames = clip['frame_count']
    if len(frames) != expected_frames:
        raise SystemExit(f"Clip {clip['clip']} decoded {len(frames)} frames, expected {expected_frames}")
    delta = np.abs(frames[1:].astype(np.int16) - frames[:-1].astype(np.int16))
    mean = np.mean(delta, axis=(1, 2))
    changed = np.mean(delta > 3, axis=(1, 2))
    active = int(np.count_nonzero(changed > .001))
    report = {
        'clip': clip['clip'],
        'scene': clip['scene'],
        'start_frame': clip['start_frame'],
        'end_frame': clip['end_frame'],
        'label': clip['label'],
        'frames': len(frames),
        'transitions_with_visible_pixel_change': active,
        'mean_luma_change': round(float(np.mean(mean)), 3),
        'median_changed_pixel_fraction': round(float(np.median(changed)), 5),
        'max_changed_pixel_fraction': round(float(np.max(changed)), 5),
    }
    if active < 3 or report['mean_luma_change'] < .02:
        raise SystemExit(f"Clip {clip['clip']} is effectively frozen: {report}")
    reports.append(report)
    print(report, flush=True)

(folder / 'motion-metrics.json').write_text(json.dumps({
    'resolution': manifest['resolution'],
    'fps': manifest['fps'],
    'clip_reports': reports,
    'note': 'Automated full-frame motion check; not human review or picture approval.',
}, indent=2))
print(f'PASS: all {len(clips)} contiguous scene-review clips decode and contain frame-to-frame motion.')
print('NOT CHECKED: semantic plausibility, smoothness, story, sound, subtitles, or final render quality.')
