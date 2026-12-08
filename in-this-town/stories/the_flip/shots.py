"""Shot scripts for 'The Flip'. One shot per narration line (ids match script.py).

blender -b -P shots.py -- <shot> <preview|final|probe|blend> <out_dir> [frames | k/n]
Town coordinates: the coin's top face (the town ground) is z=0 when the coin lies flat; T.root pivots at the coin centre.
Sideways scenes (gravity 'went left') keep the town flat and roll the camera 90 deg so world -X reads as 'down'.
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
rng_ = random.Random(11)
SIDE = 90  # camera roll for sideways scenes


def expo(f, v):
    sc = bpy.context.scene
    sc.view_settings.exposure = v
    sc.keyframe_insert("view_settings.exposure", frame=f)


def cam(lens=24):
    return kit.cam_rig(lens)


FLIPROLL = 1


def attached_cam(town, lens=24):
    c, t = kit.cam_rig(lens)
    # parent relative to the coin's REST pose (flat, heads up): camera keys are then in rest-town coordinates
    # and the camera rides along with the coin. (matrix_basis otherwise holds whatever pose was keyed last.)
    root = town.root
    keep_rot, keep_loc = tuple(root.rotation_euler), tuple(root.location)
    root.rotation_euler = (0, 0, 0)
    root.location = (0, 0, -S.COIN_T / 2)
    B.attach(c, root)
    B.attach(t, root)
    root.rotation_euler, root.location = keep_rot, keep_loc
    B.roll(c, t, 1, 0)
    return c, t


def side_cam(lens=24, f0=1):
    c, t = kit.cam_rig(lens)
    B.roll(c, t, f0, SIDE)
    return c, t


def hug_lamp(ch, f, lamp_side=1):
    ch.pose(f, arm_l=(-95, 0, 25), arm_r=(-95, 0, -25))


def hang(ch, f0, f1, swing=6):
    """Character dangling with feet toward -X (sideways gravity), arms up holding on."""
    ch.root.rotation_euler = (0, r(90), 0)
    ch.root.location.z += 0.45
    ch.blob.hide_render = True
    ch.pose(f0, arm_l=(-175, 0, 10), arm_r=(-175, 0, -10))
    for i, f in enumerate(range(f0, f1, 18)):
        ch.pose(f, leg_l=(swing if i % 2 else -swing, 0, 0), leg_r=(-swing if i % 2 else swing, 0, 0))


# ================================================================== SHOTS
def s01():
    """'In this town, every night at midnight, the whole town flips upside down.'
    Clue: Biscuit calmly pushes a mug off the garden wall. Then the town flips (camera rides along)."""
    f0, f1 = K.shot_range("hook", "hook")
    town = S.build_town("night")
    wall = B.rbox("gwall", (3.0, 0.6, 1.0), (-9.3, 7.9, 0.16), "brick", bevel=0.06, origin="bottom")
    cat = S.make_cat("Biscuit", (-9.75, 8.0, 1.16), rot_z=r(55))
    mug = B.empty("mug", (-9.22, 7.72, 1.16))
    B.cyl("mug_b", 0.14, 0.26, (0, 0, 0), "white", verts=20, parent=mug, material=B.mat("#4FA3E8"))
    B.rbox("mug_h", (0.05, 0.08, 0.14), (0.16, 0, 0.13), "white", bevel=0.02, parent=mug, material=B.mat("#4FA3E8"))
    for o in (wall, cat["root"], mug):
        B.attach(o, town.root)
    fp = f0 + 16
    S.cat_expr(cat, f0, "smug")
    B.key(cat["neck"], "rotation_euler", f0, (0, 0, r(-25)))
    B.key(cat["neck"], "rotation_euler", fp - 8, (0, 0, r(-25)))
    B.key(cat["neck"], "rotation_euler", fp - 3, (r(-15), 0, r(10)))
    S.cat_paw_push(cat, fp, leg=0)
    B.key(mug, "location", fp - 1, (-9.22, 7.72, 1.16))
    B.key(mug, "location", fp + 3, (-9.08, 7.52, 1.2))
    B.key(mug, "location", fp + 12, (-8.85, 7.05, 0.16), interp="LINEAR")
    B.key(mug, "rotation_euler", fp + 3, (0, 0, 0))
    B.key(mug, "rotation_euler", fp + 12, (r(90), 0, r(40)))
    S.cat_expr(cat, fp + 14, "proud")
    # clock strikes twelve
    fm = T.fw("hook", "midnight")
    B.key(town.hand_m, "rotation_euler", f0, (0, r(-6), 0), interp="CONSTANT")
    B.key(town.hand_m, "rotation_euler", fm, (0, 0, 0), interp="CONSTANT")
    B.key(town.hand_h, "rotation_euler", f0, (0, 0, 0))
    # townsfolk hugging lamp posts
    folks = []
    for i, x in enumerate((-16, -4, 8)):
        c = S.townsfolk(f"hug{i}", (x, 5.3, 0.16), rot_z=0, seed=40 + i)
        hug_lamp(c, f0)
        c.face_track(f0, f1, [(f0, "worried"), (fm, "shocked")])
        B.attach(c.root, town.root)
        folks.append(c)
    # loose things that fly off when the town turns over
    for i in range(6):
        p = B.rbox(f"loose{i}", (0.6, 0.6, 0.8), (-12 + i * 3.5, 2.5 + (i % 2), 0.2), rng_.choice(["teal", "orange", "red", "yellow"]), bevel=0.15,
                   origin="bottom")
    ff = T.fw("hook", "flips")
    S.coin_pose(town, f0, 0, lift=0)
    S.coin_pose(town, ff - 2, 0, lift=0)
    S.coin_pose(town, ff + 30, 180, lift=0)
    S.coin_pose(town, f1, 182, lift=0)
    c, t = cam(30)
    B.cam_move(c, t, [
        (f0, (-8.5, 5.5, 1.9), (-9.4, 7.8, 1.45), 30),
        (fp + 12, (-8.3, 5.0, 1.9), (-9.2, 7.6, 1.3), 28),
        (fm - 2, (-6.0, 0.5, 2.2), (-2, 24, 9), 24),
        (ff - 3, (-5.0, -2.0, 2.4), (-3, 20, 5), 22),
        (ff + 16, (-38, -72, 34), (0, 0, -3), 24),
        (f1, (-40, -75, 35), (0, 0, -3), 24),
    ])
    expo(f0, 0.0)
    expo(ff, 0.0)
    expo(ff + 14, 0.7)
    B.handheld(c, 0.02, 18)
    return f0, f1


def s02():
    """'See that guy? He forgot to tie down his couch. It's in space now.'"""
    f0, f1 = K.shot_range("guy", "guy")
    town = S.build_town("night")
    guy = S.townsfolk("couchguy", (21, 6.8, 0.16), rot_z=r(170), seed=52)
    guy.face_track(f0, f1, [(f0, "worried"), (T.fw("guy", "space"), "shocked")])
    guy.pose(f0, head=(-35, 0, 0))
    fc = T.fw("guy", "couch")
    guy.pose(fc, head=(-35, 0, 0), arm_r=(-150, 0, 10))
    guy.pose(fc + 10, head=(-40, 0, 0), arm_r=(-140, 0, 10))
    couch = S.couch("couch", (22.5, 16, 9))
    B.key(couch, "location", f0, (22.5, 16, 9))
    B.key(couch, "location", f1, (24, 24, 19), interp="LINEAR")
    B.key(couch, "rotation_euler", f0, (r(10), r(20), 0))
    B.key(couch, "rotation_euler", f1, (r(70), r(-40), r(60)), interp="LINEAR")
    B.point_light((21, 12, 14), energy=1500, color=(0.8, 0.85, 1.0), radius=2)
    c, t = cam(24)
    B.cam_move(c, t, [
        (f0, (19.6, 2.8, 1.4), (21, 6.8, 2.2), 26),
        (fc - 2, (19.8, 3.2, 1.3), (21.5, 12, 6), 24),
        (fc + 8, (20.2, 3.6, 1.0), (22.8, 18, 11.5), 26),
        (f1, (20.2, 3.8, 1.0), (24, 24, 19), 28),
    ])
    B.handheld(c, 0.02, 16)
    return f0, f1


