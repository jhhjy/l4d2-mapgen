# -*- coding: utf-8 -*-
"""R246：读取 island_sand 原材质，输出尺寸/格式与预览图。"""
from pathlib import Path

from PIL import Image
from srctools import vtf

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
SRC = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\materials\coord2map\island_sand.vtf")
OUT = ROOT / "reports" / "r246_island_sand_original.png"

with SRC.open("rb") as fh:
    tex = vtf.VTF.read(fh)
    img = tex.get().to_PIL()
print("size", tex.width, tex.height, "fmt", tex.format, "version", tex.version, "mips", tex.mipmap_count)
img.save(OUT)
print("WROTE", OUT, img.size, img.mode)
