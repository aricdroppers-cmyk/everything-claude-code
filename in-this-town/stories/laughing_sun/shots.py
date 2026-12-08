"""Shot scripts for 'The Laughing Sun'. One shot per narration line (ids match script.py).

blender -b -P shots.py -- <shot> <preview|final|probe|blend> <out_dir> [frames | k/n]
All animation is keyed in GLOBAL frames (frame 1 = t 0.0s of the final video).
"""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, "..", "..", "src"))
import blib as B  # noqa: E402
import kit  # noqa: E402
import sets as S  # noqa: E402

bpy = B.bpy
K = kit.Story(HERE)
T = K.T
r = math.radians
talk = K.talk
rng_ = random.Random(5)

SUN_SKY = (0.0, 280.0, 135.0)
SUN_SKY_R = 34.0


def expo(f, v, interp="BEZIER"):
    sc = bpy.context.scene
    sc.view_settings.exposure = v
    sc.keyframe_insert("view_settings.exposure", frame=f)


def sky_sun(state="day", glow=1.15):
    s = S.SunChar("Sun", SUN_SKY, radius=SUN_SKY_R)
    return s


def cam(lens=24):
    return kit.cam_rig(lens)


def crowd(n, cx, cy, spread=4.0, depth=2.5, rot=180, seed=1, f0=None, f1=None):
    rng = random.Random(seed)
    out = []
    for i in range(n):
        x = cx + rng.uniform(-spread, spread)
        y = cy - rng.uniform(0, depth)
        c = S.townsfolk(f"cr{seed}_{i}", (x, y, 0.2), rot_z=r(rot + rng.uniform(-15, 15)), seed=200 + seed * 13 + i)
        if f0 is not None:
            c.idle(f0, f1, amp=1.5)
        out.append(c)
    if f0 is not None and n >= 6:  # the rest of the town fills in behind the named folks
        sgn = -1 if rot == 180 else 1
        spots = B.scatter_spots((cx, cy + sgn * (depth + 4.5) + (-depth if sgn > 0 else 0)), spread * 2.8, 7, n * 4, seed=seed + 50, z=0.2)
        B.crowd(f"bk{seed}_", f0, f1, spots, face=(cx, cy - sgn * 30), mood="idle", seed=seed + 51)
    return out


def laugh_burst(c, f, dur=30, jump=True):
    """Character bursts out laughing at frame f."""
    for i, ff in enumerate(range(f, f + dur, 3)):
        c.expr(ff, "laugh", i % 2)
    c.pose(f, arm_l=(-20, 0, -25), arm_r=(-20, 0, 25), torso=(8, 0, 0))
    c.pose(f + 6, arm_l=(-40, 0, -15), arm_r=(-40, 0, 15), torso=(-6, 0, 0))
    c.pose(f + 12, arm_l=(-20, 0, -25), arm_r=(-20, 0, 25), torso=(8, 0, 0))
    c.pose(f + 18, arm_l=(-40, 0, -15), arm_r=(-40, 0, 15), torso=(-6, 0, 0))
    if jump:
        c.jump(f, 0.3, 10)


# ================================================================== SHOTS
def s01():
    """'In this town, the sun only shines when somebody laughs.' Open on the sun (it YAWNS: the clue), tilt to the street, a laugh -> light pops."""
    f0, f1 = K.shot_range("hook", "hook")
    town = S.build_town("day")
    sun = sky_sun()
    sun.expr(f0, "bored")
    sun.yawn(f0 + 6, dur=30)
    sun.expr(f0 + 36, "bored")
    fsh = T.fw("hook", "shines")
    fl = T.fw("hook", "laughs")
    sun.expr(fl + 2, "happy")
    sun.spin_rays(f0, f1, 0.08)
    B.key(sun.root, "scale", fl, (1, 1, 1))
    B.key(sun.root, "scale", fl + 5, (1.12, 1.12, 1.12))
    B.key(sun.root, "scale", fl + 12, (1.04, 1.04, 1.04))
    # two neighbours: one tells a joke, the other laughs
    a = S.townsfolk("joker", (-1.1, 5.6, 0.16), rot_z=r(70), seed=3)
    b = S.townsfolk("laugher", (0.9, 5.4, 0.16), rot_z=r(-70), seed=8)
    a.face_track(f0, f1, [(f0, "smug")])
    a.talk_gesture(f0 + 20, fl, intensity=0.8)
    b.face_track(f0, fl, [(f0, "neutral")])
    laugh_burst(b, fl, dur=f1 - fl + 3)
    a.pose(fl + 4, arm_l=(-10, 0, -10), arm_r=(-10, 0, 10))
    expo(f0, -0.35)
    expo(fl - 1, -0.35)
    expo(fl + 6, 0.25)
    expo(f1, 0.15)
    ld = town.sun_light.data
    B.key(ld, "energy", fl - 1, 1.8)
    B.key(ld, "energy", fl + 6, 3.4)
    c, t = cam(34)
    sx, sy, sz = SUN_SKY
    B.cam_move(c, t, [
        (f0, (0.2, -6.0, 1.7), (sx, sy, sz), 34),
        (f0 + 40, (0.2, -5.6, 1.7), (sx, sy, sz - 4), 34),
        (fsh - 2, (0.4, -4.8, 1.8), (0, 30, 9), 26),
        (fl - 2, (0.4, -2.0, 1.9), (0, 5.5, 2.2), 26),
        (f1, (0.5, -1.5, 1.9), (0, 5.5, 2.3), 27),
    ])
    B.handheld(c, 0.02, 18)
    return f0, f1


def s02():
    """'See that guy? He's a professional comedian. He's basically our electric company.'"""
    f0, f1 = K.shot_range("guy", "guy")
    town = S.build_town("day")
    sun = sky_sun()
    sun.expr(f0, "happy")
    st = S.stage((-4, 46, 0.2))
    com = S.comedian_char((-4, 45.6, 0.7), rot_z=0)
    com.face_track(f0, f1, [(f0, "proud")])
    com.pose(f0, arm_r=(-80, 0, -10))
    com.talk_gesture(f0 + 4, f1, intensity=0.7)
    com.pose(f0 + 4, arm_r=(-80, 0, -10))
    cr = crowd(8, -4, 43.2, spread=4.0, depth=2.2, seed=2, f0=f0, f1=f1)
    fe = T.fw("guy", "electric")
    fp = T.fw("guy", "comedian")
    for i, c in enumerate(cr):
        c.face_track(f0, f1, [(f0, "happy")])
        laugh_burst(c, fp + (i % 3) * 2, dur=24, jump=(i % 2 == 0))
        laugh_burst(c, fe + 6 + (i % 3) * 2, dur=f1 - fe - 6, jump=False)
    # street lamps flicker on with each laugh (electric company)
    for i, x in enumerate((-8.5, 0.5)):
        B.lamp(f"stlamp{i}", (x, 44.5, 0.2))
        bulb = B.sphere(f"bulbx{i}", 0.35, (x, 44.5, 4.3), "white", material=B.mat("#FFF3B0", emit=0.0, name=f"bm{i}"))
        m = bulb.data.materials[0]
        bs = m.node_tree.nodes["Principled BSDF"]
        bs.inputs["Emission Color"].default_value = B.col("#FFF3B0")
        for f, v in ((f0, 0.0), (fe + 4, 0.0), (fe + 6, 8.0), (fe + 9, 2.0), (fe + 11, 9.0)):
            bs.inputs["Emission Strength"].default_value = v
            bs.inputs["Emission Strength"].keyframe_insert("default_value", frame=f)
    expo(f0, 0.0)
    expo(fe + 4, 0.0)
    expo(fe + 8, 0.25)
    c, t = cam(26)
    B.cam_move(c, t, [
        (f0, (1.0, 34.0, 3.6), (-4, 46, 2.6), 24),
        (fe - 4, (-2.0, 37.5, 3.4), (-4, 46, 2.7), 30),
        (fe + 2, (3.0, 36.0, 3.0), (-2.5, 46, 3.6), 22),
        (f1, (3.2, 35.4, 3.0), (-2.5, 46, 3.7), 22),
    ])
    B.handheld(c, 0.03, 16)
    return f0, f1


