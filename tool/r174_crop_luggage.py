# -*- coding: utf-8 -*-
"""R174：裁切 metro_c3 行李箱，检查轮底与地砖接触。"""
from __future__ import annotations

from pathlib import Path

from PIL import Image

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
SRC = ROOT / "reports" / "r174_metro_c3_showpos.png"
OUT = ROOT / "reports" / "r174_metro_c3_luggage_crop.png"


def main() -> None:
    """裁切并 2 倍放大。"""
    im = Image.open(SRC)
    crop = im.crop((660, 130, 900, 430))
    crop = crop.resize((crop.width * 2, crop.height * 2), Image.Resampling.NEAREST)
    crop.save(OUT)
    print(f"SAVED {OUT} {crop.width}x{crop.height}")


if __name__ == "__main__":
    main()
