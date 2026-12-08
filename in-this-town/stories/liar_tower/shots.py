"""Shot scripts for 'The Liar Tower'.

blender -b -P shots.py -- <shot> <mode: preview|final|frames> <out_dir> [frame list]
All animation is keyed in GLOBAL frames (frame 1 = t 0.0s of the final video).
"""
import json
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "src"))
import blib as B  # noqa: E402
import sets as S  # noqa: E402
from timing import Timing  # noqa: E402

bpy = B.bpy
T = Timing(os.path.join(HERE, "timing.json"))
ENV = {}
if os.path.exists(os.path.join(HERE, "mouth.json")):
    ENV = json.load(open(os.path.join(HERE, "mouth.json")))  # speaker -> list of 0/1 per global frame
r = math.radians


def talk(speaker, f0, f1):
    env = ENV.get(speaker, [])
    return {f: bool(env[f - 1]) for f in range(f0, f1 + 1) if 0 <= f - 1 < len(env)}


def shot_range(first_line, last_line, pad_in=0.0, pad_out=0.0):
    """Shot covers from first_line start to the start of the line after last_line."""
    ids = list(T.lines.keys())
    f0 = T.F(T.s(first_line) - pad_in) if first_line != ids[0] else 1
    i = ids.index(last_line)
    if i + 1 < len(ids):
        f1 = T.F(T.s(ids[i + 1])) - 1
    else:
        f1 = T.F(T.total)
    return f0, f1


def cam_rig(lens=24):
    cam, tgt = B.camera(lens=lens, loc=(0, -10, 2), target=(0, 0, 1))
    return cam, tgt


def mystery_jolt(tower, f, floors_up=1, dur=10):
    """Whole tower lifts by `floors_up` floors (new floors come from below ground) with squash/stretch."""
    R = tower.root
    z0 = R.location.z
    z1 = z0 + S.H * floors_up
    B.key(R, "location", f - 1, (R.location.x, R.location.y, z0))
    B.key(R, "location", f + int(dur * 0.45), (R.location.x, R.location.y, z1 + S.H * 0.35 * floors_up))
    B.key(R, "location", f + dur, (R.location.x, R.location.y, z1))
    B.key(R, "scale", f - 1, (1, 1, 1))
    B.key(R, "scale", f + int(dur * 0.3), (0.94, 0.94, 1.04))
    B.key(R, "scale", f + dur, (1, 1, 1))
    R.location.z = z1


def bury(tower, n):
    """Extend a tower n floors below ground so it can be lifted."""
    tower.set_floors(tower.floors + n)
    tower.root.location.z -= S.H * n


# ============================================================== SHOTS
def s01():
    """Hook: Gus lies about Doris's haircut -> his house grows. Mystery tower jolts in background (clue)."""
    f0, f1 = shot_range("hook", "hook")
    town = S.build_town(gus_floors=1)
    bury(town.myst, 6)
    mystery_jolt(town.myst, f0 + 14, floors_up=3, dur=14)
    gus = S.gus_char((-7.6, 5.2, 0.16), rot_z=r(70))
    dor = S.doris_char((-5.9, 4.9, 0.16), rot_z=r(-65))
    # Doris shows off hair (turns head side to side), happy
    dor.face_track(f0, f1, [(f0, "happy"), (T.fw("hook", "lie") - 4, "proud")])
    for i, f in enumerate(range(f0, f0 + 40, 10)):
        dor.pose(f, head=(0, 0, 18 if i % 2 else -18))
    dor.pose(f0 + 44, head=(0, 0, 0))
    dor.idle(f0, f1)
    fl = T.fw("hook", "lie")
    fg = T.fw("hook", "grows")
    gus.face_track(f0, f1, [(f0, "worried"), (fl - 8, "smug"), (fg + 4, "shocked")])
    gus.pose(f0, arm_r=(0, 0, 0), head=(-8, 0, 0))
    gus.pose(fl - 6, arm_r=(-95, 0, -10), head=(0, 0, 0))
    gus.pose(fl + 2, arm_r=(-110, 0, -10))
    gus.pose(fl + 6, arm_r=(-100, 0, -10))
    gus.pose(fg + 4, arm_r=(-100, 0, -10), head=(0, 0, 0))
    gus.pose(fg + 12, arm_r=(-20, 0, 30), arm_l=(-20, 0, -30), head=(25, 0, 0))
    town.gus.grow(fg, 1, dur=10)
    gus.jump(fg + 2, 0.35, 10)
    cam, tgt = cam_rig(24)
    B.cam_move(cam, tgt, [
        (f0, (-6.3, 1.2, 1.9), (-6.6, 5.0, 2.05), 24),
        (fg - 2, (-6.0, -0.6, 1.9), (-7.0, 6.5, 2.6), 22),
        (fg + 12, (-5.0, -5.0, 2.2), (-8.5, 10, 5.8), 20),
        (f1, (-5.4, -5.6, 2.3), (-8.6, 10, 6.3), 20),
    ])
    B.handheld(cam, 0.03, 18)
    return f0, f1


def s02():
    """'See that guy? He told his wife he loved her cooking. Now he lives on floor 312!'"""
    f0, f1 = shot_range("guy", "guy2")
    town = S.build_town(gus_floors=2)
    top_z = 0.16 + (312 - 1) * S.H
    tx, ty = S.TALL_X, S.NORTH_Y + 1
    # wife at ground with a pot of green slop
    wife = S.townsfolk("Wife", (tx + 0.6, ty - 2.9, 0.16), rot_z=r(-10), seed=21)
    pot = B.cyl("pot", 0.32, 0.36, (0, -0.55, 0.85), "#8892A0", parent=wife.torso, verts=20)
    B.sphere("slop", 0.3, (0, 0, 0.36), "#7BC043", parent=pot, scale=(1, 1, 0.45), material=B.mat("#7BC043", rough=0.2))
    wife.pose(f0, arm_l=(-70, 0, 15), arm_r=(-70, 0, -15))
    wife.face_track(f0, f1, [(f0, "happy")])
    # husband on top balcony with a plate
    bal = B.rbox("balcony", (3.4, 1.6, 0.25), (tx, ty - 2.0 - 0.7, top_z), "white", bevel=0.05, origin="bottom")
    B.fence("rail", (tx - 1.6, ty - 3.45, top_z + 0.25), (tx + 1.6, ty - 3.45, top_z + 0.25), h=0.7)
    hus = S.townsfolk("Husband", (tx - 0.4, ty - 2.6, top_z + 0.25), rot_z=r(10), seed=8)
    plate = B.cyl("plate", 0.3, 0.04, (-0.75, -0.45, 0.35), "white", parent=hus.torso)
    B.sphere("goo", 0.22, (0, 0, 0.05), "#7BC043", parent=plate, scale=(1, 1, 0.5))
    hus.pose(f0, arm_l=(-60, 0, 0))
    fn = T.fw("guy2", "now")
    hus.wave(fn + 18, f1 - 2)
    hus.face_track(f0, f1, [(f0, "worried"), (fn + 18, "happy")])
    sign = B.text_obj("sign312", "312", size=1.1, loc=(tx + 1.2, ty - 2.12, top_z + 2.25), color="#E23B33", extrude=0.08)
    for i in range(5):
        B.cloud(f"hc{i}", (tx + random.uniform(-40, 40), ty + random.uniform(20, 80), top_z - random.uniform(10, 40)), s=3, seed=40 + i)
    cam, tgt = cam_rig(22)
    fw = T.fw("guy", "wife")
    B.cam_move(cam, tgt, [
        (f0, (tx + 4.5, ty - 10, 2.2), (tx + 0.4, ty - 2.5, 2.0), 24),
        (fn - 2, (tx + 3.2, ty - 8.5, 1.8), (tx + 0.4, ty - 2.5, 1.9), 26),
        (fn + 14, (tx + 2.6, ty - 10.0, top_z + 0.2), (tx, ty - 2.6, top_z + 2.0), 26),
        (f1, (tx + 1.8, ty - 8.6, top_z + 1.0), (tx, ty - 2.6, top_z + 2.0), 26),
    ])
    # ease-in-out for the big vertical whip
    B.handheld(cam, 0.03, 20)
    return f0, f1


