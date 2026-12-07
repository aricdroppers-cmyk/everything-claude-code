import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import importlib

import blib as B

importlib.reload(B)
import math

out = sys.argv[sys.argv.index("--") + 1] if "--" in sys.argv else "/tmp/lookdev.png"
B.reset_scene()
B.setup_render((540, 960), samples=8)
B.setup_compositor()
B.sky_world()
B.sun(rot=(52, 0, -40), strength=2.6)
B.ground_plane()
B.road("road1", (-60, 0, 0), (60, 0, 0))
B.crosswalk("cw", (6, 0, 0))
# houses along north side (y>0)
specs = [(-16, 1, "pink", "blue"), (-9, 2, "cream", "red"), (-2, 1, "mint", "red"), (5, 3, "#F6C77A", "blue"), (12, 1, "#A9D3F5", "red")]
for i, (x, n, w, r) in enumerate(specs):
    t = B.Tower(f"h{i}", (x, 9.5, 0.16), floors=n, wall=w, roof=r, rot_z=math.pi)
    B.fence(f"f{i}", (x - 2.6, 6.6, 0.16), (x + 2.6, 6.6, 0.16))
    B.tree(f"t{i}", (x + 3.4, 7.5, 0.16), s=0.9)
# mystery tower far back
mt = B.Tower("myst", (2, 60, 0), floors=40, w=6, d=6, wall="#6B4FA8", roof="#3B2A6B", shutter=None, trim="#4A3A80", win_glow=1.5, roof_kind="spire")
for i in range(6):
    B.cloud(f"cl{i}", (-40 + i * 16, 80 + (i % 2) * 20, 35 + (i % 3) * 6), s=2.0, seed=i)
max_ = B.Char("Max", shirt="#E23B33", pants="navy", hair="hair", hat="cap", hat_color="blue", loc=(0, 4.0, 0.16), rot_z=0)
max_.expr(1, "happy")
B.car("car1", (-8, -1.8, 0.06), "yellow", rot_z=math.pi / 2)
B.lamp("lp", (-4, 4.2, 0.16))
cam, tgt = B.camera(lens=26, loc=(1.6, -3.6, 1.6), target=(0, 4.0, 2.0))
sc = B.bpy.context.scene
sc.frame_set(1)
sc.render.filepath = out
t = time.time()
B.bpy.ops.render.render(write_still=True)
print("RENDER_TIME", time.time() - t)
