import sys
from srctools.math import Vec
from srctools.keyvalues import Keyvalues
from srctools.vmf import VMF

start = int(sys.argv[1])
end = int(sys.argv[2])
v = VMF.parse(Keyvalues.parse(open("maps/chengdu_p2.vmf", encoding="utf8").read()))
for b in list(v.brushes[start:end]):
    bb = b.get_bbox()
    mat = b.sides[0].mat
    v.remove_brush(b)
    v.add_brush(v.make_prism(bb[0], bb[1], mat))
with open("maps/_bisect.vmf", "w", encoding="utf8") as f:
    v.export(f)
print("replaced", max(0, end - start))