def s03():
    """'My name is Max, and I have never told a single lie. One floor. Best view of everybody's feet.'"""
    f0, f1 = shot_range("max", "max2")
    town = S.build_town(gus_floors=2)
    mx = S.max_char((0, 6.3, 0.16), rot_z=0)
    fm = T.fw("max", "max")
    fn = T.fw("max", "never")
    f2 = T.fs("max2")
    fb = T.fw("max2", "best")
    mx.face_track(f0, f1, [(f0, "happy"), (fn, "proud"), (f2, "proud"), (fb, "happy")], talk_env=talk("N", f0, f1))
    mx.pose(f0, arm_r=(0, 0, 0))
    mx.wave(fm - 2, fm + 18)
    mx.pose(fn + 2, arm_l=(0, 0, -40), arm_r=(0, 0, 40))
    mx.pose(fn + 8, arm_l=(-10, 0, -55), arm_r=(-10, 0, 55), torso=(-4, 0, 0))
    mx.pose(f2 + 2, arm_l=(-10, 0, -55), arm_r=(-10, 0, 55))
    mx.pose(f2 + 8, arm_r=(-150, 0, 20), arm_l=(-10, 0, -40))  # points up at the one floor
    mx.pose(fb, arm_r=(-150, 0, 20))
    mx.pose(fb + 8, arm_r=(0, 0, 20), arm_l=(0, 0, -20), head=(20, 0, 0), torso=(0, 0, 0))
    cam, tgt = cam_rig(26)
    B.cam_move(cam, tgt, [
        (f0, (0.6, 1.0, 1.3), (0, 6.3, 1.6), 30),
        (f2 - 2, (0.4, 2.6, 1.35), (0, 6.3, 1.7), 32),
        (f2 + 6, (-1.5, 0.5, 0.5), (0, 8.5, 5.0), 18),
        (f1, (-1.7, 0.0, 0.45), (0.5, 9.0, 8.0), 16),
    ])
    B.handheld(cam, 0.025, 18)
    return f0, f1



import props as P  # noqa: E402


def town_cam(lens=24):
    return cam_rig(lens)


def s04():
    """'Here's how it works. Honest people live on the ground.' — aerial over town."""
    f0, f1 = shot_range("rules", "rules")
    town = S.build_town(gus_floors=2)
    S.max_char((0, 6.3, 0.16))
    cam, tgt = cam_rig(24)
    fh = T.fw("rules", "honest")
    B.cam_move(cam, tgt, [
        (f0, (-26, -30, 70), (-4, 14, 0), 22),
        (fh, (-14, -22, 38), (0, 10, 2), 24),
        (f1, (-4, -14, 16), (0, 8.5, 1.5), 26),
    ])
    B.handheld(cam, 0.05, 25)
    return f0, f1


