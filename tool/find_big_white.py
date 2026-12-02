from collections import Counter
from srctools.vmf import VMF

vmf = VMF.parse("maps/chengdu_final.vmf")
rows = []
for solid in vmf.brushes:
    try:
        lo, hi = solid.get_bbox()
    except Exception:
        continue
    dims = (round(hi.x - lo.x), round(hi.y - lo.y), round(hi.z - lo.z))
    mats = {side.mat.casefold() for side in solid.sides}
    if "coord2map/facade_concrete" not in mats:
        continue
    rows.append((dims, (round(lo.z), round(hi.z)), solid.id))
rows.sort(key=lambda r: -(r[0][0] * r[0][1]))
for dims, z, sid in rows[:20]:
    print(dims, "z", z, "id", sid)

