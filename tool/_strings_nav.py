import re
p=r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\bin\server.dll"
b=open(p,'rb').read()
strs=re.findall(rb'[\x20-\x7e]{4,}',b)
for s in strs:
    t=s.decode('ascii','ignore')
    if 'nav_' in t.lower() or 'elevator' in t.lower():
        print(t)
