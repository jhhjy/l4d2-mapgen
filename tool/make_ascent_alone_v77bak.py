"""
爬山（攀升）地图生成器 —— Source 位移地形 + 盘山道

============================================================================
这张图在做什么
============================================================================
从南侧山脚出生，沿五段“之”字形盘山道爬到山顶（高差 1500 单位，约 28.5 米），
途中在三个转角平台捡三桶汽油，山顶三台发电机全部启动后，安全屋门解锁，
进入安全屋触发通关。

地形不是“平板 + 假山模型”，而是 **Source 位移面（displacement / dispinfo）**：
  · 3×3 块 1536×1536 的位移笔刷拼成 4608×4608 的山体；
  · 每块 power=3，即 9×9 控制点，采样间隔 192 单位；
  · 相邻块的边界共用同一个高度函数，边界高度一致；独立 brush 之间的位移边缘
    仍可能出现极细的视觉接缝，见下方“已知问题”；
  · 每个控制点写入草/碎石混合 alpha，vrad 按坡面高低与材质混合打光；
  · 位移顶点的 normal 必须保持 (0,0,1)：它同时是位移方向，写斜法线会把顶点
    横向拉走，山体变成尖刺；这是本次实机踩出来的第二个大坑。
  · 位移面只负责“山体外观/碰撞”，真正的可行走路线是另外铺的盘山道笔刷，
    这样 NAV 不会被陡峭岩壁切断。

盘山道为什么单独做笔刷：
  L4D2 的 navmesh 对超过约 45° 的斜面会拒绝生成，位移山体为了“像山”必然有陡崖；
  把可行走面做成 5~10° 的实体斜坡，位移山体只做背景，就能同时保证“像山”和“能走”。

============================================================================
环境变量
============================================================================
MAZE_OUT        输出基名，默认 maze_ascent；测试时用 maze_ascent_test，不覆盖正式图
MAZE_SEED       随机种子；地形噪声/岩石点缀会随种子变化，盘山道布局固定
MAZE_COMPILE    1=编译 vbsp+vrad，0=只写 VMF
MAZE_ASCENT_PATCH  每块位移面的边长，默认 1536（必须是 64 的倍数，保证 9×9 采样）
MAZE_ASCENT_NP     位移面每边块数，默认 3（地图边长 = PATCH * NP = 4608）
MAZE_ASCENT_PEAK   山顶基准高度，默认 1500
MAZE_GATE_LOCKED   1=山顶安全屋门锁，必须三台发电机；0=验收版直接开门
MAZE_BOSS          1=生成 Tank/Witch；0=验收版不生成
MAZE_TRAPS         1=生成地刺等机关；0=验收版不生成

============================================================================
产物
============================================================================
maps/maze_ascent.vmf        可拖进 Hammer 看
maps/maze_ascent.route.json 盘山道分段/转角/油桶/发电机坐标，给自动走图脚本读
maps/maze_ascent.bsp        编译结果

============================================================================
已知问题
============================================================================
leg14 的紫色竖缝已在 v5 定位为安全屋门板材质问题：原来的 prodventa 排气板
在夜间被天空光染成淡紫；v5 改成 metal/metaldoor028a 后已消失。
v6 继续处理安全屋门框、山顶植被/露岩密度和感染者刷点，走图回归仍以 24 段为准。
"""
import json
import math
import os
import random
import subprocess
import sys
from pathlib import Path

from srctools.math import Vec
from srctools.vmf import VMF, DispFlag, DispVertex, Entity, Output, Side, Solid, UVAxis

