from srctools.vmf import VMF

vmf = VMF.parse("maps/chengdu_final.vmf")
rows = []
def add(solid, owner):
    try:
        lo, hi = solid.get_bbox()
    except Exception:
        return
    dims = (round(hi.x - lo.x), round(hi.y - lo.y), round(hi.z - lo.z))
    if max(dims) < 700:
        return
    if hi.z < 120 or lo.z > 1200:
        return
    mats = {side.mat.casefold() for side in solid.sides}
    rows.append((dims, (round(lo.z), round(hi.z)), owner, sorted(mats)[:3], solid.id))
for solid in vmf.brushes:
    add(solid, "world")
for ent in vmf.entities:
    if ent.is_brush:
        for solid in ent.solids:
            add(solid, ent["classname"] + " " + ent.get("targetname", ""))
rows.sort(key=lambda r: -(r[0][0] * r[0][1]))
for r in rows[:25]:
    print(r)
