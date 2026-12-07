"""Props for 'The Liar Tower': rocket, moon, cake, megaphone, interiors, bedroom, phone feed."""
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "..", "src"))
import blib as B  # noqa: E402

bpy = B.bpy
r = math.radians


def rocket(loc, scale=1.0):
    R = B.empty("rocket", loc)
    R.scale = (scale,) * 3
    B.cyl("rk_body", 1.0, 4.2, (0, 0, 0.8), "white", verts=32, parent=R, bevel=0.08)
    B.cyl("rk_band", 1.02, 0.4, (0, 0, 3.2), "red", verts=32, parent=R, bevel=0.03)
    B.cyl("rk_nose", 1.0, 1.4, (0, 0, 5.0), "red", verts=32, r2=0.05, parent=R, bevel=0.05)
    for i in range(4):
        a = i * math.pi / 2
        B.rbox("rk_fin", (0.18, 1.0, 1.6), (math.cos(a) * 1.05, math.sin(a) * 1.05, 1.2), "red", bevel=0.06, parent=R, rot=(0, 0, a + math.pi / 2))
    B.cyl("rk_win", 0.42, 0.1, (0, -0.98, 3.9), "glass", verts=24, parent=R, rot=(math.pi / 2, 0, 0), origin="center",
          material=B.mat("#9FD8FF", rough=0.05, alpha=0.25))
    B.cyl("rk_ring", 0.5, 0.08, (0, -0.95, 3.9), "gold", verts=24, parent=R, rot=(math.pi / 2, 0, 0), origin="center")
    flame = B.empty("rk_flame", (0, 0, 0.8), parent=R)
    B.cyl("fl1", 0.75, 2.2, (0, 0, 0), "#FFB020", verts=20, r2=0.02, parent=flame, rot=(math.pi, 0, 0), material=B.mat("#FFB020", emit=6.0), bevel=0)
    B.cyl("fl2", 0.45, 1.4, (0, 0, 0), "#FFF2B0", verts=20, r2=0.02, parent=flame, rot=(math.pi, 0, 0), material=B.mat("#FFF6CC", emit=10.0), bevel=0)
    return R, flame


def smoke_puffs(center, f_start, f_end, n=14, spread=3.0, seed=1):
    rng = random.Random(seed)
    m = B.mat("#F2F2F2", rough=0.9, emit=0.15)
    for i in range(n):
        f = f_start + int((f_end - f_start) * i / n)
        p = B.sphere("puff", 1.0, (center[0] + rng.uniform(-1, 1), center[1] + rng.uniform(-1, 1), center[2]), material=m, subdiv=2)
        s = rng.uniform(0.8, 1.6)
        B.key(p, "scale", f - 1, (0.01, 0.01, 0.01))
        B.key(p, "scale", f + 18, (s * 1.6, s * 1.6, s * 1.2))
        B.key(p, "location", f - 1, tuple(p.location))
        B.key(p, "location", f + 30, (p.location.x + rng.uniform(-spread, spread), p.location.y + rng.uniform(-spread, spread), p.location.z + rng.uniform(0.3, 1.5)))


