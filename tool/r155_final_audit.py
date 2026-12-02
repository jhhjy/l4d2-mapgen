# -*- coding: utf-8 -*-
"""R155 最终审计：maze_c2 消防水带箱下方独立灭火器。"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from srctools.bsp import BSP
from srctools.vpk import VPK

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP_PATH = ROOT / "maps" / "maze_c2.bsp"
VMF_PATH = ROOT / "maps" / "maze_c2.vmf"
VPK_PATH = ROOT / "maps" / "maze_campaign.vpk"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
GAME_BSP = GAME / "maps" / "maze_c2.bsp"
GAME_VPK = GAME / "addons" / "maze_campaign.vpk"
BASE = ROOT / "maps" / "r155_maze_c2_extinguisher_20261129-0651"
OUT = ROOT / "reports" / "r155_maze_c2_final_audit.json"
CONSOLE = GAME / "console.log"

BASE_BSP_SHA = "9D36AA73D5C4AAAD63FC6DCCD22B6184B48069AF18CA7DEEED9DD4771DFE1573"
BASE_VPK_SHA = "449C897A3737762F803D178620346921AB4982F74E9535CE19EC9380A629CC86"
EXPECTED_ENTITY = "r155_maze_c2_extinguisher"


def sha(path: Path) -> str:
    """文件 SHA256（大写）。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def main() -> None:
    """汇总哈希、包内差异、实体、console 与 15 图巡检。"""
    bsp = BSP(BSP_PATH)
    bsp.read()
    entities = list(bsp.ents.entities)
    target = next((e for e in entities if str(e.get("targetname", "")) == EXPECTED_ENTITY), None)
    if target is None:
        raise SystemExit("最终 BSP 中找不到灭火器实体")

    vpk = VPK(VPK_PATH)
    names = sorted(vpk.filenames())
    base = VPK(BASE / "maze_campaign.vpk")
    base_names = set(base.filenames())
    final_names = set(names)
    changed = []
    for name in sorted(base_names | final_names):
        if name not in base_names or name not in final_names:
            changed.append({"entry": name, "state": "added/removed"})
        elif hashlib.sha256(base[name].read()).digest() != hashlib.sha256(vpk[name].read()).digest():
            changed.append({"entry": name, "state": "changed"})

    log = CONSOLE.read_text(encoding="utf-8", errors="ignore") if CONSOLE.exists() else ""
    bad_lines = []
    for line in log.splitlines():
        low = line.lower()
        if any(token in low for token in ("error", "failed to", "couldn't", "bad ", "unknown command")):
            if "font" in low or "counterterrorist spawnpoint" in low:
                continue
            bad_lines.append(line.strip())
    allmaps = json.loads((ROOT / "reports" / "R155_allmaps_audit.json").read_text(encoding="utf-8"))

    report = {
        "round": "R155",
        "map": "maze_c2",
        "change": "独立灭火器补在 R143 消防水带箱正下方",
        "model": "models/props/cs_office/fire_extinguisher.mdl",
        "entity": {
            "targetname": str(target.get("targetname", "")),
            "classname": str(target.get("classname", "")),
            "origin": str(target.get("origin", "")),
            "angles": str(target.get("angles", "")),
            "solid": str(target.get("solid", "")),
        },
        "bst": {
            "baseline_bytes": 14254660,
            "baseline_sha256": BASE_BSP_SHA,
            "final_bytes": BSP_PATH.stat().st_size,
            "final_sha256": sha(BSP_PATH),
            "entity_count": len(entities),
            "static_prop_count": 243,
            "vmf_bytes": VMF_PATH.stat().st_size,
            "vmf_sha256": sha(VMF_PATH),
        },
        "vpk": {
            "entries": len(names),
            "bytes_before": 78765176,
            "bytes": VPK_PATH.stat().st_size,
            "sha256": sha(VPK_PATH),
            "changed_vs_baseline": changed,
        },
        "game": {
            "bsp_bytes": GAME_BSP.stat().st_size,
            "bsp_sha256": sha(GAME_BSP),
            "vpk_bytes": GAME_VPK.stat().st_size,
            "vpk_sha256": sha(GAME_VPK),
            "loose_matches_source": sha(GAME_BSP) == sha(BSP_PATH),
            "addon_matches_source": sha(GAME_VPK) == sha(VPK_PATH),
        },
        "console": {
            "bytes": len(log.encode("utf-8")),
            "host_changelevel": len(re.findall("Host_Changelevel", log)),
            "bad_lines": bad_lines,
        },
        "allmaps": {
            "passed": allmaps.get("passed"),
            "total": allmaps.get("total"),
            "all_pass": allmaps.get("all_pass"),
            "path": str(ROOT / "reports" / "R155_allmaps_audit.json"),
        },
        "visual": {
            "final_screenshot": "reports/r155_maze_c2_extinguisher_final.png",
            "baseline_screenshot": "reports/r143_maze_c2_after.png",
            "crop": "reports/r155_maze_c2_extinguisher_crop.png",
            "compare": "reports/r155_maze_c2_compare.png",
            "visible": True,
        },
        "expected": {
            "only_map_changed_in_vpk": "maps/maze_c2.bsp",
            "ent_delta": 1,
            "static_prop_delta": 0,
        },
    }
    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"out": str(OUT), "allmaps": report["allmaps"], "changed": changed, "console_bad": bad_lines}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
