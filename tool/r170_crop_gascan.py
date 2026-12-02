# -*- coding: utf-8 -*-
"""R170：裁切 island_c1 右侧汽油桶细节。

只裁像素，不改地图。默认图里红桶约在 x965,y95；裁 900..1060 / 40..190，
再 4 倍最近邻放大，检查桶底是否贴地、是否悬空。
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
SRC = ROOT / "reports" / "r170_island_c1_gascan_default.png"
OUT = ROOT / "reports" / "r170_island_c1_gascan_crop.png"


def main() -> None:
    """裁切并放大右侧汽油桶区域。"""
    im = Image.open(SRC)
    crop = im.crop((900, 40, 1060, 190))
    crop = crop.resize((crop.width * 4, crop.height * 4), Image.Resampling.NEAREST)
    crop.save(OUT)
    print(f"SAVED {OUT} {crop.width}x{crop.height}")


if __name__ == "__main__":
    main()
