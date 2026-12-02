# -*- coding: utf-8 -*-
"""R246 对照图：R236 干沙帧与 R246 湿沙同机位帧上下对照。

保留完整 1280×720 画面；只在每帧上方加标题，不裁切、不拉伸。
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BEFORE = ROOT / "reports" / "r236_c2_sea_cam_0.png"
AFTER = ROOT / "reports" / "r246_island_c2_wetsand.png"
OUT = ROOT / "reports" / "r246_c2_wetsand_compare.png"
W, H, LABEL, GAP = 1280, 720, 48, 8


def load_frame(path: Path) -> Image.Image:
    """读取并保证 1280×720，不裁切。"""
    im = Image.open(path).convert("RGB")
    if im.size != (W, H):
        im = im.resize((W, H), Image.LANCZOS)
    return im


def main() -> int:
    """生成上下对照图并保存。"""
    canvas_h = LABEL * 2 + H * 2 + GAP
    canvas = Image.new("RGB", (W, canvas_h), (12, 12, 12))
    font = ImageFont.truetype(r"C:\Windows\Fonts\msyh.ttc", 24)
    small = ImageFont.truetype(r"C:\Windows\Fonts\msyh.ttc", 18)
    draw = ImageDraw.Draw(canvas)

    draw.text((14, 10), "R236 干沙：同一岸线机位（改动前）", font=font, fill=(255, 230, 140))
    canvas.paste(load_frame(BEFORE), (0, LABEL))
    y2 = LABEL + H + GAP
    draw.text((14, y2 + 10), "R246 湿沙：同机位、降雨中（改动后）", font=font, fill=(255, 230, 140))
    canvas.paste(load_frame(AFTER), (0, y2 + LABEL))
    draw.text((14, canvas_h - 28), "island_c2 / camera -4100,-4100 / yaw 315", font=small, fill=(220, 220, 220))

    canvas.save(OUT, optimize=True)
    print(OUT, canvas.size, OUT.stat().st_size)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
