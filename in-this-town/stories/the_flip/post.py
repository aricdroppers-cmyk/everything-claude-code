"""Post config for 'The Flip'."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "src"))
import replay  # noqa: E402

SHOT_ORDER = [f"s{i:02d}" for i in range(1, 32)]
BPM = 110
MUSIC_GAIN = 0.32
TAIL = 0.0

TRANSITIONS = {
    "s02": "up", "s03": "right", "s05": "left", "s06": "right", "s07": "left", "s08": "right", "s09": "left",
    "s11": "up", "s12": "down", "s16": "right", "s17": "left", "s18": "right", "s20": "left", "s21": "right",
    "s23": "up", "s24": "up", "s26": "right", "s28": "flash", "s29": "right", "s30": "left",
}


def fx(tm):
    e = []
    tf = tm.w("hook", "flips")
    e.append(("speed", tf, tm.e("hook"), 1.0))
    e.append(("shake", tf, tf + 0.6, 8))
    e.append(("zoom", tm.w("guy", "space"), tm.e("guy") + 0.3, 1.12))
    e.append(("speed", tm.s("rules"), tm.s("rules") + 0.5, 0.8))
    e.append(("zoom", tm.s("cat2"), tm.e("cat2") + 0.3, 1.15))
    ts = tm.s("stopped")
    e.append(("shake", ts, ts + 0.4, 14))
    e.append(("shake", tm.w("stopped", "sideways"), tm.w("stopped", "sideways") + 0.35, 10))
    e.append(("speed", tm.s("left"), tm.e("left") + 0.2, 1.0))
    e.append(("speed", tm.s("slide"), tm.e("slide"), 0.7))
    e.append(("shake", tm.w("slide", "bank"), tm.w("slide", "bank") + 0.4, 10))
    e.append(("speed", tm.s("tried"), tm.e("tried"), 0.6))
    e.append(("zoom", tm.s("edge"), tm.e("edge") + 0.2, 1.1))
    e.append(("speed", tm.s("coin"), tm.s("coin") + 1.0, 1.0))
    e.append(("zoom", tm.w("push", "pushed"), tm.e("push") + 0.3, 1.12))
    tfe = tm.s("fell")
    e.append(("speed", tfe, tm.w("fell", "landed"), 1.0))
    tl = tm.w("fell", "landed")
    e.append(("shake", tl, tl + 0.7, 18))
    e.append(("flash", tl, tl + 0.15))
    return e


def sfx(tm):
    c = []
    c.append(("bell", tm.w("hook", "midnight", which=1), 0.35))
    c.append(("thud", 0.75, 0.25))
    c.append(("meow", 0.95, 0.35))
    c.append(("rumble", tm.w("hook", "flips", which=1) - 0.2, 0.8))
    c.append(("whoosh", tm.w("hook", "flips", which=1), 0.8))
    c.append(("whoosh", tm.w("guy", "space", which=1) - 0.2, 0.7))
    c.append(("pop", tm.w("sam", "sam", which=1), 0.4))
    c.append(("thud", tm.w("sam2", "fallen", which=1), 0.6))
    c.append(("ding", tm.w("rules", "fifty", which=1), 0.35))
    c.append(("sparkle", tm.w("rich", "both", which=1), 0.35))
    c.append(("ting", tm.w("normal", "seatbelts", which=1), 0.3))
    c.append(("snore", tm.s("grandma"), 0.45))
    c.append(("meow", tm.w("cat", "biscuit", which=1), 0.5))
    c.append(("whoosh", tm.s("cat2") + 0.1, 0.5))
    c.append(("whoosh", tm.s("cat2") + 0.6, 0.45, 0.4))
    c.append(("pop", tm.w("why", "theory", which=1), 0.35))
    c.append(("bell", tm.w("tuesday", "midnight", which=1), 0.35))
    c.append(("rumble", tm.w("tuesday", "flip", which=1) - 0.3, 0.7))
    c.append(("impact", tm.s("stopped"), 0.9))
    c.append(("creak", tm.w("stopped", "sideways", which=1), 0.6))
    c.append(("whoosh", tm.s("left"), 0.8))
    c.append(("honk", tm.w("slide", "lake", which=1) - 0.3, 0.45))
    c.append(("impact", tm.w("slide", "bank", which=1), 0.5))
    c.append(("whoosh", tm.w("slide", "toupee", which=1), 0.5))
    c.append(("crowd", tm.s("mayor"), 0.3))
    c.append(("crowd", tm.e("mayor_line") - 0.2, 0.4))
    c.append(("creak", tm.w("tried", "pushed", which=1), 0.4))
    c.append(("ting", tm.w("tried", "magnet", which=1) + 0.3, 0.5))
    c.append(("crickets", tm.s("nothing"), 0.5))
    c.append(("meow", tm.s("biscuit") + 0.2, 0.35))
    c.append(("whoosh", tm.s("follow"), 0.4))
    c.append(("riser", tm.s("edge"), 0.3))
    c.append(("impact", tm.w("ridges", "giant", which=1), 0.5))
    c.append(("ting", tm.w("coin", "coin", which=1), 0.6))
    c.append(("whoosh", tm.w("flips", "flips", which=1), 0.6))
    c.append(("ting", tm.w("flips", "flips", which=1) + 0.4, 0.4))
    c.append(("heartbeat", tm.w("push", "looked", which=1), 0.6))
    c.append(("meow", tm.w("push", "pushed", which=1) - 0.4, 0.4))
    c.append(("creak", tm.s("fell"), 0.7))
    c.append(("rumble", tm.s("fell") + 0.3, 0.8))
    c.append(("impact", tm.w("fell", "landed", which=1), 1.0))
    c.append(("crowd", tm.w("fell", "heads", which=1), 0.5))
    c.append(("sparkle", tm.w("saved", "saved", which=1), 0.4))
    c.append(("thud", tm.w("saved", "knocked", which=1) + 0.3, 0.6))
    c.append(("whoosh", tm.w("clue", "back", which=1) - 0.2, 0.6))
    c.append(("heartbeat", tm.w("clue", "look", which=1), 0.6))
    c.append(("ting", tm.w("end", "heads", which=1), 0.5))
    c.append(("whoosh", tm.e("end") - 0.4, 0.5))
    return c


def music(tm):
    return [
        (0, "playful"),
        (tm.s("why"), "mystery"),
        (tm.s("tuesday"), "hush"),
        (tm.s("left"), "comic_minor"),
        (tm.s("nothing"), "hush"),
        (tm.s("biscuit"), "climb"),
        (tm.s("edge"), "mystery"),
        (tm.s("coin"), "reveal"),
        (tm.s("push"), "hush"),
        (tm.s("fell"), "finale"),
        (tm.s("practice"), "playful2"),
        (tm.s("clue"), "mystery"),
    ]


def music_automation(tm):
    return [
        (tm.s("push"), tm.s("fell"), 0.4),
        (tm.s("clue"), tm.w("end", "training"), 0.55),
    ]


NO_CAPTIONS = []
# s01: Biscuit pushes the mug off the wall at +16 frames
REPLAY = dict(rel=(4, 28), box=(620, 860, 1.5), ring=(1.0, 0.9, 300), slow=0.6)


def inserts(tm):
    return [replay.make(tm.w("clue", "go", which=1), tm.w("end", "training", which=2) + 0.2, **REPLAY)]
