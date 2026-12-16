"""Render resumable CPU frame ranges for the approved Episode 02 review proxy.

This is a review-only path. It never saves the Blender file, edits final settings,
changes readiness flags, or writes to BIGBROTHERMC_EP02/output. Each 120-frame
range is rendered at 540x960 / 60 fps / 8 Cycles samples with denoising on CPU,
then encoded as a video-only H.264 segment. Partial frame PNGs and manifests let a
failed range resume; successful ranges are separate immutable Actions artifacts.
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
import tempfile
import time
import wave

PROJECT = Path(__file__).resolve().parents[1]
ROOT = PROJECT.parent
DEFAULT_MASTER = PROJECT / "previews" / "master" / "episode-02-master-WIP.blend"
FIRST_FRAME = 1
LAST_FRAME = 12_600
FPS = 60
WIDTH = 540
HEIGHT = 960
SAMPLES = 8
THREADS = 2
MANIFEST_NAME = "shard-manifest.json"
SEGMENT_NAME = "segment.mp4"
PROFILE = {
    "kind": "review-only; not the final episode",
    "blender_version": "5.0.1",
    "render_engine": "CYCLES",
    "cycles_device": "CPU",
    "resolution": [WIDTH, HEIGHT],
    "resolution_percentage": 100,
    "fps": FPS,
    "total_frames": LAST_FRAME,
    "cycles_samples": SAMPLES,
    "denoising": True,
    "threads_per_runner": THREADS,
    "video_segment_codec": "h264/yuv420p; video-only; CRF 18",
}


def fail(message: str) -> None:
    raise SystemExit(message)


def require_proxy_ack() -> None:
    if os.environ.get("EP02_REVIEW_PROXY_ACK") != "YES":
        fail(
            "No proxy render started. Set EP02_REVIEW_PROXY_ACK=YES only for "
            "the approved 540x960 / 60 fps / 12,600-frame / 8-sample review proxy."
        )


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _atomic_json(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name(path.name + ".tmp")
    temporary.write_text(json.dumps(payload, indent=2, sort_keys=True) + "\n",
                         encoding="utf-8")
    temporary.replace(path)


def _read_json(path: Path) -> dict | None:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return value if isinstance(value, dict) else None


def _source_identity(master_path: Path, source_sha: str, shard_id: str,
                     start: int, end: int) -> dict:
    return {
        "schema_version": 1,
        "source_sha": source_sha,
        "master_sha256": sha256_file(master_path),
        "profile": PROFILE,
        "range": {"id": shard_id, "start": start, "end": end,
                  "frames": end - start + 1},
    }


def _manifest_path(directory: Path) -> Path:
    return directory / MANIFEST_NAME


def _write_manifest(path: Path, identity: dict, *, status: str,
                    frames: dict[str, dict], run_id: str,
                    run_attempt: int, **extra) -> dict:
    manifest = {
        **identity,
        "status": status,
        "run_id": run_id,
        "run_attempt": run_attempt,
        "updated_utc": utc_now(),
        "frames": {key: frames[key] for key in sorted(frames, key=int)},
        **extra,
    }
    _atomic_json(path, manifest)
    return manifest


def _same_identity(manifest: dict, identity: dict) -> bool:
    return all(manifest.get(key) == value for key, value in identity.items())


def _verify_png(path: Path) -> bool:
    if not path.is_file() or path.stat().st_size < 256:
        return False
    try:
        from PIL import Image
        with Image.open(path) as image:
            if image.format != "PNG" or image.size != (WIDTH, HEIGHT):
                return False
            image.verify()
        with Image.open(path) as image:
            image.load()
            return image.size == (WIDTH, HEIGHT)
    except Exception:
        return False


def _run_json(command: list[str]) -> dict:
    result = subprocess.run(command, text=True, capture_output=True, check=False)
    if result.returncode:
        fail(f"Command failed ({result.returncode}): {' '.join(command)}\n"
             f"{result.stderr[-3000:]}")
    try:
        return json.loads(result.stdout)
    except json.JSONDecodeError as exc:
        fail(f"Could not parse media probe output: {exc}")


def verify_segment(path: Path, frame_count: int) -> dict:
    """Check one encoded shard before marking it resumable or uploadable."""
    if not path.is_file() or path.stat().st_size < 1024:
        fail(f"Missing or empty encoded frame-range segment: {path}")
    ffprobe = shutil.which("ffprobe")
    ffmpeg = shutil.which("ffmpeg")
    if not ffprobe or not ffmpeg:
        fail("ffmpeg and ffprobe are required for resumable segment validation.")
    probe = _run_json([ffprobe, "-v", "error", "-count_frames", "-show_streams",
                       "-show_format", "-of", "json", str(path)])
    videos = [stream for stream in probe.get("streams", [])
              if stream.get("codec_type") == "video"]
    audios = [stream for stream in probe.get("streams", [])
              if stream.get("codec_type") == "audio"]
    if len(videos) != 1 or audios:
        fail(f"Range segment must contain one video stream and no audio: {path}")
    video = videos[0]
    try:
        frames = int(video.get("nb_read_frames", "-1"))
        rate = Fraction(video.get("avg_frame_rate", "0/1"))
        duration = float(video.get("duration", probe.get("format", {}).get("duration", "nan")))
    except (TypeError, ValueError, ZeroDivisionError):
        frames, rate, duration = -1, None, float("nan")
    issues = []
    if video.get("codec_name") != "h264":
        issues.append(f"codec={video.get('codec_name')!r}")
    if (video.get("width"), video.get("height")) != (WIDTH, HEIGHT):
        issues.append(f"size={video.get('width')}x{video.get('height')}")
    if video.get("pix_fmt") != "yuv420p":
        issues.append(f"pixel_format={video.get('pix_fmt')!r}")
    if rate != Fraction(FPS, 1):
        issues.append(f"fps={video.get('avg_frame_rate')!r}")
    if frames != frame_count:
        issues.append(f"frames={frames}, expected={frame_count}")
    if not (abs(duration - frame_count / FPS) <= 0.04):
        issues.append(f"duration={duration!r}, expected about {frame_count / FPS:.6f}")
    if issues:
        fail(f"Invalid shard video {path}: " + "; ".join(issues))
    # Decode this small segment completely before it becomes a resumable artifact.
    decode = subprocess.run(
        [ffmpeg, "-v", "error", "-xerror", "-i", str(path), "-map", "0:v:0",
         "-f", "null", "-"], text=True, capture_output=True, check=False,
    )
    if decode.returncode:
        fail(f"Shard full decode failed for {path}: {decode.stderr[-3000:]}")
    return {
        "codec": video.get("codec_name"),
        "pixel_format": video.get("pix_fmt"),
        "resolution": [video.get("width"), video.get("height")],
        "fps": str(rate),
        "frames": frames,
        "duration_seconds": duration,
    }


def _attempt_number(manifest: dict) -> int:
    try:
        return int(manifest.get("run_attempt", 0))
    except (TypeError, ValueError):
        return 0


def restore_range(restore_root: Path | None, output_dir: Path,
                  identity: dict, start: int, end: int,
                  run_id: str, run_attempt: int) -> tuple[dict[str, dict], bool]:
    """Restore a valid completed segment or verified PNGs from prior artifacts."""
    frames: dict[str, dict] = {}
    if restore_root is None or not restore_root.exists():
        return frames, False

    candidates: list[tuple[Path, dict]] = []
    for path in restore_root.rglob(MANIFEST_NAME):
        manifest = _read_json(path)
        if manifest and _same_identity(manifest, identity):
            candidates.append((path.parent, manifest))
    candidates.sort(key=lambda item: (
        _attempt_number(item[1]), str(item[1].get("updated_utc", "")),
        str(item[1].get("run_id", "")),
    ), reverse=True)

    # A completed artifact needs only its compact, already-encoded segment.
    for folder, manifest in candidates:
        segment_meta = manifest.get("segment")
        if manifest.get("status") != "complete" or not isinstance(segment_meta, dict):
            continue
        filename = segment_meta.get("file")
        if not isinstance(filename, str) or Path(filename).name != filename:
            continue
        source = folder / filename
        try:
            if (source.is_file()
                    and source.stat().st_size == int(segment_meta.get("bytes", -1))
                    and sha256_file(source) == segment_meta.get("sha256")):
                verify_segment(source, end - start + 1)
                destination = output_dir / SEGMENT_NAME
                shutil.copy2(source, destination)
                restored = dict(manifest)
                restored["run_id"] = run_id
                restored["run_attempt"] = run_attempt
                restored["updated_utc"] = utc_now()
                restored["segment"] = {
                    **segment_meta,
                    "file": SEGMENT_NAME,
                    "sha256": sha256_file(destination),
                    "bytes": destination.stat().st_size,
                    "restored_from_run_id": manifest.get("run_id"),
                    "restored_from_attempt": _attempt_number(manifest),
                }
                _atomic_json(_manifest_path(output_dir), restored)
                print(f"RESUMED COMPLETE RANGE {start}-{end} from artifact "
                      f"run {manifest.get('run_id')} attempt {_attempt_number(manifest)}.",
                      flush=True)
                return {}, True
        except (OSError, ValueError, SystemExit):
            # A bad segment is not trusted; use any valid saved frame PNGs instead.
            continue

    # Failed attempts upload only the PNGs already rendered. Keep the newest
    # valid copy of each frame; every accepted PNG must match the manifest hash.
    chosen: dict[int, tuple[int, str, Path, dict]] = {}
    for folder, manifest in candidates:
        entries = manifest.get("frames")
        if not isinstance(entries, dict):
            continue
        attempt = _attempt_number(manifest)
        updated = str(manifest.get("updated_utc", ""))
        for key, metadata in entries.items():
            try:
                frame = int(key)
            except (TypeError, ValueError):
                continue
            if frame < start or frame > end or not isinstance(metadata, dict):
                continue
            filename = metadata.get("file", f"frame_{frame:05d}.png")
            if not isinstance(filename, str) or Path(filename).name != filename:
                continue
            source = folder / filename
            try:
                if (metadata.get("sha256") != sha256_file(source)
                        or not _verify_png(source)):
                    continue
            except OSError:
                continue
            rank = (attempt, updated)
            old = chosen.get(frame)
            if old is None or rank > (old[0], old[1]):
                chosen[frame] = (attempt, updated, source, metadata)

    for frame, (_, _, source, metadata) in chosen.items():
        target = output_dir / f"frame_{frame:05d}.png"
        shutil.copy2(source, target)
        frames[str(frame)] = {
            "file": target.name,
            "sha256": sha256_file(target),
            "bytes": target.stat().st_size,
            "restored": True,
            "restored_from": str(source.parent.name),
            "original_sha256": metadata.get("sha256"),
        }
    print(f"Restored {len(frames)} of {end - start + 1} frames for {start}-{end}.",
          flush=True)
    return frames, False


def _generate_overlay_assets() -> None:
    """Regenerate image strips deterministically instead of relying on untracked files."""
    sys.path.insert(0, str(PROJECT / "blender"))
    from dialogue import CAPTIONS, CUES
    from title_graphics import create_title_assets, subtitle_asset

    create_title_assets()
    for cue in CUES:
        subtitle_asset(cue[4])
    for caption in CAPTIONS.values():
        subtitle_asset(caption)


def _prepare_review_scene(master_path: Path):
    require_proxy_ack()
    if not master_path.is_file():
        fail(f"Review master not found: {master_path}")
    _generate_overlay_assets()

    import bpy
    if tuple(bpy.app.version[:3]) != (5, 0, 1):
        fail(f"Expected Blender 5.0.1 bpy, found {bpy.app.version_string}.")
    bpy.ops.wm.open_mainfile(filepath=str(master_path.resolve()))
    master = bpy.data.scenes.get("Episode 02 - Master WIP") or bpy.context.scene
    if master is not bpy.context.scene:
        try:
            bpy.context.window.scene = master
        except Exception:
            pass
    if ((master.frame_start, master.frame_end, master.render.fps) !=
            (FIRST_FRAME, LAST_FRAME, FPS)):
        fail("Master timeline must remain exactly frames 1–12600 at 60 fps.")
    if float(master.render.fps_base) != 1.0:
        fail(f"Unexpected master fps_base={master.render.fps_base}; expected 1.0.")
    if not master.render.use_sequencer or not master.sequence_editor:
        fail("Master must use its VSE for scene strips, burned-in subtitles, and audio.")

    strips = list(master.sequence_editor.strips)
    scenes = sorted((strip for strip in strips if strip.type == "SCENE"),
                    key=lambda strip: strip.frame_final_start)
    if len(scenes) != 4:
        fail(f"Expected four continuous WIP scene strips; found {len(scenes)}.")
    next_frame = FIRST_FRAME
    for strip in scenes:
        if (strip.mute or strip.scene is None
                or strip.frame_final_start != next_frame
                or strip.frame_final_end <= strip.frame_final_start):
            fail(f"Scene strip is muted, empty, or has a gap/overlap at {next_frame}.")
        next_frame = strip.frame_final_end
    if next_frame != LAST_FRAME + 1:
        fail(f"Scene strips cover through {next_frame - 1}, not frame {LAST_FRAME}.")

    dialogue = [strip for strip in strips
                if strip.type == "SOUND" and strip.channel == 2]
    captions = [strip for strip in strips
                if strip.type == "IMAGE" and strip.name.startswith("Minecraft subtitle: ")]
    title_strips = [strip for strip in strips
                    if strip.type == "IMAGE" and strip.channel == 6]
    if len(dialogue) != 31 or len(captions) != 31:
        fail(f"Expected 31 provisional dialogue/subtitle pairs; found "
             f"{len(dialogue)}/{len(captions)}.")
    if len(title_strips) != 2:
        fail(f"Expected two WIP title overlays; found {len(title_strips)}.")
    for strip in dialogue:
        if strip.sound is None or strip.sound.packed_file is None:
            fail(f"Dialogue strip is not packed into the master: {strip.name}")

    # The master uses generated, repository-relative overlays. Rebase those VSE
    # image directories in memory so the same .blend works on a hosted runner.
    asset_dir = PROJECT / "assets"
    subtitle_dir = asset_dir / "subtitles"
    for strip in strips:
        if strip.type != "IMAGE":
            continue
        if strip.name.startswith("Minecraft subtitle: "):
            strip.directory = str(subtitle_dir.resolve())
        elif strip.name == "Episode title":
            strip.directory = str(asset_dir.resolve())
        elif strip.name == "To be continued":
            strip.directory = str(asset_dir.resolve())
        for element in strip.elements:
            candidate = Path(strip.directory) / element.filename
            if not candidate.is_file():
                fail(f"Missing generated VSE overlay for {strip.name}: {candidate}")

    # The earlier approved proxy treatment removes the WIP's mislabelled spoken
    # shock take and substitutes the deterministic, nonverbal ice cue in memory.
    legacy = [strip for strip in strips
              if strip.type == "SOUND" and strip.name == "FX ice mystery cue"]
    procedural = [strip for strip in strips
                  if strip.type == "SOUND"
                  and strip.name.startswith("FX procedural ice reveal shimmer")]
    if len(legacy) == 1 and not procedural:
        from procedural_fx import write_ice_reveal_wav
        cue_path = Path(tempfile.gettempdir()) / "ep02-review-proxy-ice-reveal.wav"
        write_ice_reveal_wav(cue_path)
        master.sequence_editor.strips.remove(legacy[0])
        cue = master.sequence_editor.strips.new_sound(
            name="FX procedural ice reveal shimmer (review copy)",
            filepath=str(cue_path), channel=4, frame_start=3210,
        )
        cue.sound.pack()
        cue.volume = 0.12
        cue.frame_final_end = 3290
    elif not legacy and len(procedural) == 1:
        cue = procedural[0]
        if (cue.frame_final_start, cue.frame_final_end) != (3210, 3290):
            fail("The in-memory procedural ice cue has unexpected frame bounds.")
    else:
        fail(f"Expected one legacy or one procedural ice cue; found "
             f"{len(legacy)} legacy and {len(procedural)} procedural.")

    # Rebuild the Python proxy collection: the old SoundStrip wrapper becomes
    # invalid immediately after remove(), so never reuse the pre-removal list.
    strips = list(master.sequence_editor.strips)

    # Match the established review-proxy composition, without calling or
    # changing final_settings.py. All changes are in-memory and are never saved.
    for strip in strips:
        if strip.type == "TEXT":
            strip.font_size *= 3
        if strip.type == "IMAGE" and strip.channel in (3, 6):
            strip.transform.scale_x *= 3
            strip.transform.scale_y *= 3

    for scene in bpy.data.scenes:
        scene.render.resolution_x = WIDTH
        scene.render.resolution_y = HEIGHT
        scene.render.resolution_percentage = 100
        scene.render.fps = FPS
        scene.render.fps_base = 1.0
        scene.render.threads_mode = "FIXED"
        scene.render.threads = THREADS
        scene.cycles.samples = SAMPLES
        scene.cycles.use_denoising = True
        scene.cycles.device = "CPU"
        scene.render.use_persistent_data = True
        if scene is not master:
            scene.render.engine = "CYCLES"
    master.render.use_sequencer = True
    master.render.image_settings.file_format = "PNG"
    master.render.image_settings.color_mode = "RGB"
    master.render.image_settings.color_depth = "8"
    master.render.use_file_extension = True
    return bpy, master


def _validate_shard(start: int, end: int, shard_id: str) -> None:
    if start < FIRST_FRAME or end > LAST_FRAME or end < start:
        fail(f"Invalid frame range {start}-{end}; expected within 1–12600.")
    expected_id = f"{start:05d}-{end:05d}"
    if shard_id != expected_id:
        fail(f"Shard id {shard_id!r} must equal {expected_id!r}.")


def render_shard(master_path: Path, output_dir: Path, restore_dir: Path | None,
                 start: int, end: int, source_sha: str, shard_id: str) -> int:
    require_proxy_ack()
    _validate_shard(start, end, shard_id)
    if not master_path.is_file():
        fail(f"Review master not found: {master_path}")
    output_dir.mkdir(parents=True, exist_ok=True)
    identity = _source_identity(master_path, source_sha, shard_id, start, end)
    run_id = os.environ.get("GITHUB_RUN_ID", "local")
    try:
        run_attempt = int(os.environ.get("GITHUB_RUN_ATTEMPT", "1"))
    except ValueError:
        run_attempt = 1

    restored_frames, complete_segment = restore_range(
        restore_dir, output_dir, identity, start, end, run_id, run_attempt,
    )
    manifest_path = _manifest_path(output_dir)
    if complete_segment:
        return 0

    current_manifest = _read_json(manifest_path)
    frames: dict[str, dict] = {}
    if current_manifest and _same_identity(current_manifest, identity):
        entries = current_manifest.get("frames", {})
        if isinstance(entries, dict):
            for key, metadata in entries.items():
                try:
                    frame = int(key)
                except (TypeError, ValueError):
                    continue
                if start <= frame <= end and isinstance(metadata, dict):
                    path = output_dir / f"frame_{frame:05d}.png"
                    try:
                        if (_verify_png(path)
                                and sha256_file(path) == metadata.get("sha256")):
                            frames[str(frame)] = metadata
                    except OSError:
                        pass
    # Keep explicitly restored images, and also recognize complete images left
    # by a process killed between PNG write and atomic manifest refresh.
    frames.update(restored_frames)
    for frame in range(start, end + 1):
        path = output_dir / f"frame_{frame:05d}.png"
        if frame not in {int(key) for key in frames} and _verify_png(path):
            frames[str(frame)] = {
                "file": path.name, "sha256": sha256_file(path),
                "bytes": path.stat().st_size, "recovered_unlisted_png": True,
            }

    _write_manifest(manifest_path, identity, status="in-progress", frames=frames,
                    run_id=run_id, run_attempt=run_attempt)
    missing = [frame for frame in range(start, end + 1) if str(frame) not in frames]
    started = time.monotonic()
    if missing:
        bpy, master = _prepare_review_scene(master_path)
        print(
            f"REVIEW-ONLY CPU SHARD {shard_id}: frames {start}-{end} "
            f"({len(missing)} frames to render; 540x960, 60 fps, 8 Cycles samples, "
            "denoising on, CPU; no final render/settings/readiness changes).",
            flush=True,
        )
        for index, frame in enumerate(missing, start=1):
            master.frame_set(frame)
            image_path = output_dir / f"frame_{frame:05d}.png"
            if image_path.exists() and not _verify_png(image_path):
                image_path.unlink()
            master.render.filepath = str(image_path.with_suffix(""))
            bpy.ops.render.render(write_still=True)
            if not _verify_png(image_path):
                fail(f"Blender did not write a valid 540x960 PNG for frame {frame}.")
            frames[str(frame)] = {
                "file": image_path.name,
                "sha256": sha256_file(image_path),
                "bytes": image_path.stat().st_size,
            }
            _write_manifest(manifest_path, identity, status="in-progress", frames=frames,
                            run_id=run_id, run_attempt=run_attempt,
                            elapsed_seconds=round(time.monotonic() - started, 3))
            if index == 1 or index % 10 == 0 or index == len(missing):
                print(f"SHARD {shard_id}: rendered frame {frame} "
                      f"({index}/{len(missing)} new frames).", flush=True)

    expected_frames = set(range(start, end + 1))
    actual_frames = {int(frame) for frame in frames}
    if actual_frames != expected_frames:
        absent = sorted(expected_frames - actual_frames)
        fail(f"Shard {shard_id} incomplete; missing frames {absent[:20]}.")
    for frame in range(start, end + 1):
        image_path = output_dir / f"frame_{frame:05d}.png"
        if not _verify_png(image_path):
            fail(f"Shard {shard_id} contains an invalid frame file: {image_path}.")

    segment_path = output_dir / SEGMENT_NAME
    ffmpeg = shutil.which("ffmpeg")
    if not ffmpeg:
        fail("ffmpeg is required to encode each resumable H.264 range segment.")
    segment_tmp = output_dir / "segment.tmp.mp4"
    command = [
        ffmpeg, "-hide_banner", "-loglevel", "error", "-y",
        "-framerate", str(FPS), "-start_number", str(start),
        "-i", str(output_dir / "frame_%05d.png"),
        "-frames:v", str(end - start + 1),
        "-fps_mode", "cfr",
        "-c:v", "libx264", "-preset", "medium", "-crf", "18",
        "-pix_fmt", "yuv420p", "-r", str(FPS),
        "-g", str(FPS), "-keyint_min", str(FPS), "-sc_threshold", "0",
        "-x264-params", "keyint=60:min-keyint=60:scenecut=0:open-gop=0",
        "-an", "-video_track_timescale", "60000", "-movflags", "+faststart",
        str(segment_tmp),
    ]
    encoded = subprocess.run(command, text=True, capture_output=True, check=False)
    if encoded.returncode:
        fail(f"Could not encode range {shard_id} ({encoded.returncode}): "
             f"{encoded.stderr[-4000:]}")
    verify_segment(segment_tmp, end - start + 1)
    segment_tmp.replace(segment_path)
    elapsed = round(time.monotonic() - started, 3)
    segment_meta = {
        "file": SEGMENT_NAME,
        "sha256": sha256_file(segment_path),
        "bytes": segment_path.stat().st_size,
        "frames": end - start + 1,
        "duration_seconds": (end - start + 1) / FPS,
        "codec": "h264",
        "pixel_format": "yuv420p",
        "resolution": [WIDTH, HEIGHT],
        "fps": FPS,
    }
    _write_manifest(manifest_path, identity, status="complete", frames=frames,
                    run_id=run_id, run_attempt=run_attempt,
                    elapsed_seconds=elapsed, segment=segment_meta,
                    segment_verified=True)

    # Successful shards keep only a tiny manifest and compressed video segment.
    # A failed shard retains its partial PNGs, which the retry restores and skips.
    for frame in range(start, end + 1):
        (output_dir / f"frame_{frame:05d}.png").unlink(missing_ok=True)
    print(f"COMPLETE CPU SHARD {shard_id}: {end - start + 1} frames, "
          f"{segment_path.stat().st_size} bytes, {elapsed:.1f}s; "
          "review proxy only.", flush=True)
    return 0


def _apply_review_audio_cue(master) -> None:
    # Reuse the same in-memory review-only cue replacement as the established
    # GPU review script. No blend is saved and no source audio file is changed.
    strips = list(master.sequence_editor.strips)
    legacy = [strip for strip in strips
              if strip.type == "SOUND" and strip.name == "FX ice mystery cue"]
    procedural = [strip for strip in strips
                  if strip.type == "SOUND"
                  and strip.name.startswith("FX procedural ice reveal shimmer")]
    if len(legacy) == 1 and not procedural:
        from procedural_fx import write_ice_reveal_wav
        cue_path = Path(tempfile.gettempdir()) / "ep02-review-proxy-ice-reveal.wav"
        write_ice_reveal_wav(cue_path)
        master.sequence_editor.strips.remove(legacy[0])
        cue = master.sequence_editor.strips.new_sound(
            name="FX procedural ice reveal shimmer (review copy)",
            filepath=str(cue_path), channel=4, frame_start=3210,
        )
        cue.sound.pack()
        cue.volume = 0.12
        cue.frame_final_end = 3290
    elif not legacy and len(procedural) == 1:
        cue = procedural[0]
        if (cue.frame_final_start, cue.frame_final_end) != (3210, 3290):
            fail("The in-memory procedural ice cue has unexpected frame bounds.")
    else:
        fail(f"Expected one legacy or one procedural ice cue; found "
             f"{len(legacy)} legacy and {len(procedural)} procedural.")


def preflight_master(master_path: Path) -> dict:
    """Validate Blender 5.0.1, the complete VSE master, and CPU proxy setup only."""
    bpy, master = _prepare_review_scene(master_path)
    strips = list(master.sequence_editor.strips)
    scene_strips = sorted((strip for strip in strips if strip.type == "SCENE"),
                          key=lambda strip: strip.frame_final_start)
    report = {
        "status": "PASS: review-proxy preflight only; no frame rendered",
        "kind": "review-only; not the final episode",
        "blender_version": bpy.app.version_string,
        "master": str(master_path.resolve()),
        "master_sha256": sha256_file(master_path),
        "profile": PROFILE,
        "scene_strip_count": len(scene_strips),
        "dialogue_strip_count": sum(
            strip.type == "SOUND" and strip.channel == 2 for strip in strips
        ),
        "subtitle_overlay_count": sum(
            strip.type == "IMAGE" and strip.name.startswith("Minecraft subtitle: ")
            for strip in strips
        ),
        "title_overlay_count": sum(
            strip.type == "IMAGE" and strip.channel == 6 for strip in strips
        ),
        "full_scene_coverage": [FIRST_FRAME, LAST_FRAME],
        "audio_mixdown_rendered": False,
        "picture_frames_rendered": False,
        "master_saved": False,
        "readiness_flags_changed": False,
        "final_render_started": False,
    }
    print(json.dumps(report, indent=2), flush=True)
    return report


def mixdown_audio(master_path: Path, output_path: Path) -> dict:
    require_proxy_ack()
    bpy, master = _prepare_review_scene(master_path)
    _apply_review_audio_cue(master)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    master.frame_set(FIRST_FRAME)
    bpy.ops.sound.mixdown(
        filepath=str(output_path), container="WAV", codec="PCM",
        channels="STEREO", mixrate=48_000, format="S16",
    )
    if not output_path.is_file() or output_path.stat().st_size < 1024:
        fail(f"Blender did not write the full VSE audio mix: {output_path}")
    with wave.open(str(output_path), "rb") as audio:
        channels = audio.getnchannels()
        sample_rate = audio.getframerate()
        sample_width = audio.getsampwidth()
        sample_frames = audio.getnframes()
        duration = sample_frames / sample_rate
        payload = audio.readframes(sample_frames)
    if (channels, sample_rate, sample_width) != (2, 48_000, 2):
        fail(f"Expected stereo/48 kHz/16-bit VSE audio, found "
             f"{channels} channels, {sample_rate} Hz, {sample_width * 8}-bit.")
    expected_seconds = (LAST_FRAME - FIRST_FRAME + 1) / FPS
    if abs(duration - expected_seconds) > 0.05:
        fail(f"Full VSE mix is {duration:.6f}s, expected {expected_seconds:.3f}s ±0.05s.")
    if not any(payload):
        fail("The full VSE audio mix is silent.")
    report = {
        "status": "review-only full-timeline VSE audio mix; not human QA approval",
        "resolution": [WIDTH, HEIGHT],
        "fps": FPS,
        "frames": LAST_FRAME,
        "program_seconds": expected_seconds,
        "channels": channels,
        "sample_rate": sample_rate,
        "sample_width_bits": sample_width * 8,
        "sample_frames": sample_frames,
        "duration_seconds": round(duration, 6),
        "sha256": sha256_file(output_path),
        "nonverbal_procedural_ice_cue_included": True,
        "master_saved": False,
        "readiness_flags_changed": False,
        "final_render_started": False,
        "human_audio_and_subtitle_review": "still required",
    }
    print(json.dumps(report, indent=2), flush=True)
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    subparsers = parser.add_subparsers(dest="command", required=True)

    render = subparsers.add_parser("render", help="render and encode one frame range")
    render.add_argument("--master", type=Path, default=DEFAULT_MASTER)
    render.add_argument("--start", type=int, required=True)
    render.add_argument("--end", type=int, required=True)
    render.add_argument("--id", required=True, help="zero-padded START-END range id")
    render.add_argument("--output", type=Path, required=True)
    render.add_argument("--restore-dir", type=Path,
                        help="prior Actions artifact extraction directory")
    render.add_argument("--source-sha", default=os.environ.get("GITHUB_SHA", "local"))

    preflight = subparsers.add_parser("preflight", help="validate the master/profile without rendering")
    preflight.add_argument("--master", type=Path, default=DEFAULT_MASTER)
    preflight.add_argument("--report", type=Path,
                          help="optional JSON report path for the non-rendering preflight")

    mix = subparsers.add_parser("mixdown", help="mix the full VSE audio, no picture render")
    mix.add_argument("--master", type=Path, default=DEFAULT_MASTER)
    mix.add_argument("--output", type=Path, required=True)
    mix.add_argument("--report", type=Path,
                     help="optional JSON report path for the complete audio mix")

    args = parser.parse_args()
    if args.command == "render":
        return render_shard(
            args.master.expanduser().resolve(), args.output.expanduser().resolve(),
            args.restore_dir.expanduser().resolve() if args.restore_dir else None,
            args.start, args.end, args.source_sha, args.id,
        )
    if args.command == "preflight":
        report = preflight_master(args.master.expanduser().resolve())
        if args.report:
            report_path = args.report.expanduser().resolve()
            report_path.parent.mkdir(parents=True, exist_ok=True)
            report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        return 0
    if args.command == "mixdown":
        report = mixdown_audio(args.master.expanduser().resolve(), args.output.expanduser().resolve())
        if args.report:
            report_path = args.report.expanduser().resolve()
            report_path.parent.mkdir(parents=True, exist_ok=True)
            report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        return 0
    fail(f"Unknown command {args.command!r}.")
    return 2


def _emit_github_error(message: str) -> None:
    # Put the actual fail-closed reason in the check-run annotation, not just the
    # generic "process exited with code 1" summary. Escape workflow-command data.
    escaped = str(message).replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
    print(f"::error title=Episode 02 review-proxy failure::{escaped}", file=sys.stderr, flush=True)


if __name__ == "__main__":
    try:
        exit_code = main()
    except SystemExit as exc:
        if exc.code not in (None, 0):
            message = exc.code if isinstance(exc.code, str) else f"Process exited with code {exc.code}."
            _emit_github_error(message)
        raise
    except Exception as exc:
        _emit_github_error(f"{type(exc).__name__}: {exc}")
        raise
    raise SystemExit(exit_code)
