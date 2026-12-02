import re
p=r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\models\props_foliage\wheat_field_s01.mdl"
d=open(p,'rb').read()
for pat in [rb"wheat[^\x00]{0,80}", rb"materials[^\x00]{0,120}", rb"props_foliage[^\x00]{0,80}"]:
    print("--"); 
    for m in re.finditer(pat,d): print(m.group().decode("latin1")[:160])
