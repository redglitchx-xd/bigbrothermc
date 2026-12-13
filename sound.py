"""Rebuild the 60 s stereo score from the selected voices and supplied OGGs."""
from functools import cache
from pathlib import Path
import subprocess
import wave

import numpy as np

RATE = 44100
FRAMES = 60 * RATE
FFMPEG = ['ffmpeg', '-nostdin', '-v', 'error', '-xerror']
voice = np.zeros(FRAMES)
room = np.zeros((FRAMES, 2))
foley = np.zeros_like(room)


def dialogue(name, cuts, cues, speed):
    with wave.open(f'voices/{name}.wav') as f:
        assert (f.getnchannels(), f.getsampwidth(), f.getframerate()) == (1, 2, RATE)
        source = np.frombuffer(f.readframes(f.getnframes()), '<i2').astype(float)
    for start, end, cue in zip(cuts, cuts[1:], cues):
        clip = source[int(start * RATE):int(end * RATE)]
        clip = np.interp(np.arange(0, len(clip), speed), np.arange(len(clip)), clip)
        fade = np.minimum(1, np.arange(len(clip)) / 400)
        clip *= np.minimum(fade, fade[::-1])
        at = round(cue * RATE)
        voice[at:at + len(clip)] += .75 * clip / np.max(abs(clip))


# Keep the approved voice takes, pacing and line starts in the center.
dialogue('s', [0, 2.33, 4.9, 7.1, 8.95, 11.55, 12.54],
         [1, 6, 15, 21.3, 39, 48.95], 1.04)
dialogue('h', [0, 1.35, 3.62, 5.3, 6.67, 8.6, 11, 13.1, 14.58],
         [12.1, 18, 24.25, 27.35, 32, 35.1, 42, 50.27], .9)
dialogue('lesson', [0, 60], [52.32], 1)


@cache
def sample(name):
    path = Path('sounds') / (name + '.ogg')
    raw = subprocess.check_output(FFMPEG + ['-i', str(path), '-ac', '1',
                                           '-ar', str(RATE), '-f', 'f32le', '-'])
    data = np.frombuffer(raw, '<f4').astype(float)
    return data / np.max(abs(data))


def stereo(data, pan):
    """Equal-power panning, keeping mono phone playback in phase."""
    angle = (np.asarray(pan) + 1) * np.pi / 4
    return data[:, None] * np.stack([np.cos(angle), np.sin(angle)], axis=-1)


def play(t, name, gain, pan=0):
    # Cue on the first displayed 60 Hz frame of each action, not the OGG padding.
    at = int(np.ceil(t * 60 - 1e-8)) * (RATE // 60)
    clip = sample(name)
    onset = np.flatnonzero(abs(clip) > .035)[0]
    clip = clip[max(0, onset - 44):][:FRAMES - at]
    foley[at:at + len(clip)] += stereo(clip * gain, pan)


def ambience(start, end, names, level, pan):
    """Overlap adjacent recordings and taper the bed at both boundaries."""
    n = round((end - start) * RATE)
    track = np.zeros(n)
    pos = i = 0
    while pos < n:
        clip = sample(names[i % len(names)])
        size = min(n - pos, len(clip))
        overlap = min(len(clip) // 4, RATE // 5)
        fade = np.minimum(1, np.arange(len(clip)) / overlap)
        track[pos:pos + size] += (clip * np.minimum(fade, fade[::-1]))[:size]
        pos += len(clip) - overlap
        i += 1
    seconds = np.arange(n) / RATE
    envelope = np.minimum(1, np.minimum(seconds, end - start - seconds) / .22)
    if isinstance(pan, list):
        pan = np.interp(seconds + start, *zip(*pan))
    at = round(start * RATE)
    room[at:at + n] += stereo(track * envelope * level, pan)


# Dirt uses the gravel family; torch placement uses wood. No extra ignition.
for i, t in enumerate([.32, 3.35, 8.5, 26.7]):
    play(t, f'dig/gravel{i+1}', .35, [-.12, .12, .09, -.19][i])
play(5, 'item/bucket/empty1', .34, -.36)
play(9, 'item/bucket/fill1', .31, -.36)
play(28, 'item/bucket/empty2', .34, -.32)
play(33, 'item/bucket/empty_lava1', .32, .36)
for t in [38.2, 48.42]:
    play(t, 'random/fizz', .32)
play(38.2, 'dig/stone1', .19)
for i, t in enumerate([45.87, 46.27, 46.72, 47.05]):
    play(t, f'step/stone{i+1}', .26 + .02 * i, .06)
play(47.42, 'dig/stone2', .45)
play(48.27, 'random/pop', .23)
play(57.67, 'dig/wood1', .31, -.45)

# Match the contact keys in effects.js. The footsteps approach, cross the
# stereo field during Steve's turn, then settle near center as he tracks them.
contacts = [10.46, 11, 11.54, *np.linspace(17.44, 24.56, 16), 29.65, 30.5,
            31.35, 34.8, 35.39, 51.67, 52.16, 55.06, 55.57, 56.12, 56.66]
for i, t in enumerate(contacts):
    variation = [2, 4, 1, 3, 4, 2, 3, 1][i % 8]
    pan = np.interp(t, [10.46, 11, 11.54, 12, 17, 22, 25, 29, 32, 35, 52, 55, 57],
                    [.24, .55, .33, 0, .1, -.1, -.25, -.29, .21, .05, 0, -.1, -.42])
    gain = [.16, .24, .32][i] if i < 3 else .19 + .018 * (i % 3)
    play(t, f'step/snow{variation}', gain, pan)

ambience(0, 60, [f'block/campfire/crackle{i}' for i in (2, 5, 1, 4, 6, 3)], .083,
         [(0, .58), (10.65, .58), (11.3, -.18), (12, -.5), (19, -.5), (24, .58)])
for start, end in [(5.1, 9), (28.18, 60)]:
    ambience(start, end, ['liquid/water'], .115, -.43)
ambience(33.23, 60, ['liquid/lava'], .094, .44)
for t in (34.7, 37.5, 41.52, 44.76, 49.99, 54.68, 59.5):
    play(t, 'liquid/lavapop', .115, .4)

# Ease ambience down under speech; never compress the dialogue or hard-clip.
rms = np.sqrt(np.mean(voice.reshape(-1, 441) ** 2, axis=1))
activity = np.convolve(np.minimum(1, rms / .028), np.ones(27) / 27, 'same')
duck = np.interp(np.arange(FRAMES) / 441, np.arange(len(activity)), activity)[:, None]
mix = voice[:, None] + room * (1 - .58 * duck) + foley * (1 - .24 * duck)
mix[-4410:] *= np.linspace(1, 0, 4410)[:, None]
mix *= min(1, .84 / np.max(abs(mix)))
assert np.isfinite(mix).all() and np.std(mix[:, 0] - mix[:, 1]) > .001
print(f'{sample.cache_info().currsize} OGG sources, {len(contacts)} steps, peak {np.max(abs(mix)):.3f}')
for target in ['mix.m4a', 'mix.mp3']:
    subprocess.run(FFMPEG + ['-y', '-f', 'f32le', '-ar', str(RATE), '-ac', '2',
                             '-i', '-', '-b:a', '256k', target],
                   input=mix.astype('<f4').tobytes(), check=True)
