# BigBrotherMC · The Cobblestone Generator · Winter edition

A one-minute 9:16 Three.js short for TikTok. Prior cuts remain available in GitHub Releases. The browser renders a live WebGL 2 scene, not a video element. The idle player shows a separate posed view of the same rigs, channel and forest; Play starts Steve's POV at frame 0. The final shot switches to an external camera.

## Play

Use Node 22 and run `npm ci` then `npm start`. Open `http://localhost:8080/` in a WebGL 2 browser. The player uses the soundtrack clock to seek the 60 Hz timeline, so a slower GPU can skip preview frames without delaying dialogue. Use Space or Play/Pause, drag the timeline, or use Restart, Mute, CC and Fullscreen. Captions and sound are always included in the export.

## Export

- **Export Video** downloads the local verified `winter.mp4` when present. Otherwise it draws all 3,600 frames in the browser at 1080×1920, using WebCodecs H.264 and MediaBunny to mux the AAC soundtrack. Use a current Chrome browser with AVC encoding over HTTPS or localhost. Keep the tab open and allow memory for the complete MP4. The server render below is the alternative for browsers without AVC support.
- **Offline:** on Linux x86-64 install FFmpeg, libnss3 and Node 22. Run `npm test` for a non-sequential WebGL smoke test, then `npm run render`. The renderer starts its own loopback server and headless Chromium, draws each `frame/60` with subtitles, and pipes lossless PNG frames to FFmpeg (H.264 CRF 15, medium preset). No frame files are required. Default width is 1080; use `WIDTH=540 npm run render` for 540×960. Software rendering can take a long time. `npm run verify` checks H.264/AAC, 9:16, duration, both frame rates, frame count and every frame PTS with ffprobe. Remove `winter.json` and `winter.mp4` after editing the movie if you want a fresh browser export.
- **GitHub:** `.github/workflows/film.yml` renders 1080×1920 at 60 fps on film changes reaching `main` or manual dispatch (or a matching film change on an Arena branch with `[render-film]` in its commit message), then publishes the verified file and report to a new GitHub Release. Requires Actions and write access to repository contents. Private repositories may use billed Actions minutes. Generated movies are ignored by Git.

## Production notes

- `scene.js`, `twilight.js`: 65×65 seeded terrain and exposed voxel faces, skin UVs, character pivots, lights, particle animation, caption cues, camera and generator. The fluid interaction is choreographed geometry, not a general fluid simulator. The source, drain, contact cell and lava are at x = −2, −1, 0 and 1. Stone forms at 40.6 s, breaks at 52 s and reforms at 53 s. Lighting uses a cached directional shadow map, contact patches, ambient/hemisphere fill, distance fog and a lava point light, without post-process SSAO.
- `winter.js` reads the supplied `playermodels.zip` Santa hat (OptiFine `model.cfg` → `textures/santa.json`, `PLAYERNAME.png` → `santa.png`) and Futureazoo’s `WinterPack_1.21.4_v1.9.zip` snowman (`snowman_full.json`, head/mid/base), snowy oak, short grass and grass block textures. `winter_ground.png` is the pack’s `grass_block/grass_block_top.png`. Snowfall, flame, smoke and torch textures come from the original Minecraft pack. The torch is placed at 59.15 s; the snowman turns at 59.22 s. This is a staged animation, not a freezing simulation.
- `walk.js` drives the gait from arc length along five timed paths. The same timeline is sampled on every seek. `voices/winter.wav` is Herobrine’s extra “Oops. Winter biome.” line.
- `models.js` maps the classic 64×64 atlas including the outer skin geometry. Both provided skins have sleeve trim but no hat pixels. Pickaxe and buckets use their actual 16×16 PNGs and extruded silhouettes.
- `reflection.js` renders a mirrored view clipped at the water surface, blended with the nearest-filtered animation. The reflected close-up is at 29.70–31.25 s. There are no rain or puddle effects in this episode.
- `player.js`, `index.html`, `style.css`: responsive controls and player. `export.js`, `render.cjs`, `verify.cjs`: browser, batch and validation paths.
- `textures/`: selected original PNGs from the repository owner's `all-assets-pack-26.3.zip`, plus their `Steve.png` and `herobrine.png` skins. The water uses a biome tint. Asset ownership remains with the respective rights holders; this is an unofficial fan project, not affiliated with Mojang or Microsoft. Do not redistribute the source textures without permission.
- `voices/`: two user-selected synthetic voice performances. `sound.py` rebuilds `mix.mp3` (preview) and `mix.m4a` (export) using Python 3, NumPy and FFmpeg; impact, footstep, fluid and steam sounds are synthesized with a fixed seed. No music or AI video generation. The first placement cue lands at 0.32 seconds.
- Captions: `captions.js` composes glyphs from the supplied `textures/font/ascii.png` inside the asset pack. Player headings: Jersey 10 from Fontsource. All runtime dependencies are locally served after npm installation.

Player design review adapted from [Unslop](https://heydamir.design/unslop) by Damir Sokolovsky (@heydamir), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Changes: simplified player, portrait layout and material swatches.
