"""Pick best narration takes, trim, level, assemble; write narration.wav, timing.json, mouth.json.

python3 src/assemble_voice.py stories/<name> [--force id=take,...]
"""
import argparse
import math
import importlib.util
import json
import os
import re
import subprocess
import sys

import numpy as np
import soundfile as sf

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SR = 44100
FPS = 30
ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()


def n2w(n):
    if n < 20:
        return ONES[n]
    if n < 100:
        return TENS[n // 10] + ("" if n % 10 == 0 else " " + ONES[n % 10])
    if n < 1000:
        return ONES[n // 100] + " hundred" + ("" if n % 100 == 0 else " and " + n2w(n % 100))
    return n2w(n // 1000) + " thousand" + ("" if n % 1000 == 0 else " " + n2w(n % 1000))


def norm(s):
    s = s.lower().replace(",", "")
    s = re.sub(r"(\d+)", lambda m: " " + n2w(int(m.group(1))) + " ", s)
    s = s.replace("-", " ").replace(" and ", " ")
    s = re.sub(r"[^a-z' ]", " ", s)
    return [w for w in s.split() if w]


def wer(ref, hyp):
    r, h = norm(ref), norm(hyp)
    d = np.zeros((len(r) + 1, len(h) + 1), int)
    d[:, 0] = range(len(r) + 1)
    d[0, :] = range(len(h) + 1)
    for i in range(1, len(r) + 1):
        for j in range(1, len(h) + 1):
            d[i, j] = min(d[i - 1, j] + 1, d[i, j - 1] + 1, d[i - 1, j - 1] + (r[i - 1] != h[j - 1]))
    return d[len(r), len(h)] / max(1, len(r))


def load(p):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", p, "-ac", "1", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True).stdout
    return np.frombuffer(raw, np.float32).copy()


def pitch_var(a):
    a16 = a[::int(SR / 16000)] if SR != 16000 else a
    sr = SR / int(SR / 16000)
    out = []
    win = 800
    for i in range(0, len(a16) - win, 160):
        fr = a16[i:i + win]
        if np.sqrt((fr ** 2).mean()) < 0.02:
            continue
        fr = fr - fr.mean()
        c = np.correlate(fr, fr, "full")[win - 1:]
        lo, hi = int(sr / 450), int(sr / 70)
        j = np.argmax(c[lo:hi]) + lo
        if c[j] > 0.55 * c[0]:
            out.append(sr / j)
    if len(out) < 5:
        return 0.0, 0.0
    f = np.array(out)
    return float(np.std(12 * np.log2(f / np.median(f)))), float(np.median(f))


def trim(a, thr_db=-42, keep=0.03):
    env = np.sqrt(np.convolve(a ** 2, np.ones(441) / 441, "same"))
    thr = 10 ** (thr_db / 20)
    idx = np.where(env > thr)[0]
    if len(idx) == 0:
        return a, 0
    s = max(0, idx[0] - int(keep * SR))
    e = min(len(a), idx[-1] + int(keep * SR * 2))
    return a[s:e], s


NARR_F0 = 225.0  # typical narrator pitch (Hz) across all three stories


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("story")
    ap.add_argument("--force", default="")
    ap.add_argument("--speed", type=float, default=1.0)
    a = ap.parse_args()
    sd = os.path.join(ROOT, a.story)
    spec = importlib.util.spec_from_file_location("script", os.path.join(sd, "script.py"))
    S = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(S)
    force = dict(x.split("=") for x in a.force.split(",") if x)
    from faster_whisper import WhisperModel

    model = WhisperModel("small.en", device="cpu", compute_type="int8")
    vdir = os.path.join(sd, "voice")
    report = []
    chosen = {}
    for lid, spk, text, pause, ex in S.LINES:
        takes = sorted(f for f in os.listdir(vdir) if re.match(rf"{re.escape(lid)}_t\d+\.wav$", f))
        scored = []
        for f in takes:
            au = load(os.path.join(vdir, f))
            au, _ = trim(au)
            from scipy.signal import resample_poly
            a16 = resample_poly(au, 160, int(SR / 100)).astype(np.float32)
            segs, _ = model.transcribe(a16, word_timestamps=True, language="en")
            segs = list(segs)
            hyp = " ".join(s.text for s in segs)
            w = wer(text, hyp)
            pv, f0 = pitch_var(au)
            dur = len(au) / SR
            nwords = len(norm(text))
            wps = nwords / max(dur, 0.1)
            score = w * 10
            if spk == "N":
                score += max(0, 4.5 - pv) * 0.6 + max(0, pv - 8.5) * 0.6
            score += max(0, wps - 4.6) * 1.0 + max(0, 2.4 - wps) * 1.5
            if spk == "N" and f0:  # keep the narrator in one register: takes that drop/jump too far sound like another voice
                dev = abs(math.log2(f0 / NARR_F0))
                score += max(0, dev - 0.25) * 6.0
            scored.append((score, f, w, pv, f0, dur, hyp))
        scored.sort()
        if lid in force:
            pick = [s for s in scored if s[1] == f"{lid}_t{force[lid]}.wav"][0]
        else:
            pick = scored[0]
        chosen[lid] = pick
        report.append(f"{lid:12s} pick {pick[1]:16s} score {pick[0]:.2f} wer {pick[2]:.2f} pv {pick[3]:.1f} f0 {pick[4]:.0f} dur {pick[5]:.2f} | {pick[6].strip()}")
        for s in scored[1:]:
            report.append(f"{'':12s}  alt {s[1]:16s} score {s[0]:.2f} wer {s[2]:.2f} pv {s[3]:.1f} dur {s[5]:.2f}")
    print("\n".join(report))
    open(os.path.join(sd, "takes_report.txt"), "w").write("\n".join(report))

    # assemble
    t = 0.12
    out = [np.zeros(int(t * SR), np.float32)]
    lines = {}
    spk_env = {}
    pieces = []
    for lid, spk, text, pause, ex in S.LINES:
        au = load(os.path.join(vdir, chosen[lid][1]))
        au, _ = trim(au)
        if a.speed != 1.0:
            pass
        # level match (speech RMS)
        rms = np.sqrt((au[np.abs(au) > 0.01] ** 2).mean() + 1e-9)
        au = au * (0.1 / rms)
        start = t
        out.append(au)
        t += len(au) / SR
        pieces.append((lid, spk, start, t, text))
        out.append(np.zeros(int(pause * SR), np.float32))
        t += pause
    nar = np.concatenate(out)
    nar = nar / max(1.0, np.abs(nar).max() / 0.95)
    total = len(nar) / SR + 0.3
    sf.write(os.path.join(sd, "narration.wav"), nar, SR)
    # word timings: transcribe each placed piece and map to script words
    for lid, spk, s, e, text in pieces:
        seg = nar[int(s * SR):int(e * SR)]
        from scipy.signal import resample_poly
        a16 = resample_poly(seg, 160, int(SR / 100)).astype(np.float32)
        segs, _ = model.transcribe(a16, word_timestamps=True, language="en")
        ws = []
        for sg in segs:
            for w in sg.words:
                ws.append([w.word.strip(), s + w.start, min(e, s + w.end)])
        # map onto script words (keep script spelling for captions; timing from whisper)
        script_words = text.split()
        n = len(script_words)
        times = [None] * n
        if ws:
            import difflib
            a_ = [norm(x)[0] if norm(x) else x.lower() for x in script_words]
            b_ = [norm(x[0])[0] if norm(x[0]) else x[0].lower() for x in ws]
            sm = difflib.SequenceMatcher(None, a_, b_, autojunk=False)
            for tag, i1, i2, j1, j2 in sm.get_opcodes():
                if tag == "equal" or (tag == "replace" and i2 - i1 == j2 - j1):
                    for k in range(i2 - i1):
                        times[i1 + k] = (ws[j1 + k][1], ws[j1 + k][2])
                elif tag == "replace":
                    t0_, t1_ = ws[j1][1], ws[j2 - 1][2]
                    for k in range(i2 - i1):
                        times[i1 + k] = (t0_ + (t1_ - t0_) * k / (i2 - i1), t0_ + (t1_ - t0_) * (k + 1) / (i2 - i1))
        # fill gaps by interpolation between known neighbours
        i = 0
        while i < n:
            if times[i] is None:
                j = i
                while j < n and times[j] is None:
                    j += 1
                ta = times[i - 1][1] if i > 0 else s
                tb = times[j][0] if j < n else e
                for k in range(i, j):
                    times[k] = (ta + (tb - ta) * (k - i) / (j - i), ta + (tb - ta) * (k - i + 1) / (j - i))
                i = j
            else:
                i += 1
        mapped = [[sw, t_[0], t_[1]] for sw, t_ in zip(script_words, times)]
        lines[lid] = {"start": s, "end": e, "speaker": spk, "words": mapped, "whisper": ws}
    json.dump({"lines": lines, "total": total}, open(os.path.join(sd, "timing.json"), "w"), indent=1)
    # mouth envelopes per speaker (per frame)
    nfr = int(total * FPS) + 2
    for lid, spk, s, e, text in pieces:
        env = spk_env.setdefault(spk, [0] * nfr)
        for f in range(int(s * FPS), min(nfr, int(e * FPS) + 1)):
            a0 = int(f / FPS * SR)
            fr = nar[a0:a0 + int(SR / FPS)]
            if len(fr) and np.sqrt((fr ** 2).mean()) > 0.035:
                env[f] = 1
        # make flaps: alternate within sustained voiced runs so mouth chatters
        for f in range(int(s * FPS), min(nfr, int(e * FPS) + 1)):
            if env[f] and f % 3 == 2:
                env[f] = 0
    json.dump(spk_env, open(os.path.join(sd, "mouth.json"), "w"))
    print(f"TOTAL {total:.2f}s  lines {len(pieces)}")


if __name__ == "__main__":
    main()
