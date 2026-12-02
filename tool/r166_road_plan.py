# -*- coding: utf-8 -*-
"""R166：绘制土路包围盒与围栏落点的平面校对图（非游戏实拍）。"""
from __future__ import annotations

import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BOXES = json.loads((ROOT / "reports" / "r166_wheat_road_boxes.json").read_text(encoding="utf-8"))
OUT = ROOT / "reports" / "r166_wheat_c2_road_plan.png"
FENCE = (6620.0, 6202.0)
X0, X1, Y0, Y1 = 5850, 6900, 5850, 6500
W, H = 900, 620


def tx(x: float) -> float:
    """世界坐标转画布坐标。"""
    return (x - X0) / (X1 - X0) * (W - 80) + 40


def ty(y: float) -> float:
    """世界坐标转画布坐标，北朝上。"""
    return H - 50 - (y - Y0) / (Y1 - Y0) * (H - 100)


def main() -> None:
    """绘制所有道路刷子包围盒、围栏、出生点。"""
    img = Image.new("RGB", (W, H), (242, 238, 226))
    d = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", 18)
    except Exception:
        font = ImageFont.load_default()
    # 道路刷子：浅土色
    for b in BOXES["road_boxes"]:
        x0, y0, _, x1, y1, _ = b["bbox"]
        d.rectangle([tx(x0), ty(y1), tx(x1), ty(y0)], fill=(196, 168, 128), outline=(120, 100, 70))
    # 围栏：红色粗线，长度 128 沿 X
    fx0, fx1 = FENCE[0] - 64, FENCE[0] + 64
    d.line([tx(fx0), ty(FENCE[1]), tx(fx1), ty(FENCE[1])], fill=(190, 30, 20), width=8)
    d.ellipse([tx(FENCE[0]) - 5, ty(FENCE[1]) - 5, tx(FENCE[0]) + 5, ty(FENCE[1]) + 5], fill=(190, 30, 20))
    # 出生点
    sx, sy = 6200, 6200
    d.ellipse([tx(sx) - 7, ty(sy) - 7, tx(sx) + 7, ty(sy) + 7], fill=(20, 80, 180))
    d.text((tx(sx) + 12, ty(sy) - 28), "spawn 6200,6200", fill=(20, 60, 160), font=font)
    d.text((tx(FENCE[0]) + 10, ty(FENCE[1]) - 32), "r166 fence 6620,6202", fill=(160, 20, 20), font=font)
    d.text((40, 18), "wheat_c2 土路包围盒 + R166 围栏落点（平面校对，非实拍）", fill=(50, 45, 35), font=font)
    d.text((40, H - 36), "土色矩形=coord2map/wheat_road 刷子；红线=128 单位木围栏；蓝点=默认出生点", fill=(70, 60, 45), font=font)
    img.save(OUT)


if __name__ == "__main__":
    main()
