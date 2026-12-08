"""Post config for 'The Laughing Sun'."""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "src"))
import replay  # noqa: E402

SHOT_ORDER = [f"s{i:02d}" for i in range(1, 35)]
BPM = 116
MUSIC_GAIN = 0.32
TAIL = 0.0

TRANSITIONS = {
    "s02": "right", "s03": "left", "s05": "up", "s06": "right", "s07": "left", "s08": "right", "s09": "left",
    "s11": "down", "s12": "right", "s14": "up", "s15": "left", "s17": "flash", "s19": "up", "s20": "right",
    "s21": "up", "s25": "right", "s29": "flash", "s30": "right", "s33": "left",
}


def fx(tm):
    e = []
    tl = tm.w("hook", "laughs")
    e.append(("flash", tl, tl + 0.18))
    e.append(("speed", tm.w("guy", "electric"), tm.e("guy"), 0.7))
    e.append(("zoom", tm.w("leo2", "leave"), tm.e("leo2") + 0.25, 1.12))
    e.append(("dark", tm.w("night", "dark"), tm.e("night"), 0.25))
    e.append(("speed", tm.w("grandma", "power"), tm.e("grandma"), 0.9))
    e.append(("zoom", tm.s("fish2"), tm.e("fish2") + 0.3, 1.18))
    e.append(("shake", tm.w("gma2", "pulled"), tm.w("gma2", "pulled") + 0.45, 8))
    e.append(("speed", tm.s("mayor_line"), tm.e("mayor_line"), 0.6))
    tc = tm.w("chaos", "cannons")
    e.append(("shake", tc, tc + 0.5, 12))
    e.append(("speed", tm.s("chaos"), tm.e("chaos"), 0.8))
    e.append(("speed", tm.s("climb"), tm.s("climb") + 0.6, 0.8))
    e.append(("zoom", tm.s("bored"), tm.e("bored") + 0.3, 1.15))
    e.append(("zoom", tm.s("punch"), tm.e("punch") + 0.2, 1.1))
    tla = tm.w("laugh", "loudest")
    e.append(("shake", tla, tm.e("laugh") + 0.3, 16))
    e.append(("flash", tla, tla + 0.25))
    e.append(("speed", tm.s("brightest"), tm.e("brightest"), 1.0))
    e.append(("dark", tm.w("hurry", "dark"), tm.e("hurry") + 1.0, 0.3))
    return e


