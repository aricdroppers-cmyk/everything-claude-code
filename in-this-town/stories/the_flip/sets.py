"""Sets and cast for 'The Flip' — a toy town built on one face of a giant coin, resting on a giant's table."""
import importlib.util
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "src"))
import blib as B  # noqa: E402

bpy = B.bpy
r = math.radians

_spec = importlib.util.spec_from_file_location("liar_sets", os.path.join(HERE, "..", "liar_tower", "sets.py"))
LS = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(LS)

COIN_R = 42.0
COIN_T = 4.0
TABLE_Z = -COIN_T  # coin lies flat on the table; its top face (the town ground) is z=0
SAM_HOUSE = (-12.0, 11.0)
BAKERY = (-13.0, -11.0)
BANK = (-24.0, -11.0)
LAKE = (-28.0, 24.0)
CLOCK = (0.0, 24.0)
HAMMOCK = (14.0, 22.0)


class Town:
    pass


def sky(state="night"):
    if state == "day":
        B.sky_world(top="#2C7BEA", horizon="#B9E2FF", bottom="#DDF1FF", strength=1.0, light=0.55)
        return B.sun(rot=(50, 0, -38), strength=2.7, angle=1.0)
    if state == "room":  # outside the coin: a giant's dim room at night
        B.sky_world(top="#0E1030", horizon="#2A2550", bottom="#1A1838", strength=1.0, stars=False, light=0.35)
        return B.sun(rot=(55, 0, -30), strength=1.2, color=(0.8, 0.82, 1.0), angle=2)
    B.sky_world(top="#0B1235", horizon="#26306B", bottom="#1A2050", strength=1.0, stars=True, light=0.4)
    return B.sun(rot=(55, 0, -30), strength=1.1, color=(0.72, 0.78, 1.0), angle=2)


def coin_mesh(name="coin"):
    """Silver coin: body cylinder + ridged rim + engraved 'tails' face underneath."""
    silver = B.mat("#C9CED6", rough=0.28, metal=0.9)
    body = B.cyl(name, COIN_R, COIN_T, (0, 0, -COIN_T), "silver", verts=128, bevel=0.3, material=silver)
    ridges = []
    n = 200
    for i in range(n):
        a = i * math.tau / n
        ridges.append(B.rbox("ridge", (0.5, 0.45, COIN_T * 0.86), (math.cos(a) * (COIN_R + 0.05), math.sin(a) * (COIN_R + 0.05), -COIN_T / 2),
                             "silver", bevel=0.08, rot=(0, 0, a), material=B.mat("#B3B9C3", rough=0.3, metal=0.9)))
    rim = B.join_apply(ridges, name + "_ridges")
    # tails side engraving (big ring + star) on the bottom face
    eng = B.mat("#AEB4BE", rough=0.35, metal=0.9)
    ring = B.cyl(name + "_tring", COIN_R * 0.85, 0.3, (0, 0, -COIN_T - 0.25), "silver", verts=96, bevel=0.05, material=eng)
    return body, rim


def table():
    wood = B.mat("#8A5A33", rough=0.55)
    t = B.rbox("table", (2000, 2000, 10), (0, 0, TABLE_Z - 10), "#8A5A33", bevel=0, origin="bottom", material=wood)
    # plank lines
    for i in range(-12, 13):
        B.rbox("plank", (2000, 0.6, 0.05), (0, i * 40 + 13, TABLE_Z), "#6B4424", bevel=0)
    return t


