"""最小位移地形测试：验证 srctools 写入 dispinfo 后能否被 VBSP 接受。

这里刻意不调用 make_maze_alone.py，只造一块 1024×1024 的 9×9 位移面，
四周用普通方块围住，生成 maps/disp_py_test.vmf 后交给 vbsp 编译。
目的：先确认 Python 侧字段顺序、normals/distances/offsets 写法正确，
再往上升地图里搬。
"""
import math
import os
import subprocess
from pathlib import Path

from srctools.math import Vec
from srctools.vmf import VMF, DispFlag, DispVertex, Side

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "maps"
OUT.mkdir(parents=True, exist_ok=True)
GAME = Path(os.environ.get("L4D2_GAME", r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2"))
BIN = GAME / "bin"
L4D2 = GAME / "left4dead2"

MAP = "disp_py_test"
vmf = VMF()
vmf.spawn["classname"] = "worldspawn"
vmf.spawn["skyname"] = "sky_l4d_night02_hdr"


def box(lo, hi, mat):
    vmf.add_brush(vmf.make_prism(Vec(*lo), Vec(*hi), mat))


def disp_patch(x0, y0, x1, y1, base_z, heights, mat, side_mat=None):
    """一块 512×512 / power3 位移面。

    heights 是 9×9 的列表，行 r 沿 +Y、列 c 沿 +X，值 >= 0，
    表示相对 base_z 的抬升。所有相邻块共用边界高度时不会裂缝。
    """
    prism = vmf.make_prism(Vec(x0, y0, base_z - 256), Vec(x1, y1, base_z), mat)
    old_top = prism.top
    top = Side(
        vmf,
        old_top.planes,
        mat=mat,
        uaxis=old_top.uaxis,
        vaxis=old_top.vaxis,
        disp_power=3,
    )
    top.disp_pos = Vec(x0, y0, base_z)
    top.disp_flags = DispFlag.COLL_ALL
    top.disp_elevation = 0.0
    size = 9
    for r in range(size):
        for c in range(size):
            v = top._disp_verts[r * size + c]
            v.normal = Vec(0, 0, 1)
            v.distance = max(0.0, float(heights[r][c]))
            v.offset = Vec()
            v.offset_norm = Vec(0, 0, 1)
            v.alpha = 0.0
    prism.solid.sides = [top if s is old_top else s for s in prism.solid.sides]
    vmf.add_brush(prism)
    return top


# 1024×1024 的地形块，中心隆起 160 单位，边缘 0；
# 相邻四块用同一个高度函数，验证共享边界。
PATCH = 512
for j in range(2):
    for i in range(2):
        x0, y0 = i * PATCH, j * PATCH
        rows = []
        for r in range(9):
            row = []
            for c in range(9):
                x = x0 + c * PATCH / 8
                y = y0 + r * PATCH / 8
                # 中心峰 + 轻微波纹，四块边界仍由同一函数取值
                h = 160.0 * math.exp(-(((x - 512) / 360) ** 2 + ((y - 512) / 360) ** 2))
                h += 18.0 * math.sin(x / 90) * math.cos(y / 110)
                row.append(h)
            rows.append(row)
        disp_patch(x0, y0, x0 + PATCH, y0 + PATCH, 0.0, rows,
                   "nature/dirtfloor009c", "nature/blendrockcavewall")

# 四周挡一圈，防止 VBSP 报 leak；顶部留天空盒。
box((-512, -512, -256), (2048, -480, 512), "TOOLS/TOOLSSKYBOX")
box((-512, 1536, -256), (2048, 2048, 512), "TOOLS/TOOLSSKYBOX")
box((-512, -480, -256), (-480, 1536, 512), "TOOLS/TOOLSSKYBOX")
box((1536, -480, -256), (2048, 1536, 512), "TOOLS/TOOLSSKYBOX")
box((-512, -512, 512), (2048, 2048, 544), "TOOLS/TOOLSSKYBOX")

# 出生点与光，保证 BSP 有玩家实体、VRAD 有光照
vmf.create_ent("info_player_start", origin="512 180 32", angles="0 90 0")
vmf.create_ent("light_environment", origin="512 512 500", angles="0 -35 0",
               _light="255 245 225 500", _ambient="120 140 170 180", pitch="-35")
vmf.create_ent("light", origin="512 300 300", _light="255 245 225 500", _distance="900")

vmf.export(open(OUT / f"{MAP}.vmf", "w", encoding="utf8"))
print(f"written {OUT / MAP}.vmf")

if os.environ.get("MAZE_COMPILE", "1") != "0":
    log_path = OUT / f"{MAP}.log"
    with open(log_path, "w", encoding="utf8") as log:
        for exe, args in [
            ("vbsp.exe", [str(BIN / "vbsp.exe"), "-game", str(L4D2), f"{MAP}.vmf"]),
            ("vrad.exe", [str(BIN / "vrad.exe"), "-fast", "-both", "-game", str(L4D2), f"{MAP}.bsp"]),
        ]:
            log.write(f"\n=== {exe} ===\n")
            log.flush()
            p = subprocess.run(args, cwd=OUT, stdout=log, stderr=subprocess.STDOUT, text=True)
            if p.returncode != 0:
                raise SystemExit(f"{exe} 失败，日志见 {log_path}")
    print(f"compiled {OUT / MAP}.bsp")