def s03():
    """'My name is Leo, and I am the least funny person in town.'"""
    f0, f1 = K.shot_range("leo", "leo")
    town = S.build_town("day")
    sun = sky_sun()
    sun.expr(f0, "neutral")
    leo = S.leo_char((0.4, 6.6, 0.16), rot_z=r(-8))
    fl = T.fw("leo", "least")
    leo.face_track(f0, f1, [(f0, "happy"), (fl, "smug"), (T.fw("leo", "town") , "worried")], talk_env=talk("N", f0, f1))
    leo.wave(f0, f0 + 30)
    leo.pose(fl, arm_r=(-80, 0, -20), arm_l=(0, 0, 0))
    leo.pose(fl + 6, arm_r=(-90, 0, -35))
    leo.pose(T.fw("leo", "town"), arm_r=(-20, 0, 10), head=(0, 0, 8))
    leo.idle(f0, f1)
    c, t = cam(30)
    B.cam_move(c, t, [
        (f0, (1.6, -0.5, 1.6), (0.3, 6.6, 1.9), 26),
        (fl, (1.2, 1.8, 1.8), (0.3, 6.6, 2.0), 30),
        (f1, (1.0, 2.6, 1.9), (0.35, 6.6, 2.05), 34),
    ])
    B.handheld(c, 0.02, 18)
    return f0, f1


def s04():
    """'My jokes are so bad, the moon came out at lunchtime once, just to leave.'"""
    f0, f1 = K.shot_range("leo2", "leo2")
    town = S.build_town("day")
    sun = sky_sun()
    sun.expr(f0, "bored")
    leo = S.leo_char((0.4, 6.6, 0.16), rot_z=r(170))
    leo.face_track(f0, f1, [(f0, "happy"), (T.fw("leo2", "leave"), "worried")])
    leo.talk_gesture(f0, T.fw("leo2", "moon"), intensity=1.0)
    fm = T.fw("leo2", "moon")
    flv = T.fw("leo2", "leave")
    moon = S.moon_char("Moon", (-9, 40, 6), radius=4)
    B.key(moon, '["expr"]', f0, float(B.EXPRS.index("neutral") * 3), interp="CONSTANT")
    B.key(moon, "location", f0, (-9, 40, 6))
    B.key(moon, "location", fm - 4, (-9, 40, 6))
    B.key(moon, "location", fm + 14, (-8, 40, 22))
    B.key(moon, '["expr"]', fm + 16, float(B.EXPRS.index("suspicious") * 3), interp="CONSTANT")
    B.key(moon, '["expr"]', flv - 6, float(B.EXPRS.index("bored") * 3), interp="CONSTANT")
    B.key(moon, "location", flv - 2, (-7.5, 40, 22.5))
    B.key(moon, "location", flv + 12, (26, 40, 26))
    B.key(moon, "rotation_euler", flv - 2, (0, 0, 0))
    B.key(moon, "rotation_euler", flv + 12, (0, r(-30), 0))
    leo.pose(flv + 4, arm_r=(-150, 0, 20), head=(-15, 0, 0))
    c, t = cam(24)
    B.cam_move(c, t, [
        (f0, (1.2, 2.5, 1.3), (-3, 40, 10), 24),
        (fm + 10, (1.4, 2.8, 1.2), (-5, 40, 13), 24),
        (flv + 2, (1.4, 2.9, 1.2), (-4, 40, 13), 24),
        (f1, (1.6, 2.9, 1.2), (6, 40, 14), 22),
    ])
    B.handheld(c, 0.025, 16)
    return f0, f1


def s05():
    """'Here's how it works. Rich people hire clowns to follow them around.'"""
    f0, f1 = K.shot_range("rules", "rules")
    town = S.build_town("day")
    sun = sky_sun()
    sun.expr(f0, "happy")
    fr = T.fw("rules", "rich")
    rich = S.rich_char((-7, -5.3, 0.16), rot_z=r(90))
    clown = S.clown_char("Clown", (-9.2, -5.3, 0.16), rot_z=r(90))
    rich.walk(fr - 10, f1, [(fr - 10, (-7, -5.3, 0.16)), (f1, (-1.5, -5.3, 0.16))], speed_cycle=0.7)
    clown.walk(fr - 10, f1, [(fr - 10, (-9.4, -5.3, 0.16)), (f1, (-3.9, -5.3, 0.16))], speed_cycle=0.45, bounce=0.15)
    rich.face_track(f0, f1, [(f0, "proud")])
    clown.face_track(f0, f1, [(f0, "happy")])
    rich.face_track(f0, f1, [(f0, "proud"), (T.fw("rules", "follow") + 4, "laugh")])
    horn = B.empty("horn", (0, -0.2, -0.8), parent=clown.arm_r)
    B.cyl("horn_b", 0.1, 0.3, (0, 0, 0), "gold", parent=horn, r2=0.02, rot=(r(90), 0, 0))
    B.sphere("horn_bulb", 0.12, (0, 0.2, 0), "red", parent=horn)
    clown.pose(T.fw("rules", "follow"), arm_r=(-90, 0, 0))
    c, t = cam(24)
    B.cam_move(c, t, [
        (f0, (25, -40, 45), (0, 0, 0), 22),
        (fr - 6, (2, 4, 8), (-5, -5.3, 1.5), 24),
        (fr + 6, (-3.0, 2.2, 1.9), (-5.8, -5.3, 1.6), 26),
        (f1, (0.5, 2.2, 1.9), (-2.6, -5.3, 1.7), 26),
    ])
    B.handheld(c, 0.02, 18)
    return f0, f1


def s06():
    """'Normal people tickle each other.'"""
    f0, f1 = K.shot_range("normal", "normal")
    town = S.build_town("day")
    sun = sky_sun()
    a = S.townsfolk("tk1", (-6.2, 5.6, 0.16), rot_z=r(75), seed=12)
    b = S.townsfolk("tk2", (-5.0, 5.4, 0.16), rot_z=r(-75), seed=21)
    for i, f in enumerate(range(f0, f1, 5)):
        a.pose(f, arm_l=(-70, 0, -20 + (15 if i % 2 else -10)), arm_r=(-70, 0, 20 + (15 if i % 2 else -10)))
    laugh_burst(b, f0 + 4, dur=f1 - f0)
    a.face_track(f0, f1, [(f0, "smug"), (f0 + 20, "laugh")])
    expo(f0, 0.0)
    expo(f0 + 10, 0.2)
    c, t = cam(28)
    B.cam_move(c, t, [
        (f0, (-4.4, 0.4, 1.7), (-5.6, 5.5, 1.7), 30),
        (f1, (-4.9, 1.4, 1.8), (-5.6, 5.5, 1.8), 34),
    ])
    B.handheld(c, 0.03, 14)
    return f0, f1


