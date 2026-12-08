"""Blender helper library for 'In this town' shorts (runs inside Blender 4.2).

Toy-like low-poly world: rounded boxes, blocky characters with atlas faces,
stackable buildings (array modifiers so towers can grow), town dressing, sky,
camera helpers and keyframe utilities.
"""
import math
import os
import random

import bmesh
import bpy
from mathutils import Euler, Vector

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSETS = os.path.join(ROOT, "assets")
FPS = 30
EXPRS = ["neutral", "happy", "surprised", "smug", "worried", "determined", "suspicious", "shocked", "proud", "bored", "laugh", "yawn"]
ATLAS_ROWS = 6

# ---------------------------------------------------------------- palette
def shash(s):
    """Stable string hash (Python's hash() is randomised per process -> chunks rendered in different processes
    would disagree on 'random' shapes/blinks)."""
    import zlib
    return zlib.crc32(str(s).encode()) & 0xFFFF


def hex2lin(h):
    h = h.lstrip("#")
    c = [int(h[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    return tuple(((x + 0.055) / 1.055) ** 2.4 if x > 0.04045 else x / 12.92 for x in c) + (1.0,)


PAL = {
    "grass": "#6CCB3C", "grass2": "#5AB830", "road": "#6E727B", "sidewalk": "#E9E4D8", "line": "#F7D23E",
    "white": "#F7F5F0", "red": "#E23B33", "blue": "#2F6FD6", "navy": "#1F3D8C", "cream": "#F3E3B0",
    "pink": "#F4A8BC", "mint": "#9FE0C8", "yellow": "#FFD447", "orange": "#F59A3B", "purple": "#8A5CD6",
    "lilac": "#C9B3F2", "wood": "#B9773E", "darkwood": "#7A4A26", "skin": "#F2C9A0", "skin2": "#C98B5E",
    "skin3": "#8D5A3B", "hair": "#5B3A21", "hairblack": "#2A2220", "grey": "#B9BEC7", "leaf": "#4FB848",
    "leaf2": "#3E9E3C", "trunk": "#8A5A33", "glass": "#BFE6FF", "teal": "#2BB3B1", "brick": "#B5523B",
    "gold": "#FFC21A", "black": "#26262B", "stone": "#C9C4BA", "lime": "#B5E61D",
}


def col(name_or_hex):
    if isinstance(name_or_hex, tuple):
        return name_or_hex
    return hex2lin(PAL.get(name_or_hex, name_or_hex))


# ---------------------------------------------------------------- scene setup
def reset_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc = bpy.context.scene
    sc.render.fps = FPS
    return sc


def setup_render(res=(540, 960), samples=12, engine="BLENDER_EEVEE_NEXT", look="None", view="Standard", exposure=0.0):
    sc = bpy.context.scene
    sc.render.engine = engine
    sc.render.resolution_x, sc.render.resolution_y = res
    sc.render.resolution_percentage = 100
    sc.render.image_settings.file_format = "PNG"
    sc.render.image_settings.color_mode = "RGB"
    sc.render.film_transparent = False
    sc.view_settings.view_transform = view
    sc.view_settings.exposure = exposure
    try:
        sc.view_settings.look = look
    except TypeError:
        pass
    if engine == "BLENDER_EEVEE_NEXT":
        ee = sc.eevee
        ee.taa_render_samples = samples
        ee.use_shadows = True
        ee.shadow_ray_count = 1
        ee.shadow_step_count = 4
        ee.use_raytracing = False
        ee.fast_gi_method = "GLOBAL_ILLUMINATION"
        ee.fast_gi_quality = 0.25
        ee.shadow_resolution_scale = 0.5
        ee.use_gtao = True
        ee.gtao_distance = 1.5
        ee.use_volumetric_shadows = False
        ee.volumetric_tile_size = "16"
        E = os.environ
        if "EE_SAMPLES" in E:
            ee.taa_render_samples = int(E["EE_SAMPLES"])
        if "EE_GI" in E:
            ee.fast_gi_method = E["EE_GI"]
        if "EE_GIQ" in E:
            ee.fast_gi_quality = float(E["EE_GIQ"])
        if "EE_SHADOW" in E:
            ee.shadow_resolution_scale = float(E["EE_SHADOW"])
        if "EE_STEPS" in E:
            ee.shadow_step_count = int(E["EE_STEPS"])
        if "EE_NOSHADOW" in E:
            ee.use_shadows = False
        if "EE_RES" in E:
            sc.render.resolution_percentage = int(E["EE_RES"])
        if "EE_GTAO" in E:
            ee.use_gtao = E["EE_GTAO"] == "1"
    elif engine == "BLENDER_WORKBENCH":
        sh = sc.display.shading
        sh.light = "STUDIO"
        sh.color_type = "MATERIAL"
        sh.show_shadows = True
        sh.show_cavity = True
    sc.render.use_motion_blur = False
    return sc


def setup_compositor(glare=True, vignette=0.0):
    sc = bpy.context.scene
    if os.environ.get("EE_NOCOMP") == "1":
        sc.use_nodes = False
        return
    if os.environ.get("EE_GLAREQ"):
        glare_q = os.environ["EE_GLAREQ"]
    else:
        glare_q = "MEDIUM"
    sc.use_nodes = True
    nt = sc.node_tree
    for n in list(nt.nodes):
        nt.nodes.remove(n)
    rl = nt.nodes.new("CompositorNodeRLayers")
    out = nt.nodes.new("CompositorNodeComposite")
    last = rl.outputs["Image"]
    if glare:
        g = nt.nodes.new("CompositorNodeGlare")
        g.glare_type = "FOG_GLOW"
        g.quality = glare_q
        g.threshold = 1.2
        g.size = 7
        g.mix = -0.75
        nt.links.new(last, g.inputs["Image"])
        last = g.outputs["Image"]
    nt.links.new(last, out.inputs["Image"])


def sky_world(top="#2F7FE8", horizon="#BFE6FF", bottom="#DDEFFF", strength=1.0, stars=False, light=0.55):
    w = bpy.data.worlds.new("Sky")
    bpy.context.scene.world = w
    w.use_nodes = True
    nt = w.node_tree
    nt.nodes.clear()
    tc = nt.nodes.new("ShaderNodeTexCoord")
    sep = nt.nodes.new("ShaderNodeSeparateXYZ")
    nt.links.new(tc.outputs["Generated"], sep.inputs[0])
    ramp = nt.nodes.new("ShaderNodeValToRGB")
    # Generated for world == normalized view direction; z in [-1,1] -> map to [0,1]
    mp = nt.nodes.new("ShaderNodeMapRange")
    mp.inputs["From Min"].default_value = -0.3
    mp.inputs["From Max"].default_value = 0.8
    nt.links.new(sep.outputs["Z"], mp.inputs["Value"])
    nt.links.new(mp.outputs["Result"], ramp.inputs["Fac"])
    cr = ramp.color_ramp
    cr.interpolation = "EASE"
    cr.elements[0].position = 0.0
    cr.elements[0].color = col(bottom)
    cr.elements[1].position = 1.0
    cr.elements[1].color = col(top)
    e = cr.elements.new(0.3)
    e.color = col(horizon)
    bg = nt.nodes.new("ShaderNodeBackground")
    bg.inputs["Strength"].default_value = strength
    color_out = ramp.outputs["Color"]
    if stars:
        vor = nt.nodes.new("ShaderNodeTexVoronoi")
        vor.inputs["Scale"].default_value = 260
        vor.feature = "DISTANCE_TO_EDGE" if False else "F1"
        nt.links.new(tc.outputs["Generated"], vor.inputs["Vector"])
        st = nt.nodes.new("ShaderNodeMapRange")
        st.inputs["From Min"].default_value = 0.0
        st.inputs["From Max"].default_value = 0.035
        st.inputs["To Min"].default_value = 1.0
        st.inputs["To Max"].default_value = 0.0
        nt.links.new(vor.outputs["Distance"], st.inputs["Value"])
        add = nt.nodes.new("ShaderNodeMix")
        add.data_type = "RGBA"
        add.blend_type = "ADD"
        nt.links.new(st.outputs["Result"], add.inputs[0])
        nt.links.new(color_out, add.inputs[6])
        add.inputs[7].default_value = (1.5, 1.5, 1.6, 1)
        color_out = add.outputs[2]
    nt.links.new(color_out, bg.inputs["Color"])
    bg2 = nt.nodes.new("ShaderNodeBackground")
    bg2.inputs["Strength"].default_value = light
    nt.links.new(color_out, bg2.inputs["Color"])
    lp = nt.nodes.new("ShaderNodeLightPath")
    mx = nt.nodes.new("ShaderNodeMixShader")
    nt.links.new(lp.outputs["Is Camera Ray"], mx.inputs[0])
    nt.links.new(bg2.outputs[0], mx.inputs[1])
    nt.links.new(bg.outputs[0], mx.inputs[2])
    o = nt.nodes.new("ShaderNodeOutputWorld")
    nt.links.new(mx.outputs[0], o.inputs[0])
    return w


def sun(rot=(50, 0, 35), strength=2.6, color=(1.0, 0.96, 0.9), angle=1.2):
    d = bpy.data.lights.new("Sun", "SUN")
    d.energy = strength
    d.color = color
    if os.environ.get("EE_SUNANGLE"):
        angle = float(os.environ["EE_SUNANGLE"])
    d.angle = math.radians(angle)
    o = bpy.data.objects.new("Sun", d)
    bpy.context.collection.objects.link(o)
    o.rotation_euler = Euler([math.radians(a) for a in rot])
    return o


def point_light(loc, energy=200, color=(1, 0.85, 0.6), radius=0.3, kind="POINT"):
    d = bpy.data.lights.new("L", kind)
    d.energy = energy
    d.color = color
    d.shadow_soft_size = radius
    o = bpy.data.objects.new("L", d)
    bpy.context.collection.objects.link(o)
    o.location = loc
    return o


# ---------------------------------------------------------------- materials
_MATS = {}


def mat(color, rough=0.45, emit=0.0, metal=0.0, name=None, alpha=1.0, spec=0.4):
    if isinstance(color, str) and color in TEX_AUTO and not emit and alpha >= 1 and name is None:
        return tex_mat(TEX_AUTO[color], color, rough=max(rough, 0.6))
    key = (color if isinstance(color, str) else tuple(color), rough, emit, metal, alpha)
    if key in _MATS and name is None:
        return _MATS[key]
    m = bpy.data.materials.new(name or f"M_{len(_MATS)}")
    m.use_nodes = True
    b = m.node_tree.nodes["Principled BSDF"]
    c = col(color)
    b.inputs["Base Color"].default_value = c
    b.inputs["Roughness"].default_value = rough
    b.inputs["Metallic"].default_value = metal
    b.inputs["Specular IOR Level"].default_value = spec
    if emit:
        b.inputs["Emission Color"].default_value = c
        b.inputs["Emission Strength"].default_value = emit
    if alpha < 1:
        b.inputs["Alpha"].default_value = alpha
        m.surface_render_method = "BLENDED"
    m.diffuse_color = c
    _MATS[key] = m
    return m


# ---------------------------------------------------------------- procedural surface textures
# Palette names listed here get a textured material automatically (object-space coords, so moving sets don't swim).
TEX_AUTO = {"grass": "grass", "grass2": "grass", "road": "asphalt", "sidewalk": "pavers", "stone": "cobble",
            "wood": "wood", "darkwood": "wood", "brick": "bricks"}
_TEXMATS = {}


def _nodes(m):
    nt = m.node_tree
    return nt, nt.nodes, nt.links, nt.nodes["Principled BSDF"]


def _coords(nt, scale):
    tc = nt.nodes.new("ShaderNodeTexCoord")
    mp = nt.nodes.new("ShaderNodeMapping")
    mp.inputs["Scale"].default_value = scale if isinstance(scale, tuple) else (scale, scale, scale)
    nt.links.new(tc.outputs["Object"], mp.inputs["Vector"])
    return mp.outputs["Vector"]


def _ramp(nt, fac, c1, c2, p1=0.3, p2=0.7):
    r = nt.nodes.new("ShaderNodeValToRGB")
    r.color_ramp.elements[0].position, r.color_ramp.elements[1].position = p1, p2
    r.color_ramp.elements[0].color, r.color_ramp.elements[1].color = c1, c2
    nt.links.new(fac, r.inputs["Fac"])
    return r.outputs["Color"]


def _shade(c, k):
    return (c[0] * k, c[1] * k, c[2] * k, 1.0)


def _bump(nt, height, b, strength=0.4, dist=0.05):
    bp = nt.nodes.new("ShaderNodeBump")
    bp.inputs["Strength"].default_value = strength
    bp.inputs["Distance"].default_value = dist
    nt.links.new(height, bp.inputs["Height"])
    nt.links.new(bp.outputs["Normal"], b.inputs["Normal"])


def tex_mat(kind, color, rough=0.8, scale=1.0):
    """Cheap procedural looks: grass, asphalt, pavers, cobble, wood, bricks, plaster, shingles."""
    key = (kind, color if isinstance(color, str) else tuple(color), rough, scale)
    if key in _TEXMATS:
        return _TEXMATS[key]
    if os.environ.get("EE_NOTEX") == "1":
        return mat(color, rough=rough)
    c = col(color)
    m = bpy.data.materials.new(f"T_{kind}_{len(_TEXMATS)}")
    m.use_nodes = True
    nt, N, L, b = _nodes(m)
    b.inputs["Roughness"].default_value = rough
    b.inputs["Specular IOR Level"].default_value = 0.25
    m.diffuse_color = c
    if kind == "grass":
        v = _coords(nt, 0.18 * scale)
        nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 1.6; nz.inputs["Detail"].default_value = 3
        L.new(v, nz.inputs["Vector"])
        big = _ramp(nt, nz.outputs["Fac"], _shade(c, 0.72), _shade(c, 1.18), 0.3, 0.7)
        v2 = _coords(nt, 6.0 * scale)
        fine = N.new("ShaderNodeTexNoise"); fine.inputs["Scale"].default_value = 3.0; fine.inputs["Detail"].default_value = 1
        L.new(v2, fine.inputs["Vector"])
        mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"
        mx.inputs["Factor"].default_value = 0.25
        L.new(big, mx.inputs[6]); L.new(_ramp(nt, fine.outputs["Fac"], (0.8, 0.8, 0.8, 1), (1.1, 1.1, 1.1, 1), 0.4, 0.6), mx.inputs[7])
        L.new(mx.outputs[2], b.inputs["Base Color"])
    elif kind == "asphalt":
        v = _coords(nt, 0.5 * scale)
        nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 1.2; nz.inputs["Detail"].default_value = 2
        L.new(v, nz.inputs["Vector"])
        base = _ramp(nt, nz.outputs["Fac"], _shade(c, 0.85), _shade(c, 1.08), 0.35, 0.65)
        v2 = _coords(nt, 30.0 * scale)
        fine = N.new("ShaderNodeTexNoise"); fine.inputs["Scale"].default_value = 2.0
        L.new(v2, fine.inputs["Vector"])
        mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs["Factor"].default_value = 0.35
        L.new(base, mx.inputs[6]); L.new(_ramp(nt, fine.outputs["Fac"], (0.75, 0.75, 0.75, 1), (1.15, 1.15, 1.15, 1), 0.3, 0.7), mx.inputs[7])
        L.new(mx.outputs[2], b.inputs["Base Color"])
    elif kind in ("pavers", "bricks", "shingles"):
        sc = {"pavers": 1.6, "bricks": 4.0, "shingles": 2.2}[kind] * scale
        v = _coords(nt, sc)
        if kind == "shingles":  # rows run along X, stacked along Z (roof slope)
            sep = N.new("ShaderNodeSeparateXYZ"); L.new(v, sep.inputs[0])
            cmb = N.new("ShaderNodeCombineXYZ")
            L.new(sep.outputs["X"], cmb.inputs["X"]); L.new(sep.outputs["Z"], cmb.inputs["Y"])
            v = cmb.outputs[0]
        br = N.new("ShaderNodeTexBrick")
        br.inputs["Scale"].default_value = 1.0
        br.inputs["Color1"].default_value = _shade(c, 1.04)
        br.inputs["Color2"].default_value = _shade(c, 0.9)
        br.inputs["Mortar"].default_value = _shade(c, 0.62 if kind != "shingles" else 0.55)
        br.inputs["Mortar Size"].default_value = 0.035 if kind != "bricks" else 0.05
        br.inputs["Brick Width"].default_value = 1.0 if kind == "pavers" else (0.6 if kind == "bricks" else 0.8)
        br.inputs["Row Height"].default_value = 0.5 if kind == "pavers" else (0.25 if kind == "bricks" else 0.42)
        br.offset = 0.5
        L.new(v, br.inputs["Vector"])
        L.new(br.outputs["Color"], b.inputs["Base Color"])
        _bump(nt, br.outputs["Fac"], b, strength=0.35, dist=0.02)
    elif kind == "cobble":
        v = _coords(nt, 1.3 * scale)
        vo = N.new("ShaderNodeTexVoronoi"); vo.feature = "DISTANCE_TO_EDGE"; vo.inputs["Scale"].default_value = 1.0
        L.new(v, vo.inputs["Vector"])
        vc = N.new("ShaderNodeTexVoronoi"); vc.inputs["Scale"].default_value = 1.0
        L.new(v, vc.inputs["Vector"])
        stone = _ramp(nt, vc.outputs["Distance"], _shade(c, 0.9), _shade(c, 1.08), 0.0, 1.0)
        edge = N.new("ShaderNodeMapRange"); edge.inputs["From Min"].default_value = 0.0; edge.inputs["From Max"].default_value = 0.07
        L.new(vo.outputs["Distance"], edge.inputs["Value"])
        mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"
        L.new(edge.outputs["Result"], mx.inputs["Factor"])
        mx.inputs[6].default_value = _shade(c, 0.55)
        L.new(stone, mx.inputs[7])
        L.new(mx.outputs[2], b.inputs["Base Color"])
        _bump(nt, edge.outputs["Result"], b, strength=0.5, dist=0.03)
    elif kind == "wood":
        v = _coords(nt, (0.6 * scale, 6.0 * scale, 0.6 * scale))
        wv = N.new("ShaderNodeTexWave"); wv.wave_type = "BANDS"; wv.bands_direction = "X"
        wv.inputs["Scale"].default_value = 1.5; wv.inputs["Distortion"].default_value = 4.0; wv.inputs["Detail"].default_value = 2
        L.new(v, wv.inputs["Vector"])
        L.new(_ramp(nt, wv.outputs["Fac"], _shade(c, 0.85), _shade(c, 1.08), 0.2, 0.8), b.inputs["Base Color"])
    elif kind == "plaster":
        v = _coords(nt, 0.9 * scale)
        nz = N.new("ShaderNodeTexNoise"); nz.inputs["Scale"].default_value = 2.5; nz.inputs["Detail"].default_value = 3
        L.new(v, nz.inputs["Vector"])
        L.new(_ramp(nt, nz.outputs["Fac"], _shade(c, 0.95), _shade(c, 1.03), 0.35, 0.65), b.inputs["Base Color"])
    else:
        b.inputs["Base Color"].default_value = c
    _TEXMATS[key] = m
    return m


def image_mat(path, emit=0.0, alpha=False, name=None, interp="Linear"):
    m = bpy.data.materials.new(name or os.path.basename(path))
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    t = nt.nodes.new("ShaderNodeTexImage")
    t.image = bpy.data.images.load(path, check_existing=True)
    t.interpolation = interp
    nt.links.new(t.outputs["Color"], b.inputs["Base Color"])
    b.inputs["Roughness"].default_value = 0.6
    if emit:
        nt.links.new(t.outputs["Color"], b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = emit
    if alpha:
        nt.links.new(t.outputs["Alpha"], b.inputs["Alpha"])
        m.surface_render_method = "DITHERED"
    return m


_FACE_MAT = None


def face_material():
    """Shared head material: skin = object color, face from atlas by object['expr']."""
    global _FACE_MAT
    if _FACE_MAT:
        return _FACE_MAT
    m = bpy.data.materials.new("HeadFace")
    m.use_nodes = True
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    b = N["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.42
    b.inputs["Specular IOR Level"].default_value = 0.35
    oi = N.new("ShaderNodeObjectInfo")
    attr = N.new("ShaderNodeAttribute")
    attr.attribute_type = "OBJECT"
    attr.attribute_name = '["expr"]'
    hw = N.new("ShaderNodeAttribute")
    hw.attribute_type = "OBJECT"
    hw.attribute_name = '["face_w"]'
    hh = N.new("ShaderNodeAttribute")
    hh.attribute_type = "OBJECT"
    hh.attribute_name = '["face_h"]'
    fz = N.new("ShaderNodeAttribute")
    fz.attribute_type = "OBJECT"
    fz.attribute_name = '["face_z"]'
    tc = N.new("ShaderNodeTexCoord")
    sep = N.new("ShaderNodeSeparateXYZ")
    L.new(tc.outputs["Object"], sep.inputs[0])

    def math_node(op, a=None, b_=None, va=0.0, vb=0.0):
        n = N.new("ShaderNodeMath")
        n.operation = op
        if a is not None:
            L.new(a, n.inputs[0])
        else:
            n.inputs[0].default_value = va
        if b_ is not None:
            L.new(b_, n.inputs[1])
        else:
            n.inputs[1].default_value = vb
        return n.outputs[0]

    # local u,v in [0,1] over the face rectangle
    u = math_node("ADD", math_node("DIVIDE", sep.outputs["X"], hw.outputs["Fac"]), vb=0.5)
    v = math_node("ADD", math_node("DIVIDE", math_node("SUBTRACT", sep.outputs["Z"], fz.outputs["Fac"]), hh.outputs["Fac"]), vb=0.5)
    u = math_node("MINIMUM", math_node("MAXIMUM", u, vb=0.0), vb=1.0)
    v = math_node("MINIMUM", math_node("MAXIMUM", v, vb=0.0), vb=1.0)
    idx = math_node("ROUND", attr.outputs["Fac"])
    colidx = math_node("MODULO", idx, vb=7.0)
    rowidx = math_node("FLOOR", math_node("DIVIDE", idx, vb=7.0))
    U = math_node("DIVIDE", math_node("ADD", colidx, math_node("ADD", math_node("MULTIPLY", u, vb=0.96), vb=0.02)), vb=7.0)
    V = math_node("DIVIDE", math_node("ADD", rowidx, math_node("ADD", math_node("MULTIPLY", v, vb=0.96), vb=0.02)), vb=float(ATLAS_ROWS))
    comb = N.new("ShaderNodeCombineXYZ")
    L.new(U, comb.inputs[0])
    L.new(V, comb.inputs[1])
    tex = N.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(os.path.join(ASSETS, "faces", "atlas.png"), check_existing=True)
    tex.extension = "CLIP"
    L.new(comb.outputs[0], tex.inputs["Vector"])
    # front mask: object-space normal y < -0.6
    sepn = N.new("ShaderNodeSeparateXYZ")
    L.new(tc.outputs["Normal"], sepn.inputs[0])
    front = math_node("LESS_THAN", sepn.outputs["Y"], vb=-0.55)
    fac = math_node("MULTIPLY", tex.outputs["Alpha"], front)
    mix = N.new("ShaderNodeMix")
    mix.data_type = "RGBA"
    L.new(fac, mix.inputs[0])
    L.new(oi.outputs["Color"], mix.inputs[6])
    L.new(tex.outputs["Color"], mix.inputs[7])
    L.new(mix.outputs[2], b.inputs["Base Color"])
    _FACE_MAT = m
    return m


_BLOB = None


def blob_mat(strength=None):
    """Soft round contact shadow: black with alpha falling off radially (object space, radius 1).
    With real shadows on it only darkens the contact area a little."""
    global _BLOB
    if _BLOB:
        return _BLOB
    if strength is None:
        strength = 0.42 if os.environ.get("EE_NOSHADOW") else 0.2
    m = bpy.data.materials.new("BlobShadow")
    m.use_nodes = True
    nt = m.node_tree
    b = nt.nodes["Principled BSDF"]
    b.inputs["Base Color"].default_value = (0, 0, 0, 1)
    b.inputs["Roughness"].default_value = 1.0
    b.inputs["Specular IOR Level"].default_value = 0.0
    tc = nt.nodes.new("ShaderNodeTexCoord")
    g = nt.nodes.new("ShaderNodeTexGradient")
    g.gradient_type = "SPHERICAL"
    nt.links.new(tc.outputs["Object"], g.inputs["Vector"])
    mul = nt.nodes.new("ShaderNodeMath")
    mul.operation = "POWER"
    nt.links.new(g.outputs["Fac"], mul.inputs[0])
    mul.inputs[1].default_value = 0.8
    mul2 = nt.nodes.new("ShaderNodeMath")
    mul2.operation = "MULTIPLY"
    nt.links.new(mul.outputs[0], mul2.inputs[0])
    mul2.inputs[1].default_value = strength
    nt.links.new(mul2.outputs[0], b.inputs["Alpha"])
    try:
        m.surface_render_method = "BLENDED"
    except Exception:
        m.blend_method = "BLEND"
    _BLOB = m
    return m


def blob_shadow(name, parent, radius=0.75, z=0.012, sx=1.0, sy=0.8):
    o = cyl(name + "_blob", 1.0, 0.002, (0, 0, z), "black", verts=32, bevel=0, parent=parent, material=blob_mat(), origin="center")
    o.scale = (radius * sx, radius * sy, 1)
    o.visible_shadow = False
    return o


# ---------------------------------------------------------------- geometry
def link(o, coll=None):
    (coll or bpy.context.collection).objects.link(o)
    return o


def box_mesh(name, size=(1, 1, 1), origin="center"):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    sx, sy, sz = size
    for v in bm.verts:
        v.co.x *= sx
        v.co.y *= sy
        v.co.z *= sz
        if origin == "bottom":
            v.co.z += sz / 2
        elif origin == "top":
            v.co.z -= sz / 2
    bm.to_mesh(me)
    bm.free()
    return me


def rbox(name, size, loc=(0, 0, 0), color="white", bevel=0.08, segs=3, origin="center", parent=None, rot=(0, 0, 0), material=None, rough=0.45):
    me = box_mesh(name, size, origin)
    o = link(bpy.data.objects.new(name, me))
    o.location = loc
    o.rotation_euler = rot
    if bevel > 0:
        md = o.modifiers.new("bev", "BEVEL")
        md.width = min(bevel, min(size) * 0.45)
        md.segments = segs
        md.limit_method = "NONE"
        md.harden_normals = False
    for p in me.polygons:
        p.use_smooth = True
    o.data.materials.append(material or mat(color, rough=rough))
    if parent:
        o.parent = parent
    return o


def cyl(name, r, h, loc=(0, 0, 0), color="white", verts=24, bevel=0.03, parent=None, rot=(0, 0, 0), material=None, origin="bottom", r2=None):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, segments=verts, radius1=r, radius2=r if r2 is None else r2, depth=h)
    if origin == "bottom":
        for v in bm.verts:
            v.co.z += h / 2
    bm.to_mesh(me)
    bm.free()
    o = link(bpy.data.objects.new(name, me))
    o.location = loc
    o.rotation_euler = rot
    for p in me.polygons:
        p.use_smooth = True
    if bevel:
        md = o.modifiers.new("bev", "BEVEL")
        md.width = bevel
        md.segments = 2
        md.limit_method = "ANGLE"
    o.data.materials.append(material or mat(color))
    if parent:
        o.parent = parent
    return o


def sphere(name, r, loc=(0, 0, 0), color="white", parent=None, subdiv=3, scale=(1, 1, 1), material=None, flat=False):
    me = bpy.data.meshes.new(name)
    bm = bmesh.new()
    bmesh.ops.create_icosphere(bm, subdivisions=subdiv, radius=r)
    bm.to_mesh(me)
    bm.free()
    o = link(bpy.data.objects.new(name, me))
    o.location = loc
    o.scale = scale
    for p in me.polygons:
        p.use_smooth = not flat
    o.data.materials.append(material or mat(color))
    if parent:
        o.parent = parent
    return o


def empty(name, loc=(0, 0, 0), parent=None, rot=(0, 0, 0)):
    o = link(bpy.data.objects.new(name, None))
    o.location = loc
    o.rotation_euler = rot
    o.empty_display_size = 0.3
    if parent:
        o.parent = parent
    return o


def wedge_roof(name, w, d, h, loc, color="red", overhang=0.25, parent=None):
    """Gable roof (triangular prism) along X."""
    me = bpy.data.meshes.new(name)
    W, D = w / 2 + overhang, d / 2 + overhang
    verts = [(-W, -D, 0), (W, -D, 0), (W, D, 0), (-W, D, 0), (-W, 0, h), (W, 0, h)]
    faces = [(0, 1, 5, 4), (2, 3, 4, 5), (0, 4, 3), (1, 2, 5), (0, 3, 2, 1)]
    me.from_pydata(verts, [], faces)
    o = link(bpy.data.objects.new(name, me))
    o.location = loc
    sol = o.modifiers.new("sol", "SOLIDIFY")
    sol.thickness = 0.18
    bev = o.modifiers.new("bev", "BEVEL")
    bev.width = 0.06
    bev.segments = 2
    bev.limit_method = "ANGLE"
    o.data.materials.append(tex_mat("shingles", color, rough=0.6))
    if parent:
        o.parent = parent
    return o


def text_obj(name, body, size=1.0, loc=(0, 0, 0), rot=(math.pi / 2, 0, 0), color="black", extrude=0.02, font="Poppins-Black.ttf", align="CENTER", parent=None, emit=0.0):
    cu = bpy.data.curves.new(name, "FONT")
    cu.body = body
    cu.font = bpy.data.fonts.load(os.path.join(ASSETS, "fonts", font), check_existing=True)
    cu.size = size
    cu.extrude = extrude
    cu.align_x = align
    cu.align_y = "CENTER"
    o = link(bpy.data.objects.new(name, cu))
    o.location = loc
    o.rotation_euler = rot
    o.data.materials.append(mat(color, emit=emit))
    if parent:
        o.parent = parent
    return o


# ---------------------------------------------------------------- keyframes
def key(obj, path, frame, value=None, interp="BEZIER", easing="AUTO", index=-1):
    if value is not None:
        if index >= 0:
            getattr(obj, path)[index] = value
        elif isinstance(value, (tuple, list, Vector, Euler)):
            setattr(obj, path, value)
        else:
            if path.startswith("["):
                obj[path[2:-2]] = value
            else:
                setattr(obj, path, value)
    obj.keyframe_insert(data_path=path, frame=frame, index=index)
    ad = obj.animation_data
    if ad and ad.action:
        for fc in ad.action.fcurves:
            if fc.data_path == path:
                for kp in fc.keyframe_points:
                    if abs(kp.co.x - frame) < 0.01:
                        kp.interpolation = interp
                        kp.easing = easing


def set_interp_all(obj, interp="BEZIER"):
    if obj.animation_data and obj.animation_data.action:
        for fc in obj.animation_data.action.fcurves:
            for kp in fc.keyframe_points:
                kp.interpolation = interp


def ease_keys(obj, path, keys, interp="BEZIER", easing="AUTO", index=-1):
    """keys: list of (frame, value)."""
    for f, v in keys:
        key(obj, path, f, v, interp, easing, index)


def pop_in(obj, f, dur=8, overshoot=1.18, final=None):
    s = final or tuple(obj.scale)
    key(obj, "scale", f - 1, (0.001, 0.001, 0.001))
    key(obj, "scale", f + int(dur * 0.6), tuple(x * overshoot for x in s))
    key(obj, "scale", f + dur, s)


def wiggle(obj, path, strength=0.02, scale=20, index=-1, phase=None):
    """Add noise modifier to fcurves (handheld / idle liveliness)."""
    if not (obj.animation_data and obj.animation_data.action):
        key(obj, path, 1)
    for fc in obj.animation_data.action.fcurves:
        if fc.data_path == path and (index < 0 or fc.array_index == index):
            m = fc.modifiers.new("NOISE")
            m.strength = strength
            m.scale = scale
            m.phase = random.random() * 100 if phase is None else phase


# ---------------------------------------------------------------- character
class Char:
    """Blocky toy character. Root at feet; faces -Y by default."""

    def __init__(self, name, shirt="blue", pants="navy", skin="skin", hair="hair", hair_style="short",
                 hat=None, hat_color="red", shoes="white", scale=1.0, loc=(0, 0, 0), rot_z=0.0, shirt2=None,
                 extra=None, belly=False):
        self.name = name
        self.root = empty(name, loc)
        self.root.rotation_euler = (0, 0, rot_z)
        self.root.scale = (scale, scale, scale)
        self.root["is_char"] = 1
        R = self.root
        self.hips = empty(name + "_hips", (0, 0, 0.82), parent=R)
        H = self.hips
        tw = 0.82 if not belly else 0.95
        self.torso = rbox(name + "_torso", (tw, 0.42 if not belly else 0.6, 0.8), (0, 0, 0), shirt, bevel=0.07, origin="bottom", parent=H)
        if shirt2:  # jacket front stripe
            rbox(name + "_stripe", (0.26, 0.02, 0.78), (0, -0.21 - (0.09 if belly else 0), 0.01), shirt2, bevel=0.01, origin="bottom", parent=self.torso)
        self.neck = empty(name + "_neck", (0, 0, 0.8), parent=self.torso)
        hw, hh, hd = 0.7, 0.64, 0.6
        self.head = rbox(name + "_head", (hw, hd, hh), (0, 0, hh / 2 + 0.02), "white", bevel=0.16, segs=4, parent=self.neck, material=face_material())
        self.head.color = col(skin)
        self.head["expr"] = 0.0
        self.head["face_w"] = hw * 1.5
        self.head["face_h"] = hh * 1.5
        self.head["face_z"] = -0.02
        self.head["face_z"] = 0.0
        # arms (pivot at shoulder)
        self.arm_l = empty(name + "_shL", (-(tw / 2 + 0.2), 0, 0.72), parent=self.torso)
        self.arm_r = empty(name + "_shR", ((tw / 2 + 0.2), 0, 0.72), parent=self.torso)
        for a, s in ((self.arm_l, -1), (self.arm_r, 1)):
            rbox(name + "_sleeve", (0.38, 0.38, 0.36), (0, 0, -0.12), shirt, bevel=0.06, parent=a)
            rbox(name + "_arm", (0.36, 0.36, 0.62), (0, 0, -0.42), skin, bevel=0.07, parent=a)
        # legs (pivot at hip)
        self.leg_l = empty(name + "_hipL", (-0.21, 0, 0.0), parent=H)
        self.leg_r = empty(name + "_hipR", (0.21, 0, 0.0), parent=H)
        for lg in (self.leg_l, self.leg_r):
            rbox(name + "_leg", (0.39, 0.4, 0.72), (0, 0, -0.38), pants, bevel=0.06, parent=lg)
            rbox(name + "_shoe", (0.41, 0.48, 0.16), (0, -0.04, -0.76), shoes, bevel=0.05, parent=lg)
        # hair / hats
        hz = hh / 2 + 0.02
        if hair_style == "short":
            rbox(name + "_hair", (hw + 0.06, hd + 0.06, 0.2), (0, 0.02, hz + hh / 2 - 0.08), hair, bevel=0.09, parent=self.neck)
            rbox(name + "_hairb", (hw + 0.06, 0.2, hh * 0.75), (0, hd / 2 - 0.04, hz + 0.08), hair, bevel=0.08, parent=self.neck)
            rbox(name + "_fringe", (hw * 0.75, 0.14, 0.14), (-0.06, -hd / 2 + 0.03, hz + hh / 2 - 0.12), hair, bevel=0.06, parent=self.neck, rot=(0, 0.25, 0))
        elif hair_style == "bun":
            rbox(name + "_hair", (hw + 0.06, hd + 0.06, 0.2), (0, 0.02, hz + hh / 2 - 0.08), hair, bevel=0.09, parent=self.neck)
            sphere(name + "_bun", 0.2, (0, 0.12, hz + hh / 2 + 0.12), hair, parent=self.neck)
            rbox(name + "_hairb", (hw + 0.08, 0.2, hh * 0.7), (0, hd / 2 - 0.03, hz + 0.1), hair, bevel=0.08, parent=self.neck)
        elif hair_style == "bald":
            pass
        if hat == "cap":
            cyl(name + "_cap", hw * 0.58, 0.24, (0, 0.02, hz + hh / 2 - 0.12), hat_color, verts=24, bevel=0.06, parent=self.neck)
            rbox(name + "_visor", (hw * 0.8, 0.34, 0.05), (0, -hd / 2 - 0.1, hz + hh / 2 - 0.1), hat_color, bevel=0.02, parent=self.neck)
        elif hat == "tophat":
            cyl(name + "_brim", 0.45, 0.05, (0, 0, hz + hh / 2 - 0.02), "black", parent=self.neck)
            cyl(name + "_top", 0.3, 0.55, (0, 0, hz + hh / 2), "black", parent=self.neck)
            cyl(name + "_band", 0.305, 0.1, (0, 0, hz + hh / 2 + 0.04), "red", parent=self.neck, bevel=0)
        elif hat == "helmet":
            sphere(name + "_helm", 0.62, (0, 0, hz), "glass", parent=self.neck, material=mat("glass", rough=0.05, alpha=0.25))
        if extra == "glasses":
            for s in (-1, 1):
                bpy.ops.mesh.primitive_torus_add(major_radius=0.12, minor_radius=0.022, major_segments=24, minor_segments=8,
                                                 location=(s * 0.165, -hd / 2 - 0.04, hz + 0.05), rotation=(math.pi / 2, 0, 0))
                ring = bpy.context.active_object
                ring.data.materials.append(mat("black"))
                for p_ in ring.data.polygons:
                    p_.use_smooth = True
                ring.parent = self.neck
                cyl(name + "_lens", 0.105, 0.035, (s * 0.165, -hd / 2 - 0.035, hz + 0.05), "glass", parent=self.neck, rot=(math.pi / 2, 0, 0), bevel=0,
                    material=mat("#DDEEFF", rough=0.05, alpha=0.18))
            rbox(name + "_glb", (0.1, 0.03, 0.03), (0, -hd / 2 - 0.04, hz + 0.08), "black", bevel=0, parent=self.neck)
        self._blink_seed = random.Random(shash(name))
        self.blob = blob_shadow(name, self.root, radius=0.62, sx=1.0, sy=0.75)

    # --- expression helpers
    def expr(self, frame, name, variant=0):
        e = EXPRS.index(name) if isinstance(name, str) else name
        key(self.head, '["expr"]', frame, float(e * 3 + variant), interp="CONSTANT")

    def face_track(self, f0, f1, base_expr_track, talk_env=None, blink=True):
        """base_expr_track: list of (frame, expr_name). talk_env: dict frame->bool (mouth open).
        Writes per-frame constant keys combining expression, talking and blinks."""
        track = sorted(base_expr_track)
        rng = self._blink_seed
        blinks = set()
        if blink:
            f = f0 + rng.randint(10, 60)
            while f < f1:
                blinks.update({f, f + 1, f + 2})
                f += rng.randint(55, 120)
        prev = None
        for f in range(f0, f1 + 1):
            e = track[0][1]
            for tf, te in track:
                if tf <= f:
                    e = te
            v = 0
            if talk_env and talk_env.get(f):
                v = 1
            if f in blinks and e != "happy":
                v = 2
            val = EXPRS.index(e) * 3 + v
            if val != prev:
                key(self.head, '["expr"]', f, float(val), interp="CONSTANT")
                prev = val

    # --- body animation helpers
    def pose(self, frame, arm_l=None, arm_r=None, leg_l=None, leg_r=None, head=None, torso=None, interp="BEZIER"):
        for part, val in ((self.arm_l, arm_l), (self.arm_r, arm_r), (self.leg_l, leg_l), (self.leg_r, leg_r), (self.neck, head), (self.hips, torso)):
            if val is not None:
                key(part, "rotation_euler", frame, tuple(math.radians(a) for a in val), interp)

    def idle(self, f0, f1, amp=1.0, speed=1.0):
        """Gentle breathing bob + arm sway."""
        step = 10
        for f in range(f0, f1 + 1, step):
            t = (f - f0) / FPS * speed
            key(self.hips, "location", f, (0, 0, 0.82 + 0.015 * amp * math.sin(t * 4)))
            key(self.arm_l, "rotation_euler", f, (math.radians(3 * amp * math.sin(t * 2)), math.radians(-6), 0))
            key(self.arm_r, "rotation_euler", f, (math.radians(-3 * amp * math.sin(t * 2)), math.radians(6), 0))

    def walk(self, f0, f1, path, speed_cycle=0.55, bounce=0.06, swing=38):
        """path: list of (frame, (x,y,z)) root positions; legs/arms cycle between f0..f1."""
        for f, p in path:
            key(self.root, "location", f, p)
        period = speed_cycle * FPS
        step = 3
        for f in range(f0, f1 + 1, step):
            ph = 2 * math.pi * (f - f0) / period
            s = math.sin(ph)
            key(self.leg_l, "rotation_euler", f, (math.radians(swing * s), 0, 0))
            key(self.leg_r, "rotation_euler", f, (math.radians(-swing * s), 0, 0))
            key(self.arm_l, "rotation_euler", f, (math.radians(-swing * 0.9 * s), 0, 0))
            key(self.arm_r, "rotation_euler", f, (math.radians(swing * 0.9 * s), 0, 0))
            key(self.hips, "location", f, (0, 0, 0.82 + bounce * abs(math.cos(ph))))
        for p in (self.leg_l, self.leg_r, self.arm_l, self.arm_r):
            key(p, "rotation_euler", f1 + 4, (0, 0, 0))
        key(self.hips, "location", f1 + 4, (0, 0, 0.82))

    def wave(self, f0, f1, arm="r"):
        a = self.arm_r if arm == "r" else self.arm_l
        s = 1 if arm == "r" else -1
        key(a, "rotation_euler", f0, (0, 0, 0))
        f = f0 + 5
        i = 0
        while f < f1 - 5:
            key(a, "rotation_euler", f, (0, math.radians(s * (150 + (15 if i % 2 else -15))), 0))
            f += 6
            i += 1
        key(a, "rotation_euler", f1, (0, 0, 0))

    def talk_gesture(self, f0, f1, rng=None, intensity=1.0):
        rng = rng or random.Random(f0)
        f = f0
        while f < f1:
            al = (rng.uniform(-25, -60) * intensity, rng.uniform(-10, -30) * intensity, 0)
            ar = (rng.uniform(-25, -60) * intensity, rng.uniform(10, 30) * intensity, 0)
            key(self.arm_l, "rotation_euler", f, tuple(math.radians(x) for x in al))
            key(self.arm_r, "rotation_euler", f, tuple(math.radians(x) for x in ar))
            key(self.neck, "rotation_euler", f, (math.radians(rng.uniform(-6, 6)), math.radians(rng.uniform(-4, 4)), math.radians(rng.uniform(-8, 8))))
            f += rng.randint(12, 22)

    def jump(self, f, height=0.6, dur=14):
        base = tuple(self.root.location)
        key(self.root, "location", f, base)
        key(self.root, "location", f + dur // 2, (base[0], base[1], base[2] + height))
        key(self.root, "location", f + dur, base)
        if getattr(self, "blob", None):
            sc0 = tuple(self.blob.scale)
            key(self.blob, "location", f, (0, 0, 0.012))
            key(self.blob, "location", f + dur // 2, (0, 0, 0.012 - height / max(1e-3, self.root.scale[2])))
            key(self.blob, "location", f + dur, (0, 0, 0.012))
            key(self.blob, "scale", f, sc0)
            key(self.blob, "scale", f + dur // 2, (sc0[0] * 0.75, sc0[1] * 0.75, 1))
            key(self.blob, "scale", f + dur, sc0)


# ---------------------------------------------------------------- dog
def make_dog(name, loc=(0, 0, 0), color="#E8B36A", rot_z=0.0, scale=1.0):
    R = empty(name, loc)
    R.rotation_euler = (0, 0, rot_z)
    R.scale = (scale,) * 3
    body = rbox(name + "_body", (0.42, 0.75, 0.38), (0, 0, 0.42), color, bevel=0.1, parent=R)
    head = empty(name + "_neck", (0, -0.38, 0.62), parent=R)
    h = rbox(name + "_head", (0.46, 0.44, 0.42), (0, -0.08, 0.12), "white", bevel=0.13, parent=head, material=face_material())
    h.color = col(color)
    h["expr"] = 0.0
    h["face_w"] = 0.46
    h["face_h"] = 0.42
    h["face_z"] = 0.0
    rbox(name + "_snout", (0.24, 0.16, 0.14), (0, -0.34, 0.03), "#F3D9B0", bevel=0.05, parent=head)
    sphere(name + "_nose", 0.06, (0, -0.42, 0.08), "black", parent=head)
    for s in (-1, 1):
        rbox(name + "_ear", (0.12, 0.1, 0.3), (s * 0.24, 0.0, 0.18), "#8A5A33", bevel=0.04, parent=head, rot=(0, s * 0.4, 0))
    for x in (-0.13, 0.13):
        for y in (-0.25, 0.25):
            rbox(name + "_leg", (0.13, 0.13, 0.28), (x, y, 0.14), color, bevel=0.04, parent=R)
    tail = empty(name + "_tailp", (0, 0.38, 0.55), parent=R)
    rbox(name + "_tail", (0.08, 0.08, 0.3), (0, 0.06, 0.12), color, bevel=0.03, parent=tail, rot=(-0.5, 0, 0))
    return {"root": R, "head": h, "neck": head, "tail": tail}


def wag(tail, f0, f1, speed=4, amp=35):
    for f in range(f0, f1 + 1, speed):
        key(tail, "rotation_euler", f, (0, math.radians(amp if ((f - f0) // speed) % 2 else -amp), 0))


# ---------------------------------------------------------------- buildings
WALLS = ["cream", "pink", "mint", "#F6C77A", "#A9D3F5", "#F7F0E1", "#E8B9E8", "#FFE08A"]
ROOFS = ["red", "blue", "#E2563B", "#3D7BE0", "#E04A6A", "#2E9E6E"]


def floor_module(name, w=5.0, d=4.4, h=2.6, wall="cream", trim="white", shutter="blue", win_glow=0.0, ground=False, door_color="yellow"):
    """One storey with windows; origin at bottom center. Returns joined object (single mesh)."""
    parts = []
    parts.append(rbox(name + "_w", (w, d, h), (0, 0, 0), wall, bevel=0.06, origin="bottom", material=tex_mat("plaster", wall, rough=0.7)))
    parts.append(rbox(name + "_t", (w + 0.16, d + 0.16, 0.18), (0, 0, h - 0.09), trim, bevel=0.04))
    nwin = max(1, int(w // 1.8))
    xs = [(-w / 2 + w * (i + 0.5) / nwin) for i in range(nwin)]
    glow = win_glow
    for side in (-1, 1):
        for i, x in enumerate(xs):
            if ground and side == -1 and i == len(xs) // 2:
                parts.append(rbox(name + "_door", (0.9, 0.12, 1.65), (x, side * d / 2, 0.0), door_color, bevel=0.04, origin="bottom"))
                parts.append(rbox(name + "_dtrim", (1.15, 0.08, 1.85), (x, side * (d / 2 - 0.01), 0.0), trim, bevel=0.03, origin="bottom"))
                parts.append(sphere(name + "_knob", 0.06, (x + 0.28, side * (d / 2 + 0.07), 0.85), "gold"))
                continue
            parts.append(rbox(name + "_wf", (0.95, 0.1, 1.05), (x, side * d / 2, h * 0.52), trim, bevel=0.03))
            g = rbox(name + "_wg", (0.75, 0.12, 0.85), (x, side * (d / 2 + 0.005), h * 0.52), "glass", bevel=0.02, material=mat("#FFE9A8" if glow else "glass", rough=0.08, emit=glow))
            parts.append(g)
            parts.append(rbox(name + "_wx", (0.06, 0.13, 0.85), (x, side * (d / 2 + 0.01), h * 0.52), trim, bevel=0))
            if shutter:
                for s in (-1, 1):
                    parts.append(rbox(name + "_sh", (0.26, 0.08, 0.95), (x + s * 0.62, side * (d / 2 + 0.01), h * 0.52), shutter, bevel=0.02))
    # side windows
    for side in (-1, 1):
        parts.append(rbox(name + "_swf", (0.1, 0.95, 1.05), (side * w / 2, 0, h * 0.52), trim, bevel=0.03))
        parts.append(rbox(name + "_swg", (0.12, 0.75, 0.85), (side * (w / 2 + 0.005), 0, h * 0.52), "glass", bevel=0.02, material=mat("#FFE9A8" if glow else "glass", rough=0.08, emit=glow)))
    # apply modifiers & join
    return join_apply(parts, name)


def join_apply(objs, name):
    dg = bpy.context.evaluated_depsgraph_get()
    me_all = bpy.data.meshes.new(name)
    bm = bmesh.new()
    mats = []
    for o in objs:
        ev = o.evaluated_get(dg)
        m = ev.to_mesh()
        m.transform(o.matrix_world)
        offset = len(mats)
        for s in o.data.materials:
            mats.append(s)
        tmp = bmesh.new()
        tmp.from_mesh(m)
        for f in tmp.faces:
            f.material_index += offset
        me_tmp = bpy.data.meshes.new("tmp")
        tmp.to_mesh(me_tmp)
        bm.from_mesh(me_tmp)
        bpy.data.meshes.remove(me_tmp)
        tmp.free()
        ev.to_mesh_clear()
    bm.to_mesh(me_all)
    bm.free()
    # dedupe materials
    uniq = []
    remap = []
    for m in mats:
        if m not in uniq:
            uniq.append(m)
        remap.append(uniq.index(m))
    for p in me_all.polygons:
        p.material_index = remap[p.material_index] if p.material_index < len(remap) else 0
        p.use_smooth = True
    for m in uniq:
        me_all.materials.append(m)
    for o in objs:
        bpy.data.objects.remove(o, do_unlink=True)
    o = link(bpy.data.objects.new(name, me_all))
    return o


class Tower:
    """Stack of floors using an Array modifier (count animatable) + ground floor + roof."""

    def __init__(self, name, loc=(0, 0, 0), floors=1, w=5.0, d=4.4, h=2.6, wall="cream", roof="red", shutter="blue",
                 trim="white", win_glow=0.0, door_color="yellow", roof_kind="gable", rot_z=0.0):
        self.name, self.h, self.w, self.d = name, h, w, d
        self.root = empty(name, loc, rot=(0, 0, rot_z))
        self.ground = floor_module(name + "_g", w, d, h, wall, trim, shutter, win_glow, ground=True, door_color=door_color)
        self.ground.parent = self.root
        self.upper = floor_module(name + "_u", w, d, h, wall, trim, shutter, win_glow)
        self.upper.parent = self.root
        self.upper.location = (0, 0, h)
        arr = self.upper.modifiers.new("arr", "ARRAY")
        arr.use_relative_offset = False
        arr.use_constant_offset = True
        arr.constant_offset_displace = (0, 0, h)
        arr.count = max(1, floors - 1)
        self.arr = arr
        self.upper.hide_render = floors <= 1
        self.roof_p = empty(name + "_roofp", (0, 0, h * floors), parent=self.root)
        if roof_kind == "gable":
            wedge_roof(name + "_roof", w, d, 1.6, (0, 0, 0), roof, parent=self.roof_p)
            rbox(name + "_chim", (0.5, 0.5, 1.2), (w * 0.25, 0.6, 0.6), "brick", bevel=0.04, parent=self.roof_p)
        elif roof_kind == "flat":
            rbox(name + "_roof", (w + 0.4, d + 0.4, 0.35), (0, 0, 0), roof, bevel=0.08, origin="bottom", parent=self.roof_p)
        elif roof_kind == "spire":
            cyl(name + "_roof", max(w, d) * 0.62, 3.2, (0, 0, 0), roof, verts=4, r2=0.02, parent=self.roof_p, rot=(0, 0, math.pi / 4), bevel=0.04)
        # the 'new floor' that pops in during growth
        self.newfloor = floor_module(name + "_n", w, d, h, wall, trim, shutter, win_glow)
        self.newfloor.parent = self.root
        self.newfloor.hide_render = True
        self.floors = floors
        for o in [self.ground, self.upper] + list(self.roof_p.children):
            o["bgin"] = 1

    def set_floors(self, n, frame=None):
        self.floors = n
        self.arr.count = max(1, n - 1)
        self.upper.hide_render = n <= 1
        self.roof_p.location.z = self.h * n
        if frame is not None:
            self.arr.keyframe_insert("count", frame=frame)
            self.upper.keyframe_insert("hide_render", frame=frame)
            key(self.roof_p, "location", frame, (0, 0, self.h * n), interp="CONSTANT")

    def grow(self, frame, add=1, dur=9):
        """Pop-grow: new floor squashes in under the roof with overshoot, roof bounces."""
        n0 = self.floors
        n1 = n0 + add
        h = self.h
        # before
        self.arr.count = max(1, n0 - 1)
        self.arr.keyframe_insert("count", frame=frame - 1)
        self.upper.hide_render = n0 <= 1
        self.upper.keyframe_insert("hide_render", frame=frame - 1)
        key(self.roof_p, "location", frame - 1, (0, 0, h * n0), interp="BEZIER")
        nf = self.newfloor
        nf.location = (0, 0, h * n0)
        nf.keyframe_insert("location", frame=frame - 1)
        nf.hide_render = True
        nf.keyframe_insert("hide_render", frame=frame - 1)
        nf.hide_render = False
        nf.keyframe_insert("hide_render", frame=frame)
        key(nf, "scale", frame - 1, (1, 1, 0.01))
        key(nf, "scale", frame + int(dur * 0.55), (1.08, 1.08, add * 1.25))
        key(nf, "scale", frame + dur, (1, 1, add * 1.0))
        key(self.roof_p, "location", frame + int(dur * 0.55), (0, 0, h * (n0 + add * 1.25)))
        key(self.roof_p, "location", frame + dur, (0, 0, h * n1))
        # after: array takes over
        self.arr.count = max(1, n1 - 1)
        self.arr.keyframe_insert("count", frame=frame + dur + 1)
        self.upper.hide_render = n1 <= 1
        self.upper.keyframe_insert("hide_render", frame=frame + dur + 1)
        nf.hide_render = True
        nf.keyframe_insert("hide_render", frame=frame + dur + 1)
        for fc in self.arr.id_data.animation_data.action.fcurves if self.arr.id_data.animation_data else []:
            for kp in fc.keyframe_points:
                if fc.data_path.endswith("count") or fc.data_path == "hide_render":
                    kp.interpolation = "CONSTANT"
        for o in (nf,):
            for fc in o.animation_data.action.fcurves:
                if fc.data_path == "hide_render":
                    for kp in fc.keyframe_points:
                        kp.interpolation = "CONSTANT"
        self.floors = n1
        return frame + dur


# ---------------------------------------------------------------- props
def tree(name, loc, s=1.0, kind="round"):
    R = empty(name, loc)
    R.scale = (s, s, s)
    cyl(name + "_tr", 0.22, 1.4, (0, 0, 0), "trunk", verts=8, parent=R, bevel=0.03)
    rng = random.Random(shash(name))
    if kind == "round":
        lm = mat("leaf", rough=0.6)
        lm2 = mat("leaf2", rough=0.6)
        for i in range(5):
            r = rng.uniform(0.75, 1.05)
            sphere(name + "_lf", r, (rng.uniform(-0.5, 0.5), rng.uniform(-0.5, 0.5), 1.9 + rng.uniform(-0.2, 0.7)), parent=R, subdiv=2, material=lm if i % 2 else lm2)
    else:  # pine
        for i in range(3):
            cyl(name + "_pn", 1.1 - i * 0.28, 1.2, (0, 0, 1.0 + i * 0.75), "leaf2", verts=8, r2=0.05, parent=R, bevel=0.02)
    return R


def lamp(name, loc):
    R = empty(name, loc)
    cyl(name + "_p", 0.07, 3.2, (0, 0, 0), "black", verts=10, parent=R, bevel=0)
    sphere(name + "_b", 0.22, (0, 0, 3.3), "#FFF3C4", parent=R, material=mat("#FFF3C4", emit=2.0))
    return R


def car(name, loc, color="red", rot_z=0.0):
    R = empty(name, loc, rot=(0, 0, rot_z))
    rbox(name + "_b", (1.7, 3.4, 0.8), (0, 0, 0.35), color, bevel=0.25, origin="bottom", parent=R)
    rbox(name + "_c", (1.5, 1.8, 0.7), (0, 0.15, 1.0), color, bevel=0.22, origin="bottom", parent=R)
    rbox(name + "_g", (1.55, 1.6, 0.5), (0, 0.15, 1.1), "glass", bevel=0.18, origin="bottom", parent=R, material=mat("#2B3A55", rough=0.1))
    for x in (-0.8, 0.8):
        for y in (-1.05, 1.05):
            cyl(name + "_wh", 0.36, 0.3, (x - 0.15 * (1 if x > 0 else -1) * 0 , y, 0.36), "black", verts=16, parent=R, rot=(0, math.pi / 2, 0), origin="center", bevel=0.05)
    return R


def fence(name, start, end, color="white", spacing=0.5, h=0.9):
    s, e = Vector(start), Vector(end)
    n = int((e - s).length / spacing)
    parts = []
    ang = math.atan2((e - s).y, (e - s).x)
    for i in range(n + 1):
        p = s + (e - s) * (i / max(1, n))
        parts.append(rbox(name + "_pk", (0.16, 0.1, h), (p.x, p.y, 0), color, bevel=0.03, origin="bottom"))
    mid = (s + e) / 2
    for z in (h * 0.35, h * 0.75):
        parts.append(rbox(name + "_rl", ((e - s).length, 0.06, 0.1), (mid.x, mid.y, z), color, bevel=0.02, rot=(0, 0, ang)))
    return join_apply(parts, name)


def cloud(name, loc, s=1.0, seed=0, color="white", emit=0.35):
    rng = random.Random(seed)
    parts = []
    m = mat(color, rough=0.9, emit=emit)
    for i in range(6):
        r = rng.uniform(1.2, 2.0) * s
        parts.append(sphere(name, r, (loc[0] + rng.uniform(-2.5, 2.5) * s, loc[1] + rng.uniform(-0.8, 0.8) * s, loc[2] + rng.uniform(0, 0.8) * s), subdiv=3, material=m, scale=(1, 0.8, 0.75)))
    return join_apply(parts, name)


def ground_plane(size=400, color="grass"):
    me = box_mesh("ground", (size, size, 0.2), origin="top")
    o = link(bpy.data.objects.new("ground", me))
    o.data.materials.append(mat(color, rough=0.85))
    return o


def road(name, start, end, width=7.0, sidewalk=2.2):
    s, e = Vector(start), Vector(end)
    L = (e - s).length
    ang = math.atan2((e - s).y, (e - s).x)
    mid = (s + e) / 2
    parts = []
    parts.append(rbox(name + "_r", (L, width, 0.06), (mid.x, mid.y, 0.0), "road", bevel=0, origin="bottom", rot=(0, 0, ang), rough=0.9))
    for sgn in (-1, 1):
        off = Vector((-math.sin(ang), math.cos(ang), 0)) * (width / 2 + sidewalk / 2) * sgn
        parts.append(rbox(name + "_sw", (L, sidewalk, 0.16), (mid.x + off.x, mid.y + off.y, 0.0), "sidewalk", bevel=0.04, origin="bottom", rot=(0, 0, ang), rough=0.8))
    n = int(L / 3.0)
    for i in range(n):
        p = s + (e - s) * ((i + 0.5) / n)
        parts.append(rbox(name + "_ln", (1.4, 0.18, 0.02), (p.x, p.y, 0.06), "line", bevel=0, origin="bottom", rot=(0, 0, ang)))
    return join_apply(parts, name)


def crosswalk(name, center, rot_z=0.0, width=7.0):
    parts = []
    for i in range(7):
        x = -width / 2 + 0.5 + i * (width - 1) / 6
        parts.append(rbox(name, (0.55, 2.6, 0.02), (x, 0, 0.065), "white", bevel=0, origin="bottom"))
    o = join_apply(parts, name)
    o.location = center
    o.rotation_euler = (0, 0, rot_z)
    return o


# ---------------------------------------------------------------- camera
def camera(name="Cam", lens=24, loc=(0, -10, 2), target=None):
    c = bpy.data.cameras.new(name)
    c.lens = lens
    c.clip_start = 0.1
    c.clip_end = 3000
    c.sensor_fit = "VERTICAL"
    c.sensor_height = 24
    o = link(bpy.data.objects.new(name, c))
    o.location = loc
    bpy.context.scene.camera = o
    if target is not None:
        t = target if isinstance(target, bpy.types.Object) else empty(name + "_tgt", target)
        tc = o.constraints.new("TRACK_TO")
        tc.target = t
        tc.track_axis = "TRACK_NEGATIVE_Z"
        tc.up_axis = "UP_Y"
        o["tgt"] = t.name
        return o, t
    return o, None


def cam_move(cam, tgt, keys, interp="BEZIER"):
    """keys: list of (frame, cam_loc, tgt_loc, lens or None)."""
    for k in keys:
        f, cl, tl = k[0], k[1], k[2]
        lens = k[3] if len(k) > 3 else None
        if cl is not None:
            key(cam, "location", f, cl, interp)
        if tl is not None and tgt is not None:
            key(tgt, "location", f, tl, interp)
        if lens is not None:
            cam.data.lens = lens
            cam.data.keyframe_insert("lens", frame=f)


def handheld(cam, strength=0.04, scale=25):
    wiggle(cam, "location", strength, scale)


def roll(cam, tgt, f, deg, axis=1, interp="BEZIER"):
    """Camera roll: the TRACK_TO constraint uses the target's Z axis as 'up', so rotating the target about the
    viewing axis (axis index: 1 = camera looking along +/-Y, 0 = along X) rolls the camera."""
    for c in cam.constraints:
        if c.type == "TRACK_TO":
            c.use_target_z = True
    rot = list(tgt.rotation_euler)
    rot[axis] = math.radians(deg)
    key(tgt, "rotation_euler", f, tuple(rot), interp)


def world_matrix(o):
    """World matrix computed from loc/rot/scale (valid even before the depsgraph has been evaluated)."""
    if o.parent is None:
        return o.matrix_basis.copy()
    return world_matrix(o.parent) @ o.matrix_parent_inverse @ o.matrix_basis


def attach(obj, parent):
    """Parent keeping the object's current (basis) world transform."""
    obj.parent = parent
    obj.matrix_parent_inverse = world_matrix(parent).inverted()


def _animated(o):
    ad = o.animation_data
    if ad and (ad.action or len(ad.drivers)):
        return True
    if len(o.constraints):
        return True
    if o.data is not None and getattr(o.data, "animation_data", None) and o.data.animation_data.action:
        return True
    return False


def _mat_mergeable(m):
    if m is None:
        return True
    if getattr(m, "surface_render_method", "DITHERED") == "BLENDED":
        return False
    if m.animation_data and m.animation_data.action:
        return False
    if m.node_tree:
        if m.node_tree.animation_data and m.node_tree.animation_data.action:
            return False
        for n in m.node_tree.nodes:
            if n.bl_idname in ("ShaderNodeObjectInfo", "ShaderNodeAttribute", "ShaderNodeTexCoord"):
                return False
    return True


def merge_static(chunk=400, verbose=True):
    """Join every static, opaque, unanimated mesh (and no animated ancestor) into a few big meshes.
    Cuts EEVEE per-object sync/draw overhead; the image is unchanged."""
    sc = bpy.context.scene
    anim_cache = {}

    def chain_animated(o):
        if o.name in anim_cache:
            return anim_cache[o.name]
        v = _animated(o) or (o.parent is not None and chain_animated(o.parent))
        anim_cache[o.name] = v
        return v

    cands = []
    for o in sc.objects:
        if o.type != "MESH" or o.children or o.modifiers or o.hide_render or o.data.shape_keys:
            continue
        if chain_animated(o):
            continue
        if not all(_mat_mergeable(s.material) for s in o.material_slots):
            continue
        if len(o.data.polygons) == 0:
            continue
        cands.append(o)
    n0 = len(sc.objects)
    # make mesh data single-user so join does not affect shared meshes elsewhere
    for o in cands:
        if o.data.users > 1:
            o.data = o.data.copy()
    groups = [cands[i:i + chunk] for i in range(0, len(cands), chunk)]
    for g in groups:
        if len(g) < 2:
            continue
        for o in g:
            if o.parent is not None:
                mw = o.matrix_world.copy()
                o.parent = None
                o.matrix_world = mw
        with bpy.context.temp_override(active_object=g[0], object=g[0], selected_objects=g, selected_editable_objects=g):
            bpy.ops.object.join()
    if verbose:
        print(f"merge_static: {len(cands)} static meshes -> {len(groups)} objects; scene objects {n0} -> {len(sc.objects)}")


def clear_view(f0, f1, margin=0.9, maxdim=5.0, step=3, verbose=True):
    """Hide small props (lamp posts, bulbs, branches...) the camera passes through or nearly touches.
    Characters and anything parented under them are never hidden."""
    sc = bpy.context.scene
    cam = sc.camera

    # anything with a face (custom prop "expr") protects its whole creature hierarchy
    prot = set()
    for o in sc.objects:
        if "expr" in o.keys() or o.get("is_char"):
            top = o
            while top.parent is not None and not top.parent.name.startswith("coin_root"):
                top = top.parent
            prot.add(top.name)

    def under_char(o):
        while o is not None:
            if o.get("is_char") or o.name in prot:
                return True
            o = o.parent
        return False

    objs = [o for o in sc.objects if o.type in ("MESH", "FONT") and not o.hide_render and not under_char(o)]
    hidden = set()
    for f in range(f0, f1 + 1, step):
        sc.frame_set(f)
        cp = cam.matrix_world.translation
        for o in objs:
            if o.name in hidden:
                continue
            pts = [o.matrix_world @ Vector(c) for c in o.bound_box]
            lo = Vector((min(p.x for p in pts), min(p.y for p in pts), min(p.z for p in pts)))
            hi = Vector((max(p.x for p in pts), max(p.y for p in pts), max(p.z for p in pts)))
            if max(hi - lo) > maxdim:
                continue
            d = Vector((max(lo.x - cp.x, 0, cp.x - hi.x), max(lo.y - cp.y, 0, cp.y - hi.y), max(lo.z - cp.z, 0, cp.z - hi.z))).length
            if d < margin:
                hidden.add(o.name)
    for n in hidden:
        bpy.data.objects[n].hide_render = True
    sc.frame_set(f0)
    if verbose and hidden:
        print("clear_view hid:", sorted(hidden)[:30], len(hidden))


def optimize_shadows(far=None, sun_res=None):
    """Cheaper shadows: coarser sun shadow maps and no shadow casting for objects far from the camera path."""
    E = os.environ
    far = far if far is not None else float(E.get("EE_SHFAR", "0") or 0)
    sun_res = sun_res if sun_res is not None else float(E.get("EE_SUNRES", "0") or 0)
    sc = bpy.context.scene
    if E.get("EE_MERGE", "0") == "1":
        merge_static()
    if sun_res:
        for o in sc.objects:
            if o.type == "LIGHT" and o.data.type == "SUN":
                o.data.shadow_maximum_resolution = sun_res
    if far:
        cam = sc.camera
        pts = []
        for f in range(sc.frame_start, sc.frame_end + 1, max(1, (sc.frame_end - sc.frame_start) // 6)):
            sc.frame_set(f)
            pts.append(cam.matrix_world.translation.copy())
        n = 0
        for o in sc.objects:
            if o.type != "MESH":
                continue
            c = o.matrix_world @ Vector(o.bound_box[0]) * 0.5 + o.matrix_world @ Vector(o.bound_box[6]) * 0.5
            rad = (o.matrix_world @ Vector(o.bound_box[6]) - o.matrix_world @ Vector(o.bound_box[0])).length / 2
            if min((c - p).length for p in pts) - rad > far:
                o.visible_shadow = False
                n += 1
        sc.frame_set(sc.frame_start)
        print("optimize_shadows: disabled", n)


def render_frames(out_dir, f0, f1, step=1):
    sc = bpy.context.scene
    os.makedirs(out_dir, exist_ok=True)
    sc.frame_start, sc.frame_end = f0, f1
    sc.frame_step = step
    sc.render.filepath = os.path.join(out_dir, "")
    bpy.ops.render.render(animation=True)


# ---------------------------------------------------------------- crowds & set dressing
SHIRTS = ["red", "blue", "yellow", "teal", "orange", "pink", "purple", "#3BB273", "white", "#FF6B6B", "#7B5CD6", "#2E9E6E", "#F2994A"]
PANTS = ["navy", "#5A4A3A", "#30333C", "#2F5FB0", "#6E5AA0", "#3A3A44"]
SKINS = ["skin", "skin2", "skin3", "#F0C8A8", "#E0AC80"]
HAIRS = ["hair", "hairblack", "#E0B050", "#C0602A", "#E3E3E8", "#3A2414"]


def random_char(name, loc, rot_z=0.0, rng=None, scale=1.0):
    r = rng or random.Random(shash(name))
    return Char(name, shirt=r.choice(SHIRTS), pants=r.choice(PANTS), skin=r.choice(SKINS), hair=r.choice(HAIRS),
                hair_style=r.choice(["short", "short", "short", "bun", "bald"]), hat=r.choice([None, None, None, "cap"]),
                hat_color=r.choice(["red", "blue", "yellow", "white"]), loc=loc, rot_z=rot_z, scale=scale,
                extra="glasses" if r.random() < 0.12 else None)


def crowd(name, f0, f1, spots, face=None, mood="idle", seed=0, exprs=("happy", "neutral", "happy", "surprised", "smug"), scale=1.0,
          keep=None):
    """Populate many townsfolk. spots: list of (x, y, z). face: (x, y) they all look toward (else random-ish).
    mood: 'idle' | 'cheer' (arms up, hops) | 'panic' (arms flail, jitter) | 'look' (heads turn to face).
    Returns the Char list. keep: optional list to append to."""
    rng = random.Random(seed)
    out = [] if keep is None else keep
    for i, (x, y, z) in enumerate(spots):
        if face is not None:
            ang = math.atan2(face[1] - y, face[0] - x) + math.pi / 2 + rng.uniform(-0.25, 0.25)
        else:
            ang = rng.uniform(0, 2 * math.pi)
        c = random_char(f"{name}{i}", (x, y, z), rot_z=ang, rng=rng, scale=scale * rng.uniform(0.92, 1.06))
        c.root["extra"] = 1
        e = rng.choice(exprs)
        c.expr(f0, e, variant=rng.randint(0, 2))
        ph = rng.uniform(0, 6.28)
        sp = rng.uniform(0.8, 1.25)
        step = 6
        for f in range(f0, f1 + 1, step):
            t = (f - f0) / FPS * sp + ph
            if mood == "cheer":
                up = 0.5 + 0.5 * math.sin(t * 5)
                key(c.hips, "location", f, (0, 0, 0.82 + 0.12 * max(0, math.sin(t * 5))))
                key(c.arm_l, "rotation_euler", f, (0, 0, math.radians(-150 - 20 * up)))
                key(c.arm_r, "rotation_euler", f, (0, 0, math.radians(150 + 20 * up)))
            elif mood == "panic":
                key(c.hips, "location", f, (0.06 * math.sin(t * 9), 0, 0.82 + 0.05 * abs(math.sin(t * 9))))
                key(c.arm_l, "rotation_euler", f, (math.radians(-120 + 50 * math.sin(t * 11)), 0, math.radians(-30)))
                key(c.arm_r, "rotation_euler", f, (math.radians(-120 + 50 * math.cos(t * 10)), 0, math.radians(30)))
            else:
                key(c.hips, "location", f, (0, 0, 0.82 + 0.018 * math.sin(t * 4)))
                key(c.arm_l, "rotation_euler", f, (math.radians(4 * math.sin(t * 2)), math.radians(-6), 0))
                key(c.arm_r, "rotation_euler", f, (math.radians(-4 * math.sin(t * 2)), math.radians(6), 0))
                key(c.neck, "rotation_euler", f, (0, 0, math.radians(14 * math.sin(t * 0.9))))
        out.append(c)
    return out


def scatter_spots(center, w, d, n, seed=0, min_gap=0.9, z=0.16, rot=0.0):
    """Jittered grid inside a w x d rectangle (rotated by rot) -> list of (x, y, z)."""
    rng = random.Random(seed)
    cols = max(1, int(math.sqrt(n * w / d)))
    rows = max(1, math.ceil(n / cols))
    sx, sy = w / cols, d / rows
    pts = []
    ca, sa = math.cos(rot), math.sin(rot)
    for i in range(rows):
        for j in range(cols):
            if len(pts) >= n:
                break
            lx = -w / 2 + (j + 0.5) * sx + rng.uniform(-0.3, 0.3) * sx + (0.25 * sx if i % 2 else 0)
            ly = -d / 2 + (i + 0.5) * sy + rng.uniform(-0.3, 0.3) * sy
            pts.append((center[0] + lx * ca - ly * sa, center[1] + lx * sa + ly * ca, z))
    return pts


def _catenary(p0, p1, sag, n):
    a, b = Vector(p0), Vector(p1)
    return [a.lerp(b, i / (n - 1)) - Vector((0, 0, sag * 4 * (i / (n - 1)) * (1 - i / (n - 1)))) for i in range(n)]


def wire(name, pts, r=0.025, color="#2A2A30"):
    cu = bpy.data.curves.new(name, "CURVE")
    cu.dimensions = "3D"
    cu.bevel_depth = r
    cu.bevel_resolution = 1
    sp = cu.splines.new("POLY")
    sp.points.add(len(pts) - 1)
    for p_, v in zip(sp.points, pts):
        p_.co = (v.x, v.y, v.z, 1)
    o = link(bpy.data.objects.new(name, cu))
    o.data.materials.append(mat(color, rough=0.6))
    o.visible_shadow = False
    return o


BULB_COLS = ["#FFD447", "#FF6B6B", "#6CC6FF", "#8BE06C", "#FFA94D", "#F7F5F0"]


def string_lights(name, p0, p1, n=14, sag=0.8, glow=3.0, colors=None, r=0.11):
    """Festoon of glowing bulbs between two points (joined into one mesh per colour)."""
    pts = _catenary(p0, p1, sag, 32)
    wire(name + "_w", pts)
    cols = colors or BULB_COLS
    groups = {}
    for i, p in enumerate(_catenary(p0, p1, sag, n)):
        groups.setdefault(cols[i % len(cols)], []).append(sphere(name + "_b", r, (p.x, p.y, p.z - r), parent=None, subdiv=2,
                                                                  material=mat(cols[i % len(cols)], emit=glow)))
    out = []
    for c_, objs in groups.items():
        o = join_apply(objs, name + "_bulbs")
        o.visible_shadow = False
        out.append(o)
    return out


FLAG_COLS = ["#E23B33", "#FFD447", "#2F6FD6", "#3BB273", "#F59A3B", "#F4A8BC", "#8A5CD6"]


def bunting(name, p0, p1, n=12, sag=0.6, size=0.45, colors=None):
    """Triangular pennant flags hanging from a string."""
    pts = _catenary(p0, p1, sag, 32)
    wire(name + "_w", pts, r=0.018, color="white")
    cols = colors or FLAG_COLS
    d = (Vector(p1) - Vector(p0)).normalized()
    groups = {}
    for i, p in enumerate(_catenary(p0, p1, sag, n)[:-1]):
        me = bpy.data.meshes.new(name + "_f")
        a = p - d * size * 0.45
        b = p + d * size * 0.45
        c_ = p - Vector((0, 0, size))
        me.from_pydata([tuple(a), tuple(b), tuple(c_)], [], [(0, 1, 2)])
        o = link(bpy.data.objects.new(name + "_f", me))
        so = o.modifiers.new("s", "SOLIDIFY")
        so.thickness = 0.02
        groups.setdefault(cols[i % len(cols)], []).append(o)
        o.data.materials.append(mat(cols[i % len(cols)], rough=0.7))
    return [join_apply(v, name + "_flags") for v in groups.values()]


def flower_box(name, loc, w=1.0, rot_z=0.0, colors=("#FF6B6B", "#FFD447", "#F4A8BC", "#FFFFFF")):
    R = empty(name, loc, rot=(0, 0, rot_z))
    rbox(name + "_bx", (w, 0.3, 0.25), (0, 0, 0), "wood", bevel=0.03, origin="bottom", parent=R)
    rng = random.Random(shash(name))
    for i in range(int(w / 0.18)):
        x = -w / 2 + 0.1 + i * 0.18
        sphere(name + "_lf", 0.11, (x, 0, 0.3), "leaf", parent=R, subdiv=1)
        sphere(name + "_fl", 0.07, (x + 0.04, -0.06, 0.38 + rng.uniform(0, 0.06)), parent=R, subdiv=1,
               material=mat(rng.choice(colors), rough=0.5))
    return R


def bench(name, loc, rot_z=0.0):
    R = empty(name, loc, rot=(0, 0, rot_z))
    for z, y in ((0.45, 0), (0.75, 0.22)):
        rbox(name + "_s", (1.8, 0.4 if z < 0.5 else 0.08, 0.08 if z < 0.5 else 0.4), (0, y, z), "wood", bevel=0.02, parent=R)
    for x in (-0.75, 0.75):
        rbox(name + "_l", (0.08, 0.4, 0.45), (x, 0, 0), "black", bevel=0.01, origin="bottom", parent=R)
    return R


def skyline(name, center=(0, 0), r0=90, r1=170, n=90, seed=0, night=False, arc=(0, 360), floors=(1, 4), tree_ratio=0.35, z=0.0):
    """Cheap background town filling the horizon: simple houses + trees scattered in a ring, joined per material."""
    rng = random.Random(seed)
    byc = {}
    a0, a1 = math.radians(arc[0]), math.radians(arc[1])
    for i in range(n):
        a = rng.uniform(a0, a1)
        rr = rng.uniform(r0, r1)
        x, y = center[0] + math.cos(a) * rr, center[1] + math.sin(a) * rr
        rot = rng.uniform(0, math.pi)
        if rng.random() < tree_ratio:
            s = rng.uniform(1.4, 2.6)
            byc.setdefault("trunk", []).append(cyl(name + "t", 0.35 * s, 1.6 * s, (x, y, z), "trunk", verts=6, bevel=0))
            byc.setdefault("leaf" if rng.random() < 0.5 else "leaf2", []).append(
                sphere(name + "l", 1.3 * s, (x, y, z + 2.4 * s), "leaf", subdiv=1))
            continue
        fl = rng.randint(*floors)
        w, d, h = rng.uniform(4, 6.5), rng.uniform(4, 6), 2.6 * fl
        wall = rng.choice(WALLS)
        byc.setdefault(wall, []).append(rbox(name + "h", (w, d, h), (x, y, z), wall, bevel=0.0, origin="bottom", rot=(0, 0, rot)))
        roofc = rng.choice(ROOFS)
        rf = wedge_roof(name + "r", w, d, 1.5, (x, y, z + h), roofc)
        rf.rotation_euler = (0, 0, rot)
        for md in list(rf.modifiers):
            if md.type == "BEVEL":
                rf.modifiers.remove(md)
        byc.setdefault("roof_" + roofc, []).append(rf)
        # window strips (lit at night)
        for k in range(fl):
            for side in (-1, 1):
                ox, oy = -math.sin(rot) * side * (d / 2 + 0.03), math.cos(rot) * side * (d / 2 + 0.03)
                byc.setdefault("win", []).append(rbox(name + "w", (w * 0.7, 0.06, 0.8), (x + ox, y + oy, z + 1.0 + k * 2.6), "glass", bevel=0,
                                                      rot=(0, 0, rot), material=mat("#FFE9A8" if night else "#9CCBEA", rough=0.1,
                                                                                    emit=1.3 if night else 0.0)))
    out = []
    for k, objs in byc.items():
        o = join_apply(objs, f"{name}_{k}")
        out.append(o)
    return out



_HG_PROTOS = {}


def _hg_protos(night, floors, rng):
    """Template meshes for house_grid: ~30 houses + 6 trees, built once per (night, floors) and shared by every
    placement (linked duplicates). Built at the origin, facing -Y (windows/door on the -Y side)."""
    key = (night, tuple(floors))
    if key in _HG_PROTOS:
        return _HG_PROTOS[key]
    wmat = mat("#FFE9A8" if night else "#9CCBEA", rough=0.1, emit=1.3 if night else 0.0)
    W0, D0 = 5.25, 4.7
    houses, trees = [], []

    def keep(o):
        me = o.data
        me.use_fake_user = True
        bpy.data.objects.remove(o, do_unlink=True)
        return me

    for i in range(30):
        fl = floors[0] + i % (floors[1] - floors[0] + 1)
        h = 2.6 * fl
        wall = WALLS[(i * 5 + rng.randrange(3)) % len(WALLS)]
        parts = [rbox("hgp_h", (W0, D0, h), (0, 0, 0), wall, bevel=0.0, origin="bottom",
                      material=tex_mat("plaster", wall, rough=0.7))]
        rf = wedge_roof("hgp_r", W0, D0, 1.5, (0, 0, h), ROOFS[(i * 7 + rng.randrange(2)) % len(ROOFS)])
        for md in list(rf.modifiers):
            if md.type == "BEVEL":
                rf.modifiers.remove(md)
        parts.append(rf)
        for k in range(fl):
            for wx in (-W0 * 0.25, W0 * 0.25):
                parts.append(rbox("hgp_w", (0.9, 0.08, 1.0), (wx, -(D0 / 2 + 0.02), 1.2 + k * 2.6), "glass", bevel=0, material=wmat))
        parts.append(rbox("hgp_d", (0.9, 0.08, 1.7), (0, -(D0 / 2 + 0.02), 0), ["yellow", "red", "blue", "white"][i % 4],
                          bevel=0, origin="bottom"))
        houses.append(keep(join_apply(parts, "hgp_house")))
    for i in range(6):
        parts = [cyl("hgp_t", 0.3, 1.5, (0, 0, 0), "trunk", verts=6, bevel=0),
                 sphere("hgp_l", 1.25, (0, 0, 2.3), "leaf" if i % 2 else "leaf2", subdiv=1)]
        trees.append(keep(join_apply(parts, "hgp_tree")))
    _HG_PROTOS[key] = (houses, trees, W0, D0)
    return _HG_PROTOS[key]


def house_grid(name, x0, x1, y0, y1, dx=7.5, dy=14.0, avoid=(), seed=0, night=False, floors=(1, 3), z=0.0, roads=True,
               tree_ratio=0.18, max_n=600, inside=None, pad=3.5):
    """Dense background neighbourhood: rows of simple houses (facing alternate streets) + streets.
    Houses/trees are linked duplicates of a few template meshes (fast to build, light on memory); each is one object
    tagged ['bg'] so shots can hide any that block the camera (see cull_extras).
    avoid: list of (xmin, xmax, ymin, ymax) rectangles to keep empty; inside: optional (cx, cy, R) disc."""
    rng = random.Random(seed)
    houses, trees, W0, D0 = _hg_protos(night, floors, random.Random(1234))
    out, quads = [], []
    n = 0
    def blocked(x, y, pad=pad):
        if inside is not None and math.hypot(x - inside[0], y - inside[1]) > inside[2]:
            return True
        return any(a - pad < x < b + pad and c - pad < y < d + pad for a, b, c, d in avoid)

    def place(me, nm, loc, rot, scl):
        o = link(bpy.data.objects.new(nm, me))
        o.location, o.rotation_euler, o.scale = loc, rot, scl
        o["bg"] = 1
        out.append(o)

    y = y0
    row = 0
    while y <= y1 and n < max_n:
        face = math.pi if row % 2 else 0.0
        if roads and row % 2 == 0:
            ry = y - dy / 2
            x = x0
            while x < x1:
                if not blocked(x + 5, ry, pad=4):
                    quads.append((x + 5, ry))
                x += 10
        x = x0 + (rng.uniform(0, dx) if row % 2 else 0)
        while x <= x1 and n < max_n:
            jx, jy = x + rng.uniform(-0.8, 0.8), y + rng.uniform(-0.8, 0.8)
            x += dx
            if blocked(jx, jy):
                continue
            if rng.random() < tree_ratio:
                s_ = rng.uniform(1.0, 1.6)
                place(rng.choice(trees), name + "_tree", (jx, jy, z), (0, 0, rng.uniform(0, 6.28)), (s_, s_, s_))
                continue
            w, d = rng.uniform(4.5, 6.0), rng.uniform(4.2, 5.2)
            place(rng.choice(houses), name + "_house", (jx, jy, z), (0, 0, face), (w / W0, d / D0, 1.0))
            n += 1
        y += dy / 2
        row += 1
    if quads:
        me = bpy.data.meshes.new(name + "_roads")
        vs, fs = [], []
        for cx, cy in quads:
            i = len(vs)
            vs += [(cx - 5.1, cy - 2.5, z + 0.05), (cx + 5.1, cy - 2.5, z + 0.05), (cx + 5.1, cy + 2.5, z + 0.05), (cx - 5.1, cy + 2.5, z + 0.05)]
            fs.append((i, i + 1, i + 2, i + 3))
        me.from_pydata(vs, [], fs)
        me.materials.append(mat("road"))
        o = link(bpy.data.objects.new(name + "_roads", me))
        out.append(o)
    return out


def merge_bg(verbose=True):
    """After culling: fold every visible, un-animated background object (['bg']) into one mesh per parent.
    EEVEE re-syncs each object every frame, so ~1500 house objects cost ~5 s/frame; one merged mesh costs almost nothing."""
    import numpy as np
    sc = bpy.context.scene
    groups = {}
    for o in sc.objects:
        if o.get("bg") and o.type == "MESH" and not o.hide_render and not o.animation_data and not o.modifiers:
            groups.setdefault(o.parent.name if o.parent else "", []).append(o)
    cache = {}
    total = 0
    for pname, objs in groups.items():
        par = bpy.data.objects[pname] if pname else None
        pinv = par.matrix_world.inverted() if par else None
        mats, cos, lvs, lstarts, ltots, mids, smooth = [], [], [], [], [], [], []
        nv = nl = 0
        for o in objs:
            me = o.data
            if me.name not in cache:
                co = np.empty(len(me.vertices) * 3, dtype=np.float32); me.vertices.foreach_get("co", co)
                lv = np.empty(len(me.loops), dtype=np.int32); me.loops.foreach_get("vertex_index", lv)
                ls = np.empty(len(me.polygons), dtype=np.int32); me.polygons.foreach_get("loop_start", ls)
                lt = np.empty(len(me.polygons), dtype=np.int32); me.polygons.foreach_get("loop_total", lt)
                mi = np.empty(len(me.polygons), dtype=np.int32); me.polygons.foreach_get("material_index", mi)
                sm = np.empty(len(me.polygons), dtype=bool); me.polygons.foreach_get("use_smooth", sm)
                cache[me.name] = (co.reshape(-1, 3), lv, ls, lt, mi, sm, list(me.materials))
            co, lv, ls, lt, mi, sm, ms = cache[me.name]
            M = o.matrix_world if par is None else pinv @ o.matrix_world
            A = np.array(M, dtype=np.float64)
            cos.append((co @ A[:3, :3].T + A[:3, 3]).astype(np.float32))
            lvs.append(lv + nv); lstarts.append(ls + nl); ltots.append(lt)
            remap = []
            for m in ms:
                if m not in mats:
                    mats.append(m)
                remap.append(mats.index(m))
            remap = np.array(remap or [0], dtype=np.int32)
            mids.append(remap[np.clip(mi, 0, len(remap) - 1)]); smooth.append(sm)
            nv += len(co); nl += len(lv)
        name = (pname or "town") + "_bgmerged"
        me = bpy.data.meshes.new(name)
        me.vertices.add(nv); me.vertices.foreach_set("co", np.concatenate(cos).ravel())
        me.loops.add(nl); me.loops.foreach_set("vertex_index", np.concatenate(lvs))
        np_ = sum(len(x) for x in ltots)
        me.polygons.add(np_)
        me.polygons.foreach_set("loop_start", np.concatenate(lstarts)); me.polygons.foreach_set("loop_total", np.concatenate(ltots))
        me.polygons.foreach_set("material_index", np.concatenate(mids)); me.polygons.foreach_set("use_smooth", np.concatenate(smooth))
        for m in mats:
            me.materials.append(m)
        me.update(); me.validate()
        mo = link(bpy.data.objects.new(name, me))
        if par:
            mo.parent = par
            mo.matrix_parent_inverse.identity()
        for o in objs:
            bpy.data.objects.remove(o, do_unlink=True)
        total += len(objs)
    if verbose:
        print("merge_bg: merged", total, "objects into", len(groups))
    return total


def cull_extras(f0, f1, radius=3.4, step=4, verbose=True):
    """Per shot: hide crowd extras (root['extra']) that come within `radius` of the camera or sit just in front of the
    lens, and background houses/trees (['bg']) whose padded box holds the camera or blocks the first 6 m of the view.
    Evaluated frame by frame (sets can move, e.g. the flipping coin)."""
    sc = bpy.context.scene
    cam = sc.camera
    if cam is None:
        return 0
    roots = [o for o in sc.objects if o.get("extra")]
    bgs = [o for o in sc.objects if o.get("bg")]
    hide_r, hide_b = set(), set()
    bounds = {}
    for o in bgs:
        bb = o.bound_box
        lo = Vector((min(v[0] for v in bb), min(v[1] for v in bb), min(v[2] for v in bb)))
        hi = Vector((max(v[0] for v in bb), max(v[1] for v in bb), max(v[2] for v in bb)))
        bounds[o.name] = (lo - Vector((1.0, 1.0, 1.0)), hi + Vector((1.0, 1.0, 1.0)), max(lo.length, hi.length) + 1.8)
    for f in list(range(f0, f1 + 1, step)) + [f1]:
        sc.frame_set(f)
        mw = cam.matrix_world.copy()
        c = mw.translation.copy()
        fwd = (mw.to_3x3() @ Vector((0, 0, -1))).normalized()
        ray = [c + fwd * (k * 0.5) for k in range(13)]
        for o in roots:
            if o.name in hide_r:
                continue
            p = o.matrix_world.translation + Vector((0, 0, 1.6 * o.scale.z))
            d = p - c
            ahead = d.dot(fwd)
            lateral = (d - fwd * ahead).length
            if d.length < radius or (0 < ahead < 6.0 and lateral < 0.9 + ahead * 0.12):
                hide_r.add(o.name)
        for o in bgs:
            if o.name in hide_b:
                continue
            mwo = o.matrix_world
            lo, hi, rad = bounds[o.name]
            if (mwo.translation - c).length > rad * max(o.scale) + 9.0:
                continue
            inv = mwo.inverted()
            for q in ray:
                ql = inv @ q
                if lo.x < ql.x < hi.x and lo.y < ql.y < hi.y and lo.z < ql.z < hi.z:
                    hide_b.add(o.name)
                    break
    # a camera that ends up inside a building hides that building
    for o in [o for o in sc.objects if o.get("bgin") and not o.hide_render]:
        bb = o.bound_box
        lo = Vector((min(v[0] for v in bb), min(v[1] for v in bb), min(v[2] for v in bb))) - Vector((0.25, 0.25, 0.25))
        hi = Vector((max(v[0] for v in bb), max(v[1] for v in bb), max(v[2] for v in bb))) + Vector((0.25, 0.25, 0.25))
        for f in list(range(f0, f1 + 1, step)) + [f1]:
            sc.frame_set(f)
            ql = o.matrix_world.inverted() @ cam.matrix_world.translation
            if lo.x < ql.x < hi.x and lo.y < ql.y < hi.y and lo.z < ql.z < hi.z:
                hide_b.add(o.name)
                break
    for nm in hide_r:
        o = bpy.data.objects[nm]
        for ch in [o] + list(o.children_recursive):
            ch.hide_render = True
    for nm in hide_b:
        bpy.data.objects[nm].hide_render = True
    sc.frame_set(f0)
    if verbose:
        print("cull_extras: hid", len(hide_r), "of", len(roots), "extras;", len(hide_b), "of", len(bgs), "bg objects")
    return len(hide_r)


def auto_idle(f0, f1, verbose=True):
    """Give every character whose body isn't animated a subtle breathing bob + arm sway, so nobody stands frozen."""
    sc = bpy.context.scene
    n = 0
    for root in [o for o in sc.objects if o.get("is_char")]:
        name = root.name
        kids = {c.name: c for c in root.children_recursive}
        hips = kids.get(name + "_hips")
        if hips is None or (hips.animation_data and hips.animation_data.action):
            continue
        rng = random.Random(shash(name))
        ph, sp = rng.uniform(0, 6.28), rng.uniform(0.85, 1.15)
        z0 = hips.location.z
        arms = [kids.get(name + "_shL"), kids.get(name + "_shR")]
        free_arms = [a for a in arms if a is not None and not (a.animation_data and a.animation_data.action)]
        base = {a.name: tuple(a.rotation_euler) for a in free_arms}
        for f in range(f0, f1 + 1, 8):
            t = (f - f0) / FPS * sp + ph
            key(hips, "location", f, (hips.location.x, hips.location.y, z0 + 0.014 * math.sin(t * 3.6)))
            for k, a in enumerate(free_arms):
                b0 = base[a.name]
                key(a, "rotation_euler", f, (b0[0] + math.radians(3.5 * math.sin(t * 1.8 + k)), b0[1], b0[2]))
        n += 1
    if verbose:
        print("auto_idle:", n)
    return n
