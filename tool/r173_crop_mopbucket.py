# -*- coding: utf-8 -*-
"""R173：裁切 skyscraper_c3 拖把桶，检查轮子与地砖接触。

只裁像素，不改地图；默认图里桶体约在 x870..1110 / y40..290。
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
SRC = ROOT / "reports" / "r173_skyscraper_c3_default.png"
OUT = ROOT / "reports" / "r173_skyscraper_c3_mopbucket_crop.png"


def main() -> None:
    """裁切并 2 倍放大拖把桶及轮子。"""
    im = Image.open(SRC)
    crop = im.crop((840, 10, 1140, 340))
    crop = crop.resize((crop.width * 2, crop.height * 2), Image.Resampling.NEAREST)
    crop.save(OUT)
    print(f"SAVED {OUT} {crop.width}x{crop.height}")


if __name__ == "__main__":
    main()
