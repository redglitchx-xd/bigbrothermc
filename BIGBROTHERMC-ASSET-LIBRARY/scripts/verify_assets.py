#!/usr/bin/env python3
"""Verify the asset library: SHA-256 against documentation/ASSET_MANIFEST.sha256
and basic WAV header checks. Standard library only.
Usage: python3 scripts/verify_assets.py   (run from the repository root)"""
import hashlib, pathlib, sys, wave

ROOT = pathlib.Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "documentation" / "ASSET_MANIFEST.sha256"
ok = True

for line in MANIFEST.read_text().splitlines():
    if not line.strip():
        continue
    digest, rel = line.split(maxsplit=1)
    p = ROOT / rel
    if not p.exists():
        print("MISSING", rel); ok = False; continue
    if hashlib.sha256(p.read_bytes()).hexdigest() != digest:
        print("HASH MISMATCH", rel); ok = False
    else:
        print("ok  ", rel)

for wav in sorted((ROOT / "assets" / "voices").glob("*.wav")):
    with wave.open(str(wav)) as w:
        info = (w.getnchannels(), w.getframerate(), w.getsampwidth() * 8,
                round(w.getnframes() / w.getframerate(), 2))
    print(f"wav {wav.name}: channels={info[0]} rate={info[1]} bits={info[2]} seconds={info[3]}")

sys.exit(0 if ok else 1)
