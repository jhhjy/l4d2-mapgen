# -*- coding: utf-8 -*-
"""R238：调整临时相机高度与俯角。"""
from pathlib import Path

VMF = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\campaign\wheat_c1.vmf")
s = VMF.read_text(encoding="utf-8")
old_origin = '"origin" "-5855.28 -5855.28 1730"'
new_origin = '"origin" "-5855.28 -5855.28 1500"'
old_angles = '"angles" "-6 45 0"'
new_angles = '"angles" "18 45 0"'
if old_origin not in s or old_angles not in s:
    raise SystemExit("相机字段未找到")
s = s.replace(old_origin, new_origin, 1).replace(old_angles, new_angles, 1)
VMF.write_text(s, encoding="utf-8")
print("ok")
