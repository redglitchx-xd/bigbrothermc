# Episode 2 — current blocking review (not publication-ready)

Ten short real Blender motion clips were rendered. Three still samples from each were inspected; full motion playback and final audio have NOT been reviewed.
A master .blend now contains four Blender scene strips spanning the entire timeline; it is still a draft, not an approved continuous film.

## Release blockers

- All: default preview render is 360x640; final output must be 1080x1920, 60 fps.
  No final 12,600-frame render, final audio mix or MP4 exists. The master .blend is WIP.
- All: environment/assets still look simple; lighting, textures and staging need
  significant art direction. Confirm texture/audio provenance before release.
- All: POV arm was made smaller, but still lacks convincing elbow/hand acting.
- Scenes 1–5: walking, feet, prop grip, camera motion and shot continuity need an
  actual moving preview and correction; still images cannot certify animation.
- Scene 2: camera now pans past fire and snowman; reviewed stills show both.
  Motion and timing are not approved. Campfire sprite has no animated texture.
- Scene 3: eyes of a physical figure reflect in the ice in the inspected still;
  motion, timing and the shot as a whole still require review.
- Scene 4: snowflake blocking has not been visually approved and storm lacks
  wind, effects, sound and reaction work.
- Scene 5: sample tests show four blocks maintain a wrist offset at start, middle
  and end of carry. The hand intersects the block and the character is obscured
  by walls in the inspected view; stockpile, gait, return paths, elevated work
  and timing remain implausible. This is not approved construction animation.
- Scene 6: exterior wall/roof block positions now match the translated interior
  blueprint (127 positions checked). The floor, door, materials and camera
  transition have not been matched or visually approved.
- Scene 7: sleeping pose was repositioned, but frame review shows the face still
  partly obscured; check bed contact, eye line, timing and emotional acting.
- Scene 8: a door and temporary camera-space title exist; final 2D typography,
  ominous sound and character reaction still need production/review.
- Audio: all scenes have provisional voice strips; scene 2–5 cuts were estimated
  from silence, not listened to, and may be wrong. Wind, fire, snow footsteps and
  the final sound are draft FX, not synced or mixed. All 31 captions are
  provisional, and the inferred first-scene text requires listening review. Caption sizes are configured for
  draft 360x640 and need scaling for 1080x1920. Review sound rights and playback.
- `render_final.py` is deliberately QA-gated and configured for one animation
  job; no final render has been started. User requires one continuous render,
  not frame-range assembly. Local one-frame
  benchmark took 37.68 s at 1080x1920/8 samples (~132 h naive extrapolation).
  One hosted run needs an appropriate execution limit; do not claim feasibility
  until the actual full scene, hardware and limit have been tested.
- Ten 24-frame, silent low-resolution previews were rendered, but only contact
  sheet samples were inspected; watch actual playback and review sound. Do not
  start the final render before motion/sound review and blocker resolution.

## Verified so far

- Draft master has four gapless Blender scene strips, 31 packed provisional
  voice strips, 31 provisional caption strips and draft sound effects. Four rendered master stills were visually inspected. This does
  not certify source frame mapping, motion, sync or final audiovisual quality.
- 1,500-frame first-scene draft and four packed audio takes pass structural test.
- Separate blocking builds exist for scenes 2, 3–5 and 6–8, with three/four/three
  draft stills rendered locally; those images revealed the blockers above.
- Lantern now has modeled frame, handle, light and is parented to a hand pivot;
  cap has stepped geometry. This does not prove grip or final visual quality.

- Eevee smoke test locally failed due to a missing `libEGL.so.1`; no performance
  claim is made for that engine. The final script uses Cycles and must be
  benchmarked at final quality on the actual render machine.
