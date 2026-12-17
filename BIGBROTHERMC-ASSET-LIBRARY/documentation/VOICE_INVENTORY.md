# Voice inventory

All files are mono, 44.1 kHz, 16-bit PCM WAV. They are byte-identical to `origin/main` in the source repository.

| File | Duration | Role in source project | Confidence |
|---|---|---|---|
| `h.wav` | 14.58 s | Herobrine. `sound.py` uses it as role `h` with cut points at 0–14.58 s. | Confirmed by code |
| `s.wav` | 12.54 s | Steve. `sound.py` uses it as role `s`. | Confirmed by code |
| `lesson.wav` | 7.12 s | Herobrine's closing line, placed at 52.32 s in the Episode 1 mix. | Confirmed by code |
| `winter.wav` | 2.43 s | Not referenced by any source script. | Unknown |

The README describes the set as "two user-selected synthetic voice performances". It does not state the speech engine, the
speaker, or any license. Treat these as **synthetic voice output of unknown licence**.

Checksums (SHA-256):

```
2426549e1b18c3864a73da674f1838fd39b658d55a61d7fff0866d8fd89fa4ac  assets/voices/h.wav
38f9722b8930386f5200c55010f7eaacd7fed12ad606e89585fb3fc76607e44b  assets/voices/s.wav
b55e3b6a8049a897b501a25efd1df0b5c2aa03a0820a8a67afa4c1cd42d7671a  assets/voices/lesson.wav
654c930c0b7d6cc47811d80daba1c349ee9a29a05f0b4086b9e49453bfda2061  assets/voices/winter.wav
```

Not included: 14 voice-chat clips (`speak_*.wav`, `reply_*.mp3`, `voice_cmd_*.wav`) in Google Drive folders named
`voice`. These are unlabelled test outputs, not identified character recordings, and were not imported. See `MISSING_ASSETS.md`.
