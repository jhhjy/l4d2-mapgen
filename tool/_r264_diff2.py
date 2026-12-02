# -*- coding: utf-8 -*-
from PIL import Image, ImageStat, ImageChops
a=Image.open(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\r264_skyscraper_c2_door_before.png").convert("RGB")
b=Image.open(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports\r264_skyscraper_c2_door_visual.png").convert("RGB")
for name,box in [("backwall",(500,220,730,480)),("floor",(450,470,780,560)),("ceiling",(440,180,800,260)),("leftjamb",(360,200,440,520))]:
    ca=a.crop(box); cb=b.crop(box); d=ImageChops.difference(ca,cb)
    print(name,"before",[round(v,1) for v in ImageStat.Stat(ca).mean],"after",[round(v,1) for v in ImageStat.Stat(cb).mean],"diff",[round(v,1) for v in ImageStat.Stat(d).mean])
