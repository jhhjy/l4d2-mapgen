# -*- coding: utf-8 -*-
"""R110：读取并预览 metro_ceiling 当前 VTF；只读，不安装。"""
from __future__ import annotations

import io
from pathlib import Path

from PIL import Image
from srctools import vtf

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
VTF_PATH = GAME / "materials" / "coord2map" / "metro_ceiling.vtf"
OUT = ROOT / "reports" / "r110_before_ceiling.png"


def mean_rgb(im: Image.Image) -> list[float]:
    """RGB 均值。"""
    im = im.convert("RGB")
    px = list(im.getdata())
    return [round(sum(p[i] for p in px) / len(px), 1) for i in range(3)]


def main() -> None:
    data = VTF_PATH.read_bytes()
    tex = vtf.VTF.read(io.BytesIO(data))
    im = tex.get(frame=0, mipmap=0).to_PIL()
    im.save(OUT)
    print(f"VTF={VTF_PATH}")
    print(f"BYTES={len(data)} VERSION={list(tex.version)} FORMAT={tex.format} SIZE={tex.width}x{tex.height} MIPS={tex.mipmap_count}")
    print(f"MEAN_RGB={mean_rgb(im)} OUT={OUT}")


if __name__ == "__main__":
    main()
