"""Emit the fixed, complete 12,600-frame review-proxy shard matrix.

This planner is standard-library-only so the workflow can generate its matrix
before installing Blender. Ranges are inclusive, contiguous, non-overlapping,
and deliberately independent so failed ranges can be rerun or resumed.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

FIRST_FRAME = 1
LAST_FRAME = 12_600
FRAMES_PER_SHARD = 120


def build_ranges(
    first: int = FIRST_FRAME,
    last: int = LAST_FRAME,
    frames_per_shard: int = FRAMES_PER_SHARD,
) -> list[dict[str, int | str]]:
    if first != FIRST_FRAME or last != LAST_FRAME:
        raise ValueError("The approved review proxy covers exactly frames 1–12600.")
    if frames_per_shard < 1 or frames_per_shard > 600:
        raise ValueError("frames_per_shard must be between 1 and 600.")

    ranges: list[dict[str, int | str]] = []
    start = first
    while start <= last:
        end = min(last, start + frames_per_shard - 1)
        ranges.append({
            "id": f"{start:05d}-{end:05d}",
            "start": start,
            "end": end,
        })
        start = end + 1

    # Defend the workflow against accidental gaps, overlap, or a truncated matrix.
    expected = first
    for item in ranges:
        if item["start"] != expected or item["end"] < item["start"]:
            raise AssertionError(f"Invalid frame coverage at {item!r}.")
        expected = int(item["end"]) + 1
    if expected != last + 1:
        raise AssertionError(f"Matrix ends at frame {expected - 1}, expected {last}.")
    return ranges


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--frames-per-shard", type=int, default=FRAMES_PER_SHARD)
    parser.add_argument("--output", type=Path, required=True,
                        help="JSON path consumed by the Actions matrix job")
    parser.add_argument("--github-output", type=Path,
                        help="optional GITHUB_OUTPUT file to append a 'ranges=' value")
    args = parser.parse_args()

    ranges = build_ranges(frames_per_shard=args.frames_per_shard)
    payload = json.dumps(ranges, separators=(",", ":"))
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(ranges, indent=2) + "\n", encoding="utf-8")
    if args.github_output:
        with args.github_output.open("a", encoding="utf-8") as output:
            output.write(f"ranges={payload}\n")
            output.write(f"range_count={len(ranges)}\n")
    print(f"Planned {len(ranges)} ranges: {FIRST_FRAME}–{LAST_FRAME}, "
          f"{FRAMES_PER_SHARD} frames/range (last range may be shorter).")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
