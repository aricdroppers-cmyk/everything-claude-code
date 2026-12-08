"""Sets and cast for 'The Liar Tower'."""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "src"))
import blib as B  # noqa: E402

H = 2.6  # floor height
NORTH_Y = 11.0
SOUTH_Y = -11.0
MYST = (0.0, 75.0)
MAX_HOUSE_X = 0.0
GUS_X = -9.0
TALL_X = -18.5
GMA_X = 12.0


class Town:
    pass


def build_sky(night=False, dusk=False):
    if night:
        B.sky_world(top="#0B1235", horizon="#26306B", bottom="#1A2050", strength=1.0, stars=True, light=0.35)
        s = B.sun(rot=(55, 0, -30), strength=0.9, color=(0.7, 0.78, 1.0), angle=2)
    elif dusk:
        B.sky_world(top="#3A3F9E", horizon="#FF9E6B", bottom="#FFC28A", strength=1.0, light=0.5)
        s = B.sun(rot=(78, 0, -60), strength=2.2, color=(1.0, 0.72, 0.5), angle=2)
    else:
        B.sky_world(top="#2C7BEA", horizon="#B9E2FF", bottom="#DDF1FF", strength=1.0, light=0.55)
        s = B.sun(rot=(50, 0, -38), strength=2.7, angle=1.0)
    return s


def house_row(y, rot, xs, rng, night, skip=()):
    out = []
    for i, x in enumerate(xs):
        if x in skip:
            continue
        n = rng.choice([1, 1, 2, 2, 3, 4, 6])
        w = rng.choice(B.WALLS)
        r = rng.choice(B.ROOFS)
        t = B.Tower(f"h_{y}_{i}", (x, y, 0.16), floors=n, wall=w, roof=r, rot_z=rot, shutter=rng.choice(["blue", "red", "#2E9E6E", None]),
                    win_glow=1.2 if night else 0.0)
        out.append(t)
    return out


