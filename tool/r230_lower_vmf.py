# -*- coding: utf-8 -*-
"""R230：把已注入的出生间吸顶灯从 z=-580 降到 z=-590，避免与天花共面。"""
from pathlib import Path

VMF = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\campaign\metro_c1.vmf")
OLD = '"origin" "-2444.37 4026.01 -580"'
NEW = '"origin" "-2444.37 4026.01 -590"'
raw = VMF.read_bytes()
text = raw.decode("utf-8")
count = text.count(OLD)
if count != 1:
    raise SystemExit(f"EXPECTED_1_GOT_{count}")
VMF.write_bytes(text.replace(OLD, NEW, 1).encode("utf-8"))
print("VMF_ORIGIN_LOWERED")
