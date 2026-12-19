"""Static, dependency-free checks for the Episode 02 Blender source package."""
from __future__ import annotations

import argparse
import csv
import json
import re
from pathlib import Path

PROJECT = Path(__file__).resolve().parent
ROOT = PROJECT.parent


def parse_timecode(value: str) -> float:
    hh, mm, rest = value.strip().replace(",", ".").split(":")
    return int(hh) * 3600 + int(mm) * 60 + float(rest)


def parse_srt(path: Path):
    cues = []
    blocks = path.read_text(encoding="utf-8-sig").strip().split("\n\n")
    for block in blocks:
        lines = block.splitlines()
        if len(lines) < 3 or "-->" not in lines[1]:
            raise ValueError(f"Malformed SRT block: {block[:80]!r}")
        start, end = (part.strip() for part in lines[1].split("-->", 1))
        cues.append({
            "number": int(lines[0]),
            "start": parse_timecode(start),
            "end": parse_timecode(end),
            "text": " ".join(lines[2:]).strip(),
        })
    return cues


def check() -> dict:
    errors = []
    storyboard = json.loads((PROJECT / "storyboard.json").read_text(encoding="utf-8"))
    manifest = json.loads((PROJECT / "asset-manifest.json").read_text(encoding="utf-8"))
    fps = int(storyboard["fps"])
    frame_count = int(storyboard["frame_count"])
    runtime = float(storyboard["runtime_seconds"])
    if fps != 60:
        errors.append(f"Storyboard FPS is {fps}; expected native 60 fps.")
    if frame_count != round(runtime * fps):
        errors.append(f"Storyboard frame_count {frame_count} != runtime × FPS ({runtime*fps:g}).")
    if storyboard["resolution"] != [1080, 1920]:
        errors.append(f"Unexpected picture resolution {storyboard['resolution']}.")
    scenes = storyboard.get("scenes", [])
    if len(scenes) != 8:
        errors.append(f"Expected eight story scenes; found {len(scenes)}.")
    next_frame = 1
    for index, scene in enumerate(scenes, start=1):
        if scene.get("number") != index:
            errors.append(f"Scene numbering is not sequential at item {index}.")
        if scene.get("start_frame") != next_frame:
            errors.append(f"Scene {index} starts at {scene.get('start_frame')}; expected {next_frame}.")
        length = int(scene.get("end_frame", 0)) - int(scene.get("start_frame", 0)) + 1
        if length != int(scene.get("duration_seconds", 0)) * fps:
            errors.append(f"Scene {index} frame length does not match its duration.")
        if abs(float(scene.get("start_seconds", -1)) - (scene["start_frame"]-1)/fps) > 1e-8:
            errors.append(f"Scene {index} start_seconds does not align with frame numbering.")
        if abs(float(scene.get("end_seconds", -1)) - scene["end_frame"]/fps) > 1e-8:
            errors.append(f"Scene {index} end_seconds does not align with frame numbering.")
        next_frame = int(scene["end_frame"]) + 1
    if next_frame != frame_count + 1:
        errors.append(f"Scene ranges stop at {next_frame-1}; expected {frame_count}.")

    scene_duration_sum = sum(float(scene.get("duration_seconds", 0)) for scene in scenes)
    if abs(scene_duration_sum - runtime) > 1e-8:
        errors.append(f"Scene durations total {scene_duration_sum:g}s; storyboard runtime is {runtime:g}s.")

    cues = parse_srt(PROJECT / "captions.srt")
    caption_window_seconds = sum(cue["end"] - cue["start"] for cue in cues)
    with (PROJECT / "dialogue-cues.csv").open(encoding="utf-8", newline="") as handle:
        rows = list(csv.DictReader(handle))
    if len(cues) != len(rows):
        errors.append(f"SRT has {len(cues)} cues but CSV has {len(rows)} rows.")
    previous_end = -1.0
    cue_numbers = set()
    for cue, row in zip(cues, rows):
        if cue["number"] != int(row["cue"]):
            errors.append(f"Cue numbering differs between SRT and CSV at {cue['number']}.")
        if cue["number"] in cue_numbers:
            errors.append(f"Duplicate caption cue number {cue['number']}.")
        cue_numbers.add(cue["number"])
        if not cue["text"] or row["speaker"] not in {"Steve", "Herobrine"}:
            errors.append(f"Cue {cue['number']} is blank or has an unknown speaker.")
        expected_scene = next((
            scene["number"] for scene in scenes
            if scene["start_seconds"] <= cue["start"] < scene["end_seconds"]
        ), None)
        if expected_scene != int(row["scene"]):
            errors.append(f"Cue {cue['number']} is assigned to scene {row['scene']}; expected {expected_scene}.")
        if cue["text"] != row["text"]:
            errors.append(f"Cue {cue['number']} text differs between SRT and CSV.")
        if abs(cue["start"] - float(row["start_seconds"])) > .001:
            errors.append(f"Cue {cue['number']} start time differs between SRT and CSV.")
        if abs(cue["end"] - float(row["end_seconds"])) > .001:
            errors.append(f"Cue {cue['number']} end time differs between SRT and CSV.")
        if cue["start"] < previous_end:
            errors.append(f"Caption cue {cue['number']} overlaps the previous cue.")
        if cue["end"] <= cue["start"] or cue["end"] > runtime:
            errors.append(f"Caption cue {cue['number']} has an invalid interval.")
        previous_end = cue["end"]
    storyboard_cues = {
        int(number)
        for scene in scenes
        for number in scene.get("draft_caption_cues", [])
    }
    if storyboard_cues != cue_numbers:
        errors.append("Storyboard draft cue references do not match the SRT/CSV cue set.")

    required_assets = {entry["path"] for entry in manifest.get("assets", [])}
    missing = sorted(path for path in required_assets if not (ROOT / path).is_file())
    if missing:
        errors.append("Missing source textures: " + ", ".join(missing))
    script = (PROJECT / "build_episode.py").read_text(encoding="utf-8")
    for constant, expected in (("FPS", fps), ("FRAME_END", frame_count)):
        match = re.search(rf"^{constant}\s*=\s*(\d+)", script, re.MULTILINE)
        if not match or int(match.group(1)) != expected:
            errors.append(f"Builder constant {constant} does not match the storyboard ({expected}).")
    dimensions = re.search(r"^WIDTH\s*,\s*HEIGHT\s*=\s*(\d+)\s*,\s*(\d+)", script, re.MULTILINE)
    if not dimensions or tuple(map(int, dimensions.groups())) != tuple(storyboard["resolution"]):
        errors.append("Builder WIDTH/HEIGHT tuple does not match the storyboard resolution.")
    return {
        "status": "FAIL" if errors else "PASS_STATIC_PREFLIGHT",
        "runtime_seconds": runtime,
        "scene_duration_sum_seconds": scene_duration_sum,
        "draft_caption_window_seconds": round(caption_window_seconds, 3),
        "remaining_story_time_for_action_and_pauses_seconds": round(runtime - caption_window_seconds, 3),
        "runtime_basis": storyboard.get("runtime_status", "Not documented"),
        "fps": fps,
        "frame_count": frame_count,
        "scene_count": len(scenes),
        "caption_cues": len(cues),
        "required_textures": len(required_assets),
        "dialogue_status": "DRAFT_UNAPPROVED",
        "render_status": "NOT_ATTEMPTED_BY_STATIC_PREFLIGHT",
        "errors": errors,
        "visual_review": "NOT_PERFORMED",
    }


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--report", type=Path)
    args = parser.parse_args()
    report = check()
    if args.report:
        args.report.parent.mkdir(parents=True, exist_ok=True)
        args.report.write_text(json.dumps(report, indent=2)+"\n", encoding="utf-8")
    print(json.dumps(report, indent=2))
    if report["errors"]:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