def s07():
    """'At night, everybody goes to sleep. So it gets dark. Obviously.'"""
    f0, f1 = K.shot_range("night", "night")
    town = S.build_town("dark")
    fs_ = T.fw("night", "sleep")
    zs = []
    for i, (x, y) in enumerate(((0, 11), (-9, 11), (12, 11), (-18.5, 12), (24, 11))):
        for k in range(3):
            z = B.text_obj(f"z{i}{k}", "Z", size=0.9 - k * 0.2, loc=(x + 1.5 + k * 0.6, y - 2.5, 5 + k * 1.1), rot=(r(90), 0, 0), color="white",
                           emit=1.5, font="Fredoka.ttf")
            st = fs_ + i * 4 + k * 6
            B.key(z, "scale", f0, (0.01,) * 3, interp="CONSTANT")
            B.key(z, "scale", st, (1,) * 3)
            B.key(z, "location", st, (x + 1.5 + k * 0.6, y - 2.5, 5 + k * 1.1))
            B.key(z, "location", f1, (x + 2.0 + k * 0.6, y - 2.5, 6.5 + k * 1.1))
    c, t = cam(24)
    B.cam_move(c, t, [
        (f0, (-12, -3.0, 7.5), (-2, 11, 4.5), 22),
        (f1, (7, -3.0, 6.5), (3, 11, 4.5), 22),
    ])
    B.handheld(c, 0.02, 20)
    return f0, f1


def s08():
    """'My grandma laughs at everything. She's basically a power plant.'"""
    f0, f1 = K.shot_range("grandma", "grandma")
    town = S.build_town("day")
    sun = sky_sun()
    sun.expr(f0, "happy")
    g = S.grandma_char((12, 7.0, 0.16), rot_z=r(-10))
    news = B.rbox("news", (0.9, 0.04, 0.6), (0, -0.2, -0.78), "white", bevel=0.01, parent=g.arm_r)
    g.pose(f0, arm_r=(-80, 0, -30), arm_l=(-80, 0, 30))
    laugh_burst(g, f0 + 6, dur=f1 - f0, jump=False)
    g.pose(f0 + 6, arm_r=(-80, 0, -30), arm_l=(-80, 0, 30))
    fp = T.fw("grandma", "power")
    beam = B.cyl("beam", 4.0, 60, (12, 7.0, 0.2), "white", verts=24, r2=1.0, bevel=0, origin="bottom",
                 material=B.mat("#FFE9A0", emit=1.0, alpha=0.12))
    B.key(beam, "scale", f0, (0.01, 0.01, 1), interp="CONSTANT")
    B.key(beam, "scale", fp - 2, (0.01, 0.01, 1))
    B.key(beam, "scale", fp + 6, (1, 1, 1))
    expo(f0, 0.0)
    expo(fp - 2, 0.0)
    expo(fp + 6, 0.15)
    expo(f1, 0.1)
    c, t = cam(28)
    B.cam_move(c, t, [
        (f0, (13.2, 3.4, 1.8), (12, 7.0, 2.0), 30),
        (fp - 2, (13.0, 3.8, 1.8), (12, 7.0, 2.1), 32),
        (fp + 6, (16, -3, 1.2), (12, 7, 6), 20),
        (f1, (16.5, -4, 1.1), (12, 7, 7), 20),
    ])
    B.handheld(c, 0.025, 16)
    return f0, f1


def fish_room(state="day"):
    room = S.bedroom_window_scene()
    if state == "day":
        B.sky_world(top="#2C7BEA", horizon="#B9E2FF", bottom="#DDF1FF", strength=1.0, light=0.45)
        win = bpy.data.objects["br_win"]
        win.data.materials[0] = B.mat("#BFE6FF", emit=1.2)
        B.point_light((0.6, 1.2, 2.8), energy=220, color=(1.0, 0.95, 0.85), radius=1.2, kind="AREA").rotation_euler = (r(-70), 0, 0)
        B.point_light((0.5, -2.5, 2.4), energy=120, color=(1.0, 0.95, 0.9), radius=1.5, kind="AREA").rotation_euler = (r(70), 0, 0)
    else:
        B.sky_world(top="#070A22", horizon="#1A1F4A", bottom="#11153A", strength=1.0, light=0.25)
        B.point_light((0.5, -2.5, 2.4), energy=60, color=(0.6, 0.7, 1.0), radius=1.5, kind="AREA").rotation_euler = (r(70), 0, 0)
    return room


def s09():
    """'And my goldfish, Noodle, has never laughed. Not once.'"""
    f0, f1 = K.shot_range("fish", "fish")
    fish_room("day")
    fb = S.fishbowl("bowl", (-0.2, 1.55, 0.8))
    S.fish_swim(fb, f0, f1)
    S.fish_expr(fb, f0, "neutral")
    fn = T.fw("fish", "never")
    S.fish_expr(fb, fn, "suspicious")
    B.key(fb["fish"], "rotation_euler", f0, (0, 0, r(70)))
    B.key(fb["fish"], "rotation_euler", fn - 6, (0, 0, r(70)))
    B.key(fb["fish"], "rotation_euler", fn, (0, 0, 0))
    S.bubbles("bub", (0, 0, 0.5), f0, f1, n=4, parent=fb["root"], seed=1)
    c, t = cam(40)
    B.cam_move(c, t, [
        (f0, (0.6, -1.6, 1.5), (-0.2, 1.55, 1.15), 34),
        (f1, (0.3, -0.6, 1.3), (-0.2, 1.55, 1.2), 40),
    ])
    B.handheld(c, 0.006, 16)
    return f0, f1


def s10():
    """'He just stares at me. Judging.' — deadpan stare, then a slow, judgy squint."""
    f0, f1 = K.shot_range("fish2", "fish2")
    fish_room("day")
    fb = S.fishbowl("bowl", (-0.2, 1.55, 0.8))
    fj = T.fw("fish2", "judging")
    S.fish_expr(fb, f0, "bored")
    S.fish_expr(fb, fj - 2, "suspicious")
    B.key(fb["fish"], "location", f0, (0, 0, 0.4))
    B.key(fb["fish"], "location", f1, (0, -0.06, 0.42))
    B.key(fb["fish"], "rotation_euler", f0, (0, 0, r(-12)))
    B.key(fb["fish"], "rotation_euler", f0 + 12, (0, 0, r(12)))
    B.key(fb["fish"], "rotation_euler", f0 + 24, (0, 0, 0))
    c, t = cam(50)
    B.cam_move(c, t, [
        (f0, (0.1, -0.9, 1.25), (-0.2, 1.55, 1.2), 46),
        (f1, (0.0, -0.4, 1.22), (-0.2, 1.55, 1.2), 60),
    ])
    return f0, f1


