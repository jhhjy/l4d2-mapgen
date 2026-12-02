from pathlib import Path
from srctools import VMF, Keyvalues, Vec
from srctools.vmf import Side, Solid

src = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\_exp_a_box.vmf")
vmf = VMF.parse(Keyvalues.parse(src.read_text()))

def box(x0, y0, z0, x1, y1, z1, top_mat, side_mat, bottom_mat="TOOLS/TOOLSNODRAW"):
    sides = []
    sides.append(Side(vmf, [Vec(x0, y0, z1), Vec(x1, y0, z1), Vec(x0, y1, z1)], mat=top_mat))
    sides.append(Side(vmf, [Vec(x0, y0, z0), Vec(x0, y1, z0), Vec(x1, y0, z0)], mat=bottom_mat))
    sides.append(Side(vmf, [Vec(x0, y0, z0), Vec(x0, y0, z1), Vec(x0, y1, z0)], mat=side_mat))
    sides.append(Side(vmf, [Vec(x1, y0, z0), Vec(x1, y1, z0), Vec(x1, y0, z1)], mat=side_mat))
    sides.append(Side(vmf, [Vec(x0, y0, z0), Vec(x1, y0, z0), Vec(x0, y0, z1)], mat=side_mat))
    sides.append(Side(vmf, [Vec(x0, y1, z0), Vec(x0, y1, z1), Vec(x1, y1, z0)], mat=side_mat))
    return Solid(vmf, sides=sides)

solid = box(-100, -100, 0, 100, 100, 100, "concrete/blacktop_ext_02", "concrete/blend_sidewalk_01")
vmf.add_brush(solid)
out = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\_box_add_test.vmf")
out.write_text(str(vmf.export()))
print("written", out, "brushes", len(vmf.brushes))
