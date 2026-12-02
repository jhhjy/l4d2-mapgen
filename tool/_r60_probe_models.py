from srctools.vpk import VPK
from pathlib import Path
import fnmatch
v=VPK(Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\pak01_dir.vpk"))
names=[f.name for f in v]
print("entries",len(names))
patterns=["*hay_bail*","*tirestack*","*tractor*","*barn_truss*","*old_tree*","*telephone_pole*","*concrete*","*rubble*","*rust*","*wreck*","*guardrail*","*concrete_fence*","*debris*"]
for pat in patterns:
    hits=[n for n in names if fnmatch.fnmatch(n.lower(),pat.lower()) and n.lower().endswith(('.mdl','.vmt','.vtf'))]
    print("---",pat,len(hits))
    for h in hits[:25]: print(h)
