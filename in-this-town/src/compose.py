"""Post: assemble rendered shots -> 1080x1920 video with captions, speed lines, transitions, audio mix.

python3 src/compose.py stories/<name> [--preview-start s --preview-dur d] [--lowres]
Story dir must contain: timing.json, narration.wav, frames/<shot>/<frame>.png, post.py (SHOT_ORDER, FX, SFX, MUSIC).
"""
import argparse
import importlib.util
import json
import math
import os
import random
import subprocess
import sys

import numpy as np
import soundfile as sf
from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import audiolib as A  # noqa: E402
import music as M  # noqa: E402

FPS = 30
W, H = 1080, 1920
CAP_FILL = (240, 244, 118)
CAP_Y = int(H * 0.665)


def font(size, weight=b"ExtraBold"):
    f = ImageFont.truetype(os.path.join(ROOT, "assets", "fonts", "Montserrat.ttf"), size)
    f.set_variation_by_name(weight)
    return f


_FONT_CACHE = {}


def caption_img(word, scale=1.0, base=86):
    size = max(8, int(base * scale))
    key = (word, size)
    if key in _FONT_CACHE:
        return _FONT_CACHE[key]
    f = font(size)
    stroke = max(2, int(size * 0.11))
    bbox = f.getbbox(word, stroke_width=stroke)
    w, h = bbox[2] - bbox[0] + 20, bbox[3] - bbox[1] + 20
    im = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    # soft shadow
    sh = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    ds = ImageDraw.Draw(sh)
    ds.text((10 - bbox[0] + 3, 10 - bbox[1] + 5), word, font=f, fill=(0, 0, 0, 160), stroke_width=stroke, stroke_fill=(0, 0, 0, 160))
    sh = sh.filter(ImageFilter.GaussianBlur(4))
    im.alpha_composite(sh)
    d.text((10 - bbox[0], 10 - bbox[1]), word, font=f, fill=CAP_FILL + (255,), stroke_width=stroke, stroke_fill=(10, 10, 10, 255))
    _FONT_CACHE[key] = im
    return im


def pop_scale(age_frames):
    """Caption pop: small -> overshoot -> settle."""
    k = [0.55, 0.85, 1.08, 1.04, 1.0]
    return k[age_frames] if age_frames < len(k) else 1.0


def speed_lines(rng, strength=1.0, center=(W / 2, H / 2)):
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    n = int(26 * strength)
    for _ in range(n):
        a = rng.uniform(0, 2 * math.pi)
        r0 = rng.uniform(0.32, 0.55) * H
        r1 = r0 + rng.uniform(0.25, 0.6) * H
        wdt = rng.uniform(1.5, 4.5)
        x0, y0 = center[0] + math.cos(a) * r0, center[1] + math.sin(a) * r0
        x1, y1 = center[0] + math.cos(a) * r1, center[1] + math.sin(a) * r1
        nx, ny = -math.sin(a) * wdt, math.cos(a) * wdt
        d.polygon([(x0, y0), (x1 + nx, y1 + ny), (x1 - nx, y1 - ny)], fill=(255, 255, 255, int(190 * min(1, strength))))
    return im


def dir_blur(img, dx, dy, steps=7):
    """Directional motion blur by averaging shifted copies."""
    arr = np.asarray(img).astype(np.float32)
    acc = np.zeros_like(arr)
    for i in range(steps):
        t = (i / (steps - 1) - 0.5)
        sx, sy = int(dx * t), int(dy * t)
        acc += np.roll(np.roll(arr, sy, axis=0), sx, axis=1)
    return Image.fromarray((acc / steps).astype(np.uint8))