def build_town(state="night", seed=5, flipped_side=True):
    """Everything on the coin is parented to T.root (pivot at the coin centre)."""
    T = Town()
    before = set(bpy.data.objects)
    rng = random.Random(seed)
    glow = 1.4 if state != "day" else 0.0
    coin_mesh()
    B.cyl("grass", COIN_R - 0.6, 0.2, (0, 0, -0.2), "grass", verts=128, bevel=0.05, material=B.mat("grass", rough=0.85))
    B.road("main", (-COIN_R + 1.5, 0, 0), (COIN_R - 1.5, 0, 0))
    B.road("cross", (0, -COIN_R + 1.5, 0), (0, COIN_R - 1.5, 0))
    T.houses = {}
    walls = ["mint", "pink", "#F6C77A", "#A9D3F5", "lilac", "#FFE08A", "cream"]
    roofs = ["red", "blue", "#E04A6A", "#2E9E6E", "orange"]
    for i, x in enumerate((-30, -21, -12, 12, 21, 30)):
        if abs(x) > 26:
            pass
        h = B.Tower(f"hn{i}", (x, 11, 0.16), floors=rng.choice([1, 1, 2]), wall=walls[i % 7], roof=roofs[i % 5], win_glow=glow,
                    shutter=rng.choice(["blue", "red", "#2E9E6E"]))
        T.houses[(x, 11)] = h
    for i, x in enumerate((-30, 12, 21, 30)):
        h = B.Tower(f"hs{i}", (x, -11, 0.16), floors=rng.choice([1, 2]), wall=walls[(i + 3) % 7], roof=roofs[(i + 2) % 5], rot_z=math.pi,
                    win_glow=glow)
        T.houses[(x, -11)] = h
    T.bakery = B.Tower("bakery", (BAKERY[0], BAKERY[1], 0.16), floors=1, w=5.5, wall="#FFD1DC", roof="#E04A6A", rot_z=math.pi, win_glow=glow)
    B.text_obj("bak_t", "BAKERY", size=0.7, loc=(BAKERY[0], BAKERY[1] + 2.35, 2.2), rot=(r(90), 0, math.pi), color="#C2185B", extrude=0.05, emit=0.3)
    T.bank = B.Tower("bank", (BANK[0], BANK[1], 0.16), floors=2, w=6, wall="#E8E2D0", roof="#8A8F99", rot_z=math.pi, win_glow=glow, roof_kind="flat")
    B.text_obj("bank_t", "BANK", size=0.9, loc=(BANK[0], BANK[1] + 2.35, 4.2), rot=(r(90), 0, math.pi), color="#2B5BA8", extrude=0.05, emit=0.3)
    # clock tower in the middle-north
    T.clock = B.Tower("clocktower", (CLOCK[0], CLOCK[1], 0.16), floors=5, w=4.0, d=4.0, wall="#F7F0E1", roof="#2B5BA8", roof_kind="spire",
                      win_glow=glow, shutter=None)
    face = B.cyl("clockface", 1.5, 0.15, (CLOCK[0], CLOCK[1] - 2.1, 10.8), "white", verts=40, rot=(r(90), 0, 0), origin="center",
                 material=B.mat("#FFF8E0", emit=0.8 if state != "day" else 0.1))
    for k in range(12):
        ang = k * math.tau / 12
        big = k % 3 == 0
        B.rbox("tick", (0.09 if big else 0.06, 0.04, 0.3 if big else 0.18), (CLOCK[0] + math.sin(ang) * 1.22, CLOCK[1] - 2.2, 10.8 + math.cos(ang) * 1.22),
               "#1A1A2E", bevel=0, rot=(0, ang, 0))
    B.cyl("clockrim", 1.62, 0.1, (CLOCK[0], CLOCK[1] - 2.05, 10.8), "#2B5BA8", verts=40, rot=(r(90), 0, 0), origin="center")
    T.hand_h = B.empty("hand_h", (CLOCK[0], CLOCK[1] - 2.25, 10.8))
    B.rbox("hh", (0.14, 0.05, 0.9), (0, 0, 0.4), "black", bevel=0, parent=T.hand_h)
    T.hand_m = B.empty("hand_m", (CLOCK[0], CLOCK[1] - 2.27, 10.8))
    B.rbox("hm", (0.1, 0.05, 1.25), (0, 0, 0.55), "black", bevel=0, parent=T.hand_m)
    # lake
    T.lake = B.cyl("lake", 7.5, 0.12, (LAKE[0], LAKE[1], 0.0), "#4AB3F4", verts=48, bevel=0.05, material=B.mat("#4AB3F4", rough=0.08))
    # mayor's hall
    T.hall = B.Tower("hall", (22, 25, 0.16), floors=3, w=7, d=6, wall="#F7F0E1", roof="gold", trim="gold", roof_kind="flat", win_glow=glow)
    # trees, lamps, cars
    for i, (x, y) in enumerate(((-34, 6), (-25, 6.5), (-6, 6.5), (6, 6.5), (25, 6.5), (35, 6), (-34, -6.5), (-6, -6.5), (6, -6.5), (34, -6.5),
                                (10, 30), (18, 33), (-8, 32), (-14, 18), (30, -22), (-14, -25), (10, -28), (22, -16))):
        B.tree(f"t{i}", (x, y, 0.16), s=rng.uniform(0.9, 1.2))
    for i, x in enumerate((-28, -16, -4, 8, 20, 32)):
        B.lamp(f"lp{i}", (x, 4.6, 0.16))
    T.cars = []
    cols = ["red", "yellow", "blue", "teal", "white", "orange"]
    for i, x in enumerate((-26, -8, 16, 28)):
        T.cars.append(B.car(f"car{i}", (x, -1.8 if i % 2 else 1.8, 0.06), cols[i % 6], rot_z=math.pi / 2 if i % 2 else -math.pi / 2))
    # hammock trees for grandma
    for dx in (-2.4, 2.4):
        B.tree(f"hmt{dx}", (HAMMOCK[0] + dx, HAMMOCK[1], 0.16), s=1.1)
    # the other side (tails): rich people's upside-down mansions
    if flipped_side:
        for i, x in enumerate((-18, 18)):
            m = B.Tower(f"under{i}", (x, -20, -COIN_T - 0.16), floors=2, w=7, d=6, wall="#F7F0E1", roof="gold", trim="gold", win_glow=glow)
            m.root.rotation_euler = (math.pi, 0, 0)
    # fill the empty quarters of the coin with more houses + dress the main street
    av = [(-50, 50, -6.5, 6.5), (-6.5, 6.5, -50, 50), (-36, 36, 7, 15.5), (-36, 36, -15.5, -7), (-4.5, 4.5, 18, 30),
          (LAKE[0] - 9, LAKE[0] + 9, LAKE[1] - 9, LAKE[1] + 9), (16, 28, 19, 31), (HAMMOCK[0] - 4, HAMMOCK[0] + 4, HAMMOCK[1] - 3, HAMMOCK[1] + 3)]
    for (x, y) in ((10, 30), (18, 33), (-8, 32), (-14, 18), (30, -22), (-14, -25), (10, -28), (22, -16)):
        av.append((x - 1.2, x + 1.2, y - 1.2, y + 1.2))
    B.house_grid("cg", -40, 40, -38, 38, dx=7.0, dy=10.0, avoid=av, seed=seed + 20, night=state != "day", floors=(1, 2), roads=False,
                 tree_ratio=0.25, inside=(0, 0, 36.5), z=0.0, pad=1.6)
    for i, x in enumerate((-19, 3, 26)):
        B.bunting(f"fbn{i}", (x, -5.4, 4.6), (x, 5.4, 4.6), n=13, sag=0.6)
    for i, (xa, xb) in enumerate(((-16, -4), (8, 20))):
        B.string_lights(f"fsl{i}", (xa, 4.6, 3.2), (xb, 4.6, 3.2), n=12, sag=0.5, glow=4.0 if state != "day" else 2.0)
    T.root = B.empty("coin_root", (0, 0, -COIN_T / 2))
    for o in set(bpy.data.objects) - before:
        if o.parent is None and o is not T.root:
            B.attach(o, T.root)
    T.sun = sky(state)
    return T


