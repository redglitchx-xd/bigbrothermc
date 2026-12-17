"""Speaker-identity check: is each generated line closer to its own original reference?

Uses Resemblyzer (d-vector speaker encoder). Cosine similarity between embeddings.
A line passes if sim(line, own original) > sim(line, other original).
"""
import glob, json, os
import numpy as np
from resemblyzer import VoiceEncoder, preprocess_wav

enc = VoiceEncoder("cpu")
ORIG = {"STEVE": "voices/s.wav", "HEROBRINE": "voices/h.wav"}
emb = {k: enc.embed_utterance(preprocess_wav(v)) for k, v in ORIG.items()}
cos = lambda a, b: float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b)))
out = {"original_vs_original": {"s_vs_h": cos(emb["STEVE"], emb["HEROBRINE"])}, "lines": []}
passed = 0
for f in sorted(glob.glob("episode02/voice/xtts_out/D*.wav")):
    sp = "STEVE" if "_STEVE" in f else "HEROBRINE"
    other = "HEROBRINE" if sp == "STEVE" else "STEVE"
    e = enc.embed_utterance(preprocess_wav(f))
    own, oth = cos(e, emb[sp]), cos(e, emb[other])
    ok = own > oth
    passed += ok
    out["lines"].append({"file": os.path.basename(f), "character": sp, "sim_own": round(own, 4), "sim_other": round(oth, 4), "match": bool(ok)})
    print(f"{os.path.basename(f):22s} own={own:.3f} other={oth:.3f} {'PASS' if ok else 'FAIL'}", flush=True)
out["passed"] = passed; out["total"] = len(out["lines"])
json.dump(out, open("episode02/voice/xtts_out/speaker_check.json", "w"), indent=2)
print(f"speaker-check passed {passed}/{out['total']}; original s-vs-h similarity {out['original_vs_original']['s_vs_h']:.3f}")
