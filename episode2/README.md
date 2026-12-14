# I'm Not Scared of the Dark

Run `npm ci` and `npm start` at the repo root; open `/episode2.html`. The audio controls set the scene clock; offline rendering requests exact frames rather than recording the browser. Episode one remains at `/`.

- `film.js`: Steve POV, forest dollies with static trees, ice and blizzard, construction and campfire scenes. The red duvet indicates Steve outside first person without showing his full player model.
- `horizon.js`: two fixed, lower-detail terrain rings extending the full-resolution valley to 512 blocks across, plus per-corner shading. Not a mod dependency.
- `motion.js`: rigid limbs, stride based on displacement, and hip pivot. `forest.js` builds instanced voxel trees with snow on exposed branches. `props.js` loads the supplied bed and lantern model definitions, textures and UVs under `blocks/`.
- `python episode2/mix.py` (NumPy and FFmpeg) rebuilds the stereo mix and caption cues from the same two voices. The supplied sound subset lacks a zombie recording; the distant growl and wooden knock resonances are synthesized and layered with pack effects. No music.

From the root, `AUDIT=1 WIDTH=270 node episode2/render.cjs` checks scene invariants including fixed tree positions, contact samples, prop attachments and repeatability. `CHECK=0,31,78,98 WIDTH=1440 node episode2/render.cjs` exports individual frames to `/tmp`. Shadow and reflection effects stay active at preview widths.

For the complete local master: `WIDTH=1440 FPS=60 OUT=episode-02.mp4 node episode2/render.cjs` and `WIDTH=1440 FPS=60 python episode2/verify.py episode-02.mp4`. The episode 2 workflow runs one browser timeline and one encoder, with the stereo mix copied directly. No MP4 concatenation. A branch push touching the workflow or episode 2 files with `[master-02]` selects 1440 × 2560 at 60 fps; `[preview-02]` selects 540 × 960 at 30 fps. Outputs remain pre-releases until reviewed. A 2K run needs sustained throughput above 0.5 frames/sec for a hosted job; use the local command without a hosted timeout on slower machines.
