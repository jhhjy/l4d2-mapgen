from srctools.vmf import VMF
import sys

src, dst = sys.argv[1], sys.argv[2]
vmf = VMF.parse(src)
removed = 0
for solid in list(vmf.brushes):
    try:
        lo, hi = solid.get_bbox()
    except Exception:
        continue
    dims = (hi.x - lo.x, hi.y - lo.y, hi.z - lo.z)
    mats = {side.mat.casefold() for side in solid.sides}
    if "coord2map/facade_concrete" in mats and 160 <= lo.z <= 230 and dims[0] > 300 and dims[1] > 300:
        vmf.remove_brush(solid); removed += 1; continue
    if "coord2map/roof" in mats and dims[0] > 1000 and dims[1] > 1000 and lo.z < 500:
        vmf.remove_brush(solid); removed += 1; continue
    if 160 <= lo.z <= 230 and dims[0] > 300 and dims[1] > 300:
        vmf.remove_brush(solid)
        removed += 1
vmf.export(open(dst, "w", encoding="utf8"))
print("removed", removed)


