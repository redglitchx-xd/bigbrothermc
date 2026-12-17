# BIGBROTHERMC Asset Library

Reusable audio assets, production notes and checks extracted from the BIGBROTHERMC
fan-film project. This repository contains **no episode content**: no episode scripts,
renders, captions, story, dialogue or finished films.

> Unofficial fan project. Not affiliated with, endorsed by, or sponsored by Mojang or Microsoft.
> Minecraft names and related rights belong to their owners.

## What is here

| Path | Contents |
|---|---|
| `assets/voices/` | Four original mono WAV recordings (44.1 kHz, 16-bit), byte-identical to the source project. See `documentation/VOICE_INVENTORY.md`. |
| `assets/textures/` | Intentionally empty. Source textures are restricted; see `documentation/MISSING_ASSETS.md`. |
| `blender/` | Intentionally empty. No Blender assets were found in the source repository; see `documentation/MISSING_ASSETS.md`. |
| `tools/` | Notes on production tools. See `documentation/PRODUCTION_TOOLS.md`. |
| `scripts/` | `verify_assets.py` (checks hashes and WAV headers) and `build_manifest.py` (regenerates the hash manifest). Standard library only. |
| `documentation/` | Inventories, sources, missing items, build guide, and `ASSET_MANIFEST.sha256`. |
| `LICENSES/` | Licensing status and limits. Read before reuse. |

## Quick start

```bash
python3 scripts/verify_assets.py
```

Expected: four `ok` lines and four WAV header lines, exit code 0.

## Licensing in brief

No open license is granted for any file here. The voice recordings have no
documented license, so **do not reuse them** without the rights holder's permission.
See `LICENSES/README.md`.
