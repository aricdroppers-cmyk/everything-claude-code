"""Section-based procedural score. compose(sections, total, bpm) -> stereo float array.

sections: list of (start_sec, style). Styles: playful, mystery, comic_minor, climb, reveal, hush, finale.
Sections are snapped to the bar grid so changes land on downbeats.
"""
import numpy as np

import audiolib as A
from audiolib import SR, midi

CHORDS = {
    # name: (root midi for bass, chord tones midi)
    "C": (36, [60, 64, 67]), "Am": (45, [57, 60, 64]), "F": (41, [57, 60, 65]), "G": (43, [59, 62, 67]),
    "Dm": (38, [57, 62, 65]), "E": (40, [56, 59, 64]), "Bb": (46, [58, 62, 65]), "A": (45, [57, 61, 64]),
    "Fmaj7": (41, [57, 60, 64, 65]), "Em7": (40, [55, 59, 62, 64]), "Dm7": (38, [57, 60, 62, 65]),
    "Cmaj7": (36, [55, 59, 60, 64]), "Gsus": (43, [60, 62, 67]), "Ebaug": (39, [55, 59, 63]),
}

STYLES = {
    "playful": ["C", "Am", "F", "G"],
    "playful2": ["F", "G", "Em7", "Am"],
    "mystery": ["Am", "F", "Dm", "E"],
    "comic_minor": ["Am", "G", "F", "E"],
    "climb": ["Dm", "Bb", "C", "A"],
    "reveal": ["Fmaj7", "Em7", "Dm7", "Cmaj7"],
    "hush": ["Am", "F", "Am", "E"],
    "finale": ["F", "G", "Am", "Am"],
}