def s11():
    """'But one morning, the sun didn't come up.' Alarm rings at 7, window stays dark."""
    f0, f1 = K.shot_range("morning", "morning")
    fish_room("dark")
    al = S.alarm_clock((-0.2, 1.6, 0.8))
    for i, f in enumerate(range(f0, f1, 2)):
        B.key(al, "rotation_euler", f, (0, r(8 if i % 2 else -8), 0))
    leo = S.leo_char((1.0, 1.0, 0.0), rot_z=r(180))
    fd = T.fw("morning", "didn't")
    leo.face_track(f0, f1, [(f0, "neutral"), (fd, "shocked")])
    leo.pose(fd, head=(0, 0, 0))
    leo.pose(fd + 8, head=(0, 0, 150))
    B.key(leo.root, "rotation_euler", fd + 4, (0, 0, r(180)))
    B.key(leo.root, "rotation_euler", fd + 14, (0, 0, r(20)))
    leo.pose(fd + 14, head=(0, 0, 0))
    B.point_light((-0.2, 1.0, 1.2), energy=8, color=(1.0, 0.4, 0.4), radius=0.2)
    c, t = cam(28)
    B.cam_move(c, t, [
        (f0, (-0.6, -1.8, 1.2), (-0.2, 1.6, 1.05), 40),
        (fd - 4, (-0.5, -1.6, 1.25), (-0.1, 1.6, 1.1), 40),
        (fd + 6, (0.3, -3.0, 1.8), (0.7, 2.0, 2.2), 26),
        (f1, (0.3, -3.2, 1.8), (0.7, 2.0, 2.3), 26),
    ])
    B.handheld(c, 0.012, 16)
    return f0, f1


def dark_stage_scene(f0, f1, seed=3):
    town = S.build_town("dark")
    st = S.stage((-4, 46, 0.2))
    spot = B.point_light((-4, 41.5, 6.5), energy=900, color=(1.0, 0.95, 0.8), radius=0.4, kind="SPOT")
    spot.data.spot_size = r(45)
    spot.rotation_euler = (r(40), 0, 0)
    return town, st


def s12():
    """'People told jokes. Nothing. The comedians did their best stuff. Nothing.'"""
    f0, f1 = K.shot_range("jokes", "jokes")
    town, st = dark_stage_scene(f0, f1)
    com = S.comedian_char((-4, 45.6, 0.7), rot_z=0)
    com.face_track(f0, f1, [(f0, "proud"), (T.fw("jokes", "nothing", nth=1) + 2, "worried")])
    com.talk_gesture(f0, f1, intensity=1.0)
    cr = crowd(8, -4, 43.2, spread=4.0, depth=2.2, seed=4, f0=f0, f1=f1)
    n1 = T.fw("jokes", "nothing", nth=0)
    n2 = T.fw("jokes", "nothing", nth=1)
    fc = T.fw("jokes", "comedians")
    for i, c in enumerate(cr):
        laugh_burst(c, f0 + 2 + i % 3, dur=n1 - f0 - 4, jump=(i % 2 == 0))
        c.face_track(n1, fc, [(n1, "worried")])
        laugh_burst(c, fc + i % 3, dur=n2 - fc - 2, jump=False)
        c.face_track(n2, f1, [(n2, "worried")])
    c, t = cam(24)
    B.cam_move(c, t, [
        (f0, (1.0, 34.5, 3.5), (-4, 46, 2.6), 24),
        (n1 - 3, (1.0, 35.0, 3.5), (-4, 46, 2.6), 24),
        (n1 + 3, (1.0, 35.0, 2.2), (-2, 120, 50), 18),
        (fc - 4, (1.0, 35.0, 2.2), (-2, 120, 50), 18),
        (fc + 2, (-1.5, 37.5, 3.3), (-4, 46, 2.8), 28),
        (n2 - 3, (-1.6, 37.8, 3.3), (-4, 46, 2.8), 28),
        (n2 + 3, (-1.6, 37.8, 2.2), (0, 140, 60), 18),
        (f1, (-1.6, 37.8, 2.2), (0, 140, 62), 18),
    ])
    B.handheld(c, 0.03, 16)
    return f0, f1


def s13():
    """'Grandma laughed so hard she pulled a muscle. Still nothing.'"""
    f0, f1 = K.shot_range("gma2", "gma2")
    town = S.build_town("dark")
    g = S.grandma_char((12, 7.0, 0.16), rot_z=r(-10))
    B.point_light((12.5, 5.0, 4.0), energy=110, color=(1.0, 0.8, 0.5), radius=0.5)
    fpm = T.fw("gma2", "pulled")
    fs_ = T.fw("gma2", "still")
    laugh_burst(g, f0, dur=fpm - f0, jump=True)
    g.face_track(fpm, f1, [(fpm, "shocked"), (fpm + 10, "worried")])
    g.pose(fpm, torso=(25, 0, 0), arm_l=(30, 0, -20), arm_r=(30, 0, 20), head=(-10, 0, 0))
    g.pose(fpm + 4, torso=(28, 0, 4), arm_l=(40, 0, -30), arm_r=(40, 0, 30))
    c, t = cam(28)
    B.cam_move(c, t, [
        (f0, (13.4, 3.4, 1.3), (12, 7.0, 2.5), 26),
        (fpm, (13.2, 3.9, 1.3), (12, 7.0, 2.3), 28),
        (fs_ - 3, (13.1, 4.2, 1.4), (12, 7.0, 2.0), 32),
        (fs_ + 4, (13.1, 4.2, 1.4), (14, 80, 40), 20),
        (f1, (13.1, 4.2, 1.4), (14, 80, 42), 20),
    ])
    B.handheld(c, 0.02, 16)
    return f0, f1


def s14():
    """'By day three, it was so dark, even the owls were complaining.'"""
    f0, f1 = K.shot_range("owls", "owls")
    S.sky("dark")
    B.ground_plane(200, color="#1F4A3A")
    B.cyl("owltrunk", 0.45, 7.5, (-3.4, 2.8, 0), "#5A3A1E", verts=16, r2=0.3)
    br = B.rbox("branch", (6.4, 0.4, 0.4), (0.0, 2.6, 4.2), "#6B4424", bevel=0.12)
    B.rbox("twig", (0.12, 0.12, 1.2), (2.6, 2.6, 4.7), "#6B4424", bevel=0.04, rot=(0, r(-25), 0))
    for i, x in enumerate((-9, -2, 6, 12)):
        B.tree(f"bgtree{i}", (x, 16 + (i % 2) * 4, 0), s=2.0)
    owls = []
    for i, x in enumerate((-1.2, 0.3, 1.8)):
        o, h = S.owl(f"owl{i}", (x, 2.6, 4.4), rot_z=r(rng_.uniform(-10, 10)))
        owls.append((o, h))
    fc = T.fw("owls", "complaining")
    for i, (o, h) in enumerate(owls):
        B.key(h, '["expr"]', f0, float(B.EXPRS.index("bored") * 3), interp="CONSTANT")
        B.key(h, '["expr"]', fc + i * 3, float(B.EXPRS.index("worried") * 3 + 1), interp="CONSTANT")
        B.key(h, '["expr"]', fc + i * 3 + 4, float(B.EXPRS.index("worried") * 3), interp="CONSTANT")
        B.key(h, '["expr"]', fc + i * 3 + 8, float(B.EXPRS.index("worried") * 3 + 1), interp="CONSTANT")
        B.key(h, '["expr"]', fc + i * 3 + 12, float(B.EXPRS.index("suspicious") * 3), interp="CONSTANT")
        B.key(h, "rotation_euler", fc + i * 3, (0, 0, r(25 if i % 2 else -25)))
        B.key(h, "rotation_euler", fc + i * 3 + 10, (0, 0, 0))
    torch = B.point_light((0.3, 0.6, 4.2), energy=200, color=(1.0, 0.95, 0.75), radius=0.2, kind="SPOT")
    torch.data.spot_size = r(30)
    torch.rotation_euler = (r(80), 0, 0)
    B.point_light((0.5, -3.0, 6.0), energy=450, color=(0.7, 0.78, 1.0), radius=2.0, kind="AREA").rotation_euler = (r(60), 0, 0)
    c, t = cam(30)
    B.cam_move(c, t, [
        (f0, (0.6, -4.5, 3.6), (0.4, 2.6, 5.0), 30),
        (f1, (0.5, -3.4, 4.2), (0.4, 2.6, 5.1), 36),
    ])
    B.handheld(c, 0.015, 18)
    return f0, f1


