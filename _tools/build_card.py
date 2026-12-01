import os, sys
from PIL import Image, ImageDraw, ImageFont
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

sys.stdout.reconfigure(encoding="utf-8")

FONT = r"D:\雷达\mammal\proto\font"
IMG = r"D:\雷达\mammal\proto\img"
OUT = r"D:\雷达\mammal\proto\cards"
os.makedirs(OUT, exist_ok=True)

# ---- static instances so PIL can pick a weight ----
def instance(src, wght, name):
    dst = os.path.join(FONT, name)
    if os.path.exists(dst):
        return dst
    f = TTFont(os.path.join(FONT, src))
    instantiateVariableFont(f, {"wght": wght}, inplace=True, updateFontNames=False)
    f.save(dst)
    return dst

SERIF_300 = instance("fraunces.ttf", 300, "fraunces-300.ttf")
SANS_500 = instance("inter-tight.ttf", 500, "inter-500.ttf")
SANS_600 = instance("inter-tight.ttf", 600, "inter-600.ttf")

CARD = {
    "brand": "World Mammals",
    "taxon": "FELIDAE \u00b7 PANTHERA",
    "name": "Tiger",
    "binomial": "Panthera tigris",
    "meta": "ENDANGERED \u00b7 14 COUNTRIES \u00b7 INDOMALAYA & PALEARCTIC",
    "credit": "Photograph Gurung pratap \u00b7 CC BY-SA 4.0",
    "code": "worldmammals.com \u00b7 World Atlas \u00b7 2026",
}

photo = Image.open(os.path.join(IMG, "tiger-1920.jpg")).convert("RGB")


def cover(w, h, bias):
    r = max(w / photo.width, h / photo.height)
    dw, dh = int(photo.width * r + 0.5), int(photo.height * r + 0.5)
    im = photo.resize((dw, dh), Image.LANCZOS)
    x = (w - dw) // 2
    y = int((h - dh) * bias)
    return im.crop((-x, -y, -x + w, -y + h))


def spaced(d, xy, text, font, fill, sp=0.0, anchor="ls"):
    if sp == 0:
        d.text(xy, text, font=font, fill=fill, anchor=anchor)
        return
    x, y = xy
    total = sum(d.textlength(c, font=font) + sp for c in text) - sp
    if anchor[0] == "r":
        x -= total
    for c in text:
        d.text((x, y), c, font=font, fill=fill, anchor="l" + anchor[1])
        x += d.textlength(c, font=font) + sp


def vgrad(size, stops):
    w, h = size
    g = Image.new("L", (1, h))
    for i in range(h):
        t = i / max(1, h - 1)
        val = 0
        for (p0, v0), (p1, v1) in zip(stops, stops[1:]):
            if p0 <= t <= p1:
                k = (t - p0) / max(1e-6, p1 - p0)
                val = v0 + (v1 - v0) * k
                break
        g.putpixel((0, i), int(val))
    return g.resize((w, h))


def scrim(im, stops, colour=(6, 10, 7)):
    w, h = im.size
    mask = vgrad((w, h), stops)
    layer = Image.new("RGB", (w, h), colour)
    return Image.composite(layer, im, mask)



