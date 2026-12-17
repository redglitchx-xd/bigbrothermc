"""Reference-conditioned dialogue generation with XTTS v2 (Coqui).

Steve uses voices/s.wav and Herobrine uses voices/h.wav as speaker references.
Each line is synthesised as new text in that reference voice.
Run from the repository root.
"""
import json, os, sys
os.environ.setdefault("COQUI_TOS_AGREED", "1")
import torch
from TTS.api import TTS

REFS = {"STEVE": "voices/s.wav", "HEROBRINE": "voices/h.wav"}
OUT = "episode02/voice/xtts_out"
os.makedirs(OUT, exist_ok=True)
lines = json.load(open("episode02/voice/lines.json", encoding="utf-8"))
tts = TTS("tts_models/multilingual/multi-dataset/xtts_v2", gpu=torch.cuda.is_available())
report = []
for L in lines:
    path = f"{OUT}/{L['id']}_{L['speaker']}.wav"
    tts.tts_to_file(text=L["text"], speaker_wav=REFS[L["speaker"]], language="en", file_path=path)
    report.append({"id": L["id"], "speaker": L["speaker"], "reference": REFS[L["speaker"]], "file": path, "bytes": os.path.getsize(path)})
    print("wrote", path, flush=True)
json.dump(report, open(f"{OUT}/report.json", "w"), indent=2)
print("DONE", len(report), file=sys.stderr)
