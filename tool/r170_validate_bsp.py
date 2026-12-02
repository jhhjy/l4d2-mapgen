# -*- coding: utf-8 -*-
"""R170：只读校验 island_c1 新 BSP 与 VPK 中的 BSP。

检查 srctools 是否能完整解析所有 lump、目标汽油桶实体是否唯一、
实体/静态道具计数是否与预期一致；不启动游戏，也不改文件。
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from srctools.bsp import BSP
from srctools.vpk import VPK

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP_PATH = ROOT / "maps" / "campaign" / "island_c1.bsp"
PACK = ROOT / "maps" / "island_campaign.vpk"
OUT = ROOT / "reports" / "r170_bsp_validate.json"


def sha(path: Path) -> str:
    """文件 SHA256，大写。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def main() -> None:
    """解析 BSP/VPK 并输出结构校验。"""
    b = BSP(str(BSP_PATH))
    ents = list(b.ents.entities)
    targets = [e for e in ents if e.get("targetname") == "r170_island_c1_gascan"]
    prop = targets[0] if len(targets) == 1 else {}
    pack = VPK(str(PACK))
    packed_bsp = pack["maps/island_c1.bsp"].read()

    result = {
        "round": "R170",
        "bsp": {"bytes": BSP_PATH.stat().st_size, "sha256": sha(BSP_PATH), "entities": len(ents), "props": len(b.props)},
        "target_count": len(targets),
        "target": {
            "classname": prop.get("classname"),
            "model": prop.get("model"),
            "origin": prop.get("origin"),
            "angles": prop.get("angles"),
            "solid": prop.get("solid"),
        },
        "vpk": {"bytes": PACK.stat().st_size, "entries": len(list(pack.filenames())), "packed_bsp_matches": hashlib.sha256(packed_bsp).hexdigest().upper() == sha(BSP_PATH)},
        "all_parse": len(ents) == 1166 and len(b.props) == 606 and len(targets) == 1,
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()


