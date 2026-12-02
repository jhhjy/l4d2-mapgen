# -*- coding: utf-8 -*-
"""R172：裁切 skyscraper_c2 交通锥，检查锥底与地砖接触。

只裁像素，不改地图；默认图里锥体约在 x510..650 / y190..400。
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
SRC = ROOT / "reports" / "r172_skyscraper_c2_default.png"
OUT = ROOT / "reports" / "r172_skyscraper_c2_cone_crop.png"


def main() -> None:
    """裁切并 2 倍放大锥体及底座。"""
    im = Image.open(SRC)
    crop = im.crop((470, 150, 700, 420))
    crop = crop.resize((crop.width * 2, crop.height * 2), Image.Resampling.NEAREST)
    crop.save(OUT)
    print(f"SAVED {OUT} {crop.width}x{crop.height}")


if __name__ == "__main__":
    main()