def moon(loc, radius=60, scale=6, emit=0.55):
    """Moon: smooth surface with scattered craters (voronoi pits) and darker maria (noise)."""
    m = bpy.data.materials.new("Moon")
    m.use_nodes = True
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    b = N["Principled BSDF"]
    vor = N.new("ShaderNodeTexVoronoi")
    vor.inputs["Scale"].default_value = scale
    vor.inputs["Randomness"].default_value = 1.0
    hr = N.new("ShaderNodeValToRGB")  # crater profile: pit, rim, flat
    e = hr.color_ramp.elements
    e[0].position, e[0].color = 0.0, (0.0, 0.0, 0.0, 1)
    e[1].position, e[1].color = 0.22, (0.75, 0.75, 0.75, 1)
    e3 = hr.color_ramp.elements.new(0.16)
    e3.color = (1.0, 1.0, 1.0, 1)
    e[1].position = 0.24
    L.new(vor.outputs["Distance"], hr.inputs["Fac"])
    noi = N.new("ShaderNodeTexNoise")
    noi.inputs["Scale"].default_value = 2.2
    noi.inputs["Detail"].default_value = 4
    cr = N.new("ShaderNodeValToRGB")
    cr.color_ramp.elements[0].position = 0.45
    cr.color_ramp.elements[0].color = B.col("#BDB59C")
    cr.color_ramp.elements[1].position = 0.6
    cr.color_ramp.elements[1].color = B.col("#F2EDD8")
    L.new(noi.outputs["Fac"], cr.inputs["Fac"])
    mul = N.new("ShaderNodeMix")
    mul.data_type = "RGBA"
    mul.blend_type = "MULTIPLY"
    mul.inputs[0].default_value = 0.25
    L.new(cr.outputs["Color"], mul.inputs[6])
    L.new(hr.outputs["Color"], mul.inputs[7])
    L.new(mul.outputs[2], b.inputs["Base Color"])
    L.new(mul.outputs[2], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = emit
    b.inputs["Roughness"].default_value = 0.9
    bump = N.new("ShaderNodeBump")
    bump.inputs["Strength"].default_value = 0.35
    L.new(hr.outputs["Color"], bump.inputs["Height"])
    L.new(bump.outputs["Normal"], b.inputs["Normal"])
    return B.sphere("moon", radius, loc, material=m, subdiv=5)


def cake(loc, parent=None):
    R = B.empty("cake", loc, parent=parent)
    B.cyl("table", 0.6, 0.05, (0, 0, 0.75), "white", parent=R)
    B.cyl("tleg", 0.06, 0.75, (0, 0, 0), "white", parent=R)
    B.cyl("c1", 0.45, 0.3, (0, 0, 0.8), "pink", parent=R, verts=32, bevel=0.05)
    B.cyl("c2", 0.32, 0.25, (0, 0, 1.1), "white", parent=R, verts=32, bevel=0.05)
    t = B.text_obj("age", "29", size=0.62, loc=(0, 0, 1.6), rot=(r(90), 0, 0), color="gold", extrude=0.08, parent=R)
    for x in (-0.17, 0.17):
        B.cyl("wick", 0.01, 0.08, (x, 0, 1.9), "black", parent=R, bevel=0)
        B.sphere("flame", 0.06, (x, 0, 2.02), "#FF9A2A", parent=R, material=B.mat("#FF9A2A", emit=3.0), scale=(1, 1, 1.7))
    return R


def megaphone(parent, loc=(0, -0.2, -0.75)):
    m = B.cyl("mega", 0.32, 0.7, loc, "red", verts=20, r2=0.1, parent=parent, rot=(r(90), 0, 0), origin="center", bevel=0.02)
    B.cyl("mega_rim", 0.34, 0.05, (0, 0, -0.35), "white", verts=20, parent=m, origin="center", bevel=0)
    return m


def wall_text(name, body, loc, size=0.5, color="white", font="Poppins-Black.ttf", rot=(r(90), 0, 0), emit=0.0, extrude=0.03):
    return B.text_obj(name, body, size=size, loc=loc, rot=rot, color=color, extrude=extrude, font=font, emit=emit)


def room(name, z, number, wall="#6B4FA8", floor="#3E2E6E", w=14, d=10, h=6):
    """Open-front room at height z; back wall at y=+d/2. Returns root empty."""
    R = B.empty(name, (0, 0, z))
    B.rbox(name + "_fl", (w, d, 0.4), (0, 0, -0.4), floor, bevel=0.05, origin="bottom", parent=R)
    B.rbox(name + "_bk", (w, 0.4, h), (0, d / 2, 0), wall, bevel=0.05, origin="bottom", parent=R)
    B.rbox(name + "_lw", (0.4, d, h), (-w / 2, 0, 0), wall, bevel=0.05, origin="bottom", parent=R)
    B.rbox(name + "_rw", (0.4, d, h), (w / 2, 0, 0), wall, bevel=0.05, origin="bottom", parent=R)
    B.rbox(name + "_cl", (w, d, 0.3), (0, 0, h), "#2B1C5C", bevel=0.05, origin="bottom", parent=R)
    # stairs going up along the right wall
    for i in range(10):
        B.rbox(name + "_st", (2.2, 0.8, 0.3), (w / 2 - 1.4, d / 2 - 0.6 - i * 0.75, i * 0.55), "#8A6BC8", bevel=0.04, origin="bottom", parent=R)
    # window on left wall with night sky
    B.rbox(name + "_win", (0.1, 2.4, 2.0), (-w / 2 + 0.22, -1.0, 2.6), "#1A2A6A", bevel=0.02, parent=R, material=B.mat("#22307A", emit=1.2))
    B.rbox(name + "_wfr", (0.14, 2.7, 2.3), (-w / 2 + 0.2, -1.0, 2.6), "white", bevel=0.03, parent=R)
    # big floor number
    t = B.text_obj(name + "_num", f"FLOOR {number}", size=0.9, loc=(0, d / 2 - 0.22, 4.6), rot=(r(90), 0, 0), color="#FFD447", extrude=0.06,
                   parent=R, emit=0.6)
    lamp = B.point_light((0, -1, h - 0.8), energy=900, color=(1.0, 0.85, 0.65), radius=0.6)
    lamp.parent = R
    return R


def sign_board(name, text, loc, parent=None, w=6.0, h=1.5, color="white", ink="#E23B33", size=0.42):
    b = B.rbox(name, (w, 0.15, h), loc, color, bevel=0.06, parent=parent, material=B.mat(color, emit=0.35))
    lines = text.split("\n")
    for i, ln in enumerate(lines):
        B.text_obj(name + "_t", ln, size=size, loc=(0, -0.1, (len(lines) - 1) * size * 0.6 - i * size * 1.2), rot=(r(90), 0, 0),
                   color=ink, extrude=0.02, parent=b)
    return b


def scroll_paper(parent, origin=(0, 0, 0)):
    """Long unrolled 'terms and conditions' paper snaking on the floor."""
    R = B.empty("scroll", origin, parent=parent)
    m = B.mat("#FBFAF2", rough=0.7)
    pts = [(-5, -3), (-2, -3.5), (1, -2.8), (3.5, -3.6), (5, -2.0), (3, -0.5), (0, -1.0), (-3, -0.3)]
    for i in range(len(pts) - 1):
        a, b = pts[i], pts[i + 1]
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        ang = math.atan2(b[1] - a[1], b[0] - a[0])
        B.rbox("paper", (L + 0.2, 1.0, 0.04), ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 0.02 + i * 0.01), "white", bevel=0.01, parent=R, rot=(0, 0, ang), material=m)
        for k in range(4):  # text lines
            B.rbox("pl", (L * 0.8, 0.05, 0.01), ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2, 0.05 + i * 0.01), "#9AA0AA", bevel=0, parent=R,
                   rot=(0, 0, ang)).location.z += 0
    roll = B.cyl("roll", 0.45, 1.1, (-3.2, -0.3, 0.45), "white", verts=24, parent=R, rot=(r(90), 0, 0), origin="center", material=m)
    return R


