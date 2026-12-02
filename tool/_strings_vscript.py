import re
p=r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\bin\vscript.dll"
b=open(p,'rb').read()
for s in re.findall(rb'[\x20-\x7e]{4,}',b):
    t=s.decode('ascii','ignore')
    if any(k in t for k in ['SendToConsole','ClientCommand','Command','Console']):
        print(t)
