from collections import Counter
from pathlib import Path
from srctools.vmf import VMF

roots = [Path("reports/decompiled"), Path("reports/thirdparty")]
doors = Counter()
steps = Counter()
ladders = Counter()
instances = Counter()
classes = Counter()
files = 0

for root in roots:
    for p in root.rglob("*.vmf"):
        try:
            vmf = VMF.parse(p)
        except Exception:
            continue
        files += 1
        for ent in vmf.entities:
            cls = ent["classname"].casefold()
            classes[cls] += 1
            if cls == "func_instance":
                instances[str(ent.get("file", ""))] += 1
            if cls in ("func_door", "func_door_rotating"):
                try:
                    lo, hi = ent.get_bbox()
                    doors[(round(hi.x - lo.x), round(hi.y - lo.y), round(hi.z - lo.z))] += 1
                except Exception:
                    pass
            if cls == "func_simpleladder":
                try:
                    lo, hi = ent.get_bbox()
                    ladders[(round(hi.x - lo.x), round(hi.y - lo.y), round(hi.z - lo.z))] += 1
                except Exception:
                    pass
            if cls == "func_detail":
                for s in ent.solids:
                    try:
                        lo, hi = s.get_bbox()
                    except Exception:
                        continue
                    dx, dy, dz = round(hi.x - lo.x), round(hi.y - lo.y), round(hi.z - lo.z)
                    dims = sorted([dx, dy, dz])
                    # 台阶：一维 4-24，一维 8-64，一维 >=48
                    if 4 <= dims[0] <= 24 and 8 <= dims[1] <= 80 and dims[2] >= 48:
                        steps[(dims[0], dims[1])] += 1

print("files", files)
print("\n== func_instance")
for k, n in instances.most_common(20):
    print(n, k)
print("\n== door bbox")
for k, n in doors.most_common(15):
    print(n, k)
print("\n== ladder bbox")
for k, n in ladders.most_common(10):
    print(n, k)
print("\n== step-like func_detail (rise/run)")
for k, n in steps.most_common(20):
    print(n, k)
print("\n== top classes")
for k, n in classes.most_common(25):
    print(n, k)