def wall_clock(parent, loc):
    c = B.cyl("clock", 1.1, 0.15, loc, "white", verts=40, parent=parent, rot=(r(90), 0, 0), origin="center", bevel=0.04)
    B.cyl("clockrim", 1.18, 0.12, (0, 0, -0.04), "#E23B33", verts=40, parent=c, origin="center", bevel=0.03)
    hand_p = B.empty("hand_p", (0, 0, 0.1), parent=c)
    B.rbox("hand", (0.08, 0.9, 0.04), (0, 0.4, 0), "black", bevel=0, parent=hand_p)
    hand_m = B.empty("hand_m", (0, 0, 0.11), parent=c)
    B.rbox("hand2", (0.1, 0.6, 0.04), (0, 0.27, 0), "black", bevel=0, parent=hand_m)
    return c, hand_p, hand_m


def treadmill(parent, loc):
    R = B.empty("treadmill", loc, parent=parent)
    B.rbox("tm_base", (1.4, 3.2, 0.35), (0, 0, 0), "#30333C", bevel=0.08, origin="bottom", parent=R)
    B.rbox("tm_belt", (1.1, 3.0, 0.05), (0, 0, 0.35), "#1E1F24", bevel=0.02, origin="bottom", parent=R)
    for s in (-1, 1):
        B.rbox("tm_post", (0.12, 0.12, 1.4), (s * 0.6, -1.4, 0.35), "#B9BEC7", bevel=0.03, origin="bottom", parent=R)
    B.rbox("tm_panel", (1.4, 0.4, 0.4), (0, -1.45, 1.7), "#30333C", bevel=0.06, parent=R)
    # cobwebs (thin white lines)
    m = B.mat("#FFFFFF", rough=0.9, emit=0.2)
    for i in range(6):
        a = i * 0.4
        B.rbox("web", (0.02, 0.9, 0.02), (0.5, -1.3, 1.6), "white", bevel=0, parent=R, rot=(a, 0, 0.6), material=m)
    # dust/clothes hanging
    B.rbox("towel", (0.9, 0.05, 0.7), (0, -1.47, 1.2), "#E04A6A", bevel=0.03, parent=R)
    return R


