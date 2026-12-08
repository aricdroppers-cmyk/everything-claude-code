"""Sets and cast for 'The Laughing Sun'. Reuses the shared toy town from the first story."""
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

LEO_HOUSE = (0.0, LS.NORTH_Y)
HILL = (70.0, 120.0)
SUN_HOME = (0.0, 420.0, 150.0)  # where the sun hangs in the sky (behind town, high)
SUN_R = 26.0


class Town:
    pass


# ------------------------------------------------------------------ sky / light
def sky(state="day"):
    """state: day | bright | dark | dawn"""
    if state == "day":
        B.sky_world(top="#2C7BEA", horizon="#B9E2FF", bottom="#DDF1FF", strength=1.0, light=0.55)
        s = B.sun(rot=(50, 0, -38), strength=2.7, angle=1.0)
    elif state == "bright":
        B.sky_world(top="#45A3FF", horizon="#FFF6C9", bottom="#FFF6D8", strength=1.25, light=0.75)
        s = B.sun(rot=(45, 0, -20), strength=3.6, color=(1.0, 0.95, 0.8), angle=1.5)
    elif state == "dawn":
        B.sky_world(top="#1B2155", horizon="#4B4C86", bottom="#2A2D5C", strength=1.0, light=0.35)
        s = B.sun(rot=(60, 0, -30), strength=0.8, color=(0.7, 0.75, 1.0), angle=2)
    else:  # dark: the sun never came up
        B.sky_world(top="#070A22", horizon="#1A1F4A", bottom="#11153A", strength=1.0, stars=True, light=0.3)
        s = B.sun(rot=(60, 0, -30), strength=0.7, color=(0.65, 0.72, 1.0), angle=2)
    return s


def build_town(state="day", center_props=True, seed=7):
    night = state in ("dark", "dawn")
    T = LS.build_town(night=night, mystery=False, tall_floors=3, gma_floors=2, gus_floors=1, mayor_floors=7,
                      bg_floors=(2, 3, 3, 4, 5, 6), dog_house=False, sky=False, center_props=center_props, seed=seed,
                      extra_avoid=[(HILL[0] - 42, HILL[0] + 42, HILL[1] - 42, HILL[1] + 42)])
    T.sun_light = sky(state)
    # keep clouds off the sun's face (seen from the street)
    import mathutils
    eye = mathutils.Vector((0, -5, 2))
    sd = (mathutils.Vector((0.0, 280.0, 135.0)) - eye).normalized()
    for c in getattr(T, "clouds", []):
        vs = c.data.vertices
        ctr = c.matrix_world @ (sum((v.co for v in vs), mathutils.Vector()) / max(1, len(vs)))
        v = (ctr - eye).normalized()
        if v.angle(sd) < math.radians(14):
            c.location.x += 80 if ctr.x >= 0 else -80
    mountains(night)
    T.hill = hill(night)
    return T


def mountains(night=False):
    rng = random.Random(3)
    cols = ["#7E6BC9", "#6A5BB8", "#8C7AD6", "#5F86C9"] if not night else ["#2B2860", "#25235A", "#302D6B", "#232F5E"]
    out = []
    for i in range(9):
        x = -260 + i * 65 + rng.uniform(-15, 15)
        y = 330 + rng.uniform(-30, 30)
        h = rng.uniform(70, 120)
        rad = rng.uniform(55, 80)
        m = B.cyl("mtn", rad, h, (x, y, 0), cols[i % len(cols)], verts=7, r2=rad * 0.12, bevel=0)
        m.rotation_euler = (0, 0, rng.uniform(0, 1))
        cap = B.cyl("snow", rad * 0.32, h * 0.22, (0, 0, h * 0.78), "white" if not night else "#9AA3D9", verts=7, r2=rad * 0.12, bevel=0, parent=m)
        out.append(m)
    return out


def hill(night=False):
    h = B.sphere("hill", 40, (HILL[0], HILL[1], -22), "#4FBF5A" if not night else "#1F4A3A", subdiv=4, scale=(1.0, 1.0, 0.85))
    return h


# ------------------------------------------------------------------ sun & moon characters
_SUN_MAT = None