def build_town(night=False, mystery_floors=320, tall_floors=312, gma_floors=62, gus_floors=1, mayor_floors=420,
               dusk=False, detail=1.0, center_props=True, mystery=True, seed=4, bg_floors=(8, 12, 20, 30, 45, 60, 80), dog_house=True,
               sky=True, extra_avoid=()):
    T = Town()
    rng = random.Random(seed)
    T.sun = build_sky(night, dusk) if sky else None
    B.ground_plane(1200)
    B.road("main", (-140, 0, 0), (140, 0, 0))
    B.road("side", (34, -140, 0), (34, 160, 0))
    B.road("side2", (-34, -140, 0), (-34, 160, 0))
    B.crosswalk("cw1", (28.5, 0, 0), rot_z=0)
    B.crosswalk("cw2", (-28.5, 0, 0), rot_z=0)
    glow = 1.4 if night else 0.0
    # --- hero houses (north row, doors facing -Y)
    T.max_house = B.Tower("maxhouse", (MAX_HOUSE_X, NORTH_Y, 0.16), floors=1, wall="mint", roof="red", shutter="#2E9E6E", win_glow=glow)
    T.gus = B.Tower("gushouse", (GUS_X, NORTH_Y, 0.16), floors=gus_floors, wall="#F6C77A", roof="blue", shutter="blue", win_glow=glow)
    T.tall = B.Tower("tall312", (TALL_X, NORTH_Y + 1, 0.16), floors=tall_floors, w=4.2, d=4.0, wall="pink", roof="red", shutter="#2E9E6E", win_glow=glow)
    T.gma = B.Tower("gmatower", (GMA_X, NORTH_Y, 0.16), floors=gma_floors, w=5.0, wall="lilac", roof="#E04A6A", shutter="white", trim="#FFFFFF", win_glow=glow)
    # doghouse (7 floors, small)
    T.dog_house = doghouse((4.6, 7.6, 0.16), floors=7) if dog_house else None
    xs = [-58, -50, -42, -26.5, 24, 42, 50, 58]
    house_row(NORTH_Y, 0, xs, rng, night)
    house_row(SOUTH_Y, math.pi, [-58, -50, -42, -18, -9, 0, 9, 18, 42, 50, 58], rng, night)
    # fences + trees + lamps along the north side
    for x0 in (-22.5, -12.5, -4.0):
        pass
    B.fence("fN1", (-3, 7.6, 0.16), (3, 7.6, 0.16))
    B.fence("fN2", (-12, 7.6, 0.16), (-6, 7.6, 0.16))
    B.fence("fN3", (8.8, 7.6, 0.16), (15.2, 7.6, 0.16))
    for i, x in enumerate([-23, -13.8, -4.6, 6.8, 17.5, 30, -30, 38, -38]):
        B.tree(f"tn{i}", (x, 8.6 + rng.uniform(-0.3, 0.6), 0.16), s=rng.uniform(0.85, 1.15))
    for i, x in enumerate([-22, -13, -4.6, 4.6, 13.5, 22]):
        B.tree(f"ts{i}", (x, -8.6, 0.16), s=rng.uniform(0.85, 1.1))
    for i, x in enumerate([-47, -33, -26, 9, 23, 37, 51]):
        B.lamp(f"lpN{i}", (x, 4.6, 0.16))
    for i, x in enumerate([-53, -39, -25, -11, 3, 17, 31, 45]):
        B.lamp(f"lpS{i}", (x, -4.6, 0.16))
    cols = ["red", "yellow", "blue", "teal", "white", "orange", "pink"]
    for i, x in enumerate([-44, -20, 14, 40]):
        B.car(f"car{i}", (x, -1.8, 0.06), cols[i % len(cols)], rot_z=math.pi / 2)
    for i, x in enumerate([-30, 16, 36]):
        B.car(f"carb{i}", (x, 1.8, 0.06), cols[(i + 3) % len(cols)], rot_z=-math.pi / 2)
    # --- background towers (liars) behind the north row
    T.bg = []
    rng2 = random.Random(seed + 1)
    for i in range(14):
        x = -70 + i * 11 + rng2.uniform(-3, 3)
        y = 30 + rng2.uniform(0, 22)
        if abs(x - MYST[0]) < 10 or abs(x + 40) < 10:
            continue
        n = rng2.choice(list(bg_floors))
        t = B.Tower(f"bg{i}", (x, y, 0), floors=n, w=rng2.uniform(4, 6), d=4.5, wall=rng2.choice(B.WALLS), roof=rng2.choice(B.ROOFS), shutter=None,
                    win_glow=glow)
        T.bg.append(t)
    # mayor tower: tall, white/gold, with rocket pad
    T.mayor = B.Tower("mayortower", (-40, 52, 0), floors=mayor_floors, w=7, d=7, wall="#F7F0E1", roof="gold", trim="gold", shutter=None,
                      win_glow=glow, roof_kind="flat")
    # --- town square (in front of the mystery tower)
    if center_props:
        sq = B.rbox("square", (34, 26, 0.2), (MYST[0], MYST[1] - 26, 0.0), "stone", bevel=0.05, origin="bottom", rough=0.8)
        T.podium = B.rbox("podium", (2.2, 1.4, 1.4), (MYST[0] + 6, MYST[1] - 30, 0.2), "#8A5CD6", bevel=0.1, origin="bottom")
        B.rbox("podium_top", (2.4, 1.6, 0.14), (0, 0, 1.4), "gold", bevel=0.04, origin="bottom", parent=T.podium)
        fountain = B.cyl("fountain", 3.0, 0.8, (MYST[0] - 8, MYST[1] - 22, 0.2), "stone", verts=32)
        B.cyl("fwater", 2.7, 0.05, (0, 0, 0.7), "#6CC6FF", verts=32, parent=fountain, material=B.mat("#6CC6FF", rough=0.05))
    if mystery:
        T.myst = B.Tower("myst", (MYST[0], MYST[1], 0), floors=mystery_floors, w=8, d=8, wall="#5B3F98", roof="#2B1C5C", trim="#3A2A78",
                         shutter=None, win_glow=2.2, door_color="#2B1C5C", roof_kind="spire")
    # --- dense background neighbourhoods out to the horizon + street dressing
    if detail >= 1.0:
        av = [(-75, 75, -20, 62), (-14, 14, 60, 95), (-300, 300, -7, 7), (29, 39, -300, 300), (-39, -29, -300, 300), (-48, -32, 44, 60)] + list(extra_avoid)
        B.house_grid("hgN", -170, 170, 22, 230, avoid=av, seed=seed + 10, night=night or dusk, floors=(1, 3))
        B.house_grid("hgS", -170, 170, -230, -26, avoid=av, seed=seed + 11, night=night or dusk, floors=(1, 3))
        B.house_grid("hgE", 80, 170, -18, 20, avoid=av, seed=seed + 12, night=night or dusk, roads=False)
        B.house_grid("hgW", -170, -80, -18, 20, avoid=av, seed=seed + 13, night=night or dusk, roads=False)
        for i, x in enumerate((-46, -22, 20, 46)):
            B.bunting(f"bnt{i}", (x, -5.6, 4.8), (x, 5.6, 4.8), n=14, sag=0.7)
        for i, (xa, xb) in enumerate(((-22.6, -13.6), (-13.6, -4.4), (6.6, 17.3))):
            B.string_lights(f"slN{i}", (xa, 8.4, 3.6), (xb, 8.4, 3.6), n=10, sag=0.6, glow=4.0 if (night or dusk) else 2.0)
        B.bench("bench1", (-6.2, 5.6, 0.16), rot_z=math.pi)
        B.bench("bench2", (8.0, -5.6, 0.16))
        for i, x in enumerate((-9.0, 0.0, 12.0)):
            B.flower_box(f"fbx{i}", (x + 1.2, NORTH_Y - 2.35, 1.05), w=1.0)
    # clouds
    T.clouds = []
    for i in range(16):
        c = B.cloud(f"cl{i}", (rng.uniform(-160, 160), rng.uniform(40, 260), rng.uniform(70, 140)), s=rng.uniform(2.5, 4.5), seed=i)
        T.clouds.append(c)
    return T