def coin_pose(T, frame, angle=0.0, lift=None, interp="BEZIER", x=0.0):
    """Rotation about world Y. angle: 0 = heads up (flat), 90 = standing on its edge (town faces -X), 180 = flipped.
    lift=None keeps the coin resting on the table."""
    if lift is None:
        lift = edge_lift(angle)
    B.key(T.root, "rotation_euler", frame, (0, r(-angle), 0), interp=interp)
    B.key(T.root, "location", frame, (x, 0, -COIN_T / 2 + lift), interp=interp)


def edge_lift(angle_x):
    """Height needed so the tilted coin touches the table instead of sinking into it."""
    a = r(angle_x)
    return abs(math.sin(a)) * COIN_R + abs(math.cos(a)) * COIN_T / 2 - COIN_T / 2


# ------------------------------------------------------------------ cast
def sam_char(loc=(0, 0, 0.16), rot_z=0.0, helmet=True):
    c = B.Char("Sam", shirt="#7B5CD6", pants="#30333C", hair="#3A2414", hair_style="short", loc=loc, rot_z=rot_z, shirt2="#6246B8",
               skin="#D9A57B", shoes="#FF6B6B")
    if helmet:
        B.sphere("Sam_helm", 0.5, (0, 0.02, 0.62), "#FFD23F", parent=c.neck, scale=(1.0, 1.0, 0.75), material=B.mat("#FFD23F", rough=0.3))
        B.rbox("Sam_helmstripe", (0.12, 0.9, 0.06), (0, 0.02, 0.98), "#E63946", bevel=0.03, parent=c.neck)
    return c