def sun_face_material():
    """Face atlas material that glows (copy of the head material with emission)."""
    global _SUN_MAT
    if _SUN_MAT:
        return _SUN_MAT
    m = B.face_material().copy()
    m.name = "SunFace"
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    mix = [n for n in nt.nodes if n.type == "MIX"][0]
    nt.links.new(mix.outputs[2], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 1.15
    _SUN_MAT = m
    return m


class SunChar:
    """Big round sun with a face (atlas expressions) and a ring of rays. Faces -Y."""

    def __init__(self, name, loc, radius=SUN_R, color="#FFC93C", ray_color="#FF9F1C", glow=1.15):
        self.root = B.empty(name, loc)
        self.body = B.sphere(name + "_body", radius, (0, 0, 0), "white", subdiv=4, parent=self.root, material=sun_face_material())
        self.body.color = B.col(color)
        self.body["expr"] = float(B.EXPRS.index("neutral") * 3)
        self.body["face_w"] = radius * 1.9
        self.body["face_h"] = radius * 1.9
        self.body["face_z"] = radius * 0.05
        self.rays = B.empty(name + "_rays", (0, radius * 0.25, 0), parent=self.root)
        rm = B.mat(ray_color, emit=1.4)
        for i in range(12):
            a = i * math.tau / 12
            L = radius * (0.55 if i % 2 else 0.8)
            rr = B.cyl(name + "_ray", radius * 0.16, L, (0, 0, 0), ray_color, verts=12, r2=0.0, bevel=0, parent=self.rays, material=rm, origin="bottom")
            rr.location = (math.sin(a) * radius * 0.95, 0, math.cos(a) * radius * 0.95)
            rr.rotation_euler = (0, a, 0)
        self.radius = radius

    def expr(self, frame, name, variant=0):
        B.key(self.body, '["expr"]', frame, float(B.EXPRS.index(name) * 3 + variant), interp="CONSTANT")

    def spin_rays(self, f0, f1, turns=0.25):
        B.key(self.rays, "rotation_euler", f0, (0, 0, 0), interp="LINEAR")
        B.key(self.rays, "rotation_euler", f1, (0, r(360 * turns), 0), interp="LINEAR")

    def laugh(self, f0, f1, step=3, bounce=0.06):
        for i, f in enumerate(range(f0, f1, step)):
            self.expr(f, "laugh", i % 2)
            s = 1 + bounce * (1 if i % 2 else -0.4)
            B.key(self.root, "scale", f, (s, s, 1 / s))

    def yawn(self, f, dur=30):
        self.expr(f, "yawn")
        B.key(self.root, "scale", f, (1, 1, 1))
        B.key(self.root, "scale", f + dur // 2, (0.96, 0.96, 1.08))
        B.key(self.root, "scale", f + dur, (1, 1, 1))


def moon_char(name, loc, radius=8):
    m = B.sphere(name, radius, loc, "white", subdiv=4, material=B.face_material())
    m.color = B.col("#E9E4CC")
    m["expr"] = 0.0
    m["face_w"] = radius * 1.9
    m["face_h"] = radius * 1.9
    m["face_z"] = 0.0
    return m


# ------------------------------------------------------------------ cast
def leo_char(loc=(0, 0, 0.16), rot_z=0.0):
    c = B.Char("Leo", shirt="#FF8C42", pants="#3A5BA0", hair="#2B1B12", hair_style="short", loc=loc, rot_z=rot_z, shirt2="#F26B1D",
               skin="#E8B48A")
    B.rbox("Leo_star", (0.22, 0.03, 0.22), (0, -0.23, 0.45), "#FFE45C", bevel=0.02, parent=c.torso, rot=(0, r(45), 0))
    return c


def comedian_char(loc, rot_z=0.0):
    c = B.Char("Comic", shirt="#6A3FA0", pants="#2A2340", hair="#C9442E", hair_style="short", loc=loc, rot_z=rot_z, shirt2="white")
    B.rbox("bow", (0.3, 0.06, 0.12), (0, -0.24, 0.74), "red", bevel=0.03, parent=c.torso)
    mic = B.empty("mic", (0, -0.1, -0.78), parent=c.arm_r)
    B.cyl("mic_h", 0.05, 0.34, (0, 0, 0), "#333333", parent=mic, origin="bottom")
    B.sphere("mic_b", 0.1, (0, 0, 0.38), "#BBBBBB", parent=mic)
    mic.rotation_euler = (r(90), 0, 0)
    return c


def clown_char(name, loc, rot_z=0.0):
    c = B.Char(name, shirt="#FF4D6D", pants="#FFD23F", hair="#FF4D6D", hair_style="bald", loc=loc, rot_z=rot_z, shoes="#E63946",
               shirt2="#3BCEAC", skin="#FFF1E6")
    for i, (x, z, col) in enumerate(((-0.42, 0.45, "#3BCEAC"), (0.42, 0.45, "#FFD23F"), (-0.32, 0.72, "#3A86FF"), (0.32, 0.72, "#FF006E"), (0, 0.82, "#8338EC"))):
        B.sphere(name + "_afro", 0.2, (x, 0.05, z), col, parent=c.neck)
    B.sphere(name + "_nose", 0.09, (0, -0.33, 0.33), "#E63946", parent=c.neck, material=B.mat("#E63946", rough=0.2))
    return c


def rich_char(loc, rot_z=0.0):
    c = B.Char("Rich", shirt="#2B2B3A", pants="#1E1E28", hair="#D9D9D9", hair_style="short", hat="tophat", loc=loc, rot_z=rot_z,
               shirt2="#E8C547", belly=True)
    return c


def grandma_char(loc, rot_z=0.0):
    return LS.grandma_char(loc, rot_z=rot_z)


def mayor_char(loc, rot_z=0.0):
    return LS.mayor_char(loc, rot_z=rot_z)


def townsfolk(name, loc, rot_z=0.0, seed=0):
    return LS.townsfolk(name, loc, rot_z=rot_z, seed=seed)


def sunglasses(ch):
    for s in (-1, 1):
        B.rbox(ch.name + "_sg", (0.24, 0.04, 0.14), (s * 0.165, -0.33, 0.37), "black", bevel=0.03, parent=ch.neck,
               material=B.mat("#111111", rough=0.1))
    B.rbox(ch.name + "_sgb", (0.12, 0.03, 0.03), (0, -0.33, 0.4), "black", bevel=0.0, parent=ch.neck)


# ------------------------------------------------------------------ Noodle the goldfish
def fishbowl(name, loc, parent=None, scale=1.0):
    """Returns dict(root, fish, body, tail, bubbles_root). Bowl radius ~0.42 at scale 1."""
    R = B.empty(name, loc, parent=parent)
    R.scale = (scale,) * 3
    B.sphere(name + "_glass", 0.42, (0, 0, 0.4), "glass", subdiv=4, parent=R, material=B.mat("#DDF2FF", rough=0.03, alpha=0.18))
    B.sphere(name + "_water", 0.38, (0, 0, 0.37), "water", subdiv=4, parent=R, scale=(1, 1, 0.86), material=B.mat("#9BDCFF", rough=0.05, alpha=0.2))
    B.cyl(name + "_rim", 0.24, 0.04, (0, 0, 0.78), "#DDF2FF", verts=24, parent=R, material=B.mat("#DDF2FF", rough=0.03, alpha=0.4))
    B.cyl(name + "_gravel", 0.3, 0.06, (0, 0, 0.06), "#F4A261", verts=24, parent=R)
    fish = B.empty(name + "_fish", (0, 0, 0.4), parent=R)
    body = B.rbox(name + "_fbody", (0.3, 0.2, 0.22), (0, 0, 0), "white", bevel=0.09, segs=4, parent=fish, material=B.face_material())
    body.color = B.col("#FF7008")
    body["expr"] = 0.0
    body["face_w"] = 0.32
    body["face_h"] = 0.32
    body["face_z"] = 0.0
    tail = B.empty(name + "_tailp", (0, 0.1, 0), parent=fish)
    B.rbox(name + "_tail", (0.04, 0.2, 0.3), (0, 0.11, 0), "#FF5A00", bevel=0.02, parent=tail)
    B.rbox(name + "_fin", (0.03, 0.12, 0.1), (0, 0.02, 0.14), "#FF5A00", bevel=0.02, parent=fish)
    for sx in (-1, 1):
        B.rbox(name + "_pfin", (0.1, 0.06, 0.03), (sx * 0.17, 0.02, -0.04), "#FF5A00", bevel=0.01, parent=fish, rot=(0, r(sx * 30), 0))
    return {"root": R, "fish": fish, "body": body, "tail": tail}


def fish_swim(fb, f0, f1, amp=0.06):
    for f in range(f0, f1 + 1, 6):
        t = (f - f0) / 30
        B.key(fb["fish"], "location", f, (amp * math.sin(t * 1.7), 0, 0.4 + 0.03 * math.sin(t * 2.3)))
        B.key(fb["tail"], "rotation_euler", f, (0, 0, r(25 * math.sin(t * 9))))


def fish_expr(fb, frame, name, variant=0):
    B.key(fb["body"], '["expr"]', frame, float(B.EXPRS.index(name) * 3 + variant), interp="CONSTANT")


def bubbles(name, origin, f0, f1, n=8, parent=None, spread=0.12, rise=0.5, size=0.04, seed=0):
    rng = random.Random(seed)
    m = B.mat("#E8F8FF", rough=0.05, alpha=0.5)
    for i in range(n):
        b = B.sphere(name, size * rng.uniform(0.7, 1.4), origin, "white", subdiv=2, parent=parent, material=m)
        st = f0 + rng.randint(0, max(1, f1 - f0 - 15))
        x0 = origin[0] + rng.uniform(-spread, spread)
        B.key(b, "location", f0, (x0, origin[1], origin[2]))
        B.key(b, "location", st, (x0, origin[1], origin[2]))
        B.key(b, "location", st + 18, (x0 + rng.uniform(-0.05, 0.05), origin[1], origin[2] + rise))
        B.key(b, "scale", f0, (0.01,) * 3, interp="CONSTANT")
        B.key(b, "scale", st, (1,) * 3, interp="CONSTANT")
        B.key(b, "scale", st + 18, (0.01,) * 3, interp="CONSTANT")


# ------------------------------------------------------------------ props
def stage(loc, rot_z=0.0):
    R = B.empty("stage", loc)
    R.rotation_euler = (0, 0, rot_z)
    B.rbox("stage_fl", (4.5, 3.0, 0.5), (0, 0, 0), "#B9773E", bevel=0.06, origin="bottom", parent=R)
    B.rbox("stage_bk", (4.5, 0.2, 3.2), (0, 1.4, 0.5), "#C0283C", bevel=0.05, origin="bottom", parent=R)
    t = B.text_obj("stage_t", "COMEDY", size=0.55, loc=(0, 1.28, 3.0), rot=(r(90), 0, 0), color="#FFD447", extrude=0.04, parent=R, emit=0.8)
    for x in (-1.6, -0.8, 0, 0.8, 1.6):
        B.sphere("bulb", 0.09, (x, 1.28, 3.55), "#FFF3B0", parent=R, material=B.mat("#FFF3B0", emit=3))
    return R


def joke_machine(loc, rot_z=0.0):
    R = B.empty("jokemachine", loc)
    R.rotation_euler = (0, 0, rot_z)
    B.rbox("jm_body", (1.6, 1.2, 2.0), (0, 0, 0), "#3A86FF", bevel=0.12, origin="bottom", parent=R)
    B.rbox("jm_top", (1.0, 0.8, 0.5), (0, 0, 2.0), "#FF006E", bevel=0.1, origin="bottom", parent=R)
    B.text_obj("jm_t", "JOKE-O-\nMATIC", size=0.22, loc=(0, -0.62, 1.4), rot=(r(90), 0, 0), color="#FFE45C", extrude=0.02, parent=R, emit=0.6)
    B.rbox("jm_slot", (0.8, 0.06, 0.12), (0, -0.6, 0.7), "black", bevel=0.02, parent=R)
    B.cyl("jm_light", 0.12, 0.2, (0, 0, 2.5), "red", parent=R, material=B.mat("#FF3B3B", emit=3))
    return R


def paper(name, loc, rot=(0, 0, 0)):
    return B.rbox(name, (0.4, 0.02, 0.5), loc, "white", bevel=0.01, rot=rot)


def cannon(loc, rot_z=0.0):
    R = B.empty("cannon", loc)
    R.rotation_euler = (0, 0, rot_z)
    barrel = B.cyl("cn_barrel", 0.55, 3.0, (0, 0, 1.0), "#30333C", verts=24, parent=R, origin="bottom", rot=(r(-55), 0, 0))
    B.cyl("cn_band", 0.6, 0.25, (0, 0, 2.6), "#E63946", verts=24, parent=barrel, origin="bottom")
    for s in (-1, 1):
        B.cyl("cn_wheel", 0.7, 0.2, (s * 0.7, 0, 0.7), "#B9773E", verts=20, parent=R, rot=(0, r(90), 0), origin="center")
    return R, barrel


def banana(name, loc, rot_z=0.0):
    R = B.empty(name, loc)
    R.rotation_euler = (0, 0, rot_z)
    for i in range(5):
        a = (i - 2) * 0.28
        B.rbox(name + "_s", (0.12, 0.2, 0.08), (math.sin(a) * 0.35, -math.cos(a) * 0.35 + 0.35, 0.04), "#FFE135", bevel=0.03, parent=R,
               rot=(0, 0, a))
    return R


def owl(name, loc, rot_z=0.0):
    R = B.empty(name, loc)
    R.rotation_euler = (0, 0, rot_z)
    B.rbox(name + "_body", (0.5, 0.42, 0.55), (0, 0, 0.3), "#8A5A33", bevel=0.18, parent=R)
    B.rbox(name + "_belly", (0.34, 0.05, 0.36), (0, -0.21, 0.26), "#D9B48A", bevel=0.1, parent=R)
    head = B.rbox(name + "_head", (0.56, 0.46, 0.44), (0, 0, 0.78), "white", bevel=0.18, segs=4, parent=R, material=B.face_material())
    head.color = B.col("#A0703F")
    head["expr"] = float(B.EXPRS.index("bored") * 3)
    head["face_w"] = 0.62
    head["face_h"] = 0.62
    head["face_z"] = 0.0
    for s in (-1, 1):
        B.rbox(name + "_tuft", (0.1, 0.1, 0.2), (s * 0.2, 0, 1.03), "#6B4424", bevel=0.03, parent=R, rot=(0, s * 0.4, 0))
        B.rbox(name + "_wing", (0.1, 0.34, 0.4), (s * 0.28, 0, 0.3), "#6B4424", bevel=0.05, parent=R)
    B.rbox(name + "_beak", (0.08, 0.08, 0.1), (0, -0.25, 0.72), "#F4A261", bevel=0.02, parent=R)
    return R, head


def alarm_clock(loc, rot_z=0.0):
    R = B.empty("alarm", loc)
    R.rotation_euler = (0, 0, rot_z)
    c = B.cyl("al_body", 0.28, 0.16, (0, 0, 0.32), "#E63946", verts=32, parent=R, rot=(r(90), 0, 0), origin="center")
    B.cyl("al_face", 0.23, 0.02, (0, -0.09, 0.32), "white", verts=32, parent=R, rot=(r(90), 0, 0), origin="center")
    for s in (-1, 1):
        B.sphere("al_bell", 0.11, (s * 0.2, 0, 0.6), "#FFD23F", parent=R)
        B.rbox("al_leg", (0.05, 0.05, 0.12), (s * 0.15, 0, 0.06), "#333333", bevel=0.01, parent=R)
    hand = B.rbox("al_hand", (0.02, 0.01, 0.16), (0.04, -0.11, 0.38), "black", bevel=0, parent=R, rot=(0, r(-30), 0))
    return R


def bedroom_window_scene():
    """Simple bedroom corner with a window (for the 'sun didn't come up' beat)."""
    R = B.empty("broom", (0, 0, 0))
    B.rbox("br_fl", (8, 8, 0.2), (0, 0, -0.2), "#6B4FA8", bevel=0.02, origin="bottom", parent=R)
    B.rbox("br_wall", (8, 0.3, 5), (0, 2.5, 0), "#F2D7A6", bevel=0.02, origin="bottom", parent=R)
    B.rbox("br_win", (2.4, 0.1, 2.0), (0.6, 2.36, 2.6), "#1A2A6A", bevel=0.02, parent=R, material=B.mat("#1A2A6A", emit=0.6))
    B.rbox("br_wfr", (2.7, 0.14, 2.3), (0.6, 2.4, 2.6), "white", bevel=0.03, parent=R)
    B.rbox("br_bed", (2.6, 3.4, 0.6), (-2.2, 0.4, 0), "#3A5BA0", bevel=0.1, origin="bottom", parent=R)
    B.rbox("br_pil", (1.4, 0.6, 0.3), (-2.2, 1.7, 0.6), "white", bevel=0.1, origin="bottom", parent=R)
    B.rbox("br_table", (0.9, 0.7, 0.8), (-0.2, 1.6, 0), "#B9773E", bevel=0.05, origin="bottom", parent=R)
    return R
