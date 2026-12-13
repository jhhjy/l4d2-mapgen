# -*- coding: utf-8 -*-
"""
r517_veg_writer.py —— B 腿资产批 1：九变体植被程序化生成器（纯 Python，无 Blender 插件）

覆盖：草簇 3 / 灌木 3 / 树 3（树含 LOD1）。
硬约束：
- LOD0 面数：草簇 ≤120、灌木 ≤300、树 ≤600；树 LOD1 ≤150；
- 全部 cutout（VMT $alphatest 1，不用 $translucent）；
- 同族共享一套贴图（草 3 个共用、灌 3 个共用、树 3 个共用）；
- 确定性随机扰动：同 seed 可复现（Random(seed)）；
- 树三变体枝干走向实质不同（轮生 / 主干单侧 / 双分叉三种骨架）。

复用 r517_smd_writer 的 SMD/QC 文本与编译封装。
"""
from __future__ import annotations

import math
import shutil
from pathlib import Path

from PIL import Image, ImageDraw

import r517_smd_writer as W

# ---------------------------------------------------------------------------
# 路径常量
# ---------------------------------------------------------------------------
WS = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
# 交付区
DELIV_MDL = WS / "assets" / "models" / "vegetation"
DELIV_MAT = WS / "assets" / "materials" / "props_r517_veg"
# 游戏内编译/材质部署位置（studiomdl -game 指向 L4D_GAME）
GAME_MDL = W.L4D_GAME / "models" / "props_r517_veg"
GAME_MAT = W.L4D_GAME / "materials" / "models" / "props_r517_veg"
# D 盘重型临时区（SMD/QC/日志）
STAGING = Path(r"D:\r517_staging\veg")

# 面数预算（硬上限，生成后复核）
BUDGET = {"grass": 120, "shrub": 300, "tree_lod0": 600, "tree_lod1": 150}


# ---------------------------------------------------------------------------
# 几何基元
# ---------------------------------------------------------------------------
def _quad(p0, p1, p2, p3, nrm, uv0=(0.0, 0.0), uv1=(1.0, 0.0),
          uv2=(1.0, 1.0), uv3=(0.0, 1.0)) -> list[list[W.Vert]]:
    """把一个四角面拆成两个三角形，返回 [tri0, tri1]。"""
    v0 = W.Vert(pos=p0, uv=uv0, nrm=nrm)
    v1 = W.Vert(pos=p1, uv=uv1, nrm=nrm)
    v2 = W.Vert(pos=p2, uv=uv2, nrm=nrm)
    v3 = W.Vert(pos=p3, uv=uv3, nrm=nrm)
    return [[v0, v1, v2], [v0, v2, v3]]


def _branch_quads(p0, p1, r0, r1, sides=4):
    """
    两个点之间的一段圆台（树枝/树干），sides 边形截面。
    返回 quad 列表（每个 quad 再由上层拆三角）。
    """
    ax, ay, az = p0
    bx, by, bz = p1
    dx, dy, dz = bx - ax, by - ay, bz - az
    length = math.sqrt(dx * dx + dy * dy + dz * dz) or 1.0
    # 局部基：以 z 轴对齐方向，构造截面圆周
    # 方向单位向量
    ux, uy, uz = dx / length, dy / length, dz / length
    # 找一个与方向不平行的参考向量构造正交基
    ref = (0.0, 0.0, 1.0) if abs(uz) < 0.9 else (1.0, 0.0, 0.0)
    # 基向量 e1 = ref × dir
    e1x = ref[1] * uz - ref[2] * uy
    e1y = ref[2] * ux - ref[0] * uz
    e1z = ref[0] * uy - ref[1] * ux
    el = math.sqrt(e1x ** 2 + e1y ** 2 + e1z ** 2) or 1.0
    e1x, e1y, e1z = e1x / el, e1y / el, e1z / el
    # e2 = dir × e1
    e2x = uy * e1z - uz * e1y
    e2y = uz * e1x - ux * e1z
    e2z = ux * e1y - uy * e1x

    rings = []
    for (cx, cy, cz), r in ((p0, r0), (p1, r1)):
        ring = []
        for k in range(sides):
            a = 2.0 * math.pi * k / sides
            ox = e1x * math.cos(a) + e2x * math.sin(a)
            oy = e1y * math.cos(a) + e2y * math.sin(a)
            oz = e1z * math.cos(a) + e2z * math.sin(a)
            ring.append((cx + ox * r, cy + oy * r, cz + oz * r))
        rings.append(ring)
    quads = []
    for k in range(sides):
        k2 = (k + 1) % sides
        # 法线：径向（指向截面外），取两环中点的径向方向近似
        mx = (rings[0][k][0] + rings[1][k][0]) / 2 - (ax + bx) / 2
        my = (rings[0][k][1] + rings[1][k][1]) / 2 - (ay + by) / 2
        mz = (rings[0][k][2] + rings[1][k][2]) / 2 - (az + bz) / 2
        ml = math.sqrt(mx * mx + my * my + mz * mz) or 1.0
        nrm = (mx / ml, my / ml, mz / ml)
        quads.append((rings[0][k], rings[0][k2], rings[1][k2], rings[1][k], nrm))
    return quads