def make_cat(name, loc=(0, 0, 0), rot_z=0.0, scale=1.0, color="#F2A65A"):
    R = B.empty(name, loc)
    R.rotation_euler = (0, 0, rot_z)
    R.scale = (scale,) * 3
    body = B.rbox(name + "_body", (0.4, 0.62, 0.36), (0, 0, 0.36), color, bevel=0.15, parent=R)
    for y in (-0.12, 0.1):
        B.rbox(name + "_stripe", (0.42, 0.07, 0.37), (0, y, 0.37), "#C9783A", bevel=0.04, parent=R)
    neck = B.empty(name + "_neck", (0, -0.3, 0.56), parent=R)
    h = B.rbox(name + "_head", (0.52, 0.44, 0.46), (0, -0.08, 0.12), "white", bevel=0.16, segs=4, parent=neck, material=B.face_material())
    h.color = B.col(color)
    h["expr"] = float(B.EXPRS.index("smug") * 3)
    h["face_w"] = 0.5
    h["face_h"] = 0.5
    h["face_z"] = -0.01
    for s in (-1, 1):
        B.cyl(name + "_ear", 0.11, 0.2, (s * 0.16, -0.06, 0.33), color, verts=4, r2=0.01, parent=neck, rot=(0, 0, r(45)), bevel=0.01)
        for wy in (0.0, 0.05):
            B.rbox(name + "_wh", (0.22, 0.01, 0.012), (s * 0.32, -0.31, 0.04 + wy), "white", bevel=0, parent=neck, rot=(0, s * 0.15, 0))
    B.rbox(name + "_nose", (0.06, 0.03, 0.04), (0, -0.31, 0.08), "#F28AA0", bevel=0.01, parent=neck)
    legs = []
    for x in (-0.11, 0.11):
        for y in (-0.2, 0.2):
            p = B.empty(name + "_lp", (x, y, 0.22), parent=R)
            B.rbox(name + "_leg", (0.13, 0.13, 0.22), (0, 0, -0.11), color, bevel=0.05, parent=p)
            legs.append(p)
    tail = B.empty(name + "_tailp", (0, 0.3, 0.45), parent=R)
    t1 = B.rbox(name + "_tail1", (0.08, 0.08, 0.4), (0, 0.05, 0.18), color, bevel=0.03, parent=tail, rot=(-0.3, 0, 0))
    t2 = B.rbox(name + "_tail2", (0.08, 0.08, 0.3), (0, 0.18, 0.48), "#C9783A", bevel=0.03, parent=tail, rot=(-0.9, 0, 0))
    return {"root": R, "head": h, "neck": neck, "tail": tail, "legs": legs}


def cat_expr(cat, frame, name, variant=0):
    B.key(cat["head"], '["expr"]', frame, float(B.EXPRS.index(name) * 3 + variant), interp="CONSTANT")


