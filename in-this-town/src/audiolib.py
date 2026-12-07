"""Procedural music + SFX synthesis (numpy only). 44.1 kHz float32 stereo."""
import math

import numpy as np

SR = 44100
rng = np.random.default_rng(7)


def t_(dur):
    return np.arange(int(dur * SR)) / SR


def env_adsr(n, a=0.005, d=0.1, s=0.6, r=0.1, hold=None):
    a_n, d_n, r_n = int(a * SR), int(d * SR), int(r * SR)
    hold_n = max(0, n - a_n - d_n - r_n) if hold is None else int(hold * SR)
    e = np.concatenate([
        np.linspace(0, 1, max(1, a_n), endpoint=False),
        np.linspace(1, s, max(1, d_n), endpoint=False),
        np.full(hold_n, s),
        np.linspace(s, 0, max(1, r_n)),
    ])
    if len(e) < n:
        e = np.pad(e, (0, n - len(e)))
    return e[:n]


def expdecay(n, tau):
    return np.exp(-np.arange(n) / (tau * SR))


def lowpass(x, cutoff):
    """One-pole lowpass (cutoff may be array)."""
    cutoff = np.broadcast_to(np.asarray(cutoff, dtype=np.float64), x.shape)
    a = np.exp(-2 * np.pi * cutoff / SR)
    y = np.empty_like(x)
    acc = 0.0
    for i in range(len(x)):
        acc = (1 - a[i]) * x[i] + a[i] * acc
        y[i] = acc
    return y


def lp_fast(x, cutoff):
    """Constant-cutoff 2-pole lowpass via FFT (zero phase)."""
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    H = 1 / (1 + (f / cutoff) ** 4)
    return np.fft.irfft(X * H, len(x))


def hp_fast(x, cutoff):
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    H = 1 - 1 / (1 + (f / cutoff) ** 4)
    return np.fft.irfft(X * H, len(x))


def bp_fast(x, lo, hi):
    return hp_fast(lp_fast(x, hi), lo)


def midi(n):
    return 440.0 * 2 ** ((n - 69) / 12)


# ------------------------------------------------------------------ instruments
def marimba(f, dur=0.6, vel=1.0):
    t = t_(dur)
    n = len(t)
    y = (np.sin(2 * np.pi * f * t) * expdecay(n, 0.35)
         + 0.35 * np.sin(2 * np.pi * f * 3.93 * t) * expdecay(n, 0.06)
         + 0.12 * np.sin(2 * np.pi * f * 9.2 * t) * expdecay(n, 0.02))
    y *= env_adsr(n, 0.002, 0.01, 1.0, 0.05)
    return y * vel * 0.5


def pluck(f, dur=0.5, vel=1.0, bright=0.5):
    """Karplus-Strong."""
    n = int(dur * SR)
    p = max(2, int(SR / f))
    buf = rng.uniform(-1, 1, p)
    buf = lp_fast(np.tile(buf, 4), 2000 + 6000 * bright)[:p]
    out = np.empty(n)
    idx = 0
    for i in range(n):
        out[i] = buf[idx]
        nxt = (idx + 1) % p
        buf[idx] = 0.996 * 0.5 * (buf[idx] + buf[nxt])
        idx = nxt
    return out * vel * 0.6 * env_adsr(n, 0.001, 0.01, 1.0, 0.04)


def glock(f, dur=1.2, vel=1.0):
    t = t_(dur)
    n = len(t)
    y = sum(a * np.sin(2 * np.pi * f * r * t) * expdecay(n, tau) for r, a, tau in [(1, 1, 0.7), (2.76, 0.4, 0.3), (5.4, 0.2, 0.12), (8.9, 0.1, 0.05)])
    return y * vel * 0.25 * env_adsr(n, 0.001, 0.01, 1, 0.05)


def bass(f, dur=0.4, vel=1.0):
    t = t_(dur)
    n = len(t)
    y = np.sin(2 * np.pi * f * t) + 0.25 * np.sin(2 * np.pi * 2 * f * t) + 0.08 * np.sin(2 * np.pi * 3 * f * t)
    e = env_adsr(n, 0.004, 0.08, 0.55, 0.06) * expdecay(n, 0.5)
    return y * e * vel * 0.55


