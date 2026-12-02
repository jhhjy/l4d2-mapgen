# -*- coding: utf-8 -*-
"""R111：读取 wheat_c1 旧地形材质 VTF，统计均值/对比度并保存预览。只读，不安装。"""
from __future__ import annotations

import io
from pathlib import Path

import numpy as np
from PIL import Image
from srctools import vtf

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME_MATS = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\materials\coord2map")
OUT = ROOT / "reports"

MATS = ["wheat_stubble", "wheat_stubble_n", "wheat_soil", "wheat_soil_n", "wheat_rut", "wheat_rut_n"]


def stats(im: Image.Image):
    """返回 RGB 均值、标准差和简单边缘梯度。"""
    rgb = np.array(im.convert("RGB"), dtype=np.float32)
    gray = np.array(im.convert("L"), dtype=np.float32)
    gx = np.abs(np.diff(gray, axis=1)).mean()
    gy = np.abs(np.diff(gray, axis=0)).mean()
    return {
        "mean": [round(float(x), 1) for x in rgb.reshape(-1, 3).mean(axis=0)],
        "std": round(float(gray.std()), 1),
        "edge": round(float((gx + gy) / 2.0), 1),
    }


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    for name in MATS:
        path = GAME_MATS / f"{name}.vtf"
        if not path.exists():
            print(f"MISSING={path}")
            continue
        data = path.read_bytes()
        tex = vtf.VTF.read(io.BytesIO(data))
        im = tex.get(frame=0, mipmap=0).to_PIL()
        suffix = "_n" if name.endswith("_n") else ""
        out_png = OUT / f"r111_before_{name}.png"
        im.save(out_png)
        print(
            f"{name}: bytes={len(data)} size={tex.width}x{tex.height} "
            f"fmt={tex.format} mips={tex.mipmap_count} {stats(im)} out={out_png.name}"
        )


if __name__ == "__main__":
    main()
