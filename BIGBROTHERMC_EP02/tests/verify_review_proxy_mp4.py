"""Verify the full-duration review proxy MP4, not final-render readiness.

Checks the exported artifact itself: 540x960 H.264/yuv420p at 60 fps, exactly
12,600 decoded video frames, one AAC stereo/48 kHz audio stream, approximately
210 seconds for both streams, aligned stream starts, and a fatal-error full decode.
Subtitles are rendered into the image frames by Blender's VSE; their wording and
human-perceived timing still need a beginning-to-end review.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from fractions import Fraction
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

EXPECTED = {
    "frames": 12_600,
    "fps": Fraction(60, 1),
    "width": 540,
    "height": 960,
    "video_codec": "h264",
    "pixel_format": "yuv420p",
    "audio_codec": "aac",
    "audio_sample_rate": 48_000,
    "audio_channels": 2,
    "program_seconds": 210.0,
}
DURATION_TOLERANCE_SECONDS = 0.20


def fail(message: str) -> None:
    raise SystemExit(message)


def run_json(command: list[str]) -> dict:
    result = subprocess.run(command, text=True, capture_output=True, check=False)
    if result.returncode:
        fail(f"Command failed ({result.returncode}): {' '.join(command)}\n"
             f"{result.stderr[-4000:]}")
    try:
        return json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        fail(f"Could not parse ffprobe JSON: {exc}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True,
                        help="review proxy MP4 to validate")
    parser.add_argument("--report", type=Path,
                        help="optional JSON report path; defaults beside the MP4")
    args = parser.parse_args()
    media = args.input.expanduser().resolve()
    if not media.is_file() or media.stat().st_size == 0:
        fail(f"Missing or empty review proxy: {media}")
    ffprobe = shutil.which("ffprobe")
    ffmpeg = shutil.which("ffmpeg")
    if not ffprobe or not ffmpeg:
        fail("Both ffprobe and ffmpeg must be installed for full proxy verification.")

    probe = run_json([ffprobe, "-v", "error", "-count_frames", "-show_streams",
                      "-show_format", "-of", "json", str(media)])
    streams = probe.get("streams", [])
    video = [stream for stream in streams if stream.get("codec_type") == "video"]
    audio = [stream for stream in streams if stream.get("codec_type") == "audio"]
    if len(video) != 1 or len(audio) != 1:
        fail(f"Expected exactly one video and one audio stream; found {len(video)}/{len(audio)}.")
    v, a = video[0], audio[0]
    issues: list[str] = []

    if v.get("codec_name") != EXPECTED["video_codec"]:
        issues.append(f"video codec is {v.get('codec_name')!r}, expected h264")
    if (v.get("width"), v.get("height")) != (EXPECTED["width"], EXPECTED["height"]):
        issues.append(f"picture is {v.get('width')}x{v.get('height')}, expected 540x960")
    if v.get("pix_fmt") != EXPECTED["pixel_format"]:
        issues.append(f"pixel format is {v.get('pix_fmt')!r}, expected yuv420p")
    try:
        fps = Fraction(v.get("avg_frame_rate") or v.get("r_frame_rate") or "0/1")
    except (TypeError, ValueError, ZeroDivisionError):
        fps = None
    if fps != EXPECTED["fps"]:
        issues.append(f"average video rate is {v.get('avg_frame_rate')!r}, expected 60/1")
    try:
        decoded_frames = int(v.get("nb_read_frames", "-1"))
    except (TypeError, ValueError):
        decoded_frames = -1
    if decoded_frames != EXPECTED["frames"]:
        issues.append(f"decoded video frame count is {decoded_frames}, expected 12600")

    if a.get("codec_name") != EXPECTED["audio_codec"]:
        issues.append(f"audio codec is {a.get('codec_name')!r}, expected aac")
    try:
        sample_rate = int(a.get("sample_rate", "-1"))
        channels = int(a.get("channels", -1))
    except (TypeError, ValueError):
        sample_rate, channels = -1, -1
    if sample_rate != EXPECTED["audio_sample_rate"]:
        issues.append(f"audio sample rate is {sample_rate}, expected 48000")
    if channels != EXPECTED["audio_channels"]:
        issues.append(f"audio channel count is {channels}, expected stereo/2")

    fmt = probe.get("format", {})
    if "mp4" not in fmt.get("format_name", "").split(","):
        issues.append(f"container is {fmt.get('format_name')!r}, expected MP4")
    try:
        video_duration = float(v.get("duration", "nan"))
        audio_duration = float(a.get("duration", "nan"))
        video_start = float(v.get("start_time", 0.0))
        audio_start = float(a.get("start_time", 0.0))
    except (TypeError, ValueError):
        video_duration = audio_duration = float("nan")
        video_start = audio_start = float("nan")
    for label, value in (("video", video_duration), ("audio", audio_duration)):
        if abs(value - EXPECTED["program_seconds"]) > DURATION_TOLERANCE_SECONDS:
            issues.append(f"{label} duration is {value!r}s, expected about 210.0s")
    av_start_offset = audio_start - video_start
    if abs(av_start_offset) > 0.10:
        issues.append(f"audio/video stream start offset is {av_start_offset!r}s, expected <=0.10s")

    # Decode video and audio from start to end with all decode errors fatal.
    decode = subprocess.run(
        [ffmpeg, "-hide_banner", "-v", "error", "-xerror", "-i", str(media),
         "-map", "0:v:0", "-map", "0:a:0", "-f", "null", "-"],
        text=True, capture_output=True, check=False,
    )
    if decode.returncode:
        issues.append(f"full audio/video decode failed ({decode.returncode}): "
                      f"{decode.stderr[-4000:]}")
    if issues:
        fail("Review proxy validation FAILED:\n- " + "\n- ".join(issues))

    digest = hashlib.sha256()
    with media.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    report_path = (args.report.expanduser().resolve() if args.report else
                   media.with_name(media.name + ".validation.json"))
    report = {
        "result": "PASS: proxy container/profile/full-decode checks; not final approval",
        "kind": "review-only; not the final episode",
        "validated_utc": datetime.now(timezone.utc).isoformat(),
        "path": str(media),
        "bytes": media.stat().st_size,
        "sha256": digest.hexdigest(),
        "resolution": [EXPECTED["width"], EXPECTED["height"]],
        "fps": str(fps),
        "decoded_video_frames": decoded_frames,
        "program_seconds": EXPECTED["program_seconds"],
        "video_duration_seconds": video_duration,
        "audio_duration_seconds": audio_duration,
        "audio_video_start_offset_seconds": round(av_start_offset, 6),
        "video_stream": v,
        "audio_stream": a,
        "container": fmt,
        "full_video_and_audio_decode": "PASS",
        "subtitles": "burned into rendered VSE frames; human wording/timing review still required",
        "human_picture_audio_subtitle_quality_review": "REQUIRED / NOT PERFORMED BY THIS SCRIPT",
        "readiness_flags_changed": False,
        "final_render_started": False,
    }
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    summary = {key: report[key] for key in (
        "result", "kind", "path", "bytes", "sha256", "resolution", "fps",
        "decoded_video_frames", "program_seconds", "video_duration_seconds",
        "audio_duration_seconds", "audio_video_start_offset_seconds",
        "full_video_and_audio_decode", "human_picture_audio_subtitle_quality_review",
    )}
    summary["report_path"] = str(report_path)
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