def s03():
    """'My name is Sam, and I have survived four thousand flips.'"""
    f0, f1 = K.shot_range("sam", "sam")
    town = S.build_town("day")
    sam = S.sam_char((-12.0, 6.8, 0.16), rot_z=r(-8))
    sam.face_track(f0, f1, [(f0, "happy"), (T.fw("sam", "survived"), "proud")], talk_env=talk("N", f0, f1))
    sam.wave(f0, f0 + 28)
    sam.pose(T.fw("sam", "four"), arm_r=(0, 0, 0), arm_l=(0, 0, 0))
    sam.pose(T.fw("sam", "four") + 6, arm_r=(-20, 0, 60), arm_l=(-20, 0, -60))
    sam.idle(f0, f1)
    # tally marks scratched on the house wall
    for i in range(14):
        B.rbox("tally", (0.05, 0.03, 0.42), (-14.3 + (i % 7) * 0.16 + (0.6 if i >= 7 else 0), 8.77, 1.2), "black", bevel=0, rot=(0, r(10), 0))
    c, t = cam(30)
    B.cam_move(c, t, [
        (f0, (-10.6, 0.0, 1.6), (-12.2, 6.8, 1.9), 26),
        (f1, (-11.2, 2.6, 1.9), (-12.1, 6.8, 2.05), 32),
    ])
    B.handheld(c, 0.02, 18)
    return f0, f1


def upside_room(state="day"):
    """Sam's bedroom (box room) — used for ceiling gag."""
    B.sky_world(top="#2C7BEA", horizon="#B9E2FF", bottom="#DDF1FF", strength=1.0, light=0.45)
    R = B.empty("room", (0, 0, 0))
    B.rbox("rfl", (8, 8, 0.2), (0, 0, -0.2), "#C9A27A", bevel=0.02, origin="bottom", parent=R)
    B.rbox("rcl", (8, 8, 0.2), (0, 0, 5.0), "#F2E6D8", bevel=0.02, origin="bottom", parent=R)
    B.rbox("rbk", (8, 0.2, 5.2), (0, 3.0, 0), "#B9D7F2", bevel=0.02, origin="bottom", parent=R)
    B.rbox("rlw", (0.2, 8, 5.2), (-3.4, 0, 0), "#B9D7F2", bevel=0.02, origin="bottom", parent=R)
    B.rbox("rwin", (2.0, 0.1, 1.6), (1.4, 2.88, 2.6), "white", bevel=0.02, material=B.mat("#CFEFFF", emit=1.0), parent=R)
    bed = S.bed_with_seatbelt("bed", (-2.0, 1.2, 0.0))
    B.rbox("poster", (1.2, 0.05, 1.6), (-1.0, 2.88, 2.8), "#FFD23F", bevel=0.02, parent=R)
    B.text_obj("poster_t", "HOLD\nON", size=0.32, loc=(-1.0, 2.84, 2.85), rot=(r(90), 0, 0), color="#E63946", extrude=0.01, parent=R)
    B.point_light((0, -1.5, 4.2), energy=500, color=(1.0, 0.95, 0.88), radius=1.2, kind="AREA").rotation_euler = (r(20), 0, 0)
    return R


def s04():
    """'I've only fallen off the ceiling twice.'"""
    f0, f1 = K.shot_range("sam2", "sam2")
    upside_room()
    sam = S.sam_char((0.4, 0.6, 5.0), rot_z=r(180), helmet=True)
    sam.root.rotation_euler = (r(180), 0, r(180))
    sam.blob.hide_render = True
    ft = T.fw("sam2", "twice")
    sam.face_track(f0, f1, [(f0, "smug"), (ft - 2, "shocked"), (ft + 10, "worried")])
    sam.pose(f0, arm_r=(-10, 0, 30), arm_l=(-10, 0, -30))
    B.key(sam.root, "location", ft - 2, (0.4, 0.6, 5.0))
    B.key(sam.root, "location", ft + 8, (0.4, 0.6, 0.6), interp="LINEAR")
    B.key(sam.root, "rotation_euler", ft - 2, (r(180), 0, r(180)))
    B.key(sam.root, "rotation_euler", ft + 8, (r(270), 0, r(180)))
    B.key(sam.root, "location", ft + 9, (0.4, 0.4, 0.4))
    c, t = cam(24)
    B.cam_move(c, t, [
        (f0, (1.0, -3.4, 2.6), (0.4, 0.6, 3.6), 24),
        (ft - 2, (1.0, -3.2, 2.6), (0.4, 0.6, 3.4), 24),
        (ft + 8, (1.0, -3.0, 2.0), (0.4, 0.6, 0.6), 24),
        (f1, (1.0, -3.0, 2.0), (0.4, 0.6, 0.6), 24),
    ])
    B.handheld(c, 0.02, 16)
    expo(f0, 0.1)
    return f0, f1


def s05():
    """'Here's how it works. At eleven fifty-nine, everybody grabs something.'"""
    f0, f1 = K.shot_range("rules", "rules")
    town = S.build_town("night")
    B.key(town.hand_m, "rotation_euler", f0, (0, r(-6), 0), interp="CONSTANT")
    B.key(town.hand_h, "rotation_euler", f0, (0, 0, 0))
    fg = T.fw("rules", "grabs")
    folks = []
    for i, x in enumerate((-16, -4, 8, 20)):
        c = S.townsfolk(f"gr{i}", (x + 1.2, 5.3, 0.16), rot_z=r(-80), seed=60 + i)
        c.walk(fg - 12, fg, [(fg - 12, (x + 2.4, 5.3, 0.16)), (fg, (x + 0.55, 5.0, 0.16))])
        c.face_track(f0, f1, [(f0, "worried")])
        c.pose(fg + 2, arm_l=(-95, 0, 25), arm_r=(-95, 0, -25))
        folks.append(c)
    g2 = S.townsfolk("treehug", (-6.5, 6.0, 0.16), rot_z=r(170), seed=71)
    g2.pose(fg, arm_l=(-95, 0, 25), arm_r=(-95, 0, -25))
    c, t = cam(40)
    B.cam_move(c, t, [
        (f0, (0.5, 14.0, 10.4), (0, 21.8, 10.8), 40),
        (fg - 10, (0.5, 15.0, 10.4), (0, 21.8, 10.8), 44),
        (fg - 4, (-2.0, -6, 2.4), (-2, 5.3, 1.8), 24),
        (f1, (-1.0, -5, 2.3), (-1, 5.3, 1.8), 24),
    ])
    B.handheld(c, 0.02, 16)
    return f0, f1