def doghouse(loc, floors=7, w=1.5, d=1.4, h=0.95):
    R = B.empty("doghouse", loc)
    cols = ["#E8B36A", "#D9934A", "#E8B36A", "#C97F3E"]
    for i in range(floors):
        z = i * h
        B.rbox("dh_box", (w, d, h - 0.06), (0, 0, z), cols[i % len(cols)], bevel=0.06, origin="bottom", parent=R)
        B.rbox("dh_trim", (w + 0.1, d + 0.1, 0.08), (0, 0, z + h - 0.08), "white", bevel=0.03, origin="bottom", parent=R)
        B.cyl("dh_hole", 0.3, 0.05, (0, -d / 2 - 0.005, z + 0.42), "black", verts=20, parent=R, rot=(math.pi / 2, 0, 0), origin="center",
              material=B.mat("#1A1410", rough=0.9))
        B.rbox("dh_hole2", (0.6, 0.05, 0.42), (0, -d / 2 - 0.005, z + 0.06), "black", bevel=0.0, origin="bottom", parent=R,
               material=B.mat("#1A1410", rough=0.9))
        B.text_obj("dh_n", str(i + 1), size=0.22, loc=(0.5, -d / 2 - 0.02, z + 0.72), rot=(math.pi / 2, 0, 0), color="white", parent=R)
    B.wedge_roof("dh_roof", w, d, 0.7, (0, 0, floors * h), "red", overhang=0.15, parent=R)
    # little ladder on the side
    for i in range(int(floors * h / 0.3)):
        B.rbox("dh_rung", (0.05, 0.5, 0.05), (w / 2 + 0.08, 0, 0.15 + i * 0.3), "#8A5A33", bevel=0, parent=R)
    for y in (-0.25, 0.25):
        B.rbox("dh_rail", (0.06, 0.06, floors * h), (w / 2 + 0.08, y, 0), "#8A5A33", bevel=0.01, origin="bottom", parent=R)
    B.cyl("bowl", 0.22, 0.12, (-0.9, -1.0, 0), "red", parent=R)
    B.text_obj("bowl_t", "PANCAKE", size=0.07, loc=(-0.9, -1.23, 0.06), rot=(math.pi / 2, 0, 0), color="white", parent=R)
    return R


def no_shadow(*objs):
    for o in objs:
        for c in [o] + list(o.children_recursive):
            if hasattr(c, "visible_shadow"):
                c.visible_shadow = False


