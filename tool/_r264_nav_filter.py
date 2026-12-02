# -*- coding: utf-8 -*-
import re
p=r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\skyscraper_c2_nav.txt"
t=open(p,encoding="utf-8",errors="ignore").read()
blocks=re.split(r"NAV AREA\n--------\n",t)[1:]
for b in blocks:
    m=re.search(r"Center Position: ([-\d.]+), ([-\d.]+), ([-\d.]+)",b)
    if not m: continue
    x,y,z=map(float,m.groups())
    if -3130<=x<=-3040 and -340<=y<=-200 and 380<=z<=430:
        n=re.search(r"North Connection Count: (\d+)\nEast Connection Count: (\d+)\nSouth Connection Count: (\d+)\nWest Connection Count: (\d+)",b)
        print(x,y,z,n.groups())
