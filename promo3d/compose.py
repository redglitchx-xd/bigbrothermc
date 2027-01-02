"""Text overlays for the 3D Herobrine promo renders (promo3d/raw/*.png -> promo/*-3d.png)."""
from PIL import Image, ImageDraw, ImageFont

BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def centered_text(img, y, text, px_start, fill, stroke=6, cx=None, max_w=None):
    W = img.width
    d = ImageDraw.Draw(img)
    limit = max_w if max_w else int(W * 0.92)
    px = px_start
    while px > 10:
        f = ImageFont.truetype(BOLD, px)
        box = d.textbbox((0, 0), text, font=f, stroke_width=stroke)
        if box[2] - box[0] <= limit:
            break
        px -= 4
    twd = box[2] - box[0]
    x = (cx - twd / 2 if cx is not None else (W - twd) / 2) - box[0]
    d.text((x, y), text, font=f, fill=fill, stroke_width=stroke,
           stroke_fill=(0, 0, 0, 235))
    return box[3] - box[1]


def banner(raw, out, cx_frac):
    img = Image.open(raw).convert("RGB")
    W, H = img.size
    cx = int(W * cx_frac)
    # inside YouTube safe area (1546x423 centered: y 508..931 at 1440p)
    centered_text(img, int(H * 0.415), "HEROBRINE", 128, (255, 255, 255), 9,
                  cx=cx, max_w=int(W * 0.42))
    centered_text(img, int(H * 0.525), "BIGBROTHERMC", 62, (255, 214, 110), 6,
                  cx=cx, max_w=int(W * 0.42))
    img.save(out)
    print("saved", out)


def poster(raw, out):
    img = Image.open(raw).convert("RGB")
    W, H = img.size
    d = ImageDraw.Draw(img, "RGBA")
    bar_y = int(H * 0.80)
    for i in range(H - bar_y):
        a = int(175 * ((i / (H - bar_y)) ** 1.4))
        d.line([(0, bar_y + i), (W, bar_y + i)], fill=(0, 0, 0, a))
    centered_text(img, int(H * 0.845), "JOIN MY OFFICIAL", 72, (255, 255, 255), 7)
    centered_text(img, int(H * 0.895), "DISCORD", 92, (255, 214, 110), 8)
    img.save(out)
    print("saved", out)


pfp = Image.open("promo3d/raw/pfp.png").convert("RGB")
pfp.save("promo/herobrine-pfp-3d.png")
print("saved promo/herobrine-pfp-3d.png")

banner("promo3d/raw/wideR.png", "promo/youtube-banner-3d.png", 0.32)   # hero right, text left
banner("promo3d/raw/wideL.png", "promo/tiktok-banner-3d.png", 0.68)    # hero left, text right
poster("promo3d/raw/poster.png", "promo/discord-poster-3d.png")
