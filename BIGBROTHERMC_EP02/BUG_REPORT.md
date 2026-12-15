# Episode 2 — current blocking review (not publication-ready)

Last review covers actual stills only; motion and final audio have NOT been reviewed.
A master .blend now contains four Blender scene strips spanning the entire timeline; it is still a draft, not an approved continuous film.

## Release blockers

- All: default preview render is 360x640; final output must be 1080x1920, 60 fps.
  No final 12,600-frame render, final audio mix or MP4 exists. The master .blend is WIP.
- All: environment/assets still look simple; lighting, textures and staging need
  significant art direction. Confirm texture/audio provenance before release.
- All: POV arm occludes the frame and lacks convincing elbow/hand acting.
- Scenes 1–5: walking, feet, prop grip, camera motion and shot continuity need an
  actual moving preview and correction; still images cannot certify animation.
- Scene 2: camera now pans past fire and snowman; reviewed stills show both.
  Motion and timing are not approved. Campfire sprite has no animated texture.
- Scene 3: a physical silhouette and more reflective ice are present, but the
  inspected still does not clearly show a reflection. Redesign the shot.
- Scene 4: snowflake blocking has not been visually approved and storm lacks
  wind, effects, sound and reaction work.
- Scene 5: camera intersects construction; blocks travel without hand contact,
  source pile and building timing are implausible. Construction must be redone
  with purposeful pick-up, contact and placement, and a consistent shelter.
- Scene 6: interior does not match exterior construction. A draft hinged door was
  added, but does not match or connect to the exterior geometry.
- Scene 7: sleeping pose was repositioned, but frame review shows the face still
  partly obscured; check bed contact, eye line, timing and emotional acting.
- Scene 8: a door and temporary camera-space title exist; final 2D typography,
  ominous sound and character reaction still need production/review.
- Audio: all scenes have provisional voice strips; scene 2–5 cuts were estimated
  from silence, not listened to, and may be wrong. Wind, fire, snow footsteps and
  the final sound are draft FX, not synced or mixed. Captions for scenes 2–8 are
  provisional and scene 1 captions are missing. Caption sizes are configured for
  draft 360x640 and need scaling for 1080x1920. Review sound rights and playback.
- User requires one continuous render, not frame-range assembly. Local one-frame
  benchmark took 37.68 s at 1080x1920/8 samples (~132 h naive extrapolation).
  One hosted run needs an appropriate execution limit; do not claim feasibility
  until the actual full scene, hardware and limit have been tested.
- No ten animated QC previews have been created and inspected. Do not start a
  final render before motion/sound review and blocker resolution.

## Verified so far

- Draft master has four gapless Blender scene strips, 31 packed provisional
  voice strips, 27 provisional caption strips and draft sound effects. Four rendered master stills were visually inspected. This does
  not certify source frame mapping, motion, sync or final audiovisual quality.
- 1,500-frame first-scene draft and four packed audio takes pass structural test.
- Separate blocking builds exist for scenes 2, 3–5 and 6–8, with three/four/three
  draft stills rendered locally; those images revealed the blockers above.
- Lantern now has modeled frame, handle, light and is parented to a hand pivot;
  cap has stepped geometry. This does not prove grip or final visual quality.