def pad(freqs, dur, vel=1.0, cutoff=1800):
    t = t_(dur)
    n = len(t)
    y = np.zeros(n)
    for f in freqs:
        for det in (-0.12, 0.0, 0.11):
            ff = f * 2 ** (det / 12)
            ph = rng.uniform(0, 1)
            y += 2 * ((ff * t + ph) % 1) - 1  # saw
    y /= len(freqs) * 3
    y = lp_fast(y, cutoff)
    return y * env_adsr(n, min(0.6, dur / 3), 0.2, 0.85, min(0.8, dur / 3)) * vel * 0.35


def kick(vel=1.0):
    t = t_(0.35)
    f = 48 + 90 * np.exp(-t * 28)
    ph = 2 * np.pi * np.cumsum(f) / SR
    return np.sin(ph) * expdecay(len(t), 0.11) * vel * 0.9


def snare(vel=1.0):
    t = t_(0.22)
    n = len(t)
    nz = bp_fast(rng.uniform(-1, 1, n), 1200, 7000) * expdecay(n, 0.05)
    body = np.sin(2 * np.pi * 190 * t) * expdecay(n, 0.04)
    return (nz * 0.8 + body * 0.4) * vel * 0.6


def clap(vel=1.0):
    n = int(0.25 * SR)
    nz = bp_fast(rng.uniform(-1, 1, n), 900, 4000)
    e = np.zeros(n)
    for k, off in enumerate((0, 0.011, 0.022)):
        i = int(off * SR)
        e[i:] += expdecay(n - i, 0.008 if k < 2 else 0.06)
    return nz * e * vel * 0.5


def hat(vel=1.0, open_=False):
    n = int((0.25 if open_ else 0.06) * SR)
    nz = hp_fast(rng.uniform(-1, 1, n), 7000)
    return nz * expdecay(n, 0.08 if open_ else 0.015) * vel * 0.25


def shaker(vel=1.0):
    n = int(0.09 * SR)
    nz = bp_fast(rng.uniform(-1, 1, n), 5000, 12000)
    e = np.sin(np.linspace(0, np.pi, n)) ** 2
    return nz * e * vel * 0.18


def tick(vel=1.0):
    n = int(0.03 * SR)
    t = t_(0.03)
    return np.sin(2 * np.pi * 2400 * t) * expdecay(n, 0.004) * vel * 0.3


# ------------------------------------------------------------------ SFX
def sfx_boing(dur=0.45, f0=180, f1=520, vel=1.0):
    t = t_(dur)
    n = len(t)
    f = f0 + (f1 - f0) * (1 - np.exp(-t * 14))
    f = f * (1 + 0.06 * np.sin(2 * np.pi * 22 * t) * np.exp(-t * 4))
    ph = 2 * np.pi * np.cumsum(f) / SR
    y = np.sin(ph) + 0.3 * np.sin(2 * ph)
    return y * env_adsr(n, 0.003, 0.05, 0.7, 0.2) * vel * 0.5


def sfx_pop(vel=1.0, f=900):
    t = t_(0.09)
    ff = f * (1 + 2 * np.exp(-t * 80))
    ph = 2 * np.pi * np.cumsum(ff) / SR
    return np.sin(ph) * expdecay(len(t), 0.02) * vel * 0.5


def sfx_whoosh(dur=0.5, vel=1.0, up=True):
    n = int(dur * SR)
    nz = rng.uniform(-1, 1, n)
    x = np.linspace(0, 1, n)
    cut = (300 + 5000 * x) if up else (5300 - 5000 * x)
    y = lowpass(nz, cut)
    y = y - lowpass(y, 200)
    e = np.sin(np.pi * x) ** 1.5
    return y * e * vel * 1.2


def sfx_rumble(dur=2.0, vel=1.0):
    n = int(dur * SR)
    y = lp_fast(rng.uniform(-1, 1, n), 120) * 6
    y += 0.4 * np.sin(2 * np.pi * 38 * t_(dur)) * (1 + 0.5 * np.sin(2 * np.pi * 7 * t_(dur)))
    return y * env_adsr(n, 0.2, 0.2, 0.9, 0.6) * vel * 0.6


def sfx_impact(vel=1.0):
    k = kick(1.0)
    n = int(0.8 * SR)
    y = np.zeros(n)
    y[: len(k)] += k * 1.2
    nz = lp_fast(rng.uniform(-1, 1, n), 900) * expdecay(n, 0.15) * 1.5
    return (y + nz) * vel * 0.7


