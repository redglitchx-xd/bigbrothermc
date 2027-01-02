#!/usr/bin/env python3.11
"""Episode 02 v2 sound mix: real Minecraft SoundPack cues (episode02/sounds/)
placed on the 150 s timeline. Dialogue audio stays empty (creator voices);
this mix is ambience + SFX only. Writes mix_episode02.m4a/.mp3, timeline.json
and sfx_log.json. Thunder hits are synced to the scene lightning flashes
([50.3, 57.9, 63.0, 131.0, 137.6] in scene2.js)."""
import json, os, subprocess, sys
import imageio_ffmpeg

FF = imageio_ffmpeg.get_ffmpeg_exe()
DIR = os.path.dirname(os.path.abspath(__file__))
SND = os.path.join(DIR, "sounds")
DUR = 150.0

def run(args):
    r = subprocess.run(args, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stderr[-3000:])
        sys.exit(1)

# ---------------------------------------------------------------- one-shots
events = [
    # file, start_s, gain  (thunder synced to lightning flashes)
    ("thunder1.ogg", 47.2, 0.9), ("thunder2.ogg", 57.2, 0.8), ("thunder3.ogg", 62.65, 1.0),
    ("thunder1.ogg", 70.5, 0.85),
    ("thunder2.ogg", 130.65, 0.5), ("thunder1.ogg", 137.25, 0.65),
    ("glass1.ogg", 32.95, 0.85), ("break1.ogg", 33.02, 0.5),
    ("glass3.ogg", 35.75, 0.85), ("break1.ogg", 35.82, 0.5),
    ("lavapop.ogg", 2.4, 0.3), ("lavapop.ogg", 6.7, 0.35), ("lavapop.ogg", 11.2, 0.3), ("lavapop.ogg", 14.8, 0.25),
    ("crackle2.ogg", 3.1, 0.3), ("crackle3.ogg", 7.9, 0.3), ("crackle2.ogg", 10.4, 0.25),
    ("open.ogg", 71.3, 0.7), ("close2.ogg", 75.2, 0.8),
    ("place1.ogg", 99.7, 0.6),
    ("add_candle1.ogg", 103.9, 0.6),
    ("eat1.ogg", 112.7, 0.75), ("eat2.ogg", 113.9, 0.7), ("burp.ogg", 116.3, 0.6),
    ("click.ogg", 139.3, 0.3),
]
# footsteps: shuffling at the generator, snow walk to the lake, storm run
for i, t in enumerate([1.0, 1.9, 2.7, 3.6, 5.2, 7.8]):
    events.append((f"step{(i % 3) + 1}.ogg", t, 0.3))
t = 9.4
i = 0
while t < 14.4:
    events.append((f"snow{(i % 4) + 1}.ogg", round(t, 2), 0.45)); t += 0.5; i += 1
t = 40.8
i = 0
while t < 48.2:
    events.append((f"step{(i % 3) + 1}.ogg", round(t, 2), 0.6)); t += 0.45; i += 1
t = 62.2
i = 0
while t < 75.6:
    events.append((f"step{(i % 3) + 1}.ogg", round(t, 2), 0.65)); t += 0.4; i += 1
events.sort(key=lambda e: e[1])
for f, _, _ in events:
    assert os.path.exists(os.path.join(SND, f)), f"missing {f}"

# ---------------------------------------------------------------- stage A: ambience loops
amb_in = ["rain1.ogg", "rain4.ogg", "crackle1.ogg", "fire_crackle1.ogg", "fire_crackle2.ogg", "cave1.ogg"]
args = [FF, "-y", "-v", "error"]
for k, f in enumerate(amb_in):
    if k < 5: args += ["-stream_loop", "-1"]
    args += ["-i", os.path.join(SND, f)]
fc = ";".join([
    "[0:a]asplit=2[ra][rb]",
    "[ra]atrim=0:80,afade=t=in:st=43.5:d=8.5,afade=t=out:st=73:d=3,volume=0.85[rainOut]",
    "[rb]lowpass=f=900,afade=t=in:st=76:d=2.5,afade=t=out:st=146.5:d=3.5,volume=0.5[rainIn]",
    "[1:a]afade=t=in:st=47:d=9,afade=t=out:st=76:d=2.5,volume=0.5[rain2]",
    "[2:a]afade=t=in:st=0:d=1.2,afade=t=out:st=146.5:d=3.5,volume=0.4[camp]",
    "[3:a]afade=t=in:st=74:d=3,afade=t=out:st=146.5:d=3.5,volume=0.5[furn1]",
    "[4:a]afade=t=in:st=74:d=4,afade=t=out:st=146.5:d=3.5,volume=0.25[furn2]",
    "[5:a]asplit=2[ca][cb]",
    "[ca]atrim=0:6.5,afade=t=in:st=1.2:d=2.2,afade=t=out:st=3.6:d=2.9,volume=0.55,adelay=53200:all=1[caveA]",
    "[cb]atrim=0:6.5,afade=t=in:st=1.4:d=2.4,afade=t=out:st=4.0:d=2.5,volume=0.9,adelay=138400:all=1[caveB]",
    "[rainOut][rainIn][rain2][camp][furn1][furn2][caveA][caveB]amix=inputs=8:normalize=0,apad,atrim=0:150[amb]",
])
amb_wav = os.path.join(DIR, "_amb.wav")
run(args + ["-filter_complex", fc, "-map", "[amb]", "-ar", "48000", amb_wav])

