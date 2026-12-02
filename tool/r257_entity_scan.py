# -*- coding: utf-8 -*-
"""R257：只读列出 skyscraper_c2 正式 BSP 的 logic_script 与天气实体。

确认已有 logic_script 的 vscripts 名称，避免把正式天气脚本误当测试残留；
同时列出 func_precipitation / env_fog_controller 等关键实体数量。
"""
from __future__ import annotations

import hashlib
import json
from collections import Counter
from pathlib import Path

from srctools.bsp import BSP

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP_PATH = ROOT / "maps" / "campaign" / "skyscraper_c2.bsp"
OUT = ROOT / "reports" / "r257_entity_scan.json"


def sha(path: Path) -> str:
    """返回大写 SHA256。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def main() -> int:
    bsp = BSP(BSP_PATH)
    ents = list(bsp.ents.entities)
    classes = Counter(e["classname"] for e in ents)
    scripts = []
    for e in ents:
        if e["classname"] == "logic_script":
            scripts.append({
                "targetname": e.get("targetname", ""),
                "vscripts": e.get("vscripts", ""),
                "origin": e.get("origin", ""),
                "id": e.get("id", ""),
            })
    result = {
        "bsp_bytes": BSP_PATH.stat().st_size,
        "bsp_sha256": sha(BSP_PATH),
        "entities": len(ents),
        "logic_scripts": scripts,
        "class_counts": {
            "logic_script": classes.get("logic_script", 0),
            "func_precipitation": classes.get("func_precipitation", 0),
            "env_fog_controller": classes.get("env_fog_controller", 0),
            "prop_dynamic": classes.get("prop_dynamic", 0),
            "prop_static": classes.get("prop_static", 0),
            "prop_dynamic_override": classes.get("prop_dynamic_override", 0),
        },
        "has_r257_script": any(s["vscripts"] == "r257_bot_probe" for s in scripts),
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