def _leaf_card(center, yaw, tilt, w, h, slot):
    """
    一张叶片卡片（quad，2 三角），绕 z 转 yaw、再绕横向轴倾 tilt。
    slot: (u0, v0, u1, v1) 共享贴图网格槽位。
    """
    cx, cy, cz = center
    # 卡片局部：在自身平面内以中心展开
    # 局部右向量（yaw 方向）
    rx, ry = math.cos(yaw), math.sin(yaw)
    # 局部上向量 z 方向，受 tilt 影响后向 yaw 反方向微微后仰
    upx, upy, upz = 0.0, 0.0, 1.0
    # 倾斜：上向量向 yaw 的垂直方向偏移
    px, py = -ry, rx  # yaw 的 90° 侧向量
    upx += px * math.sin(tilt) * 0.6
    upy += py * math.sin(tilt) * 0.6
    upz = math.cos(tilt)
    # 法线 = 右 × 上
    nx = ry * upz - upy * 0.0
    ny = upx * 0.0 - rx * upz
    nz = rx * upy - ry * upx
    nl = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
    nrm = (nx / nl, ny / nl, nz / nl)

    hw, hh = w / 2.0, h / 2.0
    p0 = (cx - rx * hw, cy - ry * hw, cz - upz * hh)
    p1 = (cx + rx * hw, cy + ry * hw, cz - upz * hh)
    p2 = (cx + rx * hw, cy + ry * hw, cz + upz * hh)
    p3 = (cx - rx * hw, cy - ry * hw, cz + upz * hh)
    u0, v0, u1, v1 = slot
    return _quad(p0, p1, p2, p3, nrm, (u0, v0), (u1, v0), (u1, v1), (u0, v1))


# ---------------------------------------------------------------------------
# 共享贴图槽位：128x128 分 4x4 网格
# ---------------------------------------------------------------------------
def _slot(index, grid=4):
    """把槽位序号映射到 [0,1] UV 矩形。"""
    col = index % grid
    row = index // grid
    cell = 1.0 / grid
    return (col * cell, 1.0 - (row + 1) * cell, (col + 1) * cell, 1.0 - row * cell)


# ---------------------------------------------------------------------------
# 草簇：10 片草叶，每片 1 quad（2 三角）= 20 三角
# ---------------------------------------------------------------------------
def gen_grass(seed: int) -> list[list[W.Vert]]:
    rng = W.make_rng(seed)
    tris: list[list[W.Vert]] = []
    for i in range(10):
        # 基部极坐标分布
        ang = rng.uniform(0.0, 2.0 * math.pi)
        rad = rng.uniform(2.0, 14.0)
        bx, by = math.cos(ang) * rad, math.sin(ang) * rad
        h = rng.uniform(26.0, 46.0)          # 草高
        lean = rng.uniform(0.08, 0.45)       # 弯曲程度
        la = rng.uniform(0.0, 2.0 * math.pi) # 倾倒方向
        w = rng.uniform(1.6, 3.4)             # 叶宽
        # 叶尖向倾倒方向偏移
        tx = bx + math.cos(la) * h * lean
        ty = by + math.sin(la) * h * lean
        tz = h
        # 叶面朝向：与倾倒方向垂直
        nx = -math.sin(la)
        ny = math.cos(la)
        nz = 0.0
        # 四个角：底左/底右/尖右/尖左
        bl = (bx - math.cos(la) * w, by - math.sin(la) * w, 0.0)
        br = (bx + math.cos(la) * w, by + math.sin(la) * w, 0.0)
        tr = (tx + math.cos(la) * w * 0.4, ty + math.sin(la) * w * 0.4, tz)
        tl = (tx - math.cos(la) * w * 0.4, ty - math.sin(la) * w * 0.4, tz)
        slot = _slot(i % 16)
        tris.extend(_quad(bl, br, tr, tl, (nx, ny, nz),
                          (slot[0], slot[1]), (slot[2], slot[1]),
                          (slot[2], slot[3]), (slot[0], slot[3])))
    return tris


