"""Fast, no-render checks for the CPU-sharded review-proxy plan and safeguards."""
from __future__ import annotations

import sys
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "blender"))

from plan_review_proxy_ranges import build_ranges  # noqa: E402
from render_review_proxy_cpu import PROFILE, _same_identity, _validate_shard  # noqa: E402


def main() -> int:
    ranges = build_ranges()
    assert len(ranges) == 105
    assert ranges[0] == {"id": "00001-00120", "start": 1, "end": 120}
    assert ranges[-1] == {"id": "12481-12600", "start": 12481, "end": 12600}
    assert sum(int(item["end"]) - int(item["start"]) + 1 for item in ranges) == 12_600
    assert all(int(left["end"]) + 1 == int(right["start"])
               for left, right in zip(ranges, ranges[1:]))

    assert PROFILE["resolution"] == [540, 960]
    assert PROFILE["fps"] == 60
    assert PROFILE["total_frames"] == 12_600
    assert PROFILE["cycles_samples"] == 8
    assert PROFILE["denoising"] is True
    assert PROFILE["cycles_device"] == "CPU"

    _validate_shard(1, 120, "00001-00120")
    _validate_shard(12481, 12600, "12481-12600")
    for args in ((0, 120, "00000-00120"),
                 (1, 121, "00001-00120"),
                 (12600, 12601, "12600-12601")):
        try:
            _validate_shard(*args)
        except SystemExit:
            pass
        else:
            raise AssertionError(f"Invalid shard was accepted: {args!r}")

    left = {"schema_version": 1, "source_sha": "abc", "profile": PROFILE,
            "range": {"start": 1, "end": 120}}
    assert _same_identity(left, dict(left))
    assert not _same_identity(left, {**left, "source_sha": "different"})
    print("PASS: 105 non-overlapping ranges cover frames 1–12600; "
          "proxy profile, CPU-only mode, and resume identity checks are locked.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