def compose(sections, total, bpm=112, seed=3, gains=None):
    rng = np.random.default_rng(seed)
    beat = 60.0 / bpm
    bar = beat * 4
    n = int((total + 3) * SR)
    stems = {k: np.zeros((n, 2)) for k in ("mel", "bass", "drums", "pad", "fx")}
    nbars = int(total / bar) + 2
    secs = sorted(sections)

    def style_at(t):
        s = secs[0][1]
        for st, sty in secs:
            if st <= t + bar * 0.5:  # snap: section starts on the bar nearest its time
                s = sty
        return s

    prev_style = None
    for b in range(nbars):
        t0 = b * bar
        sty = style_at(t0)
        prog = STYLES[sty]
        bars_in = 0
        # chord index continues per style
        chord = CHORDS[prog[b % 4]]
        root, tones = chord
        new_section = sty != prev_style
        prev_style = sty
        if new_section and b > 0 and sty not in ("hush",):
            A.place(stems["fx"], A.sfx_sparkle(0.25, base=84 if sty != "mystery" else 81), t0 - 0.05, 1.0, 0.3)
        if sty in ("playful", "playful2"):
            # marimba arpeggio 8ths
            pat = [0, 1, 2, 1, 0, 2, 1, 2]
            for i in range(8):
                note = tones[pat[i] % len(tones)] + (12 if i in (2, 6) else 0)
                v = 0.9 if i % 2 == 0 else 0.6
                A.place(stems["mel"], A.marimba(midi(note), 0.45, v), t0 + i * beat / 2, 1.0, -0.25)
            # counter-melody glock on beat 1 every other bar
            if b % 2 == 0:
                A.place(stems["mel"], A.glock(midi(tones[-1] + 12), 1.0, 0.5), t0, 1.0, 0.35)
            # pizz bass root/fifth
            for i, off in enumerate((0, 7, 12, 7)):
                A.place(stems["bass"], A.bass(midi(root + off - 12 if off == 12 else root + off), beat * 0.8, 0.9), t0 + i * beat, 1.0)
            for i in range(4):
                if i in (0, 2):
                    A.place(stems["drums"], A.kick(0.8), t0 + i * beat, 1.0)
                else:
                    A.place(stems["drums"], A.clap(0.6), t0 + i * beat, 1.0, 0.1)
            for i in range(16):
                A.place(stems["drums"], A.shaker(0.7 if i % 2 else 0.4), t0 + i * beat / 4, 1.0, 0.4)
        elif sty in ("mystery", "hush"):
            A.place(stems["pad"], A.pad([midi(x) for x in tones], bar + 0.4, 0.8, cutoff=1200), t0, 1.0)
            A.place(stems["bass"], A.bass(midi(root), bar * 0.9, 0.7), t0, 1.0)
            if sty == "mystery":
                for i in range(4):
                    note = tones[(i * 2) % len(tones)] + 12
                    A.place(stems["mel"], A.pluck(midi(note), 0.6, 0.55, bright=0.3), t0 + i * beat + (beat / 2 if i == 3 else 0), 1.0, 0.3 * (-1) ** i)
                for i in range(8):
                    A.place(stems["drums"], A.tick(0.8 if i % 2 == 0 else 0.45), t0 + i * beat / 2, 1.0, -0.3)
            else:
                A.place(stems["drums"], A.sfx_heartbeat(0.5), t0, 1.0)
        elif sty == "comic_minor":
            pat = [0, 2, 1, 2]
            for i in range(8):
                if i in (3, 7):
                    continue
                note = tones[pat[i % 4] % len(tones)] + 12
                A.place(stems["mel"], A.pluck(midi(note), 0.25, 0.8, bright=0.6), t0 + i * beat / 2, 1.0, 0.2)
            for i in range(4):
                A.place(stems["bass"], A.bass(midi(root + (0 if i % 2 == 0 else 7)), beat * 0.45, 0.9), t0 + i * beat, 1.0)
                A.place(stems["drums"], A.kick(0.7) if i % 2 == 0 else A.snare(0.5), t0 + i * beat, 1.0)
            for i in range(8):
                A.place(stems["drums"], A.hat(0.6), t0 + i * beat / 2 + beat / 4, 1.0, 0.3)
        elif sty == "climb":
            for i in range(16):
                note = tones[i % 3] + 12 * (i // 6 % 2)
                A.place(stems["mel"], A.marimba(midi(note + 12), 0.25, 0.7 if i % 4 else 1.0), t0 + i * beat / 4, 1.0, -0.2 + 0.4 * (i % 2))
            for i in range(8):
                A.place(stems["bass"], A.bass(midi(root), beat * 0.4, 0.9), t0 + i * beat / 2, 1.0)
            for i in range(4):
                A.place(stems["drums"], A.kick(0.9), t0 + i * beat, 1.0)
                if i % 2:
                    A.place(stems["drums"], A.clap(0.7), t0 + i * beat, 1.0)
                A.place(stems["drums"], A.hat(0.5, open_=True), t0 + i * beat + beat / 2, 1.0, 0.3)
            A.place(stems["pad"], A.pad([midi(x) for x in tones], bar + 0.3, 0.5, cutoff=2200), t0, 1.0)
        elif sty == "reveal":
            A.place(stems["pad"], A.pad([midi(x) for x in tones], bar + 0.6, 0.9, cutoff=1600), t0, 1.0)
            A.place(stems["bass"], A.bass(midi(root), bar * 0.9, 0.5), t0, 1.0)
            for i in (0, 3, 6):
                A.place(stems["mel"], A.glock(midi(tones[(i // 3) % len(tones)] + 24), 1.4, 0.45), t0 + i * beat / 2, 1.0, 0.4 - 0.4 * (i // 3))
        elif sty == "finale":
            A.place(stems["pad"], A.pad([midi(x) for x in tones], bar + 0.4, 0.9, cutoff=2600), t0, 1.0)
            for i in range(8):
                A.place(stems["mel"], A.marimba(midi(tones[i % 3] + 12), 0.4, 0.8), t0 + i * beat / 2, 1.0, 0.2)
            for i in range(4):
                A.place(stems["bass"], A.bass(midi(root), beat * 0.8, 1.0), t0 + i * beat, 1.0)
                A.place(stems["drums"], A.kick(0.9), t0 + i * beat, 1.0)
                if i % 2:
                    A.place(stems["drums"], A.clap(0.8), t0 + i * beat, 1.0)

    g = {"mel": 0.9, "bass": 0.9, "drums": 0.7, "pad": 0.8, "fx": 0.6}
    if gains:
        g.update(gains)
    mix = sum(stems[k] * g[k] for k in stems)
    mix = A.reverb(mix, wet=0.22, decay=1.8)
    mix = A.normalize_peak(mix, 0.9)
    return mix[: int(total * SR)], bar


if __name__ == "__main__":
    import sys

    import soundfile as sf

    secs = [(0, "playful"), (17, "mystery"), (34, "comic_minor"), (52, "climb"), (70, "reveal"), (86, "hush"), (94, "finale")]
    m, _ = compose(secs, 105)
    sf.write(sys.argv[1], m, SR)
    print("ok", m.shape)