# ---------------------------------------------------------------------------
# 灌木：26 张叶卡，每张 2 三角 = 52 三角
# ---------------------------------------------------------------------------
def gen_shrub(seed: int) -> list[list[W.Vert]]:
    rng = W.make_rng(seed)
    tris: list[list[W.Vert]] = []
    for i in range(26):
        ang = rng.uniform(0.0, 2.0 * math.pi)
        rad = rng.uniform(4.0, 26.0)
        cx = math.cos(ang) * rad
        cy = math.sin(ang) * rad
        cz = rng.uniform(8.0, 40.0)
        yaw = rng.uniform(0.0, 2.0 * math.pi)
        tilt = rng.uniform(-0.5, 0.9)
        w = rng.uniform(8.0, 15.0)
        h = rng.uniform(8.0, 16.0)
        slot = _slot(i % 16)
        tris.extend(_leaf_card((cx, cy, cz), yaw, tilt, w, h, slot))
    return tris


# ---------------------------------------------------------------------------
# 树：三种实质不同的骨架（轮生/主干单侧/双分叉），含 LOD0 与 LOD1
# ---------------------------------------------------------------------------
def _trunk(p0, p1, r0, r1, segs=4, sides=4):
    """分段圆台树干，返回所有 quad。"""
    quads = []
    sx, sy, sz = p0
    ex, ey, ez = p1
    for s in range(segs):
        t0 = s / segs
        t1 = (s + 1) / segs
        a = (sx + (ex - sx) * t0, sy + (ey - sy) * t0, sz + (ez - sz) * t0)
        b = (sx + (ex - sx) * t1, sy + (ey - sy) * t1, sz + (ez - sz) * t1)
        rr0 = r0 + (r1 - r0) * t0
        rr1 = r0 + (r1 - r0) * t1
        quads.extend(_branch_quads(a, b, rr0, rr1, sides))
    return quads


def _leaf_cluster(pts, rng, count):
    """在给定点附近生成叶卡，返回三角列表。"""
    tris = []
    for i in range(count):
        c = pts[i % len(pts)]
        yaw = rng.uniform(0.0, 2.0 * math.pi)
        tilt = rng.uniform(-0.4, 0.7)
        w = rng.uniform(10.0, 18.0)
        h = rng.uniform(10.0, 18.0)
        slot = _slot((i + len(pts)) % 16)
        tris.extend(_leaf_card(c, yaw, tilt, w, h, slot))
    return tris


