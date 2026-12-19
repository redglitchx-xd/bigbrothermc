"""Validate a silent Episode 02 MP4 and build a reproducibility ZIP."""
from __future__ import annotations

import argparse
import json
import subprocess
import zipfile
from pathlib import Path

PROJECT = Path(__file__).resolve().parent
ROOT = PROJECT.parent


def ffprobe_json(ffprobe: str, path: Path):
    result = subprocess.run(
        [ffprobe, "-v", "error", "-count_frames", "-show_streams", "-show_format", "-of", "json", str(path)],
        check=True, capture_output=True, text=True,
    )
    return json.loads(result.stdout)


def verify_mp4(mp4: Path, ffprobe: str):
    if not mp4.is_file() or mp4.stat().st_size < 1_000_000:
        raise SystemExit(f"MP4 missing or implausibly small: {mp4}")
    probe = ffprobe_json(ffprobe, mp4)
    streams = probe.get("streams", [])
    videos = [stream for stream in streams if stream.get("codec_type") == "video"]
    audios = [stream for stream in streams if stream.get("codec_type") == "audio"]
    errors = []
    if len(videos) != 1:
        errors.append(f"expected one video stream, found {len(videos)}")
    if audios:
        errors.append(f"expected a silent picture master with no audio streams, found {len(audios)}")
    if videos:
        video = videos[0]
        if video.get("codec_name") != "h264": errors.append(f"codec is {video.get('codec_name')}, not h264")
        if video.get("width") != 1080 or video.get("height") != 1920:
            errors.append(f"dimensions are {video.get('width')}x{video.get('height')}, not 1080x1920")
        if video.get("pix_fmt") != "yuv420p": errors.append(f"pixel format is {video.get('pix_fmt')}, not yuv420p")
        if video.get("r_frame_rate") != "60/1": errors.append(f"r_frame_rate is {video.get('r_frame_rate')}, not 60/1")
        if video.get("avg_frame_rate") != "60/1": errors.append(f"avg_frame_rate is {video.get('avg_frame_rate')}, not 60/1")
        try:
            frames = int(video.get("nb_read_frames", -1))
        except (TypeError, ValueError):
            frames = -1
        if frames != 12600: errors.append(f"decoded frame count is {frames}, not 12600")
        duration = float(video.get("duration", probe.get("format", {}).get("duration", 0)) or 0)
        if abs(duration - 210.0) > 0.05: errors.append(f"video duration is {duration:.3f}s, not 210s")
    if errors:
        raise SystemExit("MP4 technical verification failed:\n- " + "\n- ".join(errors))
    return {
        "video_codec": videos[0].get("codec_name"),
        "pixel_format": videos[0].get("pix_fmt"),
        "resolution": [videos[0].get("width"), videos[0].get("height")],
        "frame_rate": videos[0].get("avg_frame_rate"),
        "decoded_frames": int(videos[0].get("nb_read_frames", -1)),
        "duration_seconds": float(videos[0].get("duration", probe.get("format", {}).get("duration", 0)) or 0),
        "audio_streams": len(audios),
        "size_bytes": mp4.stat().st_size,
    }


def check_black_frames(mp4: Path, ffmpeg: str):
    command = [
        ffmpeg, "-hide_banner", "-nostats", "-i", str(mp4),
        "-vf", "blackdetect=d=0.016:pix_th=0.02:pic_th=0.98",
        "-an", "-f", "null", "-",
    ]
    result = subprocess.run(command, check=False, capture_output=True, text=True)
    log = result.stderr
    if result.returncode != 0:
        raise SystemExit("FFmpeg could not decode the completed MP4 for the black-frame scan:\n" + log[-4000:])
    detections = [line.strip() for line in log.splitlines() if "black_start:" in line]
    return {"status": "PASS" if not detections else "FAIL", "detected_intervals": detections}


def package_members(mp4: Path, blend: Path, test_renders: Path | None, test_report: Path | None,
                    benchmark_report: Path | None, preflight_report: Path | None):
    members = [
        (mp4, "episode-02-silent-captioned.mp4"),
        (blend, "episode-02-silent.blend"),
        (PROJECT / "README.md", "episode2_blender/README.md"),
        (PROJECT / "build_episode.py", "episode2_blender/build_episode.py"),
        (PROJECT / "render_chunk.py", "episode2_blender/render_chunk.py"),
        (PROJECT / "benchmark_render.py", "episode2_blender/benchmark_render.py"),
        (PROJECT / "verify_episode.py", "episode2_blender/verify_episode.py"),
        (PROJECT / "verify_preview.py", "episode2_blender/verify_preview.py"),
        (PROJECT / "preflight.py", "episode2_blender/preflight.py"),
        (PROJECT / "audit_render_tests.py", "episode2_blender/audit_render_tests.py"),
        (PROJECT / "requirements.txt", "episode2_blender/requirements.txt"),
        (PROJECT / "storyboard.json", "episode2_blender/storyboard.json"),
        (PROJECT / "captions.srt", "episode2_blender/captions.srt"),
        (PROJECT / "dialogue-cues.csv", "episode2_blender/dialogue-cues.csv"),
        (PROJECT / "CAPTIONS_DRAFT.md", "episode2_blender/CAPTIONS_DRAFT.md"),
        (PROJECT / "asset-manifest.json", "episode2_blender/asset-manifest.json"),
    ]
    manifest = json.loads((PROJECT / "asset-manifest.json").read_text(encoding="utf-8"))
    for item in manifest.get("assets", []):
        source = ROOT / item["path"]
        members.append((source, item["path"]))
    if test_report:
        members.append((test_report, "test-renders/render-test-report.json"))
    if benchmark_report:
        members.append((benchmark_report, "test-renders/render-benchmark.json"))
    if preflight_report:
        members.append((preflight_report, "preflight-report.json"))
    if test_renders:
        for path in sorted(test_renders.glob("*.png")):
            members.append((path, f"test-renders/{path.name}"))
        for path in sorted((test_renders/"clips").glob("*.mp4")):
            members.append((path, f"test-renders/clips/{path.name}"))
    return members


