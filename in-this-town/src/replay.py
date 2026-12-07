"""Shared 'REPLAY 1st SHOT' insert: loops a slice of the first shot, zooms toward a box, circles the clue."""
import math
import os

from PIL import Image, ImageDraw, ImageFont

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def make(t0, t1, shot="s01", rel=(0, 60), box=(540, 960, 1.8), ring=(0.7, 1.0, 230), label="REPLAY  1st SHOT", slow=1.0):
    """rel: frame offsets (relative to the shot's first frame) to loop; box: (cx, cy, zoom) in 1080x1920 space;
    ring: (x_scale, y_scale, radius) of the red circle; slow: playback rate (<1 = slow motion)."""
    font = ImageFont.truetype(os.path.join(ROOT, "assets", "fonts", "Montserrat.ttf"), 64)
    font.set_variation_by_name(b"Black")
    cache = {}

    def fn(t, frame_src, W, H):
        if "frames" not in cache:
            fs = sorted(f for f, p in frame_src.items() if os.sep + shot + os.sep in p)
            cache["frames"] = fs
        fs = cache["frames"]
        if not fs:
            return None
        k = t - t0
        a, b = rel
        n = max(1, b - a)
        f = fs[0] + a + int(k * 30 * slow) % n
        src = frame_src.get(f)
        if not src:
            return None
        img = Image.open(src).convert("RGB").resize((W, H), Image.LANCZOS)
        cx, cy, z = box
        zz = 1 + (z - 1) * min(1, k / 0.8)
        cw, ch = int(W / zz), int(H / zz)
        x0 = int(min(max(0, cx - cw / 2), W - cw))
        y0 = int(min(max(0, cy - ch / 2), H - ch))
        img = img.crop((x0, y0, x0 + cw, y0 + ch)).resize((W, H), Image.LANCZOS)
        img = Image.blend(img, Image.new("RGB", (W, H), (40, 60, 120)), 0.18)
        d = ImageDraw.Draw(img)
        for y in range(0, H, 6):
            d.line([(0, y), (W, y)], fill=(0, 0, 0), width=1)
        if k > 0.9:
            sx, sy, rad = ring
            rr = rad + 12 * math.sin(k * 10)
            ccx, ccy = (cx - x0) * W / cw, (cy - y0) * H / ch
            d.ellipse([ccx - rr * sx, ccy - rr * sy, ccx + rr * sx, ccy + rr * sy], outline=(255, 40, 40), width=12)
        d.text((60, 120), label, font=font, fill=(255, 255, 255), stroke_width=5, stroke_fill=(0, 0, 0))
        if int(k * 2) % 2 == 0:
            d.ellipse([W - 130, 125, W - 80, 175], fill=(255, 40, 40))
        return img

    return {"t0": t0, "t1": t1, "fn": fn}