def s05():
    """'Salesmen live in the clouds.'"""
    f0, f1 = shot_range("sales", "sales")
    town = S.build_town(gus_floors=2, mystery_floors=200)
    top = 0.0 + 42 * S.H
    t = B.Tower("salesT", (60, 40, 0), floors=42, w=6, d=6, wall="#FFE08A", roof="#E2563B", roof_kind="flat", shutter="red")
    zt = top + 0.35
    sm = S.sales_char((60, 39, zt), rot_z=r(-15))
    board = P.sign_board("sale", "SALE!", (60, 38.3, zt + 2.75), w=1.9, h=0.95, size=0.6)
    board.rotation_euler = (0, r(-6), r(-15))
    B.rbox("stick", (0.08, 0.08, 1.2), (0, 0.1, -1.0), "wood", bevel=0.02, parent=board)
    sm.pose(f0, arm_r=(-165, 0, -8), arm_l=(-165, 0, 8))
    sm.face_track(f0, f1, [(f0, "happy")], talk_env={f: (f // 4) % 2 == 0 for f in range(f0, f1)})
    for i, f in enumerate(range(f0, f1, 8)):
        B.key(board, "location", f, (60, 38.3, zt + 2.75 + (0.12 if i % 2 else 0)))
    rng = random.Random(9)
    for i in range(14):
        B.cloud(f"sc{i}", (60 + rng.uniform(-28, 28), 40 + rng.uniform(-14, 50), zt + rng.uniform(-9, 3)), s=rng.uniform(1.3, 2.6), seed=60 + i)
    for (cx, cy, cz) in ((52, 33, zt - 2.5), (68, 34, zt - 3), (57, 30, zt - 4.5), (63, 46, zt + 1)):
        B.cloud("near", (cx, cy, cz), s=1.4, seed=int(cx))
    cam, tgt = cam_rig(26)
    B.cam_move(cam, tgt, [
        (f0, (63.5, 28.5, zt + 3.6), (60, 39, zt + 1.4), 24),
        (f1, (62.8, 30.5, zt + 2.6), (60, 39, zt + 1.7), 28),
    ])
    B.handheld(cam, 0.04, 18)
    return f0, f1


def s06():
    """'Lawyers need oxygen masks.'"""
    f0, f1 = shot_range("lawyer", "lawyer")
    S.build_sky()
    B.ground_plane(1200, "grass")
    zt = 80 * S.H + 0.35
    B.Tower("lawT", (0, 0, 0), floors=80, w=6, d=6, wall="#A9D3F5", roof="#DCE3EC", roof_kind="flat", shutter=None)
    lw = S.lawyer_char((0, -0.8, zt), rot_z=0)
    case = B.rbox("case", (0.6, 0.2, 0.45), (0, 0, -0.95), "#6B3F22", bevel=0.04, parent=lw.arm_l)
    lw.face_track(f0, f1, [(f0, "worried")])
    lw.idle(f0, f1, amp=2)
    rng = random.Random(3)
    for i in range(22):
        B.cloud(f"lc{i}", (rng.uniform(-60, 60), rng.uniform(-50, 90), zt - rng.uniform(12, 30)), s=rng.uniform(4, 7), seed=80 + i)
    # 'puff' of breath from mask
    cam, tgt = cam_rig(28)
    B.cam_move(cam, tgt, [
        (f0, (4.0, -6.5, zt + 5.0), (0, -0.8, zt + 0.6), 24),
        (f1, (2.6, -5.0, zt + 3.4), (0, -0.8, zt + 1.0), 28),
    ])
    B.handheld(cam, 0.03, 16)
    return f0, f1


def s07():
    """'And the mayor? He takes a rocket home.'"""
    f0, f1 = shot_range("mayor", "mayor")
    town = S.build_town(gus_floors=2)
    base = (-40, 41.0, 0.0)
    pad = B.cyl("pad", 2.6, 0.3, base, "#30333C", verts=32)
    R, flame = P.rocket(base[:2] + (0.3,), scale=1.0)
    may = S.mayor_char((0, 0, 0), rot_z=0)
    may.root.parent = R
    may.root.scale = (0.6,) * 3
    may.root.location = (0, -0.62, 2.65)
    fr = T.fw("mayor", "rocket")
    fl = fr - 6
    may.face_track(f0, f1, [(f0, "smug"), (fl, "happy")])
    may.wave(f0 + 4, fl)
    B.key(flame, "scale", f0, (0.3, 0.3, 0.3))
    B.key(flame, "scale", fl, (1.0, 1.0, 1.4))
    for f in range(fl, f1 + 1, 2):
        B.key(flame, "scale", f, (1.0, 1.0, 1.2 + 0.25 * ((f // 2) % 2)))
    B.key(R, "location", fl, base[:2] + (0.3,))
    B.key(R, "location", f1 + 6, base[:2] + (60.0,), easing="EASE_IN")
    P.smoke_puffs((base[0], base[1], 0.8), fl, f1, n=16, spread=4, seed=2)
    cam, tgt = cam_rig(22)
    B.cam_move(cam, tgt, [
        (f0, (-33, 29, 1.4), (-40, 41.0, 4.0), 22),
        (fl, (-34, 30, 1.6), (-40, 41.0, 5.0), 22),
        (f1, (-35, 31, 2.0), (-40, 41.0, 30.0), 20),
    ])
    B.handheld(cam, 0.06, 10)
    return f0, f1


def s08():
    """Grandma: 'only lies once a year. On her birthday. She says she's twenty-nine. Sixty-two floors.'"""
    f0, f1 = shot_range("grandma", "grandma2")
    town = S.build_town(gus_floors=2)
    gx, gy = S.GMA_X, S.NORTH_Y
    top = 0.16 + 61 * S.H
    B.rbox("gbal", (4.0, 1.8, 0.25), (gx, gy - 2.2 - 0.8, top), "white", bevel=0.05, origin="bottom")
    B.fence("grail", (gx - 1.9, gy - 3.6, top + 0.25), (gx + 1.9, gy - 3.6, top + 0.25), h=0.7)
    gm = S.grandma_char((gx - 0.7, gy - 2.7, top + 0.25), rot_z=r(15))
    P.cake((gx + 0.8, gy - 2.9, top + 0.25))
    f29 = T.fw("grandma2", "twenty")
    f62 = T.fw("grandma2", "sixty")
    gm.face_track(f0, f1, [(f0, "happy"), (f29 - 4, "smug"), (f29 + 10, "happy")])
    gm.idle(f0, f1)
    gm.pose(f29 - 4, arm_l=(-40, 0, -20), arm_r=(-70, 0, 30))
    gm.pose(f29 + 12, arm_l=(0, 0, -10), arm_r=(0, 0, 10))
    # confetti-ish sparkle flames
    cam, tgt = cam_rig(28)
    B.cam_move(cam, tgt, [
        (f0, (gx + 3.5, gy - 8.5, top + 1.6), (gx, gy - 2.8, top + 1.3), 30),
        (f62 - 3, (gx + 2.2, gy - 7.4, top + 1.4), (gx, gy - 2.8, top + 1.3), 34),
        (f62 + 18, (gx + 40, gy - 130, top * 0.55), (gx, gy, top * 0.48), 24),
        (f1, (gx + 44, gy - 140, top * 0.5), (gx, gy, top * 0.48), 24),
    ])
    B.handheld(cam, 0.03, 18)
    return f0, f1


def s09():
    """Pancake: 'has a doghouse with seven floors. Nobody knows what he lied about.'"""
    f0, f1 = shot_range("dog", "dog2")
    town = S.build_town(gus_floors=2)
    dx, dy = 4.6, 7.6
    dog = B.make_dog("Pancake", (dx - 0.1, dy - 1.5, 0.16), rot_z=r(-10), scale=1.0)
    fd2 = T.fs("dog2")
    seven = T.fw("dog", "seven")
    B.wag(dog["tail"], f0, fd2 + 6)
    B.key(dog["head"], '["expr"]', f0, float(B.EXPRS.index("happy") * 3), interp="CONSTANT")
    B.key(dog["head"], '["expr"]', fd2 + 4, float(B.EXPRS.index("suspicious") * 3), interp="CONSTANT")
    B.key(dog["head"], '["expr"]', fd2 + 22, float(B.EXPRS.index("smug") * 3), interp="CONSTANT")
    for f, a in ((fd2 + 4, 0), (fd2 + 10, 25), (fd2 + 20, -25), (fd2 + 30, 0)):
        B.key(dog["neck"], "rotation_euler", f, (0, 0, r(a)))
    cam, tgt = cam_rig(26)
    B.cam_move(cam, tgt, [
        (f0, (dx + 0.5, dy - 4.4, 0.75), (dx, dy - 1.5, 0.7), 28),
        (seven - 4, (dx + 1.6, dy - 6.0, 1.0), (dx, dy, 2.2), 24),
        (fd2 - 2, (dx + 2.2, dy - 7.4, 1.6), (dx, dy, 4.6), 22),
        (fd2 + 6, (dx + 0.4, dy - 4.0, 0.85), (dx - 0.1, dy - 1.6, 0.75), 30),
        (f1, (dx + 0.3, dy - 3.6, 0.82), (dx - 0.1, dy - 1.6, 0.75), 34),
    ])
    B.handheld(cam, 0.02, 18)
    return f0, f1


def s10():
    """'But three weeks ago, a tower appeared in the middle of town.' — tilt up the mystery tower."""
    f0, f1 = shot_range("myst", "myst")
    town = S.build_town(gus_floors=2)
    mx, my = S.MYST
    rng = random.Random(4)
    for i in range(10):
        c = S.townsfolk(f"tf{i}", (mx + rng.uniform(-9, 9), my - 16 - rng.uniform(0, 8), 0.2), rot_z=r(180 + rng.uniform(-20, 20)), seed=i + 30)
        c.pose(f0, head=(-25, 0, 0))
        c.idle(f0, f1)
    cam, tgt = cam_rig(20)
    B.cam_move(cam, tgt, [
        (f0, (mx + 3, my - 34, 1.2), (mx, my, 8), 20),
        (f1, (mx + 2, my - 28, 1.0), (mx, my, 120), 18),
    ])
    B.handheld(cam, 0.03, 20)
    return f0, f1


def s11():
    """'Nobody built it. Nobody lives in it.' — dolly toward dark door, empty glowing windows."""
    f0, f1 = shot_range("myst2", "myst2")
    town = S.build_town(gus_floors=2, dusk=True)
    mx, my = S.MYST
    cam, tgt = cam_rig(24)
    fl = T.fw("myst2", "lives")
    B.cam_move(cam, tgt, [
        (f0, (mx - 2, my - 14, 1.6), (mx, my - 4, 2.2), 26),
        (fl - 2, (mx - 1, my - 9.5, 1.7), (mx, my - 4, 2.0), 28),
        (fl, (mx + 6, my - 12, 9), (mx, my - 4, 12), 24),
        (f1, (mx + 7, my - 13, 14), (mx, my - 4, 18), 24),
    ])
    B.handheld(cam, 0.02, 25)
    return f0, f1


def s12():
    """Night: 'And every single night... it grows a hundred floors.' — tower erupts upward out of the ground."""
    f0, f1 = shot_range("myst3", "myst3")
    town = S.build_town(night=True, gus_floors=2, mystery_floors=200)
    mx, my = S.MYST
    P.moon((mx - 70, my + 520, 380), radius=75)
    fg = T.fw("myst3", "grows")
    t = town.myst
    bury(t, 100)
    R = t.root
    z0 = R.location.z
    B.key(R, "location", fg - 1, (mx, my, z0))
    n = 6
    for k in range(1, n + 1):
        f = fg + k * 7
        z = z0 + S.H * 100 * k / n
        B.key(R, "location", f - 3, (mx, my, z - S.H * 100 / n * 0.15))
        B.key(R, "location", f, (mx, my, z))
    cam, tgt = cam_rig(20)
    B.cam_move(cam, tgt, [
        (f0, (mx + 26, my - 62, 2.5), (mx, my, 40), 20),
        (fg, (mx + 25, my - 60, 2.6), (mx, my, 55), 20),
        (f1, (mx + 22, my - 56, 3.0), (mx, my, 85), 18),
    ])
    B.handheld(cam, 0.05, 20)
    return f0, f1


def s13():
    """'Somebody is lying. A lot.' — Max suspicious close-up at night."""
    f0, f1 = shot_range("lying", "lying")
    town = S.build_town(night=True, gus_floors=2, center_props=False)
    mx_ = S.max_char((0, 3.0, 0.16), rot_z=r(-15))
    fa = T.fw("lying", "lot")
    mx_.face_track(f0, f1, [(f0, "suspicious"), (fa - 2, "smug")], talk_env=talk("N", f0, f1))
    mx_.pose(f0, arm_r=(-70, 0, 30), head=(-10, 0, 0))
    mx_.pose(fa, head=(-10, 0, -15))
    lp = B.point_light((1.5, 1.0, 3.0), energy=180, color=(1.0, 0.8, 0.55), radius=0.4)
    cam, tgt = cam_rig(40)
    B.cam_move(cam, tgt, [
        (f0, (0.5, -1.8, 2.0), (0, 3.0, 2.05), 40),
        (fa - 2, (0.35, -0.4, 2.05), (0, 3.0, 2.08), 42),
        (fa, (0.2, 0.6, 2.1), (0, 3.0, 2.1), 46),
        (f1, (0.2, 0.8, 2.1), (0, 3.0, 2.1), 46),
    ])
    B.handheld(cam, 0.015, 15)
    return f0, f1


def s14():
    """'Last night, it poked a hole in a cloud. Tonight, it's going to hit the moon!'"""
    f0, f1 = shot_range("cloud", "moon")
    S.build_sky(night=True)
    mx, my = S.MYST
    t = B.Tower("mystT", (mx, my, 0), floors=420, w=8, d=8, wall="#5B3F98", roof="#2B1C5C", trim="#3A2A78", shutter=None, win_glow=2.2,
                roof_kind="spire")
    top = 420 * S.H
    c = B.cloud("holecloud", (mx, my, top - 10), s=4.4, seed=5, color="#C9D2F5", emit=0.5)
    for i in range(10):
        B.cloud(f"nc{i}", (mx + random.uniform(-140, 140), my + random.uniform(60, 260), top - random.uniform(15, 70)), s=5, seed=90 + i,
                color="#C9D2F5", emit=0.5)
    moon = P.moon((mx, my + 30, top + 75), radius=58)
    ft = T.fs("moon")
    fm = T.fw("moon", "moon")
    cam, tgt = cam_rig(22)
    B.cam_move(cam, tgt, [
        (f0, (mx + 26, my - 34, top - 4), (mx, my, top + 1), 22),
        (ft - 2, (mx + 22, my - 30, top - 2), (mx, my, top + 3), 22),
        (ft + 10, (mx + 16, my - 40, top - 8), (mx, my + 10, top + 40), 18),
        (fm, (mx + 12, my - 44, top - 10), (mx, my + 20, top + 52), 16),
        (f1, (mx + 11, my - 45, top - 11), (mx, my + 20, top + 54), 16),
    ])
    B.handheld(cam, 0.06, 14)
    return f0, f1


def square_crowd(f0, f1, n=10, seed=1, face_mayor=True):
    mx, my = S.MYST
    rng = random.Random(seed)
    crowd = []
    for i in range(n):
        x = mx + 6 + rng.uniform(-7, 7)
        y = my - 38 - rng.uniform(0, 6)
        c = S.townsfolk(f"cr{i}", (x, y, 0.2), rot_z=r(180 + rng.uniform(-15, 15)), seed=100 + i)
        c.idle(f0, f1, amp=1.5)
        crowd.append(c)
    # the rest of the town packs the square behind them
    spots = B.scatter_spots((mx + 6, my - 45.5), 30, 9, 70, seed=seed + 7, z=0.2)
    B.crowd("sqc", f0, f1, spots, face=(mx + 6, my - 29), mood="idle", seed=seed + 3)
    return crowd


def s15():
    """'So the mayor made an announcement.' + MAYOR line."""
    f0, f1 = shot_range("announce", "mayor_line")
    town = S.build_town(gus_floors=2)
    mx, my = S.MYST
    px, py = mx + 6, my - 30
    may = S.mayor_char((px, py + 0.9, 1.6), rot_z=0)
    crowd = square_crowd(f0, f1)
    fm = T.fs("mayor_line")
    may.face_track(f0, f1, [(f0, "proud"), (fm, "determined"), (T.fw("mayor_line", "liar") - 6, "shocked")], talk_env=talk("MAYOR", f0, f1))
    may.pose(f0, arm_r=(-20, 0, 10))
    may.pose(fm - 3, arm_r=(-140, 0, 20), arm_l=(-40, 0, -30))
    may.talk_gesture(fm + 4, f1, intensity=1.2)
    cam, tgt = cam_rig(24)
    B.cam_move(cam, tgt, [
        (f0, (px - 9, py - 20, 6), (px, py, 2.5), 22),
        (fm - 2, (px - 4, py - 12, 3.5), (px, py, 2.8), 24),
        (fm + 4, (px - 1.4, py - 5.2, 3.3), (px, py + 0.9, 3.4), 28),
        (f1, (px - 0.8, py - 4.0, 3.2), (px, py + 0.9, 3.5), 30),
    ])
    B.handheld(cam, 0.03, 18)
    return f0, f1


def lineup(f0, f1, names):
    """Line of townsfolk along x at y=LY. Returns dict name->char."""
    mx, my = S.MYST
    LY = my - 40
    chars = {}
    for i, nm in enumerate(names):
        x = mx - 10 + i * 1.6
        if nm == "Grandma":
            c = S.grandma_char((x, LY, 0.2))
        elif nm == "Max":
            c = S.max_char((x, LY, 0.2))
        elif nm == "Pancake":
            d = B.make_dog("Pancake", (x, LY - 0.2, 0.2))
            chars[nm] = d
            continue
        else:
            c = S.townsfolk(nm, (x, LY, 0.2), seed=200 + i)
        c.idle(f0, f1)
        chars[nm] = c
    # the line keeps going in both directions, with onlookers behind it
    ext = [(mx - 10 - (k + 1) * 1.6, LY, 0.2) for k in range(10)] + [(mx - 10 + (len(names) + k) * 1.6, LY, 0.2) for k in range(10)]
    B.crowd("lnx", f0, f1, ext, face=(mx, LY - 30), mood="idle", seed=11, exprs=("neutral", "worried", "suspicious", "neutral"))
    spots = B.scatter_spots((mx, LY + 7), 36, 6, 45, seed=12, z=0.2)
    B.crowd("lnb", f0, f1, spots, face=(mx, LY - 10), mood="idle", seed=13, exprs=("suspicious", "neutral", "worried", "smug"))
    return chars, LY


LINE_NAMES = ["p0", "p1", "C1", "p3", "C2", "p5", "C3", "p7", "Grandma", "Pancake", "Max", "p11"]


def s16():
    """'So the whole town lined up.' + Not my tower x3 — tracking along the line."""
    f0, f1 = shot_range("lined", "c3")
    town = S.build_town(gus_floors=2)
    chars, LY = lineup(f0, f1, LINE_NAMES)
    mx, my = S.MYST
    for spk in ("C1", "C2", "C3"):
        c = chars[spk]
        fs_, fe_ = T.fs(spk.lower()), T.fe(spk.lower())
        c.face_track(f0, f1, [(f0, "neutral"), (fs_, "determined" if spk != "C2" else "worried")], talk_env=talk(spk, f0, f1))
        c.pose(fs_ - 2, arm_r=(-30, 0, 30) if spk == "C2" else (0, 0, 0))
    for nm in LINE_NAMES:
        if nm in ("C1", "C2", "C3", "Pancake"):
            continue
        chars[nm].face_track(f0, f1, [(f0, "neutral")])
    xs = {nm: mx - 10 + i * 1.6 for i, nm in enumerate(LINE_NAMES)}
    cam, tgt = cam_rig(26)
    keys = [(f0, (mx - 14, LY - 9, 5.5), (mx - 3, LY, 1.6), 20)]
    for spk in ("C1", "C2", "C3"):
        x = xs[spk]
        fs_ = T.fs(spk.lower())
        keys.append((fs_ - 3, (x, LY - 3.4, 2.1), (x, LY, 2.05), 30))
        keys.append((min(T.fe(spk.lower()) + 2, f1), (x + 0.2, LY - 3.2, 2.1), (x + 0.1, LY, 2.05), 30))
    B.cam_move(cam, tgt, keys)
    B.handheld(cam, 0.02, 18)
    return f0, f1


def s17():
    """'Nothing. Grandma?' / 'Not my tower, sweetie.' / 'Nothing. Pancake?' / 'Woof.' / 'Nothing. Me? Nothing.'"""
    f0, f1 = shot_range("nothing", "nothing3")
    town = S.build_town(gus_floors=2)
    chars, LY = lineup(f0, f1, LINE_NAMES)
    mx, my = S.MYST
    xs = {nm: mx - 10 + i * 1.6 for i, nm in enumerate(LINE_NAMES)}
    g = chars["Grandma"]
    g.face_track(f0, f1, [(f0, "happy")], talk_env=talk("GMA", f0, f1))
    d = chars["Pancake"]
    fw_ = T.fs("woof")
    B.key(d["head"], '["expr"]', f0, float(B.EXPRS.index("neutral") * 3), interp="CONSTANT")
    B.key(d["head"], '["expr"]', fw_, float(B.EXPRS.index("neutral") * 3 + 1), interp="CONSTANT")
    B.key(d["head"], '["expr"]', T.fe("woof") + 2, float(B.EXPRS.index("proud") * 3), interp="CONSTANT")
    B.wag(d["tail"], T.fe("woof"), f1)
    m = chars["Max"]
    fme = T.fw("nothing3", "me")
    m.face_track(f0, f1, [(f0, "neutral"), (fme, "proud")])
    m.pose(fme + 6, arm_l=(-30, 0, -50), arm_r=(-30, 0, 50))
    for nm in LINE_NAMES:
        if nm in ("Grandma", "Pancake", "Max"):
            continue
        chars[nm].face_track(f0, f1, [(f0, "neutral")])
    cam, tgt = cam_rig(30)
    fg = T.fs("gma")
    fp = T.fs("nothing2")
    B.cam_move(cam, tgt, [
        (f0, (xs["Grandma"] - 1.5, LY - 3.4, 2.1), (xs["Grandma"] - 0.5, LY, 2.0), 30),
        (fg, (xs["Grandma"], LY - 3.0, 2.0), (xs["Grandma"], LY, 2.0), 32),
        (fp + 2, (xs["Grandma"] + 0.2, LY - 3.0, 2.0), (xs["Grandma"] + 0.2, LY, 1.9), 32),
        (fp + 10, (xs["Pancake"], LY - 2.4, 0.7), (xs["Pancake"], LY - 0.4, 0.65), 34),
        (fme - 6, (xs["Pancake"] + 0.1, LY - 2.4, 0.7), (xs["Pancake"] + 0.1, LY - 0.4, 0.65), 34),
        (fme + 2, (xs["Max"], LY - 3.2, 2.0), (xs["Max"], LY, 1.95), 30),
        (f1, (xs["Max"], LY - 3.0, 2.0), (xs["Max"], LY, 1.95), 32),
    ])
    B.handheld(cam, 0.02, 18)
    return f0, f1


def s18():
    """'Then the mayor said,' MAYOR: 'I'm doing this for you, the people!'"""
    f0, f1 = shot_range("then", "mayor_lie")
    town = S.build_town(gus_floors=2)
    mx, my = S.MYST
    px, py = mx + 6, my - 30
    may = S.mayor_char((px, py + 0.9, 1.6), rot_z=0)
    fm = T.fs("mayor_lie")
    may.face_track(f0, f1, [(f0, "neutral"), (fm, "proud")], talk_env=talk("MAYOR", f0, f1))
    may.pose(f0, arm_l=(0, 0, -10), arm_r=(0, 0, 10))
    may.pose(fm + 4, arm_l=(-20, 0, -75), arm_r=(-20, 0, 75), head=(-10, 0, 0))
    may.pose(f1, arm_l=(-25, 0, -85), arm_r=(-25, 0, 85), head=(-12, 0, 0))
    cam, tgt = cam_rig(30)
    B.cam_move(cam, tgt, [
        (f0, (px + 2, py - 7, 2.2), (px, py + 0.9, 3.2), 28),
        (f1, (px + 0.6, py - 4.6, 2.6), (px, py + 0.9, 3.4), 32),
    ])
    B.handheld(cam, 0.02, 18)
    return f0, f1


def s19():
    """'His tower grew a floor.' — mayor tower roof BOINGs up."""
    f0, f1 = shot_range("grew", "grew")
    S.build_sky()
    B.ground_plane()
    t = B.Tower("mayorT", (0, 0, 0), floors=60, w=7, d=7, wall="#F7F0E1", roof="gold", trim="gold", shutter=None, roof_kind="flat")
    top = 60 * S.H
    pole = B.cyl("pole", 0.08, 4.0, (2.5, 0, 0.35), "white", parent=t.roof_p, bevel=0)
    flag = B.rbox("flag", (2.2, 0.05, 1.2), (3.6, 0, 3.6), "gold", bevel=0.03, parent=t.roof_p)
    B.text_obj("flagt", "MAYOR", size=0.42, loc=(0, -0.05, 0), rot=(r(90), 0, 0), color="#7A3FC0", parent=flag)
    fl = T.fw("grew", "floor") - 6
    t.grow(fl, 1, dur=10)
    for i in range(8):
        B.cloud(f"mc{i}", (random.uniform(-80, 80), random.uniform(10, 120), top - random.uniform(-10, 40)), s=3, seed=120 + i)
    cam, tgt = cam_rig(24)
    B.cam_move(cam, tgt, [
        (f0, (14, -22, top - 6), (0, 0, top - 1), 24),
        (f1, (12, -20, top - 4), (0, 0, top + 1), 24),
    ])
    B.handheld(cam, 0.05, 10)
    return f0, f1


def s20():
    """'Everybody was telling the truth. So whose tower was it?' — Max looks up at the tower."""
    f0, f1 = shot_range("truth", "truth")
    town = S.build_town(gus_floors=2)
    mx, my = S.MYST
    m = S.max_char((mx + 1, my - 12, 0.2), rot_z=r(170))
    fw_ = T.fw("truth", "whose")
    m.pose(f0, head=(-30, 0, 0))
    m.pose(fw_, head=(-30, 0, 0))
    m.pose(fw_ + 10, head=(0, 0, 150))
    m.face_track(f0, f1, [(f0, "suspicious"), (fw_ + 8, "suspicious")])
    cam, tgt = cam_rig(20)
    B.cam_move(cam, tgt, [
        (f0, (mx + 2.2, my - 15.5, 0.8), (mx, my, 40), 18),
        (fw_ - 2, (mx + 2.0, my - 15.2, 0.9), (mx, my, 70), 18),
        (fw_ + 8, (mx + 2.4, my - 15.8, 2.0), (mx + 1, my - 12, 1.95), 28),
        (f1, (mx + 2.2, my - 15.2, 2.0), (mx + 1, my - 12, 1.95), 30),
    ])
    B.handheld(cam, 0.02, 18)
    return f0, f1


def s21():
    """'There was only one way to find out. I grabbed Pancake, and we started climbing.'"""
    f0, f1 = shot_range("climb", "climb")
    town = S.build_town(gus_floors=2, dusk=True)
    mx, my = S.MYST
    door_y = my - 4.0
    m = S.max_char((mx + 2.5, door_y - 7, 0.0), rot_z=r(0))
    d = B.make_dog("Pancake", (mx + 1.2, door_y - 7, 0.0), rot_z=r(-30))
    fg = T.fw("climb", "grabbed")
    fs_ = T.fw("climb", "started")
    m.face_track(f0, f1, [(f0, "determined")])
    m.pose(f0, arm_l=(0, 0, 0))
    # pick up dog: dog parented to Max's arms (jump into arms)
    B.key(d["root"], "location", fg - 1, (mx + 1.2, door_y - 7, 0.0))
    B.key(d["root"], "location", fg + 6, (mx + 2.5, door_y - 7.55, 0.95))
    m.pose(fg - 2, arm_l=(0, 0, 0), arm_r=(0, 0, 0))
    m.pose(fg + 4, arm_l=(-60, 0, 25), arm_r=(-60, 0, -25))
    m.pose(fs_, arm_l=(-60, 0, 25), arm_r=(-60, 0, -25), head=(0, 0, 0))
    # turn & walk to the door
    B.key(m.root, "rotation_euler", fs_, (0, 0, 0))
    B.key(m.root, "rotation_euler", fs_ + 6, (0, 0, math.pi))
    B.key(d["root"], "rotation_euler", fs_, (0, 0, r(-30)))
    B.key(d["root"], "rotation_euler", fs_ + 6, (0, 0, r(180)))
    for f in range(fs_ + 6, f1 + 1, 3):
        k = (f - fs_ - 6) / max(1, f1 - fs_ - 6)
        y = door_y - 7 + 6.6 * k
        B.key(m.root, "location", f, (mx + 2.5 - 2.5 * k, y, 0.0))
        B.key(d["root"], "location", f, (mx + 2.5 - 2.5 * k, y + 0.5, 0.95 + 0.05 * math.sin(f)))
        ph = (f - fs_) * 0.6
        B.key(m.leg_l, "rotation_euler", f, (r(30 * math.sin(ph)), 0, 0))
        B.key(m.leg_r, "rotation_euler", f, (r(-30 * math.sin(ph)), 0, 0))
    B.wag(d["tail"], f0, f1)
    B.key(d["head"], '["expr"]', f0, float(B.EXPRS.index("worried") * 3), interp="CONSTANT")
    cam, tgt = cam_rig(26)
    B.cam_move(cam, tgt, [
        (f0, (mx + 3.5, door_y - 11.5, 1.8), (mx + 2.0, door_y - 7, 1.4), 28),
        (fs_, (mx + 3.0, door_y - 11, 1.9), (mx + 2.0, door_y - 7, 1.5), 28),
        (f1, (mx + 0.8, door_y - 6.5, 2.1), (mx, door_y, 1.8), 24),
    ])
    B.handheld(cam, 0.02, 18)
    return f0, f1


def interior_stack(f0, f1):
    """Three lie rooms stacked at z=0, 40, 80 (floors 10, 500, 4000)."""
    B.sky_world(top="#0B1235", horizon="#26306B", bottom="#1A2050", strength=1.0, light=0.3)
    rooms = {}
    for z, num in ((0, 10), (40, 500), (80, 4000)):
        rooms[num] = P.room(f"room{num}", z, num)
    # floor 10: terms & conditions
    P.sign_board("t10", "I READ THE TERMS\nAND CONDITIONS", (0, 4.7, 2.7), parent=rooms[10], w=7.5, h=2.0, size=0.5)
    P.scroll_paper(rooms[10], (0, 0, 0))
    # floor 500: clock
    P.sign_board("t500", "I'M 5 MINUTES AWAY", (-0.6, 4.7, 2.4), parent=rooms[500], w=6.0, h=1.2, size=0.55)
    clk, hp, hm = P.wall_clock(rooms[500], (3.8, 4.68, 2.7))
    B.key(hp, "rotation_euler", f0, (0, 0, 0), interp="LINEAR")
    B.key(hp, "rotation_euler", f1, (0, 0, r(-360 * 6)), interp="LINEAR")
    B.key(hm, "rotation_euler", f0, (0, 0, 0), interp="LINEAR")
    B.key(hm, "rotation_euler", f1, (0, 0, r(-360 * 0.5)), interp="LINEAR")
    # floor 4000: treadmill, calendar
    P.sign_board("t4000", "I'LL START ON MONDAY", (-0.6, 4.7, 2.5), parent=rooms[4000], w=6.0, h=1.2, size=0.5)
    P.treadmill(rooms[4000], (-3.5, 1.5, 0))
    cal = B.rbox("cal", (1.2, 0.08, 1.4), (4.0, 4.68, 2.4), "white", bevel=0.03, parent=rooms[4000])
    B.rbox("calt", (1.2, 0.1, 0.35), (0, 0, 0.55), "red", bevel=0.02, parent=cal)
    B.text_obj("calx", "MON", size=0.32, loc=(0, -0.06, -0.1), rot=(r(90), 0, 0), color="black", parent=cal)
    return rooms


def climber(name, room_root, f0, f1, start=(3.6, -1.5), z=0.0, expr="determined"):
    m = S.max_char((start[0], start[1], z), rot_z=r(-160))
    d = B.make_dog(name + "dog", (0, 0, 0), scale=0.85)
    d["root"].parent = m.torso
    d["root"].location = (0, -0.45, 0.15)
    m.pose(f0, arm_l=(-60, 0, 25), arm_r=(-60, 0, -25))
    m.face_track(f0, f1, [(f0, expr)])
    return m, d


def s22():
    """'Every floor had a lie inside. Floor ten... Floor five hundred... Floor four thousand...'"""
    f0, f1 = shot_range("floors", "f4000")
    rooms = interior_stack(f0, f1)
    f10, f500, f4k = T.fs("f10"), T.fs("f500"), T.fs("f4000")
    segs = ((0, 10, f0, f500), (40, 500, f500, f4k), (80, 4000, f4k, f1))
    for (z, num, a, b) in segs:
        m, d = climber(f"cl{num}", rooms[num], a, b, start=(1.9, -3.0), z=z,
                       expr="surprised" if num != 4000 else "worried")
        # walk in from the right, stop under the sign, look up at it
        stop = a + min(30, (b - a) // 2)
        B.key(m.root, "rotation_euler", a, (0, 0, r(-28)))
        for f in range(a, stop + 1, 3):
            k = (f - a) / max(1, stop - a)
            k = 1 - (1 - k) ** 2
            B.key(m.root, "location", f, (1.9 - 2.2 * k, -3.0, z + 0.16 + 0.06 * abs(math.sin((f - a) * 0.45))))
            ph = (f - a) * 0.45
            B.key(m.leg_l, "rotation_euler", f, (r(30 * math.sin(ph)), 0, 0))
            B.key(m.leg_r, "rotation_euler", f, (r(-30 * math.sin(ph)), 0, 0))
        B.key(m.leg_l, "rotation_euler", stop + 3, (0, 0, 0))
        B.key(m.leg_r, "rotation_euler", stop + 3, (0, 0, 0))
        B.key(m.root, "rotation_euler", stop, (0, 0, r(-28)))
        B.key(m.root, "rotation_euler", stop + 8, (0, 0, r(-8)))
        m.pose(a, head=(0, 0, 0))
        m.pose(stop + 2, head=(0, 0, 0))
        m.pose(stop + 10, head=(-10, 0, 0))
        B.wag(d["tail"], a, b)
        if num == 500:  # Max checks his wrist like the clock
            m.pose(stop + 18, arm_l=(-60, 0, 25), arm_r=(-60, 0, -25))
    for num, lamp in ((n, o) for n in rooms for o in rooms[n].children if o.type == "LIGHT"):
        lamp.location = (0, -3.5, 4.2)
        lamp.data.energy = 450
        lamp.data.color = (1.0, 0.93, 0.85)
    cam, tgt = cam_rig(28)
    keys = []
    for (z, num, a, b) in segs:
        st = a if num == 10 else a
        keys.append((st, (0.3, -8.0, z + 3.4), (0.2, 2.0, z + 1.6 if num != 10 else z + 2.0), 28))
        keys.append((st + 6, (0.3, -7.8, z + 3.4), (0.2, 2.0, z + 2.3), 28))
        keys.append((b - 5, (0.25, -7.1, z + 3.3), (0.2, 2.0, z + 2.4), 29))
        if num != 4000:
            keys.append((b - 1, (0.25, -7.0, z + 3.4), (0.2, 2.0, z + 9.0), 29))
    keys.append((f1, (0.2, -6.9, 83.3), (0.2, 2.0, 82.4), 29))
    B.cam_move(cam, tgt, keys)
    B.handheld(cam, 0.02, 18)
    return f0, f1


def s23():
    """'None of these lies came from our town.' — Max puzzled, scratching his head; Pancake sits beside him."""
    f0, f1 = shot_range("notours", "notours")
    rooms = interior_stack(f0, f1)
    for lamp in (o for o in rooms[4000].children if o.type == "LIGHT"):
        lamp.location = (0, -3.5, 4.2)
        lamp.data.energy = 400
        lamp.data.color = (1.0, 0.93, 0.85)
    m = S.max_char((0.4, -2.2, 80.16), rot_z=r(-15))
    m.face_track(f0, f1, [(f0, "suspicious")])
    m.pose(f0, arm_r=(-150, 0, 25), head=(0, 0, 12))
    for i, f in enumerate(range(f0 + 4, f1, 5)):
        m.pose(f, arm_r=(-150 + (12 if i % 2 else -12), 0, 25), head=(0, 6 if i % 4 < 2 else -6, 12))
    d = B.make_dog("np_dog", (1.45, -2.6, 80.0), rot_z=r(-35), scale=0.85)
    B.key(d["neck"], "rotation_euler", f0, (r(-15), 0, r(10)))
    B.key(d["neck"], "rotation_euler", f1, (r(-15), r(14), r(10)))
    B.key(d["head"], '["expr"]', f0, float(B.EXPRS.index("suspicious") * 3), interp="CONSTANT")
    B.wag(d["tail"], f0, f1, speed=6, amp=20)
    B.point_light((0.5, -5.0, 82.5), energy=70, color=(0.85, 0.9, 1.0), radius=1.0, kind="AREA").rotation_euler = (r(80), 0, 0)
    cam, tgt = cam_rig(36)
    B.cam_move(cam, tgt, [
        (f0, (0.0, -7.2, 82.4), (0.7, -2.2, 81.4), 30),
        (f1, (0.1, -6.4, 82.3), (0.7, -2.2, 81.5), 32),
    ])
    B.handheld(cam, 0.015, 18)
    return f0, f1


def s24():
    """'Nine days later, we reached the top. The moon was so close, Pancake licked it.'"""
    f0, f1 = shot_range("top", "top")
    B.sky_world(top="#05081E", horizon="#1B2260", bottom="#121845", strength=1.0, stars=True, light=0.35)
    B.sun(rot=(60, 0, 30), strength=1.4, color=(0.8, 0.85, 1.0))
    top = 0.0
    B.rbox("towertop", (8, 8, 6), (0, 0, -6), "#5B3F98", bevel=0.1, origin="bottom")
    B.rbox("bal", (8.6, 8.6, 0.3), (0, 0, 0), "#3A2A78", bevel=0.06, origin="bottom")
    B.fence("rl", (-4, -4.2, 0.3), (4, -4.2, 0.3), color="#C9B3F2", h=0.8)
    for i in range(8):
        B.cloud(f"tc{i}", (random.uniform(-80, 80), random.uniform(-20, 120), -random.uniform(25, 60)), s=4, seed=140 + i)
    moonR = 9.0
    mc = (-1.55, 1.39, 11.45)
    P.moon(mc, radius=moonR, scale=9, emit=0.3)
    m = S.max_char((0.8, -2.4, 0.3), rot_z=r(-20))
    d = B.make_dog("Pancake", (0, 0, 0))
    d["root"].parent = m.torso
    d["root"].location = (0, -0.45, 0.2)
    fl = T.fw("top", "licked")
    fs_ = T.fw("top", "moon")
    m.pose(f0, arm_l=(-60, 0, 25), arm_r=(-60, 0, -25), head=(-30, 0, 0))
    m.face_track(f0, f1, [(f0, "shocked"), (fl, "happy")])
    # Max lifts the dog toward the moon
    m.pose(fs_, arm_l=(-60, 0, 25), arm_r=(-60, 0, -25))
    m.pose(fl - 6, arm_l=(-170, 0, 15), arm_r=(-170, 0, -15), head=(-40, 0, 0))
    B.key(d["root"], "location", fs_, (0, -0.45, 0.2))
    B.key(d["root"], "location", fl - 6, (0, -0.3, 1.45))
    B.key(d["root"], "rotation_euler", fl - 6, (r(-35), 0, 0))
    B.key(d["root"], "rotation_euler", fs_, (0, 0, 0))
    tongue = B.rbox("tongue", (0.14, 0.05, 0.3), (0, -0.42, -0.05), "#EC606A", bevel=0.03, parent=d["neck"], origin="top")
    B.key(tongue, "scale", fl - 2, (1, 1, 0.01))
    for k, f in enumerate(range(fl, f1, 4)):
        B.key(tongue, "scale", f, (1, 1, 1.0 if k % 2 == 0 else 0.4))
    B.key(d["head"], '["expr"]', f0, float(B.EXPRS.index("surprised") * 3), interp="CONSTANT")
    B.key(d["head"], '["expr"]', fl - 2, float(B.EXPRS.index("happy") * 3 + 1), interp="CONSTANT")
    B.point_light((2.5, -5.0, 2.0), energy=260, color=(0.9, 0.92, 1.0), radius=1.5, kind="AREA").rotation_euler = (r(75), 0, r(25))
    cam, tgt = cam_rig(22)
    B.cam_move(cam, tgt, [
        (f0, (4.5, -9.5, -1.2), (0.2, -1.5, 4.2), 20),
        (fs_, (5.2, -8.2, 0.9), (0.3, -1.6, 3.6), 21),
        (fl - 4, (-1.2, -7.4, 3.0), (0.5, -2.3, 2.9), 24),
        (f1, (-1.0, -7.0, 3.1), (0.5, -2.3, 3.0), 26),
    ])
    B.handheld(cam, 0.02, 18)
    return f0, f1


def s25():
    """'And in the very last room, there was a bed, a phone, and a sticky note.' + 'It said: just one more video...'"""
    f0, f1 = shot_range("room", "note")
    B.sky_world(top="#0B1235", horizon="#26306B", bottom="#1A2050", strength=1.0, light=0.25)
    room, bed = P.bedroom()
    feed = P.feed_texture(os.path.join(HERE, "feed.png"))
    ph = P.phone((1.5, 3.3, 1.32), rot=(r(-80), 0, r(10)), feed=feed, scroll=(f0, f1))
    ph.scale = (0.8,) * 3
    note = B.rbox("note", (0.62, 0.04, 0.62), (1.95, 3.35, 1.42), "#FFE45C", bevel=0.01, rot=(r(-75), 0, r(-12)), material=B.mat("#FFE45C", emit=0.25))
    txt = B.text_obj("notetxt", "Just one more\nvideo, then\nI'll sleep :)", size=0.1, loc=(0, -0.03, 0), rot=(r(90), 0, 0), color="#2A2A8A",
                     font="PatrickHand-Regular.ttf", extrude=0.002, parent=note)
    txt.data.space_line = 0.9
    moonl = B.point_light((-2.5, 3.5, 3.0), energy=300, color=(0.55, 0.65, 1.0), radius=1.0, kind="AREA")
    glow = B.point_light((1.5, 2.8, 1.8), energy=40, color=(0.6, 0.8, 1.0), radius=0.2)
    fb = T.fw("room", "bed")
    fp = T.fw("room", "phone")
    fn = T.fw("room", "sticky")
    fsaid = T.fs("note")
    cam, tgt = cam_rig(24)
    B.cam_move(cam, tgt, [
        (f0, (-3.5, -4.0, 3.2), (0.5, 2.5, 1.0), 22),
        (fb, (-2.0, -2.5, 2.8), (1.5, 2.6, 1.0), 24),
        (fp, (0.2, 0.3, 2.6), (1.5, 3.3, 1.3), 30),
        (fn, (1.2, 1.4, 2.4), (1.95, 3.35, 1.4), 34),
        (fsaid, (1.6, 2.2, 2.15), (1.95, 3.35, 1.42), 33),
        (f1, (1.75, 2.55, 2.0), (1.95, 3.35, 1.42), 34),
    ])
    B.handheld(cam, 0.01, 20)
    return f0, f1


def max_in_bedroom(f0, f1, expr_track, phone_in_hand=True, rot=-25):
    B.sky_world(top="#0B1235", horizon="#26306B", bottom="#1A2050", strength=1.0, light=0.25)
    room, bed = P.bedroom()
    m = S.max_char((-0.6, 0.4, 0.0), rot_z=r(rot))
    m.face_track(f0, f1, expr_track, talk_env=talk("N", f0, f1))
    B.point_light((-2.5, 3.5, 3.0), energy=260, color=(0.55, 0.65, 1.0), radius=1.0, kind="AREA")
    B.point_light((-0.6, -2.0, 2.6), energy=60, color=(0.6, 0.75, 1.0), radius=0.5)
    ph = None
    if phone_in_hand:
        feed = P.feed_texture(os.path.join(HERE, "feed.png"))
        ph = P.phone((0, 0, 0), feed=feed, scroll=(f0, f1))
        ph.parent = m.arm_r
        ph.location = (0, -0.25, -0.85)
        ph.rotation_euler = (r(90), 0, r(180))
        ph.scale = (0.7,) * 3
        m.pose(f0, arm_r=(-70, 0, -20))
    return m, ph


def s26():
    """'That's when I understood. Every night, someone says just one more video... That's a hundred lies. Every. Single. Night.'"""
    f0, f1 = shot_range("understood", "hundred")
    m, ph = max_in_bedroom(f0, f1, [(f0, "shocked"), (T.fs("every"), "worried"), (T.fs("hundred"), "shocked")])
    face = (-0.6, 0.4, 2.05)
    fe1 = T.fw("hundred", "every")
    fsi = T.fw("hundred", "single")
    fni = T.fw("hundred", "night")
    cam, tgt = cam_rig(30)
    cp = (1.0, -3.0, 2.2)
    B.cam_move(cam, tgt, [
        (f0, (0.6, -3.2, 2.3), face, 30),
        (T.fs("every"), (1.2, -2.9, 2.15), face, 30),
        (fe1 - 1, (1.1, -2.9, 2.15), face, 31),
        (fe1, cp, face, 35),
        (fsi, cp, face, 39),
        (fni, cp, face, 44),
        (f1, cp, face, 45),
    ], interp="CONSTANT")
    B.handheld(cam, 0.012, 15)
    return f0, f1


def s27():
    """'Someone who isn't from our town. Someone who's watching... right now.' — Max turns to camera."""
    f0, f1 = shot_range("someone", "watching")
    m, ph = max_in_bedroom(f0, f1, [(f0, "worried"), (T.fs("watching"), "suspicious")], rot=-80)
    fw_ = T.fs("watching")
    fr = T.fw("watching", "right")
    B.key(m.root, "rotation_euler", f0, (0, 0, r(-80)))
    m.pose(f0, head=(0, 0, 0))
    m.pose(fw_ - 4, head=(0, 0, 0))
    m.pose(fw_ + 14, head=(0, 0, 70))
    B.key(m.root, "rotation_euler", fr - 4, (0, 0, r(-80)))
    B.key(m.root, "rotation_euler", fr + 10, (0, 0, r(-10)))
    m.pose(fr + 10, head=(0, 0, 10))
    face = (-0.6, 0.4, 2.05)
    cam, tgt = cam_rig(34)
    B.cam_move(cam, tgt, [
        (f0, (0.2, -3.4, 2.1), face, 30),
        (fr, (-0.5, -2.9, 2.08), face, 36),
        (f1, (-0.95, -2.0, 2.06), face, 40),
    ])
    B.handheld(cam, 0.01, 12)
    return f0, f1


def s28():
    """'Don't believe me? Go back to the very first shot. Look behind the houses. It grew the second you pressed play.'"""
    f0, f1 = shot_range("believe", "grewplay")
    m, ph = max_in_bedroom(f0, f1, [(f0, "smug"), (T.fw("believe", "go"), "determined")], rot=-10, phone_in_hand=False)
    fg = T.fw("believe", "go")
    m.pose(f0, arm_r=(0, 0, 0))
    m.pose(fg - 2, arm_r=(-90, 0, 0))
    m.pose(fg + 20, arm_r=(-90, 0, 0))
    m.pose(fg + 30, arm_r=(-150, 0, 40))  # points back over shoulder
    face = (-0.6, 0.4, 2.0)
    cam, tgt = cam_rig(32)
    B.cam_move(cam, tgt, [
        (f0, (-0.3, -2.4, 2.0), face, 30),
        (f1, (-0.2, -2.0, 2.0), face, 32),
    ])
    B.handheld(cam, 0.012, 15)
    return f0, f1


def s29():
    """'So go ahead. Watch it again. Just one more time...' — smirk, then the tower jolts (outside)."""
    f0, f1 = shot_range("again", "again")
    town = S.build_town(gus_floors=2, mystery_floors=320)
    bury(town.myst, 6)
    fj = T.fw("again", "time") + 6
    mystery_jolt(town.myst, fj, floors_up=1, dur=12)
    m = S.max_char((0, 6.3, 0.16), rot_z=0)
    m.face_track(f0, f1, [(f0, "smug"), (T.fw("again", "just"), "smug")], talk_env=talk("N", f0, f1))
    m.pose(f0, arm_l=(0, 0, -15), arm_r=(0, 0, 15))
    fw_ = T.fw("again", "watch")
    m.pose(fw_ - 2, arm_r=(-100, 0, -30))
    m.pose(fw_ + 14, arm_r=(-20, 0, 15))
    cam, tgt = cam_rig(30)
    B.cam_move(cam, tgt, [
        (f0, (0.3, 2.4, 1.95), (0, 6.3, 2.0), 32),
        (fj - 14, (0.2, 3.2, 1.95), (0, 6.3, 2.0), 36),
        (fj - 4, (-1.0, -1.5, 1.6), (0, 30, 14), 20),
        (f1, (-1.2, -2.5, 1.6), (0, 30, 18), 20),
    ])
    B.handheld(cam, 0.02, 12)
    return f0, f1



SHOTS = {k: v for k, v in globals().items() if k.startswith("s") and k[1:].isdigit()}


def main():
    argv = sys.argv[sys.argv.index("--") + 1:]
    shot, mode, out = argv[0], argv[1], argv[2]
    B.reset_scene()
    random.seed(B.shash(shot))
    if mode in ("final", "ftest"):
        B.setup_render((540, 960), samples=12)
    else:
        B.setup_render((270, 480), samples=4)
    B.setup_compositor()
    f0, f1 = SHOTS[shot]()
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = f0, f1
    sc.render.use_persistent_data = os.environ.get("EE_PERSIST", "1") == "1"
    B.optimize_shadows()
    B.auto_idle(f0, f1)
    B.cull_extras(f0, f1)
    B.merge_bg()
    os.makedirs(out, exist_ok=True)
    print(f"SHOT {shot} frames {f0}-{f1} ({(f1 - f0 + 1) / 30:.2f}s)")
    if mode in ("preview", "ftest"):
        frames = [f0, (f0 + f1) // 2, f1] if len(argv) < 4 else [int(x) for x in argv[3].split(",")]
        for f in frames:
            sc.frame_set(f)
            sc.render.filepath = os.path.join(out, f"{shot}_{f:05d}.png")
            bpy.ops.render.render(write_still=True)
    elif mode == "final":
        if len(argv) > 3 and "/" in argv[3]:
            k, n = (int(x) for x in argv[3].split("/"))
            L = f1 - f0 + 1
            sc.frame_start, sc.frame_end = f0 + L * k // n, f0 + L * (k + 1) // n - 1
        elif len(argv) > 3:
            a_, b_ = argv[3].split("-")
            sc.frame_start, sc.frame_end = max(f0, int(a_)), min(f1, int(b_))
        sc.render.use_overwrite = False
        sc.render.use_placeholder = True
        sc.render.filepath = os.path.join(out, shot, "")
        bpy.ops.render.render(animation=True)
    elif mode == "probe":
        for f in [int(x) for x in argv[4].split(",")]:
            sc.frame_set(f)
            for nm in argv[3].split(","):
                o = bpy.data.objects[nm]
                print("PROBE", f, nm, tuple(round(v, 3) for v in o.matrix_world.translation))
    elif mode == "blend":
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(out, shot + ".blend"))


if __name__ == "__main__":
    main()
