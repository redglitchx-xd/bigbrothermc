#!/usr/bin/env python3
"""Publish three keyframes from each silent Episode 2 smoke-motion clip."""
from __future__ import annotations

import argparse
import base64
import io
import os
import subprocess
import tempfile
from pathlib import Path

CLIPS = {
    "forest-walk": (660, 719),
    "lake-reflection": (3270, 3329),
    "storm": (5100, 5159),
    "shelter-build": (6590, 6649),
    "interior-conversation": (11080, 11139),
    "cliffhanger": (12410, 12469),
}
GROUPS = {
    "OUTDOOR": ("forest-walk", "lake-reflection", "storm"),
    "SHELTER": ("shelter-build", "interior-conversation", "cliffhanger"),
}
SAMPLE_OFFSETS = (0, 29, 59)
SAMPLE_LABELS = ("start", "mid", "end")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--group", choices=tuple(GROUPS), required=True)
    parser.add_argument("--ffmpeg", default="ffmpeg")
    args = parser.parse_args()
    group = args.group

    try:
        from PIL import Image, ImageDraw
    except ImportError:
        print(f"::warning title=Episode 2 {group.lower()} motion review::Pillow is unavailable; no motion sheet was created")
        return 0

    clips_dir = Path("build/episode2/test-renders/clips")
    tiles = []
    for name in GROUPS[group]:
        start, end = CLIPS[name]
        clip = clips_dir / f"{name}.mp4"
        if not clip.is_file():
            print(f"::warning title=Episode 2 motion review::{name}.mp4 was not present")
            continue

        with tempfile.TemporaryDirectory(prefix="episode2-motion-sheet-") as temporary:
            frame_pattern = str(Path(temporary) / "sample-%02d.png")
            # These smoke clips are 60 frames at 60 fps. Select decoded frames
            # 0, 29 and 59 so each tile sheet shows the clip's beginning, middle
            # and end without assuming a particular seek/keyframe interval.
            selection = r"select=eq(n\,0)+eq(n\,29)+eq(n\,59),scale=140:249"
            try:
                subprocess.run(
                    [
                        args.ffmpeg,
                        "-hide_banner",
                        "-loglevel",
                        "error",
                        "-y",
                        "-i",
                        str(clip),
                        "-vf",
                        selection,
                        "-fps_mode",
                        "passthrough",
                        "-frames:v",
                        "3",
                        frame_pattern,
                    ],
                    check=True,
                    capture_output=True,
                    text=True,
                )
            except (OSError, subprocess.CalledProcessError) as exc:
                detail = getattr(exc, "stderr", "") or str(exc)
                print(f"::warning title=Episode 2 motion review::{name} sample extraction failed: {detail[-800:]}")
                continue

            samples = sorted(Path(temporary).glob("sample-*.png"))
            if len(samples) != len(SAMPLE_OFFSETS):
                print(
                    f"::warning title=Episode 2 motion review::{name} yielded "
                    f"{len(samples)} sample frames; expected {len(SAMPLE_OFFSETS)}"
                )
                continue
            for path, offset, label in zip(samples, SAMPLE_OFFSETS, SAMPLE_LABELS):
                with Image.open(path) as source:
                    thumb = source.convert("RGB")
                frame_number = min(end, start + offset)
                tiles.append((name, frame_number, label, thumb))

    if not tiles:
        print(f"::notice title=Episode 2 {group.lower()} motion review::No representative motion clips were available")
        return 0

    margin, label_h = 8, 18
    thumb_w, thumb_h = 140, 249
    columns = 3
    rows = (len(tiles) + columns - 1) // columns
    sheet = Image.new(
        "RGB",
        (columns * thumb_w + (columns + 1) * margin,
         rows * (thumb_h + label_h) + (rows + 1) * margin),
        (24, 28, 34),
    )
    draw = ImageDraw.Draw(sheet)
    for index, (name, frame, label, thumb) in enumerate(tiles):
        x = margin + (index % columns) * (thumb_w + margin)
        y = margin + (index // columns) * (thumb_h + label_h + margin)
        sheet.paste(thumb, (x, y))
        draw.text((x, y + thumb_h + 3), f"{name} · {label} · {frame}", fill=(240, 242, 246))

    encoded = ""
    for quality in (28, 22, 16, 12):
        output = io.BytesIO()
        sheet.save(output, format="JPEG", quality=quality, optimize=True)
        encoded = base64.b64encode(output.getvalue()).decode("ascii")
        if len(encoded) <= 32000:
            break
    if len(encoded) > 32000:
        print(
            f"::warning title=Episode 2 {group.lower()} motion review::"
            f"Motion sheet exceeded the 32,000-character annotation guard ({len(encoded)} characters)"
        )
        return 0

    chunks = [encoded[index:index + 4000] for index in range(0, len(encoded), 4000)]
    for index, chunk in enumerate(chunks, start=1):
        title = f"EP02_MOTION_{group}_SHEET_PART_{index:02d}_OF_{len(chunks):02d}"
        print(f"::notice file=.github/workflows/episode-02-release.yml,line=1,title={title}::{chunk}")

    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary_path:
        with open(summary_path, "a", encoding="utf-8") as summary_file:
            summary_file.write(f"### Episode 2 {group.lower()} smoke-motion keyframes (base64 JPEG)\n\n")
            summary_file.write("\n\n```text\n" + encoded + "\n```\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