# ----------------------------------------------------------------------------
# 基础路径与编译环境
# ----------------------------------------------------------------------------
GAME = Path(os.environ.get("L4D2_GAME", r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2"))
BIN = GAME / "bin"
L4D2 = GAME / "left4dead2"
if getattr(sys, "frozen", False):
    ROOT = Path(os.environ.get("MAZE_PROJECT_ROOT", Path.cwd()))
else:
    ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "maps"
OUT.mkdir(parents=True, exist_ok=True)

MAP_BASE_RAW = os.environ.get("MAZE_OUT", "maze_ascent").strip() or "maze_ascent"
MAP_BASE = "".join(ch for ch in MAP_BASE_RAW if ch.isalnum() or ch in "_-") or "maze_ascent"
COMPILE = os.environ.get("MAZE_COMPILE", "1") != "0"
GATE_LOCKED = os.environ.get("MAZE_GATE_LOCKED", "1") != "0"
BOSS_ON = os.environ.get("MAZE_BOSS", "1") != "0"
TRAPS_ON = os.environ.get("MAZE_TRAPS", "1") != "0"

# 种子：只影响地形噪声与点缀，不影响盘山道布局（保证可复现、可自动走图）
SEED_RAW = os.environ.get("MAZE_SEED", "20261124")
try:
    SEED = int(SEED_RAW)
except ValueError:
    import hashlib
    SEED = int(hashlib.md5(SEED_RAW.encode("utf8")).hexdigest()[:8], 16)
rng = random.Random(SEED)

# 尺寸：PATCH 必须是 64 的倍数；NP 是每边块数；W 是地图边长
PATCH = int(os.environ.get("MAZE_ASCENT_PATCH", "1536"))
if PATCH % 64 != 0 or PATCH < 256:
    raise SystemExit("MAZE_ASCENT_PATCH 必须是 >=256 且能被 64 整除的数")
# v31：北侧新增“峰顶外围环线 + 第二峰顶中继站”，地图向北扩一块，
# 由 3×1536 扩到 4×1536（4608 -> 6144）；南侧出生区与五段盘山道坐标不变。
NP = int(os.environ.get("MAZE_ASCENT_NP", "4"))
W = PATCH * NP
PEAK = float(os.environ.get("MAZE_ASCENT_PEAK", "1500"))
# 位移面的基准平面故意压到 -128：Source 的位移只能从基准面“向上”抬，
# 如果基准面就在 z=0，盘山道下方就切不出 -64 的岩床，出生点会和地形顶面共面，
# nav_generate 会因此找不到 walkable seed。基准面下沉后，地形可以真正低于路面。
DISP_BASE = -128.0

# 材质：全部使用本机已验证存在的 L4D2 材质，避免紫黑格子
SKY = "Tools/toolsskybox"
FLOOR = "nature/dirtfloor009c"          # 盘山道地面：泥土/碎石
ROCK = "nature/blendrockcavewall"       # 山体侧壁：岩壁（保留 v21 的暖色岩层）
CRAG_ROCK = "nature/ascent_cliff22"       # turn1 主峰：灰色裂隙岩，比 blend 的横向层理更像真岩壁
CRAG_SIDE = "nature/ascent_cliff22_side" # 同一张岩壁但无法线图，专给侧壁，避免西壁被法线洗成蓝紫
ASCENT_ROCK = "nature/ascent_cliff22_bg" # 北半图位移面的竖直侧壁：同一张灰岩压暗，作为背景层后退
ROAD = "maze_ascent/ascent_trail"       # v32 自定义压实砾石土路，整张图统一路面材质
# 512px 贴图按 1 texel/世界单位铺，300 宽路肩约显示 300px 细节；
# 原版 dirtfloor 128px 贴图用 0.25 时 512 单位才重复一次，长坡上会糊成一条色带。
ROAD_UV_SCALE = 1.0
ROAD_LIGHTMAP = 8                       # 路面阴影比岩壁更细，转弯处的接缝不会糊成硬块
ROAD_BOTTOM = -128.0                    # 所有实体路板都落到位移基准面，平台不再像悬空薄板
# 山体顶面用“草 + 碎石”双图层：平缓处是草，陡坡自动混成碎石，
# 这比整块 dirtfloor 更像真实山地，也不会让整座山看起来像一个大土堆。
TERRAIN = "nature/blend_grass_gravel_01"
CONCRETE = "concrete/concrete_floor_04" # 山顶安全屋地面
WALL = "concrete/cinderwall02"          # 中继站外墙：空心砌块墙，有砖缝尺度
METAL = "metal/prodventa"               # 发电机外壳
METAL_STAIR = "metal/metalstair002a"     # v30 钢梯踏面：真实金属楼梯花纹，不再是锈蚀大块
METAL_GRATE = "metal/metalgrate004a"     # v30 栈桥桥面：格栅钢板，读成检修通道
METAL_BEAM = "metal/bridge_beam01a"      # v30 桥下钢梁/细扶手/灯杆：桥梁型钢
METAL_PLATE = "metal/metal_plate01"      # v30 标识牌背板/灯具罩：平整钢板
DOOR = "metal/metaldoor028a"            # 安全屋门板：深色带门框的金属门，夜间不会被天空染成紫色
SIGN = "maze_ascent/relay_sign"          # v30 自定义中继站标识牌：UnlitGeneric，夜里自发光
HAZARD = "maze_ascent/hazard_stripe"     # v30 自定义黄黑斜纹：桥边/梯脚/门槛的警示条
TRIGGER_MAT = "TOOLS/TOOLSTRIGGER"
NODRAW = "TOOLS/TOOLSNODRAW"

vmf = VMF()
vmf.spawn["classname"] = "worldspawn"
vmf.spawn["skyname"] = "maze_ascent_night"
vmf.spawn["message"] = "Mountain Ascent"
vmf.spawn["maxdistance"] = "12000"


# -----------------------------------------------------------------───────────
# 通用几何工具
# -----------------------------------------------------------------───────────
def box(lo, hi, mat, smooth=None, lightmap=None, side_mat=None, bottom_mat=None,
        uv_swap=False, vscale=None, uscale=None):
    """轴对齐实心方块。所有参数都是世界坐标，lo/hi 的每个轴都必须不同。

    smooth/lightmap 只给需要跨 brush 平滑的岩体用：
      · 几个贴合岩块如果各自用 0 号平滑组，会在共面处留下 lightmap 硬缝；
      · 统一 smoothing group + 更细的 lightmap 能让层叠岩体看成一整块岩壁。
    side_mat 用来把四个竖面换成另一种材质：盘山道就是“顶面土路、侧面岩壁”。
    bottom_mat 单独换底面：上层路板从下往上看时，底面不能还是亮土色，
    否则 turn1 头顶会出现一块悬空棕色大平板。
    """
    prism = vmf.make_prism(Vec(*lo), Vec(*hi), mat)
    # v32 修正：srctools 的 make_prism 面序是 0=底(-Z)、1=顶(+Z)、2..5=四个竖面。
    # 旧代码按 0=顶写，把 bottom_mat 错误地刷到了平台顶面，结果整条盘山道的平路
    # 一直显示岩壁材质，土路贴图反而贴在看不见的底面。这里按真实面序改正。
    if mat == ROAD:
        _top = prism.solid.sides[1]
        _top.uaxis.scale = ROAD_UV_SCALE
        _top.vaxis.scale = ROAD_UV_SCALE
        _top.lightmap = ROAD_LIGHTMAP
    if (smooth is not None or lightmap is not None
            or side_mat is not None or bottom_mat is not None or uv_swap
            or vscale is not None or uscale is not None):
        for _i, side in enumerate(prism.solid.sides):
            if smooth is not None:
                side.smooth = smooth
            if lightmap is not None:
                side.lightmap = lightmap
            # make_prism 的面序：0=底(-Z)、1=顶(+Z)、2..5=四个竖面。
            # 只换 2..5 的侧壁；顶面必须保留土路，底面单独换成岩壁。
            if side_mat is not None and _i >= 2:
                side.mat = side_mat
            if bottom_mat is not None and _i == 0:
                side.mat = bottom_mat
            # 岩壁的层理默认沿世界 V 方向排，正面看是一道道横向条带，
            # 像一摞石板。对主岩峰把 U/V 对调，让层理转 90°，读成竖向节理。
            if uv_swap and _i >= 2:
                _u, _v = side.uaxis, side.vaxis
                side.uaxis, side.vaxis = _v, _u
            # 只把竖面 V 方向拉长：岩壁纹理的横向重复会变成竖向节理，
            # 620 高的面只铺 1～2 次，避免每 120 单位出现一条水平接缝。
            if vscale is not None and _i >= 2:
                side.vaxis.scale = vscale
            if uscale is not None and _i >= 2:
                side.uaxis.scale = uscale
    vmf.add_brush(prism)


def face(position, normal, mat):
    """用“平面上一点 + 朝外法线”生成一个面，给斜坡笔刷用。"""
    return Side.from_plane(vmf, Vec(*position), Vec(*normal), mat)


def wedge_x(x0, x1, y0, y1, z0, z1, mat, thickness=180,
            smooth=None, lightmap=None, side_mat=None, uv_swap=False,
            uscale=None, vscale=None, top_scale=None):
    """沿 X 方向上升的斜坡笔刷（凸六面体，顶面是斜面）。

    Source 的 brush 必须是凸的；这里照 make_prism() 的六面绕序手写：
      · 底面水平、顶面沿 +X 上升；
      · 南北/东西四侧都是竖直四边形；
      · 每个面直接用“三个真实顶点”构造，不用 from_plane，
        否则六个平面虽然数学上存在，VBSP 仍可能判成 no visible sides（实测踩过）。
    """
    if x1 <= x0 or y1 <= y0:
        raise ValueError("wedge_x 的平面范围必须为正")
    zb = min(z0, z1) - thickness
    if zb >= min(z0, z1):
        raise ValueError("斜坡厚度不足")

    # 8 个真实顶点：底面 b0..b3，顶面 t0..t3
    b0 = Vec(x0, y0, zb)
    b1 = Vec(x1, y0, zb)
    b2 = Vec(x1, y1, zb)
    b3 = Vec(x0, y1, zb)
    t0 = Vec(x0, y0, z0)
    t1 = Vec(x1, y0, z1)
    t2 = Vec(x1, y1, z1)
    t3 = Vec(x0, y1, z0)

    # 绕序完全照 make_prism：bottom/top/north/south/east/west
    uv_top = (UVAxis(1, 0, 0), UVAxis(0, -1, 0))
    uv_side = (UVAxis(1, 0, 0), UVAxis(0, 0, -1))
    sides = [
        Side(vmf, [b0, b1, b2], mat=mat, uaxis=uv_side[0], vaxis=uv_side[1]),  # -z 底面
        Side(vmf, [t3, t2, t1], mat=mat, uaxis=uv_top[0], vaxis=uv_top[1]),    # +z 斜面
        Side(vmf, [b3, b2, t2], mat=mat, uaxis=uv_side[0], vaxis=uv_side[1]),  # +y 北侧
        Side(vmf, [b1, b0, t0], mat=mat, uaxis=uv_side[0], vaxis=uv_side[1]),  # -y 南侧
        Side(vmf, [b2, b1, t1], mat=mat, uaxis=uv_side[0], vaxis=uv_side[1]),  # +x 东侧
        Side(vmf, [t3, t0, b0], mat=mat, uaxis=uv_side[0], vaxis=uv_side[1]),  # -x 西侧
    ]
    solid = Solid(vmf)
    solid.sides = sides
    # 斜路顶面同样使用自定义砾石路的 1:1 UV；wedge_x 的面序是 0=底、1=顶，这里取 1。
    if mat == ROAD:
        _top = solid.sides[1]
        _top.uaxis.scale = ROAD_UV_SCALE
        _top.vaxis.scale = ROAD_UV_SCALE
        _top.lightmap = ROAD_LIGHTMAP
    elif top_scale is not None:
        _top = solid.sides[1]
        _top.uaxis.scale = top_scale
        _top.vaxis.scale = top_scale
    if (smooth is not None or lightmap is not None or side_mat is not None
            or uv_swap or uscale is not None or vscale is not None):
        for _i, side in enumerate(solid.sides):
            if smooth is not None:
                side.smooth = smooth
            if lightmap is not None:
                side.lightmap = lightmap
            # 0=底面、1=顶面斜坡；其余四面是路板侧壁，换成岩壁材质。
            if side_mat is not None and _i != 1:
                side.mat = side_mat
            # 竖面纹理转 90°，让岩壁层理竖向排列。
            if uv_swap and _i >= 2:
                _u, _v = side.uaxis, side.vaxis
                side.uaxis, side.vaxis = _v, _u
            if uscale is not None and _i >= 2:
                side.uaxis.scale = uscale
            if vscale is not None and _i >= 2:
                side.vaxis.scale = vscale
    vmf.add_brush(solid)


def edge_apron_x(edge_x, y0, y1, z, direction, width=384, drop=384, bottom=-128):
    """在平台外侧接三段折线岩肩，把直角竖墙变成有坡脚的岩坡。

    direction=-1 表示岩肩在平台西侧（往 -X 伸），+1 表示东侧。
    岩肩不是一整块 45° 大斜板，而是拆成上陡下缓的三段折线：
    远看有岩层折点，近看不会像一面被磨平的混凝土滑梯。
    三段共享折点高度，不会在段与段之间漏出空隙。
    """
    # 从平台边缘往外的三段宽度/落差占比；总和为 1.0。
    tiers = ((0.34, 0.30), (0.33, 0.33), (0.33, 0.37))
    x_cur, z_cur = float(edge_x), float(z)
    for w_frac, d_frac in tiers:
        if direction < 0:
            x_next = x_cur - width * w_frac
            z_next = z_cur - drop * d_frac
            x0, x1 = x_next, x_cur
            z0, z1 = z_next, z_cur
        else:
            x_next = x_cur + width * w_frac
            z_next = z_cur - drop * d_frac
            x0, x1 = x_cur, x_next
            z0, z1 = z_cur, z_next
        thickness = min(z0, z1) - bottom + 32
        wedge_x(x0, x1, y0, y1, z0, z1, ROCK,
                thickness=thickness, smooth=0, lightmap=16,
                uscale=0.5, vscale=0.5, top_scale=0.5)
        x_cur, z_cur = x_next, z_next


def pyramid(x0, x1, y0, y1, zb, ax, ay, az, mat,
            smooth=None, lightmap=None, uv_swap=False):
    """底面矩形 + 单个顶点组成的五面岩峰（凸笔刷）。

    和 wedge_x 的区别：wedge 只沿一个轴倾斜，侧看仍是一条直线；
    pyramid 的四个坡面都向顶点收，正面轮廓是三角形，能从“方盒墙”
    变成有尖顶的岩峰。底面必须埋在下面的岩体里，不能悬空。
    """
    if x1 <= x0 or y1 <= y0 or az <= zb:
        raise ValueError("pyramid 的底面/顶点高度不合法")
    b0 = Vec(x0, y0, zb)
    b1 = Vec(x1, y0, zb)
    b2 = Vec(x1, y1, zb)
    b3 = Vec(x0, y1, zb)
    ap = Vec(ax, ay, az)
    uv_x = (UVAxis(1, 0, 0), UVAxis(0, 0, -1))
    uv_y = (UVAxis(0, 1, 0), UVAxis(0, 0, -1))
    sides = [
        Side(vmf, [b0, b1, b2], mat=mat, uaxis=uv_x[0], vaxis=uv_x[1]),      # 底
        Side(vmf, [b1, b0, ap], mat=mat, uaxis=uv_x[0], vaxis=uv_x[1]),      # 南坡
        Side(vmf, [b2, b1, ap], mat=mat, uaxis=uv_y[0], vaxis=uv_y[1]),      # 东坡
        Side(vmf, [b3, b2, ap], mat=mat, uaxis=uv_x[0], vaxis=uv_x[1]),      # 北坡
        Side(vmf, [b0, b3, ap], mat=mat, uaxis=uv_y[0], vaxis=uv_y[1]),      # 西坡
    ]
    solid = Solid(vmf)
    solid.sides = sides
    if smooth is not None or lightmap is not None or uv_swap:
        for side in solid.sides:
            if smooth is not None:
                side.smooth = smooth
            if lightmap is not None:
                side.lightmap = lightmap
            if uv_swap:
                _u, _v = side.uaxis, side.vaxis
                side.uaxis, side.vaxis = _v, _u
    vmf.add_brush(solid)


def terrain_sample(x, y):
    """采样地形高度，并给出世界坐标下的坡度（dz/dx, dz/dy）。

    位移顶点的 normal / alpha 都直接从这个函数算：
      · normal 让 vrad 按真实坡面打光，而不是把整座山当平地；
      · alpha 让 blend_grass_gravel 在陡坡处更多显示碎石。
    采样步长 32 单位，小于一个 64 单位的位移网格，避免把相邻块的接缝
    误判成陡崖。
    """
    eps = 32.0
    dzdx = (terrain_height(x + eps, y) - terrain_height(x - eps, y)) / (2.0 * eps)
    dzdy = (terrain_height(x, y + eps) - terrain_height(x, y - eps)) / (2.0 * eps)
    return terrain_height(x, y), dzdx, dzdy


def disp_patch(x0, y0, x1, y1, heights, mat_top=TERRAIN, mat_side=ROCK, base_z=DISP_BASE):
    """一块 power=3 的位移面（9×9 控制点），底面向下 256 单位。

    重要：heights 的行列按 **世界网格** 填：第 0 行在 y0，最后一行在 y1。
    Source 的 dispinfo startposition 取顶面“左下角”（min x / min y），
    行优先沿 +Y、列优先沿 +X；不要拿 vaxis=-Y 去反转行，否则整块位移
    会被翻到相邻块上面，拼成一层层错开的瓦片/尖刺（本次实机踩过）。
    """
    if len(heights) != 9 or any(len(row) != 9 for row in heights):
        raise ValueError("位移面必须是 9×9 高度数组")
    prism = vmf.make_prism(Vec(x0, y0, base_z - 256), Vec(x1, y1, base_z), mat_side)
    old_top = prism.top
    top = Side(
        vmf,
        old_top.planes,
        mat=mat_top,
        uaxis=old_top.uaxis,
        vaxis=old_top.vaxis,
        disp_power=3,   # power 3 -> 9×9 控制点
    )
    # startposition 取世界坐标左下角 (x0,y0)，与 heights 的第 0 行对齐。
    disp_origin = Vec(x0, y0, base_z)
    top.disp_pos = disp_origin
    top.disp_flags = DispFlag.COLL_ALL   # 玩家/NPC/子弹/物理都参与碰撞
    top.disp_elevation = 0.0
    step = PATCH / 8.0
    for r in range(9):
        for c in range(9):
            x = x0 + c * step
            y = y0 + r * step
            z, dzdx, dzdy = terrain_sample(x, y)
            vtx = top._disp_verts[r * 9 + c]
            # 注意：Source 的 dispinfo normal 不只是“光照法线”，它同时是
            # 顶点位移方向。若写真实坡面法线、distance 仍按垂直高度填，
            # 顶点会沿斜法线横向跑，山体直接炸成尖刺（已实机踩过两次）。
            # 这里统一垂直法线，保证 distance 就是纯 Z 高度；山体的明暗
            # 交给 vrad 的光照 + 草/碎石 alpha，而不是拿几何去换法线。
            vtx.normal = Vec(0, 0, 1)
            vtx.distance = max(0.0, float(heights[r][c]))
            vtx.offset = Vec()
            vtx.offset_norm = Vec(0, 0, 1)
            # alpha 0=草，255=碎石。坡度越大越偏碎石；不再加正弦带，
            # 否则陡壁上会出现一条像画出来的纵向草色/碎石色带。
            slope = math.hypot(dzdx, dzdy)
            a = smoothstep(0.30, 0.95, slope)
            vtx.alpha = clamp(a, 0.0, 1.0) * 255.0
    # 把普通顶面换成位移面；其余 5 个面保持原样
    prism.solid.sides = [top if s is old_top else s for s in prism.solid.sides]
    vmf.add_brush(prism)
    return top


def disp_cliff_box(x0, y0, z0, x1, y1, z1, amp=52.0,
                   mat=ROCK, smooth=0, lightmap=16):
    """把一块实心 box 的西侧竖面换成 power=3 位移面，做出粗糙岩壁。

    只位移 -X 方向：距离保持 0 在面的四条边上，避免位移面边缘脱离
    box 边界造成漏光/漏风；中间控制点向内鼓 0..amp，轮廓不再是一块
    平直的大石板。顶面/底面/其余侧面仍保留普通 brush 面，岩体依旧实心，
    不影响走图 capsule。
    """
    prism = vmf.make_prism(Vec(x0, y0, z0), Vec(x1, y1, z1), mat)
    for side in prism.solid.sides:
        side.smooth = smooth
        side.lightmap = lightmap
    west = next(s for s in prism.solid.sides if tuple(s.normal()) == (-1, 0, 0))
    face = Side(
        vmf,
        west.planes,
        mat=mat,
        lightmap=lightmap,
        smoothing=smooth,
        uaxis=west.uaxis,
        vaxis=west.vaxis,
        disp_power=3,
    )
    face.disp_pos = Vec(x0, y0, z0)
    face.disp_flags = DispFlag.COLL_ALL
    face.disp_elevation = 0.0
    span_y = max(1.0, y1 - y0)
    span_z = max(1.0, z1 - z0)
    for r in range(9):      # 行沿 +Z
        for c in range(9):  # 列沿 +Y
            vtx = face._disp_verts[r * 9 + c]
            u = c / 8.0
            v = r / 8.0
            # 边缘强制 0；中间用低频起伏，避免细碎尖刺
            env = math.sin(math.pi * u) * math.sin(math.pi * v)
            noise = (
                0.62
                + 0.24 * math.sin(2.2 * math.pi * u + 1.7)
                * math.sin(3.1 * math.pi * v + 0.6)
                + 0.14 * math.sin(5.0 * math.pi * u + 2.1)
                * math.cos(4.4 * math.pi * v)
            )
            d = clamp(noise, 0.05, 1.0) * amp * env
            vtx.normal = Vec(-1, 0, 0)
            vtx.distance = d
            vtx.offset = Vec()
            vtx.offset_norm = Vec(-1, 0, 0)
            # 鼓包处更偏裸岩，凹处保留一点苔色
            vtx.alpha = clamp(0.45 + 0.35 * (d / max(amp, 1.0)), 0.0, 1.0) * 255.0
    prism.solid.sides = [face if s is west else s for s in prism.solid.sides]
    vmf.add_brush(prism)
    return face


# -----------------------------------------------------------------───────────
# 盘山道布局
# -----------------------------------------------------------------───────────
# 五个“之”字：南→北总爬升 1500；每段坡度 5~10°。
# 每个区域用 axis 描述高度沿哪个轴变化：x=沿 X 坡，y=沿 Y 坡，flat=平台。
PATHS = [
    # 出生小屋脚下也切一块平地：否则山体位移在 y≈300 处会鼓起来，
    # 把 info_player_start 埋进岩石里，nav_generate 会报 No valid walkable seed positions。
    {"name": "spawnpad", "x0": 2180, "x1": 2940, "y0": 0, "y1": 600,
     "z0": -16, "z1": -16, "axis": "flat"},
    # 山脚出生区到第一段爬坡的平地。这里必须做宽：
    # 原来的 entry 只有 x2260..2560、y600..700，和 leg1 只在 (2560,700)
    # 一个角点相接，nav 认为两块地没有共享边，路径直接断掉。
    # 现在扩到 x2260..2940、y600..1000，和 leg1 在 x2560..2940、
    # y700..1000 形成 380×300 的重叠区，nav 才能在门口接上第一段坡。
    {"name": "entry", "x0": 2260, "x1": 2940, "y0": 600, "y1": 1000,
     "z0": 0, "z1": 0, "axis": "flat"},
    # 第一段：向东爬升 0 -> 300
    {"name": "leg1", "x0": 2560, "x1": 4300, "y0": 700, "y1": 1000,
     "z0": 0, "z1": 300, "axis": "x"},
    # 东侧转角平台：从 leg1 的终点 x=4300 开始，避免平台比坡顶高一截形成台阶
    {"name": "turn1", "x0": 4260, "x1": 4560, "y0": 700, "y1": 1600,
     "z0": 300, "z1": 300, "axis": "flat"},
    # 第二段：从东侧 turn1(x4300,z300) 向西爬升到 turn2(x900,z600)。
    # 注意 z0/z1 必须按 x0/x1 的实际位置填：x0=900 是高的一端 600，
    # x1=4300 是低的一端 300。若照“从低到高”写成 z0=300/z1=600，
    # 坡顶会顶在 turn1 旁边形成 300 高台阶，nav 直接断掉。
    {"name": "leg2", "x0": 900, "x1": 4300, "y0": 1500, "y1": 1800,
     "z0": 600, "z1": 300, "axis": "x"},
    # 西侧转角平台
    {"name": "turn2", "x0": 700, "x1": 1000, "y0": 1500, "y1": 2400,
     "z0": 600, "z1": 600, "axis": "flat"},
    # 第三段：向东 600 -> 900
    {"name": "leg3", "x0": 900, "x1": 4300, "y0": 2300, "y1": 2600,
     "z0": 600, "z1": 900, "axis": "x"},
    # 东侧转角平台：同样从 leg3 终点 x=4300 开始，避免台阶
    {"name": "turn3", "x0": 4260, "x1": 4560, "y0": 2300, "y1": 3200,
     "z0": 900, "z1": 900, "axis": "flat"},
    # 第四段：从东侧 turn3(x4300,z900) 向西爬升到 turn4(x700,z1200)。
    # 与 leg2 同理：x0=900 是高的一端 1200，x1=4300 是低的一端 900。
    {"name": "leg4", "x0": 900, "x1": 4300, "y0": 3100, "y1": 3400,
     "z0": 1200, "z1": 900, "axis": "x"},
    # 西侧转角平台
    {"name": "turn4", "x0": 700, "x1": 1040, "y0": 3100, "y1": 4000,
     "z0": 1200, "z1": 1200, "axis": "flat"},
    # 第五段：向东冲顶 1200 -> 1500；山顶平台向西压 50，重叠出 11.5 的台阶，
    # 避免在 x=2200 直接形成 19 高差、把玩家挤出路肩掉下世界
    {"name": "leg5", "x0": 900, "x1": 2200, "y0": 3900, "y1": 4200,
     "z0": 1200, "z1": 1500, "axis": "x"},
    # 山顶平台（旧峰顶：发电机 + 安全屋前场）
    # v31 只把南沿从 y4000 扩到 y3900，让 leg5 的坡顶和平台重叠更宽；
    # 安全屋、三台发电机、出口 trigger 的位置都不动。
    {"name": "summit", "x0": 2150, "x1": 2920, "y0": 3900, "y1": 4560,
     "z0": PEAK, "z1": PEAK, "axis": "flat"},
    # ------------------------------------------------------------------
    # v31 峰顶外围环线：旧峰顶 -> 东侧 turn5 -> 北侧 leg7 -> 西侧 turn6
    # -> 第二峰顶 ridge（中继站/防守点） -> 东侧 leg9 -> turn9 回旧峰顶。
    # 这一段全部是 1500 高的平台，只绕路、不抬海拔，避免 NAV 因坡度重算失败。
    # ------------------------------------------------------------------
    # 旧峰顶向东伸出的横向平台；和 summit 在 x2200..2920 有 720×300 重叠。
    {"name": "leg6", "x0": 2200, "x1": 4300, "y0": 3900, "y1": 4260,
     "z0": PEAK, "z1": PEAK, "axis": "flat"},
    # 东侧大转弯平台；从 leg6 终点 x4300 起 40 宽重叠，再向北铺到 y4880。
    {"name": "turn5", "x0": 4260, "x1": 4560, "y0": 3900, "y1": 4880,
     "z0": PEAK, "z1": PEAK, "axis": "flat"},
    # 北向长平台：从 turn5 向西到 turn6。
    {"name": "leg7", "x0": 900, "x1": 4300, "y0": 4580, "y1": 4880,
     "z0": PEAK, "z1": PEAK, "axis": "flat"},
    # 西侧转弯平台；与 leg7 在 x900..1000 重叠 100。
    {"name": "turn6", "x0": 700, "x1": 1000, "y0": 4580, "y1": 5400,
     "z0": PEAK, "z1": PEAK, "axis": "flat"},
    # 第二峰顶的南向入口平台；与 turn6 在 x900..1000 重叠 100。
    {"name": "leg8", "x0": 900, "x1": 2400, "y0": 5100, "y1": 5400,
     "z0": PEAK, "z1": PEAK, "axis": "flat"},
    # 第二峰顶东侧平台；与 leg8 在 x2200..2400 重叠 200。
    {"name": "turn8", "x0": 2200, "x1": 3220, "y0": 5100, "y1": 5400,
     "z0": PEAK, "z1": PEAK, "axis": "flat"},
    # 第二峰顶：中继站 + 防守场地。y 从 5300 起，和 turn8 重叠 100；
    # 北端 5960，仍在地图 y=6144 边界内。
    {"name": "ridge", "x0": 2150, "x1": 2920, "y0": 5300, "y1": 5960,
     "z0": PEAK, "z1": PEAK, "axis": "flat"},
    # 第二峰顶回旧峰顶的东侧纵向通道；与 turn8 在 y5100..5400 重叠。
    {"name": "leg9", "x0": 2920, "x1": 3220, "y0": 4200, "y1": 5400,
     "z0": PEAK, "z1": PEAK, "axis": "flat"},
    # 旧峰顶东侧的回收平台；与 leg9 在 y4200..4260 重叠 60，
    # 与 summit 在 y3900..4260 整块重叠，保证回程 NAV 不断。
    {"name": "turn9", "x0": 2150, "x1": 3220, "y0": 3900, "y1": 4260,
     "z0": PEAK, "z1": PEAK, "axis": "flat"},
]


def clamp(v, lo, hi):
    return max(lo, min(hi, v))


def smoothstep(a, b, x):
    if a == b:
        return 0.0 if x < a else 1.0
    t = clamp((x - a) / (b - a), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def region_z_at(p, x, y):
    """取某个盘山道区域的表面高度；在区域外会夹到边界。"""
    if p["axis"] == "flat":
        return p["z0"]
    if p["axis"] == "x":
        t = clamp((x - p["x0"]) / float(p["x1"] - p["x0"]), 0.0, 1.0)
        return p["z0"] + (p["z1"] - p["z0"]) * t
    t = clamp((y - p["y0"]) / float(p["y1"] - p["y0"]), 0.0, 1.0)
    return p["z0"] + (p["z1"] - p["z0"]) * t


def rect_distance(p, x, y):
    """点到矩形区域的距离；在矩形内部返回 0。"""
    dx = max(p["x0"] - x, 0.0, x - p["x1"])
    dy = max(p["y0"] - y, 0.0, y - p["y1"])
    return math.hypot(dx, dy)


def path_info(x, y, margin=220.0):
    """返回 (到盘山道边缘的距离, 该点盘山道高度)；离所有区域都超过 margin 时返回 None。

    多个区域重叠时优先取“距离最小”的；距离相同就取较高高度，
    避免地形从盘山道下面冒出来顶穿路面。
    """
    best = None
    for p in PATHS:
        d = rect_distance(p, x, y)
        if d > margin:
            continue
        z = region_z_at(p, x, y)
        if best is None or d < best[0] - 1e-9:
            best = (d, z)
        elif abs(d - best[0]) <= 1e-9:
            best = (d, max(best[1], z))
    return best


def terrain_height(x, y):
    """山体高程函数（单位：世界 z）。

    设计成“南低北高 + 主峰鼓包 + 两侧次脊 + 低频噪声”，
    再在盘山道走廊里向下切 64 单位，形成一条被岩壁夹住的 shelf。
    所有位移块都调用这个函数，因此边界高度天然一致。
    """
    # 南 → 北的整体爬升
    south = smoothstep(500, 4300, y)
    base = (PEAK + 40.0) * south
    # 主峰：山顶附近再鼓 520，让山顶平台像被岩壁围住的凹地
    base += 520.0 * math.exp(-(((x - 2560.0) / 1250.0) ** 2 + ((y - 4400.0) / 1200.0) ** 2))
    # 东、西两条次脊，让山体不是光滑圆锥
    base += 190.0 * math.exp(-((x - 850.0) / 460.0) ** 2) * smoothstep(1300, 4200, y)
    base += 190.0 * math.exp(-((x - 4270.0) / 460.0) ** 2) * smoothstep(1300, 4200, y)
    # 低频起伏：位移面采样间隔 64，噪声频率不能太高，否则会变尖刺
    base += 58.0 * math.sin(x / 175.0 + SEED % 17) * math.cos(y / 195.0)
    base += 26.0 * math.sin(x / 86.0 + 1.7) * math.sin(y / 107.0 + 0.4)
    # 地图边缘归零，避免山体在边界处留下半截高墙
    edge = smoothstep(0, 700, min(x, y, W - x, W - y))
    base *= edge
    # 高台外缘开口：山顶/山脊西侧、turn5 东侧原来被山体顶到 2000+，
    # 平台实际是嵌在一条竖井里，外面加的岩肩全被山体埋住。
    # 在这三处高台外侧做局部下凹，让台缘真正落成能望出去的岩崖；
    # 下凹只作用于平台外，路面走廊后面仍会被 path_info 压回 pz-64。
    _OPENINGS = (
        (2000.0, 4375.0, 1000.0, 1100.0, 1100.0),  # 山顶西缘
        (2000.0, 5650.0, 1000.0, 1100.0, 1100.0),  # 山脊西缘
        (4750.0, 4400.0, 1000.0, 1100.0, 1100.0),  # turn5 东缘
    )
    for _cx, _cy, _amp, _sx, _sy in _OPENINGS:
        base -= _amp * math.exp(-(((x - _cx) / _sx) ** 2 + ((y - _cy) / _sy) ** 2))
    base = max(0.0, base)

    info = path_info(x, y, margin=320.0)
    if info is not None:
        d, pz = info
        target = pz - 64.0  # 盘山道下方切出的岩床，低于路面 64
        if base > target:
            # 路面外 96 内全部压到岩床，避免 192 网格的三角面在直角转弯处
            # 插值出尖角、穿进路面；96..320 再平滑回山体。
            if d <= 96.0:
                base = target
            else:
                base = target + (base - target) * smoothstep(0.0, 224.0, d - 96.0)
    return base


# -----------------------------------------------------------------───────────
# 1) 山体：NP×NP 位移块（默认 3×3 = 9 块）
# -----------------------------------------------------------------───────────
for pj in range(NP):
    for pi in range(NP):
        x0 = pi * PATCH
        y0 = pj * PATCH
        heights = []
        for r in range(9):
            row = []
            for c in range(9):
                # 世界网格顺序：列 +X，行 +Y；与 disp_patch 的 startposition 对齐。
                x = x0 + c * PATCH / 8.0
                y = y0 + r * PATCH / 8.0
                row.append(terrain_height(x, y) - DISP_BASE)
            heights.append(row)
        # 北半图（pj>=1）的位移面顶面统一改用岩壁材质：
        # 原来草/碎石混合在夜空里是一块块亮棕色平板，和岩峰完全脱节。
        _top_mat = ROCK if pj >= 1 else TERRAIN
        disp_patch(x0, y0, x0 + PATCH, y0 + PATCH, heights, _top_mat, ASCENT_ROCK)

# 地图外壳：四面 skybox 墙 + 顶 + 底。山体最高约 2020，顶放到 2440。
# 外壳只留 192 单位余量：L4D2 对世界坐标范围有上限，留太大反而会
# 触发 "Map coordinate extents are too large"，这一点是实机进图验出来的。
EDGE = 64
box((-EDGE, -EDGE, -384), (-EDGE + 64, W + EDGE, 2440), SKY)       # 西墙
box((W + EDGE - 64, -EDGE, -384), (W + EDGE, W + EDGE, 2440), SKY)  # 东墙
box((-EDGE, -EDGE, -384), (W + EDGE, -EDGE + 64, 2440), SKY)        # 南墙
box((-EDGE, W + EDGE - 64, -384), (W + EDGE, W + EDGE, 2440), SKY)   # 北墙
box((-EDGE, -EDGE, 2440), (W + EDGE, W + EDGE, 2480), SKY)          # 顶
box((-EDGE, -EDGE, -400), (W + EDGE, W + EDGE, -368), SKY)          # 底（兜底，防漏）

# 东侧边界岩壁试验已撤：红色三角面来自 turn1 平台自身的北/西边缘背面。

# turn1 北缘外的大岩体：红条是平台北侧接缝透出的天空/空洞。
# 薄墙只会在自己边缘再生红缝，这次用 190 深、顶面高于视线的整块岩体封死，
# 范围全在 y>=1600 的平台外，不压任何走图 capsule。
# 红缝只集中在 x≈4300..4336 这段转角，用岩体封即可，别挡掉整个北缘。
# 做成层叠收分的岩峰：底宽 60、中段 46、顶 36，逐层后退降高，
# 核心遮挡面始终覆盖 x4300..4336，确保红缝不会重新露出来。
# 这几块岩体共用 23 号平滑组、lightmap 8：否则每块 brush 各算一套
# lightmap，共面处会出现横向硬缝，远看就像一摞方盒。
RSM = 23
RLM = 8
# v23：主峰向东加宽到 x4520，620 高仍能挡住后方 turn3 平台侧面的矩形板；
# 右侧只留 45 宽的小缝，不再让整块平台悬在天空里。岩壁站在 turn1 北缘，
# 不压 y<=1600 的走图胶囊，沙袋/机枪/营火都落在它前方。
box((4300, 1600, 0), (4520, 1800, 620), CRAG_ROCK, RSM, RLM,
    uv_swap=True, uscale=0.62, vscale=0.62)
# 右侧再补一块斜顶岩鼻，顶 620→500，打破主峰右边那条垂直切边；
# 仍在 y>=1600 的平台外，沙袋和机枪都在它前方。
wedge_x(4520, 4565, 1600, 1800, 620, 500, CRAG_ROCK, thickness=620,
        smooth=RSM, lightmap=RLM, uv_swap=True, uscale=0.62, vscale=0.62)
wedge_x(4350, 4560, 1600, 1700, 320, 140, ROCK, thickness=180,
        smooth=RSM, lightmap=RLM)                            # 东侧低岩坡
box((4300, 1780, 0), (4400, 1840, 420), ROCK, RSM, RLM)     # 后侧矮岩肩

# turn1 近景层次：全部用非空心、已知尺寸的小道具，solid=0，不改 NAV。
# v21 踩坑记录：swamp_cypress_knee01/02/03 与 swamp_cluster01 名字像根瘤/草丛，
# 实际都是整棵巨型沼泽树，任何 scale 都会把岩壁挡死，已全部撤掉。
# 现在改用混凝土碎块做“落石”，再用木板/铁桶/易拉罐把营火周边做生活化。

# 岩壁脚下原本想用 concrete_chunk 做落石，实拍是一地白色三角纸片，已撤；
# 近景不再放碎块，避免破坏岩壁的整体感。

# 营火边的生活杂物：一只倒扣的塑料托盘、两块散木板、铁桶、两只罐子。
# 体量都很小，只丰富近景，不挡机枪射界，也不参与碰撞。
_TURN1_CAMP_CLUTTER = [
    ("models/props_junk/wood_pallet001a.mdl", 4436, 1358, 300.0, 0.72, 18),
    ("models/props_debris/wood_board04a.mdl", 4462, 1338, 300.0, 0.90, 112),
    ("models/props_debris/wood_board05a.mdl", 4484, 1352, 300.0, 0.85, 197),
    ("models/props_junk/metalbucket02a.mdl", 4502, 1336, 300.0, 0.95, 42),
    ("models/props_junk/garbage_beancan01a.mdl", 4454, 1318, 300.0, 0.95, 260),
    ("models/props_junk/garbage_sodacan01a.mdl", 4472, 1326, 300.0, 0.95, 88),
    ("models/props_junk/garbage_glassbottle001a.mdl", 4496, 1308, 300.0, 0.90, 305),
]
for _m, _x, _y, _z, _s, _a in _TURN1_CAMP_CLUTTER:
    vmf.create_ent(
        "prop_dynamic", model=_m, origin=f"{_x} {_y} {_z}",
        angles=f"0 {_a} 0", modelscale=f"{_s:.2f}", solid="0",
    )

# 火光反弹：暖橙色低强度点光，只舔亮营火北侧的沙袋和岩壁脚，制造冷暖对比。
vmf.create_ent("light", origin="4472 1360 372",
               _light="255 185 120 160", _distance="380")

# 冷色月光补光：从 turn1 东南上方轻扫岩壁东/南侧，
# 让岩壁立面读得出来，不再只靠环境光糊成一片。
vmf.create_ent("light", origin="4510 1430 560",
               _light="170 195 245 180", _distance="320")

# v25：只在右缘擦一道很短的冷月光，距离 170，够不到左侧西壁，
# 不会重演“整面岩壁被洗成蓝紫”的翻车；它负责把右侧岩鼻从夜空里切出来。
vmf.create_ent("light", origin="4564 1505 560",
               _light="115 150 220 150", _distance="170")

# 岩壁右上缘的冷色轮廓光：贴住岩壁东侧，只擦亮右缘和岩鼻，
# 不要放到西侧，否则会把整面西壁洗成蓝紫色。

# v25：主峰顶缘的高位冷光。放在岩顶前上方 700 高度、距离 240，
# 只擦亮 620 顶边和上半段立面，让灰岩出现“上冷下暖”的竖向渐变；
# 够不到 1100 外的左侧背景，不会把远景洗蓝。
vmf.create_ent("light", origin="4440 1480 700",
               _light="170 195 245 210", _distance="240")

# 营火余烬：只加稀疏的 embers，不加烟柱，免得挡住月亮和岩壁细节。
vmf.create_ent("info_particle_system", origin="4510 1432 350",
               effect_name="embers_medium_01", start_active="1")

# 岩峰脚下再散几块低矮碎石，压住“岩体直接切在平台上”的硬边；
# 全在平台 y<1600 一侧，离 24 段实走中线至少 40，solid=0 不挡人。
_TURN1_DEBRIS = []
for _bx, _by, _bz, _bs, _ba, _bm in _TURN1_DEBRIS:
    vmf.create_ent(
        "prop_dynamic",
        model=_bm,
        origin=f"{_bx} {_by} {_bz}",
        angles=f"0 {_ba} 0",
        modelscale=f"{_bs:.2f}",
        solid="0",
    )


# -----------------------------------------------------------------───────────
# 2) 盘山道：实体斜坡 + 转角平台
# -----------------------------------------------------------------───────────
for p in PATHS:
    # v32：所有实体路板都从位移基准面 -128 起砌，而不是只做 180 厚。
    # 这样 turn5/leg7 这类高台的外缘不会只剩一块悬在夜空里的薄板；
    # 低处的 spawnpad/entry 仍保留至少 180 厚，避免薄片穿出世界底。
    if p["axis"] == "flat":
        # 平台：顶面就是 p["z0"]，厚度延伸到山体基面；四个竖面用岩壁。
        _side_mat = (CRAG_ROCK if p["name"] == "turn3" else
                     ASCENT_ROCK if p["name"] == "leg3" else ROCK)
        _zb = min(ROAD_BOTTOM, p["z0"] - 180.0)
        box((p["x0"], p["y0"], _zb),
            (p["x1"], p["y1"], p["z0"]), ROAD,
            lightmap=ROAD_LIGHTMAP, side_mat=_side_mat, bottom_mat=ROCK)
    else:
        # v32 撤掉 leg2 的岩石顶面：整条盘山道统一用同一张砾石土路，
        # 不再有一节灰色石板路夹在土路中间，转弯和坡道的接缝也更连续。
        _zb = min(ROAD_BOTTOM, min(p["z0"], p["z1"]) - 180.0)
        _thick = min(p["z0"], p["z1"]) - _zb
        wedge_x(p["x0"], p["x1"], p["y0"], p["y1"],
                p["z0"], p["z1"], ROAD, thickness=_thick,
                lightmap=ROAD_LIGHTMAP, side_mat=ROCK)

# v21 把 leg2 路面改暗岩后，turn1 头顶仍能看到 turn3 平台的矩形底边，
# 像一块悬空棕色大板。这里在 turn3 南缘下方补一道岩壁檐，把平台底托住；
# 只做到 719 高，避免和平台底面 720 共面 z-fighting。
# v23：岩檐保留全宽封住 turn3 平台底边，但换成主峰同款暗灰岩，
# 并把纹理尺度放大到 0.5；远看是一道阴影里的岩壁，而不是米色大板。
box((4250, 2268, 300), (4565, 2318, 719), CRAG_ROCK, RSM, RLM,
    uv_swap=True, uscale=0.5, vscale=0.5)

# turn4 -> leg5 的接缝有约 11.5 高差：leg5 从 y=3900 开始向东抬，
# 24 段直走在 x≈950 处会顶到 leg5 南侧的竖直台阶面（实测卡在 y≈3884）。
# 这里补一块 16 深、只抬 20 的过渡小坡，让玩家从 turn4 平层平滑踏上 leg5，
# 位置压在原平台北缘内，不碰 24 段中线以外的任何工事。
wedge_x(900, 1040, 3884, 3900, 1200, 1220, ROAD, thickness=180,
        lightmap=ROAD_LIGHTMAP)

# 四个转弯外角试过加岩石基座，实拍是一块方盒子感很强的硬补丁，
# 比原来的灰边更假，已回退；转弯几何保持当前实走 PASS 的版本。

# -----------------------------------------------------------------───────────
# 3) 出生点小屋（放在地图南缘内侧，避免出生点伸出世界边界）
# -----------------------------------------------------------------───────────
SPAWN_X, SPAWN_Y = 2410, 300
box((2180, 0, -16), (2940, 600, 0), CONCRETE)                    # 出生平台
box((2180, 0, 0), (2204, 600, 400), ROCK)                        # 西墙
box((2916, 0, 0), (2940, 600, 400), ROCK)                        # 东墙
box((2180, 0, 0), (2940, 24, 400), ROCK)                         # 南墙
box((2180, 576, 0), (2300, 600, 400), ROCK)                      # 北墙左段
box((2520, 576, 0), (2940, 600, 400), ROCK)                      # 北墙右段
box((2300, 576, 320), (2520, 600, 400), ROCK)                    # 门洞过梁
box((2180, 0, 400), (2940, 600, 424), ROCK)                      # 天花板
# 出生平台到 entry 的过渡地面已经并入 entry 的大平台，不再单独叠一块，
# 否则两块同高路面重叠会 z-fighting，nav 也会在接缝处出现双重地面。
vmf.create_ent("info_player_start", origin=f"{SPAWN_X} {SPAWN_Y} 32", angles="0 90 0")
vmf.create_ent("light", origin=f"{SPAWN_X} {SPAWN_Y} 260",
               _light="255 238 210 420", _distance="900")
vmf.create_ent("weapon_pistol_spawn", origin=f"{SPAWN_X - 90} {SPAWN_Y + 40} 8", angles="0 0 0")
vmf.create_ent("weapon_smg_spawn", origin=f"{SPAWN_X + 90} {SPAWN_Y + 40} 8", angles="0 0 0")
vmf.create_ent("weapon_first_aid_kit_spawn", origin=f"{SPAWN_X} {SPAWN_Y - 80} 8", angles="0 0 0")

# -----------------------------------------------------------------───────────
# 4) 山顶安全屋 + 发电机 + 出口
# -----------------------------------------------------------------───────────
SUMMIT_Z = PEAK
# 安全屋地面/四壁；门洞 140 宽，放在南墙中央（北墙收到 y=4560，留出地图边界余量）
box((2300, 4280, SUMMIT_Z - 16), (2820, 4560, SUMMIT_Z), CONCRETE)
box((2280, 4260, SUMMIT_Z), (2304, 4580, SUMMIT_Z + 400), ROCK)   # 西墙
box((2796, 4260, SUMMIT_Z), (2820, 4580, SUMMIT_Z + 400), ROCK)   # 东墙
box((2280, 4540, SUMMIT_Z), (2820, 4580, SUMMIT_Z + 400), ROCK)   # 北墙
box((2280, 4260, SUMMIT_Z), (2490, 4284, SUMMIT_Z + 400), ROCK)   # 南墙左
box((2630, 4260, SUMMIT_Z), (2820, 4284, SUMMIT_Z + 400), ROCK)   # 南墙右
box((2490, 4260, SUMMIT_Z + 300), (2630, 4284, SUMMIT_Z + 400), ROCK)  # 门楣
box((2280, 4260, SUMMIT_Z + 400), (2820, 4580, SUMMIT_Z + 424), ROCK)  # 屋顶

# v6 安全屋门套：只包门洞外侧，不缩 140 宽门洞；门楣在 z1800 以上。
# 这一版复用 v5 的 NAV，不再游戏内 nav_generate，所以门套按实体 brush 做，
# 门口中心的 140 宽通道保持净空。
box((2450, 4252, SUMMIT_Z), (2490, 4260, SUMMIT_Z + 380), CONCRETE)       # 左门套
box((2630, 4252, SUMMIT_Z), (2670, 4260, SUMMIT_Z + 380), CONCRETE)       # 右门套
box((2450, 4252, SUMMIT_Z + 300), (2670, 4260, SUMMIT_Z + 380), CONCRETE) # 门楣
# v7 门廊：从墙面向南挑出 60 单位的雨檐，底面 z1880，玩家 72 高可从下面通过。
box((2420, 4200, SUMMIT_Z + 380), (2700, 4260, SUMMIT_Z + 400), CONCRETE) # 雨檐
box((2420, 4200, SUMMIT_Z + 376), (2700, 4206, SUMMIT_Z + 380), METAL)    # 檐口金属压条
box((2440, 4230, SUMMIT_Z + 300), (2460, 4260, SUMMIT_Z + 380), METAL)    # 左牛腿
box((2660, 4230, SUMMIT_Z + 300), (2680, 4260, SUMMIT_Z + 380), METAL)    # 右牛腿
vmf.create_ent("light", origin="2560 4230 1830",
               _light="255 214 150 300", _distance="520")                 # 暖色门灯

# 安全屋门：向上升起的 func_door；开图锁上，三台发电机满电后解锁
_door_solid = vmf.make_prism(Vec(2490, 4280, SUMMIT_Z),
                             Vec(2630, 4304, SUMMIT_Z + 300), DOOR).solid
# v7 门板 UV 修正：metaldoor028a 是 256×512 的单门贴图，默认 0.25 会让
# 140×300 的门面横向铺 2.2 次、纵向铺 2.3 次，看起来像四扇小门。
# 南/北两个可见面把 U/V 分别改成 140/256、300/512，正好一张门铺满。
# v9 把东/西侧脸（24×300）和顶/底面（140×24）也按真实尺寸重算，
# 避免偏角看门边时出现一条重复的窄门板纹理。
for _side in _door_solid.sides:
    if _side.mat != DOOR:
        continue
    _n = _side.normal()
    if abs(_n.y) > 0.9:
        # 南/北可见面：140×300
        _side.uaxis.scale = 140.0 / 256.0
        _side.vaxis.scale = 300.0 / 512.0
    elif abs(_n.x) > 0.9:
        # 东/西侧脸：24×300，横向只铺 24/256 个门宽，不再重复 4 次
        _side.uaxis.scale = 24.0 / 256.0
        _side.vaxis.scale = 300.0 / 512.0
    else:
        # 顶/底面：140×24
        _side.uaxis.scale = 140.0 / 256.0
        _side.vaxis.scale = 24.0 / 256.0
_exit_door = Entity(vmf, {
    "classname": "func_door",
    "targetname": "maze_exit_door",
    # v12：门速从 100 提到 160，减少 bot 在门口等门的时间；movedir/门洞不变。
    "speed": "160", "wait": "-1", "lip": "0",
    "movedir": "0 0 1", "spawnflags": "0",
}, solids=[_door_solid])
vmf.add_ent(_exit_door)
if GATE_LOCKED:
    _door_auto = vmf.create_ent("logic_auto", targetname="maze_door_auto")
    _door_auto.add_out(Output("OnMapSpawn", _exit_door, "Lock", "", 0.1))

# 三台发电机：放在安全屋前面的山顶平台，面朝南，玩家沿盘山道上来就能看到
_GEN_X = [2380, 2560, 2740]
_GEN_Y = 4100
# v8 状态灯：三台发电机各一盏红/绿小灯，全部启动后门口信标也转绿。
# env_sprite 只做发光点，不参与碰撞，也不进 NAV。
_gate_relay = vmf.create_ent("logic_relay", targetname="maze_gate_unlock")
_status_sprites = []
for i, gx in enumerate(_GEN_X):
    _status_sprites.append(vmf.create_ent(
        "env_sprite", targetname=f"maze_status_{i}",
        origin=f"{gx} {_GEN_Y + 50} {SUMMIT_Z + 128}",
        model="sprites/glow01.vmt", scale="0.55",
        rendermode="9", rendercolor="255 56 48", renderamt="200", framerate="0",
    ))
_door_beacon = vmf.create_ent(
    "env_sprite", targetname="maze_door_beacon",
    origin=f"2560 4210 {SUMMIT_Z + 360}",
    model="sprites/glow01.vmt", scale="0.65",
    rendermode="9", rendercolor="255 56 48", renderamt="210", framerate="0",
)
_gas_counter = vmf.create_ent("math_counter", targetname="maze_gas_counter",
                              startvalue="0", min="0", max="4")
_gas_counter.add_out(Output("OnHitMax", _gate_relay, "Trigger", "", 0))
_probe = vmf.create_ent("point_servercommand", targetname="maze_spawn_probe")
_hint_cmd = vmf.create_ent("point_servercommand", targetname="maze_hint_cmd")
_gate_relay.add_out(Output("OnTrigger", _probe, "Command", "echo MAZE_GATE_OPEN", 0))
_gate_relay.add_out(Output("OnTrigger", _hint_cmd, "Command",
                          "say [ASCENT] ALL 3 GENERATORS + SUMMIT RELAY ONLINE - SAFE ROOM IS OPEN", 0))
_gate_relay.add_out(Output("OnTrigger", _door_beacon, "Color", "0 255 0", 0))
if GATE_LOCKED:
    _gate_relay.add_out(Output("OnTrigger", _exit_door, "Unlock", "", 0))
    # v12：先解锁，隔 0.1 秒再开；同帧 Open 可能在 Lock 尚未解除时被忽略。
    _gate_relay.add_out(Output("OnTrigger", _exit_door, "Open", "", 0.1))
for i, gx in enumerate(_GEN_X):
    gen = Entity(vmf, {
        "classname": "func_button",
        "targetname": f"maze_generator_{i}",
        "speed": "5", "lip": "0", "wait": "-1", "spawnflags": "1024",
    }, solids=[vmf.make_prism(Vec(gx - 48, _GEN_Y - 42, SUMMIT_Z),
                              Vec(gx + 48, _GEN_Y + 42, SUMMIT_Z + 96), METAL).solid])
    vmf.add_ent(gen)
    gen.add_out(Output("OnPressed", _gas_counter, "Add", "1", 0))
    gen.add_out(Output("OnPressed", _probe, "Command", "echo MAZE_GAS_ADDED", 0))
    gen.add_out(Output("OnPressed", gen, "Disable", "", 0))
    gen.add_out(Output("OnPressed", _status_sprites[i], "Color", "0 255 0", 0))
    gen.add_out(Output("OnPressed", _hint_cmd, "Command",
                       f"say [ASCENT] GENERATOR {i + 1}/3 ONLINE", 0))
    vmf.create_ent("prop_dynamic", model="models/props_unique/generator_switch_01.mdl",
                   origin=f"{gx} {_GEN_Y + 50} {SUMMIT_Z + 54}",
                   angles="0 180 0", solid="0")
    vmf.create_ent("light", origin=f"{gx} {_GEN_Y + 55} {SUMMIT_Z + 150}",
                   _light="205 225 255 240", _distance="380")

# 出口触发：安全屋最里侧；门开之前 Disable，防止没加油就通关
_exit_cmd = vmf.create_ent("point_servercommand", targetname="maze_exit_cmd")
_trig_solid = vmf.make_prism(Vec(2320, 4480, SUMMIT_Z),
                             Vec(2800, 4530, SUMMIT_Z + 220), TRIGGER_MAT).solid
_exit_trig = Entity(vmf, {"classname": "trigger_multiple", "targetname": "maze_exit_trigger",
                          "wait": "0", "spawnflags": "1"}, solids=[_trig_solid])
vmf.add_ent(_exit_trig)
_trig_auto = vmf.create_ent("logic_auto", targetname="maze_exit_auto")
_trig_auto.add_out(Output("OnMapSpawn", _exit_trig, "Disable", "", 0.1))
_exit_trig.add_out(Output("OnStartTouch", _exit_cmd, "Command", "echo MAZE_EXIT_TOUCH", 0))
_exit_trig.add_out(Output("OnStartTouch", _exit_cmd, "Command", "changelevel credits", 0))
_gate_relay.add_out(Output("OnTrigger", _exit_trig, "Enable", "", 0))

# ----------------------------------------------------------------------------
# v31 两处强制/半强制防守
#   ① 第五段爬坡入口（y3820..3920）：第一次踩到 checkpoint trigger 就放尸潮，
#      玩家必须在坡口把追兵清掉；这里不建硬门，避免把 1300 宽的 leg5 入口
#      做成一面假墙，只靠尸潮拖时间。
#   ② 第二峰顶 ridge（y5200..5480）：自动触发 45 秒中继站防守。45 秒后
#      math_counter 才会 +1；三台发电机 + 这次中继 = 4/4，安全屋门才开。
#      这样第二峰顶是“必须来、必须守”的，而不是可选观景台。
# ----------------------------------------------------------------------------
_director = vmf.create_ent("info_director", targetname="maze_director",
                           origin="2560 5200 1600")


def _make_holdout(tag, bb, delay_add=None, wave_delay=18.0):
    """建一个 trigger_once + 尸潮 relay；delay_add 表示防守完成后给 counter 加分。"""
    trig = Entity(vmf, {
        "classname": "trigger_once",
        "targetname": f"maze_holdout_{tag}_trig",
        "spawnflags": "1",
    }, solids=[vmf.make_prism(Vec(bb[0], bb[1], bb[2]),
                              Vec(bb[3], bb[4], bb[5]), TRIGGER_MAT).solid])
    vmf.add_ent(trig)
    relay = vmf.create_ent("logic_relay", targetname=f"maze_holdout_{tag}")
    trig.add_out(Output("OnStartTouch", relay, "Trigger", "", 0))
    relay.add_out(Output("OnTrigger", _director, "PanicEvent", "", 0))
    relay.add_out(Output("OnTrigger", _probe, "Command",
                         f"echo MAZE_HOLDOUT_{tag.upper()}_START", 0))
    # 第二波：第一波打了一会儿再来一浪，避免“刚听到声音就结束”。
    wave2 = vmf.create_ent("logic_relay", targetname=f"maze_holdout_{tag}_wave2")
    relay.add_out(Output("OnTrigger", wave2, "Trigger", "", wave_delay))
    wave2.add_out(Output("OnTrigger", _director, "PanicEvent", "", 0))

    if delay_add is not None:
        after = vmf.create_ent("logic_relay", targetname=f"maze_holdout_{tag}_after")
        relay.add_out(Output("OnTrigger", after, "Trigger", "", delay_add))
        after.add_out(Output("OnTrigger", _gas_counter, "Add", "1", 0))
        after.add_out(Output("OnTrigger", _probe, "Command",
                             "echo MAZE_RELAY_ONLINE", 0))
        after.add_out(Output("OnTrigger", _hint_cmd, "Command",
                             "say [ASCENT] SUMMIT RELAY ONLINE - RETURN TO THE SAFE ROOM", 0))
        relay.add_out(Output("OnTrigger", _hint_cmd, "Command",
                             f"say [ASCENT] SUMMIT RELAY UNDER ATTACK - HOLD FOR {int(delay_add)} SECONDS", 0))
    else:
        relay.add_out(Output("OnTrigger", _hint_cmd, "Command",
                             "say [ASCENT] TRAIL CHECKPOINT OVERRUN - CLEAR THE SWITCHBACK", 0))
    return relay


# ① 第五段坡口 checkpoint：放在 turn4 到 leg5 的窄接缝前，玩家一踏入就触发。
_make_holdout("trail", (900, 3820, 1200, 1040, 3920, 1500))
# ② 第二峰顶中继站：45 秒防守，完成后 counter +1。
_make_holdout("relay", (2200, 5200, 1500, 2920, 5480, 1800), delay_add=45.0)

# 第二峰顶中继站视觉：一个带警示条的机柜 + 细天线 + 红色状态灯。
box((2520, 5520, SUMMIT_Z), (2600, 5580, SUMMIT_Z + 88), METAL)
box((2520, 5518, SUMMIT_Z + 88), (2600, 5580, SUMMIT_Z + 92), METAL_PLATE)
box((2526, 5516, SUMMIT_Z + 48), (2594, 5518, SUMMIT_Z + 80),
    HAZARD, uscale=68.0 / 256.0, vscale=32.0 / 64.0)
box((2556, 5550, SUMMIT_Z + 92), (2560, 5554, SUMMIT_Z + 268), METAL)
vmf.create_ent("env_sprite", targetname="maze_relay_beacon",
               origin=f"2560 5552 {SUMMIT_Z + 272}",
               model="sprites/glow01.vmt", scale="0.55",
               rendermode="9", rendercolor="255 48 40", renderamt="210", framerate="0")
vmf.create_ent("light", origin=f"2560 5520 {SUMMIT_Z + 150}",
               _light="255 72 56 180", _distance="360")
# 新环线的路灯：v30 的灯全在原峰顶，北侧环线如果沿用旧灯会有一段全黑。
for _lx, _ly in ((4400, 4300), (3000, 4700), (850, 5000), (2560, 5350), (3070, 5000)):
    vmf.create_ent("light", origin=f"{_lx} {_ly} {SUMMIT_Z + 190}",
                   _light="255 221 176 300", _distance="720")
# 中继站补给：守 45 秒要有子弹和医疗，放在机柜南侧，不挡 leg8/turn8 路线。
vmf.create_ent("weapon_item_spawn", origin=f"2420 5480 {SUMMIT_Z + 4}",
               item1="1", item2="1", item3="1", item4="0", item5="0", item6="1",
               item7="1", item8="1", item9="1", item10="1", item11="1", item12="1",
               item13="1", item14="1", item15="1")
vmf.create_ent("weapon_first_aid_kit_spawn", origin=f"2500 5480 {SUMMIT_Z + 8}", angles="0 0 0")
vmf.create_ent("weapon_first_aid_kit_spawn", origin=f"2620 5480 {SUMMIT_Z + 8}", angles="0 0 0")
# 坡口 checkpoint 补给：尸潮前给一次弹匣/药，不走回头路。
vmf.create_ent("weapon_item_spawn", origin=f"950 3780 {1208}",
               item1="1", item2="1", item3="1", item4="0", item5="0", item6="1",
               item7="0", item8="0", item9="1", item10="1", item11="1", item12="0",
               item13="1", item14="1", item15="1")
vmf.create_ent("weapon_first_aid_kit_spawn", origin=f"1010 3780 1208", angles="0 0 0")


# 山顶补给与灯
vmf.create_ent("weapon_item_spawn", origin=f"2560 4140 {SUMMIT_Z + 4}",
               item1="1", item2="1", item3="1", item4="1", item5="1", item6="1",
               item7="0", item8="1", item9="1", item10="1", item11="1", item12="0",
               item13="1", item14="1", item15="1")
vmf.create_ent("weapon_first_aid_kit_spawn", origin=f"2360 4200 {SUMMIT_Z + 8}", angles="0 0 0")
vmf.create_ent("weapon_rifle_desert_spawn", origin=f"2760 4200 {SUMMIT_Z + 8}", angles="0 0 0")
vmf.create_ent("light", origin=f"2560 4400 {SUMMIT_Z + 180}",
               _light="255 220 120 420", _distance="900")

# -----------------------------------------------------------------───────────
# v8/v9 安全屋内部：两排长凳/储物柜、室内补光、最后一排武器和医疗。
# v9 把 v8 的整块方砖拆成“座面 + 靠背 + 四条腿”，储物柜加三条柜门缝和把手；
# 碰撞 footprint 仍靠墙，不挡门到出口的中心通道。
# -----------------------------------------------------------------───────────
# 西墙长凳：座面距地 8，四条腿露在下面，靠背贴墙
vmf.add_brush(vmf.make_prism(Vec(2304, 4330, SUMMIT_Z + 8),
                             Vec(2340, 4440, SUMMIT_Z + 24), CONCRETE))   # 座面
vmf.add_brush(vmf.make_prism(Vec(2304, 4330, SUMMIT_Z + 24),
                             Vec(2314, 4440, SUMMIT_Z + 60), CONCRETE))   # 靠背
for _ly in (4338, 4428):
    vmf.add_brush(vmf.make_prism(Vec(2304, _ly, SUMMIT_Z),
                                 Vec(2312, _ly + 8, SUMMIT_Z + 8), METAL))  # 腿
# 东墙储物柜：柜体 + 三块柜门 + 三个把手
vmf.add_brush(vmf.make_prism(Vec(2760, 4330, SUMMIT_Z),
                             Vec(2796, 4440, SUMMIT_Z + 60), METAL))      # 柜体
for _dy in (4332, 4368, 4404):
    vmf.add_brush(vmf.make_prism(Vec(2752, _dy, SUMMIT_Z + 6),
                                 Vec(2760, _dy + 34, SUMMIT_Z + 56), METAL))  # 柜门
for _hy in (4358, 4394, 4430):
    vmf.add_brush(vmf.make_prism(Vec(2748, _hy, SUMMIT_Z + 36),
                                 Vec(2752, _hy + 4, SUMMIT_Z + 42), METAL))   # 把手
vmf.create_ent("light", origin=f"2560 4420 {SUMMIT_Z + 360}",
               _light="235 226 205 300", _distance="560")
vmf.create_ent("env_sprite", targetname="maze_exit_beacon",
               origin=f"2560 4400 {SUMMIT_Z + 380}",
               model="sprites/glow01.vmt", scale="0.34",
               rendermode="9", rendercolor="120 255 120", renderamt="170", framerate="0")
vmf.create_ent("weapon_first_aid_kit_spawn", origin=f"2350 4360 {SUMMIT_Z + 8}", angles="0 0 0")
vmf.create_ent("weapon_first_aid_kit_spawn", origin=f"2750 4360 {SUMMIT_Z + 8}", angles="0 0 0")
vmf.create_ent("weapon_shotgun_spawn", origin=f"2350 4430 {SUMMIT_Z + 8}", angles="0 0 0")
vmf.create_ent("weapon_rifle_spawn", origin=f"2750 4430 {SUMMIT_Z + 8}", angles="0 0 0")
vmf.create_ent("weapon_pain_pills_spawn", origin=f"2560 4440 {SUMMIT_Z + 8}", angles="0 0 0")

# ----------------------------------------------------------------------------
# v10 细节道具：只加真实游戏模型，全部 solid=0，不参与碰撞/NAV。
# 安全屋做成值班维修间；发电机区补燃料桶和线轴；转角石堆旁补煤渣砖。
# ----------------------------------------------------------------------------
# 安全屋：紧急出口牌、医疗柜、行军床、金属桌、两只木箱、角落水桶
vmf.create_ent("prop_dynamic", model="models/props_doors/emergency_exit_sign.mdl",
               origin="2534 4534 1810", angles="0 270 0", solid="0")
vmf.create_ent("prop_dynamic", model="models/props_interiors/medicalcabinet02.mdl",
               origin="2306 4470 1500", angles="0 0 0", solid="0")
vmf.create_ent("prop_dynamic", model="models/props_equipment/sleeping_bag1.mdl",
               origin="2400 4360 1500", angles="0 90 0", solid="0")
vmf.create_ent("prop_dynamic", model="models/props_interiors/desk_metal.mdl",
               origin="2400 4430 1500", angles="0 0 0", solid="0")
vmf.create_ent("prop_dynamic", model="models/props_junk/wood_crate002a.mdl",
               origin="2280 4160 1521", angles="0 12 0", solid="0")
vmf.create_ent("prop_dynamic", model="models/props_crates/static_crate_40.mdl",
               origin="2750 4460 1501", angles="0 -12 0", solid="0")
vmf.create_ent("prop_dynamic", model="models/props_junk/metalbucket01a.mdl",
               origin="2320 4510 1509", angles="0 0 0", solid="0")

# 发电机区：柴油桶、丙烷罐、线轴、煤渣砖、金属桶
vmf.create_ent("prop_dynamic", model="models/props_junk/dieselcan.mdl",
               origin="2480 4160 1508", angles="0 20 0", solid="0")
vmf.create_ent("prop_dynamic", model="models/props_junk/dieselcan.mdl",
               origin="2520 4175 1508", angles="0 -15 0", solid="0")
vmf.create_ent("prop_dynamic", model="models/props_junk/propanecanister001a.mdl",
               origin="2640 4160 1512", angles="0 40 0", solid="0")
vmf.create_ent("prop_dynamic", model="models/props_industrial/wire_spool_01.mdl",
               origin="2810 4150 1500", angles="0 0 0", solid="0")
for _bx, _by in ((2338, 4182), (2352, 4182), (2338, 4198)):
    vmf.create_ent("prop_dynamic", model="models/props_junk/cinderblock01a.mdl",
                   origin=f"{_bx} {_by} 1512", angles="0 0 0", solid="0")
vmf.create_ent("prop_dynamic", model="models/props_junk/metalbucket01a.mdl",
               origin="2720 4160 1509", angles="0 0 0", solid="0")

# 四个转角石堆旁各补一块煤渣砖，增加“有人修过路”的痕迹
for _cx, _cy, _cz in ((4540, 1360, 300), (780, 2160, 600),
                      (4540, 3060, 900), (780, 3760, 1200)):
    vmf.create_ent("prop_dynamic", model="models/props_junk/cinderblock01a.mdl",
                   origin=f"{_cx} {_cy} {_cz + 12}", angles="0 0 0", solid="0")

# ----------------------------------------------------------------------------
# v11 细节收口：不再堆大件，只给 v10 的站点补“固定件、维护工具、工作灯”。
# 所有新增 prop 仍 solid=0；支架/固定片都是高于玩家头顶的小 brush，不改 NAV。
# ----------------------------------------------------------------------------
# 三台发电机的状态灯加金属灯座，灯座从发电机顶面伸到 sprite 高度
for _gx in _GEN_X:
    vmf.add_brush(vmf.make_prism(Vec(_gx - 3, _GEN_Y + 47, SUMMIT_Z + 96),
                                 Vec(_gx + 3, _GEN_Y + 53, SUMMIT_Z + 128), METAL))

# 门锁信标加一根横向金属吊杆，从雨檐下伸到信标位置
vmf.add_brush(vmf.make_prism(Vec(2558, 4212, SUMMIT_Z + 360),
                             Vec(2562, 4252, SUMMIT_Z + 364), METAL))
# 出口信标加一块小背板和一根短吊杆，贴到屋顶
vmf.add_brush(vmf.make_prism(Vec(2548, 4388, SUMMIT_Z + 378),
                             Vec(2572, 4412, SUMMIT_Z + 382), METAL))
vmf.add_brush(vmf.make_prism(Vec(2558, 4398, SUMMIT_Z + 382),
                             Vec(2562, 4402, SUMMIT_Z + 400), METAL))

# 紧急出口牌左右各加一块小固定片，不再像“贴纸浮在墙上”
for _sx in (2544, 2572):
    vmf.add_brush(vmf.make_prism(Vec(_sx, 4530, SUMMIT_Z + 310),
                                 Vec(_sx + 4, 4540, SUMMIT_Z + 318), METAL))

# 发电机区：便携工作灯 + 工具桶 + 塑料储物箱
vmf.create_ent("prop_dynamic", model="models/props_lighting/light_construction.mdl",
               origin="2460 4160 1520", angles="0 15 0",
               modelscale="1.8", solid="0")
vmf.create_ent("light", origin="2460 4160 1540",
               _light="255 196 120 160", _distance="320")
vmf.create_ent("prop_dynamic", model="models/props_interiors/bucket_tools02.mdl",
               origin="2425 4190 1502", angles="0 20 0", solid="0")
vmf.create_ent("prop_dynamic", model="models/props_junk/plasticcrate01a.mdl",
               origin="2670 4185 1512", angles="0 -7 0", solid="0")

# 安全屋：桌面电台 + 吊灯罩 + 桌面上方的小暖光
vmf.create_ent("prop_dynamic", model="models/props/cs_office/radio.mdl",
               origin="2400 4420 1535", angles="0 25 0", solid="0")
vmf.create_ent("prop_dynamic", model="models/props_mall/cage_light_fixture.mdl",
               origin="2560 4416 1884", angles="0 0 0",
               modelscale="1.8", solid="0")
vmf.create_ent("light", origin="2400 4420 1620",
               _light="255 214 150 110", _distance="240")

# ----------------------------------------------------------------------------
# v12 门区电气细节：安全屋外墙右侧电气箱、左侧燃油表、门口地面电源线。
# 三个都是原版真实模型 + solid=0；电气箱/燃油表贴在南墙外皮，不挡门洞。
# ----------------------------------------------------------------------------
vmf.create_ent("prop_dynamic", model="models/props/de_nuke/electricalbox01.mdl",
               origin="2680 4258 1580", angles="0 90 0",
               modelscale="0.4", solid="0")
vmf.create_ent("prop_dynamic", model="models/props_buildables/fuel_gauge.mdl",
               origin="2380 4258 1500", angles="0 90 0",
               modelscale="0.7", solid="0")
vmf.create_ent("prop_dynamic", model="models/props_fairgrounds/stage_cable1.mdl",
               origin="2600 4210 1502", angles="0 270 0",
               modelscale="0.8", solid="0")

# ----------------------------------------------------------------------------
# v13 山道工事：沙袋关卡、重机枪阵地、铁丝网。
# 设计目标：把每条盘山道收成一个窄缺口，玩家必须从机枪火线前通过；
# 缺口正对 24 段实走的中线，沙袋有实体碰撞，但不会堵死回归路径。
# 沙袋用 de_prodigy 的成堆沙袋模型（原版游戏自带），重机枪用 50cal，
# 铁丝网用 concertinawire，全部是原版模型，不额外打包素材。
# ----------------------------------------------------------------------------
# v32 只保留一种沙袋模型，所有墙段都用同一张原版米黄贴图。
# 旧的“棕色底层 + 黄色上层”会让墙身出现一条条花带；自定义黄色 VMT 又偏荧光，
# 这轮把材质覆盖撤掉，回到原版沙袋的中性米黄色。
_SANDBAG = "models/props_exteriors/sandbags_straight_nobump.mdl"


def _bag(x, y, z, yaw, model=_SANDBAG, scale=1.0):
    """放一段沙袋；z 是模型底座的世界高度，不是模型中心。

    v32 起所有调用点都通过 _path_z 逐段取脚下路面高度；上层再按模型实际
    堆叠高度往上叠，避免整排沙袋用一个中点高度、在坡道两端一端悬空一端埋土。
    """
    vmf.create_ent("prop_dynamic", model=model,
                   origin=f"{x} {y} {z}", angles=f"0 {yaw} 0",
                   modelscale=f"{scale:g}", solid="6")


def _path_z(x, y):
    """取盘山道路面高度（不是玩家 getpos，后者带 +62 身高偏移）。

    v13 初版部分工事直接写了旧坡高：第二道墙低 44，铁丝网整条用同一个 z。
    这里统一走 PATHS 的 path_info，墙/机枪/栅栏都落在各自脚下的路面。
    """
    info = path_info(x, y, margin=0.0)
    if info is None:
        return terrain_height(x, y)
    return info[1]


def _stair_y(x0, x1, y0, y1, z0, z1, steps, mat, side_mat=None, tread_mat=None,
             open_frame=False):
    """生成一段沿 y0→y1 方向的实心楼梯，并可选在 +X 侧加一道随步升高的梯墙。

    · 每级踏步从最低落脚面直接砌到该级顶面，整体是实心混凝土楼梯，不是悬空薄板；
    · 支持正反两个方向：v29 的屋顶外环是从屋顶往南下到平台，y0/y1 与 z0/z1 都可以反向；
    · side_mat 给楼梯外侧加 8 厚、高出踏步 36 的矮墙，既是扶手也是结构梁；
    · tread_mat 给每级顶面铺 2 厚金属踏板，让踢面保持混凝土、踏面是钢板，读起来更像真正的楼梯；
    · 台阶数、踏面/踢面全部由 y0..y1、z0..z1 和 steps 算，不手写每级坐标。
    · open_frame=True 时只做薄踏板 + 两侧短牛腿，不做从地面砌到顶的实心梯体；
      从侧面看是露空的钢梯，不再是一整面钢板墙。
    """
    run = (y1 - y0) / steps
    rise = (z1 - z0) / steps
    # 下行楼梯的 z0 在屋顶、z1 在平台；每级仍要从最低平台高度砌实，
    # 否则会变成一串悬在空中的薄板。最后一级落到平台时厚度为零，直接跳过。
    base_z = min(z0, z1)
    for i in range(steps):
        ya = y0 + i * run
        yb = y0 + (i + 1) * run
        y_lo, y_hi = min(ya, yb), max(ya, yb)
        zt = z0 + (i + 1) * rise
        if zt <= base_z + 0.01 and not open_frame:
            continue
        if open_frame:
            # 露空钢梯：3 厚踏板 + 左/中/右三条 8 宽、20 高纵向钢梁。
            # 三条梁在相邻踏级之间各重叠 8，侧面看是一道连续斜梁，
            # 俯看/仰看也不会只剩一排悬空踏板。
            box((x0, y_lo, zt - 2), (x1, y_hi, zt + 1), mat, RSM, RLM)
            for _sx in (x0, x0 + 16, x1 - 8):
                box((_sx, y_lo, zt - 20), (_sx + 8, y_hi, zt + 1),
                    side_mat or METAL_BEAM, RSM, RLM)
            continue
        box((x0, y_lo, base_z), (x1, y_hi, zt), mat, RSM, RLM)
        if tread_mat is not None:
            # 踏板只比结构面高 1，既避免共面闪烁，也不会让玩家觉得台阶“浮着”。
            box((x0, y_lo, zt - 1), (x1, y_hi, zt + 1), tread_mat, RSM, RLM)
        if side_mat is not None:
            box((x1, y_lo, base_z), (x1 + 8, y_hi, zt + 36), side_mat, RSM, RLM)


def _stair_x(x0, x1, y0, y1, z0, z1, steps, mat, tread_mat=None):
    """生成沿 x0→x1 方向的实心楼梯，每级从最低落脚面砌到该级顶面。

    v29 的屋顶外挂梯改为贴着平台东缘、从屋顶向东下到 turn3 平台：
    · 楼梯横向跨过 120，但整段仍落在 y3040..3088，不和 leg10/leg11 抢路；
    · 梯段从最低 z=900 砌实，避免从平台仰视时看到一串悬空薄板；
    · 只做踏面金属收边，不另加梯墙。
    """
    run = (x1 - x0) / steps
    rise = (z1 - z0) / steps
    base_z = min(z0, z1)
    for i in range(steps):
        xa = x0 + i * run
        xb = x0 + (i + 1) * run
        x_lo, x_hi = min(xa, xb), max(xa, xb)
        zt = z0 + (i + 1) * rise
        if zt <= base_z + 0.01:
            continue
        box((x_lo, y0, base_z), (x_hi, y1, zt), mat, RSM, RLM)
        if tread_mat is not None:
            box((x_lo, y0, zt - 1), (x_hi, y1, zt + 1), tread_mat, RSM, RLM)


# ----------------------------------------------------------------------------

# 改成在 turn3 平台西缘加一座真正的中继站小屋：它是爬升中段唯一的“室内”，
# 也是继 turn1 主峰之后的第二个可读路标。小屋不占中线，门口朝南。
# ----------------------------------------------------------------------------
_HUT_X0, _HUT_X1 = 4264, 4360
_HUT_Y0, _HUT_Y1 = 2820, 3080
_HUT_Z = _path_z(4320, 2980)
_HUT_H = 180
_HUT_T = 8

# 基础与地坪：先做一圈比墙宽 4 的混凝土基脚，再铺 8 高室内地坪。
box((_HUT_X0 - 4, _HUT_Y0 - 4, _HUT_Z - 16), (_HUT_X1 + 4, _HUT_Y1 + 4, _HUT_Z),
    CONCRETE, RSM, RLM)
box((_HUT_X0, _HUT_Y0, _HUT_Z), (_HUT_X1, _HUT_Y1, _HUT_Z + _HUT_T),
    CONCRETE, RSM, RLM)
# 室内楼梯：从南门进来 20 单位后起坡，沿西侧爬 15 级到屋顶；梯段净宽 64，够两人并行。
_stair_y(_HUT_X0 + 4, _HUT_X0 + 68, _HUT_Y0 + 20, _HUT_Y1 - 40,
         _HUT_Z + _HUT_T, _HUT_Z + _HUT_H, 15, CONCRETE, None, METAL)
# 楼梯扶手：贴着东侧梯边做 4 根立柱 + 3 段斜扶手，不占 64 宽梯段的通行净宽；从门口就能看见。
_RAIL_Y0 = _HUT_Y0 + 20
_RAIL_Y1 = _HUT_Y1 - 40
_RAIL_Z0 = _HUT_Z + _HUT_T
_RAIL_Z1 = _HUT_Z + _HUT_H
for i in range(4):
    _ry = _RAIL_Y0 + (_RAIL_Y1 - _RAIL_Y0) * i / 3
    _rz = _RAIL_Z0 + (_RAIL_Z1 - _RAIL_Z0) * i / 3
    box((_HUT_X0 + 64, _ry - 2, _rz + 20), (_HUT_X0 + 68, _ry + 2, _rz + 64),
        METAL, RSM, RLM)
for i in range(3):
    _ry1 = _RAIL_Y0 + (_RAIL_Y1 - _RAIL_Y0) * i / 3
    _ry2 = _RAIL_Y0 + (_RAIL_Y1 - _RAIL_Y0) * (i + 1) / 3
    _rz1 = _RAIL_Z0 + (_RAIL_Z1 - _RAIL_Z0) * i / 3
    _rz2 = _RAIL_Z0 + (_RAIL_Z1 - _RAIL_Z0) * (i + 1) / 3
    box((_HUT_X0 + 64, _ry1, _rz1 + 58), (_HUT_X0 + 68, _ry2, _rz2 + 64),
        METAL, RSM, RLM)
# 北墙、西墙、南墙（南墙留门洞）；门朝南，正对从 leg3 上来的玩家。
box((_HUT_X0, _HUT_Y1 - _HUT_T, _HUT_Z + _HUT_T), (_HUT_X1, _HUT_Y1, _HUT_Z + _HUT_H),
    WALL, RSM, RLM)
box((_HUT_X0, _HUT_Y0, _HUT_Z + _HUT_T), (_HUT_X0 + _HUT_T, _HUT_Y1, _HUT_Z + _HUT_H),
    WALL, RSM, RLM)
box((_HUT_X0, _HUT_Y0, _HUT_Z + _HUT_T), (4288, _HUT_Y0 + _HUT_T, _HUT_Z + _HUT_H),
    WALL, RSM, RLM)
box((4336, _HUT_Y0, _HUT_Z + _HUT_T), (_HUT_X1, _HUT_Y0 + _HUT_T, _HUT_Z + _HUT_H),
    WALL, RSM, RLM)
box((4288, _HUT_Y0, _HUT_Z + 140), (4336, _HUT_Y0 + _HUT_T, _HUT_Z + _HUT_H),
    WALL, RSM, RLM)
# 东墙留 80×40 的窗，窗后就是 turn3 机枪巢；从走道能看到窗口里的暖光。
box((_HUT_X1 - _HUT_T, _HUT_Y0, _HUT_Z + _HUT_T), (_HUT_X1, 2960, _HUT_Z + _HUT_H),
    WALL, RSM, RLM)
box((_HUT_X1 - _HUT_T, 3040, _HUT_Z + _HUT_T), (_HUT_X1, _HUT_Y1, _HUT_Z + _HUT_H),
    WALL, RSM, RLM)
box((_HUT_X1 - _HUT_T, 2960, _HUT_Z + _HUT_T), (_HUT_X1, 3040, _HUT_Z + 60),
    WALL, RSM, RLM)
box((_HUT_X1 - _HUT_T, 2960, _HUT_Z + 100), (_HUT_X1, 3040, _HUT_Z + _HUT_H),
    WALL, RSM, RLM)
# 屋顶分成四块，给室内楼梯留出 64×52 的爬升洞口；洞口带一圈 12 高金属翻边。
box((_HUT_X0 - 8, _HUT_Y0 - 8, _HUT_Z + _HUT_H), (_HUT_X1 + 8, 2988, _HUT_Z + _HUT_H + 8),
    METAL, RSM, RLM)
box((_HUT_X0 - 8, 3040, _HUT_Z + _HUT_H), (_HUT_X1 + 8, _HUT_Y1 + 8, _HUT_Z + _HUT_H + 8),
    METAL, RSM, RLM)
box((_HUT_X0 - 8, 2988, _HUT_Z + _HUT_H), (_HUT_X0 + 4, 3040, _HUT_Z + _HUT_H + 8),
    METAL, RSM, RLM)
box((_HUT_X0 + 68, 2988, _HUT_Z + _HUT_H), (_HUT_X1 + 8, 3040, _HUT_Z + _HUT_H + 8),
    METAL, RSM, RLM)
box((_HUT_X0 + 4, 2988, _HUT_Z + _HUT_H), (_HUT_X0 + 68, 2992, _HUT_Z + _HUT_H + 12),
    METAL, RSM, RLM)
box((_HUT_X0 + 4, 3036, _HUT_Z + _HUT_H), (_HUT_X0 + 68, 3040, _HUT_Z + _HUT_H + 12),
    METAL, RSM, RLM)
box((_HUT_X0 + 4, 2992, _HUT_Z + _HUT_H), (_HUT_X0 + 8, 3036, _HUT_Z + _HUT_H + 12),
    METAL, RSM, RLM)
box((_HUT_X0 + 64, 2992, _HUT_Z + _HUT_H), (_HUT_X0 + 68, 3036, _HUT_Z + _HUT_H + 12),
    METAL, RSM, RLM)
# 屋顶四周做 24 高女儿墙，让屋顶成为可停留的观察位，而不是一块悬空板。
# v29 只在东侧女儿墙 y3040..3088 开一个出口，接 80 长钢栈桥和东缘外挂梯；
# 北、西、南三面保持完整，屋顶轮廓不会被一圈栏杆切碎。
box((_HUT_X0 - 8, _HUT_Y0 - 8, _HUT_Z + _HUT_H + 8), (_HUT_X1 + 8, _HUT_Y0 - 2, _HUT_Z + _HUT_H + 32),
    METAL, RSM, RLM)
box((_HUT_X0 - 8, _HUT_Y1 + 2, _HUT_Z + _HUT_H + 8), (_HUT_X1 + 8, _HUT_Y1 + 8, _HUT_Z + _HUT_H + 32),
    METAL, RSM, RLM)
box((_HUT_X0 - 8, _HUT_Y0 - 2, _HUT_Z + _HUT_H + 8), (_HUT_X0 - 2, _HUT_Y1 + 2, _HUT_Z + _HUT_H + 32),
    METAL, RSM, RLM)
box((_HUT_X1 + 2, _HUT_Y0 - 2, _HUT_Z + _HUT_H + 8), (_HUT_X1 + 8, 3040, _HUT_Z + _HUT_H + 32),
    METAL, RSM, RLM)
box((4284, _HUT_Y0 - 4, _HUT_Z + _HUT_T), (4288, _HUT_Y0 + _HUT_T + 4, _HUT_Z + 140),
    METAL, RSM, RLM)
box((4336, _HUT_Y0 - 4, _HUT_Z + _HUT_T), (4340, _HUT_Y0 + _HUT_T + 4, _HUT_Z + 140),
    METAL, RSM, RLM)
box((4284, _HUT_Y0 - 4, _HUT_Z + 136), (4340, _HUT_Y0 + _HUT_T + 4, _HUT_Z + 144),
    METAL, RSM, RLM)
box((_HUT_X1 - _HUT_T - 2, 2956, _HUT_Z + 56), (_HUT_X1 + 2, 3044, _HUT_Z + 60),
    METAL, RSM, RLM)
box((_HUT_X1 - _HUT_T - 2, 2956, _HUT_Z + 100), (_HUT_X1 + 2, 3044, _HUT_Z + 104),
    METAL, RSM, RLM)
box((_HUT_X1 - _HUT_T - 2, 2956, _HUT_Z + 56), (_HUT_X1 + 2, 2960, _HUT_Z + 104),
    METAL, RSM, RLM)
box((_HUT_X1 - _HUT_T - 2, 3040, _HUT_Z + 56), (_HUT_X1 + 2, 3044, _HUT_Z + 104),
    METAL, RSM, RLM)
# 门槛、窗台和窗中挺：让门窗不是“墙上挖个洞”，而是有构造的开口。
box((4288, _HUT_Y0 - 4, _HUT_Z), (4336, _HUT_Y0, _HUT_Z + _HUT_T),
    METAL, RSM, RLM)
box((_HUT_X1 - 4, 2956, _HUT_Z + 52), (_HUT_X1 + 4, 3044, _HUT_Z + 56),
    METAL, RSM, RLM)
box((_HUT_X1 - 2, 2976, _HUT_Z + 56), (_HUT_X1 + 2, 2984, _HUT_Z + 100),
    METAL, RSM, RLM)
# 门口雨棚、墙面配电箱：小体量构件，专门用来打断大面墙，让入口有“被人维护过”的痕迹。
box((_HUT_X0 + 16, _HUT_Y0 - 24, _HUT_Z + 138), (_HUT_X0 + 84, _HUT_Y0, _HUT_Z + 146),
    METAL, RSM, RLM)
box((_HUT_X0 + 20, _HUT_Y0 - 20, _HUT_Z + 122), (_HUT_X0 + 24, _HUT_Y0 - 16, _HUT_Z + 142),
    METAL, RSM, RLM)
box((_HUT_X0 + 76, _HUT_Y0 - 20, _HUT_Z + 122), (_HUT_X0 + 80, _HUT_Y0 - 16, _HUT_Z + 142),
    METAL, RSM, RLM)
box((_HUT_X1 - 16, _HUT_Y0 + 12, _HUT_Z + 104), (_HUT_X1, _HUT_Y0 + 28, _HUT_Z + 132),
    METAL, RSM, RLM)

# 门口三级踏步：把 8 单位的高差做成真实可走的台阶，而不是让门槛直接悬在地面上。
box((4288, 2764, _HUT_Z), (4336, 2772, _HUT_Z + 2), CONCRETE, RSM, RLM)
box((4288, 2772, _HUT_Z), (4336, 2780, _HUT_Z + 5), CONCRETE, RSM, RLM)
box((4288, 2780, _HUT_Z), (4336, 2788, _HUT_Z + 8), CONCRETE, RSM, RLM)
# v30 门头标识牌：黑底琥珀字，夜里不靠灯也能读出来；背板用金属压边。
box((4272, _HUT_Y0 - 8, _HUT_Z + 140), (4352, _HUT_Y0 - 2, _HUT_Z + 176),
    METAL_PLATE, RSM, RLM)
# v30 门头标识牌：只把朝南的正面换成 SIGN，顶/底/侧面留金属，
# 避免从门廊下方仰视时看到第二张倒着的牌面（第一次实拍踩过）。
_sign_panel = vmf.make_prism(
    Vec(4274, _HUT_Y0 - 14, _HUT_Z + 144),
    Vec(4350, _HUT_Y0 - 8, _HUT_Z + 176),
    METAL_PLATE,
)
_sign_panel.south.mat = SIGN
_sign_panel.south.uaxis.scale = 76.0 / 512.0
_sign_panel.south.uaxis.offset = -4274.0 / (76.0 / 512.0)
_sign_panel.south.vaxis.scale = 32.0 / 64.0
_sign_panel.south.vaxis.offset = 1076.0 / (32.0 / 64.0)
vmf.add_brush(_sign_panel)
# 门东侧一盏带金属灯罩的壁灯：给门前前坪一小片暖光，不靠大面积泛光洗墙。
box((4352, _HUT_Y0 - 8, _HUT_Z + 104), (4360, _HUT_Y0 - 2, _HUT_Z + 116),
    METAL_PLATE, RSM, RLM)
box((4350, _HUT_Y0 - 12, _HUT_Z + 102), (4362, _HUT_Y0 - 8, _HUT_Z + 118),
    METAL_PLATE, RSM, RLM)
vmf.create_ent("env_sprite", origin=f"4356 {_HUT_Y0 - 14} {_HUT_Z + 110}",
               model="sprites/glow01.vmt", scale="0.30",
               rendermode="9", rendercolor="255 188 110", renderamt="190", framerate="0")
vmf.create_ent("light", origin=f"4356 {_HUT_Y0 - 18} {_HUT_Z + 108}",
               _light="255 184 104 210", _distance="260")
# 门槛前一条黄黑警示带，补色也补“这是检修入口”的语义。
box((4288, _HUT_Y0 - 10, _HUT_Z + 2), (4336, _HUT_Y0 - 4, _HUT_Z + 6),
    HAZARD, RSM, RLM, uscale=48.0 / 256.0, vscale=4.0 / 64.0)
# 屋顶天线：用实心 brush 做桅杆和三道横臂，避免模型自带的长杆穿进楼梯间。
box((_HUT_X0 + 50, _HUT_Y0 + 100, _HUT_Z + _HUT_H + 8),
    (_HUT_X0 + 56, _HUT_Y0 + 106, _HUT_Z + _HUT_H + 110),
    METAL, RSM, RLM)
box((_HUT_X0 + 40, _HUT_Y0 + 98, _HUT_Z + _HUT_H + 92),
    (_HUT_X0 + 86, _HUT_Y0 + 102, _HUT_Z + _HUT_H + 96),
    METAL, RSM, RLM)
box((_HUT_X0 + 44, _HUT_Y0 + 98, _HUT_Z + _HUT_H + 100),
    (_HUT_X0 + 82, _HUT_Y0 + 102, _HUT_Z + _HUT_H + 104),
    METAL, RSM, RLM)
box((_HUT_X0 + 48, _HUT_Y0 + 98, _HUT_Z + _HUT_H + 106),
    (_HUT_X0 + 78, _HUT_Y0 + 102, _HUT_Z + _HUT_H + 110),
    METAL, RSM, RLM)
# 桅杆顶红色航空障碍灯：远景里一个很小的红点，能把“中继站”从一堆灰盒子点出来。
vmf.create_ent("env_sprite", origin=f"{_HUT_X0 + 53} {_HUT_Y0 + 103} {_HUT_Z + _HUT_H + 114}",
               model="sprites/glow01.vmt", scale="0.24",
               rendermode="9", rendercolor="255 46 34", renderamt="200", framerate="0")
vmf.create_ent("light", origin=f"{_HUT_X0 + 53} {_HUT_Y0 + 103} {_HUT_Z + _HUT_H + 108}",
               _light="255 42 30 120", _distance="180")
# 屋顶通风管：一个 16×16 的金属立管 + 顶帽，补足工业建筑的屋顶细节。
box((_HUT_X1 - 24, _HUT_Y0 + 70, _HUT_Z + _HUT_H + 8),
    (_HUT_X1 - 8, _HUT_Y0 + 86, _HUT_Z + _HUT_H + 48),
    METAL, RSM, RLM)
box((_HUT_X1 - 28, _HUT_Y0 + 66, _HUT_Z + _HUT_H + 48),
    (_HUT_X1 - 4, _HUT_Y0 + 90, _HUT_Z + _HUT_H + 52),
    METAL, RSM, RLM)
# 屋顶设备：小电台 + 木箱，放在楼梯洞口东侧的屋面上，不挡楼梯、也补出“有人值守”的痕迹。
vmf.create_ent("prop_dynamic", model="models/props/cs_office/radio.mdl",
               origin=f"{_HUT_X1 - 12} {_HUT_Y0 + 128} {_HUT_Z + _HUT_H + 10}",
               angles="0 200 0", modelscale="1.15", solid="0")
vmf.create_ent("prop_dynamic", model="models/props_crates/static_crate_40.mdl",
               origin=f"{_HUT_X1 - 12} {_HUT_Y0 + 80} {_HUT_Z + _HUT_H + 8}",
               angles="0 15 0", modelscale="0.8", solid="6")
# ----------------------------------------------------------------------------
# 连接处收口：把“路面—门前踏步—门厅—墙脚—屋顶”这段容易露缝的地方补成连续构造。
# 1) 门前 72 宽混凝土前坪，top=902，正好接第一级踏步的 902，不再从 900 直接跳。
box((_HUT_X0 + 12, _HUT_Y0 - 120, _HUT_Z),
    (_HUT_X0 + 84, _HUT_Y0 - 56, _HUT_Z + 2), CONCRETE, RSM, RLM)
# 1b) 前坪加两条 1 高钢制伸缩缝，把 72×64 的大板读成四块铺装，
#     避免远处看成一整块新浇的亮混凝土板。
box((4311, _HUT_Y0 - 120, _HUT_Z + 2), (4313, _HUT_Y0 - 56, _HUT_Z + 3),
    METAL_BEAM, RSM, RLM)
box((_HUT_X0 + 12, 2731, _HUT_Z + 2), (_HUT_X0 + 84, 2733, _HUT_Z + 3),
    METAL_BEAM, RSM, RLM)
# 2) 第三级踏步到门槛之间补 28 深门厅落地板，top=908，补掉原先 2788..2816 的凹槽。
box((4288, _HUT_Y0 - 32, _HUT_Z), (4336, _HUT_Y0 - 4, _HUT_Z + _HUT_T),
    CONCRETE, RSM, RLM)
# 3) 门洞两侧做 4 宽混凝土护墙，顶面与门槛齐平，把踏步和门框连成一体。
box((4284, _HUT_Y0 - 56, _HUT_Z), (4288, _HUT_Y0 - 4, _HUT_Z + _HUT_T),
    CONCRETE, RSM, RLM)
box((4336, _HUT_Y0 - 56, _HUT_Z), (4340, _HUT_Y0 - 4, _HUT_Z + _HUT_T),
    CONCRETE, RSM, RLM)
# 4) 墙脚一圈 4 高、外挑 8 的混凝土勒脚，压住墙体与路面的接缝；南侧避开门口。
box((_HUT_X0 - 8, _HUT_Y0 - 4, _HUT_Z), (_HUT_X0, _HUT_Y1 + 4, _HUT_Z + 4),
    CONCRETE, RSM, RLM)
box((_HUT_X1, _HUT_Y0 - 4, _HUT_Z), (_HUT_X1 + 8, 3000, _HUT_Z + 4),
    CONCRETE, RSM, RLM)
box((_HUT_X0, _HUT_Y1, _HUT_Z), (_HUT_X1, _HUT_Y1 + 8, _HUT_Z + 4),
    CONCRETE, RSM, RLM)
box((_HUT_X0 - 8, _HUT_Y0 - 4, _HUT_Z), (4288, _HUT_Y0 + 4, _HUT_Z + 4),
    CONCRETE, RSM, RLM)
box((4336, _HUT_Y0 - 4, _HUT_Z), (_HUT_X1 + 8, _HUT_Y0 + 4, _HUT_Z + 4),
    CONCRETE, RSM, RLM)
# 5) 屋顶南檐、东檐各做一道 4×4 金属檐沟；南侧两角与东北角落水管落到勒脚上。
box((_HUT_X0 - 8, _HUT_Y0 - 10, _HUT_Z + _HUT_H - 8),
    (_HUT_X1 + 8, _HUT_Y0 - 6, _HUT_Z + _HUT_H - 4), METAL, RSM, RLM)
box((_HUT_X1 + 2, _HUT_Y0 - 6, _HUT_Z + _HUT_H - 8),
    (_HUT_X1 + 6, _HUT_Y1 + 8, _HUT_Z + _HUT_H - 4), METAL, RSM, RLM)
box((_HUT_X0, _HUT_Y0 - 6, _HUT_Z + 4), (_HUT_X0 + 4, _HUT_Y0 - 2, _HUT_Z + _HUT_H - 4),
    METAL, RSM, RLM)
box((_HUT_X1 - 8, _HUT_Y0 - 6, _HUT_Z + 4), (_HUT_X1 - 4, _HUT_Y0 - 2, _HUT_Z + _HUT_H - 4),
    METAL, RSM, RLM)
box((_HUT_X1 + 2, _HUT_Y1, _HUT_Z + 4), (_HUT_X1 + 6, _HUT_Y1 + 4, _HUT_Z + _HUT_H - 4),
    METAL, RSM, RLM)
box((_HUT_X0, _HUT_Y0 - 10, _HUT_Z + 4), (_HUT_X0 + 4, _HUT_Y0 - 2, _HUT_Z + 8),
    METAL, RSM, RLM)
box((_HUT_X1 - 8, _HUT_Y0 - 10, _HUT_Z + 4), (_HUT_X1 - 4, _HUT_Y0 - 2, _HUT_Z + 8),
    METAL, RSM, RLM)
box((_HUT_X1 + 2, _HUT_Y1, _HUT_Z + 4), (_HUT_X1 + 10, _HUT_Y1 + 4, _HUT_Z + 8),
    METAL, RSM, RLM)
# ----------------------------------------------------------------------------
# v29：turn3 屋顶东侧检修小环。
# 小屋室内楼梯到屋顶后，从东侧女儿墙出口出去，走一段 80 长钢栈桥到东端转台，
# 再沿贴平台东缘的钢梯下到 turn3 平台，形成“屋顶—平台—主路”的可选小环。
# 栈桥只做 4 厚桥面 + 8 高挡脚，不再立两道高扶手，避免从南侧看又像一座钢门架；
# 楼梯整体落在 leg11 中线以东，leg10/leg11 都能从桥下或梯西侧通过。
# ----------------------------------------------------------------------------
_CW_X0, _CW_X1 = _HUT_X1, 4440          # 4360..4440，80 长钢栈桥
_CW_Y0, _CW_Y1 = 3040, 3088             # 48 宽，夹在 leg10 与 leg11 之间
_CW_Z = _HUT_Z + _HUT_H                 # 1080，与屋面同高
_CW_T = 4                               # 4 厚钢桥面

# 1) 主栈桥：桥面顶 1084，从屋面 1080 上一步；只做 2 高挡脚，不立高扶手。
box((_CW_X0, _CW_Y0, _CW_Z), (_CW_X1, _CW_Y1, _CW_Z + _CW_T),
    METAL_GRATE, RSM, RLM, side_mat=METAL_BEAM, bottom_mat=METAL_BEAM)
# 1a) 桥东端 40×26 小平台，把桥面与南侧钢梯顶踏级接在一起；
#     没有这块平台时，从西侧看桥和梯只是碰在一个角上，像两件独立钢件。
box((_CW_X1, _CW_Y1 - 8, _CW_Z), (_CW_X1 + 40, _CW_Y1 + 18, _CW_Z + _CW_T),
    METAL_GRATE, RSM, RLM, side_mat=METAL_BEAM, bottom_mat=METAL_BEAM)
box((_CW_X0, _CW_Y0, _CW_Z + _CW_T), (_CW_X1, _CW_Y0 + 2, _CW_Z + _CW_T + 2),
    METAL_BEAM, RSM, RLM)
box((_CW_X0, _CW_Y1 - 2, _CW_Z + _CW_T), (_CW_X1, _CW_Y1, _CW_Z + _CW_T + 2),
    METAL_BEAM, RSM, RLM)
# 2) 栈桥不做落地钢柱：西端锚在小屋屋面，东端由下到平台的实心钢梯支撑，
#    80 长桥面是两端受力的钢梁，不必在 leg10 中线旁边再立一排门框柱。

# 3) 外挂钢梯：从桥端 y3088 下到平台 y3200，15 级、总降 180，梯身与踏面全金属。
#    梯段宽 40，落在 x4440..4480；leg11 从 x4400 向西出发，梯西缘仍留 40 净空。
#    梯边不再立高扶手，只做 2 高踏边，避免远景又读成“门”字框。
_stair_y(4440, 4480, 3088, 3200, _CW_Z, _HUT_Z, 15, METAL_STAIR, METAL_BEAM,
         METAL_STAIR, open_frame=True)
# 4) 梯脚 4 宽金属收边，压住最后一级与平台土路的接缝。
box((4440, 3196, _HUT_Z), (4480, 3200, _HUT_Z + 2),
    METAL_BEAM, RSM, RLM)
# 5) v30 美观层：桥面下方两根 8 高钢梁，从桥下能读出受力方向；
#    南侧只做 2 厚黄黑警示条，不做整排高栏，避免又读成钢门架。
box((_CW_X0, _CW_Y0 + 8, _CW_Z - 8), (_CW_X1, _CW_Y0 + 16, _CW_Z),
    METAL_BEAM, RSM, RLM)
box((_CW_X0, _CW_Y1 - 16, _CW_Z - 8), (_CW_X1, _CW_Y1 - 8, _CW_Z),
    METAL_BEAM, RSM, RLM)
box((_CW_X0, _CW_Y1 - 2, _CW_Z + _CW_T), (_CW_X1, _CW_Y1, _CW_Z + _CW_T + 4),
    HAZARD, RSM, RLM, uscale=80.0 / 256.0, vscale=4.0 / 64.0)
# 桥北侧一条 2 厚细扶手，只在远景里给桥面一条水平线；不封南侧视线。
box((_CW_X0, _CW_Y0, _CW_Z + _CW_T), (_CW_X0 + 4, _CW_Y0 + 2, _CW_Z + _CW_T + 26),
    METAL_BEAM, RSM, RLM)
box((_CW_X1 - 4, _CW_Y0, _CW_Z + _CW_T), (_CW_X1, _CW_Y0 + 2, _CW_Z + _CW_T + 26),
    METAL_BEAM, RSM, RLM)
box((_CW_X0, _CW_Y0, _CW_Z + _CW_T + 24), (_CW_X1, _CW_Y0 + 2, _CW_Z + _CW_T + 26),
    METAL_BEAM, RSM, RLM)
# 梯脚 40×16 黄黑警示板，让梯脚在平台土路上有一个明确落点。
box((4440, 3196, _HUT_Z), (4480, 3200, _HUT_Z + 16),
    HAZARD, RSM, RLM, uscale=40.0 / 256.0, vscale=16.0 / 64.0)
# 梯脚东侧一根 8×8 检修灯杆，灯头朝西照梯脚；杆位在 x4488，离开主路中线 88。
box((4488, 3192, _HUT_Z), (4496, 3200, _HUT_Z + 110),
    METAL_BEAM, RSM, RLM)
box((4484, 3192, _HUT_Z + 104), (4500, 3200, _HUT_Z + 112),
    METAL_PLATE, RSM, RLM)
vmf.create_ent("env_sprite", origin=f"4492 3188 {_HUT_Z + 112}",
               model="sprites/glow01.vmt", scale="0.34",
               rendermode="9", rendercolor="255 192 118", renderamt="190", framerate="0")
vmf.create_ent("light", origin=f"4492 3186 {_HUT_Z + 110}",
               _light="255 188 110 170", _distance="280")
# 6) 钢梯东侧不再加分段细扶手：远景只剩一根悬空短柱，反而比没有更假。
#    梯子本身已有 2 高踏边，保留干净的钢梯侧影。
# 7) 桥东端一盏带金属罩的小投光灯，光斑落在桥面与梯口，不照整面崖壁。
box((_CW_X1 - 8, _CW_Y0 - 8, _CW_Z + 14), (_CW_X1 - 2, _CW_Y0 - 2, _CW_Z + 22),
    METAL_PLATE, RSM, RLM)
vmf.create_ent("env_sprite", origin=f"{_CW_X1 - 4} {_CW_Y0 - 10} {_CW_Z + 20}",
               model="sprites/glow01.vmt", scale="0.26",
               rendermode="9", rendercolor="255 196 126", renderamt="180", framerate="0")
vmf.create_ent("light", origin=f"{_CW_X1 - 6} {_CW_Y0 - 12} {_CW_Z + 22}",
               _light="255 194 120 170", _distance="260")

# 6) 高空路线的回报：屋顶加一盒弹药；玩家愿意爬楼梯就能补一次弹，不强迫。
vmf.create_ent("weapon_ammo_spawn", origin=f"{_HUT_X1 - 12} {_HUT_Y1 - 26} {_HUT_Z + _HUT_H + 6}",
               angles="0 0 0")
# 屋顶出口与楼梯各补一盏低照度暖光，夜里能读出“这里可以出去”。
vmf.create_ent("light", origin=f"{_CW_X0 + 40} {_CW_Y0 + 24} {_CW_Z + 30}",
               _light="255 190 120 170", _distance="220")
vmf.create_ent("light", origin=f"4450 3140 {_HUT_Z + 90}",
               _light="255 185 110 160", _distance="230")

# 7) 楼梯顶最后一踏与屋面之间补 2 高金属收口条，避免踏步和金属屋面直接对缝。
box((_HUT_X0 + 4, 3036, _HUT_Z + _HUT_H), (_HUT_X0 + 68, 3040, _HUT_Z + _HUT_H + 2),
    METAL_BEAM, RSM, RLM)
vmf.create_ent("light", origin=f"{_HUT_X1 - 22} {_HUT_Y0 + 100} {_HUT_Z + 80}",
               _light="255 198 135 210", _distance="240")
# 楼梯间再补一盏低照度暖光，避免爬到一半变成纯黑。
vmf.create_ent("light", origin=f"{_HUT_X0 + 24} {_HUT_Y0 + 96} {_HUT_Z + 128}",
               _light="255 190 120 150", _distance="200")

# 门口的暖光：夜里从 leg3 上来先看到这团光，再看到南向门洞。
vmf.create_ent("light", origin=f"{_HUT_X1 - 48} {_HUT_Y0 - 22} {_HUT_Z + 110}",
               _light="255 185 110 190", _distance="300")

# 中段补给放在小屋东侧、贴着走道，AI 不会为了捡枪钻进死胡同；玩家拿完就能继续走。
vmf.create_ent("weapon_rifle_desert_spawn", origin=f"{_HUT_X1 + 24} {_HUT_Y0 + 100} {_HUT_Z + _HUT_T}",
               angles="0 0 0")
vmf.create_ent("weapon_ammo_spawn", origin=f"{_HUT_X1 + 24} {_HUT_Y0 + 150} {_HUT_Z + _HUT_T}",
               angles="0 0 0")
vmf.create_ent("weapon_first_aid_kit_spawn", origin=f"{_HUT_X1 + 14} {_HUT_Y0 + 60} {_HUT_Z + _HUT_T}",
               angles="0 0 0")

# turn2 中场补给：第二段坡顶的小缓存，给玩家第一次“要不要停一下”的选择。
vmf.create_ent("prop_dynamic", model="models/props_crates/static_crate_40.mdl",
               origin="780 2220 600", angles="0 10 0", modelscale="0.8", solid="6")
vmf.create_ent("weapon_shotgun_spawn", origin="820 2180 608", angles="0 0 0")
vmf.create_ent("weapon_ammo_spawn", origin="780 2160 608", angles="0 0 0")
vmf.create_ent("weapon_first_aid_kit_spawn", origin="860 2200 608", angles="0 0 0")

# 出生点补一把近战，开局就有“拿什么”的选择；不额外打包模型，用游戏自带随机近战。
vmf.create_ent("weapon_melee_spawn", origin=f"{SPAWN_X - 150} {SPAWN_Y - 40} 8",
               angles="0 0 0", melee_weapon="crowbar")



def _slope_base(x, y, dx, dy, half):
    """沿袋墙长轴取两端路面，返回让袋底最低端贴地的底座高度。

    沙袋模型是一整段横向袋墙，放在坡道上时如果只用中心点高度，下坡端
    会悬空十几单位。这里把中心高度往下压到两端高差以内（最多 16，
    约等于一层袋高的一半），保证最低端贴地，最高端允许少量埋进土里。
    dx/dy 是模型长轴的世界方向，half 是半段长度。
    """
    center = _path_z(x, y)
    a = _path_z(x + dx * half, y + dy * half)
    b = _path_z(x - dx * half, y - dy * half)
    drop = min(16.0, max(abs(a - center), abs(b - center)))
    # v35→v36：从 -4 再压到 -8，让袋底埋进土路而不是刚好擦着边。
    # 实机近景里 -4 仍能看到一条细黑缝；-8 后底层袋会明显坐进路面。
    return center - drop - 8.0



def _bag_wall_y(x, ys, z=None, scale=0.7, layers=3):
    """沿 Y 方向砌沙袋墙；ys 是每段沙袋的中心，段长按 152*scale 算。

    v32 关键修正：每段沙袋都单独取自己脚下的路面高度。
    旧版整面墙共用一个 z，在横坡/坡道边缘会让一头悬空、另一头埋进土里。
    z 参数保留只为兼容旧调用点，实际不再参与定位。
    """
    _step = 49.0 * scale - 2.0
    _half = 76.0 * scale
    for _L in range(layers):
        for yy in ys:
            _bx = x + (4 if _L % 2 else -4)
            _by = yy + (3 if _L % 2 else -3)
            _base = _slope_base(_bx, _by, 0, 1, _half)
            _bag(_bx, _by, _base + _L * _step,
                 (_L % 2) * 4, _SANDBAG, scale)


def _bag_wall_x(y, xs, z=None, scale=0.7, layers=3):
    """沿 X 方向砌沙袋墙；xs 是每段沙袋的中心。

    这排墙沿坡道的 X 方向延伸，必须逐段取高度；否则 100 单位长的坡段
    两端就有十几单位的高差，远看会像一排浮在路面上的黄盒子。
    """
    _step = 49.0 * scale - 2.0
    _half = 76.0 * scale
    for _L in range(layers):
        for xx in xs:
            _bx = xx + (3 if _L % 2 else -3)
            _by = y + (4 if _L % 2 else -4)
            _base = _slope_base(_bx, _by, 1, 0, _half)
            _bag(_bx, _by, _base + _L * _step,
                 90 + (_L % 2) * 4, _SANDBAG, scale)


def _mg_nest(x, y, z, yaw):
    """重机枪阵地：50cal 三脚架 + 正前方沙袋射台 + 侧后沙袋护墙。

    v32 统一成同一种沙袋模型；每个袋、每条枪腿都单独贴地，
    避免机枪巢整体坐在一个中点高度上、在斜坡边缘悬空。
    yaw 按“枪位 -> 路中缺口”的连线算，枪口正对路面中线，不朝墙。
    """
    _rad = math.radians(yaw)
    _fx, _fy = math.cos(_rad), math.sin(_rad)      # 枪口朝向
    _rx, _ry = -_fy, _fx                           # 枪身右侧

    # 正前方沙袋射台：单层低墙，枪管从袋墙上方伸出。
    # 沙袋模型长轴是局部 Y，不是 X：角度用 yaw 时，袋墙才与枪管垂直。
    _front_x = x + _fx * 50
    _front_y = y + _fy * 50
    _bag(_front_x, _front_y,
         _slope_base(_front_x, _front_y, -_fy, _fx, 76 * 0.55),
         yaw, _SANDBAG, 0.55)

    # 侧后沙袋：沿射向各铺两层，挡住侧后方；每层单独取脚下高度。
    for _side in (-40, 40):
        for _L in range(2):
            _bx = x - _fx * 30 + _rx * _side
            _by = y - _fy * 30 + _ry * _side
            _base = _slope_base(_bx, _by, -_fx, -_fy, 76 * 0.45) + _L * 20
            _bag(_bx, _by, _base, yaw + 90 + (_L % 2) * 6,
                 _SANDBAG, 0.45)

    # 背后再补一段小袋，横在枪位后方，封住 U 形底。
    _back_x = x - _fx * 42
    _back_y = y - _fy * 42
    _bag(_back_x, _back_y,
         _slope_base(_back_x, _back_y, -_fy, _fx, 76 * 0.52),
         yaw, _SANDBAG, 0.52)

    # 三脚架：三条细金属腿，腿脚分别落在自己的地面上，枪身不悬空。
    _leg_z = []
    for _lx, _ly in ((-13, -12), (13, -12), (0, 15)):
        _leg_base = _path_z(x + _lx, y + _ly)
        _leg_z.append(_leg_base)
        vmf.add_brush(vmf.make_prism(
            Vec(x + _lx - 1.5, y + _ly - 1.5, _leg_base),
            Vec(x + _lx + 1.5, y + _ly + 1.5, _leg_base + 52), METAL))
    _gun_z = max(_leg_z)

    vmf.create_ent("prop_dynamic", model="models/w_models/weapons/50cal.mdl",
                   origin=f"{x} {y} {_gun_z + 52}", angles=f"0 {yaw} 0", solid="0")
    # 弹药箱放在枪位右侧，箱底取自己脚下的路面，不再固定用枪位中心高度。
    _ammo_x = x + _rx * 58
    _ammo_y = y + _ry * 58
    vmf.create_ent("prop_dynamic", model="models/props_crates/static_crate_40.mdl",
                   origin=f"{_ammo_x} {_ammo_y} {_path_z(_ammo_x, _ammo_y) + 1}",
                   angles=f"0 {yaw + 15} 0", modelscale="0.85", solid="0")
    vmf.create_ent("light", origin=f"{x} {y} {_gun_z + 100}",
                   _light="255 196 120 120", _distance="220")


def _corner_bastion(cx, cy, z, ix, iy):
    """转弯外角的 45° 斜向沙袋堡：两层袋沿对角线向内收，把方角切成斜角。

    ix/iy 是从外角指向转弯内侧的方向，只往路缘内侧铺 60，不碰实走中线。
    当前脚本未调用它，但保留并同步为统一沙袋 + 逐袋贴地，避免以后复用又踩旧坑。
    """
    for _L in range(2):
        for _t in (0, 30, 60):
            _bx = cx + ix * _t
            _by = cy + iy * _t
            _base = _slope_base(_bx, _by, -0.7071, 0.7071, 76 * 0.6)
            _bag(_bx, _by, _base + _L * 28,
                 45, _SANDBAG, 0.6)


# 四个转弯外角的斜向沙袋堡：实拍发现贴外角会悬空成袋柱，整体撤掉，保留其他工事

# 三处外角营火：给夜间阵地一点活气，离实走中线 130 以上，只做视觉与局部暖光。
_FIRE_SPOTS = [
    (4480, 1320, 310),   # turn1：从袋墙后挪到平台内侧空地
    (790, 2120, 610),    # turn2：同样离开机枪巢前墙
    (810, 3720, 1210),   # turn4：离开袋墙，独立火盆
]
for _fx, _fy, _fz in _FIRE_SPOTS:
    # 火盆本体：用已有的金属桶，给火苗一个可见的落点
    vmf.create_ent("prop_dynamic",
                   model="models/props_junk/metalbucket01a.mdl",
                   origin=f"{_fx} {_fy} {_fz}", angles="0 0 0",
                   modelscale="1.4", solid="0")
    # 火焰：FGD 里必须给 spawnflags 4（Start On），否则默认是熄的；
    # 1（Infinite Duration）+ 4（Start On）= 5，保证玩家走到时还在烧
    vmf.create_ent("env_fire", origin=f"{_fx} {_fy} {_fz + 12}",
                   firesize="64", firetype="0", health="30", spawnflags="5")
    vmf.create_ent("light", origin=f"{_fx} {_fy} {_fz + 40}",
                   _light="255 175 105 140", _distance="240")
    # 试过 light_dynamic 补地面光，brightness 2/8/20 都不明显，已撤掉，
    # 只保留 env_fire 自带的火焰与静态暖光，不留无效实体

# 山脚入口：两道交错的沙袋墙，形成第一道 S 形减速带。
# 第一道靠东（x2450..2885），第二道靠西（x2265..2345），中线 x2410 从缺口穿过。
_bag_wall_x(760, [2500, 2610, 2720, 2830], _path_z(2665, 760), 0.7, 3)
_bag_wall_x(920, [2305], _path_z(2305, 920), 0.55, 2)
# 入口机枪在墙南侧高台，枪口朝西北，封住第一道墙西端的缺口（x2410,y760）
_mg_nest(2880, 930, _path_z(2880, 930), 205)
vmf.create_ent("prop_dynamic", model="models/props_street/concertinawire128.mdl",
               origin="2400 960 20", angles="0 90 0", solid="0")
vmf.create_ent("prop_dynamic", model="models/props_fortifications/traffic_barrier001.mdl",
               origin="2460 700 0", angles="0 0 0", solid="6")

# 第二段（y1500..1800）：沙袋墙在 x3100，北段 y1617..1803，缺口 y1500..1617 正对实走 y1550。
_bag_wall_y(3100, [1670, 1750], _path_z(3100, 1550), 0.7, 3)
_mg_nest(3200, 1740, _path_z(3200, 1740), 247)

# 第三段（y2300..2600）：沙袋墙在 x3100，南段 y2363..2497，北段 y2497..2603，
# 缺口 y2363..2497 正好卡在路中，实走 y2400 从缺口穿过。
_bag_wall_y(3100, [2270, 2290], _path_z(3100, 2280), 0.55, 3)
_mg_nest(3200, 2550, _path_z(3200, 2550), 241)

# 第四段（y3100..3400）：沙袋墙在 x3000，北段 y3207..3393，
# 南边 y3100..3207 留作缺口，实走 y3150 通过；不再往路面外的山坡上摆袋子。
_bag_wall_y(2960, [3290, 3370], _path_z(2960, 3150), 0.7, 3)
_mg_nest(3100, 3310, _path_z(3100, 3310), 247)

# 第五段（y3900..4200）：沙袋墙在 x1600，南段 y3993..4107，北段 y4107..4213，
# 缺口 y3993..4107，正对实走 y4050。
_bag_wall_y(1600, [3920, 4200], _path_z(1600, 4050), 0.7, 3)
_mg_nest(1750, 4140, _path_z(1750, 4140), 223)

# 四个转弯平台：外缘沙袋墙加长，并各配一挺朝转弯内侧的 50cal。
# 机枪都贴外缘摆，射界横穿转弯，但不占 24 段实走的中线。
_bag_wall_y(4510, [800, 880, 960, 1040, 1120], _path_z(4510, 960), 0.65, 2)
_mg_nest(4520, 1450, _path_z(4520, 1450), 180)      # turn1 东缘，枪口朝西封转弯
_bag_wall_y(720, [1560, 1640, 1720, 2000, 2080, 2160, 2240, 2320], _path_z(720, 1940), 0.65, 2)
_mg_nest(760, 2250, _path_z(760, 2250), 0)          # turn2 西缘，枪口朝东封转弯
_bag_wall_y(4520, [2620, 2700, 2780, 2860], _path_z(4520, 2740), 0.65, 2)
_mg_nest(4520, 3000, _path_z(4520, 3000), 180)      # turn3 东缘，枪口朝西封转弯
_bag_wall_y(720, [3300, 3380, 3460, 3540, 3620, 3700, 3780], _path_z(720, 3540), 0.65, 2)
_mg_nest(780, 3850, _path_z(780, 3850), 0)          # turn4 西缘，枪口朝东封转弯

# 四条长坡的路肩射击掩体：沿路缘铺低沙袋胸墙，给玩家可依托的掩体，
# 同时把直道视觉切碎；全部贴路缘，离实走中线 100 以上，不参与堵路。
_bag_wall_x(985, [3000, 3100], _path_z(3050, 985), 0.55, 2)       # leg1 南缘
_bag_wall_x(985, [3700, 3800], _path_z(3750, 985), 0.55, 2)
_bag_wall_x(1775, [1500, 1600], _path_z(1550, 1775), 0.55, 2)     # leg2 南缘
_bag_wall_x(1775, [2600, 2700], _path_z(2650, 1775), 0.55, 2)
_bag_wall_x(1775, [3600, 3700], _path_z(3650, 1775), 0.55, 2)
_bag_wall_x(2570, [1600, 1700], _path_z(1650, 2570), 0.55, 2)     # leg3 南缘
_bag_wall_x(2570, [2800, 2900], _path_z(2850, 2570), 0.55, 2)
_bag_wall_x(2570, [3900, 4000], _path_z(3950, 2570), 0.55, 2)
_bag_wall_x(3375, [1600, 1700], _path_z(1650, 3375), 0.55, 2)     # leg4 南缘
_bag_wall_x(3375, [2700, 2800], _path_z(2750, 3375), 0.55, 2)
_bag_wall_x(3375, [3800, 3900], _path_z(3850, 3375), 0.55, 2)
_bag_wall_x(4175, [1200, 1300], _path_z(1250, 4175), 0.55, 2)     # leg5 南缘
_bag_wall_x(4175, [1800, 1900], _path_z(1850, 4175), 0.55, 2)

# 高台外侧 45° 岩肩：只加在没有支路连接的外缘，把原先笔直的深井竖墙
# 接成有坡脚的岩坡，避免远处看像一块悬空方盒。
#   山顶西缘 y4210..4540（避开 leg5 的 y3900..4200 连接段）
#   山脊西缘 y5420..5940（避开 turn8 的 y5100..5400 连接段）
#   东侧高台 turn5 东缘 x4560，整段外露
edge_apron_x(2150, 4210, 4540, 1500, -1)
edge_apron_x(2150, 5420, 5940, 1500, -1)
edge_apron_x(4560, 3920, 4870, 1500, +1)


# 山顶最后一道防线：只在东西两侧靠边布置，给发电机和门廊留出通道。
_bag_wall_y(2220, [4380, 4460], _path_z(2220, 4420), 0.65, 2)
_bag_wall_y(2920, [4050, 4130, 4210, 4290, 4370, 4450], _path_z(2920, 4250), 0.65, 2)
_mg_nest(2250, 4050, _path_z(2250, 4050), 37)       # 西侧机枪朝东南，射界对着发电机前场路中
_mg_nest(2870, 4100, _path_z(2870, 4100), 160)      # 东侧机枪朝西南，和西侧交叉火力

# 铁丝网：只保留蛇腹网本体，沿山道外缘铺，不再左右各夹一条 police 栅栏。
# police 栅栏是人群隔离栏，用来夹铁丝网不合理；改成只在四道缺口立单道检查点。
_WIRE_RUNS = [
    ((2600, 1600, _path_z(2600, 1600), 90)),
    ((3300, 1600, _path_z(3300, 1600), 90)),
    ((4000, 1600, _path_z(4000, 1600), 90)),
    ((2400, 2500, _path_z(2400, 2500), 90)),
    ((3300, 2500, _path_z(3300, 2500), 90)),
    ((4200, 2500, _path_z(4200, 2500), 90)),
    ((2400, 3300, _path_z(2400, 3300), 90)),
    ((3300, 3300, _path_z(3300, 3300), 90)),
    ((1200, 4100, _path_z(1200, 4100), 90)),
    ((1900, 4100, _path_z(1900, 4100), 90)),
    # 四个转弯外缘各拉一道铁丝网，压住转弯的视觉边界
    ((4490, 1200, _path_z(4490, 1200), 90)),
    ((820, 2000, _path_z(820, 2000), 90)),
    ((4490, 2850, _path_z(4490, 2850), 90)),
    ((820, 3600, _path_z(820, 3600), 90)),
]
for _wx, _wy, _wz, _wyaw in _WIRE_RUNS:
    vmf.create_ent("prop_dynamic", model="models/props_street/concertinawire128.mdl",
                   origin=f"{_wx} {_wy} {_wz + 20}", angles=f"0 {_wyaw} 0", solid="0")

# 四道缺口各立一道 police 栅栏，贴路缘、顺着袋墙方向，作为检查点标识。
# solid=0，只做视觉提示，不参与碰撞；不再成对夹在铁丝网两侧。
_POLICE_POSTS = [
    (3100, 1480, _path_z(3100, 1480), 90),   # gate2 缺口南缘
    (3100, 2330, _path_z(3100, 2330), 90),   # gate3 缺口南缘
    (2960, 3090, _path_z(2960, 3090), 90),   # gate4 缺口南缘
    (1600, 3970, _path_z(1600, 3970), 90),   # gate5 缺口南缘
]
for _bx, _by, _bz, _byaw in _POLICE_POSTS:
    vmf.create_ent("prop_dynamic",
                   model="models/props_fortifications/police_barrier001_128_reference.mdl",
                   origin=f"{_bx} {_by} {_bz}", angles=f"0 {_byaw} 0", solid="0")

# 每个沙袋缺口前挂一盏红色警示灯，夜间远远就能看出“这里有防线”。
for _lx, _ly, _lz in [(3100, 1545, 420), (3100, 2390, 852),
                      (3000, 3130, 1072), (1600, 4025, 1419)]:
    vmf.create_ent("light", origin=f"{_lx} {_ly} {_lz}",
                   _light="255 70 60 120", _distance="260")

# -----------------------------------------------------------------───────────
# 5) 三桶汽油：放在三个转角平台，逼玩家一路爬上来捡
# -----------------------------------------------------------------───────────
GASCAN_SPOTS = [
    (4450, 1100, 300 + 8),    # 东侧第一转角（turn1，平台已从 x=4300 开始）
    (850, 1900, 600 + 8),     # 西侧第二转角（turn2）
    (4450, 2800, 900 + 8),    # 东侧第三转角（turn3）
]
for gx, gy, gz in GASCAN_SPOTS:
    vmf.create_ent("weapon_gascan", origin=f"{gx} {gy} {gz}", angles="0 0 0")
    # v8 每个转角补一盒止痛药，单人爬图时不用一路硬扛到山顶
    vmf.create_ent("weapon_pain_pills_spawn", origin=f"{gx + 44} {gy + 30} {gz}", angles="0 0 0")

# 转角提示灯（每段都有一盏，方便夜间辨认路线）
for x, y, z in [(4450, 1100, 300), (850, 1900, 600), (4450, 2800, 900),
                (850, 3500, 1200), (1600, 4050, 1500)]:
    vmf.create_ent("light", origin=f"{x} {y} {z + 120}",
                   _light="255 230 180 300", _distance="650")

# -----------------------------------------------------------------───────────
# 6) 光照 / 天空 / 雾 / 环境音
# -----------------------------------------------------------------───────────
vmf.create_ent("light_environment", origin="2560 3000 2200", angles="0 -38 0",
               pitch="-38", _light="148 168 218 240", _ambient="50 61 78 125",
               _lightHDR="-1 -1 -1 1", _ambientHDR="-1 -1 -1 1")
# v30：雾终点从 1600 放宽到 1800，雾密度从 0.90 收到 0.82。
# 远山仍然退进冷雾里，但不再把 turn3 小屋背后的崖壁糊成一整片灰。
vmf.create_ent("env_fog_controller", targetname="maze_fog",
               fogstart="160", fogend="1800", fogcolor="42 54 72",
               fogcolor2="66 76 94", fogdir="1 0 0", farz="4200",
               fogenable="1", fogmaxdensity="0.82")
vmf.create_ent("env_soundscape", origin="0 0 200", radius="2000", soundscape="World.Default")
# v22 夜空不再用世界内 env_sprite：它们会被 PVS/雾裁掉，月亮也总落在画面外。
# 改为自带 skybox（materials/skybox/maze_ascent_night*.vtf），
# 在 c4m4 云层上叠星点和月轮，天空作为背景永远可见。


# -----------------------------------------------------------------───────────
# 6.5) 山地植被：从“单棵散点”改成“树簇 + 低层地被 + 台缘草”
# 仍然只放在盘山道可行走面之外；所有道具 solid=0，不参与碰撞、不切 NAV。
# -----------------------------------------------------------------───────────
_TREE_TALL = [
    "models/props_foliage/old_tree01.mdl",       # 枯树，夜山氛围
    "models/props_foliage/swamp_cypress_dry01.mdl",
    "models/props_foliage/swamp_cypress_dry02.mdl",
    "models/props_foliage/tree_city01.mdl",
]
_TREE_SMALL = [
    "models/props_foliage/swamp_cypress_small01.mdl",
    "models/props_foliage/swamp_cypress_small02.mdl",
    "models/props_foliage/swamp_cypress_medium01.mdl",
]
_GROUND_GRASS = [
    "models/props_foliage/swamp_grass01.mdl",
    "models/props_foliage/swamp_grass_row01.mdl",
]
_GROUND_KNEES = [
    "models/props_foliage/swamp_cypress_knee01.mdl",
    "models/props_foliage/swamp_cypress_knee02.mdl",
    "models/props_foliage/swamp_cypress_knee03.mdl",
]
_DEADFALL = [
    "models/props_foliage/swamp_fallentree01_bare.mdl",
    "models/props_foliage/tree_trunk_fallen.mdl",
]
_TREE_MODELS = _TREE_TALL   # 兼容山顶旧树位的选型
_ROCK_MODELS = []           # swamp_rock 是空心壳，全局不再散布假露岩
_veg_rng = random.Random(SEED ^ 0x5A17)


def _veg_ok(x, y, margin=190.0, max_slope=1.35, min_z=110.0):
    """植被落点检查：离路足够远、地面够高、坡度不超过阈值。"""
    if path_info(x, y, margin=margin) is not None:
        return None
    z, dzdx, dzdy = terrain_sample(x, y)
    if z < min_z:
        return None
    if abs(dzdx) > max_slope or abs(dzdy) > max_slope:
        return None
    return z


# 先找 18 个树簇中心。簇与簇之间至少 420，避免整座山均匀铺成“树棋盘”。
_veg_clusters = []
for _attempt in range(2400):
    if len(_veg_clusters) >= 18:
        break
    _cx = _veg_rng.uniform(520.0, W - 520.0)
    _cy = _veg_rng.uniform(760.0, W - 520.0)
    _cz = _veg_ok(_cx, _cy, margin=300.0, max_slope=1.15)
    if _cz is None:
        continue
    if any((_cx - _ox) ** 2 + (_cy - _oy) ** 2 < 420.0 ** 2
           for _ox, _oy, _oz in _veg_clusters):
        continue
    _veg_clusters.append((_cx, _cy, _cz))

# 四个手工树簇：专门框住山顶、山脊、turn5 外缘和 leg6 南坡，
# 让玩家从台缘往外看时先有近景树冠，而不是一条空空的地平线。
for _fx, _fy in ((1840.0, 4320.0), (1840.0, 5680.0),
                 (4940.0, 4380.0), (3320.0, 4080.0)):
    _fz = _veg_ok(_fx, _fy, margin=240.0, max_slope=1.35)
    if _fz is not None:
        _veg_clusters.append((_fx, _fy, _fz))

# 每个簇：3~5 棵高树 + 2 棵小树 + 7~10 丛草/膝根 + 0~1 根倒木。
# 高树错开 55 以上，避免同一位置叠出“双头树”。
for _cx, _cy, _cz in _veg_clusters:
    _radius = _veg_rng.uniform(150.0, 240.0)
    _tree_n = _veg_rng.randint(3, 5)
    _placed = []
    for _ti in range(_tree_n):
        for _try in range(18):
            _tx = _cx + _veg_rng.uniform(-_radius, _radius)
            _ty = _cy + _veg_rng.uniform(-_radius, _radius)
            _tz = _veg_ok(_tx, _ty, margin=220.0, max_slope=1.25)
            if _tz is None:
                continue
            if any((_tx - _px) ** 2 + (_ty - _py) ** 2 < 55.0 ** 2
                   for _px, _py in _placed):
                continue
            _placed.append((_tx, _ty))
            vmf.create_ent(
                "prop_static",
                model=_TREE_TALL[_veg_rng.randrange(len(_TREE_TALL))],
                origin=f"{_tx:.1f} {_ty:.1f} {_tz - 8:.1f}",
                angles=f"0 {_veg_rng.uniform(0, 360):.1f} 0",
                modelscale=f"{_veg_rng.uniform(0.72, 1.18):.2f}",
                solid="0",
            )
            break
    # 小树：补簇内层次，不让远处只看到一排高杆
    for _si in range(2):
        for _try in range(14):
            _sx = _cx + _veg_rng.uniform(-_radius, _radius)
            _sy = _cy + _veg_rng.uniform(-_radius, _radius)
            _sz = _veg_ok(_sx, _sy, margin=200.0, max_slope=1.25)
            if _sz is None:
                continue
            vmf.create_ent(
                "prop_static",
                model=_TREE_SMALL[_veg_rng.randrange(len(_TREE_SMALL))],
                origin=f"{_sx:.1f} {_sy:.1f} {_sz - 5:.1f}",
                angles=f"0 {_veg_rng.uniform(0, 360):.1f} 0",
                modelscale=f"{_veg_rng.uniform(0.52, 0.88):.2f}",
                solid="0",
            )
            break
    # 低层地被：草和柏树膝根，贴近地面，给树簇一个“脚”
    for _gi in range(_veg_rng.randint(7, 10)):
        _gx = _cx + _veg_rng.uniform(-_radius * 1.25, _radius * 1.25)
        _gy = _cy + _veg_rng.uniform(-_radius * 1.25, _radius * 1.25)
        _gz = _veg_ok(_gx, _gy, margin=160.0, max_slope=0.95)
        if _gz is None:
            continue
        _gmodels = _GROUND_GRASS if _veg_rng.random() < 0.72 else _GROUND_KNEES
        vmf.create_ent(
            "prop_static",
            model=_gmodels[_veg_rng.randrange(len(_gmodels))],
            origin=f"{_gx:.1f} {_gy:.1f} {_gz - 2:.1f}",
            angles=f"0 {_veg_rng.uniform(0, 360):.1f} 0",
            modelscale=f"{_veg_rng.uniform(0.62, 1.12):.2f}",
            solid="0",
        )
    # 倒木只给约三分之一树簇，避免每个簇都出现同一条横木
    if _veg_rng.random() < 0.34:
        _dx = _cx + _veg_rng.uniform(-_radius, _radius)
        _dy = _cy + _veg_rng.uniform(-_radius, _radius)
        _dz = _veg_ok(_dx, _dy, margin=220.0, max_slope=1.2)
        if _dz is not None:
            vmf.create_ent(
                "prop_static",
                model=_DEADFALL[_veg_rng.randrange(len(_DEADFALL))],
                origin=f"{_dx:.1f} {_dy:.1f} {_dz - 3:.1f}",
                angles=f"0 {_veg_rng.uniform(0, 360):.1f} 0",
                modelscale=f"{_veg_rng.uniform(0.72, 1.05):.2f}",
                solid="0",
            )

# 台缘草：放在平台顶面靠边的一圈，而不是放到台缘外的低坡上；
# 之前在 x=2132 那圈草被地形开口带到了 800~950 的高度，从平台根本看不见。
# 现在统一压在 z=1502、离边缘 10~12，solid=0，不占 NAV 也不挡实走中线。
_EDGE_GRASS_ROWS = [
    # (x0, y0, x1, y1, count, z)
    (2160, 3940, 2160, 4240, 7, 1502),   # 山顶西缘（避开安全屋）
    (2160, 5320, 2160, 5920, 10, 1502),  # 山脊西缘
    (4550, 3940, 4550, 4860, 10, 1502),  # turn5 东缘
    (2250, 3912, 4250, 3912, 10, 1502),  # leg6 南缘
    (950, 4868, 4250, 4868, 10, 1502),   # leg7 北缘
]
for _ex0, _ey0, _ex1, _ey1, _en, _ez in _EDGE_GRASS_ROWS:
    for _ei in range(_en):
        _t = (_ei + 0.5) / _en
        if _ex0 == _ex1:
            _ex = _ex0 + _veg_rng.uniform(-6, 6)
            _ey = _ey0 + (_ey1 - _ey0) * _t + _veg_rng.uniform(-18, 18)
        else:
            _ex = _ex0 + (_ex1 - _ex0) * _t + _veg_rng.uniform(-18, 18)
            _ey = _ey0 + _veg_rng.uniform(-6, 6)
        vmf.create_ent(
            "prop_static",
            model="models/props_foliage/swamp_grass01.mdl",
            origin=f"{_ex:.1f} {_ey:.1f} {_ez:.1f}",
            angles=f"0 {_veg_rng.uniform(0, 360):.1f} 0",
            modelscale=f"{_veg_rng.uniform(0.45, 0.78):.2f}",
            solid="0",
        )

# 台缘树：在几个高台外角种几棵小枯树，让 Platform 边不再只有草和沙袋。
# 树根压在平台顶面，props 不碰撞，坐标都在路中线 120 以外。
_EDGE_TREES = [
    (4540, 3970, 1500, "models/props_foliage/swamp_cypress_dry02.mdl", 0.68),
    (4540, 4800, 1500, "models/props_foliage/old_tree01.mdl", 0.65),
]
for _tx, _ty, _tz, _tmodel, _tscale in _EDGE_TREES:
    vmf.create_ent(
        "prop_static",
        model=_tmodel,
        origin=f"{_tx} {_ty} {_tz}",
        angles=f"0 {_veg_rng.uniform(0, 360):.1f} 0",
        modelscale=f"{_tscale:.2f}",
        solid="0",
    )

# ---------------------------------------------------------------------------
# 6.6) 远景主景树：把整棵大树/树簇压到平台外的下坡，只让树冠露出台缘。
# 这些不是地板上的树，而是从山谷里长上来的“大树冠”，用来补天空轮廓。
# 全部放在平台外 200~300 的坡面，solid=0，不参与碰撞。
# ---------------------------------------------------------------------------
_HERO_SLOPE_TREES = [
    # (x, y, model, scale)
    (1950, 4050, "models/props_foliage/swamp_cypress_large01.mdl", 0.90),   # 山顶西坡（偏北，留出中路）
    (5000, 4400, "models/props_foliage/swamp_cypress_large01.mdl", 1.05),   # turn5 东坡
]
for _hx, _hy, _hmodel, _hscale in _HERO_SLOPE_TREES:
    _hz, _hdx, _hdy = terrain_sample(_hx, _hy)
    if _hz < 100.0 or abs(_hdx) > 1.6 or abs(_hdy) > 1.6:
        continue
    vmf.create_ent(
        "prop_dynamic",
        model=_hmodel,
        origin=f"{_hx} {_hy} {_hz - 6.0:.1f}",
        angles=f"0 {_veg_rng.uniform(0, 360):.1f} 0",
        modelscale=f"{_hscale:.2f}",
        solid="0",
    )

# ---------------------------------------------------------------------------
# 6.7) 台缘蕨类和草垫：高草带里夹一层低矮蕨类/草垫，近景不再只有一种草。
# 全部压在平台顶面，位置避开放置主景树的机位正前方。
# ---------------------------------------------------------------------------
_PATH_SIDE_TREES = []
for _gx in range(620, 5520, 160):
    for _gy in range(700, 6000, 160):
        _pi = path_info(_gx, _gy, margin=340.0)
        if _pi is None:
            continue
        _d, _pz = _pi
        if not (230.0 <= _d <= 330.0):
            continue
        _gz, _gdx, _gdy = terrain_sample(_gx, _gy)
        if _gz < 80.0 or abs(_gdx) > 1.25 or abs(_gdy) > 1.25:
            continue
        if _gz + 260.0 < _pz + 40.0:
            continue
        if any((_gx - _q[0]) ** 2 + (_gy - _q[1]) ** 2 < 105.0 ** 2
               for _q in _PATH_SIDE_TREES):
            continue
        if _veg_rng.random() > 0.52:
            continue
        _PATH_SIDE_TREES.append((_gx, _gy, _gz))
        vmf.create_ent(
            "prop_static",
            model=_TREE_SMALL[_veg_rng.randrange(len(_TREE_SMALL))],
            origin=f"{_gx} {_gy} {_gz - 5:.1f}",
            angles=f"0 {_veg_rng.uniform(0, 360):.1f} 0",
            modelscale=f"{_veg_rng.uniform(0.62, 1.02):.2f}",
            solid="0",
        )
        if len(_PATH_SIDE_TREES) >= 34:
            break
    if len(_PATH_SIDE_TREES) >= 34:
        break

# 低段两侧的远景枯树：只补天空轮廓，树根落在坡面上，离路肩 240 以上。
# 这些比台缘小树更远、更暗，专门给 turn2/turn4 的“空白左上方”加层次。
_FAR_SWITCHBACK_TREES = [
    # turn2 西侧远景
    (470, 2520, "models/props_foliage/old_tree01.mdl", 0.55),
    (500, 2640, "models/props_foliage/swamp_cypress_dry02.mdl", 0.50),
    (520, 2760, "models/props_foliage/swamp_cypress_dry01.mdl", 0.48),
    # turn4 西侧远景
    (480, 4100, "models/props_foliage/old_tree01.mdl", 0.55),
    (520, 4250, "models/props_foliage/swamp_cypress_dry02.mdl", 0.50),
    (550, 4400, "models/props_foliage/swamp_cypress_dry01.mdl", 0.48),
]
for _fx, _fy, _fmodel, _fscale in _FAR_SWITCHBACK_TREES:
    _fz, _fdx, _fdy = terrain_sample(_fx, _fy)
    _fpi = path_info(_fx, _fy, margin=220.0)
    if _fpi is not None and _fpi[0] < 220.0:
        continue
    if _fz < 80.0 or abs(_fdx) > 1.35 or abs(_fdy) > 1.35:
        continue
    vmf.create_ent(
        "prop_dynamic",
        model=_fmodel,
        origin=f"{_fx} {_fy} {_fz - 4:.1f}",
        angles=f"0 {_veg_rng.uniform(0, 360):.1f} 0",
        modelscale=f"{_fscale:.2f}",
        solid="0",
    )

# ---------------------------------------------------------------------------
# 6.9) 台缘蕨类和草垫：高草带里夹一层低矮蕨类/草垫，近景不再只有一种草。
# 全部压在平台顶面，位置避开放置主景树的机位正前方。
# ---------------------------------------------------------------------------
_EDGE_FERNS = [
    (2170, 3975), (2170, 4090), (2170, 4170), (2170, 4300), (2170, 4410),
    (2170, 5380), (2170, 5560), (2170, 5820), (2170, 5940),
    (4555, 4030), (4555, 4200), (4555, 4420), (4555, 4560), (4555, 4740), (4555, 4850),
    (2300, 3925), (3000, 3925), (3800, 3925),
    (1200, 4882), (2100, 4882), (3200, 4882), (4200, 4882),
]
for _fx, _fy in _EDGE_FERNS:
    vmf.create_ent(
        "prop_static",
        model="models/props_foliage/urban_fern01.mdl",
        origin=f"{_fx} {_fy} 1502",
        angles=f"0 {_veg_rng.uniform(0, 360):.1f} 0",
        modelscale=f"{_veg_rng.uniform(0.62, 1.02):.2f}",
        solid="0",
    )

_EDGE_GRASS_MATS = [
    (2180, 4010, 0.92), (2180, 4300, 0.85),
    (2180, 4160, 0.88), (2180, 4410, 0.82),
    (4555, 4200, 0.90), (4555, 4580, 0.85),
    (4555, 4300, 0.88), (4555, 4780, 0.82),
    (2400, 3930, 1.00), (3600, 3930, 0.95),
    (1500, 4885, 0.95), (3500, 4885, 1.00),
]
for _mx, _my, _ms in _EDGE_GRASS_MATS:
    vmf.create_ent(
        "prop_static",
        model="models/props_foliage/swamp_cypress_large_grnd_grass01.mdl",
        origin=f"{_mx} {_my} 1501",
        angles=f"0 {_veg_rng.uniform(0, 360):.1f} 0",
        modelscale=f"{_ms:.2f}",
        solid="0",
    )

# 低段树根周围的草垫：让 turn2/turn4 的树不是“光秃秃插在路边”，
# 同时给路肩一条绿边。z 比路面高 1，solid=0。
_LOW_EDGE_MATS = [
    (735, 2090, 601, 0.72), (735, 2280, 601, 0.68),
    (985, 2280, 601, 0.66), (985, 2345, 601, 0.62),
    (740, 3700, 1201, 0.72), (740, 3890, 1201, 0.68),
    (1030, 3790, 1201, 0.66), (1030, 3865, 1201, 0.62),
]
for _mx, _my, _mz, _ms in _LOW_EDGE_MATS:
    vmf.create_ent(
        "prop_dynamic",
        model="models/props_foliage/swamp_cypress_large_grnd_grass01.mdl",
        origin=f"{_mx} {_my} {_mz}",
        angles=f"0 {_veg_rng.uniform(0, 360):.1f} 0",
        modelscale=f"{_ms:.2f}",
        solid="0",
    )

# 低段路肩的断树桩：低矮、无横枝，只给路缘一个深色竖向节奏点。
_LOW_EDGE_STUMPS = [
    (735, 2050, 600, 0.72), (735, 2300, 600, 0.66),
    (990, 2310, 600, 0.68), (1035, 3830, 1200, 0.68),
    (740, 3660, 1200, 0.72), (740, 3900, 1200, 0.66),
]
for _stx, _sty, _stz, _sts in _LOW_EDGE_STUMPS:
    vmf.create_ent(
        "prop_dynamic",
        model="models/props_foliage/swamp_cypress_stump01.mdl",
        origin=f"{_stx} {_sty} {_stz}",
        angles=f"0 {_veg_rng.uniform(0, 360):.1f} 0",
        modelscale=f"{_sts:.2f}",
        solid="0",
    )

# 台缘老树桩，补一点“曾经有树”的细节；矮到不会挡视野。
_EDGE_STUMPS = [
    (2173, 4030, 1500, 0.82),
    (2173, 5440, 1500, 0.76),
    (4552, 4680, 1500, 0.80),
]
for _stx, _sty, _stz, _sts in _EDGE_STUMPS:
    vmf.create_ent(
        "prop_static",
        model="models/props_foliage/swamp_cypress_stump01.mdl",
        origin=f"{_stx} {_sty} {_stz}",
        angles=f"0 {_veg_rng.uniform(0, 360):.1f} 0",
        modelscale=f"{_sts:.2f}",
        solid="0",
    )

# turn2/turn4 的“废弃营地”小道具：工具桶、塑料箱、备用金属桶。
# 固定坐标 + 固定角度，故意不碰全局 RNG，不再洗牌已经确认的行道树。
_LOW_CAMP_PROPS = [
    ("models/props_interiors/bucket_tools02.mdl", 835, 2110, 610, 0.90, 25),
    ("models/props_junk/plasticcrate01a.mdl", 860, 2160, 610, 0.80, 10),
    # v76：turn4 这只金属桶在夜景里反光偏白，换成暗色油漆桶，保留营地感。
    ("models/props_debris/paintbucket01.mdl", 880, 3740, 1210, 1.00, 15),
    ("models/props_junk/plasticcrate01a.mdl", 865, 3800, 1210, 0.80, -18),
]
for _cm, _cx, _cy, _cz, _cs, _ca in _LOW_CAMP_PROPS:
    vmf.create_ent(
        "prop_dynamic",
        model=_cm,
        origin=f"{_cx} {_cy} {_cz}",
        angles=f"0 {_ca} 0",
        modelscale=f"{_cs:.2f}",
        solid="0",
    )

# 山脊西缘的“哨兵树桩”：山脊外侧地形被开口压到 z≈180，
# 从谷底种大树只会被台缘挡住；这次改用台面上的矮树桩做轮廓，不再踩旧坑。
# v67：v66 的两个树桩在 y=5720/5860，从 ridge_from_path（y=5560）看已经在 90° FOV 外，
# 所以不是模型丢了，是落点偏北。这里只保留两棵新矮桩，收在 y=5520/5620 的镜头带内；
# 老台缘桩 (2173,5440) 保留，三者高矮、朝向都不同，避免排成“栅栏”。
# 全部 solid=0，不碰 NAV；scale 降下来，避免近距离树桩切掉画面顶部。
_RIDGE_EDGE_STUMPS = [
    (2160, 5520, 1500, 0.58),
    (2160, 5620, 1500, 0.68),
]
for _ri, (_rsx, _rsy, _rsz, _rss) in enumerate(_RIDGE_EDGE_STUMPS):
    vmf.create_ent(
        "prop_dynamic",
        model="models/props_foliage/swamp_cypress_stump01.mdl",
        origin=f"{_rsx} {_rsy} {_rsz}",
        angles=f"0 {18 + _ri * 46} 0",
        modelscale=f"{_rss:.2f}",
        solid="0",
    )

# v68 连接处：在路缘、平台边和建筑门槛铺原版 dirt/gravel 贴花，
# 用透明边缘把“路面/草地/墙体”的硬切线打散。贴花无碰撞、不参与 nav；
# 原点比路面高 2，避免和路面共面闪烁。只选实拍可见的几处，不铺满全图。
_EDGE_DECALS = [
    # turn2 西缘：低段转角平台，玩家从 leg2 下来第一眼看到的左路肩
    ("decals/dirt/dirt3", 720, 1820, 602),
    ("decals/portgravel001", 715, 2060, 602),
    ("decals/dirt/dirt2", 725, 2300, 602),
    # turn4 东缘：低段第二处平台，深色路缘和下方岩壁的接缝
    ("decals/dirt/dirt3", 1025, 3260, 1202),
    ("decals/portgravel001", 1028, 3500, 1202),
    ("decals/dirt/dirt4", 1022, 3760, 1202),
    # 山顶安全屋门口/南墙基脚：让建筑和山顶路面的硬接缝有一层脏迹
    ("decals/dirt/dirt2", 2410, 4240, 1502),
    ("decals/dirt/dirt3", 2710, 4240, 1502),
    ("decals/dirt/dirt2", 2560, 4250, 1502),
]
for _dt, _dx, _dy, _dz in _EDGE_DECALS:
    vmf.create_ent(
        "infodecal",
        texture=_dt,
        origin=f"{_dx} {_dy} {_dz}",
    )

# v69 连接处（结构层）：给山顶安全屋加一圈 8 宽、12 高的混凝土基脚，
# 让建筑墙根从“直接切断路面”变成“落在基座上”；门口 x2490..2630 留空，
# 不改变门洞净宽。基脚在院坪外缘，仍走原路面高度，不做额外碰撞墙。
_SUMMIT_PLINTH_Z = SUMMIT_Z + 12
box((2272, 4252, SUMMIT_Z), (2280, 4588, _SUMMIT_PLINTH_Z), CONCRETE, RSM, RLM)   # 西
box((2820, 4252, SUMMIT_Z), (2828, 4588, _SUMMIT_PLINTH_Z), CONCRETE, RSM, RLM)   # 东
box((2272, 4580, SUMMIT_Z), (2828, 4588, _SUMMIT_PLINTH_Z), CONCRETE, RSM, RLM)   # 北
box((2272, 4252, SUMMIT_Z), (2490, 4260, _SUMMIT_PLINTH_Z), CONCRETE, RSM, RLM)   # 南左
box((2630, 4252, SUMMIT_Z), (2828, 4260, _SUMMIT_PLINTH_Z), CONCRETE, RSM, RLM)   # 南右

# v74 安全屋基座交界：只在基脚外侧补固定矮草，不压门口、不碰基脚实体。
# 所有坐标和角度固定，不调用 _veg_rng，避免再次重排既有行道树。
_SUMMIT_BASE_TUFTS = [
    # 西侧
    ("models/props_foliage/swamp_grass01.mdl", 2264, 4310, SUMMIT_Z, 0.42, 20),
    ("models/props_foliage/urban_fern01.mdl", 2264, 4440, SUMMIT_Z, 0.38, 108),
    ("models/props_foliage/swamp_grass01.mdl", 2264, 4550, SUMMIT_Z, 0.40, 296),
    # 东侧
    ("models/props_foliage/swamp_grass01.mdl", 2835, 4310, SUMMIT_Z, 0.40, 88),
    ("models/props_foliage/urban_fern01.mdl", 2835, 4440, SUMMIT_Z, 0.36, 214),
    ("models/props_foliage/swamp_grass01.mdl", 2835, 4550, SUMMIT_Z, 0.42, 344),
    # 北侧
    ("models/props_foliage/swamp_grass01.mdl", 2350, 4596, SUMMIT_Z, 0.40, 12),
    ("models/props_foliage/urban_fern01.mdl", 2600, 4596, SUMMIT_Z, 0.36, 64),
    ("models/props_foliage/swamp_grass01.mdl", 2780, 4596, SUMMIT_Z, 0.38, 318),
    # 南侧两翼，门口 x2490..2630 保持空
    ("models/props_foliage/swamp_grass01.mdl", 2320, 4246, SUMMIT_Z, 0.40, 40),
    ("models/props_foliage/swamp_grass01.mdl", 2760, 4246, SUMMIT_Z, 0.38, 150),
]
for _bm, _bx, _by, _bz, _bs, _ba in _SUMMIT_BASE_TUFTS:
    vmf.create_ent(
        "prop_dynamic", model=_bm, origin=f"{_bx} {_by} {_bz}",
        angles=f"0 {_ba} 0", modelscale=f"{_bs:.2f}", solid="0",
    )


# v69 连接处（路面层）：turn2/turn4 靠镜头的外侧路缘加 12 宽、1 高的
# 草碎石肩带，把“纯路面 / 纯草地”的刀切线换成一条窄过渡带。
# 只抬 1 单位，低于 nav 台阶阈值；不新增实体、不改路面走廊宽度。
# v71：把整条肩带改成四条“泥土舌”，从路面向台缘缓缓抬起 1 单位。
# 用 wedge_x 让内侧与路面齐平，不再出现一条 1 高的直边；外侧仍接到台缘。
# 每段的宽度和 y 起止都不同，中间留缺口给草簇，避免又读成一条长路缘。
def _shoulder_out_slope(x0, x1, y0, y1, z0, z1):
    # v77：台缘外侧的低反光泥土坡脚。内侧与路面同高，外侧只落 20~30，
    # 底厚 1，避免坡脚从台缘下方再露出一块挡土墙。
    wedge_x(x0, x1, y0, y1, z0, z1, FLOOR, thickness=1,
            smooth=RSM, lightmap=RLM, side_mat=FLOOR)

def _shoulder_tongue(x0, x1, y0, y1, z):
    # v73：台缘外唇从 1 高降到 0.3 高。内侧仍与路面齐平，
    # 不靠一道竖直挡边来读成路肩；底厚同步收到 0.3，避免外缘悬空。
    wedge_x(x0, x1, y0, y1, z, z + 0.3, FLOOR, thickness=0.3,
            smooth=RSM, lightmap=RLM, side_mat=FLOOR)

# turn2 东缘：每条舌再拆前后两段，内缘 x 前后错开
_shoulder_tongue(960, 1000, 1540, 1640, 600)
_shoulder_tongue(966, 1000, 1640, 1720, 600)
_shoulder_tongue(970, 1000, 1770, 1850, 600)
_shoulder_tongue(976, 1000, 1850, 1940, 600)
_shoulder_tongue(955, 1000, 1990, 2070, 600)
_shoulder_tongue(962, 1000, 2070, 2170, 600)
_shoulder_tongue(968, 1000, 2210, 2290, 600)
_shoulder_tongue(974, 1000, 2290, 2390, 600)
# turn4 东缘：前后两段错位，避免长直内缘
_shoulder_tongue(996, 1040, 3140, 3230, 1200)
_shoulder_tongue(1002, 1040, 3230, 3320, 1200)
_shoulder_tongue(1008, 1040, 3380, 3460, 1200)
_shoulder_tongue(1002, 1040, 3460, 3550, 1200)
_shoulder_tongue(990, 1040, 3610, 3700, 1200)
_shoulder_tongue(1000, 1040, 3700, 3790, 1200)
_shoulder_tongue(1002, 1040, 3850, 3920, 1200)
_shoulder_tongue(1008, 1040, 3920, 3990, 1200)
# v77：台缘外侧改成低反光泥土坡脚；每段宽度/落差不同，不再是一条直边。
_shoulder_out_slope(1000, 1040, 1540, 1700, 600, 580)
_shoulder_out_slope(1000, 1050, 1700, 1880, 600, 575)
_shoulder_out_slope(1000, 1035, 1880, 2070, 600, 582)
_shoulder_out_slope(1000, 1045, 2070, 2240, 600, 578)
_shoulder_out_slope(1000, 1055, 2240, 2390, 600, 572)
_shoulder_out_slope(1040, 1075, 3140, 3300, 1200, 1182)
_shoulder_out_slope(1040, 1085, 3300, 3480, 1200, 1176)
_shoulder_out_slope(1040, 1070, 3480, 3660, 1200, 1185)
_shoulder_out_slope(1040, 1080, 3660, 3840, 1200, 1180)
_shoulder_out_slope(1040, 1090, 3840, 3990, 1200, 1174)


# v70 肩带草簇：只种在刚拆分的土肩上，固定模型 + 固定角度，
# 不调用 _veg_rng，避免又重排已经调好的行道树。
_SHOULDER_TUFTS = [
    # turn2：缺口三丛 + 舌面内侧两丛
    ("models/props_foliage/swamp_grass01.mdl", 988, 1735, 600.3, 0.58, 18),
    ("models/props_foliage/urban_fern01.mdl", 994, 1955, 600.3, 0.48, 104),
    ("models/props_foliage/swamp_grass01.mdl", 984, 2180, 600.3, 0.54, 212),
    ("models/props_foliage/urban_fern01.mdl", 965, 2070, 600.3, 0.44, 50),
    # turn2 外唇：矮草压住最后一条 0.3 高边
    ("models/props_foliage/swamp_grass01.mdl", 998, 1810, 600.3, 0.42, 300),
    ("models/props_foliage/swamp_grass01.mdl", 998, 2250, 600.3, 0.38, 77),
    # turn4：缺口和舌面
    ("models/props_foliage/swamp_grass01.mdl", 1000, 3340, 1200.3, 0.56, 24),
    ("models/props_foliage/urban_fern01.mdl", 1004, 3570, 1200.3, 0.46, 133),
    ("models/props_foliage/swamp_grass01.mdl", 998, 3810, 1200.3, 0.52, 265),
    ("models/props_foliage/urban_fern01.mdl", 1006, 3460, 1200.3, 0.42, 80),
    # turn4 外唇：靠台缘的低草
    ("models/props_foliage/swamp_grass01.mdl", 1038, 3250, 1200.3, 0.40, 190),
    ("models/props_foliage/swamp_grass01.mdl", 1038, 3700, 1200.3, 0.36, 12),
    ("models/props_foliage/swamp_grass01.mdl", 1038, 3950, 1200.3, 0.40, 250),
]
for _tm, _tx, _ty, _tz, _ts, _ta in _SHOULDER_TUFTS:
    vmf.create_ent(
        "prop_dynamic", model=_tm, origin=f"{_tx} {_ty} {_tz}",
        angles=f"0 {_ta} 0", modelscale=f"{_ts:.2f}", solid="0",
    )

# 低段转角平台的路缘草：turn2/turn4 的路肩之前只有裸路，补几丛矮草和蕨，
# 让玩家走到中段时路边也有近景。坐标落在平台内缘，props 不碰撞。
# v59 把点位从靠近相机的 x=1002 移到更远的 x=755，确保它们进入 turn2/turn4 的镜头。
_LOW_EDGE_PLANTS = [
    (755, 2150, 601), (755, 2240, 601), (755, 2335, 601),
    (995, 2265, 601), (995, 2340, 601),
    (760, 3640, 1201), (760, 3755, 1201), (760, 3885, 1201),
    (1035, 3775, 1201), (1035, 3860, 1201),
]
for _lx, _ly, _lz in _LOW_EDGE_PLANTS:
    _lm = "models/props_foliage/urban_fern01.mdl" if _veg_rng.random() < 0.72 else "models/props_foliage/swamp_grass01.mdl"
    vmf.create_ent(
        "prop_dynamic",
        model=_lm,
        origin=f"{_lx} {_ly} {_lz}",
        angles=f"0 {_veg_rng.uniform(0, 360):.1f} 0",
        modelscale=f"{_veg_rng.uniform(0.82, 1.16):.2f}",
        solid="0",
    )

# 夜间萤火点：用很小的暖色 glow sprite 贴在草缘和树根附近，
# 不碰撞、不进 NAV，只给夜景加一点有温度的视觉焦点。
_FIREFLY_SPOTS = [
    (2170, 4050, 1600), (2170, 4250, 1610), (2350, 3935, 1605),
    (2650, 3925, 1610), (2900, 4010, 1615), (3000, 4200, 1620),
    (4555, 4120, 1610), (4555, 4380, 1610), (4555, 4680, 1620),
    (4555, 4850, 1615), (2400, 4890, 1615), (3500, 4890, 1610),
    (2170, 5480, 1550), (2170, 5720, 1555), (2170, 5900, 1550),
]
for _ffx, _ffy, _ffz in _FIREFLY_SPOTS:
    vmf.create_ent(
        "env_sprite",
        model="sprites/glow01.vmt",
        origin=f"{_ffx} {_ffy} {_ffz}",
        scale=f"{_veg_rng.uniform(0.10, 0.20):.2f}",
        rendermode="9",
        rendercolor=f"255 {_veg_rng.randint(200, 235)} {_veg_rng.randint(100, 150)}",
        renderamt=f"{_veg_rng.randint(90, 150)}",
        framerate="0",
    )

# 两盏低强度“环境彩光”：不改变路线，只给山顶右墙和 turn5 红树补冷暖层次。
vmf.create_ent("light", origin="2860 4300 1640",
               _light="145 180 235 180", _distance="520")

# 山顶东缘/山脊东缘草带：用独立 RNG，避免像前面那样改变全局随机序列，
# 把已经调好的行道树布局重新洗牌。草仍然压在台面 z=1502，solid=0。
_EXTRA_EDGE_GRASS_ROWS = [
    (2915, 3945, 2915, 4540, 9, 1502),   # 山顶东缘
    (2915, 5340, 2915, 5940, 9, 1502),   # 山脊东缘
]
_extra_grass_rng = random.Random(SEED ^ 0x2E17)
for _ex0, _ey0, _ex1, _ey1, _en, _ez in _EXTRA_EDGE_GRASS_ROWS:
    for _ei in range(_en):
        _t = (_ei + 0.5) / _en
        if _ex0 == _ex1:
            _ex = _ex0 + _extra_grass_rng.uniform(-6, 6)
            _ey = _ey0 + (_ey1 - _ey0) * _t + _extra_grass_rng.uniform(-16, 16)
        else:
            _ex = _ex0 + (_ex1 - _ex0) * _t + _extra_grass_rng.uniform(-16, 16)
            _ey = _ey0 + _extra_grass_rng.uniform(-6, 6)
        vmf.create_ent(
            "prop_static",
            model="models/props_foliage/swamp_grass01.mdl",
            origin=f"{_ex:.1f} {_ey:.1f} {_ez:.1f}",
            angles=f"0 {_extra_grass_rng.uniform(0, 360):.1f} 0",
            modelscale=f"{_extra_grass_rng.uniform(0.45, 0.78):.2f}",
            solid="0",
        )

# 山顶正面只保留枯树；不再放空心 swamp_rock。
_SUMMIT_TREE_SPOTS = [(3050, 4100, 1520.3), (3160, 4070, 1639.2)]
_summit_rng = random.Random(SEED ^ 0x7E57)
for i, (x, y, z) in enumerate(_SUMMIT_TREE_SPOTS):
    vmf.create_ent(
        "prop_dynamic",
        model=_TREE_MODELS[i % len(_TREE_MODELS)],
        origin=f"{x} {y} {z}",
        angles=f"0 {_summit_rng.uniform(0, 360):.1f} 0",
        modelscale=f"{_summit_rng.uniform(0.85, 1.05):.2f}",
        solid="0",
    )

# v7 山顶构图：四角加大号露岩，坡肩补枯树；全部 prop_dynamic + solid=0，
# 只改变轮廓，不改变 NAV 可行走面。坐标都放在盘山道/安全屋净空之外。
# v7 山顶大石组也撤掉：同样使用空心 swamp_rock，近景是石碗。
_V7_TREE_SPOTS = [
    (2080, 4140), (2090, 4360),
    (3020, 4150), (3030, 4360),
]
for i, (x, y) in enumerate(_V7_TREE_SPOTS):
    z = terrain_height(x, y) - 2
    vmf.create_ent(
        "prop_dynamic",
        model=_TREE_MODELS[(i + 1) % len(_TREE_MODELS)],
        origin=f"{x} {y} {z:.1f}",
        angles=f"0 {_summit_rng.uniform(0, 360):.1f} 0",
        modelscale=f"{_summit_rng.uniform(0.75, 0.95):.2f}",
        solid="0",
    )

# 山顶门前的 12 个 swamp_rock 低模石堆撤掉：它们对称堵在门前，
# 近看是一排大石球，既压路线又破坏门廊视野。
# 只清理山顶门前那 12 块对称石堆（x/y 都落在山顶平台范围）。
# 不能全局删 swamp_rock：那样会把 turn1 岩峰基座的苔石和碎石一起删掉，
# v18 就是因为这条全局过滤，BSP 里实际没有任何 turn1 石组。
for _e in list(vmf.entities):
    if _e['classname'] != 'prop_dynamic' or 'swamp_rock' not in str(_e.get('model', '')):
        continue
    try:
        _ox, _oy, _oz = [float(_v) for _v in _e['origin'].split()]
    except (KeyError, ValueError):
        continue
    if 2000 <= _ox <= 3100 and 3950 <= _oy <= 4600:
        vmf.remove_ent(_e)

# -----------------------------------------------------------------───────────
# 7) 感染者刷点（山顶/转角/山脚）
# -----------------------------------------------------------------───────────
for i, (x, y, z) in enumerate([
    (2410, 650, 8), (4450, 1250, 308), (850, 2050, 608),
    (4450, 2950, 908), (850, 3650, 1208), (2240, 4160, 1508),
]):
    vmf.create_ent("info_zombie_spawn", targetname=f"maze_zombie_{i}",
                   origin=f"{x} {y} {z}", angles="0 0 0", population="default")

if BOSS_ON:
    vmf.create_ent("info_zombie_spawn", targetname="maze_tank_spawn",
                   origin="2860 4200 1508", angles="0 180 0", population="tank")
    vmf.create_ent("info_zombie_spawn", targetname="maze_witch_spawn",
                   origin="900 3600 1220", angles="0 0 0", population="witch")

# -----------------------------------------------------------------───────────
# 8) 导出 route.json：给自动走图脚本读，不再硬编码坐标
# -----------------------------------------------------------------───────────
route = {
    "map": MAP_BASE,
    "kind": "ascent",
    "seed": SEED,
    "size": {"PATCH": PATCH, "NP": NP, "W": W, "PEAK": PEAK},
    "spawn": {"x": SPAWN_X, "y": SPAWN_Y, "z": 32, "yaw": 90},
    "paths": [dict(p) for p in PATHS],
    "turns": [
        {"name": "turn1", "x": 4250, "y": 1100, "z": 300},
        {"name": "turn2", "x": 850, "y": 1900, "z": 600},
        {"name": "turn3", "x": 4250, "y": 2800, "z": 900},
        {"name": "turn4", "x": 850, "y": 3500, "z": 1200},
    ],
    "gascans": [{"x": gx, "y": gy, "z": gz} for gx, gy, gz in GASCAN_SPOTS],
    "generators": [{"x": gx, "y": _GEN_Y, "z": SUMMIT_Z} for gx in _GEN_X],
    "exit": {"x0": 2320, "x1": 2800, "y0": 4480, "y1": 4530, "z": SUMMIT_Z},
    "summit": {"x": 2560, "y": 4400, "z": SUMMIT_Z},
    "terrain": {"type": "displacement", "power": 3, "patches": NP * NP,
                "baseZ": DISP_BASE, "minZ": DISP_BASE,
                "maxZ": round(max(
                    terrain_height(pi * PATCH + c * PATCH / 8.0,
                                   pj * PATCH + r * PATCH / 8.0)
                    for pj in range(NP) for pi in range(NP)
                    for r in range(9) for c in range(9)
                ), 1)},
}
with open(OUT / f"{MAP_BASE}.route.json", "w", encoding="utf8") as f:
    json.dump(route, f, ensure_ascii=False, indent=1)

vmf.export(open(OUT / f"{MAP_BASE}.vmf", "w", encoding="utf8"))
print(f"written maps/{MAP_BASE}.vmf  PATCH={PATCH} NP={NP} W={W} PEAK={PEAK} seed={SEED}")

# -----------------------------------------------------------------───────────
# 9) 编译：vbsp 建 displacement / NAV 基础，vrad -fast 出光照
# -----------------------------------------------------------------───────────
if COMPILE:
    log_path = OUT / f"{MAP_BASE}.log"
    with open(log_path, "w", encoding="utf8") as log:
        for exe, args in [
            ("vbsp", [str(BIN / "vbsp.exe"), "-game", str(L4D2), f"{MAP_BASE}.vmf"]),
            ("vrad", [str(BIN / "vrad.exe"), "-final", "-both", "-game", str(L4D2),
                      f"{MAP_BASE}.bsp"]),
        ]:
            log.write(f"\n=== {exe} ===\n")
            log.flush()
            p = subprocess.run(args, cwd=OUT, stdout=log, stderr=subprocess.STDOUT, text=True)
            if p.returncode != 0:
                raise SystemExit(f"{exe} 失败，日志：{log_path}")
    print(f"compiled maps/{MAP_BASE}.bsp")
else:
    print(f"[skip compile] maps/{MAP_BASE}.vmf")














