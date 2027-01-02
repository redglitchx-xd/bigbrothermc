"""Episode 1-style captions for Episode 02 (Pillow, no Blender required).

Uses the same 8x8 glyph atlas (textures/ascii.png), 120 px wrap measure,
126 px tile, #150e12 outline, white Steve / #9af9ff Herobrine colours and
0.829 * frame-width scale as captions.js in Episode 1.
Writes captions/D01.png..D10.png and captions/captions.json.
"""
import json
import os
import numpy as np
from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
OUT = os.path.join(HERE, "captions")
SCALE = 1.77  # 126 px tile -> 223 px = 82.6% of a 270 px frame (Episode 1 placement)
os.makedirs(OUT, exist_ok=True)

atlas = np.array(Image.open(os.path.join(ROOT, "textures", "ascii.png")).convert("RGBA"))
alpha = atlas[:, :, 3] > 127

# captions.js builds the advance table from the rightmost occupied column of each 8x8 cell.
glyphs = {}
for n in range(128):
    x, y = (n % 16) * 8, (n // 16) * 8
    cols = np.where(alpha[y:y + 8, x:x + 8].any(axis=0))[0]
    glyphs[n] = (x, y, int(cols.max() + 1) if len(cols) else 3)


def glyph(c):
    return glyphs[ord(c) % 128]


def measure(text):
    return sum(glyph(c)[2] + 1 for c in text)


def wrap(text):
    """Balance lines by pixel width, avoiding one-word orphans (captions.js)."""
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
    for i, row in enumerate(rows):
        left = round((126 - measure(row)) / 2)
        for c in row:
            x, y, w = glyph(c)
            g = alpha[y:y + 8, x:x + 8]
            canvas[2 + i * 11:2 + i * 11 + 8, left:left + 8] |= g.astype(np.uint8)
            left += w + 1
    # Outline: 3x4 offset (-1..1, -1..2), filled with #150e12 behind the glyphs.
    outline = np.zeros_like(canvas)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1, 2):
            ys, xs = slice(max(dy, 0), ht + min(dy, 0)), slice(max(dx, 0), 126 + min(dx, 0))
            yd, xd = slice(max(-dy, 0), ht + min(-dy, 0)), slice(max(-dx, 0), 126 + min(-dx, 0))
            shift = np.zeros_like(canvas)
            shift[ys, xs] = canvas[yd, xd]
            outline |= shift
    rgba = np.zeros((ht, 126, 4), dtype=np.uint8)
    fg = (154, 249, 255) if herobrine else (255, 255, 255)
    rgba[outline > 0, :3] = (21, 14, 18)
    rgba[outline > 0, 3] = 255
    rgba[canvas > 0, :3] = fg
    rgba[canvas > 0, 3] = 255
    # Nearest-neighbour upscale keeps the pixel-art edges crisp.
    h2, w2 = round(ht * SCALE), round(126 * SCALE)
    big = rgba[(np.arange(h2) / SCALE).astype(int).clip(0, ht - 1)][:,
               (np.arange(w2) / SCALE).astype(int).clip(0, 125)]
    return Image.fromarray(big, "RGBA")


def main():
    dialogue = json.load(open(os.path.join(HERE, "timeline.json")))["dialogue"]
    meta = []
    for d in dialogue:
        im = tile(d["text"], d["speaker"] == "HEROBRINE")
        path = os.path.join(OUT, f"{d['id']}.png")
        im.save(path)
        meta.append({
            "id": d["id"], "speaker": d["speaker"],
            "start_s": d["start_s"], "end_s": d["end_s"], "text": d["text"],
            "png": path, "width": im.width, "height": im.height,
        })
    json.dump(meta, open(os.path.join(OUT, "captions.json"), "w"), indent=2)
    print("CAPTIONS", len(meta), [m["height"] for m in meta])


if __name__ == "__main__":
    main()