def mayor_scene(f0, f1):
    town = S.build_town("dark")
    may = S.mayor_char((6, 45.6, 1.6), rot_z=0)
    B.point_light((6, 42.5, 5.0), energy=400, color=(1.0, 0.9, 0.7), radius=0.6)
    cr = crowd(9, 6, 43.0, spread=4.5, depth=2.0, seed=6, f0=f0, f1=f1)
    for c in cr:
        c.face_track(f0, f1, [(f0, "worried")])
    return town, may


def s15():
    """'So the mayor made an announcement.'"""
    f0, f1 = K.shot_range("mayor", "mayor")
    town, may = mayor_scene(f0, f1)
    may.face_track(f0, f1, [(f0, "determined")])
    may.pose(f0, arm_r=(0, 0, 0))
    may.pose(f0 + 10, arm_r=(-160, 0, 10))
    c, t = cam(24)
    B.cam_move(c, t, [
        (f0, (9.5, 34, 4.0), (6, 45.6, 3.0), 24),
        (f1, (8.6, 37, 3.8), (6, 45.6, 3.2), 28),
    ])
    B.handheld(c, 0.02, 18)
    return f0, f1


def s16():
    """MAYOR: 'Whoever makes the sun laugh, gets to be mayor for a day!'"""
    f0, f1 = K.shot_range("mayor_line", "mayor_line")
    town, may = mayor_scene(f0, f1)
    may.face_track(f0, f1, [(f0, "determined"), (T.fw("mayor_line", "mayor"), "proud")], talk_env=talk("MAYOR", f0, f1))
    may.talk_gesture(f0, f1, intensity=1.2)
    c, t = cam(32)
    B.cam_move(c, t, [
        (f0, (6.8, 41.2, 3.4), (6, 45.6, 3.55), 32),
        (f1, (6.6, 42.0, 3.45), (6, 45.6, 3.6), 36),
    ])
    B.handheld(c, 0.015, 16)
    return f0, f1


def s17():
    """'It was chaos. Clown cannons. Joke machines. A guy slipped on a banana on purpose.'"""
    f0, f1 = K.shot_range("chaos", "chaos")
    town = S.build_town("dark", center_props=False)
    for x in (-8, 0, 8):
        B.point_light((x, 38, 5), energy=420, color=(1.0, 0.85, 0.65), radius=0.5)
    B.point_light((0, 34, 9), energy=300, color=(0.75, 0.8, 1.0), radius=4, kind="AREA").rotation_euler = (r(40), 0, 0)
    watchers = crowd(10, 0, 48.5, spread=10, depth=1.5, rot=0, seed=9, f0=f0, f1=f1)
    for w in watchers:
        w.face_track(f0, f1, [(f0, "worried")])
    fcn = T.fw("chaos", "cannons")
    fjm = T.fw("chaos", "machines")
    fbn = T.fw("chaos", "banana")
    cn, barrel = S.cannon((-8, 42, 0.2), rot_z=r(-30))
    cl = S.clown_char("Flyer", (-8, 42, 0.5), rot_z=0)
    B.key(cl.root, "scale", f0, (0.01,) * 3, interp="CONSTANT")
    B.key(cl.root, "scale", fcn, (1,) * 3, interp="CONSTANT")
    B.key(cl.root, "location", fcn, (-7.0, 43.5, 3.0))
    B.key(cl.root, "location", fcn + 30, (20, 70, 30), interp="LINEAR")
    B.key(cl.root, "rotation_euler", fcn, (0, 0, 0))
    B.key(cl.root, "rotation_euler", fcn + 30, (r(720), 0, 0), interp="LINEAR")
    cl.face_track(fcn, fcn + 30, [(fcn, "laugh")])
    B.key(barrel, "scale", fcn - 1, (1, 1, 1))
    B.key(barrel, "scale", fcn + 2, (1.2, 1.2, 0.85))
    B.key(barrel, "scale", fcn + 8, (1, 1, 1))
    jm = S.joke_machine((0, 43, 0.2))
    for i in range(6):
        p = S.paper(f"pp{i}", (0, 42.3, 0.9))
        st = fjm + i * 3
        B.key(p, "scale", f0, (0.01,) * 3, interp="CONSTANT")
        B.key(p, "scale", st, (1,) * 3, interp="CONSTANT")
        B.key(p, "location", st, (0, 42.3, 0.9))
        B.key(p, "location", st + 16, (rng_.uniform(-2.5, 2.5), 40.5 - rng_.uniform(0, 1.5), rng_.uniform(2.5, 4.5)))
        B.key(p, "rotation_euler", st + 16, (rng_.uniform(0, 3), rng_.uniform(0, 3), rng_.uniform(0, 3)))
    B.key(jm, "scale", fjm - 1, (1, 1, 1))
    for k, f in enumerate(range(fjm, fjm + 20, 3)):
        B.key(jm, "scale", f, (1.05, 1.05, 0.95) if k % 2 else (0.97, 0.97, 1.04))
    bn = S.banana("ban", (7.6, 40.2, 0.22))
    guy = S.townsfolk("slipper", (9.2, 40.2, 0.16), rot_z=r(-90), seed=33)
    guy.walk(fbn - 20, fbn, [(fbn - 20, (9.6, 40.2, 0.16)), (fbn, (7.8, 40.2, 0.16))])
    guy.face_track(f0, f1, [(f0, "smug"), (fbn + 2, "shocked")])
    B.key(guy.root, "rotation_euler", fbn, (0, 0, r(-90)))
    B.key(guy.root, "rotation_euler", fbn + 6, (r(-80), 0, r(-90)))
    B.key(guy.root, "location", fbn + 2, (7.6, 40.2, 0.9))
    B.key(guy.root, "location", fbn + 7, (7.2, 40.2, 0.6))
    B.key(guy.blob, "scale", fbn, (0.62, 0.46, 1))
    B.key(guy.blob, "scale", fbn + 2, (0.01, 0.01, 1))
    guy.pose(fbn + 2, leg_l=(-70, 0, 0), leg_r=(-40, 0, 0), arm_l=(-150, 0, -20), arm_r=(-150, 0, 20))
    c, t = cam(24)
    B.cam_move(c, t, [
        (f0, (0, 33, 4.5), (0, 43, 2.0), 22),
        (fcn - 4, (-4, 33, 2.4), (-8, 43, 2.4), 24),
        (fcn + 12, (-4, 33, 2.4), (-2, 55, 12), 22),
        (fjm - 4, (2, 35, 2.0), (0, 43, 1.8), 26),
        (fbn - 10, (7.8, 34.8, 1.6), (8.0, 40.2, 1.3), 26),
        (f1, (7.4, 35.2, 1.4), (7.4, 40.2, 0.9), 28),
    ])
    B.handheld(c, 0.03, 14)
    return f0, f1