def load_post(sd):
    spec = importlib.util.spec_from_file_location("post", os.path.join(sd, "post.py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


class Tm:
    def __init__(self, d):
        self.d = d

    def s(self, lid):
        return self.d["lines"][lid]["start"]

    def e(self, lid):
        return self.d["lines"][lid]["end"]

    def w(self, lid, needle, nth=0, which=1):
        k = 0
        for w in self.d["lines"][lid]["words"]:
            if w[0].lower().strip(".,!?;:'\"").startswith(needle.lower()):
                if k == nth:
                    return w[which]
                k += 1
        return self.s(lid)


def build_audio(sd, P, tm, total):
    nar, sr = sf.read(os.path.join(sd, "narration.wav"))
    if nar.ndim > 1:
        nar = nar.mean(axis=1)
    n = int(total * A.SR)
    nar = np.pad(nar, (0, max(0, n - len(nar))))[:n]
    # voice polish: gentle presence lift + compression
    pres = A.bp_fast(nar, 2500, 6000)
    low = A.hp_fast(nar, 90)
    v = low + 0.25 * pres
    v2 = np.stack([v, v], 1)
    v2 = A.compress(v2, thresh_db=-22, ratio=3.0, release=0.1, makeup_db=3)
    # music
    music, bar = M.compose(P.music(tm), total + 1, bpm=getattr(P, "BPM", 112))
    music = music[:n]
    if len(music) < n:
        music = np.pad(music, ((0, n - len(music)), (0, 0)))
    # duck under voice
    env = np.abs(nar)
    env = A.lp_fast(env, 6)
    duck = 1.0 - 0.45 * np.clip(env / 0.05, 0, 1)
    music = music * duck[:, None] * getattr(P, "MUSIC_GAIN", 0.3)
    # music automation (dips / drops)
    for (t0, t1, g) in (P.music_automation(tm) if hasattr(P, "music_automation") else []):
        i0, i1 = int(t0 * A.SR), int(t1 * A.SR)
        ramp = int(0.08 * A.SR)
        gain = np.ones(n)
        gain[i0:i1] = g
        gain = A.lp_fast(gain, 8)
        music *= gain[:, None]
    sfx = np.zeros((n, 2))
    for cue in P.sfx(tm):
        name, t, g = cue[0], cue[1], cue[2]
        pan = cue[3] if len(cue) > 3 else 0.0
        fn = getattr(A, "sfx_" + name)
        A.place(sfx, fn(), t, g, pan)
    mix = v2 + music + sfx
    mix = A.compress(mix, thresh_db=-10, ratio=2.0, release=0.15)
    mix = A.normalize_peak(mix, 0.97)
    out = os.path.join(sd, "mix.wav")
    sf.write(out, mix.astype(np.float32), A.SR)
    # loudness normalize to -14 LUFS
    out2 = os.path.join(sd, "mix_norm.wav")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", out, "-af", "loudnorm=I=-14:TP=-1.2:LRA=11", "-ar", "44100", out2], check=True)
    return out2


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("story")
    ap.add_argument("--start", type=float, default=0.0)
    ap.add_argument("--dur", type=float, default=0.0)
    ap.add_argument("--out", default="")
    ap.add_argument("--noaudio", action="store_true")
    ap.add_argument("--frames-dir", default="frames")
    a = ap.parse_args()
    sd = os.path.join(ROOT, a.story)
    P = load_post(sd)
    td = json.load(open(os.path.join(sd, "timing.json")))
    tm = Tm(td)
    total = td["total"] + getattr(P, "TAIL", 0.0)
    nframes = int(round(total * FPS))
    fdir = os.path.join(sd, a.frames_dir)
    # map global frame -> file
    frame_src = {}
    shot_of = {}
    for shot in P.SHOT_ORDER:
        d = os.path.join(fdir, shot)
        if not os.path.isdir(d):
            continue
        for fn in os.listdir(d):
            if fn.endswith(".png"):
                f = int(fn[:-4])
                frame_src[f] = os.path.join(d, fn)
                shot_of[f] = shot
    starts = {}
    for f in sorted(shot_of):
        starts.setdefault(shot_of[f], f)
    # captions: every word with start time
    words = []
    for lid, L in td["lines"].items():
        for w, s, e in L["words"]:
            words.append((s, e, w.strip()))
    words.sort()
    audio = None
    if not a.noaudio:
        audio = build_audio(sd, P, tm, total)
    f_start = int(a.start * FPS) + 1
    f_end = nframes if not a.dur else min(nframes, f_start + int(a.dur * FPS) - 1)
    out = a.out or os.path.join(sd, "final.mp4")
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-"]
    if audio:
        cmd += ["-ss", str((f_start - 1) / FPS), "-i", audio, "-map", "0:v", "-map", "1:a", "-c:a", "aac", "-b:a", "192k", "-shortest"]
    cmd += ["-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", "-movflags", "+faststart", out]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    rng = random.Random(1)
    last_img = None
    fx = P.fx(tm)
    inserts = getattr(P, "inserts", lambda tm: [])(tm)
    for f in range(f_start, f_end + 1):
        t = (f - 1) / FPS
        img = None
        # inserts (e.g., replay) override
        for ins in inserts:
            if ins["t0"] <= t < ins["t1"]:
                img = ins["fn"](t, frame_src, W, H)
        if img is None:
            src = frame_src.get(f)
            if src is None:
                img = last_img if last_img is not None else Image.new("RGB", (W, H), (0, 0, 0))
            else:
                img = Image.open(src).convert("RGB").resize((W, H), Image.LANCZOS)
        last_img = img if frame_src.get(f) else last_img
        # whip transitions at shot starts
        shot = shot_of.get(f)
        for sh, kind in P.TRANSITIONS.items():
            if sh in starts:
                k = f - starts[sh]
                if kind and -3 <= k < 4:
                    amt = 1.0 - abs(k + 0.5) / 4
                    if kind in ("up", "down"):
                        img = dir_blur(img, 0, int(220 * amt) * (1 if kind == "down" else -1))
                    elif kind in ("left", "right"):
                        img = dir_blur(img, int(260 * amt) * (1 if kind == "right" else -1), 0)
                    elif kind == "flash":
                        img = Image.blend(img, Image.new("RGB", (W, H), (255, 255, 255)), max(0, 0.8 * amt))
        # per-time effects
        for e in fx:
            if e[1] <= t < e[2]:
                kind = e[0]
                if kind == "speed":
                    strength = e[3] if len(e) > 3 else 1.0
                    img = img.convert("RGBA")
                    img.alpha_composite(speed_lines(rng, strength))
                    img = img.convert("RGB")
                elif kind == "shake":
                    amp = e[3] if len(e) > 3 else 12
                    dx, dy = rng.randint(-amp, amp), rng.randint(-amp, amp)
                    img = ImageChops.offset(img, dx, dy)
                elif kind == "zoom":
                    z = e[3]
                    k = (t - e[1]) / (e[2] - e[1])
                    zz = 1 + (z - 1) * (1 - (1 - k) ** 3)
                    cw, ch = int(W / zz), int(H / zz)
                    cx = e[4] if len(e) > 4 else W // 2
                    cy = e[5] if len(e) > 5 else H // 2
                    x0 = int(min(max(0, cx - cw / 2), W - cw))
                    y0 = int(min(max(0, cy - ch / 2), H - ch))
                    img = img.crop((x0, y0, x0 + cw, y0 + ch)).resize((W, H), Image.LANCZOS)
                elif kind == "dark":
                    img = Image.blend(img, Image.new("RGB", (W, H), (0, 0, 0)), e[3])
                elif kind == "flash":
                    k = (t - e[1]) / (e[2] - e[1])
                    img = Image.blend(img, Image.new("RGB", (W, H), (255, 255, 255)), 0.85 * (1 - k))
        # caption
        cur = None
        for s, e, w in words:
            if s - 0.02 <= t:
                cur = (s, e, w)
            else:
                break
        if cur and t < cur[1] + 0.35 and not any(t >= x[0] and t < x[1] for x in getattr(P, "NO_CAPTIONS", [])):
            age = int((t - cur[0]) * FPS)
            sc = pop_scale(max(0, age))
            cap = caption_img(cur[2], sc)
            img = img.convert("RGBA")
            img.alpha_composite(cap, (int(W / 2 - cap.width / 2), int(CAP_Y - cap.height / 2)))
            img = img.convert("RGB")
        proc.stdin.write(img.tobytes())
        if f % 300 == 0:
            print("frame", f, "/", f_end, flush=True)
    proc.stdin.close()
    proc.wait()
    print("wrote", out)


if __name__ == "__main__":
    main()
