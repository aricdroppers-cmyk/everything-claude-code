"""Generate expression textures for blocky toy characters.

Each expression gets 3 variants: closed mouth (0), open/talking mouth (1), blink (2).
Index in the atlas = expr_index * 3 + variant. Output: transparent PNGs.
"""
import math
import os
import sys

from PIL import Image, ImageDraw, ImageFilter

S = 1024  # draw size (downsampled to 512 for AA)
EXPRS = ["neutral", "happy", "surprised", "smug", "worried", "determined", "suspicious", "shocked", "proud", "bored", "laugh", "yawn"]
INK = (34, 26, 24, 255)
WHITE = (255, 255, 255, 255)
TONGUE = (236, 96, 106, 255)
MOUTH_IN = (96, 30, 36, 255)
BLUSH = (255, 120, 130, 110)


def eye_oval(d, cx, cy, w, h, look=(0, 0)):
    d.ellipse([cx - w, cy - h, cx + w, cy + h], fill=INK)
    # highlights
    hx, hy = cx - w * 0.35 + look[0], cy - h * 0.45 + look[1]
    r = w * 0.38
    d.ellipse([hx - r, hy - r, hx + r, hy + r], fill=WHITE)
    r2 = w * 0.16
    d.ellipse([cx + w * 0.3 - r2, cy + h * 0.35 - r2, cx + w * 0.3 + r2, cy + h * 0.35 + r2], fill=WHITE)


def arc_line(d, pts, width):
    d.line(pts, fill=INK, width=width, joint="curve")
    for p in (pts[0], pts[-1]):
        d.ellipse([p[0] - width / 2, p[1] - width / 2, p[0] + width / 2, p[1] + width / 2], fill=INK)


def curve(cx, cy, w, h, n=24, a0=0, a1=math.pi):
    """Points along an ellipse arc (screen coords, +y down)."""
    return [(cx + w * math.cos(a0 + (a1 - a0) * i / (n - 1)), cy + h * math.sin(a0 + (a1 - a0) * i / (n - 1))) for i in range(n)]


def brow(d, cx, cy, ang, length=95, width=30):
    dx, dy = math.cos(ang) * length / 2, math.sin(ang) * length / 2
    arc_line(d, [(cx - dx, cy - dy), (cx + dx, cy + dy)], width)


def mouth_smile(d, cx, cy, w=110, h=50, width=26):
    arc_line(d, curve(cx, cy, w, h, a0=math.radians(20), a1=math.radians(160)), width)


def mouth_open(d, cx, cy, w=95, h=80, tongue=True):
    box = [cx - w, cy - h * 0.25, cx + w, cy + h]
    d.chord([cx - w, cy - h, cx + w, cy + h], 0, 180, fill=MOUTH_IN, outline=INK, width=18)
    if tongue:
        d.ellipse([cx - w * 0.55, cy + h * 0.35, cx + w * 0.55, cy + h * 1.15], fill=TONGUE)
        d.chord([cx - w, cy - h, cx + w, cy + h], 0, 180, outline=INK, width=18)
    # top teeth strip
    d.rectangle([cx - w * 0.7, cy + 6, cx + w * 0.7, cy + 26], fill=WHITE)


def mouth_o(d, cx, cy, w=48, h=62):
    d.ellipse([cx - w, cy - h, cx + w, cy + h], fill=MOUTH_IN, outline=INK, width=16)
    d.ellipse([cx - w * 0.5, cy + h * 0.05, cx + w * 0.5, cy + h * 0.8], fill=TONGUE)


def mouth_flat(d, cx, cy, w=70, width=24):
    arc_line(d, [(cx - w, cy), (cx + w, cy)], width)


def mouth_smirk(d, cx, cy):
    arc_line(d, curve(cx + 20, cy - 10, 80, 30, a0=math.radians(10), a1=math.radians(120)), 24)


def mouth_wavy(d, cx, cy):
    pts = [(cx - 80 + i * 8, cy + 10 * math.sin(i * 0.55)) for i in range(21)]
    arc_line(d, pts, 22)


def closed_eye(d, cx, cy, happy=False):
    if happy:  # ^ shape
        arc_line(d, curve(cx, cy + 20, 48, 40, a0=math.radians(200), a1=math.radians(340)), 26)
    else:
        arc_line(d, curve(cx, cy - 10, 46, 22, a0=math.radians(20), a1=math.radians(160)), 24)


