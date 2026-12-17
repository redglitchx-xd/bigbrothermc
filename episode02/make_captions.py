"""Episode 1-style captions: 8x8 glyphs from textures/ascii.png, wrapped to a 120px measure
(captions.js), white for Steve, #9af9ff for Herobrine, dark #150e12 outline. Writes RGBA PNG tiles
and captions.json with timings. Output scale is applied so the caption width matches Episode 1's
82.9% of the frame width."""
import bpy, json, os, numpy as np
ROOT = "/home/user/bigbrothermc"
OUT = "/home/user/bigbrothermc/episode02/captions"
os.makedirs(OUT, exist_ok=True)
img = bpy.data.images.load(os.path.join(ROOT, "textures/ascii.png"), check_existing=False)
W, H = img.size
px = np.array(img.pixels[:]).reshape(H, W, 4)[::-1]  # bottom-up -> top-down
alpha = px[:, :, 3] > 0.5
# glyph spacing table (captions.js): width = rightmost occupied column + 1 (min 3)
def glyph_box(n):
    x, y = (n % 16) * 8, (n // 16) * 8
    return x, y
glyphs = {}
for n in range(128):
    x, y = glyph_box(n)
    cell = alpha[y:y + 8, x:x + 8]
    cols = np.where(cell.any(axis=0))[0]
    w = (cols.max() + 1) if len(cols) else 3
    glyphs[n] = (x, y, int(w) or 3)
def glyph(c):
    return glyphs[ord(c) % 128]
def measure(text):
    return sum(glyph(c)[2] + 1 for c in text)
def wrap(text):
    words = text.split(" ")
    memo = {}
    def rec(start):
        if start in memo:
            return memo[start]
        if start == len(words):
            return 0, []
        best = (float("inf"), [])
        for n in range(start + 1, len(words) + 1):
            t = " ".join(words[start:n])
            size = measure(t)
            if size > 120:
                break
            rest_cost, rest = rec(n)
            cost = (120 - size) ** 2 + rest_cost
            if cost < best[0]:
                best = (cost, [t] + rest)
        memo[start] = best
        return best
    return rec(0)[1]
def tile(text, herobrine):
    rows = wrap(text)
    ht = len(rows) * 11 + 2
    canvas = np.zeros((ht, 126), dtype=np.uint8)
    for i, t in enumerate(rows):
        left = (126 - measure(t)) // 2 + 0
        for c in t:
            x, y, w = glyph(c)
            g = alpha[y:y + 8, x:x + 8]
            canvas[2 + i * 11:2 + i * 11 + 8, left:left + 8] |= g.astype(np.uint8)
            left += w + 1
    mask = canvas.copy()
    outline = np.zeros_like(mask)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1, 2):
            shifted = np.zeros_like(mask)
            ys, xs = slice(max(dy, 0), ht + min(dy, 0)), slice(max(dx, 0), 126 + min(dx, 0))
            yd, xd = slice(max(-dy, 0), ht + min(-dy, 0)), slice(max(-dx, 0), 126 + min(-dx, 0))
            shifted[ys, xs] = mask[yd, xd]
            outline |= shifted
    rgba = np.zeros((ht, 126, 4), dtype=np.uint8)
    fg = (154, 249, 255) if herobrine else (255, 255, 255)
    rgba[outline > 0, :3] = (21, 14, 18); rgba[outline > 0, 3] = 255
    rgba[mask > 0, :3] = fg; rgba[mask > 0, 3] = 255
    return rgba
DIAL = json.load(open(os.path.join(ROOT, "episode02/timeline.json")))["dialogue"]
meta = []
for d in DIAL:
    rgba = tile(d["text"], d["speaker"] == "HEROBRINE")
    h, w = rgba.shape[:2]
    # Scale to the Episode 1 caption width: 0.829 * 270 px frame / 126 px tile = ~1.77x
    scale = 1.77
    W2, H2 = int(round(w * scale)), int(round(h * scale))
    yy = (np.arange(H2) / scale).astype(int).clip(0, h - 1)
    xx = (np.arange(W2) / scale).astype(int).clip(0, w - 1)
    big = rgba[yy][:, xx]
    path = os.path.join(OUT, f"{d['id']}.png")
    im = bpy.data.images.new(f"cap_{d['id']}", W2, H2, alpha=True)
    arr = big[::-1].astype(np.float32).reshape(-1) / 255.0
    im.pixels = arr.tolist()
    im.filepath_raw = path
    im.file_format = "PNG"
    im.save()
    meta.append({"id": d["id"], "speaker": d["speaker"], "start_s": d["start_s"], "end_s": d["end_s"],
                 "text": d["text"], "png": path, "width": W2, "height": H2})
json.dump(meta, open(os.path.join(OUT, "captions.json"), "w"), indent=2)
print("CAPTIONS", len(meta))