def s06():
    """'Rich people have houses on both sides of the ground, so they never have to move.'"""
    f0, f1 = K.shot_range("rich", "rich")
    town = S.build_town("day")
    top = B.Tower("topmansion", (18, -20, 0.16), floors=2, w=7, d=6, wall="#F7F0E1", roof="gold", trim="gold")
    rich = S.townsfolk("richtop", (18, -16.2, 0.16), rot_z=0, seed=80)
    rich.wave(f0, f0 + 30)
    rich.face_track(f0, f1, [(f0, "proud")])
    rich2 = S.townsfolk("richbot", (18, -16.2, -4.16), rot_z=0, seed=80)
    rich2.root.rotation_euler = (r(180), 0, r(180))
    rich2.face_track(f0, f1, [(f0, "proud")])
    rich2.wave(T.fw("rich", "both"), T.fw("rich", "both") + 30, arm="l")
    fb = T.fw("rich", "both")
    B.point_light((18, -14, -7), energy=350, color=(1.0, 0.95, 0.85), radius=3)
    for nm in [o.name for o in bpy.data.objects if o.name.startswith("hs2")]:
        bpy.data.objects[nm].hide_render = True
    c, t = cam(26)
    B.cam_move(c, t, [
        (f0, (18.5, -8.0, 2.4), (18, -17, 3.0), 26),
        (fb - 4, (18.5, -9.0, 1.2), (18, -17, 0.5), 26),
        (fb + 8, (18.5, -9.5, -5.4), (18, -17, -6.0), 26),
        (f1, (18.5, -9.8, -5.6), (18, -17, -6.3), 26),
    ])
    B.roll(c, t, f0, 0)
    B.roll(c, t, fb - 2, 0)
    B.roll(c, t, fb + 10, 180)
    B.handheld(c, 0.02, 16)
    return f0, f1


def s07():
    """'Normal people have seatbelts on their beds.'"""
    f0, f1 = K.shot_range("normal", "normal")
    B.sky_world(top="#0B1235", horizon="#26306B", bottom="#1A2050", strength=1.0, light=0.3)
    room = B.empty("broom", (0, 0, 2.5))
    parts = [B.rbox("bfl", (6, 6, 0.2), (0, 0, -2.7), "#6B4FA8", bevel=0.02),
             B.rbox("bbk", (6, 0.2, 5.0), (0, 3.0, 0), "#F2D7A6", bevel=0.02),
             B.rbox("bcl", (6, 6, 0.2), (0, 0, 2.6), "#2B1C5C", bevel=0.02)]
    bed = S.bed_with_seatbelt("bed", (0, 0.8, -2.6))
    sleeper = S.townsfolk("sleeper", (0, 0.7, -1.55), rot_z=0, seed=90)
    sleeper.root.rotation_euler = (r(-90), 0, 0)
    sleeper.blob.hide_render = True
    sleeper.face_track(f0, f1, [(f0, "neutral")], blink=False)
    sleeper.expr(f0, "happy", 2)
    pil = B.rbox("pillow2", (1.2, 0.6, 0.25), (0, 2.0, -1.65), "white", bevel=0.1)
    for o in parts + [bed, sleeper.root]:
        B.attach(o, room)
    fbt = T.fw("normal", "seatbelts")
    B.key(room, "rotation_euler", fbt - 4, (0, 0, 0))
    B.key(room, "rotation_euler", fbt + 14, (0, r(180), 0))
    B.key(pil, "location", fbt + 2, (0, 2.0, -1.65))
    B.key(pil, "location", fbt + 16, (0.3, 2.0, -6), interp="LINEAR")
    B.point_light((0, -3, 2.5), energy=900, color=(0.85, 0.88, 1.0), radius=1.5)
    B.attach(B.point_light((0.5, -1.0, 4.0), energy=500, color=(1.0, 0.92, 0.8), radius=1.0), room)
    c, t = cam(24)
    B.cam_move(c, t, [
        (f0, (1.8, -3.4, 2.7), (0, 0.8, 1.0), 24),
        (f1, (1.6, -3.8, 2.6), (0, 0.8, 2.5), 22),
    ])
    B.handheld(c, 0.015, 18)
    return f0, f1


def s08():
    """'My grandma sleeps in a hammock. She hasn't noticed in sixty years.'"""
    f0, f1 = K.shot_range("grandma", "grandma")
    town = S.build_town("day")
    hx, hy = S.HAMMOCK
    piv = B.empty("hm_piv", (hx, hy, 2.0))
    ham = S.hammock("ham", (0, 0, -0.3), parent=piv)
    g = S.grandma_char((0, 0, 0), rot_z=0)
    g.root.parent = piv
    g.root.location = (-1.25, 0.0, 0.05)
    g.root.rotation_euler = (0, r(90), 0)
    g.blob.hide_render = True
    g.face_track(f0, f1, [(f0, "happy")], blink=False)
    g.expr(f0, "happy", 2)
    zz = B.text_obj("gz", "z z z", size=0.4, loc=(hx + 0.5, hy - 0.6, 3.0), rot=(r(90), 0, 0), color="white", emit=1.0, font="Fredoka.ttf")
    fn = T.fw("grandma", "noticed")
    B.key(piv, "rotation_euler", f0, (0, 0, 0))
    B.key(piv, "rotation_euler", fn - 4, (0, 0, 0))
    B.key(piv, "rotation_euler", f1, (r(720), 0, 0))
    c, t = cam(28)
    B.cam_move(c, t, [
        (f0, (hx + 1.5, hy - 5.0, 2.4), (hx, hy, 1.8), 28),
        (f1, (hx + 0.8, hy - 4.2, 2.3), (hx, hy, 1.9), 30),
    ])
    B.handheld(c, 0.02, 16)
    return f0, f1


def s09():
    """'And my cat, Biscuit, always lands on her feet.'"""
    f0, f1 = K.shot_range("cat", "cat")
    town = S.build_town("day")
    cat = S.make_cat("Biscuit", (-12, 4.0, 6.0), rot_z=r(-10), scale=1.2)
    S.cat_expr(cat, f0, "smug")
    fl = T.fw("cat", "lands")
    B.key(cat["root"], "location", f0, (-12, 4.0, 7.0))
    B.key(cat["root"], "location", fl, (-12, 4.0, 0.16), interp="LINEAR")
    B.key(cat["root"], "location", fl + 3, (-12, 4.0, 0.25))
    B.key(cat["root"], "location", fl + 6, (-12, 4.0, 0.16))
    B.key(cat["root"], "rotation_euler", f0, (r(180), r(30), r(-10)))
    B.key(cat["root"], "rotation_euler", fl - 4, (0, 0, r(-10)))
    B.key(cat["root"], "scale", fl, (1.3, 1.3, 0.95))
    B.key(cat["root"], "scale", fl + 4, (1.2, 1.2, 1.2))
    S.cat_expr(cat, fl + 4, "proud")
    c, t = cam(28)
    B.cam_move(c, t, [
        (f0, (-10.8, 0.5, 1.0), (-12, 4.0, 4.5), 24),
        (fl, (-11.0, 1.5, 0.7), (-12, 4.0, 0.8), 28),
        (f1, (-11.2, 2.0, 0.65), (-12, 4.0, 0.8), 32),
    ])
    B.handheld(c, 0.02, 14)
    return f0, f1


