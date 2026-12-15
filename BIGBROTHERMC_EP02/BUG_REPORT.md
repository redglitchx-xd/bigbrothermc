# Episode 2 — current blocking review (not publication-ready)

Last review covers actual stills only; motion and final audio have NOT been reviewed.
The four saved draft .blend files are independent scenes, not a continuous film.

## Release blockers

- All: default preview render is 360x640; final output must be 1080x1920, 60 fps.
  No final 12,600-frame render, one-job master, final audio mix or MP4 exists.
- All: environment/assets still look simple; lighting, textures and staging need
  significant art direction. Confirm texture/audio provenance before release.
- All: POV arm occludes the frame and lacks convincing elbow/hand acting.
- Scenes 1–5: walking, feet, prop grip, camera motion and shot continuity need an
  actual moving preview and correction; still images cannot certify animation.
- Scene 2: snowman and campfire fall outside the camera framing; reposition camera
  or props and check visually. Campfire sprite has no animated texture.
- Scene 3: physical distant silhouette is blocked by trees and there is no true
  reflection on the ice. Rethink shot and physically correct reflective surface.
- Scene 4: snowflake blocking has not been visually approved and storm lacks
  wind, effects, sound and reaction work.
- Scene 5: camera intersects construction; blocks travel without hand contact,
  source pile and building timing are implausible. Construction must be redone
  with purposeful pick-up, contact and placement, and a consistent shelter.
- Scene 6: interior does not match exterior construction; no connected door.
- Scene 7: sleeping pose intersects the bed and framing hides the face; fix pose,
  eye line, conversation timing and emotional acting.
- Scene 8: door is a gaping empty opening; no final sound, reaction or title.
- Audio: scene 1 and 6–8 strips are provisional, not reviewed for sync; scene
  2–5 audio is not assembled. Sound is disabled for still rendering. No final
  mastering or sound effects mix. Derive subtitles from final dialogue; absent.
- User requires one continuous render, not frame-range assembly. Local one-frame
  benchmark took 37.68 s at 1080x1920/8 samples (~132 h naive extrapolation).
  One hosted run needs an appropriate execution limit; do not claim feasibility
  until the actual full scene, hardware and limit have been tested.
- No ten animated QC previews have been created and inspected. Do not start a
  final render before motion/sound review and blocker resolution.

## Verified so far

- 1,500-frame first-scene draft and four packed audio takes pass structural test.
- Separate blocking builds exist for scenes 2, 3–5 and 6–8, with three/four/three
  draft stills rendered locally; those images revealed the blockers above.
- Lantern now has modeled frame, handle, light and is parented to a hand pivot;
  cap has stepped geometry. This does not prove grip or final visual quality.
