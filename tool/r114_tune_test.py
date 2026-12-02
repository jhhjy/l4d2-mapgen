# -*- coding: utf-8 -*-
"""R114 第二轮灯光强度测试：只调两盏已命名低位补光。"""
from pathlib import Path

from srctools import VMF
from srctools.bsp import BSP

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
SRC_VMF = ROOT / "maps" / "_r114_metro_c3.vmf"
SRC_BSP = ROOT / "maps" / "_r114_metro_c3.bsp"
OUT_VMF = ROOT / "maps" / "_r114_test.vmf"
OUT_BSP = ROOT / "maps" / "_r114_test.bsp"

TARGETS = {
    "r89_metro_fill_b": {"old_light": "228 214 196 255", "new_light": "255 196 150 255", "old_b": "2", "new_b": "5"},
    "r89_metro_fill_d": {"old_light": "228 214 196 255", "new_light": "255 196 150 255", "old_b": "1", "new_b": "3"},
}


def patch_entity(ent, name, spec):
    if ent.get("_light") == spec["old_light"]:
        ent["_light"] = spec["new_light"]
    elif ent.get("_light") == spec["new_light"]:
        pass
    else:
        raise RuntimeError(f"{name}: 意外 _light={ent.get('_light')!r}")
    if ent.get("brightness") == spec["old_b"]:
        ent["brightness"] = spec["new_b"]
    elif ent.get("brightness") == spec["new_b"]:
        pass
    else:
        raise RuntimeError(f"{name}: 意外 brightness={ent.get('brightness')!r}")


vmf = VMF.parse(SRC_VMF)
for name, spec in TARGETS.items():
    ents = [e for e in vmf.entities if e.get("targetname") == name]
    if len(ents) != 1:
        raise RuntimeError(f"VMF {name}: {len(ents)} 个实体")
    patch_entity(ents[0], name, spec)

bsp = BSP(SRC_BSP)
for name, spec in TARGETS.items():
    ents = [e for e in bsp.ents.entities if e.get("targetname") == name]
    if len(ents) != 1:
        raise RuntimeError(f"BSP {name}: {len(ents)} 个实体")
    patch_entity(ents[0], name, spec)

with OUT_VMF.open("w", encoding="utf-8", newline="\n") as handle:
    vmf.export(handle)
bsp.save(OUT_BSP)
print({"vmf": (OUT_VMF.stat().st_size, OUT_VMF.read_text(encoding="utf-8", errors="replace").count("entity")), "bsp": OUT_BSP.stat().st_size})
