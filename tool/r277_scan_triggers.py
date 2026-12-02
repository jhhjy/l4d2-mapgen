# -*- coding: utf-8 -*-
"""R277：列出 maze_c3 正式 BSP 里可能触发换关的实体（只读）。

输出 trigger_changelevel / logic_auto / logic_relay 等与 changelevel 相关的实体键值，
用于制作“不换关”的 NAV 生成探针；不改任何文件。
"""
from __future__ import annotations

import json
from pathlib import Path

from srctools.bsp import BSP

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP_PATH = ROOT / "maps" / "maze_c3.bsp"
OUT = ROOT / "reports" / "r277_bsp_trigger_scan.json"

WANT = {"trigger_changelevel", "logic_auto", "logic_relay", "point_servercommand", "env_global"}


def main() -> int:
    bsp = BSP(BSP_PATH)
    ents = list(bsp.ents.entities)
    rows = []
    for e in ents:
        cn = e.get("classname", "")
        if cn in WANT:
            keys = {k: v for k, v in e.items() if k != "classname"}
            rows.append({"classname": cn, "keys": keys})
    result = {"bsp": str(BSP_PATH), "entities_total": len(ents), "matched": rows}
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
