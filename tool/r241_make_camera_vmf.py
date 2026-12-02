# -*- coding: utf-8 -*-
"""R241 取证用临时 camera 实体：只在 staging VMF 追加 logic_script，
不修改正式 maze_alone.vmf；随后从 staging BSP 只取 ENTITIES lump。
"""
from __future__ import annotations

import re
import shutil
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
SRC = ROOT / "maps" / "maze_alone.vmf"
STAGE_VMF = ROOT / "maps" / "_r241_camera.vmf"

data = SRC.read_text(encoding="utf-8")
ids = [int(x) for x in re.findall(r'"id"\s+"(\d+)"', data)]
new_id = max(ids) + 1
entity = (
    "entity\n{\n"
    f'\t"id" "{new_id}"\n'
    '\t"classname" "logic_script"\n'
    '\t"origin" "2140 2040 270"\n'
    '\t"vscripts" "r241_camera"\n'
    '\t"spawnflags" "0"\n'
    "\teditor\n\t{\n"
    '\t\t"color" "255 255 255"\n'
    '\t\t"visgroupshown" "1"\n'
    '\t\t"visgroupautoshown" "1"\n'
    '\t\t"logicalpos" "[0 545]"\n'
    "\t}\n}\n"
)
marker = "cameras\n{"
if marker not in data:
    raise RuntimeError("没找到 cameras 标记")
out = data.replace(marker, entity + marker, 1)
STAGE_VMF.write_text(out, encoding="utf-8")
print("stage", STAGE_VMF, STAGE_VMF.stat().st_size, "entity_id", new_id)
