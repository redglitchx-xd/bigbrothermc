"""Reproducibility and format checks for the original procedural ice cue."""
from hashlib import sha256
from pathlib import Path
import sys
import tempfile
import wave

import numpy as np

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'blender'))
from procedural_fx import ice_reveal_samples, write_ice_reveal_wav

samples=ice_reveal_samples()
assert samples.ndim==1 and len(samples)==round(48000*1.4)
assert np.isfinite(samples).all()
assert .70<float(np.max(np.abs(samples)))<.73
assert .01<float(np.sqrt(np.mean(samples.astype(np.float64)**2)))<.35

with tempfile.TemporaryDirectory() as temp:
    first=write_ice_reveal_wav(Path(temp)/'first.wav')
    second=write_ice_reveal_wav(Path(temp)/'nested'/'second.wav')
    assert sha256(first.read_bytes()).digest()==sha256(second.read_bytes()).digest()
    with wave.open(str(first),'rb') as audio:
        assert (audio.getnchannels(),audio.getsampwidth(),audio.getframerate())==(1,2,48000)
        assert abs(audio.getnframes()/audio.getframerate()-1.4)<1/48000
        pcm=np.frombuffer(audio.readframes(audio.getnframes()),dtype='<i2')
    assert 0<int(np.max(np.abs(pcm)))<32760

sound_design=(ROOT/'blender'/'sound_design.py').read_text()
assert 'episode2/shock.wav' not in sound_design
assert 'FX procedural ice reveal shimmer' in sound_design
print('PASS: deterministic 1.4s 48 kHz mono PCM ice cue; no legacy shock.wav is used by the builder.')
