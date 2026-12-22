#!/usr/bin/env python3
"""Publish one original-size Episode 2 rendered still through CI annotations."""
from __future__ import annotations

import argparse
import base64
import io
from pathlib import Path

FRAMES = {
    "forest": 720,
    "forest-transition": 2581,
    "lake-reflection": 3300,
    "storm": 5200,
    "storm-dialogue": 5580,
    "shelter-build": 6600,
    "doorway-reaction": 8820,
    "santa-hat": 9361,
    "bed-rest": 10860,
    "interior-conversation": 11100,
    "cliffhanger": 12180,
    "cliffhanger-hold": 12450,
}
CHUNK_SIZE = 4000
MAX_ENCODED_CHARS = 160_000
MAX_PARTS_PER_STEP = 8


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--name", choices=tuple(FRAMES), required=True)
    parser.add_argument("--frames-dir", type=Path, default=Path("build/episode2/test-renders"))
    parser.add_argument("--part-start", type=int, default=1, help="1-based first annotation chunk to publish")
    parser.add_argument("--part-count", type=int, default=MAX_PARTS_PER_STEP, help="Maximum chunks in this step")
    args = parser.parse_args()
    if args.part_start < 1 or not 1 <= args.part_count <= MAX_PARTS_PER_STEP:
        parser.error(f"--part-start must be positive and --part-count must be between 1 and {MAX_PARTS_PER_STEP}")

    try:
        from PIL import Image
    except ImportError:
        print(f"::warning title=Episode 2 still review::{args.name}: Pillow is unavailable")
        return 0

    path = args.frames_dir / f"{args.name}.png"
    if not path.is_file():
        print(f"::notice title=Episode 2 original still review::{args.name} frame {FRAMES[args.name]} was not rendered")
        return 0

    with Image.open(path) as source:
        image = source.convert("RGB")
        dimensions = image.size
        encoded = ""
        quality_used = None
        for quality in (84, 78, 72, 66, 60, 56, 52, 48, 44, 40):
            output = io.BytesIO()
            image.save(output, format="JPEG", quality=quality, subsampling=0, optimize=True)
            encoded = base64.b64encode(output.getvalue()).decode("ascii")
            quality_used = quality
            if len(encoded) <= MAX_ENCODED_CHARS:
                break

    if len(encoded) > MAX_ENCODED_CHARS:
        print(
            f"::warning title=Episode 2 original still review::{args.name} frame "
            f"{FRAMES[args.name]} exceeds the {MAX_ENCODED_CHARS:,}-character encoding limit ({len(encoded)} characters)"
        )
        return 0

    chunks = [encoded[index:index + CHUNK_SIZE] for index in range(0, len(encoded), CHUNK_SIZE)]
    first = args.part_start - 1
    selected = chunks[first:first + args.part_count]
    if not selected:
        return 0

    for offset, chunk in enumerate(selected, start=args.part_start):
        title = f"EP02_ORIGINAL_{args.name.upper().replace('-', '_')}_PART_{offset:02d}_OF_{len(chunks):02d}"
        print(
            "::notice file=.github/workflows/episode-02-release.yml,line=1,"
            f"title={title}::{chunk}"
        )

    if first + len(selected) == len(chunks):
        print(
            f"::notice title=Episode 2 original still::{args.name} frame {FRAMES[args.name]} "
            f"({dimensions[0]}x{dimensions[1]} px, JPEG quality {quality_used}, {len(chunks)} parts)"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