def cat_walk(cat, f0, f1, path, period=14):
    for f, p in path:
        B.key(cat["root"], "location", f, p)
    for f in range(f0, f1 + 1, 2):
        ph = 2 * math.pi * (f - f0) / period
        for i, lg in enumerate(cat["legs"]):
            s = math.sin(ph + (math.pi if i in (1, 2) else 0))
            B.key(lg, "rotation_euler", f, (r(30 * s), 0, 0))
        B.key(cat["tail"], "rotation_euler", f, (0, r(12 * math.sin(ph * 0.5)), 0))
    for lg in cat["legs"]:
        B.key(lg, "rotation_euler", f1 + 3, (0, 0, 0))


def cat_paw_push(cat, f, leg=0):
    lg = cat["legs"][leg]
    B.key(lg, "rotation_euler", f - 4, (0, 0, 0))
    B.key(lg, "rotation_euler", f, (r(-80), 0, 0))
    B.key(lg, "rotation_euler", f + 6, (r(-80), 0, 0))
    B.key(lg, "rotation_euler", f + 10, (0, 0, 0))


def grandma_char(loc, rot_z=0.0):
    return LS.grandma_char(loc, rot_z=rot_z)


def mayor_char(loc, rot_z=0.0, toupee=True):
    c = LS.mayor_char(loc, rot_z=rot_z)
    tp = None
    if toupee:
        # replace the top hat with a toupee: hide hat parts
        for o in c.neck.children:
            if o.name.startswith("Mayor_brim") or o.name.startswith("Mayor_top") or o.name.startswith("Mayor_band"):
                o.hide_render = True
        tp = B.rbox("toupee", (0.74, 0.62, 0.16), (0, 0.0, 0.7), "#5A3A22", bevel=0.07, parent=c.neck)
    return c, tp


def townsfolk(name, loc, rot_z=0.0, seed=0):
    return LS.townsfolk(name, loc, rot_z=rot_z, seed=seed)


def couch(name, loc, rot=(0, 0, 0)):
    R = B.empty(name, loc, rot=rot)
    B.rbox(name + "_seat", (2.4, 1.0, 0.45), (0, 0, 0.3), "#E63946", bevel=0.15, parent=R)
    B.rbox(name + "_back", (2.4, 0.3, 0.8), (0, 0.4, 0.8), "#E63946", bevel=0.15, parent=R)
    for s in (-1, 1):
        B.rbox(name + "_arm", (0.3, 1.0, 0.6), (s * 1.2, 0, 0.6), "#C1121F", bevel=0.12, parent=R)
    B.rbox(name + "_cush", (0.9, 0.7, 0.2), (-0.5, -0.05, 0.6), "#FFD23F", bevel=0.08, parent=R)
    return R


def hammock(name, loc, parent=None):
    R = B.empty(name, loc, parent=parent)
    net = B.cyl(name + "_net", 0.7, 3.4, (0, 0, -0.35), "#F4A261", verts=24, parent=R, rot=(0, r(90), 0), origin="center", bevel=0.02)
    net.scale = (0.32, 1.0, 1.0)
    for sx in (-1, 1):
        B.cyl(name + "_rope", 0.04, 1.5, (sx * 2.25, 0, 0.15), "#8A6A4A", verts=8, parent=R, rot=(0, r(sx * 55), 0), origin="center", bevel=0)
    return R


def bed_with_seatbelt(name, loc, rot_z=0.0):
    R = B.empty(name, loc, rot=(0, 0, rot_z))
    B.rbox(name + "_frame", (2.0, 3.2, 0.5), (0, 0, 0.0), "#B9773E", bevel=0.08, origin="bottom", parent=R)
    B.rbox(name + "_mat", (1.8, 3.0, 0.3), (0, 0, 0.5), "white", bevel=0.1, origin="bottom", parent=R)
    B.rbox(name + "_pil", (1.2, 0.6, 0.25), (0, 1.1, 0.8), "white", bevel=0.1, origin="bottom", parent=R)
    B.rbox(name + "_blanket", (1.84, 1.9, 0.12), (0, -0.4, 0.85), "#3A86FF", bevel=0.05, origin="bottom", parent=R)
    B.rbox(name + "_belt", (2.0, 0.22, 0.06), (0, -0.2, 1.02), "#30333C", bevel=0.02, parent=R)
    B.rbox(name + "_buckle", (0.3, 0.26, 0.08), (0.2, -0.2, 1.04), "#C9CED6", bevel=0.02, parent=R, material=B.mat("#C9CED6", metal=0.9, rough=0.3))
    return R


