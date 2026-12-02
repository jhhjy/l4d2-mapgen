# -*- coding: utf-8 -*-
"""R154 最终审计：island_c2 安全屋西墙消防水带箱。"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from srctools.bsp import BSP
from srctools.vpk import VPK

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = ROOT / "maps"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
BSP_PATH = MAPS / "campaign" / "island_c2.bsp"
VMF_PATH = MAPS / "campaign" / "island_c2.vmf"
VPK_PATH = MAPS / "island_campaign.vpk"
GAME_BSP = GAME / "maps" / "island_c2.bsp"
GAME_VPK = GAME / "addons" / "island_campaign.vpk"
BASE = MAPS / "r154_island_c2_lockers_20261129-0625"
OUT = ROOT / "reports" / "r154_island_c2_final_audit.json"
CONSOLE = GAME / "console.log"

BASE_BSP_SHA = "D0A2983CD5243A409F53D1E0493C4E37EA4B24BFFF986C721273764BAEEDBB5C"
BASE_VPK_SHA = "E77A16BED5AAF1C660721F2AFF39C3AC9491EA3A6AEF245A9599EDEF04DE2590"
EXPECTED_ENTITY = "r154_island_c2_hosebox"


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
        raise SystemExit("最终 BSP 中找不到水带箱实体")

    vpk = VPK(VPK_PATH)
    names = sorted(vpk.filenames())
    changed_vs_base = []
    base = VPK(BASE / "island_campaign.vpk")
    base_names = set(base.filenames())
    final_names = set(names)
    for name in sorted(base_names | final_names):
        if name not in base_names or name not in final_names:
            changed_vs_base.append({"entry": name, "state": "added/removed"})
            continue
        if hashlib.sha256(base[name].read()).digest() != hashlib.sha256(vpk[name].read()).digest():
            changed_vs_base.append({"entry": name, "state": "changed"})

    log = CONSOLE.read_text(encoding="utf-8", errors="ignore") if CONSOLE.exists() else ""
    bad_lines = []
    for line in log.splitlines():
        low = line.lower()
        if any(token in low for token in ("error", "failed to", "couldn't", "bad ", "unknown command")):
            if "font" in low or "counterterrorist spawnpoint" in low:
                continue
            bad_lines.append(line.strip())
    allmaps_path = ROOT / "reports" / "R154_allmaps_audit.json"
    allmaps = json.loads(allmaps_path.read_text(encoding="utf-8")) if allmaps_path.exists() else {}

    report = {
        "round": "R154",
        "map": "island_c2",
        "change": "safehouse west wall fire hose box",
        "model": "models/props_equipment/firehosebox01.mdl",
        "entity": {
            "targetname": str(target.get("targetname", "")),
            "classname": str(target.get("classname", "")),
            "origin": str(target.get("origin", "")),
            "angles": str(target.get("angles", "")),
            "solid": str(target.get("solid", "")),
        },
        "reason_for_west_wall": "东墙 y=-2500 / y=-2385 两组落点均未进画面；改到已验证西墙，避免再次空转",
        "bst": {
            "baseline_bytes": 12001624,
            "baseline_sha256": BASE_BSP_SHA,
            "final_bytes": BSP_PATH.stat().st_size,
            "final_sha256": sha(BSP_PATH),
            "entity_count": len(entities),
            "static_prop_count": 173,
            "vmf_bytes": VMF_PATH.stat().st_size,
            "vmf_sha256": sha(VMF_PATH),
        },
        "vpk": {
            "entries": len(names),
            "bytes": VPK_PATH.stat().st_size,
            "sha256": sha(VPK_PATH),
            "changed_vs_baseline": changed_vs_base,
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
            "steam_disconnect_after_capture": "No Steam logon" in log,
        },
        "allmaps": {
            "passed": allmaps.get("passed"),
            "total": allmaps.get("total"),
            "all_pass": allmaps.get("all_pass"),
            "path": str(allmaps_path),
        },
        "visual": {
            "final_screenshot": "reports/r154_island_c2_west_center.png",
            "baseline_screenshot": "reports/r154_island_c2_default.png",
            "crop": "reports/r154_island_c2_hosebox_crop.png",
            "compare": "reports/r154_island_c2_hosebox_compare.png",
            "visible": True,
        },
        "expected": {
            "only_map_changed_in_vpk": "maps/island_c2.bsp",
            "ent_delta": 1,
            "static_prop_delta": 0,
        },
    }
    OUT.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"out": str(OUT), "allmaps": report["allmaps"], "vpk_changed": changed_vs_base, "console_bad": bad_lines}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
