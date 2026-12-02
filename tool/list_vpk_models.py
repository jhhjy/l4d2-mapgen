# -*- coding: utf-8 -*-
"""只读：列出 VPK 中指定目录下的 .mdl，辅助挑选街道/生活道具。"""
from pathlib import Path
import sys

from srctools.filesys import VPK

GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
VPK_PATH = GAME / "left4dead2" / "pak01_dir.vpk"
PREFIX = sys.argv[1] if len(sys.argv) > 1 else "models/props_urban/"

fs = VPK(str(VPK_PATH))
for path in sorted(fs.filenames()):
    if path.startswith(PREFIX) and path.lower().endswith(".mdl"):
        print(path)