def radial_scrim(im, cx, cy, r, max_alpha):
    """Darken towards (cx, cy) — the left foot of the card, under the type."""
    w, h = im.size
    q = 4
    sw, sh = max(1, w // q), max(1, h // q)
    mask = Image.new("L", (sw, sh), 0)
    px = mask.load()
    for y in range(sh):
        dy = (y * q - cy) / r
        for x in range(sw):
            dx = (x * q - cx) / r
            d = (dx * dx + dy * dy) ** 0.5
            if d < 1:
                px[x, y] = int(max_alpha * (1 - d) ** 1.6)
    mask = mask.resize((w, h), Image.BILINEAR)
    layer = Image.new("RGB", (w, h), (6, 10, 7))
    return Image.composite(layer, im, mask)

def wide():
    W, H = 1200, 628
    s = W / 1200
    pad = 64 * s
    im = cover(W, H, 0.38)
    im = scrim(im, [(0.0, 0), (0.10, 0), (0.38, 168), (1.0, 250)])
    im = radial_scrim(im, W * 0.02, H * 1.0, H * 1.12, 238)
    d = ImageDraw.Draw(im)
    f_brand = ImageFont.truetype(SERIF_300, int(26 * s))
    f_name = ImageFont.truetype(SERIF_300, int(96 * s))
    f_bin = ImageFont.truetype(SERIF_300, int(31 * s))
    f_kick = ImageFont.truetype(SANS_600, int(15 * s))
    f_meta = ImageFont.truetype(SANS_600, int(16 * s))
    f_small = ImageFont.truetype(SANS_500, int(13 * s))

    d.text((pad, 86 * s), CARD["brand"], font=f_brand, fill=(244, 240, 230), anchor="ls")
    wbr = d.textlength(CARD["brand"], font=f_brand)
    d.text((pad + wbr + 1, 86 * s), ".", font=f_brand, fill=(207, 174, 116), anchor="ls")

    baseY = H - 52 * s
    d.rectangle([pad, baseY - 266 * s, pad + 46 * s, baseY - 265 * s], fill=(207, 174, 116))
    spaced(d, (pad, baseY - 246 * s), CARD["taxon"], f_kick, (207, 174, 116), 2.2 * s)
    d.text((pad, baseY - 168 * s), CARD["name"], font=f_name, fill=(251, 248, 241), anchor="ls")
    d.text((pad, baseY - 82 * s), CARD["binomial"], font=f_bin, fill=(222, 217, 201), anchor="ls")
    spaced(d, (pad, baseY - 36 * s), CARD["meta"], f_meta, (211, 207, 190), 2.4 * s)
    spaced(d, (pad, baseY), CARD["credit"], f_small, (168, 165, 150), 2.2 * s)
    spaced(d, (W - pad, H - 26 * s), CARD["code"], f_small, (143, 141, 127), 1.6 * s, anchor="rs")
    p = os.path.join(OUT, "panthera-tigris-1200x628.png")
    im.save(p, optimize=True)
    im.save(os.path.join(OUT, "panthera-tigris-1200x628.jpg"), quality=88, optimize=True)
    return p, im.size


def tall():
    W, H = 1000, 1500
    s = 0.95
    pad = 56
    photoH = int(H * 0.62)
    im = Image.new("RGB", (W, H), (13, 18, 13))
    im.paste(cover(W, photoH, 0.42), (0, 0))
    top = im.crop((0, 0, W, photoH))
    top = scrim(top, [(0.0, 191), (0.5, 0)])
    im.paste(top, (0, 0))

    d = ImageDraw.Draw(im)
    f_brand = ImageFont.truetype(SERIF_300, int(26 * s))
    f_name = ImageFont.truetype(SERIF_300, int(118 * s))
    f_bin = ImageFont.truetype(SERIF_300, int(36 * s))
    f_kick = ImageFont.truetype(SANS_600, int(16 * s))
    f_meta = ImageFont.truetype(SANS_600, int(17 * s))
    f_small = ImageFont.truetype(SANS_500, int(13 * s))

    by = 70 + 22
    d.text((pad, by), CARD["brand"], font=f_brand, fill=(244, 240, 230), anchor="ls")
    wbr = d.textlength(CARD["brand"], font=f_brand)
    d.text((pad + wbr + 1, by), ".", font=f_brand, fill=(207, 174, 116), anchor="ls")

    block_h = 330 * s
    y0 = photoH + (H - photoH - block_h) / 2
    spaced(d, (pad, y0), CARD["taxon"], f_kick, (207, 174, 116), 3 * s)
    d.text((pad, y0 + 120 * s), CARD["name"], font=f_name, fill=(251, 248, 241), anchor="ls")
    d.text((pad, y0 + 216 * s), CARD["binomial"], font=f_bin, fill=(222, 217, 201), anchor="ls")
    spaced(d, (pad, y0 + 272 * s), CARD["meta"], f_meta, (207, 203, 186), 2.4 * s)
    spaced(d, (pad, y0 + 330 * s), CARD["credit"], f_small, (143, 141, 127), 2 * s)
    spaced(d, (W - pad, y0 + 330 * s), CARD["code"], ImageFont.truetype(SANS_500, int(11 * s)),
           (143, 141, 127), 1.6 * s, anchor="rs")
    p = os.path.join(OUT, "panthera-tigris-1000x1500.png")
    im.save(p, optimize=True)
    im.save(os.path.join(OUT, "panthera-tigris-1000x1500.jpg"), quality=88, optimize=True)
    return p, im.size


for fn in (wide, tall):
    p, size = fn()
    print("%-52s %sx%s  %.0f KB" % (os.path.basename(p), size[0], size[1], os.path.getsize(p) / 1024))
