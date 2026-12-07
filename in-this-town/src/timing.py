"""Timing helpers shared by shot scripts. timing.json maps line ids to start/end + word times (seconds)."""
import json
import os

FPS = 30


class Timing:
    def __init__(self, path):
        self.d = json.load(open(path))
        self.lines = self.d["lines"]
        self.total = self.d["total"]

    def s(self, lid):
        return self.lines[lid]["start"]

    def e(self, lid):
        return self.lines[lid]["end"]

    def word(self, lid, needle, which="start", nth=0):
        """Time of the nth word in line containing `needle` (case-insensitive prefix match)."""
        k = 0
        for w, s, e in self.lines[lid]["words"]:
            if w.lower().strip(".,!?;:'\"").startswith(needle.lower()):
                if k == nth:
                    return s if which == "start" else e
                k += 1
        return self.s(lid)

    def F(self, t):
        return int(round(t * FPS)) + 1

    def fs(self, lid):
        return self.F(self.s(lid))

    def fe(self, lid):
        return self.F(self.e(lid))

    def fw(self, lid, needle, which="start", nth=0):
        return self.F(self.word(lid, needle, which, nth))


def estimate(lines, out, wps=3.7):
    t = 0.15
    d = {"lines": {}}
    for lid, spk, text, pause, ex in lines:
        ws = text.split()
        st = t
        words = []
        for w in ws:
            dur = max(0.18, len(w) * 0.055)
            words.append([w, t, t + dur])
            t += dur + 0.02
        d["lines"][lid] = {"start": st, "end": t, "words": words, "speaker": spk}
        t += pause
    d["total"] = t + 0.3
    json.dump(d, open(out, "w"), indent=1)
    return d