def s10():
    """'She's the only one who has never been surprised. Not once.' — chaos flies past behind a calm cat."""
    f0, f1 = K.shot_range("cat2", "cat2")
    town = S.build_town("day")
    cat = S.make_cat("Biscuit", (-12, 4.0, 0.16), rot_z=r(-10), scale=1.2)
    S.cat_expr(cat, f0, "bored")
    S.cat_expr(cat, T.fw("cat2", "not"), "smug")
    B.key(cat["neck"], "rotation_euler", f0, (0, 0, 0))
    B.key(cat["neck"], "rotation_euler", f0 + 20, (r(10), 0, r(8)))
    sam = S.sam_char((-14.5, 7.0, 0.16), rot_z=r(-20))
    sam.face_track(f0, f1, [(f0, "shocked")])
    hang(sam, f0, f1)
    for i in range(5):
        o = B.rbox(f"fly{i}", (0.8, 0.8, 0.8), (0, 0, 0), rng_.choice(["red", "teal", "yellow", "orange"]), bevel=0.2)
        st = f0 + i * 9
        B.key(o, "location", st, (-6, 9 + i * 0.5, 3 + i))
        B.key(o, "location", st + 24, (-22, 9 + i * 0.5, 2 + i), interp="LINEAR")
        B.key(o, "rotation_euler", st + 24, (r(200), r(90), 0), interp="LINEAR")
    c, t = cam(34)
    B.cam_move(c, t, [
        (f0, (-11.0, 1.2, 1.1), (-12.1, 4.0, 1.0), 34),
        (f1, (-11.3, 2.0, 1.05), (-12.1, 4.0, 1.0), 40),
    ])
    return f0, f1


def s11():
    """'Nobody knows why it happens. The scientists have one theory: the town hates us.' — a busy little lab; the theory
    is chalked up word by word; a tiny coin spins on the desk (the answer, hiding in plain sight)."""
    f0, f1 = K.shot_range("why", "why")
    B.sky_world(top="#2C7BEA", horizon="#B9E2FF", bottom="#DDF1FF", strength=1.0, light=0.5)
    B.rbox("labfl", (20, 20, 0.2), (0, 0, -0.2), "#D9D9E0", bevel=0, origin="bottom", material=B.tex_mat("pavers", "#D9D9E0"))
    B.rbox("labwall", (20, 0.3, 6), (0, 3.5, 0), "#BFE3E0", bevel=0, origin="bottom", material=B.tex_mat("plaster", "#BFE3E0"))
    fth, ftw, fha = T.fw("why", "theory"), T.fw("why", "town"), T.fw("why", "hates")
    S.chalkboard((0, 3.3, 2.6), "THEORY:\nthe town\nhates us  :(", lines_at=[fth - 2, ftw - 2, fha])
    # side whiteboard full of scribbles + a shelf of beakers
    wb = B.rbox("wb", (2.4, 0.12, 1.6), (-4.2, 3.28, 2.4), "white", bevel=0.03)
    rng = random.Random(4)
    for k in range(9):
        B.rbox("scrib", (rng.uniform(0.4, 1.6), 0.02, 0.06), (-4.2 + rng.uniform(-0.5, 0.5), 3.2, 2.0 + k * 0.1), "#2F6FD6", bevel=0)
    for k in range(5):
        B.cyl("beaker", 0.14, 0.4, (3.4 + k * 0.35, 3.15, 1.62), ["#7FE0FF", "#FF6B6B", "#8BE06C", "#FFD447", "#C9B3F2"][k], verts=12,
              material=B.mat(["#7FE0FF", "#FF6B6B", "#8BE06C", "#FFD447", "#C9B3F2"][k], rough=0.1, emit=0.3))
    B.rbox("shelf", (2.2, 0.4, 0.08), (4.1, 3.2, 1.58), "wood", bevel=0.02)
    # lab desk with a spinning coin
    B.rbox("desk", (2.6, 1.2, 0.08), (2.2, 0.2, 0.95), "wood", bevel=0.03)
    for dx in (-1.2, 1.2):
        for dy in (-0.5, 0.5):
            B.rbox("dleg", (0.08, 0.08, 0.95), (2.2 + dx, 0.2 + dy, 0), "black", bevel=0.01, origin="bottom")
    coin = B.cyl("tinycoin", 0.16, 0.03, (2.0, 0.0, 1.17), "silver", verts=32, origin="center",
                 material=B.mat("#D9DEE6", rough=0.2, metal=0.9))
    for f in range(f0, f1 + 1, 2):
        B.key(coin, "rotation_euler", f, (r(80), 0, r((f - f0) * 37)), interp="LINEAR")
    sci = []
    spec = [(-1.6, 1.0, -20, "#E3E3E8", "bald"), (1.6, 1.0, 20, "#2B1B12", "bun"), (-3.4, 0.4, -35, "#C0602A", "short"), (4.3, 1.4, 30, "#E0B050", "short")]
    for i, (x, y, rz, hair, hs) in enumerate(spec):
        c = B.Char(f"sci{i}", shirt="white", pants="#30333C", hair=hair, hair_style=hs, loc=(x, y, 0), rot_z=r(rz), extra="glasses")
        c.face_track(f0, f1, [(f0, "suspicious" if i % 2 else "determined"), (fha, "worried")])
        for k, f in enumerate(range(fha, f1, 10)):
            c.pose(f, head=(12 if (k + i) % 2 else -4, 0, 0))
        if i >= 2:  # clipboards
            cb = B.rbox("clip", (0.42, 0.04, 0.55), (0, -0.2, -0.75), "#B9773E", bevel=0.02, parent=c.arm_r)
            B.rbox("paper", (0.36, 0.02, 0.45), (0, -0.03, 0), "white", bevel=0.0, parent=cb)
            c.pose(f0, arm_r=(-70, 0, -10))
            c.pose(fha, arm_r=(-70, 0, -10))
            c.pose(fha + 8, arm_r=(-30, 0, -10))
        sci.append(c)
    sci[0].pose(f0, arm_r=(0, 0, 0))
    sci[0].pose(fth - 6, arm_r=(-130, 0, -35))
    for k, f in enumerate(range(fth - 2, fha + 10, 5)):  # scribbling
        sci[0].pose(f, arm_r=(-130 + (8 if k % 2 else -8), 0, -35 + (6 if k % 2 else -6)))
    sci[0].pose(fha + 14, arm_r=(-20, 0, 0))
    B.point_light((0, -3, 4.5), energy=700, color=(1, 0.97, 0.92), radius=2, kind="AREA").rotation_euler = (r(45), 0, 0)
    c, t = cam(28)
    B.cam_move(c, t, [
        (f0, (2.6, -3.9, 2.1), (1.4, 0.8, 1.35), 30),
        (fth - 8, (1.4, -5.6, 2.3), (0, 2.5, 2.2), 26),
        (ftw - 4, (0.2, -3.8, 2.5), (0, 3.3, 2.5), 30),
        (f1, (0.1, -2.9, 2.6), (0, 3.3, 2.5), 32),
    ])
    B.handheld(c, 0.015, 18)
    return f0, f1


def s12():
    """'But last Tuesday, at midnight, the town started to flip...'"""
    f0, f1 = K.shot_range("tuesday", "tuesday")
    town = S.build_town("night")
    B.key(town.hand_m, "rotation_euler", f0, (0, r(-6), 0), interp="CONSTANT")
    fm = T.fw("tuesday", "midnight")
    B.key(town.hand_m, "rotation_euler", fm, (0, 0, 0), interp="CONSTANT")
    ffl = T.fw("tuesday", "flip")
    S.coin_pose(town, f0, 0, lift=0)
    S.coin_pose(town, ffl - 6, 0, lift=0)
    S.coin_pose(town, f1, 55, lift=0)
    c, t = attached_cam(town, 28)
    B.cam_move(c, t, [
        (f0, (0.5, 12.0, 4.0), (0, 21.8, 10.4), 30),
        (fm + 6, (0.4, 13.0, 4.0), (0, 21.8, 10.6), 34),
        (ffl - 4, (8, -12, 6), (0, 10, 3), 22),
        (f1, (9, -13, 6), (0, 10, 3), 22),
    ])
    # counter-roll so the viewer SEES the town tip over (camera rides with the coin)
    B.roll(c, t, ffl - 6, 0)
    B.roll(c, t, f1, FLIPROLL * 55)
    B.handheld(c, 0.03, 14)
    return f0, f1


