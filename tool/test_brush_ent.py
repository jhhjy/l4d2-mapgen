from srctools.vmf import VMF, Entity
from srctools.math import Vec
v = VMF()
face = v.make_prism(Vec(0,0,0), Vec(64,64,16), "tools/toolsnodraw")
ent = Entity(v, {"classname": "func_detail", "targetname": "stairs"}, solids=[face.solid])
v.add_ent(ent)
print("brushes", len(v.brushes), "ents", len(v.entities), "ent solids", len(ent.solids))
v.export("maps/_api_test.vmf")
print("ok")
