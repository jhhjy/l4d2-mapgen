# -*- coding: utf-8 -*-
"""R237：把临时相机脚本原点降到旧天空盒内。"""
from pathlib import Path

VMF = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\campaign\island_c3.vmf")
data = VMF.read_bytes().replace(b'"origin" "0 0 5417"', b'"origin" "0 0 5000"', 1)
VMF.write_bytes(data)
print("bytes", len(data))