def gen_tree(seed: int, scheme: str):
    """
    scheme:
      whorled  —— 主干中段 5 枝轮生 + 顶 3 枝（向外开张）
      leader   —— 主干延伸为领导枝，3 根侧枝交错单出
      forked   —— 主干 55% 高度双分叉，各带 2 根小枝
    返回 (lod0_tris, lod1_tris, branch_tip_points)。
    """
    rng = W.make_rng(seed)
    quads = []
    tips: list[tuple[float, float, float]] = []

    if scheme == "whorled":
        # 主干：0 → 高 70，底粗 3.2 顶细 1.4
        quads.extend(_trunk((0, 0, 0), (0, 0, 70), 3.2, 1.4, segs=4))
        # 中段 5 枝轮生（z≈42），向外 55°
        for k in range(5):
            a = 2.0 * math.pi * k / 5 + rng.uniform(-0.15, 0.15)
            length = rng.uniform(24.0, 34.0)
            start = (0, 0, 42.0 + rng.uniform(-2, 2))
            end = (math.cos(a) * length, math.sin(a) * length,
                   42.0 + length * 0.55)
            quads.extend(_branch_quads(start, end, 1.1, 0.45, sides=4))
            tips.append(end)
        # 顶 3 枝（z≈66）
        for k in range(3):
            a = 2.0 * math.pi * k / 3 + rng.uniform(-0.2, 0.2)
            length = rng.uniform(18.0, 26.0)
            start = (0, 0, 66.0)
            end = (math.cos(a) * length * 0.8, math.sin(a) * length * 0.8,
                   66.0 + length * 0.5)
            quads.extend(_branch_quads(start, end, 0.8, 0.35, sides=4))
            tips.append(end)
    elif scheme == "leader":
        # 主干（领导枝）：0 → 高 82，微弯
        quads.extend(_trunk((0, 0, 0), (3, 1, 82), 3.0, 1.1, segs=4))
        # 3 根侧枝：不同高度、不同方位、单出（不对生）
        side_heights = [26.0, 46.0, 62.0]
        side_angs = [0.4, 2.6, 4.4]  # 实质错开的朝向
        for sh, sa in zip(side_heights, side_angs):
            a = sa + rng.uniform(-0.2, 0.2)
            length = rng.uniform(20.0, 30.0)
            start = (0.04 * sh, 0.02 * sh, sh)
            end = (math.cos(a) * length, math.sin(a) * length,
                   sh + length * 0.7)
            quads.extend(_branch_quads(start, end, 0.9, 0.35, sides=4))
            tips.append(end)
        # 领导枝顶端叶簇点
        tips.append((3.0, 1.0, 82.0))
    elif scheme == "forked":
        # 主干到 55% 高（z≈38）后双分叉
        quads.extend(_trunk((0, 0, 0), (0, 0, 38), 3.4, 1.8, segs=3))
        # 两个主领导枝，向两侧大角度张开
        for k, dir_sign in enumerate((1, -1)):
            a = dir_sign * (0.9 + rng.uniform(-0.1, 0.1))
            length = 40.0
            start = (0, 0, 38.0)
            end = (math.cos(a) * length * 0.7, dir_sign * math.sin(abs(a)) * 0,
                   38.0 + length * 0.85)
            # 第二枝换横向方位
            end = ((1 if k == 0 else -1) * 26.0,
                   (k - 0.5) * 18.0, 38.0 + 34.0)
            quads.extend(_branch_quads(start, end, 1.8, 0.7, sides=4))
            tips.append(end)
            # 每个主枝带 2 根小枝
            for tw in range(2):
                ta = rng.uniform(0.0, 2.0 * math.pi)
                tl = rng.uniform(12.0, 18.0)
                tstart = end
                tend = (end[0] + math.cos(ta) * tl,
                        end[1] + math.sin(ta) * tl,
                        end[2] + tl * 0.6)
                quads.extend(_branch_quads(tstart, tend, 0.6, 0.25, sides=4))
                tips.append(tend)
    else:
        raise ValueError(f"未知树骨架: {scheme}")

    # 把 quad 拆三角 → LOD0
    lod0 = []
    for q in quads:
        lod0.extend(_quad(q[0], q[1], q[2], q[3], q[4]))
    # 叶卡挂在枝梢
    lod0.extend(_leaf_cluster(tips, rng, count=14))

    # ---- LOD1：简化骨架（短主干 + 4 个枝桩 + 4 张叶卡）≤150 三角 ----
    l1_quads = []
    l1_quads.extend(_trunk((0, 0, 0), (0, 0, 40), 2.6, 1.3, segs=2))
    l1_tips = []
    for k in range(4):
        a = 2.0 * math.pi * k / 4
        end = (math.cos(a) * 18.0, math.sin(a) * 18.0, 40.0 + 10.0)
        l1_quads.extend(_branch_quads((0, 0, 36.0), end, 0.9, 0.3, sides=4))
        l1_tips.append(end)
    lod1 = []
    for q in l1_quads:
        lod1.extend(_quad(q[0], q[1], q[2], q[3], q[4]))
    lod1.extend(_leaf_cluster(l1_tips, rng, count=4))

    return lod0, lod1, tips


# ---------------------------------------------------------------------------
# SMD/QC 写出 + 编译
# ---------------------------------------------------------------------------
def smd_from_tris(material: str, tris: list[list[W.Vert]]) -> str:
    return W.build_smd([(material, tris)])


