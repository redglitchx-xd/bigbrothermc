"""Validate and collect one complete, ordered set of CPU review-proxy segments."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
from pathlib import Path
import shutil
import sys

from plan_review_proxy_ranges import build_ranges
from render_review_proxy_cpu import (
    DEFAULT_MASTER,
    PROFILE,
    _same_identity,
    sha256_file,
    verify_segment,
)


def fail(message: str) -> None:
    raise SystemExit(message)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--artifact-root", type=Path, required=True,
                        help="download-artifact extraction directory")
    parser.add_argument("--output-dir", type=Path, required=True,
                        help="destination for numbered segments and concat list")
    parser.add_argument("--master", type=Path, default=DEFAULT_MASTER)
    parser.add_argument("--source-sha", required=True)
    parser.add_argument("--run-id", required=True)
    args = parser.parse_args()

    artifact_root = args.artifact_root.expanduser().resolve()
    output_dir = args.output_dir.expanduser().resolve()
    master_path = args.master.expanduser().resolve()
    if not artifact_root.is_dir():
        fail(f"Shard artifact extraction directory is missing: {artifact_root}")
    if not master_path.is_file():
        fail(f"Review master is missing: {master_path}")
    output_dir.mkdir(parents=True, exist_ok=True)
    master_sha = sha256_file(master_path)
    manifests = []
    for path in artifact_root.rglob("shard-manifest.json"):
        try:
            manifest = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if isinstance(manifest, dict):
            manifests.append((path.parent, manifest))

    ranges = build_ranges()
    selected: list[dict] = []
    concat_lines: list[str] = []
    total_frames = 0
    for ordinal, item in enumerate(ranges):
        start, end = int(item["start"]), int(item["end"])
        identity = {
            "schema_version": 1,
            "source_sha": args.source_sha,
            "master_sha256": master_sha,
            "profile": PROFILE,
            "range": {"id": item["id"], "start": start, "end": end,
                      "frames": end - start + 1},
        }
        candidates = []
        for folder, manifest in manifests:
            if (manifest.get("run_id") != args.run_id
                    or manifest.get("status") != "complete"
                    or not _same_identity(manifest, identity)):
                continue
            metadata = manifest.get("segment")
            if not isinstance(metadata, dict):
                continue
            filename = metadata.get("file")
            if not isinstance(filename, str) or Path(filename).name != filename:
                continue
            source = folder / filename
            try:
                if (not source.is_file()
                        or source.stat().st_size != int(metadata.get("bytes", -1))
                        or sha256_file(source) != metadata.get("sha256")):
                    continue
                media = verify_segment(source, end - start + 1)
            except (OSError, ValueError, SystemExit):
                continue
            try:
                attempt = int(manifest.get("run_attempt", 0))
            except (TypeError, ValueError):
                attempt = 0
            candidates.append((attempt, str(manifest.get("updated_utc", "")),
                               source, manifest, media))

        if not candidates:
            fail(f"No verified completed artifact found for frame range {start}-{end} "
                 f"(range id {item['id']}); found {len(manifests)} shard manifests.")
        candidates.sort(key=lambda candidate: (candidate[0], candidate[1]), reverse=True)
        attempt, _, source, manifest, media = candidates[0]
        target = output_dir / f"segment_{ordinal:03d}.mp4"
        shutil.copy2(source, target)
        target_sha = sha256_file(target)
        if target_sha != manifest["segment"]["sha256"]:
            fail(f"Copied segment hash changed for range {item['id']}.")
        # The concat demuxer can safely read the fixed, quote-free runner temp path.
        if "'" in str(target):
            fail("Unexpected quote in temporary segment path; refusing unsafe concat list.")
        concat_lines.append(f"file '{target}'")
        total_frames += end - start + 1
        selected.append({
            "range": item,
            "artifact_run_id": manifest.get("run_id"),
            "artifact_attempt": attempt,
            "segment": str(target),
            "segment_bytes": target.stat().st_size,
            "segment_sha256": target_sha,
            "verified_media": media,
        })
        print(f"COLLECTED {item['id']} ({end - start + 1} frames), "
              f"attempt {attempt}, {target.stat().st_size} bytes.", flush=True)

    if total_frames != 12_600 or len(selected) != 105:
        fail(f"Shard coverage is {total_frames} frames / {len(selected)} ranges; "
             "expected 12600 frames / 105 ranges.")
    concat_path = output_dir / "segments.txt"
    concat_path.write_text("\n".join(concat_lines) + "\n", encoding="utf-8")
    report = {
        "status": "PASS: all CPU-sharded review-proxy ranges are present and verified",
        "kind": "review-only; not the final episode",
        "run_id": args.run_id,
        "source_sha": args.source_sha,
        "master_sha256": master_sha,
        "resolution": [540, 960],
        "fps": 60,
        "frames": total_frames,
        "program_seconds": 210.0,
        "cycles_samples": 8,
        "denoising": True,
        "cycles_device": "CPU",
        "range_count": len(selected),
        "ranges": selected,
        "concat_list": str(concat_path),
        "collected_utc": datetime.now(timezone.utc).isoformat(),
        "readiness_flags_changed": False,
        "final_render_started": False,
        "human_review": "required; proxy is not final approval",
    }
    (output_dir / "shard-collection-report.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8",
    )
    print(f"PASS: {len(selected)} contiguous ranges cover frames 1–12600 "
          f"({total_frames} frames, 210.0 seconds).", flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
