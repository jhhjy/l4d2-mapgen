import sys
from srctools.keyvalues import Keyvalues
from srctools.vmf import VMF

start = int(sys.argv[1])
end = int(sys.argv[2])
v = VMF.parse(Keyvalues.parse(open("maps/chengdu_p2.vmf", encoding="utf8").read()))
for b in list(v.brushes[start:end]):
    v.remove_brush(b)
with open("maps/_bisect.vmf", "w", encoding="utf8") as f:
    v.export(f)
print("removed", max(0, end - start), "of", len(v.brushes) + max(0, end - start))