def write_pair(staging: Path, name: str, modelname: str, material: str,
               smd_text: str, lod1_smd_text: str | None) -> Path:
    """写 SMD 与 QC；树带 LOD1 块。返回 QC 路径。"""
    staging.mkdir(parents=True, exist_ok=True)
    (staging / f"{name}.smd").write_text(smd_text, encoding="utf-8", newline="\n")
    if lod1_smd_text:
        (staging / f"{name}_lod1.smd").write_text(lod1_smd_text, encoding="utf-8", newline="\n")

    # bodygroup 装 LOD0；$lod 为顶层块，内部用 model 关键字引用 LOD1
    # 经探针验证的本编译器 LOD 语法：
    # bodygroup 内依次注册 LOD0/LOD1 两个 studio；
    # 顶层 $lod 块用 replacemodel <LOD0名> <LOD1名> 声明 40u 距离切换。
    body_lines = [
        f'$modelname "{modelname}"',
        "$staticprop",
        '$surfaceprop "wood"',
        '$cdmaterials "models/props_r517_veg/"',
        '$bodygroup "studio"',
        "{",
        f'  studio "{name}.smd"',
    ]
    if lod1_smd_text:
        body_lines.append(f'  studio "{name}_lod1.smd"')
        body_lines.append("}")
        body_lines.append("$lod 40")
        body_lines.append("{")
        body_lines.append(f'  replacemodel "{name}" "{name}_lod1"')
        body_lines.append("}")
    else:
        body_lines.append("}")
    body_lines.append(f'$sequence "idle" {{ "{name}.smd" fps 1 }}')
    qc = "\n".join(body_lines) + "\n"
    qc_path = staging / f"{name}.qc"
    qc_path.write_text(qc, encoding="utf-8", newline="\n")
    return qc_path


def tri_count(tris: list[list[W.Vert]]) -> int:
    return len(tris)


# ---------------------------------------------------------------------------
# 同族共享贴图：程序化 RGBA 图集 → VTF + 自包含 VMT（$alphatest，无 $translucent）
# ---------------------------------------------------------------------------
def make_atlas(kind: str, size: int = 128) -> Image.Image:
    """生成家族共享的 cutout 图集（透明底，绿色剪影）。"""
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    rng = W.make_rng({"grass": 501, "shrub": 502, "tree": 503}[kind])

    if kind == "grass":
        # 7 片收窄草叶多边形
        for _ in range(7):
            cx = rng.uniform(10, size - 10)
            base_y = size - rng.uniform(0, 12)
            tip_x = cx + rng.uniform(-14, 14)
            tip_y = rng.uniform(8, size * 0.55)
            half = rng.uniform(2.0, 4.0)
            shade = int(rng.uniform(70, 130))
            col = (shade, int(shade * 1.35), int(shade * 0.55), 255)
            d.polygon([(cx - half, base_y), (cx + half, base_y),
                       (tip_x + half * 0.3, tip_y), (tip_x - half * 0.3, tip_y)],
                      fill=col)
    elif kind == "shrub":
        # 12 个椭圆小叶簇
        for _ in range(12):
            cx = rng.uniform(12, size - 12)
            cy = rng.uniform(12, size - 12)
            rx = rng.uniform(6, 13)
            ry = rng.uniform(5, 10)
            shade = int(rng.uniform(75, 135))
            col = (int(shade * 0.85), shade, int(shade * 0.5), 255)
            d.ellipse([cx - rx, cy - ry, cx + rx, cy + ry], fill=col)
    else:  # tree
        # 14 团叶丛块
        for _ in range(14):
            cx = rng.uniform(10, size - 10)
            cy = rng.uniform(10, size - 10)
            r = rng.uniform(7, 14)
            shade = int(rng.uniform(70, 125))
            col = (int(shade * 0.8), shade, int(shade * 0.45), 255)
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col)
    return img


def write_vtf(img: Image.Image, dest: Path) -> None:
    """用 srctools 把 RGBA 图存成 7.4 VTF（含 mipmap、8bit alpha）。"""
    from srctools import vtf as vtf_mod
    w, h = img.size
    tex = vtf_mod.VTF(w, h, version=(7, 4), flags=vtf_mod.VTFFlags.EIGHTBITALPHA)
    tex.get().copy_from(img.tobytes())
    tex.compute_mipmaps()
    # srctools 的 save 接收文件对象，需自行打开二进制写句柄
    with dest.open("wb") as f:
        tex.save(f, version=(7, 4))


