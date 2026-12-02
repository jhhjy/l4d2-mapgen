# -*- coding: utf-8 -*-
"""R249：把改前/改后同机位截图拼成一张上下对照图，方便验收 U 型高台。"""
from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BEFORE = ROOT / "reports" / "r249_maze_c2_uturn_before.png"
AFTER = ROOT / "reports" / "r249_maze_c2_uturn_after.png"
OUT = ROOT / "reports" / "r249_maze_c2_uturn_compare.png"
FONT = Path(r"C:\Windows\Fonts\msyh.ttc")


def main() -> int:
    """上下拼接并标注改前/改后。"""
    before = Image.open(BEFORE).convert("RGB")
    after = Image.open(AFTER).convert("RGB")
    if before.size != (1280, 720) or after.size != (1280, 720):
        raise RuntimeError(f"截图尺寸异常: {before.size} / {after.size}")
    bar = 52
    out = Image.new("RGB", (1280, 720 * 2 + bar * 2), (22, 24, 28))
    draw = ImageDraw.Draw(out)
    try:
        font = ImageFont.truetype(str(FONT), 28)
    except OSError:
        font = ImageFont.load_default()
    draw.text((24, 12), "R249 改前：maze_c2 中央主线，无高台（同机位 y=1050）", fill=(235, 235, 235), font=font)
    out.paste(before, (0, bar))
    draw.text((24, bar + 720 + 12), "R249 改后：U 型高台 + 北侧四级上台阶（同机位）", fill=(235, 235, 235), font=font)
    out.paste(after, (0, bar * 2 + 720))
    out.save(OUT)
    print(f"SAVED {OUT} {out.size[0]}x{out.size[1]}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
