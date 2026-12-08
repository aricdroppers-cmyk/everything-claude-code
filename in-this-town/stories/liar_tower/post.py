"""Post config for 'The Liar Tower'."""
import math
import os

from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
SHOT_ORDER = [f"s{i:02d}" for i in range(1, 30)]
BPM = 112
MUSIC_GAIN = 0.32
TAIL = 0.0

TRANSITIONS = {
    "s03": "right", "s04": "up", "s05": "up", "s06": "up", "s07": "down", "s08": "right", "s09": "left",
    "s12": "flash", "s14": "up", "s15": "right", "s16": "left", "s18": "right", "s19": "up", "s20": "down",
    "s21": "right", "s22": "up", "s24": "up", "s29": "right",
}


def fx(tm):
    e = []
    tn = tm.w("guy2", "now", which=1)
    e.append(("speed", tn - 0.05, tn + 0.55, 1.0))
    e.append(("speed", tm.s("rules"), tm.s("rules") + 0.5, 0.8))
    e.append(("speed", tm.w("mayor", "rocket"), tm.s("grandma"), 1.0))
    e.append(("shake", tm.w("mayor", "rocket"), tm.s("grandma"), 6))
    t62 = tm.w("grandma2", "sixty")
    e.append(("speed", t62, t62 + 0.6, 1.0))
    e.append(("speed", tm.w("myst3", "grows"), tm.e("myst3"), 0.7))
    e.append(("shake", tm.w("myst3", "grows"), tm.e("myst3"), 5))
    tmn = tm.w("moon", "moon")
    e.append(("shake", tmn, tmn + 0.5, 14))
    e.append(("flash", tmn, tmn + 0.15))
    for lid in ("f500", "f4000"):
        e.append(("speed", tm.s(lid) - 0.25, tm.s(lid) + 0.1, 1.0))
    tg = tm.w("grew", "floor")
    e.append(("shake", tg - 0.15, tg + 0.25, 8))
    tl = tm.w("top", "licked")
    e.append(("zoom", tl, tm.e("top") + 0.3, 1.15))
    tt = tm.w("again", "time")
    e.append(("shake", tt + 0.15, tt + 0.9, 10))
    return e


def sfx(tm):
    c = []
    c.append(("rumble", 0.3, 0.35))
    c.append(("boing", tm.w("hook", "grows", which=1) - 0.05, 0.75))
    c.append(("pop", tm.w("hook", "lie", which=1) - 0.1, 0.4))
    c.append(("whoosh", tm.w("guy2", "now", which=1) - 0.1, 0.8))
    c.append(("ding", tm.w("guy2", "twelve", which=1), 0.35))
    c.append(("pop", tm.w("max", "max", which=1), 0.4))
    c.append(("whoosh", tm.s("max2") + 0.1, 0.5))
    c.append(("whoosh", tm.s("rules") - 0.15, 0.6))
    c.append(("sparkle", tm.w("sales", "clouds", which=1) - 0.2, 0.35))
    c.append(("whoosh", tm.s("lawyer") - 0.15, 0.5))
    c.append(("rocket", tm.w("mayor", "rocket", which=1) - 0.25, 0.8))
    c.append(("sparkle", tm.w("grandma2", "twenty", which=1), 0.45))
    c.append(("whoosh", tm.w("grandma2", "sixty", which=1), 0.7, -0.2))
    c.append(("pop", tm.w("dog", "seven", which=1), 0.4))
    c.append(("impact", tm.s("myst"), 0.6))
    c.append(("rumble", tm.w("myst3", "grows", which=1) - 0.1, 0.8))
    c.append(("riser", tm.s("cloud") - 0.2, 0.25))
    c.append(("impact", tm.w("moon", "moon", which=1), 0.9))
    c.append(("crowd", tm.s("lined"), 0.35))
    c.append(("crowd", tm.s("announce"), 0.25))
    c.append(("pop", tm.w("nothing", "nothing", which=1), 0.25))
    c.append(("pop", tm.w("nothing2", "nothing", which=1), 0.25))
    c.append(("pop", tm.w("nothing3", "nothing", which=1, nth=0), 0.25))
    c.append(("boing", tm.w("grew", "floor", which=1) - 0.25, 0.8))
    c.append(("whoosh", tm.s("climb") + 0.4, 0.4))
    for lid in ("f500", "f4000"):
        c.append(("whoosh", tm.s(lid) - 0.3, 0.7))
    c.append(("slurp", tm.w("top", "licked", which=1) - 0.05, 0.8))
    c.append(("sparkle", tm.w("note", "sleep", which=1), 0.3))
    c.append(("heartbeat", tm.s("watching"), 0.6))
    c.append(("heartbeat", tm.s("watching") + 0.9, 0.6))
    c.append(("riser", tm.s("believe"), 0.2))
    c.append(("rumble", tm.w("again", "time", which=1), 0.9))
    c.append(("impact", tm.w("again", "time", which=1) + 0.35, 0.7))
    return c