# ------------------------------------------------------------------ cast
def max_char(loc=(0, 0, 0.16), rot_z=0.0):
    c = B.Char("Max", shirt="#3BB273", pants="#2F5FB0", hair="#6B3F22", hair_style="short", loc=loc, rot_z=rot_z, shirt2="#2E9E5E")
    # hoodie strings + pocket
    for s in (-1, 1):
        B.rbox("str", (0.05, 0.04, 0.28), (s * 0.12, -0.24, 0.55), "white", bevel=0.01, parent=c.torso)
    B.rbox("pocket", (0.5, 0.04, 0.2), (0, -0.23, 0.12), "#2E9E5E", bevel=0.03, origin="bottom", parent=c.torso)
    return c


def gus_char(loc, rot_z=0.0):
    c = B.Char("Gus", shirt="orange", pants="#5A4A3A", hair="hairblack", hair_style="bald", loc=loc, rot_z=rot_z, belly=True)
    for sx in (-1, 1):
        B.rbox("mst", (0.18, 0.07, 0.07), (sx * 0.09, -0.335, 0.235), "hairblack", bevel=0.03, parent=c.neck, rot=(0, sx * 0.35, 0))
    return c


def doris_char(loc, rot_z=0.0):
    c = B.Char("Doris", shirt="pink", pants="#8A5CD6", hair="#F07D2B", hair_style="bald", loc=loc, rot_z=rot_z)
    rng = random.Random(3)
    for i in range(9):  # terrible haircut: spiky asymmetric chunks
        B.rbox("spk", (rng.uniform(0.12, 0.28), rng.uniform(0.12, 0.3), rng.uniform(0.25, 0.7)),
               (rng.uniform(-0.35, 0.35), rng.uniform(-0.1, 0.3), 0.62 + rng.uniform(0, 0.25)), "#F07D2B", bevel=0.04, parent=c.neck,
               rot=(rng.uniform(-0.6, 0.6), rng.uniform(-0.8, 0.8), 0))
    return c


def grandma_char(loc, rot_z=0.0):
    c = B.Char("Grandma", shirt="#B79CE8", pants="#6E5AA0", hair="#E3E3E8", hair_style="bun", loc=loc, rot_z=rot_z, skin="#F0C8A8", extra="glasses")
    return c


def mayor_char(loc, rot_z=0.0):
    c = B.Char("Mayor", shirt="#7A3FC0", pants="#2A2240", hair="#DADADA", hair_style="bald", hat="tophat", loc=loc, rot_z=rot_z, belly=True, shirt2="gold")
    for sx in (-1, 1):
        B.rbox("mst", (0.2, 0.07, 0.07), (sx * 0.1, -0.335, 0.235), "#9A9AA2", bevel=0.03, parent=c.neck, rot=(0, sx * 0.35, 0))
    return c


def lawyer_char(loc, rot_z=0.0):
    c = B.Char("Lawyer", shirt="#4A4F5C", pants="#30333C", hair="hairblack", loc=loc, rot_z=rot_z, shirt2="white")
    B.rbox("tie", (0.08, 0.03, 0.4), (0, -0.25, 0.35), "red", bevel=0.02, origin="bottom", parent=c.torso)
    m = B.cyl("mask", 0.17, 0.16, (0, -0.36, 0.22), "#7FE0FF", verts=16, parent=c.neck, rot=(math.pi / 2, 0, 0), origin="center")
    B.cyl("tank", 0.18, 0.7, (0, 0.36, 0.05), "#E0E6EE", verts=16, parent=c.torso)
    return c


def sales_char(loc, rot_z=0.0):
    c = B.Char("Sales", shirt="yellow", pants="#3A3A44", hair="#E0B050", loc=loc, rot_z=rot_z, shirt2="white")
    B.rbox("tie", (0.08, 0.03, 0.4), (0, -0.25, 0.35), "blue", bevel=0.02, origin="bottom", parent=c.torso)
    return c


def townsfolk(name, loc, rot_z=0.0, seed=0):
    r = random.Random(seed)
    c = B.Char(name, shirt=r.choice(["red", "blue", "yellow", "teal", "orange", "pink", "purple", "#3BB273"]),
               pants=r.choice(["navy", "#5A4A3A", "#30333C", "#2F5FB0"]), skin=r.choice(["skin", "skin2", "skin3", "#F0C8A8"]),
               hair=r.choice(["hair", "hairblack", "#E0B050", "#C0602A"]), hair_style=r.choice(["short", "short", "bun", "bald"]),
               hat=r.choice([None, None, "cap"]), hat_color=r.choice(["red", "blue", "yellow"]), loc=loc, rot_z=rot_z)
    return c