def s13():
    """'and stopped. Halfway. Sideways.' — the coin jolts to a halt at 90 degrees."""
    f0, f1 = K.shot_range("stopped", "stopped")
    town = S.build_town("night")
    fst = f0 + 4
    S.coin_pose(town, f0, 55, lift=0)
    S.coin_pose(town, fst, 92, lift=0)
    S.coin_pose(town, fst + 4, 88, lift=0)
    S.coin_pose(town, fst + 8, 90, lift=0)
    c, t = attached_cam(town, 22)
    B.cam_move(c, t, [
        (f0, (9, -13, 6), (0, 10, 3), 22),
        (f1, (9.5, -14, 6.2), (0, 10, 3), 22),
    ])
    for f, a in ((f0, 55), (fst, 92), (fst + 4, 88), (fst + 8, 90)):
        B.roll(c, t, f, FLIPROLL * a)
    B.handheld(c, 0.06, 10)
    return f0, f1


def sideways_town(state="day"):
    town = S.build_town(state)
    return town


def s14():
    """'Gravity went left.' — camera tips 90 degrees; loose things slide to the new 'down' (-X)."""
    f0, f1 = K.shot_range("left", "left")
    town = sideways_town("night")
    for x in (-4, 8):
        B.point_light((x, -2, 6), energy=500, color=(0.75, 0.8, 1.0), radius=2)
    fl = T.fw("left", "left")
    things = []
    for i, (x, y) in enumerate(((-2, -2.5), (2, 2.5), (5, -3.0), (-5, 3.0))):
        o = B.rbox(f"bin{i}", (0.7, 0.7, 0.9), (x, y, 0.06), rng_.choice(["teal", "orange", "red", "#3A86FF"]), bevel=0.15, origin="bottom")
        B.key(o, "location", fl - 2, (x, y, 0.06))
        B.key(o, "location", f1, (x - 14, y, 0.06), interp="LINEAR")
        B.key(o, "rotation_euler", f1, (0, r(-200), 0), interp="LINEAR")
    folks = []
    for i, x in enumerate((-4, 8)):
        ch = S.townsfolk(f"lh{i}", (x + 0.55, 5.0, 0.16), rot_z=r(-80), seed=100 + i)
        ch.face_track(f0, f1, [(f0, "worried"), (fl, "shocked")])
        ch.pose(f0, arm_l=(-95, 0, 25), arm_r=(-95, 0, -25))
    c, t = cam(24)
    B.cam_move(c, t, [
        (f0, (2, -12, 2.4), (2, 5, 2.4), 24),
        (f1, (2, -12.5, 2.4), (2, 5, 2.4), 24),
    ])
    # continues s13: the view is already sideways; a jolt when gravity "goes left"
    B.roll(c, t, f0, SIDE)
    B.roll(c, t, fl - 2, SIDE)
    B.roll(c, t, fl + 3, SIDE + 7)
    B.roll(c, t, fl + 9, SIDE)
    B.handheld(c, 0.03, 12)
    return f0, f1


def s15():
    """'Cars slid into the lake. The bakery slid into the bank. The mayor's toupee slid into the next town.'"""
    f0, f1 = K.shot_range("slide", "slide")
    town = sideways_town()
    fbk = T.fw("slide", "bakery")
    fmy = T.fw("slide", "mayor's")
    lx, ly = S.LAKE
    for i in range(3):
        cr = B.car(f"scar{i}", (lx + 16 + i * 4.5, ly - 2 + i * 1.6, 0.06), ["red", "yellow", "teal"][i], rot_z=r(90))
        B.key(cr, "location", f0 + i * 4, (lx + 16 + i * 4.5, ly - 2 + i * 1.6, 0.06))
        B.key(cr, "location", f0 + 26 + i * 4, (lx + 1 + i * 1.5, ly - 2 + i * 1.6, -0.6), interp="LINEAR")
        B.key(cr, "rotation_euler", f0 + 26 + i * 4, (0, r(-25), r(90)))
    bx, by = S.BAKERY
    B.key(town.bakery.root, "location", fbk - 2, (bx, by, 0.16))
    B.key(town.bakery.root, "location", fbk + 12, (bx - 5.4, by, 0.16), interp="LINEAR")
    B.key(town.bakery.root, "rotation_euler", fbk + 12, (0, r(-8), r(180)))
    may, tp = S.mayor_char((-22, 5.4, 0.16), rot_z=r(-80))
    hang(may, f0, f1)
    may.face_track(f0, f1, [(f0, "worried"), (fmy + 8, "shocked")])
    tp.hide_render = True
    fly = B.rbox("toupee_fly", (0.74, 0.16, 0.62), (0, 0, 0), "#5A3A22", bevel=0.07)
    B.key(fly, "location", f0, (-22 + 2.45, 5.4, 0.61))
    B.key(fly, "location", fmy + 4, (-22 + 2.45, 5.4, 0.61))
    B.key(fly, "location", f1, (-70, 5.4, 3.0), interp="LINEAR")
    B.key(fly, "rotation_euler", f1, (r(300), r(200), 0), interp="LINEAR")
    c, t = cam(24)
    B.cam_move(c, t, [
        (f0, (lx + 12, ly - 20, 10), (lx + 8, ly, 0.5), 24),
        (fbk - 4, (bx - 3, by - 16, 3), (bx - 3, by, 2), 24),
        (fmy - 2, (-22, -6, 2.2), (-22.5, 5.4, 1.6), 26),
        (f1, (-26, -6, 2.2), (-28, 5.4, 1.6), 24),
    ], interp="CONSTANT")
    B.roll(c, t, f0, SIDE)
    B.handheld(c, 0.03, 12)
    return f0, f1


def mayor_side(f0, f1):
    town = sideways_town()
    B.lamp("mlamp", (-15.4, 4.6, 0.16))
    may, tp = S.mayor_char((-17.0, 4.6, 0.16), rot_z=r(-90))
    tp.hide_render = True
    hang(may, f0, f1, swing=4)
    for i, x in enumerate((-10, -4)):
        ch = S.townsfolk(f"ml{i}", (x - 1.6, 5.0, 0.16), rot_z=r(-90), seed=110 + i)
        hang(ch, f0, f1)
        ch.face_track(f0, f1, [(f0, "worried")])
    return town, may


def s16():
    """'So the mayor made an announcement.'"""
    f0, f1 = K.shot_range("mayor", "mayor")
    town, may = mayor_side(f0, f1)
    may.face_track(f0, f1, [(f0, "determined")])
    c, t = cam(24)
    B.cam_move(c, t, [
        (f0, (-12, -6, 2.0), (-14, 5, 2.0), 24),
        (f1, (-13, -5, 2.0), (-15.5, 5, 2.0), 26),
    ])
    B.roll(c, t, f0, SIDE)
    B.handheld(c, 0.02, 16)
    return f0, f1


def s17():
    """MAYOR: 'Whoever fixes the town, gets a lifetime supply of seatbelts!'"""
    f0, f1 = K.shot_range("mayor_line", "mayor_line")
    town, may = mayor_side(f0, f1)
    may.face_track(f0, f1, [(f0, "determined"), (T.fw("mayor_line", "seatbelts"), "proud")], talk_env=talk("MAYOR", f0, f1))
    c, t = cam(32)
    # mayor hangs with feet toward -X: his head is at about x = -17 + 1.9
    B.cam_move(c, t, [
        (f0, (-15.2, 1.4, 0.7), (-15.1, 4.6, 0.75), 32),
        (f1, (-15.2, 2.0, 0.7), (-15.1, 4.6, 0.75), 36),
    ])
    B.roll(c, t, f0, SIDE)
    B.handheld(c, 0.015, 16)
    return f0, f1


