# -*- coding: utf-8 -*-
"""R172：从当前 R171 源文件重建 r171_bsp_validate.json。

R172 校验脚本因沿用旧输出文件名，误覆盖了 R171 校验报告；本脚本只读
R171 的 BSP/VMF，按同样检查项重建，不修改任何地图。
"""
from __future__ import annotations

import hashlib
import json
import struct
from pathlib import Path

from srctools.bsp import BSP, BSP_LUMPS
from srctools.vmf import VMF

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
BSP_PATH = ROOT / "maps" / "campaign" / "skyscraper_c1.bsp"
VMF_PATH = ROOT / "maps" / "campaign" / "skyscraper_c1.vmf"
GAME_BSP = GAME / "maps" / "skyscraper_c1.bsp"
OUT = ROOT / "reports" / "r171_bsp_validate.json"

TARGET = "r171_skyscraper_c1_hydrant"
EXPECTED_ENTITIES = 1123
EXPECTED_PROPS = 653
EXPECTED_PVS = 3168927
EXPECTED_HDR = 5229188


def sha(path: Path) -> str:
    """文件 SHA256，大写。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def main() -> None:
    """重建 R171 校验报告并保留再生标记。"""
    bsp = BSP(str(BSP_PATH))
    ents = list(bsp.ents.entities)
    props = list(bsp.props)
    targets = [e for e in ents if e.get("targetname") == TARGET]
    vmf = VMF.parse(str(VMF_PATH))
    vmf_targets = [e for e in vmf.entities if e.get("targetname") == TARGET]
    pvs = len(bsp.lumps[BSP_LUMPS.VISIBILITY].data)
    hdr = len(bsp.lumps[BSP_LUMPS.HDR if hasattr(BSP_LUMPS, "HDR") else BSP_LUMPS.LIGHTING_HDR].data)

    checks = {
        "bsp_parse": True,
        "entity_count": len(ents) == EXPECTED_ENTITIES,
        "static_props": len(props) == EXPECTED_PROPS,
        "pvs": pvs == EXPECTED_PVS,
        "hdr": hdr == EXPECTED_HDR,
        "bsp_target_unique": len(targets) == 1,
        "vmf_target_unique": len(vmf_targets) == 1,
        "origin_match": bool(targets and vmf_targets and targets[0].get("origin") == vmf_targets[0].get("origin") == "-1425.00 -1240.00 595.75"),
        "class_match": bool(targets and vmf_targets and targets[0].get("classname") == vmf_targets[0].get("classname") == "prop_dynamic_override"),
        "model_match": bool(targets and vmf_targets and targets[0].get("model") == vmf_targets[0].get("model") == "models/props_urban/fire_hydrant001.mdl"),
        "game_match": sha(GAME_BSP) == sha(BSP_PATH),
    }
    checks["all_pass"] = all(v for k, v in checks.items() if k != "all_pass")

    result = {
        "round": "R171",
        "map": "skyscraper_c1",
        "target": TARGET,
        "checks": checks,
        "entities": len(ents),
        "static_props": len(props),
        "pvs": pvs,
        "hdr": hdr,
        "bsp_bytes": BSP_PATH.stat().st_size,
        "bsp_sha256": sha(BSP_PATH),
        "game_bytes": GAME_BSP.stat().st_size,
        "game_sha256": sha(GAME_BSP),
        "vmf_bytes": VMF_PATH.stat().st_size,
        "vmf_sha256": sha(VMF_PATH),
        "hydrant_bsp": dict(targets[0]) if targets else None,
        "hydrant_vmf": dict(vmf_targets[0]) if vmf_targets else None,
        "all_pass": checks["all_pass"],
        "regenerated_by": "R172 repair；原始报告被 r172_validate.py 同名输出覆盖后，按当前 R171 源重建",
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"all_pass": result["all_pass"], "checks": checks}, ensure_ascii=False))


if __name__ == "__main__":
    main()