def draw(expr, variant):
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    ex, ey = 175, 430  # eye offset from center x, eye y
    lx, rx = S / 2 - ex, S / 2 + ex
    my = 690
    blink = variant == 2
    talk = variant == 1

    # cheeks
    if expr in ("happy", "proud"):
        for x in (lx - 40, rx + 40):
            d.ellipse([x - 70, 560, x + 70, 630], fill=BLUSH)

    # eyes
    if blink:
        closed_eye(d, lx, ey)
        closed_eye(d, rx, ey)
    elif expr == "happy":
        closed_eye(d, lx, ey, happy=True)
        closed_eye(d, rx, ey, happy=True)
    elif expr == "surprised":
        eye_oval(d, lx, ey, 52, 74)
        eye_oval(d, rx, ey, 52, 74)
    elif expr == "shocked":
        for x in (lx, rx):
            d.ellipse([x - 70, ey - 70, x + 70, ey + 70], fill=WHITE, outline=INK, width=16)
            d.ellipse([x - 22, ey - 22, x + 22, ey + 22], fill=INK)
    elif expr in ("laugh", "yawn"):
        closed_eye(d, lx, ey, happy=(expr == "laugh"))
        closed_eye(d, rx, ey, happy=(expr == "laugh"))
        if expr == "laugh":
            for x, sg in ((lx - 85, -1), (rx + 85, 1)):
                d.ellipse([x - 22, ey + 10, x + 22, ey + 70], fill=(120, 200, 255, 255), outline=INK, width=8)
    elif expr in ("smug", "suspicious", "bored"):
        for x in (lx, rx):
            eye_oval(d, x, ey + 10, 44, 56)
            # heavy lid
            lid = {"smug": 26, "suspicious": 38, "bored": 50}[expr]
            d.rectangle([x - 70, ey - 90, x + 70, ey + 10 - 56 + lid * 1.5], fill=(0, 0, 0, 0))
            arc_line(d, [(x - 58, ey - 46 + lid * 1.5), (x + 58, ey - 46 + lid * 1.5)], 22)
    else:
        eye_oval(d, lx, ey, 44, 64)
        eye_oval(d, rx, ey, 44, 64)

    # brows
    by = ey - 125
    if expr == "surprised" or expr == "shocked":
        brow(d, lx, by - 30, math.radians(-12))
        brow(d, rx, by - 30, math.radians(12))
    elif expr == "worried":
        brow(d, lx, by, math.radians(-22))
        brow(d, rx, by, math.radians(22))
    elif expr == "determined":
        brow(d, lx, by + 20, math.radians(22))
        brow(d, rx, by + 20, math.radians(-22))
    elif expr == "smug":
        brow(d, lx, by + 10, math.radians(8))
        brow(d, rx, by - 25, math.radians(-14))
    elif expr == "suspicious":
        brow(d, lx, by + 25, math.radians(16))
        brow(d, rx, by + 5, math.radians(-4))
    elif expr == "bored":
        brow(d, lx, by + 30, math.radians(-2))
        brow(d, rx, by + 30, math.radians(2))
    elif expr == "laugh":
        brow(d, lx, by - 35, math.radians(-14))
        brow(d, rx, by - 35, math.radians(14))
    elif expr == "yawn":
        brow(d, lx, by - 15, math.radians(-10))
        brow(d, rx, by - 15, math.radians(10))
    elif expr == "proud":
        brow(d, lx, by - 10, math.radians(-6))
        brow(d, rx, by - 10, math.radians(6))
    else:
        brow(d, lx, by, math.radians(-4))
        brow(d, rx, by, math.radians(4))

    # mouth
    cx = S / 2
    if expr == "laugh":
        mouth_open(d, cx, my - 30, 130 if not talk else 115, 120 if not talk else 80)
    elif expr == "yawn":
        mouth_o(d, cx, my + 20, 70 if not talk else 80, 140 if not talk else 120)
    elif talk:
        if expr in ("surprised", "shocked"):
            mouth_o(d, cx, my + 10, 60, 78)
        elif expr in ("worried", "suspicious", "determined", "bored"):
            mouth_open(d, cx, my - 10, 70, 55, tongue=False)
        else:
            mouth_open(d, cx, my - 20, 95, 85)
    else:
        if expr in ("happy", "proud"):
            mouth_open(d, cx, my - 20, 100, 90) if expr == "happy" else mouth_smile(d, cx, my - 40, 110, 55)
        elif expr == "surprised":
            mouth_o(d, cx, my + 10, 40, 50)
        elif expr == "shocked":
            mouth_o(d, cx, my + 10, 60, 90)
        elif expr == "smug":
            mouth_smirk(d, cx, my - 30)
        elif expr == "worried":
            mouth_wavy(d, cx, my)
        elif expr in ("determined", "suspicious"):
            mouth_flat(d, cx, my - 10)
        elif expr == "bored":
            mouth_flat(d, cx, my + 5, w=60)
        else:
            mouth_smile(d, cx, my - 40, 90, 40)

    img = img.resize((512, 512), Image.LANCZOS)
    return img


def main(out):
    os.makedirs(out, exist_ok=True)
    idx = 0
    for e in EXPRS:
        for v in range(3):
            draw(e, v).save(os.path.join(out, f"face_{idx:02d}.png"))
            idx += 1
    # contact sheet for review
    sheet = Image.new("RGBA", (512 * 3, 512 * len(EXPRS)), (240, 200, 160, 255))
    for i in range(idx):
        im = Image.open(os.path.join(out, f"face_{i:02d}.png"))
        sheet.alpha_composite(im, ((i % 3) * 512, (i // 3) * 512))
    sheet.resize((768, 256 * len(EXPRS))).save(os.path.join(out, "_sheet.png"))
    rows = (idx + 6) // 7
    atlas = Image.new("RGBA", (7 * 256, rows * 256), (0, 0, 0, 0))
    for i in range(idx):
        im = Image.open(os.path.join(out, f"face_{i:02d}.png")).resize((256, 256), Image.LANCZOS)
        atlas.paste(im, ((i % 7) * 256, (rows - 1 - i // 7) * 256))
    atlas.save(os.path.join(out, "atlas.png"))
    print("atlas rows", rows)


if __name__ == "__main__":
    main(sys.argv[1])
