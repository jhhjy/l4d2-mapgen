"""把 R185 维护柜从 prop_dynamic 改为同图已用的 prop_physics，规避实体/模型预缓存类型不匹配。"""
from __future__ import annotations
import struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP = ROOT / "maps" / "campaign" / "metro_c3.bsp"
VMF = ROOT / "maps" / "campaign" / "metro_c3.vmf"
NEW = '''{
"classname" "prop_physics"
"targetname" "r185_metro_c3_wall_cabinet"
"model" "models/props_buildables/small_cabinet.mdl"
"origin" "-930.00 -2040.00 -767.00"
"angles" "0 0 0"
"solid" "6"
"spawnflags" "0"
}'''

raw = bytearray(BSP.read_bytes())
off, ln, ver, four = struct.unpack_from("<iiii", raw, 12)
t = bytes(raw[off:off + ln]).decode("utf8", "ignore")
i = t.find('"targetname" "r185_metro_c3_wall_cabinet"')
if i < 0:
    raise SystemExit("BSP target missing")
s, e = t.rfind("{", 0, i), t.find("}", i)
t = t[:s] + NEW + t[e + 1:]
data = (t.strip() + "\n\x00").encode("utf8")
raw = raw[:off] + data
new_off = len(raw) - len(data)
struct.pack_into("<iiii", raw, 12, new_off, len(data), ver, four)
BSP.write_bytes(raw)
print("BSP size", len(raw), "entlen", len(data))

vt = VMF.read_text(encoding="utf8")
i = vt.find('"targetname" "r185_metro_c3_wall_cabinet"')
if i < 0:
    raise SystemExit("VMF target missing")
s, e = vt.rfind("{", 0, i), vt.find("}", i)
vt = vt[:s] + NEW + vt[e + 1:]
VMF.write_text(vt, encoding="utf8")
print("VMF ok")