def feed_texture(path, w=270, h=2400, seed=5):
    """Tall scrolling 'video feed' texture for the phone."""
    if os.path.exists(path):
        return path
    from PIL import Image, ImageDraw
    rng = random.Random(seed)
    im = Image.new("RGB", (w, h), (18, 18, 22))
    d = ImageDraw.Draw(im)
    y = 0
    cols = [(255, 90, 90), (90, 170, 255), (255, 210, 70), (120, 220, 120), (200, 120, 255), (255, 150, 60), (60, 220, 210)]
    while y < h:
        hh = 420
        c = rng.choice(cols)
        d.rounded_rectangle([10, y + 10, w - 10, y + hh - 10], 18, fill=c)
        d.ellipse([w // 2 - 50, y + 140, w // 2 + 50, y + 240], fill=(255, 255, 255))
        d.polygon([(w // 2 - 15, y + 165), (w // 2 - 15, y + 215), (w // 2 + 25, y + 190)], fill=c)
        for k in range(3):
            d.rounded_rectangle([20, y + hh - 90 + k * 22, 20 + rng.randint(80, 200), y + hh - 76 + k * 22], 6, fill=(255, 255, 255))
        y += hh
    im.save(path)
    return path


def phone(loc, rot=(0, 0, 0), parent=None, feed=None, scroll=None):
    """Phone with emissive screen; if scroll=(f0,f1) the feed texture scrolls."""
    R = B.empty("phone", loc, parent=parent, rot=rot)
    B.rbox("ph_body", (0.5, 0.06, 1.0), (0, 0, 0), "#1E1F24", bevel=0.06, parent=R)
    m = bpy.data.materials.new("Screen")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0, 0, 0, 1)
    em = None
    if feed:
        tc = nt.nodes.new("ShaderNodeTexCoord")
        mp = nt.nodes.new("ShaderNodeMapping")
        tex = nt.nodes.new("ShaderNodeTexImage")
        tex.image = bpy.data.images.load(feed, check_existing=True)
        tex.extension = "REPEAT"
        nt.links.new(tc.outputs["UV"], mp.inputs["Vector"])
        nt.links.new(mp.outputs["Vector"], tex.inputs["Vector"])
        nt.links.new(tex.outputs["Color"], b.inputs["Emission Color"])
        mp.inputs["Scale"].default_value = (1, 0.18, 1)
        if scroll:
            f0, f1 = scroll
            loc_in = mp.inputs["Location"]
            loc_in.default_value = (0, 0, 0)
            loc_in.keyframe_insert("default_value", frame=f0)
            loc_in.default_value = (0, 3.0, 0)
            loc_in.keyframe_insert("default_value", frame=f1)
            for fc in nt.animation_data.action.fcurves:
                for kp in fc.keyframe_points:
                    kp.interpolation = "LINEAR"
    else:
        b.inputs["Emission Color"].default_value = (0.6, 0.8, 1, 1)
    b.inputs["Emission Strength"].default_value = 3.0
    # screen plane with UVs
    me = bpy.data.meshes.new("scr")
    me.from_pydata([(-0.22, 0, -0.46), (0.22, 0, -0.46), (0.22, 0, 0.46), (-0.22, 0, 0.46)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new()
    for i, c in enumerate([(0, 0), (1, 0), (1, 1), (0, 1)]):
        uv.data[i].uv = c
    s = B.link(bpy.data.objects.new("screen", me))
    s.parent = R
    s.location = (0, -0.035, 0)
    s.data.materials.append(m)
    return R


def bedroom(loc=(0, 0, 0)):
    R = B.empty("bedroom", loc)
    B.rbox("br_floor", (10, 9, 0.3), (0, 0, -0.3), "#6E4A8E", bevel=0.04, origin="bottom", parent=R)
    B.rbox("br_back", (10, 0.3, 5), (0, 4.5, 0), "#3B3477", bevel=0.04, origin="bottom", parent=R)
    B.rbox("br_left", (0.3, 9, 5), (-5, 0, 0), "#3B3477", bevel=0.04, origin="bottom", parent=R)
    B.rbox("br_right", (0.3, 9, 5), (5, 0, 0), "#3B3477", bevel=0.04, origin="bottom", parent=R)
    B.rbox("rug", (4, 3, 0.05), (-0.5, -1.0, 0), "#E04A6A", bevel=0.02, origin="bottom", parent=R)
    # bed
    bed = B.empty("bed", (1.5, 2.2, 0), parent=R)
    B.rbox("bed_frame", (3.0, 4.4, 0.6), (0, 0, 0), "#8A5A33", bevel=0.08, origin="bottom", parent=bed)
    B.rbox("bed_head", (3.0, 0.3, 1.6), (0, 2.1, 0), "#8A5A33", bevel=0.08, origin="bottom", parent=bed)
    B.rbox("mattress", (2.8, 4.1, 0.35), (0, 0, 0.6), "white", bevel=0.12, origin="bottom", parent=bed)
    B.rbox("blanket", (2.9, 2.8, 0.3), (0, -0.7, 0.75), "#2F6FD6", bevel=0.14, origin="bottom", parent=bed)
    B.rbox("pillow", (1.8, 0.9, 0.35), (0, 1.5, 0.92), "white", bevel=0.15, origin="bottom", parent=bed)
    # nightstand + lamp off
    ns = B.rbox("nightstand", (1.0, 1.0, 0.9), (-0.8, 3.6, 0), "#B9773E", bevel=0.06, origin="bottom", parent=R)
    # big window with moon light
    B.rbox("br_win", (3.2, 0.1, 2.6), (-2.5, 4.32, 2.6), "white", bevel=0.02, parent=R, material=B.mat("#1C2A66", emit=1.0))
    B.rbox("br_wfr", (3.5, 0.2, 2.9), (-2.5, 4.38, 2.6), "white", bevel=0.04, parent=R)
    B.rbox("br_wx", (0.1, 0.25, 2.6), (-2.5, 4.3, 2.6), "white", bevel=0, parent=R)
    # posters
    B.rbox("poster", (1.2, 0.05, 1.6), (3.2, 4.33, 2.8), "#FFD447", bevel=0.02, parent=R)
    B.rbox("poster2", (1.0, 0.05, 1.0), (4.8, 2.0, 2.6), "#58C7FF", bevel=0.02, parent=R, rot=(0, 0, r(90)))
    return R, bed
