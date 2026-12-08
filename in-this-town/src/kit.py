"""Shared shot-script helpers: timing, mouth envelopes, shot ranges, camera rig, CLI runner."""
import json
import math
import os
import random
import sys

import blib as B
from timing import Timing

bpy = B.bpy
r = math.radians


class Story:
    def __init__(self, here):
        self.here = here
        self.T = Timing(os.path.join(here, "timing.json"))
        self.env = {}
        mp = os.path.join(here, "mouth.json")
        if os.path.exists(mp):
            self.env = json.load(open(mp))

    def talk(self, speaker, f0, f1):
        env = self.env.get(speaker, [])
        return {f: bool(env[f - 1]) for f in range(f0, f1 + 1) if 0 <= f - 1 < len(env)}

    def shot_range(self, first_line, last_line):
        T = self.T
        ids = list(T.lines.keys())
        f0 = T.F(T.s(first_line)) if first_line != ids[0] else 1
        i = ids.index(last_line)
        f1 = T.F(T.s(ids[i + 1])) - 1 if i + 1 < len(ids) else T.F(T.total)
        return f0, f1


def cam_rig(lens=24):
    return B.camera(lens=lens, loc=(0, -10, 2), target=(0, 0, 1))


def run(shots):
    argv = sys.argv[sys.argv.index("--") + 1:]
    shot, mode, out = argv[0], argv[1], argv[2]
    B.reset_scene()
    random.seed(B.shash(shot))
    if mode in ("final", "ftest"):
        B.setup_render((540, 960), samples=12)
    else:
        B.setup_render((270, 480), samples=4)
    B.setup_compositor()
    f0, f1 = shots[shot]()
    sc = bpy.context.scene
    sc.frame_start, sc.frame_end = f0, f1
    sc.render.use_persistent_data = os.environ.get("EE_PERSIST", "1") == "1"
    B.optimize_shadows()
    B.auto_idle(f0, f1)
    B.cull_extras(f0, f1)
    if os.environ.get("NO_CLEARVIEW") != "1":
        B.clear_view(f0, f1)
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
