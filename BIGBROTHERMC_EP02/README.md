# Episode 02 — Blender rebuild (work in progress)

Separate from the existing film. The requested master is **not rendered or finished**.
Target: 210 s, 12,600 unique frames, 1080 × 1920, 60 fps, H.264/AAC stereo.
No adaptive final resolution or silent changes to these requirements.

## Current first pass

`blender/preview_walk.py` builds a Blender scene with a textured rigid Herobrine,
a first-person camera, a first-pass forest, keyframed walk and a test lantern attached
to the hand. It saves a real `.blend` and three PNGs for early QC. These are not
approved assets: hat, trees, lighting, walk, grip and camera need review and work.
No Steve body, audio, subtitles, story scenes, shelter or episode export exists yet.
A 3-frame check is not proof of continuous motion, foot contact or visual quality.

## Requirements and first check

Blender's Python `bpy` 5.0.x (5.0.1 locally tested on three frames) and repo
textures. From the repository root:

```sh
python BIGBROTHERMC_EP02/blender/preview_walk.py
```

Or use Blender's bundled Python:

```sh
blender -b --python BIGBROTHERMC_EP02/blender/preview_walk.py
```

Outputs go to ignored `BIGBROTHERMC_EP02/previews/walk-test/`. The GitHub workflow
uploads the `.blend` and PNGs as an artifact. Check the job result and inspect the
actual images before treating it as successful. Running the script does not create
a final video. The first pass uses Cycles CPU to keep the headless check simple;
the final engine and exact Blender version must be selected after compatibility
and performance tests.

## Remaining gates

1. Fix asset UVs, replace placeholder hat/lantern with the original compatible
   pack models, add first-person hands and validate animated grip/contact.
2. Produce and review genuine animated previews for all ten requested tests.
3. Build all eight timed scenes, continuous layout, 60 fps keyed movement,
   lighting, effects, new voice tracks, timed subtitles and synchronized sound.
4. Benchmark real Blender throughput. Only after review plan a feasible render
   with all frames; split ranges if needed without changing the requested target.
5. Assemble and verify the final video, full decode, timestamps, scenes and audio.

The shader pack has not been supplied. Direct compatibility cannot be assumed.

Local test on 2026-12-15: Blender 5.0.1 rendered frames 1, 31 and 61 at 270 × 480 using 4 Cycles samples. Images were inspected; the result is an early blockout, with flat placeholder forest, simplified hat and lantern, unfinished motion and no first-person arms. It is not approved final quality. GitHub-hosted test was blocked by account billing; a temporary local library workaround was used instead and is not yet a reproducible setup.

A 61-frame silent motion blockout (1.02 s, 270 × 480, 60 fps) was rendered locally with Blender 5.0.1 and inspected as sampled frames; it is not the episode or an approved animation. Feet contact and sliding need a full motion review; trees, hat and lantern are placeholders and no first-person arm is present. The short test and its .blend are committed under previews/walk-test/.

### Arm articulation test
The draft rig now has separate rigid upper-arm and forearm segments with elbow
pivots. Each leg remains a single rigid part pivoting at the hip. A structural
check samples seven animation frames for the lantern's parent hierarchy and its
constant offset from the hand; that check alone does not prove good visible grip,
feet contact, anatomical articulation, smoothness or overall quality. The forest,
lighting, hat and lantern remain draft placeholders, and the episode is not built.
The CI workflow renders 61 genuine draft frames and encodes a silent 60 fps clip.

### Work in progress: forest and voices
The prototype forest now uses a deterministic block layout, packed project texture
maps and a lantern light attached to the animated hand. The forest is an asset
prototype: terrain is flat, lighting and tree composition still need improvement,
and no lake, storm, shelter or real episode camera paths exist yet. Ten new raw
voice takes for scenes 1–5 are under `audio/`; they require editing, interleaving
and synchronization. Raw takes for scenes 6–8 have also been recorded; they still need editing and synchronization. `storyboard.json` lists the
agreed eight ranges at 60 fps; it is timing metadata, not rendered content. Run
`python BIGBROTHERMC_EP02/tests/test_storyboard.py` for schedule arithmetic.

