"""最小验证：在原始城市 VMF 上加一个道路笔刷，检查 vbsp 是否报 no visible sides / 世界包围盒异常。"""
from pathlib import Path
from srctools import VMF, Keyvalues, Vec
from srctools.vmf import Side, Solid

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
SRC = ROOT / "maps" / "r80_colorroad_before" / "skyscraper_c1_before_colorroad_20261127-090055.vmf"
OUT = ROOT / "maps" / "_probe_road.vmf"
v = VMF.parse(Keyvalues.parse(SRC.read_text()))
x0, x1, y0, y1, z0, z1 = 1820, 2180, 900, 4700, 571, 594
sides = [
    Side(v, [Vec(x0,y0,z1), Vec(x1,y0,z1), Vec(x0,y1,z1)], mat="concrete/blacktop_ext_02", lightmap=32),
    Side(v, [Vec(x0,y0,z0), Vec(x0,y1,z0), Vec(x1,y0,z0)], mat="TOOLS/TOOLSNODRAW", lightmap=32),
    Side(v, [Vec(x0,y0,z0), Vec(x0,y0,z1), Vec(x0,y1,z0)], mat="concrete/blend_sidewalk_01", lightmap=32),
    Side(v, [Vec(x1,y0,z0), Vec(x1,y1,z0), Vec(x1,y0,z1)], mat="concrete/blend_sidewalk_01", lightmap=32),
    Side(v, [Vec(x0,y0,z0), Vec(x1,y0,z0), Vec(x0,y0,z1)], mat="concrete/blend_sidewalk_01", lightmap=32),
    Side(v, [Vec(x0,y1,z0), Vec(x0,y1,z1), Vec(x1,y1,z0)], mat="concrete/blend_sidewalk_01", lightmap=32),
]
v.add_brush(Solid(v, sides=sides))
OUT.write_text(str(v.export()))
print("written", OUT)
