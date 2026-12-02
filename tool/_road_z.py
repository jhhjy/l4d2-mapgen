from pathlib import Path
from srctools import VMF, Keyvalues

p = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\campaign\skyscraper_c1.vmf")
v = VMF.parse(Keyvalues.parse(p.read_text()))
tops, bots = [], []
for b in v.brushes:
    mats = " ".join(s.mat.lower() for s in b.sides)
    if "blacktop" in mats:
        minv, maxv = b.get_bbox()
        tops.append(maxv.z)
        bots.append(minv.z)
print(len(tops), min(tops), max(tops))
print(sorted(set(round(z) for z in tops))[:10], sorted(set(round(z) for z in tops))[-10:])
print("bottom", min(bots), max(bots))