def s18():
    """'Twice.'"""
    f0, f1 = K.shot_range("twice", "twice")
    town = S.build_town("dark", center_props=False)
    B.point_light((8, 38, 5), energy=400, color=(1.0, 0.85, 0.65), radius=0.5)
    bn = S.banana("ban", (7.6, 40.2, 0.22))
    guy = S.townsfolk("slipper", (8.2, 40.2, 0.16), rot_z=r(-90), seed=33)
    guy.face_track(f0, f1, [(f0, "smug"), (f0 + 10, "happy")])
    B.key(guy.root, "location", f0, (8.2, 40.2, 0.16))
    B.key(guy.root, "location", f0 + 8, (7.6, 40.2, 0.16))
    B.key(guy.root, "rotation_euler", f0 + 8, (0, 0, r(-90)))
    B.key(guy.root, "rotation_euler", f0 + 13, (r(-80), 0, r(-90)))
    B.key(guy.root, "location", f0 + 10, (7.6, 40.2, 1.0))
    B.key(guy.root, "location", f0 + 14, (7.2, 40.2, 0.6))
    guy.pose(f0 + 9, leg_l=(-70, 0, 0), leg_r=(-40, 0, 0), arm_l=(-150, 0, -20), arm_r=(-150, 0, 20))
    guy.pose(f1, leg_l=(-70, 0, 0), leg_r=(-40, 0, 0), arm_l=(-170, 0, -20), arm_r=(-120, 0, 20))
    c, t = cam(30)
    B.cam_move(c, t, [
        (f0, (7.4, 34.4, 1.6), (7.6, 40.2, 1.3), 26),
        (f1, (7.2, 34.9, 1.5), (7.2, 40.2, 1.0), 28),
    ])
    return f0, f1


def s19():
    """'The sun didn't even flicker.' The mountains, dark, no sun."""
    f0, f1 = K.shot_range("nothing", "nothing")
    town = S.build_town("dark")
    c, t = cam(28)
    B.cam_move(c, t, [
        (f0, (0, 60, 3), (0, 330, 70), 28),
        (f1, (0, 64, 3.2), (0, 330, 72), 30),
    ])
    return f0, f1


# ---------------------------------------------------------- the ridge (behind the mountains)
RIDGE_Y = 0.0
SUN_LOW = (0.0, 42.0, -12.0)


def ridge_set(state="dark"):
    S.sky(state)
    rk = "#3A3570" if state == "dark" else "#8C7AD6"
    B.rbox("ridge", (40, 11, 40), (0, -2.5, -40), rk, bevel=0.4, origin="bottom")
    for i, (x, y) in enumerate(((-70, 130), (65, 140), (-30, 170), (25, 175), (0, 200))):
        B.cyl("rmtn", 34, 90, (x, y, -45), rk, verts=7, r2=3, bevel=0)
    B.rbox("valley", (400, 400, 1), (0, 150, -41), "#1A1F3A" if state == "dark" else "#5FA05A", bevel=0)


def bored_sun(state="dark"):
    s = S.SunChar("Sun", SUN_LOW, radius=14, glow=0.6)
    s.root.rotation_euler = (0, r(-35), 0)  # lazily tipped over
    b = s.body.data.materials[0].node_tree.nodes["Principled BSDF"]
    b.inputs["Emission Strength"].default_value = 0.55 if state == "dark" else 1.2
    return s


def ridge_leo(loc=(0.6, -1.2, 0.0), rot=150):
    leo = S.leo_char(loc, rot_z=r(rot))
    fb = S.fishbowl("bowl", (0, -0.42, 0.18), parent=leo.torso, scale=0.75)
    leo.pose(1, arm_l=(-60, 0, 25), arm_r=(-60, 0, -25))
    return leo, fb


