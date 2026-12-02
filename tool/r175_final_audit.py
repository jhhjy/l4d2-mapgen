# -*- coding: utf-8 -*-
"""R175 最终审计：把结构、实拍、console、15 图巡检、island 回滚合成一份机器可读报告。

审计只读，不修改任何 BSP/VPK。
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
REPORTS = ROOT / "reports"
BACKUP = Path(r"D:\L4D2_Work\r175_metro_c1_trashcan_20261129-1630")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
ORIGINAL_ISLAND_VPK = "608BE504F492120EC385420F618E91C564580447E115B2AA1E5523FED8BEA536"
BAD = (
    "STEAMAUTH", "No Steam logon", "Disconnect:", "Error reading material",
    "Material not found", "not precached", "CModelLoader", "MapEntity",
    "Engine Error", "Leak", "classname missing", "Unable to load", "Failed to load",
)


def sha(path: Path) -> str:
    """文件 SHA256，大写。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def main() -> None:
    """生成最终审计 JSON。"""
    validate = json.loads((REPORTS / "r175_bsp_validate.json").read_text(encoding="utf-8"))
    allmaps = json.loads((REPORTS / "R175_allmaps_audit.json").read_text(encoding="utf-8"))
    console = (REPORTS / "r175_console_final.log").read_text(encoding="utf-8", errors="ignore")
    shot = REPORTS / "r175_metro_c1_bin_full.png"

    bsp = ROOT / "maps" / "campaign" / "metro_c1.bsp"
    game_bsp = GAME / "maps" / "metro_c1.bsp"
    checks = {
        "structure_all_pass": validate.get("all_pass") is True,
        "entity_count_479": validate.get("entities") == 479,
        "static_props_159": validate.get("static_props") == 159,
        "bsp_game_hash_match": sha(bsp) == sha(game_bsp),
        "console_no_bad": not any(p in console for p in BAD),
        "console_bytes_over_6000": len(console.encode("utf-8")) > 6000,
        "screenshot_exists": shot.is_file() and shot.stat().st_size > 100_000,
        "allmaps_60": allmaps.get("passed") == 60 and allmaps.get("total") == 60,
        "island_c3_bsp_rollback": sha(ROOT / "maps" / "campaign" / "island_c3.bsp")
        == "C1FF30092F260AD5BE6593162AD6E9E895FD07185870C748E789E3EFC6D4220B",
        "island_vpk_rollback": sha(ROOT / "maps" / "island_campaign.vpk") == ORIGINAL_ISLAND_VPK,
        "island_game_vpk_rollback": sha(GAME / "addons" / "island_campaign.vpk") == ORIGINAL_ISLAND_VPK,
        "backup_three_files": all((BACKUP / n).is_file() for n in ("bsp.bsp", "vmf.vmf", "game_loose.bsp")),
    }
    report = {
        "round": "R175",
        "map": "metro_c1",
        "target": "r175_metro_c1_trashcan",
        "model": "models/props_interiors/trashcan01.mdl",
        "origin": [-2550.0, 4050.0, -744.5],
        "angles": [0.0, 15.0, 0.0],
        "modelscale": 0.8,
        "classname": "prop_dynamic_override",
        "solid": 0,
        "bsp_bytes": bsp.stat().st_size,
        "bsp_sha256": sha(bsp),
        "vmf_sha256": sha(ROOT / "maps" / "campaign" / "metro_c1.vmf"),
        "entities": validate.get("entities"),
        "static_props": validate.get("static_props"),
        "console_bytes": len(console.encode("utf-8")),
        "allmaps": {"passed": allmaps.get("passed"), "total": allmaps.get("total")},
        "screenshot": str(shot),
        "checks": checks,
        "all_pass": all(checks.values()),
    }
    out = REPORTS / "r175_metro_c1_final_audit.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