def music(tm):
    return [
        (0, "playful"),
        (tm.s("myst") - 0.3, "mystery"),
        (tm.s("announce") - 0.2, "comic_minor"),
        (tm.s("climb"), "climb"),
        (tm.s("notours"), "mystery"),
        (tm.s("top") - 0.2, "playful2"),
        (tm.s("room"), "reveal"),
        (tm.s("someone"), "hush"),
        (tm.s("believe"), "mystery"),
        (tm.s("again"), "hush"),
    ]


def music_automation(tm):
    return [
        (tm.s("someone"), tm.s("believe"), 0.55),
        (tm.w("again", "time", which=1) + 0.2, tm.w("again", "time", which=1) + 3.0, 0.0),
    ]


NO_CAPTIONS = []

# replay insert: play the first shot again, zoomed on the mystery tower with a red circle
REPLAY_BOX = (860, 430, 1.8)  # center x, center y (1080x1920 space), zoom — the purple tower


def inserts(tm):
    t0 = tm.w("believe", "go", which=1)
    t1 = tm.e("grewplay") + 0.2
    font = ImageFont.truetype(os.path.join(HERE, "..", "..", "assets", "fonts", "Montserrat.ttf"), 64)
    font.set_variation_by_name(b"Black")

    def fn(t, frame_src, W, H):
        k = t - t0
        f = 6 + int(k * 30 * 0.6) % 36  # slow-motion loop around the tower's jump (shot frames 6..41)
        src = frame_src.get(f)
        if not src:
            return None
        img = Image.open(src).convert("RGB").resize((W, H), Image.LANCZOS)
        cx, cy, z = REPLAY_BOX
        zz = 1 + (z - 1) * min(1, k / 0.8)
        cw, ch = int(W / zz), int(H / zz)
        x0 = int(min(max(0, cx - cw / 2), W - cw))
        y0 = int(min(max(0, cy - ch / 2), H - ch))
        img = img.crop((x0, y0, x0 + cw, y0 + ch)).resize((W, H), Image.LANCZOS)
        # VHS-ish tint + scanlines
        img = Image.blend(img, Image.new("RGB", (W, H), (40, 60, 120)), 0.18)
        d = ImageDraw.Draw(img)
        for y in range(0, H, 6):
            d.line([(0, y), (W, y)], fill=(0, 0, 0), width=1)
        if k > 0.9:
            rr = 400 + 12 * math.sin(k * 10)
            ccx, ccy = (cx - x0) * W / cw, (cy - y0) * H / ch
            d.ellipse([ccx - rr * 0.55, ccy - rr, ccx + rr * 0.55, ccy + rr], outline=(255, 40, 40), width=12)
        d.text((60, 120), "REPLAY  1st SHOT", font=font, fill=(255, 255, 255), stroke_width=5, stroke_fill=(0, 0, 0))
        if int(k * 2) % 2 == 0:
            d.ellipse([W - 130, 125, W - 80, 175], fill=(255, 40, 40))
        return img

    return [{"t0": t0, "t1": t1, "fn": fn}]
