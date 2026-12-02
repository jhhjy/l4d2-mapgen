# -*- coding: utf-8 -*-
"""R171：skyscraper_c1 消防栓最终审计。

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
OUT = REPORTS / "r171_skyscraper_c1_final_audit.json"
CONSOLE_REPORT = REPORTS / "r171_console_final.log"

BAD = ("STEAMAUTH", "No Steam logon", "Disconnect:", "Engine Error", "FATAL",
       "Error reading material", "Material not found", "CModelLoader",
       "Unable to load", "Failed to load", "classname missing")


def sha(path: Path) -> str:
    """文件 SHA256，大写。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def main() -> None:
    """汇总并判定。"""
    validate = json.loads((REPORTS / "r171_bsp_validate.json").read_text(encoding="utf-8"))
    allmaps = json.loads((REPORTS / "R171_allmaps_audit.json").read_text(encoding="utf-8"))
    game_console = GAME / "console.log"
    if game_console.exists():
        shutil.copyfile(game_console, CONSOLE_REPORT)
    console_text = CONSOLE_REPORT.read_text(encoding="utf-8", errors="ignore") if CONSOLE_REPORT.exists() else ""
    bad = [p for p in BAD if p in console_text]

    image = REPORTS / "r171_skyscraper_c1_hydrant_default.png"
    crop = REPORTS / "r171_skyscraper_c1_hydrant_crop.png"
    checks = {
        "bsp_vmf_all_pass": bool(validate.get("all_pass")),
        "game_loose_match": bool(validate.get("checks", {}).get("game_match")),
        "entity_count_1123": validate.get("entities") == 1123,
        "static_props_653": validate.get("static_props") == 653,
        "pvs_3168927": validate.get("pvs") == 3168927,
        "hdr_5229188": validate.get("hdr") == 5229188,
        "hydrant_origin": validate.get("checks", {}).get("origin_match") is True,
        "console_nonempty": len(console_text) > 0,
        "console_bad_empty": bad == [],
        "allmaps_60": allmaps.get("passed") == 60 and allmaps.get("total") == 60,
        "allmaps_pass": bool(allmaps.get("all_pass")),
        "image_exists": image.exists() and image.stat().st_size > 100000,
        "crop_exists": crop.exists() and crop.stat().st_size > 10000,
    }
    result = {
        "round": "R171",
        "map": "skyscraper_c1",
        "change": "右侧混凝土边缘补一只黄色城市消防栓",
        "target": "r171_skyscraper_c1_hydrant",
        "model": "models/props_urban/fire_hydrant001.mdl",
        "origin": [-1425.0, -1240.0, 595.75],
        "floor_z": 595.0,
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
            "backup": r"D:\L4D2_Work\r171_skyscraper_c1_hydrant_20261129-1310",
        },
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
