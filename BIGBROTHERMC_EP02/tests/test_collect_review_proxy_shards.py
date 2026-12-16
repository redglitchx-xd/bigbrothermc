"""No-render regression tests for shard artifact collection and diagnostics."""
from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from io import StringIO
from pathlib import Path
from unittest import mock

PROJECT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PROJECT / "blender"))

import collect_review_proxy_shards as collector  # noqa: E402
from plan_review_proxy_ranges import build_ranges  # noqa: E402
from render_review_proxy_cpu import PROFILE, sha256_file  # noqa: E402


class CollectReviewProxyShardsTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temporary = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary.name)
        self.artifact_root = self.root / "artifacts"
        self.output_dir = self.root / "collected"
        self.master = self.root / "master.blend"
        self.artifact_root.mkdir()
        self.master.write_bytes(b"test-only master placeholder")
        self.source_sha = "a" * 40
        self.run_id = "49840108269"

    def tearDown(self) -> None:
        self.temporary.cleanup()

    def write_artifacts(self, *, run_id: str | None = None,
                        source_sha: str | None = None,
                        only_first_range: bool = False) -> None:
        actual_run_id = run_id or self.run_id
        actual_source_sha = source_sha or self.source_sha
        ranges = build_ranges()
        for index, item in enumerate(ranges):
            if only_first_range and index > 0:
                break
            folder = self.artifact_root / f"episode-02-review-shard-{item['id']}"
            folder.mkdir()
            segment = folder / "segment.mp4"
            segment.write_bytes(f"test segment {item['id']}".encode())
            start, end = int(item["start"]), int(item["end"])
            manifest = {
                "schema_version": 1,
                "source_sha": actual_source_sha,
                "master_sha256": sha256_file(self.master),
                "profile": PROFILE,
                "range": {
                    "id": item["id"],
                    "start": start,
                    "end": end,
                    "frames": end - start + 1,
                },
                "status": "complete",
                "run_id": actual_run_id,
                "run_attempt": 1,
                "updated_utc": "2026-12-16T18:00:00+00:00",
                "segment": {
                    "file": segment.name,
                    "bytes": segment.stat().st_size,
                    "sha256": sha256_file(segment),
                },
            }
            (folder / "shard-manifest.json").write_text(
                json.dumps(manifest), encoding="utf-8",
            )

    def run_collector(self) -> int:
        argv = [
            "collect_review_proxy_shards.py",
            "--artifact-root", str(self.artifact_root),
            "--output-dir", str(self.output_dir),
            "--master", str(self.master),
            "--source-sha", self.source_sha,
            "--run-id", self.run_id,
        ]
        # Keep expected fail() output from becoming GitHub workflow annotations.
        with (
            mock.patch.object(sys, "argv", argv),
            mock.patch.object(
                collector, "verify_segment",
                side_effect=lambda path, frames: {"frames": frames},
            ),
            mock.patch.dict(os.environ, {"GITHUB_STEP_SUMMARY": ""}),
            mock.patch("sys.stdout", new=StringIO()),
            mock.patch("sys.stderr", new=StringIO()),
        ):
            return collector.main()

    def test_collects_exact_ordered_frame_coverage(self) -> None:
        self.write_artifacts()
        self.assertEqual(self.run_collector(), 0)
        report = json.loads(
            (self.output_dir / "shard-collection-report.json").read_text()
        )
        self.assertEqual(report["range_count"], 105)
        self.assertEqual(report["frames"], 12_600)
        self.assertEqual(report["ranges"][0]["range"]["id"], "00001-00120")
        self.assertEqual(report["ranges"][-1]["range"]["id"], "12481-12600")
        lines = (self.output_dir / "segments.txt").read_text().splitlines()
        self.assertEqual(len(lines), 105)
        self.assertIn("segment_000.mp4'", lines[0])
        self.assertIn("segment_104.mp4'", lines[-1])

    def test_reports_identity_mismatch_in_failure_diagnostics(self) -> None:
        self.write_artifacts(source_sha="b" * 40, only_first_range=True)
        with self.assertRaises(SystemExit) as raised:
            self.run_collector()
        self.assertIn("identity_mismatch", str(raised.exception))
        diagnostic = json.loads(
            (self.output_dir / "shard-collection-diagnostics.json").read_text()
        )
        self.assertEqual(diagnostic["range"]["id"], "00001-00120")
        self.assertEqual(diagnostic["rejection_counts"], {"identity_mismatch": 1})
        self.assertEqual(
            diagnostic["rejection_examples"][0]["mismatched_identity_fields"]["source_sha"],
            {"expected": self.source_sha, "actual": "b" * 40},
        )

    def test_reports_run_id_mismatch_in_failure_diagnostics(self) -> None:
        self.write_artifacts(run_id="different-run", only_first_range=True)
        with self.assertRaises(SystemExit) as raised:
            self.run_collector()
        self.assertIn("run_id_mismatch", str(raised.exception))
        diagnostic = json.loads(
            (self.output_dir / "shard-collection-diagnostics.json").read_text()
        )
        self.assertEqual(diagnostic["rejection_counts"], {"run_id_mismatch": 1})


if __name__ == "__main__":
    unittest.main(verbosity=2)