def s20():
    """'So I grabbed Noodle, climbed the tallest hill in town, and I looked behind the mountains.'"""
    f0, f1 = K.shot_range("climb", "climb")
    S.sky("dark")
    B.ground_plane(400, color="#1F4A3A")
    hl = B.sphere("hill", 30, (0, 30, -16), "#25563F", subdiv=4, scale=(1.0, 1.0, 0.8))
    for i in range(5):
        B.tree(f"ht{i}", (rng_.uniform(-20, 20), rng_.uniform(10, 25), 0), s=1.2)
    leo = S.leo_char((0, 0.0, 0.0), rot_z=r(180))
    fb = S.fishbowl("bowl", (0, -0.42, 0.18), parent=leo.torso, scale=0.75)
    path = []
    for i in range(9):
        k = i / 8
        y = 4 + k * 24
        z = max(0.0, -16 + math.sqrt(max(0.0, 30 ** 2 - (y - 30) ** 2)) * 0.8)
        path.append((f0 + int(k * (f1 - f0 - 10)), (0.3, y, z)))
    leo.walk(f0, f1 - 10, path, speed_cycle=0.5)
    leo.pose(f0, arm_l=(-60, 0, 25), arm_r=(-60, 0, -25))
    for f in range(f0, f1, 3):
        B.key(leo.arm_l, "rotation_euler", f, (r(-60), 0, r(25)))
        B.key(leo.arm_r, "rotation_euler", f, (r(-60), 0, r(-25)))
    leo.face_track(f0, f1, [(f0, "determined")])
    B.point_light((0, 26, 14), energy=1600, color=(0.6, 0.7, 1.0), radius=3)
    B.point_light((0, 60, 4), energy=6000, color=(1.0, 0.75, 0.35), radius=6)  # something glowing behind the hill
    c, t = cam(24)
    B.cam_move(c, t, [
        (f0, (3, -3.5, 2.3), (0, 6, 1.8), 26),
        (f0 + (f1 - f0) // 2, (3.5, 11, 5.5), (0.3, 17, 6.5), 26),
        (f1, (2.2, 23.5, 10.0), (0.3, 30, 9.6), 24),
    ])
    B.handheld(c, 0.03, 16)
    return f0, f1


def s21():
    """'And there it was. The sun. It wasn't broken. It wasn't sick.' Over-the-shoulder reveal."""
    f0, f1 = K.shot_range("sun", "sun")
    ridge_set("dark")
    sun = bored_sun()
    sun.expr(f0, "bored")
    leo, fb = ridge_leo()
    leo.face_track(f0, f1, [(f0, "shocked")])
    B.point_light((0, 30, -6), energy=4000, color=(1.0, 0.8, 0.4), radius=8)
    # keep Leo's back readable in the over-the-shoulder (otherwise a black blob): cool fill + warm sun-side rim
    B.point_light((2.8, -6.0, 3.8), energy=260, color=(0.65, 0.75, 1.0), radius=1.5)
    B.point_light((1.6, 2.5, 2.6), energy=220, color=(1.0, 0.8, 0.45), radius=0.8)
    fsn = T.fw("sun", "sun")
    c, t = cam(24)
    B.cam_move(c, t, [
        (f0, (1.6, -4.5, 2.6), (0.6, 0, 2.4), 28),
        (fsn - 4, (1.5, -4.4, 4.4), (0.2, 42, -13), 24),
        (f1, (1.3, -3.6, 4.8), (0, 42, -14), 22),
    ])
    B.handheld(c, 0.02, 16)
    return f0, f1


def s22():
    """'It was bored.'"""
    f0, f1 = K.shot_range("bored", "bored")
    ridge_set("dark")
    sun = bored_sun()
    sun.expr(f0, "bored")
    B.key(sun.root, "scale", f0, (1, 1, 1))
    B.key(sun.root, "scale", f0 + 20, (1.03, 1.03, 0.97))
    B.key(sun.root, "scale", f1, (1, 1, 1))
    c, t = cam(40)
    B.cam_move(c, t, [
        (f0, (-4, 0, 4), (0, 42, -12), 22),
        (f1, (-3.5, 4, 3), (0, 42, -12), 25),
    ])
    return f0, f1


def s23():
    """'It had heard every joke in this town ten thousand times.'"""
    f0, f1 = K.shot_range("heard", "heard")
    ridge_set("dark")
    sun = bored_sun()
    sun.expr(f0, "bored")
    sun.yawn(f0 + 20, dur=36)
    sun.expr(f0 + 56, "bored")
    # joke papers circling (every joke it has heard)
    for i in range(10):
        a = i * math.tau / 10
        p = B.rbox(f"jp{i}", (1.8, 0.08, 2.3), (0, 0, 0), "white", bevel=0.04)
        for k, f in enumerate(range(f0, f1 + 1, 10)):
            ang = a + (f - f0) * 0.03
            B.key(p, "location", f, (math.cos(ang) * 20, 38 + math.sin(ang) * 6, -12 + math.sin(ang) * 17))
            B.key(p, "rotation_euler", f, (0.2 * k, 0.3 * k, ang))
    c, t = cam(28)
    B.cam_move(c, t, [
        (f0, (8, 1, 3), (0, 42, -12), 20),
        (f1, (4, 6, 1), (0, 42, -12), 22),
    ])
    B.handheld(c, 0.02, 18)
    return f0, f1


def s24():
    """'And I'm the least funny person in town. But I had one joke nobody had ever heard. Because it's terrible.'"""
    f0, f1 = K.shot_range("leo3", "leo3")
    ridge_set("dark")
    sun = bored_sun()
    sun.expr(f0, "bored")
    leo, fb = ridge_leo(rot=-10)
    ft = T.fw("leo3", "terrible")
    leo.face_track(f0, f1, [(f0, "determined"), (T.fw("leo3", "one"), "smug"), (ft, "worried")], talk_env=talk("N", f0, f1))
    B.point_light((0.5, -4, 3.5), energy=150, color=(0.8, 0.8, 1.0), radius=1.5)
    c, t = cam(30)
    B.cam_move(c, t, [
        (f0, (0.2, -5.0, 2.1), (0.6, -1.2, 2.0), 30),
        (ft - 4, (0.3, -4.2, 2.1), (0.6, -1.2, 2.05), 34),
        (ft + 2, (0.4, -3.6, 2.05), (0.6, -1.2, 2.05), 40),
        (f1, (0.4, -3.5, 2.05), (0.6, -1.2, 2.05), 40),
    ], interp="BEZIER")
    B.handheld(c, 0.015, 16)
    return f0, f1


def s25():
    """'Why did the sun go to school?' — Leo shouts toward the valley; the sun opens one eye."""
    f0, f1 = K.shot_range("joke", "joke")
    ridge_set("dark")
    sun = bored_sun()
    sun.expr(f0, "bored")
    sun.expr(f1 - 12, "suspicious")
    leo, fb = ridge_leo(rot=170)
    leo.face_track(f0, f1, [(f0, "happy")], talk_env=talk("N", f0, f1))
    leo.pose(f0, arm_l=(-60, 0, 25), arm_r=(-120, 0, -50), head=(-10, 0, 0))
    B.point_light((0, 30, -6), energy=3000, color=(1.0, 0.8, 0.4), radius=8)
    c, t = cam(26)
    B.cam_move(c, t, [
        (f0, (-2.4, -3.0, 2.4), (0.4, 8, 0.4), 24),
        (f1, (-2.2, -2.4, 2.5), (0.2, 42, -9), 22),
    ])
    B.handheld(c, 0.02, 16)
    return f0, f1


def s26():
    """'To get brighter.' — Leo grins, finger guns. Then dead silence."""
    f0, f1 = K.shot_range("punch", "punch")
    ridge_set("dark")
    sun = bored_sun()
    leo, fb = ridge_leo(rot=-15)
    fb["root"].parent = None
    fb["root"].location = (1.6, -1.6, 0.0)
    leo.face_track(f0, f1, [(f0, "happy"), (T.fe("punch") + 4, "smug")], talk_env=talk("N", f0, f1))
    leo.pose(f0, arm_l=(-90, 0, 10), arm_r=(-90, 0, -10))
    leo.pose(f0 + 6, arm_l=(-100, 0, 10), arm_r=(-100, 0, -10))
    leo.pose(f0 + 10, arm_l=(-90, 0, 10), arm_r=(-90, 0, -10))
    B.point_light((0.5, -4, 3.5), energy=150, color=(0.8, 0.8, 1.0), radius=1.5)
    c, t = cam(32)
    B.cam_move(c, t, [
        (f0, (0.4, -3.8, 2.0), (0.6, -1.2, 1.9), 32),
        (f1, (0.4, -3.4, 2.0), (0.6, -1.2, 1.95), 36),
    ])
    return f0, f1


def s27():
    """'Silence. Then a snort.'"""
    f0, f1 = K.shot_range("silence", "silence")
    ridge_set("dark")
    sun = bored_sun()
    fsn = T.fw("silence", "snort")
    sun.expr(f0, "bored")
    sun.expr(fsn - 6, "smug")
    sun.expr(fsn, "laugh", 1)
    sun.expr(fsn + 3, "smug")
    B.key(sun.root, "scale", fsn - 1, (1, 1, 1))
    B.key(sun.root, "scale", fsn + 2, (1.08, 1.08, 0.93))
    B.key(sun.root, "scale", fsn + 8, (1, 1, 1))
    c, t = cam(40)
    B.cam_move(c, t, [
        (f0, (-3.5, 2, 3.5), (0, 42, -12), 22),
        (fsn - 2, (-3, 7, 2), (0, 42, -12), 28),
        (f1, (-2.9, 7.5, 1.9), (0, 42, -12), 29),
    ])
    B.handheld(c, 0.01, 16)
    return f0, f1


def s28():
    """'Then the loudest laugh I have ever heard!' — the sun explodes with laughter and rises."""
    f0, f1 = K.shot_range("laugh", "laugh")
    ridge_set("dark")
    sun = bored_sun()
    sun.laugh(f0, f1, step=3, bounce=0.07)
    sun.spin_rays(f0, f1, 0.6)
    B.key(sun.root, "location", f0, SUN_LOW)
    B.key(sun.root, "location", f1, (0, 55, 22))
    B.key(sun.root, "rotation_euler", f0, (0, r(-35), 0))
    B.key(sun.root, "rotation_euler", f0 + 24, (0, 0, 0))
    mt = sun.body.data.materials[0].node_tree.nodes["Principled BSDF"]
    for f, v in ((f0, 0.55), (f0 + 10, 2.5), (f1, 3.0)):
        mt.inputs["Emission Strength"].default_value = v
        mt.inputs["Emission Strength"].keyframe_insert("default_value", frame=f)
    lt = B.point_light((0, 30, 0), energy=0, color=(1.0, 0.85, 0.5), radius=10)
    B.key(lt.data, "energy", f0, 2000)
    B.key(lt.data, "energy", f0 + 12, 60000)
    leo, fb = ridge_leo(rot=170)
    leo.face_track(f0, f1, [(f0, "shocked"), (f0 + 20, "happy")])
    leo.pose(f0, arm_l=(-60, 0, 25), arm_r=(-60, 0, -25), torso=(-10, 0, 0))
    expo(f0, 0.0)
    expo(f0 + 12, 0.9)
    expo(f1, 0.6)
    c, t = cam(22)
    B.cam_move(c, t, [
        (f0, (-2.4, -3.4, 2.4), (0, 42, -8), 20),
        (f1, (-3.0, -5.0, 1.6), (0, 55, 18), 20),
    ])
    B.handheld(c, 0.08, 10)
    return f0, f1


def bright_town():
    town = S.build_town("bright")
    sun = S.SunChar("Sun", SUN_SKY, radius=SUN_SKY_R)
    return town, sun


def s29():
    """'It was the brightest day in the history of our town.' — everyone in sunglasses, celebrating."""
    f0, f1 = K.shot_range("brightest", "brightest")
    town, sun = bright_town()
    sun.laugh(f0, f1, step=4, bounce=0.05)
    sun.spin_rays(f0, f1, 0.2)
    folks = []
    for i in range(9):
        c = S.townsfolk(f"cel{i}", (-8 + i * 2.0, 5.4 + (i % 2) * 0.8, 0.16), rot_z=r(rng_.uniform(-20, 20)), seed=300 + i)
        S.sunglasses(c)
        c.face_track(f0, f1, [(f0, "happy")])
        for k, f in enumerate(range(f0 + i % 3 * 3, f1, 14)):
            c.jump(f, 0.4, 12)
        c.pose(f0, arm_l=(-170, 0, -20), arm_r=(-170, 0, 20))
        folks.append(c)
    expo(f0, 0.3)
    expo(f1, 0.05)
    c, t = cam(22)
    B.cam_move(c, t, [
        (f0, (0, -7, 1.2), (0, 6, 2.2), 22),
        (f1, (0, -9, 1.0), (0, 60, 17), 22),
    ])
    B.handheld(c, 0.03, 14)
    return f0, f1


def s30():
    """'And Noodle? He laughed so hard he blew bubbles for an hour.'"""
    f0, f1 = K.shot_range("noodle", "noodle")
    fish_room("day")
    fb = S.fishbowl("bowl", (-0.2, 1.55, 0.8))
    S.fish_swim(fb, f0, f1, amp=0.03)
    S.fish_expr(fb, f0, "surprised")
    fl = T.fw("noodle", "laughed")
    for i, f in enumerate(range(fl, f1, 3)):
        S.fish_expr(fb, f, "laugh", i % 2)
    S.bubbles("bub", (0, 0, 0.45), fl, f1, n=24, parent=fb["root"], spread=0.2, rise=0.45, size=0.05, seed=4)
    expo(f0, 0.2)
    c, t = cam(40)
    B.cam_move(c, t, [
        (f0, (0.3, -0.9, 1.3), (-0.2, 1.55, 1.2), 44),
        (f1, (0.1, -0.2, 1.25), (-0.2, 1.55, 1.22), 52),
    ])
    B.handheld(c, 0.008, 12)
    return f0, f1


def leo_bright(f0, f1, track, rot=-6):
    town, sun = bright_town()
    leo = S.leo_char((0.4, 6.6, 0.16), rot_z=r(rot))
    S.sunglasses(leo)
    leo.face_track(f0, f1, track, talk_env=talk("N", f0, f1))
    return town, sun, leo


def s31():
    """'Turns out, the sun only laughs at bad jokes. Go back to the very first shot. Look at the sun.'"""
    f0, f1 = K.shot_range("clue", "clue")
    town, sun, leo = leo_bright(f0, f1, [(f0, "smug"), (T.fw("clue", "go"), "determined")])
    sun.expr(f0, "happy")
    fg = T.fw("clue", "go")
    leo.pose(fg - 2, arm_r=(-90, 0, 0))
    leo.pose(fg + 26, arm_r=(-90, 0, 0))
    leo.pose(fg + 36, arm_r=(-160, 0, 30))
    leo.talk_gesture(f0, fg - 4, intensity=0.6)
    expo(f0, 0.35)
    c, t = cam(30)
    B.cam_move(c, t, [
        (f0, (1.0, 2.6, 1.95), (0.4, 6.6, 2.0), 32),
        (f1, (0.8, 3.4, 1.95), (0.4, 6.6, 2.05), 36),
    ])
    B.handheld(c, 0.015, 15)
    return f0, f1


def s32():
    """'It's yawning.' — Leo, deadpan, slides sunglasses down."""
    f0, f1 = K.shot_range("yawn", "yawn")
    town, sun, leo = leo_bright(f0, f1, [(f0, "suspicious")])
    sun.expr(f0, "happy")
    expo(f0, 0.35)
    c, t = cam(40)
    B.cam_move(c, t, [
        (f0, (0.7, 4.0, 2.05), (0.4, 6.6, 2.05), 40),
        (f1, (0.65, 4.3, 2.05), (0.4, 6.6, 2.05), 44),
    ])
    return f0, f1


def s33():
    """'So if you want the sun to come up tomorrow, write the worst joke you know in the comments.'"""
    f0, f1 = K.shot_range("tomorrow", "tomorrow")
    town, sun, leo = leo_bright(f0, f1, [(f0, "determined"), (T.fw("tomorrow", "worst"), "smug")])
    sun.expr(f0, "happy")
    fc = T.fw("tomorrow", "comments")
    leo.talk_gesture(f0, fc - 6, intensity=0.8)
    leo.pose(fc - 2, arm_r=(-60, 0, 0), arm_l=(0, 0, 0))
    leo.pose(fc + 4, arm_r=(-20, 0, 0))
    expo(f0, 0.35)
    c, t = cam(30)
    B.cam_move(c, t, [
        (f0, (0.9, 2.8, 2.1), (0.4, 6.6, 2.0), 30),
        (fc, (0.7, 3.4, 2.4), (0.4, 6.6, 1.6), 30),
        (f1, (0.7, 3.5, 2.4), (0.4, 6.6, 1.5), 30),
    ])
    B.handheld(c, 0.015, 15)
    return f0, f1


def s34():
    """'And hurry. It's getting dark again.' — light dims, the sun yawns again behind Leo (loops to the start)."""
    f0, f1 = K.shot_range("hurry", "hurry")
    town, sun, leo = leo_bright(f0, f1, [(f0, "worried"), (T.fw("hurry", "dark") + 4, "shocked")], rot=170)
    fd = T.fw("hurry", "dark")
    sun.expr(f0, "happy")
    sun.expr(fd - 6, "bored")
    sun.yawn(fd + 2, dur=30)
    leo.pose(f0, head=(0, 0, 0))
    leo.pose(fd, head=(-25, 0, 0))
    expo(f0, 0.35)
    expo(fd, 0.1)
    expo(f1, -0.4)
    ld = town.sun_light.data
    B.key(ld, "energy", fd, 3.6)
    B.key(ld, "energy", f1, 1.6)
    sx, sy, sz = SUN_SKY
    c, t = cam(28)
    B.cam_move(c, t, [
        (f0, (0.3, 3.2, 1.6), (0.4, 6.6, 2.4), 28),
        (fd - 2, (0.3, 3.0, 1.5), (0.3, 40, 12), 26),
        (f1, (0.2, 2.6, 1.5), (sx, sy, sz), 34),
    ])
    B.handheld(c, 0.015, 15)
    return f0, f1


SHOTS = {k: v for k, v in globals().items() if k.startswith("s") and k[1:].isdigit()}

if __name__ == "__main__":
    kit.run(SHOTS)
