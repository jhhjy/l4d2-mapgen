import re, math
from pathlib import Path
f=Path(r'D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\maze_ascent_nav.txt')
t=f.read_text(encoding='utf8',errors='ignore')
pts=[tuple(map(float,m)) for m in re.findall(r'Center Position:\s*([-\d.]+),\s*([-\d.]+),\s*([-\d.]+)',t)]
for label,x,y,z in [('leg4 0.4',2260,3220,1080),('leg5 0.3',1290,3990,1290),('leg1 0.3',3082,790,90),('spawn',2332,120,-16)]:
    b=sorted(pts,key=lambda p:math.hypot(p[0]-x,p[1]-y))[:5]
    print(label, 'nearest:')
    for p in b: print('  ',p, 'd=',round(math.hypot(p[0]-x,p[1]-y),1),'dz=',round(p[2]-z,1))
