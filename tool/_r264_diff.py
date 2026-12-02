# -*- coding: utf-8 -*-
from PIL import Image, ImageChops, ImageStat
from pathlib import Path
a=Image.open(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\r264_skyscraper_c2_door_before.png").convert("RGB")
b=Image.open(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\r264_skyscraper_c2_door_visual.png").convert("RGB")
box=(430,180,860,540)
ca=a.crop(box); cb=b.crop(box)
d=ImageChops.difference(ca, cb)
print("meanA", ImageStat.Stat(ca).mean)
print("meanB", ImageStat.Stat(cb).mean)
print("diff_mean", ImageStat.Stat(d).mean)
print("bbox", d.getbbox())
d.save(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\r264_door_diff.png")
