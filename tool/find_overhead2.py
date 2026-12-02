from srctools.vmf import VMF
vmf = VMF.parse("maps/chengdu_final.vmf")
rows = []
def add(solid, owner):
    try:
        lo, hi = solid.get_bbox()
    except Exception:
        return
    dims = (round(hi.x - lo.x), round(hi.y - lo.y), round(hi.z - lo.z))
    mats = sorted({side.mat for side in solid.sides})
    if hi.z > 100 and lo.z < 900 and max(dims[0], dims[1]) > 800:
        rows.append((dims, (round(lo.z), round(hi.z)), owner, mats, solid.id))
for s in vmf.brushes:
    add(s, "world")
for e in vmf.entities:
    if e.is_brush:
        for s in e.solids:
            add(s, e["classname"] + " " + e.get("targetname", ""))
rows.sort(key=lambda r: -(r[0][0] * r[0][1]))
for r in rows[:20]:
    print(r)
