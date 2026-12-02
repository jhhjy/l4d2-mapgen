from srctools.vmf import VMF
from srctools.math import Vec
v = VMF()
face = v.make_prism(Vec(-64, -64, 0), Vec(64, 64, 16), "tools/toolsnodraw")
print(type(face))
print("solid", getattr(face, "solid", None))
print("brushes", len(v.brushes))
v.add_brush(face)
print("after", len(v.brushes))