# ---------------------------------------------------------------- stage B: one-shot events
args = [FF, "-y", "-v", "error"]
for f, _, _ in events:
    args += ["-i", os.path.join(SND, f)]
parts = []
for i, (_, start, gain) in enumerate(events):
    parts.append(f"[{i}:a]volume={gain},adelay={int(start*1000)}:all=1[a{i}]")
parts.append("".join(f"[a{i}]" for i in range(len(events))) + f"amix=inputs={len(events)}:normalize=0,apad,atrim=0:150[ev]")
ev_wav = os.path.join(DIR, "_ev.wav")
run(args + ["-filter_complex", ";".join(parts), "-map", "[ev]", "-ar", "48000", ev_wav])

# ---------------------------------------------------------------- stage C: master
fc = "[0:a][1:a]amix=inputs=2:normalize=0,alimiter=limit=0.92,pan=stereo|c0=c0|c1=c0,aresample=48000[out]"
m4a = os.path.join(DIR, "mix_episode02.m4a")
run([FF, "-y", "-v", "error", "-i", amb_wav, "-i", ev_wav, "-filter_complex", fc,
     "-map", "[out]", "-c:a", "aac", "-b:a", "160k", m4a])
mp3 = os.path.join(DIR, "mix_episode02.mp3")
run([FF, "-y", "-v", "error", "-i", amb_wav, "-i", ev_wav, "-filter_complex", fc,
     "-map", "[out]", "-c:a", "libmp3lame", "-b:a", "192k", mp3])
os.remove(amb_wav); os.remove(ev_wav)
print(f"wrote {m4a} ({os.path.getsize(m4a)} bytes) and {mp3}")

# ---------------------------------------------------------------- timeline.json + log
lines = [
    (2.5, 5.0, "STEVE", "Come on... just a little more."),
    (16.3, 19.1, "HEROBRINE", "Still at the generator, little brother?"),
    (19.4, 21.4, "STEVE", "The snowman missed you."),
    (38.0, 40.3, "HEROBRINE", "Storm's coming. To the lake, quick."),
    (49.0, 51.3, "STEVE", "First snow on the ice. Look closer."),
    (52.0, 55.6, "STEVE", "Herobrine... my reflection. My eye is white."),
    (56.0, 58.4, "HEROBRINE", "I see it. Stay close to me."),
    (63.5, 65.8, "STEVE", "Herobrine! Wait up!"),
    (75.5, 78.8, "HEROBRINE", "I built this place. For nights like this."),
    (84.0, 86.6, "STEVE", "I lied before. I was scared."),
    (87.0, 89.8, "HEROBRINE", "I know, little brother. I'm here."),
    (101.5, 104.2, "HEROBRINE", "Happy New Year, little brother."),
    (107.0, 109.8, "STEVE", "Happy New Year, Herobrine."),
    (121.5, 123.8, "HEROBRINE", "Eat up, little brother."),
    (126.0, 128.6, "HEROBRINE", "Best storm ever, huh?"),
    (133.0, 135.6, "STEVE", "The storm stopped..."),
]
shots = [
    ("S1_generator_opening", 0, 40.5), ("S2_walk_to_lake", 40.5, 48), ("S3_reflection", 48, 62),
    ("S4_storm_run", 62, 82), ("S5_house_wide", 82, 96), ("S6_cake", 96, 124),
    ("S7_twist_outro", 124, 150),
]
timeline = {
    "title": "I'M NOT SCARED OF THE DARK",
    "episode": "BIGBROTHERMC Episode 02 (v5: mountain house)",
    "fps": 60, "duration_s": DUR, "frames": 9000, "resolution": [1080, 1920],
    "shots": [{"id": s, "start_s": a, "end_s": b} for s, a, b in shots],
    "dialogue": [
        {"id": f"D{i+1:02d}", "speaker": sp, "start_s": a, "end_s": b, "text": tx, "audio": None}
        for i, (a, b, sp, tx) in enumerate(lines)
    ],
    "sfx": [{"file": f, "start_s": s, "gain": g, "source": "SoundPack.zip (real Minecraft sounds)"} for f, s, g in events],
    "ambience": [
        {"file": "rain1.ogg", "note": "storm rain 43.5-64s full-range, then lowpassed interior rain to 150s"},
        {"file": "rain4.ogg", "note": "second rain layer, peak storm 52-60s"},
        {"file": "crackle1.ogg", "note": "campfire at the generator, 0-17s fade"},
        {"file": "fire_crackle1.ogg", "note": "shelter furnace, 63-150s"},
        {"file": "fire_crackle2.ogg", "note": "furnace layer from 71s"},
        {"file": "cave1.ogg", "note": "swells at the reflection beat (39.8s) and the white-eye twist (138.4s)"},
    ],
    "notes": "Dialogue audio intentionally null: captions only, creator supplies voices. Thunder cues synced to scene lightning flashes at 47.5/57.5/63.0/70.8/131.0/137.6s.",
}
with open(os.path.join(DIR, "timeline.json"), "w") as fh:
    json.dump(timeline, fh, indent=2)
with open(os.path.join(DIR, "sfx_log.json"), "w") as fh:
    json.dump([{"start_s": s, "file": f, "gain": g} for f, s, g in events], fh, indent=2)
print(f"timeline.json + sfx_log.json written ({len(events)} events)")