def write_vmt(dest: Path, basetexture: str) -> None:
    """自包含 VertexLitGeneric：$alphatest 1，$nocull 1，不使用 $translucent。"""
    text = "\n".join([
        "VertexLitGeneric",
        "{",
        f'$basetexture "{basetexture}"',
        "$alphatest 1",
        "$AlphaTestReference 0.25",
        "$nocull 1",
        "$model 1",
        "$FlashlightNoLambert 1",
        "}",
        "",
    ])
    dest.write_text(text, encoding="utf-8")


# ---------------------------------------------------------------------------
# 主流程：生成 9 变体 → 编译 → 拷贝 → 清单
# ---------------------------------------------------------------------------
VARIANTS = [
    # (名称, 家族, seed, 骨架, 材质)
    ("r517_grass_01", "grass", 11, None, "r517_grass"),
    ("r517_grass_02", "grass", 22, None, "r517_grass"),
    ("r517_grass_03", "grass", 33, None, "r517_grass"),
    ("r517_shrub_01", "shrub", 101, None, "r517_shrub"),
    ("r517_shrub_02", "shrub", 202, None, "r517_shrub"),
    ("r517_shrub_03", "shrub", 303, None, "r517_shrub"),
    ("r517_tree_01", "tree", 701, "whorled", "r517_tree"),
    ("r517_tree_02", "tree", 702, "leader", "r517_tree"),
    ("r517_tree_03", "tree", 703, "forked", "r517_tree"),
]


def deploy_materials() -> None:
    """为三个家族各写一套共享贴图（VTF+VMT），部署到游戏目录与交付区。"""
    GAME_MAT.mkdir(parents=True, exist_ok=True)
    DELIV_MAT.mkdir(parents=True, exist_ok=True)
    for kind, mat in (("grass", "r517_grass"), ("shrub", "r517_shrub"), ("tree", "r517_tree")):
        img = make_atlas(kind)
        vtf_game = GAME_MAT / f"{mat}.vtf"
        vmt_game = GAME_MAT / f"{mat}.vmt"
        write_vtf(img, vtf_game)
        write_vmt(vmt_game, f"models/props_r517_veg/{mat}")
        shutil.copy2(vtf_game, DELIV_MAT / vtf_game.name)
        shutil.copy2(vmt_game, DELIV_MAT / vmt_game.name)


def build_all() -> list[dict]:
    STAGING.mkdir(parents=True, exist_ok=True)
    DELIV_MDL.mkdir(parents=True, exist_ok=True)
    GAME_MDL.mkdir(parents=True, exist_ok=True)
    rows: list[dict] = []

    for name, family, seed, scheme, material in VARIANTS:
        # 1) 生成几何
        if family == "grass":
            tris = gen_grass(seed)
            lod1 = None
        elif family == "shrub":
            tris = gen_shrub(seed)
            lod1 = None
        else:
            tris, lod1, _tips = gen_tree(seed, scheme)

        smd = smd_from_tris(material, tris)
        lod1_smd = smd_from_tris(material, lod1) if lod1 else None

        # 2) 写 SMD/QC
        qc_path = write_pair(
            STAGING / name,
            name=name,
            modelname=f"props_r517_veg/{name}.mdl",
            material=material,
            smd_text=smd,
            lod1_smd_text=lod1_smd,
        )

        # 3) 编译
        log_path = STAGING / name / f"{name}_build.log"
        rc, errs, _ = W.compile_model(qc_path, log_path)

        # 4) 拷贝四件套（.phy 静态道具省略）
        copied = {}
        for ext in (".mdl", ".vvd", ".dx90.vtx", ".phy"):
            src = GAME_MDL / f"{name}{ext}"
            if src.exists():
                dst = DELIV_MDL / src.name
                shutil.copy2(src, dst)
                copied[ext] = (str(dst), dst.stat().st_size)

        rows.append({
            "name": name,
            "family": family,
            "seed": seed,
            "scheme": scheme,
            "tri_lod0": tri_count(tris),
            "tri_lod1": tri_count(lod1) if lod1 else None,
            "material": material,
            "rc": rc,
            "errors": errs,
            "log": str(log_path),
            "copied": copied,
        })
    return rows


if __name__ == "__main__":
    import json
    deploy_materials()
    rows = build_all()
    print(json.dumps(rows, ensure_ascii=False, indent=2))