def sfx(tm):
    c = []
    c.append(("sparkle", 0.2, 0.3))
    c.append(("laugh", tm.w("hook", "laughs", which=1) - 0.1, 0.55))
    c.append(("ding", tm.w("hook", "shines", which=1), 0.35))
    c.append(("pop", tm.w("guy", "guy", which=1), 0.35))
    c.append(("crowd_laugh", tm.w("guy", "comedian", which=1), 0.35))
    c.append(("pop", tm.w("leo", "leo", which=1), 0.4))
    c.append(("crickets", tm.w("leo", "funny", which=1), 0.5))
    c.append(("whoosh", tm.w("leo2", "leave", which=1) - 0.2, 0.6))
    c.append(("whoosh", tm.s("rules") - 0.15, 0.6))
    c.append(("honk", tm.w("rules", "clowns", which=1), 0.5))
    c.append(("honk", tm.w("rules", "clowns", which=1) + 0.4, 0.4, 0.3))
    c.append(("laugh", tm.w("normal", "tickle", which=1), 0.45))
    c.append(("snore", tm.w("night", "sleep", which=1), 0.5))
    c.append(("crickets", tm.w("night", "dark", which=1), 0.35))
    c.append(("laugh", tm.w("grandma", "laughs", which=1), 0.6))
    c.append(("sparkle", tm.w("grandma", "power", which=1), 0.4))
    c.append(("pop", tm.w("fish", "noodle", which=1), 0.35))
    c.append(("ting", tm.w("fish2", "judging", which=1), 0.35))
    c.append(("alarm", tm.s("morning") + 0.2, 0.4))
    c.append(("crickets", tm.w("jokes", "nothing", which=1), 0.5))
    c.append(("crickets", tm.w("jokes", "nothing", nth=1, which=1), 0.5))
    c.append(("laugh", tm.s("gma2"), 0.6))
    c.append(("impact", tm.w("gma2", "pulled", which=1), 0.5))
    c.append(("crickets", tm.s("owls"), 0.4))
    c.append(("crowd", tm.s("mayor"), 0.3))
    c.append(("crowd", tm.e("mayor_line") - 0.2, 0.45))
    c.append(("cannon", tm.w("chaos", "cannons", which=1) - 0.15, 0.7))
    c.append(("honk", tm.w("chaos", "cannons", which=1) + 0.3, 0.4))
    c.append(("ding", tm.w("chaos", "machines", which=1), 0.4))
    c.append(("squeak", tm.w("chaos", "slipped", which=1), 0.5))
    c.append(("thud", tm.w("chaos", "purpose", which=1) - 0.1, 0.7))
    c.append(("squeak", tm.s("twice"), 0.5))
    c.append(("thud", tm.s("twice") + 0.25, 0.7))
    c.append(("crickets", tm.s("nothing"), 0.5))
    c.append(("whoosh", tm.s("climb") + 0.2, 0.5))
    c.append(("riser", tm.w("climb", "behind", which=1) - 0.6, 0.35))
    c.append(("impact", tm.w("sun", "there", which=1), 0.6))
    c.append(("pop", tm.w("bored", "bored", which=1), 0.3))
    c.append(("snore", tm.s("heard"), 0.35))
    c.append(("crickets", tm.e("joke"), 0.45))
    c.append(("ding", tm.w("punch", "brighter", which=1), 0.35))
    c.append(("crickets", tm.e("punch"), 0.7))
    c.append(("snort", tm.w("silence", "snort", which=1), 0.9))
    c.append(("rumble", tm.w("laugh", "loudest", which=1) - 0.2, 0.9))
    c.append(("crowd_laugh", tm.w("laugh", "loudest", which=1), 0.7))
    c.append(("laugh", tm.w("laugh", "loudest", which=1), 0.8, -0.1))
    c.append(("sparkle", tm.s("brightest"), 0.5))
    c.append(("crowd", tm.s("brightest") + 0.3, 0.5))
    c.append(("pop", tm.w("noodle", "bubbles", which=1), 0.4))
    c.append(("pop", tm.w("noodle", "bubbles", which=1) + 0.15, 0.3))
    c.append(("pop", tm.w("noodle", "bubbles", which=1) + 0.27, 0.3))
    c.append(("whoosh", tm.w("clue", "back", which=1) - 0.2, 0.6))
    c.append(("heartbeat", tm.w("clue", "look", which=1), 0.6))
    c.append(("ding", tm.s("yawn"), 0.3))
    c.append(("riser", tm.s("hurry") - 0.3, 0.25))
    return c


def music(tm):
    return [
        (0, "playful"),
        (tm.s("fish"), "mystery"),
        (tm.s("morning") - 0.2, "hush"),
        (tm.s("mayor") - 0.2, "comic_minor"),
        (tm.s("nothing"), "hush"),
        (tm.s("climb"), "climb"),
        (tm.s("sun"), "reveal"),
        (tm.s("heard"), "mystery"),
        (tm.s("joke"), "hush"),
        (tm.w("laugh", "loudest") - 0.1, "finale"),
        (tm.s("clue"), "mystery"),
        (tm.s("tomorrow"), "playful2"),
        (tm.s("hurry"), "hush"),
    ]


def music_automation(tm):
    return [
        (tm.s("joke"), tm.w("laugh", "loudest") - 0.1, 0.0),
        (tm.s("clue"), tm.e("yawn"), 0.55),
    ]


NO_CAPTIONS = []
# s01 sun (yawn at +6..+36 frames)
REPLAY = dict(rel=(0, 48), box=(540, 940, 1.5), ring=(1.0, 1.0, 490))


def inserts(tm):
    return [replay.make(tm.w("clue", "go", which=1), tm.e("yawn") + 0.1, **REPLAY)]
