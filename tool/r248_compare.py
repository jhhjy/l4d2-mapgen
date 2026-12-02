# -*- coding: utf-8 -*-
"""R248 对照图：R235 干沙帧与 R248 同机位湿沙帧上下对照。

同时输出地形区域的平均 RGB，作为“确实变暗”的量化证据。
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BEFORE = ROOT / "reports" / "r235_real_coast_final.png"
AFTER = ROOT / "reports" / "r248_island_c1_wetsand.png"
OUT = ROOT / "reports" / "r248_c1_wetsand_compare.png"
METRICS = ROOT / "reports" / "r248_island_c1_pixel_compare.json"
W, H, LABEL, GAP = 1280, 720, 48, 8
REGIONS = {
    "bottom_land": (0, 600, 200, 700),
    "left_ledge": (0, 430, 250, 580),
}


def load_frame(path: Path) -> Image.Image:
    """读取并保证 1280×720，不裁切。"""
    im = Image.open(path).convert("RGB")
    if im.size != (W, H):
        im = im.resize((W, H), Image.LANCZOS)
    return im


def mean_region(im: Image.Image, box: tuple[int, int, int, int]) -> list[float]:
    """计算区域平均 RGB。"""
    arr = np.asarray(im)
    x0, y0, x1, y1 = box
    return [round(float(v), 1) for v in arr[y0:y1, x0:x1].mean(axis=(0, 1))]


def main() -> int:
    """生成对照图和像素指标。"""
    before = load_frame(BEFORE)
    after = load_frame(AFTER)
    canvas_h = LABEL * 2 + H * 2 + GAP
    canvas = Image.new("RGB", (W, canvas_h), (12, 12, 12))
    font = ImageFont.truetype(r"C:\Windows\Fonts\msyh.ttc", 24)
    small = ImageFont.truetype(r"C:\Windows\Fonts\msyh.ttc", 18)
    draw = ImageDraw.Draw(canvas)
    draw.text((14, 10), "R235 干沙岸线：camera -3000,-3000 / yaw 270（改动前）", font=font, fill=(255, 230, 140))
    canvas.paste(before, (0, LABEL))
    y2 = LABEL + H + GAP
    draw.text((14, y2 + 10), "R248 湿沙岸线：同机位、降雨中（改动后）", font=font, fill=(255, 230, 140))
    canvas.paste(after, (0, y2 + LABEL))
    draw.text((14, canvas_h - 28), "island_c1 / camera -3000,-3000 / yaw 270 / 1280x720", font=small, fill=(220, 220, 220))
    canvas.save(OUT, optimize=True)

    metrics = {
        "round": "R248",
        "map": "island_c1",
        "before": str(BEFORE),
        "after": str(AFTER),
        "regions": {
            name: {
                "box": list(box),
                "before_mean_rgb": mean_region(before, box),
                "after_mean_rgb": mean_region(after, box),
            }
            for name, box in REGIONS.items()
        },
        "image_size": [W, H],
        "credit": "same camera position/angle; R235 vs R248, rain state may differ",
    }
    METRICS.write_text(json.dumps(metrics, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(metrics, ensure_ascii=False, indent=2))
    print(OUT, canvas.size, OUT.stat().st_size)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
