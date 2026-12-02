# -*- coding: utf-8 -*-
"""R169：裁切并放大 wheat_c3 道路左缘信箱的细节图。

只做像素裁切，不改地图、不改变原图。信箱在 lookL2 中约 x360,y333；
裁 250..470 / 260..410，再放大 4 倍，便于确认它是立在路缘的独立实体。
"""
from __future__ import annotations

from pathlib import Path

from PIL import Image

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
SRC = ROOT / "reports" / "r169_wheat_c3_mailbox_lookL2.png"
OUT = ROOT / "reports" / "r169_wheat_c3_mailbox_crop.png"


def main() -> None:
    """裁切信箱区域并 4 倍最近邻放大。"""
    im = Image.open(SRC)
    box = (250, 255, 470, 415)
    crop = im.crop(box)
    crop = crop.resize((crop.width * 4, crop.height * 4), Image.Resampling.NEAREST)
    crop.save(OUT)
    print(f"SAVED {OUT} {crop.width}x{crop.height}")


if __name__ == "__main__":
    main()
