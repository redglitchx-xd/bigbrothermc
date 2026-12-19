"""Render representative full-resolution stills and short silent motion clips."""
from __future__ import annotations

import argparse
import json
import math
import statistics
import subprocess
import time
from pathlib import Path

import bpy

TEST_FRAMES = {
    "forest": 720,
    "lake-reflection": 3300,
    "storm": 5200,
    "shelter-build": 6600,
    "interior-conversation": 11100,
    "cliffhanger": 12450,
}
TEST_CLIPS = {
    "forest-walk": (660,719),
    "lake-reflection": (3270,3329),
    "storm": (5100,5159),
    "shelter-build": (6590,6649),
    "interior-conversation": (11080,11139),
    "cliffhanger": (12410,12469),
}
FPS = 60
WIDTH, HEIGHT = 1080, 1920
TOTAL_FRAMES = 12600
EXPECTED_PARALLEL_CHUNKS = 7


def probe_clip(ffprobe: str, path: Path):
    result = subprocess.run(
        [ffprobe,"-v","error","-count_frames","-show_streams","-show_format","-of","json",str(path)],
        check=True,capture_output=True,text=True,
    )
    data = json.loads(result.stdout)
    video = [stream for stream in data.get("streams",[]) if stream.get("codec_type")=="video"]
    audio = [stream for stream in data.get("streams",[]) if stream.get("codec_type")=="audio"]
    return data,video,audio


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--blend", type=Path, required=True)
    parser.add_argument("--output-dir", type=Path, required=True)
    parser.add_argument("--report", type=Path, required=True)
    parser.add_argument("--samples", type=int, default=8)
    parser.add_argument("--ffprobe", default="ffprobe")
    parser.add_argument("--enforce-gate", action="store_true")
    args = parser.parse_args()
    if not args.blend.is_file():
        raise SystemExit(f"Blend file not found: {args.blend}")
    args.output_dir.mkdir(parents=True, exist_ok=True)
    args.report.parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(args.blend.resolve()))
    scene = bpy.context.scene
    scene.render.engine = "CYCLES"
    scene.cycles.device = "CPU"
    scene.cycles.samples = args.samples
    scene.cycles.use_denoising = True
    scene.render.threads_mode = "FIXED"
    scene.render.threads = 4
    scene.render.resolution_x = WIDTH
    scene.render.resolution_y = HEIGHT
    scene.render.resolution_percentage = 100
    scene.render.fps = FPS
    scene.render.fps_base = 1.0
    scene.render.image_settings.file_format = "PNG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.film_transparent = False
    scene.render.use_sequencer = False
    scene.render.use_file_extension = True

    records = []
    for name, frame in TEST_FRAMES.items():
        path = args.output_dir / f"{name}.png"
        scene.render.filepath = str(path.with_suffix(""))
        scene.frame_set(frame)
        start = time.monotonic()
        bpy.ops.render.render(write_still=True)
        elapsed = time.monotonic() - start
        if not path.is_file() or path.stat().st_size < 25_000:
            raise SystemExit(f"Representative render missing or too small: {path}")
        record = {
            "name": name,
            "frame": frame,
            "render_seconds": round(elapsed, 3),
            "size_bytes": path.stat().st_size,
            "path": str(path),
        }
        records.append(record)
        print(f"TEST_RENDER {name} frame={frame} seconds={elapsed:.3f} path={path}", flush=True)

    # Short, silent motion samples at half resolution complement the full-size
    # stills: they expose camera/character movement and temporal failures
    # without being represented as final-quality episode footage.
    clip_dir = args.output_dir / "clips"
    clip_dir.mkdir(parents=True,exist_ok=True)
    preview_samples = max(2,min(args.samples,4))
    scene.cycles.samples = preview_samples
    scene.render.resolution_percentage = 50
    scene.render.image_settings.file_format = "FFMPEG"
    scene.render.image_settings.color_mode = "RGB"
    scene.render.ffmpeg.format = "MPEG4"
    scene.render.ffmpeg.codec = "H264"
    scene.render.ffmpeg.constant_rate_factor = "HIGH"
    scene.render.ffmpeg.ffmpeg_preset = "GOOD"
    scene.render.ffmpeg.gopsize = FPS
    try:
        scene.render.ffmpeg.audio_codec = "NONE"
    except Exception:
        pass
    scene.render.use_file_extension = True
    clip_records = []
    for name,(start_frame,end_frame) in TEST_CLIPS.items():
        path = clip_dir / f"{name}.mp4"
        scene.frame_start = start_frame
        scene.frame_end = end_frame
        scene.render.filepath = str(path.with_suffix(""))
        started = time.monotonic()
        bpy.ops.render.render(animation=True)
        elapsed = time.monotonic()-started
        if not path.is_file() or path.stat().st_size < 10_000:
            raise SystemExit(f"Representative motion clip missing or too small: {path}")
        _,videos,audios = probe_clip(args.ffprobe,path)
        if len(videos)!=1 or audios:
            raise SystemExit(f"Test clip must contain exactly one silent video stream: {path}")
        video = videos[0]
        frames = int(video.get("nb_read_frames",-1))
        if (video.get("width"),video.get("height")) != (540,960):
            raise SystemExit(f"Test clip has unexpected dimensions: {path} ({video.get('width')}x{video.get('height')})")
        if video.get("avg_frame_rate") != "60/1" or frames != 60:
            raise SystemExit(f"Test clip must be 60 frames at native 60 fps: {path} ({frames} frames, {video.get('avg_frame_rate')})")
        record = {
            "name": name,
            "start_frame": start_frame,
            "end_frame": end_frame,
            "frames": frames,
            "resolution": [video.get("width"),video.get("height")],
            "frame_rate": video.get("avg_frame_rate"),
            "audio_streams": len(audios),
            "render_seconds": round(elapsed,3),
            "size_bytes": path.stat().st_size,
            "path": str(path),
        }
        clip_records.append(record)
        print(f"TEST_CLIP {name} frames={start_frame}-{end_frame} seconds={elapsed:.3f} path={path}",flush=True)

    times = [record["render_seconds"] for record in records]
    mean_s = statistics.mean(times)
    sorted_times = sorted(times)
    p95_s = sorted_times[min(len(sorted_times)-1, math.ceil(.95*len(sorted_times))-1)]
    projected_cpu_hours = mean_s * TOTAL_FRAMES / 3600
    projected_wall_hours = p95_s * TOTAL_FRAMES / EXPECTED_PARALLEL_CHUNKS / 3600
    report = {
        "status": "PASS_REPRESENTATIVE_RENDER_BENCHMARK",
        "blender_version": bpy.app.version_string,
        "engine": "CYCLES_CPU",
        "samples": args.samples,
        "resolution": [WIDTH,HEIGHT],
        "fps": FPS,
        "frames": records,
        "motion_test_clips": clip_records,
        "motion_test_clip_settings": {"resolution": [540,960], "fps": FPS, "duration_seconds_each": 1, "samples": preview_samples, "audio_streams": 0},
        "mean_seconds_per_test_frame": round(mean_s,3),
        "p95_seconds_per_test_frame": round(p95_s,3),
        "estimated_total_cpu_hours": round(projected_cpu_hours,2),
        "estimated_wall_hours_at_seven_parallel_30s_chunks": round(projected_wall_hours,2),
        "estimation_basis": "Actual render times for six full-resolution frames from this scene. Wall estimate assumes seven simultaneous GitHub-hosted CPU jobs; runner contention, frame complexity variance, package transfer and encoding can increase it.",
        "full_render_gate_hours": 4.5,
        "full_render_gate_status": (
            "NOT_ENFORCED_SMOKE" if not args.enforce_gate else
            "PASS" if projected_wall_hours <= 4.5 else "BLOCKED_BUDGET"
        ),
        "visual_review": "NOT_PERFORMED_BY_AUTOMATED_BENCHMARK; inspect the full-resolution PNGs, contact sheet and six motion clips.",
        "dialogue_status": "DRAFT_UNAPPROVED",
        "audio_status": "SIX_TEST_CLIPS_VERIFIED_SILENT; final MP4 is separately verified to contain no audio stream.",
    }
    args.report.write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(report,indent=2),flush=True)
    if args.enforce_gate and projected_wall_hours > report["full_render_gate_hours"]:
        raise SystemExit(
            f"Measured projection is {projected_wall_hours:.2f}h, exceeding the "
            f"{report['full_render_gate_hours']:.2f}h render gate. Keep the test frames and benchmark; do not start a full render on this runner."
        )


if __name__ == "__main__":
    main()
