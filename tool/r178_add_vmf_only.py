# R178：只向 VMF 追加水桶实体，保留原始字节与换行
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF = ROOT / "maps" / "maze_alone.vmf"
TARGET = "r178_maze_alone_clearbucket"
BLOCK = (
    "entity\r\n{\r\n"
    '"id" "990179"\r\n'
    '"classname" "prop_dynamic"\r\n'
    f'"targetname" "{TARGET}"\r\n'
    '"model" "models/props_junk/metalbucket01a.mdl"\r\n'
    '"origin" "1965.00 -45.00 9.10"\r\n'
    '"angles" "0.00 25.00 0.00"\r\n'
    '"solid" "0"\r\n'
    '"modelscale" "1.0"\r\n'
    '"spawnflags" "0"\r\n'
    '"rendermode" "0"\r\n'
    "}\r\n"
)

raw = VMF.read_bytes()
if TARGET.encode("ascii") in raw:
    raise SystemExit("VMF 已存在目标")
if not raw.endswith(b"\n"):
    raw += b"\r\n"
VMF.write_bytes(raw + BLOCK.encode("utf-8"))
print(VMF.stat().st_size)
