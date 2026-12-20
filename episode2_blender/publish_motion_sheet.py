#!/usr/bin/env python3
"""Publish a dense, time-ordered visual review sheet for one smoke-motion clip."""
from __future__ import annotations

import argparse
import base64
import io
import math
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
FPS = 60
SAMPLE_OFFSETS = tuple(range(0, 60, 5)) + (59,)
THUMB_SIZE = (110, 196)
ANNOTATION_CHUNK_SIZE = 4000
MAX_ENCODED_CHARS = 48000


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--clip", choices=tuple(CLIPS), required=True)
    parser.add_argument("--ffmpeg", default="ffmpeg")
    parser.add_argument("--part-start", type=int, default=1)
    parser.add_argument("--part-count", type=int, default=8)
    args = parser.parse_args()
    if args.part_start < 1:
        parser.error("--part-start must be at least 1")
    if not 1 <= args.part_count <= 8:
        parser.error("--part-count must be between 1 and 8")

    try:
        from PIL import Image, ImageDraw
    except ImportError as exc:
        raise SystemExit("Pillow is required to publish motion review sheets") from exc

    name = args.clip
    start_frame, end_frame = CLIPS[name]
    clip = Path("build/episode2/test-renders/clips") / f"{name}.mp4"
    if not clip.is_file():
        raise SystemExit(f"Required smoke-motion clip is missing: {clip}")

    with tempfile.TemporaryDirectory(prefix=f"episode2-{name}-review-") as temporary:
        temporary_path = Path(temporary)
        frame_pattern = str(temporary_path / "sample-%02d.png")
        selected_frames = "+".join(f"eq(n\\,{offset})" for offset in SAMPLE_OFFSETS)
        selection = f"select={selected_frames},scale={THUMB_SIZE[0]}:{THUMB_SIZE[1]}"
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
                    str(len(SAMPLE_OFFSETS)),
                    frame_pattern,
                ],
                check=True,
                capture_output=True,
                text=True,
            )
        except (OSError, subprocess.CalledProcessError) as exc:
            detail = getattr(exc, "stderr", "") or str(exc)
            raise SystemExit(f"{name} sample extraction failed: {detail[-1600:]}") from exc

        samples = sorted(temporary_path.glob("sample-*.png"))
        if len(samples) != len(SAMPLE_OFFSETS):
            raise SystemExit(
                f"{name} yielded {len(samples)} sample frames; "
                f"expected {len(SAMPLE_OFFSETS)}"
            )

        tiles = []
        for path, offset in zip(samples, SAMPLE_OFFSETS):
            with Image.open(path) as source:
                thumb = source.convert("RGB")
            tiles.append((start_frame + offset, offset, thumb))

    margin, label_h = 8, 20
    thumb_w, thumb_h = THUMB_SIZE
    columns = 3
    rows = math.ceil(len(tiles) / columns)
    sheet = Image.new(
        "RGB",
        (
            columns * thumb_w + (columns + 1) * margin,
            rows * (thumb_h + label_h) + (rows + 1) * margin,
        ),
        (24, 28, 34),
    )
    draw = ImageDraw.Draw(sheet)
    for index, (frame_number, offset, thumb) in enumerate(tiles):
        x = margin + (index % columns) * (thumb_w + margin)
        y = margin + (index // columns) * (thumb_h + label_h + margin)
        sheet.paste(thumb, (x, y))
        draw.text(
            (x, y + thumb_h + 3),
            f"{frame_number}f | {offset / FPS:.2f}s",
            fill=(240, 242, 246),
        )

    encoded = ""
    for quality in (28, 22, 16, 12, 8, 6):
        output = io.BytesIO()
        sheet.save(output, format="JPEG", quality=quality, optimize=True)
        encoded = base64.b64encode(output.getvalue()).decode("ascii")
        if len(encoded) <= MAX_ENCODED_CHARS:
            break
    if len(encoded) > MAX_ENCODED_CHARS:
        raise SystemExit(
            f"{name} review sheet exceeded the {MAX_ENCODED_CHARS}-character "
            f"annotation guard ({len(encoded)} characters)"
        )

    chunks = [
        encoded[index:index + ANNOTATION_CHUNK_SIZE]
        for index in range(0, len(encoded), ANNOTATION_CHUNK_SIZE)
    ]
    clip_tag = name.upper().replace("-", "_")
    part_end = min(len(chunks), args.part_start + args.part_count - 1)
    for index in range(args.part_start, part_end + 1):
        chunk = chunks[index - 1]
        title = f"EP02_MOTION_{clip_tag}_SEQUENCE_PART_{index:02d}_OF_{len(chunks):02d}"
        print(
            f"::notice file=.github/workflows/episode-02-release.yml,line=1,"
            f"title={title}::{chunk}"
        )

    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary_path and args.part_start == 1:
        with open(summary_path, "a", encoding="utf-8") as summary_file:
            summary_file.write(
                f"### Episode 2 {name} motion review\n\n"
                f"- Source frames: {start_frame}–{end_frame} at {FPS} fps.\n"
                f"- Sequence sheet: {len(SAMPLE_OFFSETS)} time-ordered samples, "
                f"from 0.00 s through {SAMPLE_OFFSETS[-1] / FPS:.2f} s.\n"
                f"- Image chunks are published as check-run annotations for visual review.\n\n"
            )
    if part_end >= args.part_start:
        print(
            f"Published parts {args.part_start}-{part_end} of {len(chunks)} for {name}; "
            f"the complete sheet contains {len(SAMPLE_OFFSETS)} time-ordered frames "
            f"({len(encoded)} base64 characters)."
        )
    else:
        print(
            f"No motion-review parts {args.part_start}-{args.part_start + args.part_count - 1} "
            f"are needed for {name}; the complete sheet has {len(chunks)} parts."
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
