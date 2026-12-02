# -*- coding: utf-8 -*-
"""R249：在 maze_c2 俯视图上叠加 U 型高台的真实 brush 包围盒。

数据直接来自更新后的 campaign VMF；红色矩形为 17 个 U 台 brush，
黄色虚线为出生点到出口的中央主线 x=1920。
"""
from __future__ import annotations

import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from r249_maze_c2_audit import find_named_block, parse_solids
from srctools import vmf

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF_PATH = ROOT / "maps" / "maze_c2.vmf"
OUT = ROOT / "reports" / "r249_maze_c2_uturn_topdown.png"
FONT = Path(r"C:\Windows\Fonts\msyh.ttc")


def main() -> int:
    """绘制 U 台 footprint 与主路线。"""
    src = VMF_PATH.read_text(encoding="utf-8")
    world = find_named_block(src, "world")
    if world is None:
        raise RuntimeError("找不到 world")
    wtxt = world[2]
    solids = parse_solids(wtxt)
    # U 台 17 个 brush 在 func_detail 实体里，直接从 VMF 实体取包围盒。
    parsed = vmf.VMF.parse(VMF_PATH)
    u_ent = next(e for e in parsed.entities
                 if e["classname"] == "func_detail" and len(e.solids) == 17)
    u_solids = []
    for s in u_ent.solids:
        b = s.get_bbox()
        u_solids.append({
            "bbox": [b[0][0], b[1][0], b[0][1], b[1][1], b[0][2], b[1][2]],
            "min_z": b[0][2],
            "top_z": b[1][2],
            "size": [b[1][0] - b[0][0], b[1][1] - b[0][1], b[1][2] - b[0][2]],
        })
    if len(u_solids) != 17:
        raise RuntimeError(f"U 台 brush 数异常: {len(u_solids)}")

    all_b = [s["bbox"] for s in solids]
    minx = min(b[0] for b in all_b)
    maxx = max(b[1] for b in all_b)
    miny = min(b[2] for b in all_b)
    maxy = max(b[3] for b in all_b)
    pad = 64
    scale = min(1800 / max(1, maxx - minx), 1200 / max(1, maxy - miny), 3.0)
    W = int((maxx - minx + pad * 2) * scale)
    H = int((maxy - miny + pad * 2) * scale)
    img = Image.new("RGB", (W, H), (16, 16, 20))
    d = ImageDraw.Draw(img)

    def px(x, y):
        return ((x - minx + pad) * scale, (y - miny + pad) * scale)

    # 先画可行走地面，再画墙体。
    for s in sorted(solids, key=lambda s: s["top_z"]):
        if not s["has_up_face"] or s["size"][2] > 48 or s["top_z"] > 64:
            continue
        b = s["bbox"]
        x0, y0 = px(b[0], b[2])
        x1, y1 = px(b[1], b[3])
        shade = 58 + min(90, int(s["top_z"] * 0.25))
        d.rectangle([x0, y0, x1, y1], fill=(shade, shade + 14, shade + 24), outline=(22, 22, 28))
    for s in solids:
        if not (s["min_z"] <= 16 and s["size"][2] >= 64 and min(s["size"][0], s["size"][1]) <= 72):
            continue
        b = s["bbox"]
        x0, y0 = px(b[0], b[2])
        x1, y1 = px(b[1], b[3])
        d.rectangle([x0, y0, x1, y1], fill=(38, 38, 44), outline=(66, 66, 74))

    # 17 个 U 台 brush：红色半透明感实色，逐块描边。
    for s in u_solids:
        b = s["bbox"]
        x0, y0 = px(b[0], b[2])
        x1, y1 = px(b[1], b[3])
        d.rectangle([x0, y0, x1, y1], fill=(185, 84, 58), outline=(255, 190, 120))
    # 主路线 x=1920，黄虚线。
    a = px(1920, -196)
    b = px(1920, 3708)
    y = a[1]
    while y < b[1]:
        d.line([(a[0], y), (a[0], min(y + 9, b[1]))], fill=(235, 205, 70), width=2)
        y += 17
    try:
        font = ImageFont.truetype(str(FONT), 22)
        small = ImageFont.truetype(str(FONT), 17)
    except OSError:
        font = small = ImageFont.load_default()
    d.text((14, 12), "R249 maze_c2：红色 17 个 brush = U 型高台；黄虚线 = 中央主线", fill=(235, 235, 235), font=small)
    ux, uy = px(1920, 1500)
    d.text((ux + 10, uy - 8), "U 台 x1760..2080 / y1360..1784 / z32", fill=(255, 215, 180), font=small)
    d.text((14, H - 30), "俯视来源：maps/maze_c2.vmf（campaign 同步源）", fill=(180, 180, 180), font=small)
    img.save(OUT)
    print(f"SAVED {OUT} {W}x{H} U_BRUSHES={len(u_solids)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
