"""R185：把不可见的小柜替换为 metro_c3 已有的候车长椅，沿西墙落地摆放。"""
from __future__ import annotations
import struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP = ROOT / "maps" / "campaign" / "metro_c3.bsp"
VMF = ROOT / "maps" / "campaign" / "metro_c3.vmf"
NEW = '''{
"classname" "prop_dynamic"
"targetname" "r185_metro_c3_wall_bench"
"model" "models/props_trainstation/bench_indoor001a.mdl"
"origin" "-960.00 -2020.00 -747.00"
"angles" "0 0 0"
"solid" "0"
"modelscale" "1.0"
"fadedist" "2000"
"spawnflags" "0"
"rendermode" "0"
}'''

raw = bytearray(BSP.read_bytes())
off, ln, ver, four = struct.unpack_from("<iiii", raw, 12)
t = bytes(raw[off:off + ln]).decode("utf8", "ignore")
i = t.find('"targetname" "r185_metro_c3_wall_cabinet"')
if i < 0:
    raise SystemExit("BSP cabinet target missing")
s, e = t.rfind("{", 0, i), t.find("}", i)
t = t[:s] + NEW + t[e + 1:]
data = (t.strip() + "\n\x00").encode("utf8")
raw = raw[:off] + data
struct.pack_into("<iiii", raw, 12, len(raw) - len(data), len(data), ver, four)
BSP.write_bytes(raw)
print("BSP size", len(raw), "entlen", len(data))

vt = VMF.read_text(encoding="utf8")
i = vt.find('"targetname" "r185_metro_c3_wall_cabinet"')
if i < 0:
    raise SystemExit("VMF cabinet target missing")
s, e = vt.rfind("{", 0, i), vt.find("}", i)
vt = vt[:s] + NEW + vt[e + 1:]
VMF.write_text(vt, encoding="utf8")
print("VMF ok")