def sfx_ding(vel=1.0, f=1568):
    a, b = glock(f, 1.5, vel * 2.0), glock(f * 1.5, 1.2, vel * 0.8)
    a[: len(b)] += b
    return a


def sfx_sparkle(vel=1.0, base=84):
    out = np.zeros(int(1.6 * SR))
    for i, n in enumerate([0, 4, 7, 12, 16, 19]):
        g = glock(midi(base + n), 1.0, 0.8)
        o = int(i * 0.06 * SR)
        out[o:o + len(g)] += g[: len(out) - o]
    return out * vel


def sfx_riser(dur=2.0, vel=1.0):
    n = int(dur * SR)
    x = np.linspace(0, 1, n)
    nz = rng.uniform(-1, 1, n)
    y = lowpass(nz, 200 + 7000 * x ** 2)
    tone = np.sin(2 * np.pi * np.cumsum(200 + 600 * x ** 2) / SR) * 0.3
    return (y + tone) * x ** 2 * vel * 0.7


def sfx_rocket(dur=2.5, vel=1.0):
    n = int(dur * SR)
    x = np.linspace(0, 1, n)
    nz = rng.uniform(-1, 1, n)
    y = lowpass(nz, 400 + 2500 * x) * 2.5
    return y * env_adsr(n, 0.05, 0.1, 1, 0.8) * vel * 0.6


def sfx_crowd(dur=2.0, vel=1.0):
    n = int(dur * SR)
    y = np.zeros(n)
    t = t_(dur)
    for k in range(10):
        f = rng.uniform(140, 320)
        mod = 0.5 + 0.5 * np.sin(2 * np.pi * rng.uniform(2, 5) * t + rng.uniform(0, 6))
        ph = 2 * np.pi * np.cumsum(f * (1 + 0.05 * np.sin(2 * np.pi * 3 * t))) / SR
        y += (np.sin(ph) + 0.5 * np.sin(2 * ph) + 0.3 * np.sin(3 * ph)) * mod
    y = bp_fast(y, 200, 2500) / 10
    return y * env_adsr(n, 0.3, 0.1, 1, 0.5) * vel * 0.5


def sfx_creak(dur=1.2, vel=1.0):
    t = t_(dur)
    n = len(t)
    f = 90 + 40 * np.sin(2 * np.pi * 0.7 * t)
    pulses = (np.sin(2 * np.pi * np.cumsum(f) / SR) > 0.97).astype(float)
    y = lp_fast(pulses, 2500) * 3
    return y * env_adsr(n, 0.1, 0.1, 1, 0.3) * vel


def sfx_slurp(vel=1.0):
    t = t_(0.35)
    f = 300 + 500 * t / 0.35
    ph = 2 * np.pi * np.cumsum(f) / SR
    am = 0.5 + 0.5 * np.sin(2 * np.pi * 28 * t)
    y = np.sin(ph) * am + bp_fast(rng.uniform(-1, 1, len(t)), 800, 3000) * 0.4 * am
    return y * env_adsr(len(t), 0.01, 0.05, 0.8, 0.1) * vel * 0.4


def sfx_heartbeat(vel=1.0):
    out = np.zeros(int(0.9 * SR))
    for o, v in ((0, 1.0), (0.22, 0.7)):
        t = t_(0.25)
        y = np.sin(2 * np.pi * (55 + 30 * np.exp(-t * 30)) * t) * expdecay(len(t), 0.06)
        i = int(o * SR)
        out[i:i + len(y)] += y * v
    return out * vel * 0.9


def sfx_crickets(dur=2.0, vel=1.0):
    n = int(dur * SR)
    t = t_(dur)
    y = np.zeros(n)
    for k, (f, rate, ph0) in enumerate(((4300, 3.1, 0.0), (4700, 2.6, 1.3))):
        chirp = (np.sin(2 * np.pi * rate * t + ph0) > 0.55).astype(float)
        trill = (np.sin(2 * np.pi * 38 * t) > 0).astype(float)
        y += np.sin(2 * np.pi * f * t) * lp_fast(chirp * trill, 400)
    return y * env_adsr(n, 0.1, 0.1, 1, 0.3) * vel * 0.12


