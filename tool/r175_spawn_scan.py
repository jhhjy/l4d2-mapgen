# -*- coding: utf-8 -*-
"""R175：只读盘点 metro_c3 的全部出生/spawn 类实体，定位 console 警告来源。"""
from __future__ import annotations

import collections
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import r174_bsp_near as entlib

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP = ROOT / "maps" / "campaign" / "metro_c3.bsp"
OUT = ROOT / "reports" / "r175_metro_c3_spawn_scan.json"


def main() -> None:
    """统计含 player/spawn 的实体，并打印完整块。"""
    ents = entlib.parse_blocks(entlib.read_ents(BSP))
    classes = collections.Counter(e.get("classname", "") for e in ents)
    targets = {k: v for k, v in classes.items() if "player" in k or "spawn" in k}
    rows = [e for e in ents if "player" in e.get("classname", "") or "spawn" in e.get("classname", "")]
    result = {"class_counts": targets, "entities": rows}
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
