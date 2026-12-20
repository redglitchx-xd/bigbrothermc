# BIGBROTHERMC Episode 02 — Blender picture-master source

This is a new Episode 02 Blender production kept separate from the repository's Episode 1 Three.js film. It follows the attached master brief's eight-scene story, Steve first-person POV, Minecraft winter look, unchanged Herobrine white-eye design, distinct lake-corruption cue, shelter sequence and unexplained-noise cliffhanger.

## Scope and approval status

- **Picture:** intended as a silent, 1080×1920, native 60 fps H.264 MP4 with English captions burned in, plus a sidecar `captions.srt`.
- **Audio:** deliberately absent. The user will add audio later; no voices, music or effects are synthesized here.
- **Dialogue/captions:** `captions.srt` and `dialogue-cues.csv` are **unapproved drafts**, not a transcript. Review `CAPTIONS_DRAFT.md`; retime and approve against the final audio before posting.
- **Runtime:** the current 210 seconds / 12,600 frames is a provisional editorial timing derived from all eight storyboard scenes (25+25+25+25+45+30+25+10 seconds), not an assumed duration from the master prompt. The 31 unapproved caption windows total 53.866 seconds; 156.134 seconds remain for movement, building, reactions and suspense holds. `preflight.py` reports those totals. Re-time the complete cut against the approved dialogue and final audio before calling the runtime final.
- **Render status:** the local checkout keeps generated files out of Git. Preview run [`50595635056`](https://github.com/redglitchx-xd/bigbrothermc/actions/runs/50595635056) was rejected: foliage texture stretched into stripes; Herobrine was cropped on the shelter approach; the lying pose intersected the pillow/mattress; dialogue overlapped the actor; and the opening title persisted later in the film. Smoke run [`50620817304`](https://github.com/redglitchx-xd/bigbrothermc/actions/runs/50620817304) passed technical checks, but its contact-sheet annotations were truncated before all panels could be recovered. Latest smoke run [`50662839390`](https://github.com/redglitchx-xd/bigbrothermc/actions/runs/50662839390) passed and surfaced ten full-resolution representative stills plus six one-second silent clips as 13-frame motion-review sheets through check annotations. This is not the complete 210-second preview; human review of the full cut and approval of the draft captions are still required. No 1080×1920 full master or delivery ZIP has been produced. GitHub's external artifact blob is not directly reachable from this sandbox, so review images are surfaced through CI check annotations.
- **Episode 1 comparison and review:** Episode 1's winter forest has readable, block-scale foliage texture and more intentional framing. The current source adds deterministic spruce crown profiles, branch tips and per-bough UV phase; recenters/pulls back the 00:43 forest follow and 02:14 doorway; seats and straightens Herobrine's original textured hat; and uses a raised, pulled-back view of the complete 03:09 bed pose. Captions remain lower, the title has explicit visibility keys, and Episode 1 is untouched. The latest smoke pass confirms those representative frames render, but a complete preview and human approval are still pending; no final visual sign-off is claimed.

## Reproducible build

The Blender builder uses real meshes, classic skin UVs, packed Episode 1 texture atlases, Cycles CPU materials, lights, camera animation and keyframes. It packs loaded images into the `.blend`; `asset-manifest.json` identifies the source textures and their usage. The scene is organized into named collections. `preflight.py` runs dependency-free timing, cue, storyboard and texture checks before Blender starts.

On Python 3.11 with the shared Blender runtime libraries, system `ffmpeg`/`ffprobe`, and their H.264 encoder installed:

```sh
python -m pip install -r episode2_blender/requirements.txt
python episode2_blender/preflight.py
EP02_OUTPUT_DIR=build/episode2 python episode2_blender/build_episode.py \
  --output build/episode2/episode-02-silent.blend --samples 8
```

Render ten representative full-resolution stills plus six silent, one-second motion-test clips at 540×960, and collect an actual scene benchmark with:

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

The still set targets the opening forest, the 00:43 forest/camp transition, lake reflection, storm, shelter build, 02:14 doorway reaction, 02:36 Santa hat, night conversation, 03:09 bed/rest pose and cliffhanger. To render those stills without the slower motion samples, add `--frames-only` to the benchmark command. The benchmark records actual still render times. A projection is only an estimate; the CI full-render gate refuses a release render if its measured projection exceeds the available runner budget. The image audit checks file integrity, conservative per-shot luminance and near-black thresholds, but **it does not replace visual review** of the actual frames, lake reflection, animation, caption legibility or continuity.

`render_chunk.py` renders an inclusive frame range from the saved `.blend` to a silent H.264 MP4 fragment. The default output is 1080×1920; `--resolution-percentage 50 --samples 2` creates a 540×960 review proxy. The preview workflow encodes seven contiguous 1,800-frame chunks, assembles a complete 210-second silent MP4 with draft captions, verifies its media properties, and uploads only the MP4 plus a validation report as `episode2-review-preview` (30-day retention). PNGs are temporary encoder intermediates and are discarded; no still-image set is included in the review artifact. This proxy is for feedback, not the final 1080×1920 master. The full release workflow retains its separate budget gate and ZIP verification.

## GitHub Actions

`.github/workflows/episode-02-release.yml` runs a **smoke build and representative render checks when Episode 02 sources change on a pushed branch**, and a **full CPU render/package on a published GitHub release tagged `episode-02-silent-*`**. A targeted still-only review can be requested with `workflow_dispatch` mode `review`, or by pushing a commit whose message contains `[episode2-review]`; it renders the ten full-resolution review frames and omits motion clips. Mode `smoke` also renders six one-second silent motion clips and publishes a separate, time-ordered 13-frame sequence sheet for each clip through its own check-run annotations. Inspect all six sequences—not just isolated keyframes—before requesting a complete preview. A full 540×960 MP4 preview can be requested with mode `preview` or `[episode2-preview]`; the preview artifact is named `episode2-review-preview`. Full release rendering remains a distinct path: the tagged source is benchmarked, representative tests run, and CPU chunk rendering starts only if the budget gate passes. After technical verification, the workflow uploads `episode-02-delivery.zip` to that release without clobbering an existing asset. A manually requested full run must target an existing `episode-02-silent-*` release tag. The release and manual triggers become available after this workflow is merged to the repository's default branch; the source-push review/preview markers work on the active branch.

A workflow file is not proof of a successful render. Each preview is technically verified and remains a review proxy; it does not replace visual approval or the final high-resolution package.

## Package contents

When the release render passes, the ZIP contains the silent captioned MP4, the editable packed `.blend`, draft caption/SRT cue files, storyboard, validation and render reports, scripts, asset manifest, representative test stills and short motion clips, and the exact source textures needed to rebuild the scene from the ZIP's preserved folder layout.

The technical report deliberately records that automated checks do not approve dialogue or visually sign off on the episode. Watch the complete output and compare the draft captions with the final user-provided audio before posting.