def _vowel(f0, dur, formants=((800, 1.0), (1200, 0.5), (2600, 0.2)), vib=0.0):
    t = t_(dur)
    f = f0 * (1 + vib * np.sin(2 * np.pi * 6 * t))
    ph = 2 * np.pi * np.cumsum(f) / SR
    src = sum(np.sin(k * ph) / k for k in range(1, 18))
    y = sum(a * bp_fast(src, fc * 0.8, fc * 1.25) for fc, a in formants)
    return y


def sfx_laugh(dur=1.6, vel=1.0, f0=None, n_voices=1):
    """Cartoon 'ha-ha-ha' laughter: pitched vowel bursts with breathy onsets, descending."""
    out = np.zeros(int(dur * SR))
    for v in range(n_voices):
        base = f0 or rng.uniform(170, 300)
        t = rng.uniform(0, 0.12)
        k = 0
        while t < dur - 0.15:
            d = rng.uniform(0.09, 0.13)
            fb = base * (1.15 - 0.03 * k) * rng.uniform(0.97, 1.03)
            y = _vowel(fb, d) * env_adsr(int(d * SR), 0.012, 0.03, 0.7, 0.04)
            br = bp_fast(rng.uniform(-1, 1, int(0.04 * SR)), 1500, 5000) * expdecay(int(0.04 * SR), 0.015) * 0.6
            i = int(t * SR)
            out[i:i + len(br)] += br[: len(out) - i]
            j = i + len(br) // 2
            out[j:j + len(y)] += y[: max(0, len(out) - j)]
            t += d + rng.uniform(0.04, 0.08)
            k += 1
    return out / max(1, n_voices) ** 0.5 * vel * 0.9


def sfx_crowd_laugh(dur=2.5, vel=1.0):
    out = np.zeros(int(dur * SR))
    for i in range(9):
        o = rng.uniform(0, 0.35)
        l = sfx_laugh(dur - o, 1.0, f0=rng.uniform(150, 340))
        a = int(o * SR)
        out[a:a + len(l)] += l[: len(out) - a] * rng.uniform(0.5, 1.0)
    return out / 3.2 * env_adsr(len(out), 0.05, 0.1, 1, 0.6) * vel


def sfx_honk(vel=1.0):
    t = t_(0.32)
    ph = 2 * np.pi * np.cumsum(330 + 40 * np.exp(-t * 20)) / SR
    y = np.tanh(3 * (np.sin(ph) + 0.6 * np.sin(2 * ph)))
    return bp_fast(y, 300, 3000) * env_adsr(len(t), 0.01, 0.05, 0.8, 0.05) * vel * 0.5


def sfx_cannon(vel=1.0):
    y = sfx_impact(1.3)
    n = len(y)
    nz = lp_fast(rng.uniform(-1, 1, n), 2500) * expdecay(n, 0.08)
    return (y + nz * 0.8) * vel


def sfx_squeak(vel=1.0):
    t = t_(0.25)
    f = 1800 + 1400 * np.sin(np.pi * t / 0.25)
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * env_adsr(len(t), 0.005, 0.02, 0.8, 0.05) * vel * 0.3


def sfx_alarm(dur=1.6, vel=1.0):
    t = t_(dur)
    gate = (np.sin(2 * np.pi * 18 * t) > 0).astype(float)
    y = (np.sin(2 * np.pi * 2100 * t) + 0.6 * np.sin(2 * np.pi * 3170 * t)) * lp_fast(gate, 300)
    return y * env_adsr(len(t), 0.01, 0.05, 1, 0.1) * vel * 0.25


def sfx_snort(vel=1.0):
    n = int(0.3 * SR)
    nz = rng.uniform(-1, 1, n)
    am = 0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 45 * t_(0.3)))
    y = bp_fast(nz, 200, 1200) * am + 0.5 * np.sin(2 * np.pi * 90 * t_(0.3))
    return y * env_adsr(n, 0.02, 0.05, 0.8, 0.12) * vel * 0.9


def sfx_meow(vel=1.0):
    d = 0.55
    t = t_(d)
    f = 520 + 260 * np.sin(np.pi * t / d) - 120 * t / d
    ph = 2 * np.pi * np.cumsum(f) / SR
    src = sum(np.sin(k * ph) / k for k in range(1, 14))
    fc = 900 + 1300 * np.sin(np.pi * t / d)
    y = lowpass(src, 2600) * 0.5 + bp_fast(src, 1400, 3200) * np.sin(np.pi * t / d)
    return y * env_adsr(len(t), 0.03, 0.05, 0.9, 0.12) * vel * 0.4