### Shelter layout test
`blender/preview_shelter.py` renders an independent draft still with a block
room, two beds, placeholder fire and simple warm lighting. The result was
rendered and inspected locally at 360 × 640. It needs furniture UV fixes, a
door, believable fire, lighting polish, animation and a connection to the
outside world. No snow simulation exists in this scene. A still is not proof of
animated camera clearance or a finished interior.

### Scene 1 WIP (not finished)
`blender/scene_01_forest.py` builds a 1,500-frame first scene with walking,
turning, a first-person arm and four packed audio strips. Rendered three QA
stills locally and ran `tests/test_scene01.py` against the saved .blend. The
scene is **not polished**: environment, hat, lantern and lighting are incomplete;
arm placement and leg contact need animation review; dialogue timing is
provisional; and there are no subtitles or final sound mix. Turning off the
sequencer allows still render tests but means this scene is not yet an exported
audiovisual sequence. Later blocking and the draft master are described below.

### Scene 2 and native-resolution measurement
`blender/scene_02_camp.py` builds a separate rough second scene in the same
coordinate system. It has a rudimentary ice patch, campfire, snowman, Herobrine
and POV camera. Three stills were rendered and inspected locally. The assets,
composition, lighting, timing, sound and continuity need significant work.
It is **not** a finished or approved shot. Later blocking and the draft master
are described below.

The user requests a single continuous final render. Do not distribute frame
ranges or silently reduce quality. A local Cycles CPU test of one draft frame at
1080×1920, 8 samples, took 37.68 seconds on this sandbox. A naive estimate of
12,600 equally expensive frames would be ~132 hours; this is not a prediction
for another machine or more complex frames. Benchmark the actual final scene and
consider GitHub's job limits before committing to a final render; do not claim
a single hosted 6-hour job can finish without evidence.

### Separate blocking for scenes 3–8
`scene_03_05.py` builds a rough continuation from scene 2;
`scene_06_08.py` builds an independent interior. These are not yet a continuous
film and the rendered stills exposed major issues. See `BUG_REPORT.md` before
any release or full render. Build scene 2 before running scene 3–5.

### Continuous master WIP
`blender/build_master.py` appends the four Blender draft scenes into a single
master .blend with scene strips spanning frames 1–12600. It contains 31 packed
provisional dialogue strips, 31 provisional captions and draft sound effects.
Scene 2–5 dialogue cut points were estimated, not reviewed by listening;
scene 1 subtitle text was inferred and also needs listening review. Sound mix, rights, timing and captions need QA. These are scene references, **not
pre-rendered video clips**: the intent is one future continuous Blender render,
subject to fixing the blockers and proving runtime feasibility. Four stills
were inspected and the master structure passed `tests/test_master.py`.
This does not establish motion quality, A/V sync, or permission to release.

### Motion-quality checks (not a final render)
`render_motion_qc.py` renders ten silent 24-frame 60-fps Blender clips at draft
resolution with a contact sheet. Only the contact sheet was inspected locally;
actual clip playback, longer coverage, acting and audio still require review.
`tests/test_blocking.py` checks the sampled wrist-to-block offset during four
carry cycles; it does not prove grip, realistic locomotion, unobscured shots or
physical construction quality.

### Final render gate
`render_readiness.json` records unsatisfied release checks. `render_final.py`
refuses to run until all are genuinely satisfied. Once unlocked it is configured
for one continuous Blender animation render to a pending MP4, not multiple
frame-range renders. The pending file must be verified before publishing.
`test_shelter_match.py` checks wall/roof block coordinates against the interior;
this does not certify floor, door, materials, motion or visual continuity.
