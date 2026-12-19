"""Validate a complete silent 540x960 review MP4 of the Episode 02 Blender scene."""
from __future__ import annotations

import argparse
import json
import subprocess
from pathlib import Path


def probe(ffprobe: str, path: Path):
    result = subprocess.run(
        [ffprobe, "-v", "error", "-count_frames", "-show_streams", "-show_format", "-of", "json", str(path)],
        check=True,
        capture_output=True,
        text=True,
    )
    return json.loads(result.stdout)


def verify(path: Path, ffprobe: str, width: int, height: int, fps: int, frames: int):
    if not path.is_file() or path.stat().st_size < 100_000:
        raise SystemExit(f"Review MP4 is missing or implausibly small: {path}")
    data = probe(ffprobe, path)
    videos = [stream for stream in data.get("streams", []) if stream.get("codec_type") == "video"]
    audios = [stream for stream in data.get("streams", []) if stream.get("codec_type") == "audio"]
    errors = []
    if len(videos) != 1:
        errors.append(f"expected exactly one video stream, found {len(videos)}")
    if audios:
        errors.append(f"expected silent output, found {len(audios)} audio streams")
    if videos:
        video = videos[0]
        if video.get("codec_name") != "h264":
            errors.append(f"codec is {video.get('codec_name')}, expected h264")
        if (video.get("width"), video.get("height")) != (width, height):
            errors.append(f"dimensions are {video.get('width')}x{video.get('height')}, expected {width}x{height}")
        if video.get("pix_fmt") != "yuv420p":
            errors.append(f"pixel format is {video.get('pix_fmt')}, expected yuv420p")
        if video.get("r_frame_rate") != f"{fps}/1" or video.get("avg_frame_rate") != f"{fps}/1":
            errors.append(f"frame rate is {video.get('avg_frame_rate')}, expected {fps}/1")
        try:
            decoded_frames = int(video.get("nb_read_frames", -1))
        except (TypeError, ValueError):
            decoded_frames = -1
        if decoded_frames != frames:
            errors.append(f"decoded frame count is {decoded_frames}, expected {frames}")
        duration = float(video.get("duration", data.get("format", {}).get("duration", 0)) or 0)
        expected_duration = frames / fps
        if abs(duration - expected_duration) > 0.05:
            errors.append(f"duration is {duration:.3f}s, expected {expected_duration:.3f}s")
    if errors:
        raise SystemExit("Preview verification failed:\n- " + "\n- ".join(errors))
    return {
        "status": "PASS_REVIEW_PREVIEW_TECHNICAL_CHECKS",
        "file": path.name,
        "video_codec": videos[0].get("codec_name"),
        "pixel_format": videos[0].get("pix_fmt"),
        "resolution": [videos[0].get("width"), videos[0].get("height")],
        "frame_rate": videos[0].get("avg_frame_rate"),
        "decoded_frames": int(videos[0].get("nb_read_frames", -1)),
        "duration_seconds": float(videos[0].get("duration", data.get("format", {}).get("duration", 0)) or 0),
        "audio_streams": len(audios),
        "file_size_bytes": path.stat().st_size,
        "purpose": "Full-length lower-resolution review proxy, not the final 1080x1920 master.",
        "visual_review": "AWAITING_USER_REVIEW",
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mp4", type=Path, required=True)
    parser.add_argument("--ffprobe", default="ffprobe")
    parser.add_argument("--width", type=int, default=540)
    parser.add_argument("--height", type=int, default=960)
    parser.add_argument("--fps", type=int, default=60)
    parser.add_argument("--frames", type=int, default=12600)
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    report = verify(args.mp4.resolve(), args.ffprobe, args.width, args.height, args.fps, args.frames)
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