def chalkboard(loc, text, rot_z=0.0, lines_at=None):
    """lines_at: optional list of frames, one per text line -> each line pops on (written) at its frame."""
    R = B.empty("chalk", loc, rot=(0, 0, rot_z))
    B.rbox("cb_frame", (5.2, 0.2, 3.0), (0, 0, 0), "#8A5A33", bevel=0.06, parent=R)
    B.rbox("cb_board", (4.8, 0.22, 2.6), (0, -0.02, 0), "#1F3A2E", bevel=0.02, parent=R)
    if lines_at is None:
        B.text_obj("cb_t", text, size=0.42, loc=(0, -0.15, 0), rot=(r(90), 0, 0), color="white", extrude=0.0, parent=R,
                   font="PatrickHand-Regular.ttf", emit=0.4)
        return R
    lines = text.split("\n")
    for i, (ln, f) in enumerate(zip(lines, lines_at)):
        o = B.text_obj("cb_t", ln, size=0.42, loc=(0, -0.15, (len(lines) - 1) * 0.27 - i * 0.54), rot=(r(90), 0, 0), color="white",
                       extrude=0.0, parent=R, font="PatrickHand-Regular.ttf", emit=0.4)
        B.pop_in(o, f, dur=6, overshoot=1.08)
    return R


def magnet(loc, rot=(0, 0, 0)):
    R = B.empty("magnet", loc, rot=rot)
    for s in (-1, 1):
        B.rbox("mg_leg", (0.8, 0.8, 2.6), (s * 1.0, 0, 1.3), "#E63946", bevel=0.1, parent=R)
        B.rbox("mg_tip", (0.82, 0.82, 0.6), (s * 1.0, 0, 0.3), "#C9CED6", bevel=0.08, parent=R)
    B.rbox("mg_top", (2.8, 0.8, 0.8), (0, 0, 2.9), "#E63946", bevel=0.2, parent=R)
    return R


def medal_podium(loc):
    R = B.empty("podium", loc)
    B.rbox("pd", (1.6, 1.6, 1.0), (0, 0, 0), "#FFD23F", bevel=0.08, origin="bottom", parent=R)
    B.text_obj("pd1", "1", size=0.7, loc=(0, -0.82, 0.5), rot=(r(90), 0, 0), color="#B8860B", extrude=0.04, parent=R)
    return R


def seatbelt_pile(loc):
    R = B.empty("belts", loc)
    rng = random.Random(9)
    for i in range(6):
        B.rbox("sb", (1.0, 0.18, 0.05), (rng.uniform(-0.2, 0.2), rng.uniform(-0.2, 0.2), 0.06 * i), "#30333C", bevel=0.02, parent=R,
               rot=(0, 0, rng.uniform(-1, 1)))
    return R


def giant_hand(loc, rot=(0, 0, 0)):
    """A huge thumb + finger silhouette (only partly lit) that flicks the coin."""
    R = B.empty("hand", loc, rot=rot)
    skin = B.mat("#E2A97E", rough=0.6)
    B.rbox("palm", (60, 40, 25), (0, 30, 0), "skin", bevel=10, segs=4, parent=R, material=skin)
    B.rbox("thumb", (18, 50, 16), (0, -15, 2), "skin", bevel=7, segs=4, parent=R, material=skin)
    B.rbox("nail", (12, 10, 2), (0, -36, 10), "#F4D3C0", bevel=1.5, parent=R)
    return R