def s18():
    """'People pushed. People pulled. Someone tried a really big magnet.'"""
    f0, f1 = K.shot_range("tried", "tried")
    town = sideways_town()
    fpl = T.fw("tried", "pulled")
    fmg = T.fw("tried", "magnet")
    pushers = []
    for i in range(3):
        ch = S.townsfolk(f"push{i}", (-31.5 + i * 1.2, 7.4, 0.16), rot_z=r(180), seed=120 + i)
        ch.pose(f0, arm_l=(-90, 0, 0), arm_r=(-90, 0, 0), torso=(-15, 0, 0))
        ch.face_track(f0, f1, [(f0, "determined")])
        for k, f in enumerate(range(f0, fpl, 6)):
            ch.pose(f, torso=(-18 if k % 2 else -10, 0, 0))
    pullers = []
    rope = B.cyl("rope", 0.06, 9, (0, 0, 0), "#C9A27A", verts=8, rot=(r(90), 0, 0), origin="center")
    rope.location = (0, 16.5, 1.4)
    for i in range(3):
        ch = S.townsfolk(f"pull{i}", (0.0, 13.5 + i * 1.3, 0.16), rot_z=r(180), seed=130 + i)
        ch.pose(f0, arm_l=(-80, 0, 10), arm_r=(-80, 0, -10), torso=(18, 0, 0))
        ch.face_track(f0, f1, [(f0, "determined")])
    mg = S.magnet((8, 16, 0.16), rot=(0, 0, 0))
    B.key(mg, "scale", f0, (0.01,) * 3, interp="CONSTANT")
    B.key(mg, "scale", fmg - 2, (0.01,) * 3)
    B.key(mg, "scale", fmg + 6, (1.15,) * 3)
    B.key(mg, "scale", fmg + 10, (1,) * 3)
    for i, x in enumerate((6.6, 9.4)):
        ch = S.townsfolk(f"mag{i}", (x, 14.6, 0.16), rot_z=r(0), seed=140 + i)
        ch.pose(fmg, arm_l=(-120, 0, 0), arm_r=(-120, 0, 0))
        ch.face_track(f0, f1, [(f0, "proud")])
    c, t = cam(26)
    B.cam_move(c, t, [
        (f0, (-29.5, 0.0, 2.0), (-30.3, 9.0, 1.8), 26),
        (fpl - 2, (-29.5, 0.0, 2.0), (-30.3, 9.0, 1.8), 26),
        (fpl, (0.0, 5.0, 2.6), (0.0, 15.0, 1.6), 26),
        (fmg - 3, (0.0, 5.0, 2.6), (0.0, 15.0, 1.6), 26),
        (fmg - 2, (8.0, 6.0, 2.4), (8.0, 15.5, 2.0), 24),
        (f1, (8.0, 5.5, 2.4), (8.0, 15.5, 2.2), 24),
    ], interp="CONSTANT")
    B.roll(c, t, f0, SIDE)
    B.handheld(c, 0.025, 14)
    return f0, f1


def s19():
    """'Nothing moved.'"""
    f0, f1 = K.shot_range("nothing", "nothing")
    town = sideways_town()
    c, t = cam(22)
    B.cam_move(c, t, [
        (f0, (0, -40, 20), (0, 5, 0), 22),
        (f1, (0, -41, 20), (0, 5, 0), 22),
    ])
    B.roll(c, t, f0, SIDE)
    return f0, f1


def s20():
    """'Except Biscuit. She walked straight down the street, like nothing was wrong.' — she strolls up the vertical street."""
    f0, f1 = K.shot_range("biscuit", "biscuit")
    town = sideways_town()
    cat = S.make_cat("Biscuit", (-6, -1.0, 0.06), rot_z=r(-90), scale=1.2)
    S.cat_walk(cat, f0, f1, [(f0, (-6, -1.0, 0.06)), (f1, (6, -1.0, 0.06))])
    S.cat_expr(cat, f0, "smug")
    S.cat_expr(cat, T.fw("biscuit", "nothing"), "proud")
    folks = []
    for i, x in enumerate((-4, 8)):
        ch = S.townsfolk(f"bw{i}", (x - 1.6, 4.6, 0.16), rot_z=r(-90), seed=150 + i)
        hang(ch, f0, f1)
        ch.face_track(f0, f1, [(f0, "shocked")])
    c, t = cam(24)
    B.cam_move(c, t, [
        (f0, (-4, -8, 1.4), (-6, -1, 0.8), 26),
        (f1, (8, -8, 1.4), (6, -1, 0.8), 26),
    ])
    B.roll(c, t, f0, SIDE)
    B.handheld(c, 0.02, 16)
    return f0, f1


def s21():
    """'So I followed her. All the way to the edge of town.' — Sam climbs the street (toward +X = up)."""
    f0, f1 = K.shot_range("follow", "follow")
    town = sideways_town()
    sam = S.sam_char((20, 4.4, 0.16), rot_z=r(90))
    sam.root.rotation_euler = (0, r(90), r(-90))
    sam.blob.hide_render = True
    sam.face_track(f0, f1, [(f0, "determined")])
    for i, f in enumerate(range(f0, f1, 10)):
        sam.pose(f, arm_l=(-170 if i % 2 else -120, 0, 10), arm_r=(-120 if i % 2 else -170, 0, -10),
                 leg_l=(-30 if i % 2 else 10, 0, 0), leg_r=(10 if i % 2 else -30, 0, 0))
    B.key(sam.root, "location", f0, (22, 4.4, 0.4))
    B.key(sam.root, "location", f1, (34, 4.4, 0.4), interp="LINEAR")
    cat = S.make_cat("Biscuit", (38, -1.0, 0.06), rot_z=r(-90), scale=1.2)
    S.cat_walk(cat, f0, f1, [(f0, (36, -1.0, 0.06)), (f1, (40.5, -1.0, 0.06))])
    c, t = cam(24)
    B.cam_move(c, t, [
        (f0, (26, -10, 2.0), (28, 3, 1.0), 22),
        (f1, (36, -10, 2.0), (38, 3, 1.0), 22),
    ])
    B.roll(c, t, f0, SIDE)
    B.handheld(c, 0.02, 16)
    return f0, f1


# ---------------------------------------------------------- at the edge (real rotated coin)
def edge_world(state="room"):
    town = S.build_town("night")
    S.table()
    giant_props()
    return town


def giant_props():
    mug = B.cyl("gmug", 60, 140, (260, 240, S.TABLE_Z), "#E63946", verts=48, bevel=4)
    B.cyl("gmug_in", 54, 2, (260, 240, S.TABLE_Z + 139), "#3B1F12", verts=48, bevel=0)
    pen = B.cyl("gpencil", 8, 260, (-160, 140, S.TABLE_Z + 8), "#FFD23F", verts=6, rot=(0, r(90), r(20)), origin="center")
    lampp = B.point_light((120, -80, 220), energy=2.5e6, color=(1.0, 0.85, 0.6), radius=40)
    return mug


def edge_pose(town, f):
    S.coin_pose(town, f, 90)


