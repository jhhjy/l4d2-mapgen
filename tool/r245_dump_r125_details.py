# -*- coding: utf-8 -*-
"""R245：只读导出旧 BSP 的 r125_detail_* 实体字段。

这些实体在当前 VMF 中不存在，但旧 BSP 仍有；重编译前补回，
避免出生点细节无声消失。本脚本不写 VMF、不编译。
"""
from __future__ import annotations

import json
from pathlib import Path

from srctools.bsp import BSP as BSPFile

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BACKUP = Path(r"D:\L4D2_Work\r245_metro_c1_tactile_20261201-090651")
OLD_BSP = BACKUP / "metro_c1_pre.bsp"
OUT = ROOT / "reports" / "r245_r125_detail_entities.json"


def main() -> int:
    bsp = BSPFile(OLD_BSP)
    rows = []
    for ent in bsp.ents.entities:
        target = str(ent.get("targetname", ""))
        if target.startswith("r125_detail_"):
            rows.append({
                "id": str(ent.get("id", "")),
                "classname": str(ent.get("classname", "")),
                "targetname": target,
                "model": str(ent.get("model", "")),
                "origin": str(ent.get("origin", "")),
                "angles": str(ent.get("angles", "")),
                "solid": str(ent.get("solid", "")),
                "spawnflags": str(ent.get("spawnflags", "")),
                "rendermode": str(ent.get("rendermode", "")),
                "rendercolor": str(ent.get("rendercolor", "")),
                "renderamt": str(ent.get("renderamt", "")),
                "skin": str(ent.get("skin", "")),
                "modelscale": str(ent.get("modelscale", "")),
                "disableshadows": str(ent.get("disableshadows", "")),
                "fademindist": str(ent.get("fademindist", "")),
                "fademaxdist": str(ent.get("fademaxdist", "")),
                "all_keys": dict(ent.items()),
            })
    OUT.write_text(json.dumps({"count": len(rows), "entities": rows}, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"count": len(rows), "entities": rows}, ensure_ascii=False, indent=2))
    print("WROTE", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
