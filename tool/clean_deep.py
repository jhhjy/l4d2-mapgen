import sys
from srctools.keyvalues import Keyvalues
from srctools.vmf import VMF

path = sys.argv[1]
text = open(path, encoding="utf8").read()
v = VMF.parse(Keyvalues.parse(text))
removed = 0
for brush in list(v.brushes):
    try:
        if brush.get_bbox()[0].z < -3000:
            v.remove_brush(brush)
            removed += 1
    except Exception:
        pass
with open(path, "w", encoding="utf8") as f:
    v.export(f)
text = open(path, encoding="utf8").read()
for bad in ('"mapversion" "3"', '"mapversion" "4"'):
    text = text.replace(bad, '"mapversion" "2"')
open(path, "w", encoding="utf8").write(text)
print("removed", removed)
