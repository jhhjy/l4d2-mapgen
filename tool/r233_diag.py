# -*- coding: utf-8 -*-
"""R233 诊断：源 BSP 实体、游戏哈希、截图路面差异。"""
from pathlib import Path
import hashlib
from srctools.bsp import BSP
from PIL import Image, ImageChops, ImageStat
root=Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
bsp=BSP(str(root/"maps"/"campaign"/"wheat_c2.bsp"))
ents=list(bsp.ents.entities)
print("ENT",len(ents),"PROPS",len(list(bsp.props)))
for e in ents:
    if e.get("targetname","").startswith("r233_"):
        print("FOUND",e.get("targetname"),e.get("origin"),e.get("model"),e.get("modelscale"))
for p in [root/"maps"/"campaign"/"wheat_c2.bsp", Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\wheat_c2.bsp"), Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\addons\wheat_campaign.vpk")]:
    print(p.stat().st_size, hashlib.sha256(p.read_bytes()).hexdigest().upper()[:16], p)
a=Image.open(root/"reports"/"r233_wheat_c2_before.png").convert("RGB")
b=Image.open(root/"reports"/"r233_wheat_c2_puddles_after.png").convert("RGB")
# 只看路面下方区域，避免雨丝和人物干扰
box=(420,380,900,650)
d=ImageChops.difference(a.crop(box),b.crop(box))
st=ImageStat.Stat(d)
print("DIFF_MEAN",[round(x,2) for x in st.mean], "MAX", d.getextrema())
d.save(root/"reports"/"r233_road_diff.png")