def s22():
    """'Nobody had ever been to the edge. And now I know why.' — Sam reaches the top rim; the camera rises over it and
    looks down the far side of the coin to a giant's table far below."""
    f0, f1 = K.shot_range("edge", "edge")
    town = edge_world()
    sam = S.sam_char((40.4, 2.0, 0.16), rot_z=r(90))
    sam.face_track(f0, f1, [(f0, "worried"), (T.fw("edge", "know"), "shocked")])
    cat = S.make_cat("Biscuit", (41.0, 0.6, 0.06), rot_z=r(-80), scale=1.2)
    S.cat_expr(cat, f0, "bored")
    fill = B.point_light((37.0, 1.0, 5.0), energy=900, color=(1.0, 0.92, 0.8), radius=2.0)
    for o in (sam.root, cat["root"], fill):
        B.attach(o, town.root)
    M0 = B.world_matrix(town.root)
    edge_pose(town, f0)
    M = B.world_matrix(town.root) @ M0.inverted()
    P = lambda p: tuple(M @ B.Vector(p))  # noqa: E731
    fk = T.fw("edge", "know")
    c, t = cam(24)
    B.cam_move(c, t, [
        (f0, P((43.6, 3.0, 2.0)), P((40.4, 1.9, 1.75)), 30),
        (fk - 14, P((41.6, 4.8, 2.5)), P((41.2, 1.8, 1.6)), 26),
        (fk - 4, P((39.0, 2.8, 2.8)), P((43, 1.5, 0.5)), 24),
        (fk + 10, P((50.0, 2.5, 2.0)), P((10, 2, -40)), 20),
        (f1, P((51.0, 2.5, 2.0)), P((8, 2, -42)), 20),
    ])
    B.roll(c, t, f0, -90)
    B.roll(c, t, fk - 4, -90)
    B.roll(c, t, fk + 10, 0)
    B.handheld(c, 0.02, 16)
    return f0, f1


def s23():
    """'It was a giant silver wall, with ridges. Like the side of a coin.' — from just past the edge, looking back at
    the ridged rim face-on, Sam and Biscuit tiny on top of it for scale; slow sideways track along the curve."""
    f0, f1 = K.shot_range("ridges", "ridges")
    town = edge_world()
    sam = S.sam_char((40.9, 1.4, 0.16), rot_z=r(90))
    sam.face_track(f0, f1, [(f0, "shocked")])
    sam.pose(f0, arm_l=(-20, 0, 10), arm_r=(-20, 0, -10))
    cat = S.make_cat("Biscuit", (41.0, -0.4, 0.06), rot_z=r(100), scale=1.2)
    S.cat_expr(cat, f0, "bored")
    fill = B.point_light((47.5, 0.5, -0.5), energy=2200, color=(1.0, 0.95, 0.9), radius=3.0)
    rimk = B.point_light((44.0, -6.0, 2.5), energy=900, color=(0.75, 0.85, 1.0), radius=2.0)
    for o in (sam.root, cat["root"], fill, rimk):
        B.attach(o, town.root)
    M0 = B.world_matrix(town.root)
    edge_pose(town, f0)
    M = B.world_matrix(town.root) @ M0.inverted()
    P = lambda p: tuple(M @ B.Vector(p))  # noqa: E731
    c, t = cam(24)
    B.cam_move(c, t, [
        (f0, P((47.5, -4.5, -3.6)), P((41.8, 0.8, -0.8)), 24),
        (f1, P((47.0, 4.0, -3.2)), P((41.8, 0.4, -0.6)), 22),
    ])
    B.roll(c, t, f0, -90)
    B.handheld(c, 0.015, 18)
    return f0, f1


def s24():
    """'Because it was a coin. Our whole town is on one side of a giant coin.' — the big pull-back."""
    f0, f1 = K.shot_range("coin", "coin")
    town = edge_world()
    edge_pose(town, f0)
    fw_ = T.fw("coin", "whole")
    c, t = cam(24)
    B.cam_move(c, t, [
        (f0, (-6, -30, 75), (0, 0, 70), 24),
        (fw_, (-120, -150, 60), (0, 0, 38), 24),
        (f1, (-170, -200, 70), (0, 10, 38), 24),
    ])
    B.handheld(c, 0.2, 20)
    return f0, f1


def s25():
    """'Every midnight, somebody flips us. And last Tuesday... we landed on our edge.' — a giant thumb flicks the coin."""
    f0, f1 = K.shot_range("flips", "flips")
    town = edge_world()
    hand = S.giant_hand((0, -60, 10), rot=(0, 0, 0))
    ff = T.fw("flips", "flips")
    fe = T.fw("flips", "edge")
    B.key(hand, "location", f0, (0, -110, 10))
    B.key(hand, "location", ff - 4, (0, -62, 6))
    B.key(hand, "rotation_euler", ff - 4, (0, 0, 0))
    B.key(hand, "rotation_euler", ff + 2, (r(-25), 0, 0))
    B.key(hand, "location", ff + 20, (0, -140, 20))
    S.coin_pose(town, f0, 0)
    S.coin_pose(town, ff, 0)
    S.coin_pose(town, ff + 30, 900, lift=140, interp="LINEAR")
    S.coin_pose(town, fe - 6, 1260, lift=120)
    S.coin_pose(town, fe + 2, 1350)
    S.coin_pose(town, fe + 6, 1346)
    S.coin_pose(town, fe + 10, 1350)
    c, t = cam(24)
    B.cam_move(c, t, [
        (f0, (-150, -170, 40), (0, -20, 10), 24),
        (ff + 10, (-180, -220, 90), (0, 0, 90), 24),
        (fe, (-180, -220, 60), (0, 0, 40), 24),
        (f1, (-175, -210, 60), (0, 0, 40), 24),
    ])
    B.handheld(c, 0.2, 20)
    return f0, f1


def s26():
    """'Then Biscuit walked right up to the edge, looked at me... and pushed.'"""
    f0, f1 = K.shot_range("push", "push")
    town = edge_world()
    cat = S.make_cat("Biscuit", (39.5, 0.0, 0.06), rot_z=r(-90), scale=1.2)
    sam = S.sam_char((36.0, 2.4, 0.16), rot_z=r(-60))
    sam.face_track(f0, f1, [(f0, "worried"), (T.fw("push", "pushed"), "shocked")])
    flk = T.fw("push", "looked")
    fps = T.fw("push", "pushed")
    S.cat_walk(cat, f0, flk - 4, [(f0, (38.0, 0.0, 0.06)), (flk - 4, (41.2, 0.0, 0.06))])
    S.cat_expr(cat, f0, "neutral")
    B.key(cat["neck"], "rotation_euler", flk - 2, (0, 0, 0))
    B.key(cat["neck"], "rotation_euler", flk + 4, (0, 0, r(110)))
    S.cat_expr(cat, flk + 4, "smug")
    B.key(cat["neck"], "rotation_euler", fps - 4, (0, 0, r(110)))
    B.key(cat["neck"], "rotation_euler", fps, (0, 0, 0))
    S.cat_paw_push(cat, fps + 2, leg=0)
    c, t = kit.cam_rig(30)
    for o in (sam.root, cat["root"], c, t):
        B.attach(o, town.root)
    B.roll(c, t, 1, 0)
    B.cam_move(c, t, [
        (f0, (36.5, -4.0, 1.4), (40.5, 0.5, 0.8), 30),
        (flk, (39.0, -3.0, 1.1), (41.0, 0.0, 0.8), 34),
        (f1, (39.4, -2.4, 1.0), (41.0, 0.0, 0.8), 38),
    ])
    edge_pose(town, f0)
    S.coin_pose(town, fps + 4, 90)
    S.coin_pose(town, f1, 86)
    B.handheld(c, 0.015, 16)
    return f0, f1


