import re, math
from pathlib import Path
f=Path(r'D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\maze_ascent_nav.txt')
t=f.read_text(encoding='utf8',errors='ignore')
pts=[tuple(map(float,m)) for m in re.findall(r'Center Position:\s*([-\d.]+),\s*([-\d.]+),\s*([-\d.]+)',t)]
roads=[('leg1',2560,4300,700,1000,0,300),('leg2',900,4300,1500,1800,300,600),('leg3',900,4300,2300,2600,600,900),('leg4',900,4300,3100,3400,900,1200),('leg5',900,2200,3900,4200,1200,1500)]
for name,x0,x1,y0,y1,z0,z1 in roads:
    pts_in=[p for p in pts if x0-30<=p[0]<=x1+30 and y0-30<=p[1]<=y1+30]
    print(name,'nav points in/near road:',len(pts_in))
    if pts_in:
        print('  x range',min(p[0] for p in pts_in),max(p[0] for p in pts_in),'z range',min(p[2] for p in pts_in),max(p[2] for p in pts_in))
        # count 5 x bins
        bins=[0]*5
        for p in pts_in:
            idx=min(4,max(0,int((p[0]-x0)/(x1-x0)*5)))
            bins[idx]+=1
        print('  bins',bins)
