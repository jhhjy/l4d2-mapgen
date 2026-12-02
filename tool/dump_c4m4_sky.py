"""导出 c4m4 天空盒六个面，便于确认朝向和月亮贴图落点。"""
import os
from io import BytesIO
from pathlib import Path

import srctools.vpk
from srctools.vtf import VTF

VPK = r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\pak01_dir.vpk"
OUT = Path(r"reports\probe_red\sky")
OUT.mkdir(parents=True, exist_ok=True)

vpk = srctools.vpk.VPK(VPK)
for face in ("ft", "bk", "lf", "rt", "up", "dn"):
    path = f"materials/skybox/sky_l4d_c4m4_hdr{face}.vtf"
    data = vpk[path].read()
    vtf = VTF.read(BytesIO(data))
    img = vtf.get().to_PIL()
    img.save(OUT / f"c4m4_{face}.png")
    print(face, vtf.width, vtf.height, vtf.format, len(data))
