#!/usr/bin/env python3
"""Publish one compact, larger-tile Episode 2 review sheet from CI stills."""
from __future__ import annotations

import argparse
import base64
import io
import os
from pathlib import Path

EXPECTED = {
    "forest": 720,
    "forest-transition": 2581,
    "lake-reflection": 3300,
    "storm": 5200,
    "storm-dialogue": 5580,
    "shelter-build": 6600,
    "doorway-reaction": 8820,
    "santa-hat": 9361,
    "interior-conversation": 11100,
    "bed-rest": 10860,
    "cliffhanger": 12180,
    "cliffhanger-hold": 12450,
}
LABELS = {
    "forest": "0:12 forest",
    "forest-transition": "0:43",
    "lake-reflection": "0:55 lake",
    "storm": "1:27 storm",
    "storm-dialogue": "1:33 caption",
    "shelter-build": "1:50 shelter",
    "doorway-reaction": "2:27 doorway",
    "santa-hat": "2:36 hat",
    "interior-conversation": "3:05 room",
    "bed-rest": "3:01 lying shot",
    "cliffhanger": "3:23 reaction",
    "cliffhanger-hold": "3:27 hold",
}
GROUPS = {
    "FOCUS": (
        "forest",
        "storm",
        "storm-dialogue",
        "doorway-reaction",
        "bed-rest",
        "cliffhanger",
    ),
    "CONTEXT": (
        "forest-transition",
        "lake-reflection",
        "shelter-build",
        "santa-hat",
        "interior-conversation",
        "cliffhanger-hold",
    ),
}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--group", choices=tuple(GROUPS), required=True)
    args = parser.parse_args()
    group = args.group

    try:
        from PIL import Image, ImageDraw
    except ImportError:
        print(f"::warning title=Episode 2 {group.lower()} review::Pillow is unavailable; no contact sheet was created")
        return 0

    frames_dir = Path("build/episode2/test-renders")
    tiles = []
    for name in GROUPS[group]:
        path = frames_dir / f"{name}.png"
        if not path.is_file():
            continue
        with Image.open(path) as source:
            thumb = source.convert("RGB").resize((200, 355), Image.Resampling.LANCZOS)
        tiles.append((name, EXPECTED[name], thumb))

    if not tiles:
        print(f"::notice title=Episode 2 {group.lower()} review::No representative stills were available")
        return 0

    margin, label_h = 8, 18
    thumb_w, thumb_h = 200, 355
    columns = 3
    rows = (len(tiles) + columns - 1) // columns
    sheet = Image.new(
        "RGB",
        (columns * thumb_w + (columns + 1) * margin,
         rows * (thumb_h + label_h) + (rows + 1) * margin),
        (24, 28, 34),
    )
    draw = ImageDraw.Draw(sheet)
    for index, (name, frame, thumb) in enumerate(tiles):
        x = margin + (index % columns) * (thumb_w + margin)
        y = margin + (index // columns) * (thumb_h + label_h + margin)
        sheet.paste(thumb, (x, y))
        draw.text((x, y + thumb_h + 3), f"{LABELS[name]} · {frame}", fill=(240, 242, 246))

    encoded = ""
    for quality in (28, 22, 16, 12):
        output = io.BytesIO()
        sheet.save(output, format="JPEG", quality=quality, optimize=True)
        encoded = base64.b64encode(output.getvalue()).decode("ascii")
        if len(encoded) <= 32000:
            break
    if len(encoded) > 32000:
        print(
            f"::warning title=Episode 2 {group.lower()} review::"
            f"Contact sheet exceeded the 32,000-character annotation guard ({len(encoded)} characters)"
        )
        return 0

    chunk_size = 4000
    chunks = [encoded[index:index + chunk_size] for index in range(0, len(encoded), chunk_size)]
    for index, chunk in enumerate(chunks, start=1):
        title = f"EP02_{group}_SHEET_PART_{index:02d}_OF_{len(chunks):02d}"
        print(f"::notice file=.github/workflows/episode-02-release.yml,line=1,title={title}::{chunk}")

    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary_path:
        with open(summary_path, "a", encoding="utf-8") as summary_file:
            summary_file.write(f"### Episode 2 {group.lower()} visual-review sheet (base64 JPEG)\n\n")
            summary_file.write("\n\n```text\n" + encoded + "\n```\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
