# BIGBROTHERMC Episode 02 — Blender picture-master source

This is a new Episode 02 Blender production kept separate from the repository's Episode 1 Three.js film. It follows the attached master brief's eight-scene story, Steve first-person POV, Minecraft winter look, unchanged Herobrine white-eye design, distinct lake-corruption cue, shelter sequence and unexplained-noise cliffhanger.

## Scope and approval status

- **Picture:** intended as a silent, 1080×1920, native 60 fps H.264 MP4 with English captions burned in, plus a sidecar `captions.srt`.
- **Audio:** deliberately absent. The user will add audio later; no voices, music or effects are synthesized here.
- **Dialogue/captions:** `captions.srt` and `dialogue-cues.csv` are **unapproved drafts**, not a transcript. Review `CAPTIONS_DRAFT.md`; retime and approve against the final audio before posting.
- **Runtime:** the storyboard's 210 seconds / 12,600 frames is a working editorial choice, not a duration specified in the master prompt. The master calls for all eight scenes and says to choose runtime from the complete story. Revise the complete timing consistently if the dialogue/storyboard changes.
- **Render status:** this checkout currently has source scripts, not a generated `.blend`, rendered test frames, MP4, or ZIP. Static checks do not prove that Blender can import the scene or that the shots look correct. The sandbox's `bpy` wheel could not import because required system X11/OpenGL libraries are absent; no render is claimed.

## Reproducible build

The Blender builder uses real meshes, classic skin UVs, packed Episode 1 texture atlases, Cycles CPU materials, lights, camera animation and keyframes. It packs loaded images into the `.blend`; `asset-manifest.json` identifies the source textures and their usage. The scene is organized into named collections. `preflight.py` runs dependency-free timing, cue, storyboard and texture checks before Blender starts.

On Python 3.11 with the shared Blender runtime libraries, system `ffmpeg`/`ffprobe`, and their H.264 encoder installed:

```sh
python -m pip install -r episode2_blender/requirements.txt
python episode2_blender/preflight.py
EP02_OUTPUT_DIR=build/episode2 python episode2_blender/build_episode.py \
  --output build/episode2/episode-02-silent.blend --samples 8
```

Render six representative full-resolution stills plus six silent, one-second motion-test clips at 540×960, and collect an actual scene benchmark with:

```sh
python episode2_blender/benchmark_render.py \
  --blend build/episode2/episode-02-silent.blend \
  --output-dir build/episode2/test-renders \
  --report build/episode2/render-benchmark.json --samples 8
python episode2_blender/audit_render_tests.py \
  --frames build/episode2/test-renders \
  --report build/episode2/render-test-report.json \
  --contact-sheet build/episode2/test-renders/contact-sheet.png
```

The benchmark records the actual six still render times. A projection is only an estimate; the CI full-render gate refuses a release render if its measured projection exceeds the available runner budget. The image metric checks detect missing/blank outputs, but **they do not replace visual review** of the actual frames, lake reflection, animation, caption legibility or continuity.

`render_chunk.py` renders an inclusive frame range from the saved `.blend` to a silent H.264 MP4 fragment. The Actions workflow renders seven contiguous 1,800-frame chunks in parallel, reassembles them, checks frame count/rate/size/audio and near-black intervals, then makes and CRC-checks the delivery ZIP. A failed render or verification does not upload the ZIP. Logs and representative frames are retained as workflow artifacts even if a later stage fails.

## GitHub Actions

`.github/workflows/episode-02-release.yml` runs a **smoke build and representative render checks when Episode 02 sources change on a pushed branch**, and a **full CPU render/package on a published GitHub release tagged `episode-02-silent-*`**. It checks out the release tag, builds and benchmarks the project, runs the representative test renders, and only then starts the CPU chunk render if the budget gate passes. After technical verification it uploads `episode-02-delivery.zip` to that same release without clobbering an existing asset; publish a new tagged release for a revised version. `workflow_dispatch` supports a smoke run (default) and a full run; a manually requested full run must target an existing `episode-02-silent-*` release tag. The release and manual triggers become available after this workflow is merged to the repository's default branch.

This workflow file is not proof of a successful render. No release was created and no CI render has completed in this checkout.

## Package contents

When the release render passes, the ZIP contains the silent captioned MP4, the editable packed `.blend`, draft caption/SRT cue files, storyboard, validation and render reports, scripts, asset manifest, representative test stills and short motion clips, and the exact source textures needed to rebuild the scene from the ZIP's preserved folder layout.

The technical report deliberately records that automated checks do not approve dialogue or visually sign off on the episode. Watch the complete output and compare the draft captions with the final user-provided audio before posting.
