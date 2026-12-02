# -*- coding: utf-8 -*-
"""R171：裁切 skyscraper_c1 黄色消防栓，检查底脚与黑色垫面接触。

只裁像素，不改地图；默认图里消防栓约在 x760..920 / y120..285。
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
SRC = ROOT / "reports" / "r171_skyscraper_c1_hydrant_default.png"
OUT = ROOT / "reports" / "r171_skyscraper_c1_hydrant_crop.png"


def main() -> None:
    """裁切并 3 倍放大消防栓及底座。"""
    im = Image.open(SRC)
    crop = im.crop((930, 140, 1120, 330))
    crop = crop.resize((crop.width * 3, crop.height * 3), Image.Resampling.NEAREST)
    crop.save(OUT)
    print(f"SAVED {OUT} {crop.width}x{crop.height}")


if __name__ == "__main__":
    main()
