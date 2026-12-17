# Build guide

This library has no build step.

1. Clone the repository.
2. Run `python3 scripts/verify_assets.py` from the repository root. It must exit 0.
3. To add or change a file under `assets/`, run `python3 scripts/build_manifest.py`, then verify again.
4. Do not commit large media without checking the size limit. GitHub rejects files over 100 MB. Git LFS is not
   used here. No file in this library is near that limit.

To use the voices in another project, copy the WAVs and keep the hashes intact. Do not re-encode them. Check
`LICENSES/README.md` first.
