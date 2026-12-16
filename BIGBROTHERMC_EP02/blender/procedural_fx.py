"""Deterministic, sample-free sound effects for the episode master.

These are original tones/noise synthesized from code; no third-party recording
or sound-bank asset is loaded. Keep the generator alongside generated WAVs so the
replacement is reproducible and auditable.
"""
from pathlib import Path
import wave

import numpy as np


def ice_reveal_samples(sample_rate=48000, duration=1.4, seed=20261213):
    """Return a short nonverbal crystalline reveal cue as float32 mono samples."""
    count = round(sample_rate * duration)
    t = np.arange(count, dtype=np.float64) / sample_rate
    rng = np.random.default_rng(seed)

    # Inharmonic, quickly decaying partials create a glassy ice hit rather than
    # a pitched voice or a reused character performance.
    attack = 1.0 - np.exp(-t * 180.0)
    decay = np.exp(-t * 3.8)
    strike = (
        0.48 * np.sin(2 * np.pi * (1180.0 * t + 85.0 * t * t))
        + 0.31 * np.sin(2 * np.pi * (1730.0 * t + 42.0 * t * t) + 0.7)
        + 0.22 * np.sin(2 * np.pi * (2460.0 * t - 30.0 * t * t) + 1.4)
        + 0.13 * np.sin(2 * np.pi * 3290.0 * t + 0.3)
    ) * attack * decay

    # A low, short descending resonance gives the hit weight without masking
    # dialogue; the upper shimmer is built from deterministic decaying partials.
    low = 0.20 * np.sin(2 * np.pi * (285.0 * t - 64.0 * t * t)) * np.exp(-t * 8.5)
    shimmer = 0.0
    for index, center in enumerate((0.12, 0.36, 0.68, 1.02)):
        width = 0.009 + index * 0.001
        pulse = np.exp(-0.5 * ((t - center) / width) ** 2)
        shimmer = shimmer + pulse * (
            0.18 * np.sin(2 * np.pi * (2650.0 + index * 137.0) * t)
            + 0.08 * np.sin(2 * np.pi * (4210.0 + index * 91.0) * t + 0.5)
        )
    noise = rng.standard_normal(count) * np.exp(-t * 25.0) * 0.012
    # A first-difference high-pass removes low-frequency noise rumble.
    noise = np.concatenate(([0.0], np.diff(noise)))

    signal = strike + low + shimmer + noise
    peak = float(np.max(np.abs(signal))) if signal.size else 0.0
    if peak <= 1e-12:
        raise ValueError('Generated ice cue is silent')
    signal = signal * (0.72 / peak)
    return signal.astype(np.float32)


def write_ice_reveal_wav(path, sample_rate=48000, duration=1.4, seed=20261213):
    """Write the procedural cue as mono signed 16-bit PCM and return its path."""
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    samples = ice_reveal_samples(sample_rate, duration, seed)
    pcm = np.rint(np.clip(samples, -1.0, 1.0) * 32767.0).astype('<i2')
    with wave.open(str(path), 'wb') as output:
        output.setnchannels(1)
        output.setsampwidth(2)
        output.setframerate(sample_rate)
        output.writeframes(pcm.tobytes())
    return path
