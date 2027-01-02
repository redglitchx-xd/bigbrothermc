"""Summer-evening promo finals: real MC font (pack ascii.png atlas, same as episode
captions) styled like the Christmas logo refs — gradient fill, thick outline,
inner highlight ring on MC, solid drop shadow, slight tilt. Plus vignette."""
from PIL import Image, ImageFilter, ImageOps, ImageChops

# ---------- MC font from textures/ascii.png (128x128, 8x8 cells, white on transparent) ----------
ATLAS = Image.open("textures/ascii.png").convert("RGBA")


def glyph_mask(ch):
    n = ord(ch)
    x0, y0 = (n % 16) * 8, (n // 16) * 8
    cell = ATLAS.crop((x0, y0, x0 + 8, y0 + 8)).split()[3]
    return cell.point(lambda a: 255 if a > 100 else 0)


GLYPHS = {}
WIDTHS = {}
for n in range(128):
    c = chr(n)
    m = glyph_mask(c)
    GLYPHS[c] = m
    w = 0
    for x in range(8):
        if m.crop((x, 0, x + 1, 8)).getbbox():
            w = x + 1
    WIDTHS[c] = w or 3


def text_units(text):
    return sum(WIDTHS[c] + 1 for c in text) - 1


def render_mask(text, scale):
    w = text_units(text) * scale
    h = 8 * scale
    mask = Image.new("L", (w, h), 0)
    cx = 0
    for c in text:
        g = GLYPHS[c].resize((8 * scale, 8 * scale), Image.NEAREST)
        mask.paste(g, (cx, 0), g)
        cx += (WIDTHS[c] + 1) * scale
    return mask


def lerp3(a, b, c, t):
    if t < 0.5:
        f = t * 2
        return tuple(int(a[i] + (b[i] - a[i]) * f) for i in range(3))
    f = (t - 0.5) * 2
    return tuple(int(b[i] + (c[i] - b[i]) * f) for i in range(3))


def styled_block(text, target_w, c_top, c_mid, c_bot, outline_rgb, inner_rgb=None,
                 angle=-4.0):
    """Returns (RGBA block image, scale) for one styled MC-font line."""
    units = text_units(text)
    scale = max(2, round(target_w / units))
    mask = render_mask(text, scale)
    ow = max(2, scale // 2)                      # outline thickness px
    pad = ow + scale                             # room for outline + shadow
    W, H = mask.width + pad * 2, mask.height + pad * 2
    big = Image.new("L", (W, H), 0)
    big.paste(mask, (pad, pad))
    outline_m = big.filter(ImageFilter.MaxFilter(2 * ow + 1))

    layer = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    # solid drop shadow (offset down-right)
    sh_off = max(3, scale // 3)
    sh = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    shm = Image.new("L", (W, H), 0)
    shm.paste(outline_m, (sh_off, sh_off))
    sh.putalpha(shm.point(lambda a: int(a * 0.72)))
    layer.alpha_composite(sh)
    # outline
    om = Image.new("RGBA", (W, H), outline_rgb + (255,))
    layer.alpha_composite(Image.composite(om, Image.new("RGBA", (W, H), (0, 0, 0, 0)), outline_m))
    # vertical 3-stop gradient fill inside glyphs
    grad = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gd = grad.load()
    y0, y1 = pad, pad + mask.height
    gr = Image.new("RGB", (1, mask.height))
    gp = gr.load()
    for yy in range(mask.height):
        gp[0, yy] = lerp3(c_top, c_mid, c_bot, yy / max(1, mask.height - 1))
    grad = ImageOps.pad(gr.resize((W, mask.height)), (W, H), color=(0, 0, 0))
    # paste gradient rows at y0 via crop trick: build full-size then mask
    full = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    strip = gr.resize((W, mask.height)).convert("RGBA")
    full.paste(strip, (0, y0))
    layer.alpha_composite(Image.composite(full, Image.new("RGBA", (W, H), (0, 0, 0, 0)), big))
    # inner ring (e.g. gold line inside MC)
    if inner_rgb:
        iw = max(1, scale // 4)
        eroded = big.filter(ImageFilter.MinFilter(2 * iw + 1))
        ring = ImageChops.subtract(big, eroded)
        ring_img = Image.new("RGBA", (W, H), inner_rgb + (255,))
        layer.alpha_composite(Image.composite(ring_img, Image.new("RGBA", (W, H), (0, 0, 0, 0)), ring))
    if angle:
        layer = layer.rotate(angle, resample=Image.NEAREST, expand=True)
    return layer, scale


def paste_center(base, block, cx, cy):
    x = int(cx - block.width / 2)
    y = int(cy - block.height / 2)
    base.alpha_composite(block, (x, y))


def vignette(img, strength=0.30):
    W, H = img.size
    m = Image.new("L", (W, H), 0)
    px = m.load()
    cx, cy = W / 2, H / 2
    maxd = (cx * cx + cy * cy) ** 0.5
    for yy in range(H):
        for xx in range(W):
            d = ((xx - cx) ** 2 + (yy - cy) ** 2) ** 0.5 / maxd
            px[xx, yy] = int(255 * strength * max(0.0, d - 0.45) / 0.55)
    black = Image.new("RGB", (W, H), (8, 4, 10))
    return Image.composite(black, img, m)


def banner(raw, out, cx_frac, cy_frac=0.465):
    img = vignette(Image.open(raw).convert("RGB")).convert("RGBA")
    W, H = img.size
    cx, cy = W * cx_frac, H * cy_frac
    big, s1 = styled_block("BIG BROTHER", int(W * 0.43),
                           (246, 252, 255), (170, 215, 250), (95, 160, 235),
                           (12, 20, 44))
    mc, s2 = styled_block("MC", int(W * 0.175),
                          (255, 190, 100), (255, 100, 42), (195, 28, 20),
                          (52, 6, 6), inner_rgb=(255, 205, 70))
    total_h = big.height + mc.height * 0.86
    paste_center(img, big, cx, cy - total_h / 2 + big.height / 2)
    paste_center(img, mc, cx, cy + total_h / 2 - mc.height / 2)
    img.convert("RGB").save(out)
    print("saved", out)


def poster(raw, out):
    img = Image.open(raw).convert("RGB")
    W, H = img.size
    # bottom gradient bar
    bar = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    bd = bar.load()
    y0 = int(H * 0.775)
    for yy in range(y0, H):
        t = (yy - y0) / (H - y0)
        a = int(200 * t ** 1.3)
        for xx in range(W):
            bd[xx, yy] = (5, 4, 14, a)
    img = Image.alpha_composite(img.convert("RGBA"), bar)
    img = vignette(img.convert("RGB")).convert("RGBA")
    join, _ = styled_block("JOIN MY OFFICIAL", int(W * 0.88),
                           (255, 255, 255), (205, 240, 255), (140, 205, 250),
                           (10, 18, 38), angle=-2.0)
    disc, _ = styled_block("DISCORD", int(W * 0.72),
                           (255, 240, 175), (255, 205, 95), (238, 158, 40),
                           (58, 34, 2), angle=-2.0)
    cy = H * 0.855
    paste_center(img, join, W / 2, cy - disc.height * 0.36)
    paste_center(img, disc, W / 2, cy + join.height * 0.30)
    img.convert("RGB").save(out)
    print("saved", out)


pfp = vignette(Image.open("promo3d/raw/tilt.png").convert("RGB"), 0.26)
pfp.save("promo/herobrine-pfp-3d.png")
print("saved promo/herobrine-pfp-3d.png")
banner("promo3d/raw/wideTR.png", "promo/youtube-banner-3d.png", 0.315)
banner("promo3d/raw/wideTL.png", "promo/tiktok-banner-3d.png", 0.685)
poster("promo3d/raw/posterT.png", "promo/discord-poster-3d.png")
