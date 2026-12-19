"""Render one recoverable, silent H.264 frame-range chunk from the master blend."""
from __future__ import annotations

import argparse
from pathlib import Path
import time
import bpy


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--blend", type=Path, required=True)
    parser.add_argument("--start", type=int, required=True)
    parser.add_argument("--end", type=int, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--samples", type=int, default=8)
    parser.add_argument("--still", action="store_true")
    args = parser.parse_args()
    if not args.blend.is_file():
        raise SystemExit(f"Blend file not found: {args.blend}")
    if args.start < 1 or args.end < args.start or args.end > 12600:
        raise SystemExit("Invalid frame range; expected 1 <= start <= end <= 12600")
    args.output.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(args.blend.resolve()))
    scene = bpy.context.scene
    scene.render.resolution_x = 1080
    scene.render.resolution_y = 1920
    scene.render.resolution_percentage = 100
    scene.render.fps = 60
    scene.render.fps_base = 1.0
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = args.samples
    scene.cycles.use_denoising = True
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 4
    scene.render.use_sequencer = False
    scene.render.film_transparent = False
    scene.frame_start = args.start
    scene.frame_end = args.end
    if args.still:
        scene.render.image_settings.file_format = "PNG"
        scene.render.filepath = str(args.output.resolve())
        scene.frame_set(args.start)
        started = time.monotonic()
        bpy.ops.render.render(write_still=True)
        elapsed = time.monotonic()-started
        print(f"Rendered frame {args.start}: {args.output} (render_seconds={elapsed:.3f})", flush=True)
        return
    scene.render.image_settings.file_format = "FFMPEG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.ffmpeg.constant_rate_factor = "HIGH"
    scene.render.ffmpeg.ffmpeg_preset = "GOOD"
    scene.render.ffmpeg.gopsize = 60
    try:
        scene.render.ffmpeg.audio_codec = "NONE"
    except Exception:
        pass
    scene.render.use_file_extension = True
    scene.render.filepath = str(args.output.with_suffix(""))
    print(
        f"Rendering frames {args.start}-{args.end} ({args.end-args.start+1} frames), "
        f"1080x1920@60, Cycles CPU {args.samples} samples, no audio",
        flush=True,
    )
    started = time.monotonic()
    bpy.ops.render.render(animation=True)
    elapsed = time.monotonic()-started
    expected = args.output.with_suffix(".mp4")
    if not expected.is_file() or expected.stat().st_size < 100_000:
        raise SystemExit(f"Render did not produce a plausible MP4: {expected}")
    print(f"Chunk complete: {expected} ({expected.stat().st_size} bytes, render_seconds={elapsed:.3f})", flush=True)


if __name__ == "__main__":
    main()
