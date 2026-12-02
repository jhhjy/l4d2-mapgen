from collections import Counter
from pathlib import Path
from srctools.vmf import VMF

roots = [Path("reports/decompiled"), Path("reports/thirdparty")]
classes = {"func_door", "func_door_rotating", "func_simpleladder", "func_precipitation", "func_water", "func_detail"}
stats = {c: Counter() for c in classes}
files = 0
for root in roots:
    for p in root.rglob("*.vmf"):
        try:
            vmf = VMF.parse(p)
        except Exception:
            continue
        files += 1
        for ent in vmf.entities:
            cls = ent["classname"]
            if cls not in classes:
                continue
            try:
                lo, hi = ent.get_bbox()
            except Exception:
                continue
            dims = (round(hi.x - lo.x), round(hi.y - lo.y), round(hi.z - lo.z))
            stats[cls][dims] += 1
print("files", files)
for cls, counter in stats.items():
    print("==", cls, "total", sum(counter.values()))
    for dims, n in counter.most_common(12):
        print(n, dims)
