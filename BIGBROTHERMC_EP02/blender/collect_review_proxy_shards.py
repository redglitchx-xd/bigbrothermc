"""Validate and collect one complete, ordered set of CPU review-proxy segments."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import shutil
import sys

from plan_review_proxy_ranges import build_ranges
from render_review_proxy_cpu import (
    DEFAULT_MASTER,
    PROFILE,
    sha256_file,
    verify_segment,
)


def fail(message: str, *, details: dict | None = None,
         diagnostic_path: Path | None = None) -> None:
    """Fail loudly and preserve concise diagnostics in the Actions annotation."""
    message = " ".join(str(message).split())
    escaped = (message.replace("%", "%25").replace("\r", "%0D")
               .replace("\n", "%0A"))
    print(f"::error title=Review proxy shard collection failed::{escaped}",
          flush=True)
    if details is not None:
        payload = {"error": message, **details}
        text = json.dumps(payload, indent=2, sort_keys=True) + "\n"
        if diagnostic_path is not None:
            try:
                diagnostic_path.parent.mkdir(parents=True, exist_ok=True)
                diagnostic_path.write_text(text, encoding="utf-8")
            except OSError as exc:
                print(f"Could not write collector diagnostics: {exc}",
                      file=sys.stderr, flush=True)
        print(text, file=sys.stderr, flush=True)
        summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
        if summary_path:
            try:
                with Path(summary_path).open("a", encoding="utf-8") as summary:
                    summary.write("\n### Review-proxy shard collector diagnostics\n\n")
                    summary.write("```json\n")
                    summary.write(text)
                    summary.write("```\n")
            except OSError as exc:
                print(f"Could not append collector diagnostics to step summary: {exc}",
                      file=sys.stderr, flush=True)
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
        matching = [
            (folder, manifest) for folder, manifest in manifests
            if isinstance(manifest.get("range"), dict)
            and manifest["range"].get("id") == item["id"]
        ]
        rejection_counts: dict[str, int] = {}
        rejection_examples: list[dict] = []

        def reject(folder: Path, manifest: dict, reason: str,
                   extra: dict | None = None) -> None:
            rejection_counts[reason] = rejection_counts.get(reason, 0) + 1
            if len(rejection_examples) < 8:
                example = {
                    "artifact_directory": folder.name,
                    "reason": reason,
                    "run_id": manifest.get("run_id"),
                    "status": manifest.get("status"),
                    "source_sha": manifest.get("source_sha"),
                    "master_sha256": manifest.get("master_sha256"),
                }
                if extra:
                    example.update(extra)
                rejection_examples.append(example)

        candidates = []
        for folder, manifest in matching:
            if manifest.get("run_id") != args.run_id:
                reject(folder, manifest, "run_id_mismatch",
                       {"expected_run_id": args.run_id})
                continue
            if manifest.get("status") != "complete":
                reject(folder, manifest, "manifest_not_complete")
                continue
            mismatches = {
                key: {"expected": value, "actual": manifest.get(key)}
                for key, value in identity.items()
                if manifest.get(key) != value
            }
            if mismatches:
                reject(folder, manifest, "identity_mismatch",
                       {"mismatched_identity_fields": mismatches})
                continue

            metadata = manifest.get("segment")
            if not isinstance(metadata, dict):
                reject(folder, manifest, "missing_segment_metadata")
                continue
            filename = metadata.get("file")
            if not isinstance(filename, str) or Path(filename).name != filename:
                reject(folder, manifest, "invalid_segment_filename",
                       {"filename": filename})
                continue
            source = folder / filename
            if not source.is_file():
                reject(folder, manifest, "segment_file_missing",
                       {"filename": filename})
                continue
            try:
                actual_bytes = source.stat().st_size
                expected_bytes = int(metadata.get("bytes", -1))
            except (OSError, TypeError, ValueError) as exc:
                reject(folder, manifest, "invalid_segment_size_metadata",
                       {"error": str(exc)})
                continue
            if actual_bytes != expected_bytes:
                reject(folder, manifest, "segment_size_mismatch",
                       {"expected_bytes": expected_bytes,
                        "actual_bytes": actual_bytes})
                continue
            actual_sha = sha256_file(source)
            if actual_sha != metadata.get("sha256"):
                reject(folder, manifest, "segment_hash_mismatch",
                       {"expected_sha256": metadata.get("sha256"),
                        "actual_sha256": actual_sha})
                continue
            try:
                media = verify_segment(source, end - start + 1)
            except (OSError, ValueError, SystemExit) as exc:
                reject(folder, manifest, "segment_media_verification_failed",
                       {"error": str(exc)})
                continue
            try:
                attempt = int(manifest.get("run_attempt", 0))
            except (TypeError, ValueError):
                attempt = 0
            candidates.append((attempt, str(manifest.get("updated_utc", "")),
                               source, manifest, media))

        if not candidates:
            reasons = json.dumps(rejection_counts, sort_keys=True)
            fail(
                f"No verified segment for {item['id']} in run {args.run_id}; "
                f"{len(matching)} manifests match the range id; rejections={reasons}.",
                details={
                    "range": item,
                    "expected_run_id": args.run_id,
                    "expected_identity": identity,
                    "manifest_count": len(manifests),
                    "matching_range_manifest_count": len(matching),
                    "rejection_counts": rejection_counts,
                    "rejection_examples": rejection_examples,
                },
                diagnostic_path=output_dir / "shard-collection-diagnostics.json",
            )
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
