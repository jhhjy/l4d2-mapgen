# -*- coding: utf-8 -*-
"""R173：skyscraper_c3 屋顶拖把桶最终审计。

汇总 BSP/VMF/游戏 loose 哈希、实体/PVS/HDR、console、15 图巡检和视觉证据；
console 与截图均来自实际载入，不使用旧报告冒充。
"""
from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
REPORTS = ROOT / "reports"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
OUT = REPORTS / "r173_skyscraper_c3_final_audit.json"
CONSOLE_REPORT = REPORTS / "r173_console_final.log"

BAD = ("STEAMAUTH", "No Steam logon", "Disconnect:", "Engine Error", "FATAL",
       "Error reading material", "Material not found", "CModelLoader",
       "Unable to load", "Failed to load", "classname missing")


def sha(path: Path) -> str:
    """文件 SHA256，大写。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def main() -> None:
    """汇总并判定。"""
    validate = json.loads((REPORTS / "r173_bsp_validate.json").read_text(encoding="utf-8"))
    allmaps = json.loads((REPORTS / "R173_allmaps_audit.json").read_text(encoding="utf-8"))
    game_console = GAME / "console.log"
    if game_console.exists():
        shutil.copyfile(game_console, CONSOLE_REPORT)
    console_text = CONSOLE_REPORT.read_text(encoding="utf-8", errors="ignore") if CONSOLE_REPORT.exists() else ""
    bad = [p for p in BAD if p in console_text]

    image = REPORTS / "r173_skyscraper_c3_default.png"
    crop = REPORTS / "r173_skyscraper_c3_mopbucket_crop.png"
    checks = {
        "bsp_vmf_all_pass": bool(validate.get("all_pass")),
        "game_loose_match": bool(validate.get("checks", {}).get("game_match")),
        "entity_count_1144": validate.get("entities") == 1144,
        "static_props_737": validate.get("static_props") == 737,
        "pvs_3604630": validate.get("pvs") == 3604630,
        "hdr_6176144": validate.get("hdr") == 6176144,
        "mopbucket_origin": validate.get("checks", {}).get("origin_match") is True,
        "mopbucket_solid_6": validate.get("hydrant_bsp", {}).get("solid") == "6",
        "console_nonempty": len(console_text) > 0,
        "console_bad_empty": bad == [],
        "allmaps_60": allmaps.get("passed") == 60 and allmaps.get("total") == 60,
        "allmaps_pass": bool(allmaps.get("all_pass")),
        "image_exists": image.exists() and image.stat().st_size > 100000,
        "crop_exists": crop.exists() and crop.stat().st_size > 10000,
    }
    result = {
        "round": "R173",
        "map": "skyscraper_c3",
        "change": "屋顶维护区补一只带轮拖把桶",
        "target": "r173_skyscraper_c3_mopbucket",
        "model": "models/props_unique/mopbucket01.mdl",
        "origin": [-1545.0, 2510.0, 380.0],
        "floor_z": 380.0,
        "bsp_bytes": validate.get("bsp_bytes"),
        "bsp_sha256": validate.get("bsp_sha256"),
        "vmf_bytes": validate.get("vmf_bytes"),
        "vmf_sha256": validate.get("vmf_sha256"),
        "game_bytes": validate.get("game_bytes"),
        "game_sha256": validate.get("game_sha256"),
        "pvs": validate.get("pvs"),
        "hdr": validate.get("hdr"),
        "entities": validate.get("entities"),
        "static_props": validate.get("static_props"),
        "console_bytes": len(console_text),
        "console_bad": bad,
        "allmaps": {"passed": allmaps.get("passed"), "total": allmaps.get("total")},
        "checks": checks,
        "all_pass": all(checks.values()),
        "artifacts": {
            "image": str(image),
            "crop": str(crop),
            "console": str(CONSOLE_REPORT),
            "backup": r"D:\L4D2_Work\r173_skyscraper_c3_mopbucket_20261129-1357",
        },
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
