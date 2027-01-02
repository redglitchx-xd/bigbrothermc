"""Reference-style block text overlays for the tilted 3D renders.
promo3d/raw/{tilt,wideTR,wideTL,posterT}.png -> promo/*-3d.png (same filenames, new art)."""
from PIL import Image, ImageDraw, ImageFont

BOLD = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"


def fit_font(draw, text, px_start, max_w, stroke):
    px = px_start
    while px > 10:
        f = ImageFont.truetype(BOLD, px)
        box = draw.textbbox((0, 0), text, font=f, stroke_width=stroke)
        if box[2] - box[0] <= max_w:
            return f, box
        px -= 4
    return f, box


def block_text(img, cx, top_y, text, px_start, c_top, c_bot, stroke, max_w,
               outline=(0, 0, 0, 255)):
    """Bold gradient text with thick outline, drop shadow and slight italic shear."""
    W, H = img.size
    probe = ImageDraw.Draw(img)
    f, box = fit_font(probe, text, px_start, max_w, stroke)
    twd, tht = box[2] - box[0], box[3] - box[1]
    x = int(cx - twd / 2 - box[0])
    y = int(top_y)

    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    # drop shadow
    so = max(4, stroke)
    d.text((x + so, y + so), text, font=f, fill=(0, 0, 0, 150),
           stroke_width=stroke, stroke_fill=(0, 0, 0, 150))
    # outline pass
    d.text((x, y), text, font=f, fill=(255, 255, 255, 255),
           stroke_width=stroke, stroke_fill=outline)
    # gradient fill clipped to glyph interior (no stroke)
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).text((x, y), text, font=f, fill=255)
    grad = Image.new("RGBA", (W, H))
    gd = ImageDraw.Draw(grad)
    span = max(1, tht)
    for i in range(span):
        fr = i / span
        col = tuple(int(c_top[k] + (c_bot[k] - c_top[k]) * fr) for k in range(3)) + (255,)
        gd.line([(0, y + i), (W, y + i)], fill=col)
    layer.paste(grad, (0, 0), mask)
    # italic shear around text center
    cy = y + tht / 2
    shear = 0.07
    layer = layer.transform((W, H), Image.AFFINE, (1, -shear, shear * cy, 0, 1, 0),
                            resample=Image.BICUBIC)
    img.paste(Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB"), (0, 0))
    return tht


def banner(raw, out, cx_frac):
    img = Image.open(raw).convert("RGB")
    W, H = img.size
    cx = W * cx_frac
    # "BIG BROTHER" + "MC" block centered in the 2560x1440 safe area (y 508..931)
    probe = ImageDraw.Draw(img)
    f1, b1 = fit_font(probe, "BIG BROTHER", 168, int(W * 0.46), 10)
    f2, b2 = fit_font(probe, "MC", 215, int(W * 0.46), 12)
    h1, h2 = b1[3] - b1[1], b2[3] - b2[1]
    total = h1 + int(h2 * 0.92)
    top = int((H - total) / 2)
    block_text(img, cx, top, "BIG BROTHER", 168, (215, 240, 255), (105, 165, 230),
               10, int(W * 0.46))
    block_text(img, cx, top + h1 - int(h2 * 0.08), "MC", 215,
               (255, 125, 90), (195, 28, 22), 12, int(W * 0.46),
               outline=(45, 5, 5, 255))
    img.save(out)
    print("saved", out)


def poster(raw, out):
    img = Image.open(raw).convert("RGB")
    W, H = img.size
    d = ImageDraw.Draw(img, "RGBA")
    bar_y = int(H * 0.79)
    for i in range(H - bar_y):
        d.line([(0, bar_y + i), (W, bar_y + i)],
               fill=(0, 0, 0, int(180 * ((i / (H - bar_y)) ** 1.4))))
    img = img.convert("RGB")
    block_text(img, W / 2, int(H * 0.825), "JOIN MY OFFICIAL", 80,
               (255, 255, 255), (200, 225, 255), 7, int(W * 0.9))
    block_text(img, W / 2, int(H * 0.885), "DISCORD", 110,
               (255, 230, 150), (240, 170, 60), 9, int(W * 0.9))
    img.save(out)
    print("saved", out)


Image.open("promo3d/raw/tilt.png").convert("RGB").save("promo/herobrine-pfp-3d.png")
print("saved promo/herobrine-pfp-3d.png")
banner("promo3d/raw/wideTR.png", "promo/youtube-banner-3d.png", 0.33)  # hero right
banner("promo3d/raw/wideTL.png", "promo/tiktok-banner-3d.png", 0.67)   # hero left
poster("promo3d/raw/posterT.png", "promo/discord-poster-3d.png")
