#!/usr/bin/env python3
"""Regenerate documentation/ASSET_MANIFEST.sha256 for every file under assets/."""
import hashlib, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent
lines = []
for p in sorted((ROOT / "assets").rglob("*")):
    if p.is_file() and p.name != ".gitkeep":
        lines.append(f"{hashlib.sha256(p.read_bytes()).hexdigest()}  {p.relative_to(ROOT).as_posix()}")
(ROOT / "documentation" / "ASSET_MANIFEST.sha256").write_text("\n".join(lines) + "\n")
print(f"wrote {len(lines)} entries")
