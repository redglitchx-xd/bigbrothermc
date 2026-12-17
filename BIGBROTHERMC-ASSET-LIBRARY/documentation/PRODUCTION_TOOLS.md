# Production tools

The source repository's tools were all written for Episode 1 (Cobblestone Generator). None were imported as general-purpose tools:

| Tool | Reason not imported |
|---|---|
| `sound.py` | Hard-codes Episode 1 cue times, speech cut points and mix paths. It could be adapted to a new project, but it would need a rewrite. |
| `scene.js`, `twilight.js`, `winter.js`, `walk.js`, `effects.js`, `models.js`, `reflection.js`, `captions.js`, `player.js` | Episode 1 scene code. Contains episode content and hard-coded timing. |
| `export.js`, `render.cjs`, `verify.cjs`, `server.cjs`, `index.html`, `style.css` | Browser render and validation path for Episode 1. |
| `package.json`, `package-lock.json`, `.github/workflows/film.yml` | Build chain for Episode 1. |

Tools in this library:

| Tool | Purpose | Dependencies |
|---|---|---|
| `scripts/verify_assets.py` | Checks each file against `ASSET_MANIFEST.sha256` and prints WAV headers. | Python 3 standard library |
| `scripts/build_manifest.py` | Regenerates the manifest after any change under `assets/`. | Python 3 standard library |

Notes on the tools the project used but did not include (also not in this library): Blender 4.2 (the `bpy` Python module, used for
the Episode 02 scene), FFmpeg (encoding), NumPy (audio synthesis).