def s27():
    """'The whole town tipped, and fell, and landed flat! Heads up.'"""
    f0, f1 = K.shot_range("fell", "fell")
    town = edge_world()
    ftp = T.fw("fell", "tipped")
    fla = T.fw("fell", "landed")
    fhu = T.fw("fell", "heads")
    S.coin_pose(town, f0, 86)
    S.coin_pose(town, ftp, 80, x=2)
    S.coin_pose(town, fla - 2, 0, x=40, interp="LINEAR")
    S.coin_pose(town, fla + 2, -2, x=40, lift=1.2)
    S.coin_pose(town, fla + 6, 0, x=40)
    c, t = cam(24)
    B.cam_move(c, t, [
        (f0, (-170, -200, 70), (0, 10, 38), 24),
        (fla, (-150, -180, 50), (30, 0, 10), 24),
        (fhu - 6, (-60, -120, 120), (40, 0, 0), 24),
        (f1, (30, -40, 160), (40, 0, 0), 24),
    ])
    B.handheld(c, 0.3, 10)
    return f0, f1


def s28():
    """'Biscuit saved the town. The mayor gave her the seatbelts. She knocked them off the table.'"""
    f0, f1 = K.shot_range("saved", "saved")
    town = S.build_town("day")
    pd = S.medal_podium((4, 6.0, 0.16))
    cat = S.make_cat("Biscuit", (4, 6.0, 1.16), rot_z=r(-10), scale=1.2)
    S.cat_expr(cat, f0, "proud")
    medal = B.cyl("medal", 0.12, 0.03, (0, -0.33, 0.0), "gold", verts=20, parent=cat["neck"], rot=(r(90), 0, 0), origin="center",
                  material=B.mat("gold", metal=0.9, rough=0.25))
    may, tp = S.mayor_char((6.6, 5.6, 0.16), rot_z=r(-60))
    may.face_track(f0, f1, [(f0, "proud")])
    tbl = B.rbox("stable", (1.4, 1.0, 1.0), (5.3, 5.0, 0.16), "#B9773E", bevel=0.05, origin="bottom")
    pile = S.seatbelt_pile((5.3, 5.0, 1.17))
    fk = T.fw("saved", "knocked")
    fgv = T.fw("saved", "gave")
    may.pose(fgv, arm_r=(-70, 0, 20))
    S.cat_expr(cat, fk - 6, "smug")
    B.key(cat["root"], "location", fk - 8, (4, 6.0, 1.16))
    B.key(cat["root"], "location", fk - 2, (4.6, 5.4, 1.16))
    S.cat_paw_push(cat, fk + 2, leg=1)
    B.key(pile, "location", fk + 3, (5.3, 5.0, 1.17))
    B.key(pile, "location", fk + 14, (6.2, 4.2, 0.2), interp="LINEAR")
    B.key(pile, "rotation_euler", fk + 14, (r(60), r(20), 0))
    c, t = cam(28)
    B.cam_move(c, t, [
        (f0, (4.5, -1.5, 2.2), (4.6, 6.0, 1.8), 28),
        (fk - 6, (5.2, 0.5, 1.9), (5.0, 5.2, 1.5), 32),
        (f1, (5.4, 1.0, 1.7), (5.4, 5.0, 1.2), 32),
    ])
    B.handheld(c, 0.02, 14)
    return f0, f1


def s29():
    """'And now I finally get it. Cats don't push things off tables to be mean. They're practicing.'"""
    f0, f1 = K.shot_range("practice", "practice")
    upside_room()
    sam = S.sam_char((0.6, 0.0, 0.0), rot_z=r(-10), helmet=False)
    fpr = T.fw("practice", "practicing")
    sam.face_track(f0, f1, [(f0, "suspicious"), (T.fw("practice", "mean"), "worried"), (fpr, "shocked")], talk_env=talk("N", f0, f1))
    tb = B.rbox("ptable", (1.4, 1.0, 1.0), (-1.2, 1.4, 0.0), "#B9773E", bevel=0.05, origin="bottom")
    cat = S.make_cat("Biscuit", (-1.3, 1.5, 1.0), rot_z=r(-60), scale=0.9)
    S.cat_expr(cat, f0, "smug")
    cup = B.cyl("pcup", 0.12, 0.24, (-0.8, 1.2, 1.0), "white", verts=20, material=B.mat("#E63946"))
    fpush = T.fw("practice", "push")
    S.cat_paw_push(cat, fpush + 2, leg=0)
    B.key(cup, "location", fpush + 3, (-0.8, 1.2, 1.0))
    B.key(cup, "location", fpush + 14, (-0.3, 0.9, 0.0), interp="LINEAR")
    B.key(cup, "rotation_euler", fpush + 14, (r(90), 0, 0))
    c, t = cam(30)
    B.cam_move(c, t, [
        (f0, (0.2, -3.6, 2.0), (-0.2, 0.8, 1.6), 28),
        (fpr - 4, (0.6, -2.6, 2.1), (0.5, 0.0, 2.0), 32),
        (f1, (0.6, -2.2, 2.05), (0.55, 0.0, 2.05), 38),
    ])
    B.handheld(c, 0.015, 16)
    return f0, f1


def s30():
    """'Go back to the very first shot. Look at Biscuit.'"""
    f0, f1 = K.shot_range("clue", "clue")
    town = S.build_town("day")
    sam = S.sam_char((-12.0, 6.8, 0.16), rot_z=r(-8), helmet=False)
    fg = T.fw("clue", "go")
    sam.face_track(f0, f1, [(f0, "determined"), (T.fw("clue", "look"), "smug")], talk_env=talk("N", f0, f1))
    sam.pose(fg - 2, arm_r=(-90, 0, 0))
    sam.pose(fg + 20, arm_r=(-90, 0, 0))
    sam.pose(fg + 30, arm_r=(-150, 0, 40))
    c, t = cam(30)
    B.cam_move(c, t, [
        (f0, (-11.4, 3.0, 2.0), (-12.0, 6.8, 2.0), 32),
        (f1, (-11.5, 3.6, 2.0), (-12.0, 6.8, 2.05), 36),
    ])
    B.handheld(c, 0.015, 15)
    return f0, f1


def s31():
    """'She's been training for this her whole life. So... heads, or tails?' — Biscuit eyes the viewer and raises a paw."""
    f0, f1 = K.shot_range("end", "end")
    town = S.build_town("day")
    cat = S.make_cat("Biscuit", (-12, 4.0, 0.16), rot_z=r(0), scale=1.2)
    S.cat_expr(cat, f0, "smug")
    fh = T.fw("end", "heads")
    S.cat_expr(cat, fh, "suspicious")
    lg = cat["legs"][0]
    B.key(lg, "rotation_euler", fh - 6, (0, 0, 0))
    B.key(lg, "rotation_euler", fh + 6, (r(-100), 0, 0))
    B.key(lg, "rotation_euler", f1 - 6, (r(-100), 0, 0))
    B.key(lg, "rotation_euler", f1, (r(-120), 0, 0))
    c, t = cam(34)
    B.cam_move(c, t, [
        (f0, (-12.0, 1.6, 1.2), (-12.0, 4.0, 0.95), 34),
        (fh, (-12.0, 2.4, 1.05), (-12.0, 4.0, 0.95), 40),
        (f1 - 4, (-12.0, 2.6, 1.0), (-12.0, 4.0, 0.95), 44),
    ])
    B.roll(c, t, f1 - 6, 0)
    B.roll(c, t, f1, 25)
    return f0, f1


SHOTS = {k: v for k, v in globals().items() if k.startswith("s") and k[1:].isdigit()}

if __name__ == "__main__":
    kit.run(SHOTS)
