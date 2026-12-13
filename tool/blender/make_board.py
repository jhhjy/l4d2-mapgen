# -*- coding: utf-8 -*-
"""
make_board.py —— 九变体同角度对照板（自渲染，不依赖引擎/Blender 插件）

做法：直接解析各变体 SMD 顶点，固定方位角做正交投影，按法线亮度平涂，
3x3 九宫格排布，每格标注变体名与 LOD0 三角数。同一相机、同一光照。
输出：assets/models/vegetation/r517_nine_variants_board.png
"""
from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

# 九变体顺序（与生成器一致）
VARIANTS = [
    ("r517_grass_01", "草簇01", 20),
    ("r517_grass_02", "草簇02", 20),
    ("r517_grass_03", "草簇03", 20),
    ("r517_shrub_01", "灌木01", 52),
    ("r517_shrub_02", "灌木02", 52),
    ("r517_shrub_03", "灌木03", 52),
    ("r517_tree_01", "树01·轮生", 124),
    ("r517_tree_02", "树02·单侧", 84),
    ("r517_tree_03", "树03·双叉", 100),
]

STAGING = Path(r"D:\r517_staging\veg")
OUT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\assets\models\vegetation\r517_nine_variants_board.png")

# 固定方位角（弧度）：所有变体同一相机
AZIMUTH = math.radians(35.0)
# 固定光照方向（与法线点积得亮度）
LIGHT = (0.4, -0.5, 0.75)


def parse_smd(smd_path: Path):
    """解析 SMD，返回三角列表，每三角为 3 个 (x,y,z)。"""
    tris = []
    verts = []
    in_tri = False
    for raw in smd_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw.strip()
        if line == "triangles":
            in_tri = True
            continue
        if not in_tri or not line:
            continue
        parts = line.split()
        # 顶点行：bone x y z u v nx ny nz
        if len(parts) >= 9 and parts[0].lstrip("-").isdigit() is False:
            pass
        # 材质行非数字；顶点行首字段为 bone 索引（整数）
        if parts and parts[0].lstrip("-").isdigit():
            x, y, z = float(parts[1]), float(parts[2]), float(parts[3])
            nx, ny, nz = float(parts[6]), float(parts[7]), float(parts[8])
            verts.append(((x, y, z), (nx, ny, nz)))
            if len(verts) == 3:
                tris.append(verts)
                verts = []
    return tris


def project(x, y, z):
    """正交投影：绕 z 轴转方位角，取屏幕 x = x*cos+y*sin，屏幕 y = z。"""
    sx = x * math.cos(AZIMUTH) + y * math.sin(AZIMUTH)
    sy = z
    return sx, sy


def shade(nz):
    """按法线 z 分量给 0.45~1.0 亮度，模拟顶光。"""
    return 0.45 + 0.55 * max(0.0, nz)


def main():
    cell = 320
    pad = 28
    label_h = 46
    W = 3 * cell + 4 * pad
    H = 3 * cell + 4 * pad + label_h
    img = Image.new("RGB", (W, H), (38, 42, 48))
    draw = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("arial.ttf", 18)
        font_sm = ImageFont.truetype("arial.ttf", 14)
    except Exception:
        font = font_sm = ImageFont.load_default()

    for i, (name, cn, tri) in enumerate(VARIANTS):
        col = i % 3
        row = i // 3
        cx = pad + col * (cell + pad) + cell // 2
        cy = pad + row * (cell + pad) + cell // 2

        smd = STAGING / name / f"{name}.smd"
        tris = parse_smd(smd)

        # 求包围盒，归一化到格内
        pts = []
        for t in tris:
            for v, _n in t:
                pts.append(project(v[0], v[1], v[2]))
        if pts:
            xs = [p[0] for p in pts]
            ys = [p[1] for p in pts]
            minx, maxx = min(xs), max(xs)
            miny, maxy = min(ys), max(ys)
            span = max(maxx - minx, maxy - miny, 1e-6)
            scale = (cell - 60) / span
            ox = (minx + maxx) / 2
            oy = (miny + maxy) / 2

        # 画三角（按亮度填绿）
        for t in tris:
            proj = []
            for v, n in t:
                sx, sy = project(v[0], v[1], v[2])
                proj.append((cx + (sx - ox) * scale, cy - (sy - oy) * scale))
            b = shade(n[2] if len(n) >= 3 else 0.6)
            color = (int(70 * b + 30), int(120 * b + 40), int(55 * b + 25))
            draw.polygon(proj, fill=color, outline=(20, 24, 20))

        # 标注
        draw.text((cx - 90, cy + cell // 2 - 30), f"{cn} {name}", fill=(235, 235, 235), font=font)
        draw.text((cx - 90, cy + cell // 2 - 8), f"LOD0 {tri} tris", fill=(190, 210, 190), font=font_sm)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    img.save(OUT)
    print("BOARD:", OUT)


if __name__ == "__main__":
    main()
