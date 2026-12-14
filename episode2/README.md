# I'm Not Scared of the Dark

Run `npm ci` and `npm start` at the repo root; open `/episode2.html`. The audio controls set the scene clock; offline rendering requests exact frames rather than recording the browser. Episode one remains at `/`.

- `film.js`: Steve POV, forest dollies with static trees, ice and blizzard, construction and campfire scenes. The red duvet indicates Steve outside first person without showing his full player model.
- `horizon.js`: two fixed, lower-detail terrain rings extending the full-resolution valley to 512 blocks across, plus per-corner shading. Not a mod dependency.
- `motion.js`: rigid limbs, stride based on displacement, and hip pivot. `forest.js` builds instanced voxel trees with snow on exposed branches. `props.js` loads the supplied bed and lantern model definitions, textures and UVs under `blocks/`.
- `python episode2/mix.py` (NumPy and FFmpeg) rebuilds the stereo mix and caption cues from the same two voices. The supplied sound subset lacks a zombie recording; the distant growl and wooden knock resonances are synthesized and layered with pack effects. No music.

From the root, `AUDIT=1 WIDTH=270 node episode2/render.cjs` checks scene invariants including fixed tree positions, contact samples, prop attachments and repeatability. `CHECK=0,31,78,98 WIDTH=1440 node episode2/render.cjs` exports individual frames to `/tmp`. Shadow and reflection effects stay active at preview widths.

For the complete local master: `WIDTH=1440 FPS=60 OUT=episode-02.mp4 node episode2/render.cjs` and `WIDTH=1440 FPS=60 python episode2/verify.py episode-02.mp4`. The episode 2 workflow runs one browser timeline and one encoder, with the stereo mix copied directly. No MP4 concatenation. A branch push touching the workflow or episode 2 files with `[master-02]` selects 1440 × 2560 at 60 fps; `[preview-02]` selects 540 × 960 at 30 fps. Outputs remain pre-releases until reviewed. A 2K run needs sustained throughput above 0.5 frames/sec for a hosted job; use the local command without a hosted timeout on slower machines.

### Overnight render plan

1. Verify the pose samples and the opening after a seek on the exact release commit.
2. Start a single browser and one FFmpeg encoder with the original stereo track. Feed frames 0 through 9479 in order, without any scene files or concatenation.
3. Hosted jobs reserve 40 minutes of the six-hour limit for validation, publishing and the phone transcode. `RENDER_UNTIL` is the target Unix time for the last encoded frame. The renderer starts at full output width and can resize the 3D buffer as throughput changes. The export and captions stay full size. `scene-resolution.txt` records the internal dimensions from each change until the next. Omit the deadline locally to require native resolution throughout.
4. Check frame count, presentation times, dimensions, stereo duration, full decode, half-second freeze events and asset size before releasing. These checks do not certify visual quality.
5. Publish the verified master first, then transcode a phone copy at 1080 × 1920, AVC High 4.2 with a rate cap. Verify the copy before attaching it to the same release. Review the opening grip, forest movement, reflection, excavation, bedside camera, final knocks and playback on the target phone before promotion.