def create_and_check_zip(package: Path, members):
    missing = [str(source) for source, _ in members if not source.is_file()]
    if missing:
        raise SystemExit("Package member(s) missing:\n- " + "\n- ".join(missing))
    package.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(package, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
        for source, name in members:
            compression = zipfile.ZIP_STORED if source.suffix.lower() in {".mp4", ".png"} else zipfile.ZIP_DEFLATED
            archive.write(source, name, compress_type=compression)
    with zipfile.ZipFile(package, "r") as archive:
        damaged = archive.testzip()
        if damaged:
            raise SystemExit(f"ZIP CRC verification failed for {damaged}")
        names = set(archive.namelist())
        required = {
            "episode-02-silent-captioned.mp4",
            "episode-02-silent.blend",
            "episode2_blender/captions.srt",
            "episode2_blender/dialogue-cues.csv",
            "episode2_blender/storyboard.json",
            "episode2_blender/asset-manifest.json",
            "textures/ice.png",
            "textures/herobrine.png",
            "test-renders/clips/forest-walk.mp4",
        }
        missing_names = sorted(required - names)
        if missing_names:
            raise SystemExit("ZIP is missing required entries: " + ", ".join(missing_names))


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--mp4", type=Path, required=True)
    parser.add_argument("--ffprobe", default="ffprobe")
    parser.add_argument("--ffmpeg", default="ffmpeg")
    parser.add_argument("--blend", type=Path)
    parser.add_argument("--package", type=Path)
    parser.add_argument("--report", type=Path)
    parser.add_argument("--test-renders", type=Path)
    parser.add_argument("--test-report", type=Path)
    parser.add_argument("--benchmark-report", type=Path)
    parser.add_argument("--preflight-report", type=Path)
    parser.add_argument("--skip-black-scan", action="store_true")
    args = parser.parse_args()
    mp4 = args.mp4.resolve()
    technical = verify_mp4(mp4, args.ffprobe)
    black_scan = {"status": "NOT_RUN", "detected_intervals": []} if args.skip_black_scan else check_black_frames(mp4, args.ffmpeg)
    if black_scan["status"] == "FAIL":
        raise SystemExit("Black-frame scan found a near-black segment:\n- " + "\n- ".join(black_scan["detected_intervals"]))
    result = {
        "status": "PASS_TECHNICAL_CHECKS",
        "file": mp4.name,
        **technical,
        "black_frame_scan": black_scan,
        "audio_status": "SILENT_NO_AUDIO_STREAM",
        "caption_status": "BURNED_IN_CAPTIONS_PLUS_SIDECAR_SRT; dialogue and timing are unapproved drafts",
        "dialogue_approval": "NOT_APPROVED",
        "visual_review": "NOT_PERFORMED_BY_AUTOMATED_MEDIA_CHECKS; watch the complete video and inspect all representative frames before posting.",
        "scope_note": "Technical checks do not validate acting, reflection accuracy, visual continuity, flicker, caption readability, or story approval.",
    }
    report_path = args.report.resolve() if args.report else mp4.with_name("validation-report.json")
    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(json.dumps(result, indent=2)+"\n", encoding="utf-8")
    if args.package:
        if not args.blend:
            raise SystemExit("--blend is required when creating a reproducibility ZIP")
        blend = args.blend.resolve()
        if not blend.is_file():
            raise SystemExit(f"Blend file missing: {blend}")
        members = package_members(
            mp4, blend,
            args.test_renders.resolve() if args.test_renders else None,
            args.test_report.resolve() if args.test_report else None,
            args.benchmark_report.resolve() if args.benchmark_report else None,
            args.preflight_report.resolve() if args.preflight_report else None,
        )
        result["zip_status"] = "PENDING"
        report_path.write_text(json.dumps(result, indent=2)+"\n", encoding="utf-8")
        members.append((report_path, "validation-report.json"))
        package = args.package.resolve()
        create_and_check_zip(package, members)
        result["zip_status"] = "PASS_CRC_AND_REQUIRED_ENTRIES"
        report_path.write_text(json.dumps(result, indent=2)+"\n", encoding="utf-8")
        # Rebuild once so the included report carries the final ZIP status.
        members = [(source, name) for source, name in members if name != "validation-report.json"]
        members.append((report_path, "validation-report.json"))
        create_and_check_zip(package, members)
        print(f"Created and checked {package} ({package.stat().st_size} bytes)")
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