def sfx_ting(vel=1.0, f=2200):
    out = np.zeros(int(1.8 * SR))
    for k, (mult, a, dec) in enumerate(((1.0, 1.0, 0.6), (2.76, 0.5, 0.3), (5.4, 0.25, 0.15), (1.5, 0.3, 0.45))):
        t = t_(1.8)
        out += a * np.sin(2 * np.pi * f * mult * t) * expdecay(len(t), dec)
    return out * vel * 0.25


def sfx_thud(vel=1.0):
    k = kick(1.0)
    return np.concatenate([k, np.zeros(int(0.2 * SR))]) * vel * 0.9


def sfx_bell(vel=1.0, f=392, n=1):
    out = np.zeros(int((1.6 + 0.7 * n) * SR))
    for i in range(n):
        t = t_(1.6)
        b = sum(a * np.sin(2 * np.pi * f * m * t) * expdecay(len(t), d) for m, a, d in ((1, 1, 0.9), (2.0, 0.6, 0.6), (2.4, 0.4, 0.4), (3.0, 0.3, 0.3), (4.2, 0.15, 0.2)))
        j = int(i * 0.7 * SR)
        out[j:j + len(b)] += b
    return out * vel * 0.3


def sfx_snore(dur=1.6, vel=1.0):
    n = int(dur * SR)
    t = t_(dur)
    am = np.clip(np.sin(2 * np.pi * 0.7 * t), 0, 1) ** 2
    y = bp_fast(rng.uniform(-1, 1, n), 150, 900) * (0.6 + 0.4 * np.sign(np.sin(2 * np.pi * 30 * t)))
    return y * am * vel * 0.5


# ------------------------------------------------------------------ mixing helpers
def place(buf, sig, t, gain=1.0, pan=0.0):
    """Add mono sig into stereo buf at time t (seconds)."""
    i = int(t * SR)
    if i >= buf.shape[0] or i + len(sig) <= 0:
        return
    if i < 0:
        sig = sig[-i:]
        i = 0
    j = min(buf.shape[0], i + len(sig))
    l = math.cos((pan + 1) * math.pi / 4)
    r = math.sin((pan + 1) * math.pi / 4)
    buf[i:j, 0] += sig[: j - i] * gain * l * 1.414
    buf[i:j, 1] += sig[: j - i] * gain * r * 1.414


def reverb(x, wet=0.18, decay=1.6, predelay=0.02):
    """Convolution with synthetic exponential noise IR (stereo decorrelated)."""
    n = int(decay * SR)
    out = np.copy(x)
    for ch in range(2):
        ir = rng.uniform(-1, 1, n) * np.exp(-np.arange(n) / (decay / 6.9 * SR))
        ir = lp_fast(ir, 6000)
        ir = np.concatenate([np.zeros(int(predelay * SR)), ir])
        ir /= np.sqrt((ir ** 2).sum())
        L = len(x) + len(ir)
        nfft = 1 << (L - 1).bit_length()
        y = np.fft.irfft(np.fft.rfft(x[:, ch], nfft) * np.fft.rfft(ir, nfft), nfft)[: len(x)]
        out[:, ch] = x[:, ch] + wet * y
    return out


def compress(x, thresh_db=-18, ratio=3.0, attack=0.005, release=0.12, makeup_db=0.0):
    mono = np.abs(x).max(axis=1)
    lvl = np.maximum(mono, 1e-6)
    # envelope follower (vectorized approx via lowpass of abs)
    env = lowpass(lvl, 1 / (2 * np.pi * release))
    env = np.maximum(env, lvl * 0.0)
    db = 20 * np.log10(np.maximum(env, 1e-6))
    over = np.maximum(0, db - thresh_db)
    gain_db = -over * (1 - 1 / ratio) + makeup_db
    g = 10 ** (gain_db / 20)
    return x * g[:, None]


def normalize_peak(x, peak=0.95):
    m = np.abs(x).max()
    return x * (peak / m) if m > 0 else x


def loudness_rms_db(x):
    return 20 * np.log10(np.sqrt((x ** 2).mean()) + 1e-9)
