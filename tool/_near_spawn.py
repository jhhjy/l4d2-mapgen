import re, math
from pathlib import Path
t=Path(r'D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\maze_ascent_nav.txt').read_text(encoding='utf8',errors='ignore')
pts=[tuple(map(float,m)) for m in re.findall(r'Center Position:\s*([-\d.]+),\s*([-\d.]+),\s*([-\d.]+)',t)]
for label,x,y,z in [('spawn',2410,300,0),('turn1',4250,1100,300),('turn2',850,1900,600),('summit',2560,4100,1500)]:
    b=sorted(pts,key=lambda p:math.hypot(p[0]-x,p[1]-y))[:4]
    print(label)
    for p in b: print(' ',p,'d',round(math.hypot(p[0]-x,p[1]-y),1))
