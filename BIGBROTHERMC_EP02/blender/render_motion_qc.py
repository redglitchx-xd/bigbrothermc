"""Render short contiguous motion checks from the separate scene blends.

These silent, low-resolution clips are for movement/framing review only. This
script deliberately never opens, rebuilds, or saves the WIP master or final film.
"""
from pathlib import Path
import json
import shutil
import subprocess

import bpy
from PIL import Image, ImageDraw
import imageio_ffmpeg

root = Path(__file__).resolve().parents[1]
preview_root = root / 'previews'
out = preview_root / 'motion-qc'
out.mkdir(parents=True, exist_ok=True)
scene_sources = {
    '01': preview_root / 'scene-01' / 'scene-01.blend',
    '02': preview_root / 'scene-02' / 'scene-02.blend',
    '03-05': preview_root / 'scene-03-05' / 'scene-03-05.blend',
    '06-08': preview_root / 'scene-06-08' / 'scene-06-08.blend',
}
# Preserve clip-10 as the scene-08 door-push/reaction check, now long enough to
# include the reply nod. Add targeted clips around the reflection, storm, and
# construction camera fixes requested for visual motion review.
clip_specs = [
    ('01', 180, 24, 'scene-01 forest walk'),
    ('01', 480, 24, 'scene-01 forest walk follow-through'),
    ('02', 2220, 24, 'scene-02 camp approach'),
    ('02', 2700, 24, 'scene-02 lake reveal'),
    ('03-05', 3390, 24, 'scene-03 ice reflection glide'),
    ('03-05', 4940, 24, 'scene-04 storm shield gesture'),
    ('03-05', 6900, 24, 'scene-05 construction carry'),
    ('06-08', 9800, 24, 'scene-06 shelter interior'),
    ('06-08', 11220, 24, 'scene-07 sleeping exchange'),
    ('06-08', 12290, 121, 'scene-08 door push, reaction, reply nod, and return cut'),
    ('03-05', 5190, 24, 'scene-04 storm camera at frame 5200'),
    ('03-05', 5598, 24, 'scene-04 storm camera at frame 5609'),
    ('03-05', 5928, 24, 'scene-04 storm-to-construction camera handoff'),
    ('03-05', 7390, 24, 'scene-05 upper-wall framing at frame 7400'),
    ('03-05', 7436, 24, 'scene-05 upper-wall framing at frame 7448'),
    ('03-05', 7970, 24, 'scene-05 roof framing at frame 7980'),
    ('03-05', 8390, 24, 'scene-05 roof framing at frame 8400'),
]
for key, _, _, label in clip_specs:
    source = scene_sources[key]
    if not source.is_file():
        raise SystemExit(f'Missing source scene for {label}: {source}')

ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
thumbs = []
manifest = []
for clip_index, (scene_key, start, frame_count, label) in enumerate(clip_specs, 1):
    source = scene_sources[scene_key]
    bpy.ops.wm.open_mainfile(filepath=str(source))
    scene = bpy.context.scene
    scene.render.resolution_x = 120
    scene.render.resolution_y = 216
    scene.render.resolution_percentage = 100
    scene.render.image_settings.file_format = 'PNG'
    scene.render.use_sequencer = False
    scene.render.engine = 'CYCLES'
    scene.cycles.samples = 4
    scene.cycles.use_denoising = True

    frames_dir = out / f'clip-{clip_index:02d}-frames'
    frames_dir.mkdir(exist_ok=True)
    for offset in range(frame_count):
        scene.frame_set(start + offset)
        bpy.context.view_layer.update()
        scene.render.filepath = str(frames_dir / f'{offset:04d}.png')
        bpy.ops.render.render(write_still=True)

    mp4_name = f'clip-{clip_index:02d}.mp4'
    mp4_path = out / mp4_name
    subprocess.run([
        ffmpeg, '-y', '-hide_banner', '-loglevel', 'error',
        '-framerate', '60', '-i', str(frames_dir / '%04d.png'),
        '-frames:v', str(frame_count), '-c:v', 'libx264', '-pix_fmt', 'yuv420p',
        '-movflags', '+faststart', str(mp4_path),
    ], check=True)

    sample_offsets = sorted({0, frame_count // 2, frame_count - 1})
    row = []
    for offset in sample_offsets:
        with Image.open(frames_dir / f'{offset:04d}.png') as image:
            row.append(image.convert('RGB').copy())
    thumbs.append((clip_index, start, frame_count, label, row))

    # Retain every frame in the visual review filmstrip; the MP4 is the
    # contiguous-playback reference, while the filmstrip exposes individual cuts.
    filmstrip_rows = (frame_count + 5) // 6
    filmstrip = Image.new('RGB', (720, filmstrip_rows * 236), (24, 26, 32))
    draw = ImageDraw.Draw(filmstrip)
    for offset in range(frame_count):
        with Image.open(frames_dir / f'{offset:04d}.png') as image:
            image = image.convert('RGB')
            column = offset % 6
            row_index = offset // 6
            x = column * 120
            y = row_index * 236
            filmstrip.paste(image, (x, y + 20))
            draw.text((x + 3, y + 3), f'{start + offset}', fill=(255, 226, 120))
    filmstrip.save(out / f'clip-{clip_index:02d}-all-frames.png')
    shutil.rmtree(frames_dir)
    manifest.append({
        'clip': clip_index,
        'file': mp4_name,
        'scene': scene_key,
        'source_blend': str(source.relative_to(root)),
        'start_frame': start,
        'end_frame': start + frame_count - 1,
        'frame_count': frame_count,
        'fps': 60,
        'label': label,
    })
    print(f'QC {clip_index}/{len(clip_specs)} {label}: frames {start}–{start + frame_count - 1}', flush=True)

contact = Image.new('RGB', (360, 236 * len(thumbs)), (30, 30, 30))
draw = ImageDraw.Draw(contact)
for clip_index, start, frame_count, label, row in thumbs:
    y = (clip_index - 1) * 236
    draw.text((4, y + 2), f'{clip_index:02d}: {start}–{start + frame_count - 1}  {label}', fill='white')
    for column, image in enumerate(row):
        contact.paste(image, (120 * column, y + 20))
contact.save(out / 'contact.png')
(out / 'motion-qc-manifest.json').write_text(json.dumps({
    'resolution': [120, 216],
    'fps': 60,
    'clips': manifest,
    'note': 'Silent contiguous review previews from separate scene blends; not final quality or artistic approval.',
}, indent=2))
print(f'Rendered {len(clip_specs)} silent contiguous scene-review MP4s and all-frame filmstrips; master untouched.')
