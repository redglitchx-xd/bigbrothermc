"""Validate the exported Episode 02 MP4 itself; no quality approval is implied.

Requires ffprobe/ffmpeg. This scans and decodes every encoded video/audio frame,
checks the locked release profile, hashes the exact MP4, and writes a JSON report.
Human picture, dialogue, subtitle, and mix review are still mandatory.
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
    "frames": 12600,
    "fps": Fraction(60, 1),
    "width": 1080,
    "height": 1920,
    "video_codec": "h264",
    "pixel_format": "yuv420p",
    "audio_codec": "aac",
    "audio_sample_rate": 48000,
    "audio_channels": 2,
    "program_seconds": 210.0,
}
DURATION_TOLERANCE_SECONDS = 0.20  # allows AAC priming/padding, not a shortened program


def fail(message: str) -> None:
    raise SystemExit(message)


def run_json(command: list[str]) -> dict:
    result = subprocess.run(command, text=True, capture_output=True, check=False)
    if result.returncode:
        fail(f"Command failed ({result.returncode}): {' '.join(command)}\n{result.stderr[-4000:]}")
    try:
        return json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        fail(f"Could not parse ffprobe JSON: {exc}")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=os.environ.get("EP02_FINAL_MP4"),
                        help="final MP4 path (or set EP02_FINAL_MP4)")
    parser.add_argument("--report", type=Path,
                        help="optional JSON report path; defaults to <MP4>.validation.json")
    args = parser.parse_args()
    if args.input is None:
        fail("Provide --input or EP02_FINAL_MP4.")
    media = args.input.expanduser().resolve()
    if not media.is_file() or media.stat().st_size == 0:
        fail(f"Missing or empty MP4: {media}")
    ffprobe = shutil.which("ffprobe")
    ffmpeg = shutil.which("ffmpeg")
    if not ffprobe or not ffmpeg:
        fail("Both ffprobe and ffmpeg must be installed on the approved render/QA host.")

    probe = run_json([ffprobe, "-v", "error", "-count_frames", "-show_streams",
                      "-show_format", "-of", "json", str(media)])
    streams = probe.get("streams", [])
    video = [item for item in streams if item.get("codec_type") == "video"]
    audio = [item for item in streams if item.get("codec_type") == "audio"]
    if len(video) != 1 or len(audio) != 1:
        fail(f"Expected exactly one video and one audio stream; found {len(video)}/{len(audio)}.")
    v, a = video[0], audio[0]
    issues: list[str] = []

    if v.get("codec_name") != EXPECTED["video_codec"]:
        issues.append(f"video codec is {v.get('codec_name')!r}, expected h264")
    if (v.get("width"), v.get("height")) != (EXPECTED["width"], EXPECTED["height"]):
        issues.append(f"picture is {v.get('width')}x{v.get('height')}, expected 1080x1920")
    if v.get("pix_fmt") != EXPECTED["pixel_format"]:
        issues.append(f"pixel format is {v.get('pix_fmt')!r}, expected yuv420p")
    fps_raw = v.get("avg_frame_rate") or v.get("r_frame_rate")
    try:
        fps = Fraction(fps_raw)
    except (TypeError, ValueError, ZeroDivisionError):
        fps = None
    if fps != EXPECTED["fps"]:
        issues.append(f"average video rate is {fps_raw!r}, expected 60/1")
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
    format_names = fmt.get("format_name", "").split(",")
    if "mp4" not in format_names:
        issues.append(f"container format is {fmt.get('format_name')!r}, expected MP4")
    try:
        video_duration = float(v.get("duration", "nan"))
        audio_duration = float(a.get("duration", "nan"))
    except (TypeError, ValueError):
        video_duration = audio_duration = float("nan")
    for label, value in (("video", video_duration), ("audio", audio_duration)):
        if not (abs(value - EXPECTED["program_seconds"]) <= DURATION_TOLERANCE_SECONDS):
            issues.append(f"{label} duration is {value!r}s, expected about 210.0s")
    try:
        video_start = float(v.get("start_time", 0.0))
        audio_start = float(a.get("start_time", 0.0))
    except (TypeError, ValueError):
        video_start = audio_start = float("nan")
    av_start_offset = audio_start - video_start
    if not (abs(av_start_offset) <= 0.10):
        issues.append(f"audio/video stream start offset is {av_start_offset!r}s, expected within 0.10s")

    # Decode the actual exported streams from beginning to end; fail on decode errors.
    decode = subprocess.run(
        [ffmpeg, "-v", "error", "-xerror", "-i", str(media), "-map", "0:v:0",
         "-map", "0:a:0", "-f", "null", "-"],
        text=True, capture_output=True, check=False,
    )
    if decode.returncode:
        issues.append(f"full-stream ffmpeg decode failed ({decode.returncode}): {decode.stderr[-4000:]}")
    if issues:
        fail("Final MP4 validation FAILED:\n- " + "\n- ".join(issues))

    digest = hashlib.sha256()
    with media.open("rb") as src:
        for block in iter(lambda: src.read(1024 * 1024), b""):
            digest.update(block)
    report = {
        "result": "PASS: encoded file integrity/profile checks only; not human QA approval",
        "validated_utc": datetime.now(timezone.utc).isoformat(),
        "path": str(media),
        "bytes": media.stat().st_size,
        "sha256": digest.hexdigest(),
        "program_seconds": EXPECTED["program_seconds"],
        "decoded_video_frames": decoded_frames,
        "avg_frame_rate": str(fps),
        "audio_video_start_offset_seconds": round(av_start_offset, 6),
        "video_stream": v,
        "audio_stream": a,
        "container": fmt,
        "full_video_and_audio_decode": "PASS",
        "human_picture_audio_subtitle_sync_and_quality_review": "REQUIRED / NOT PERFORMED BY THIS SCRIPT",
    }
    report_path = (args.report.expanduser().resolve() if args.report else
                   media.with_name(media.name + ".validation.json"))
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(report, indent=2) + "\n")
    summary = {key: report[key] for key in (
        "result", "path", "bytes", "sha256", "program_seconds",
        "decoded_video_frames", "avg_frame_rate", "audio_video_start_offset_seconds",
        "full_video_and_audio_decode",
        "human_picture_audio_subtitle_sync_and_quality_review",
    )}
    summary["report_path"] = str(report_path)
    print(json.dumps(summary, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
