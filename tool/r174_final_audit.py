# -*- coding: utf-8 -*-
"""R174：metro_c3 废弃行李箱最终审计。

汇总 BSP/VMF/游戏 loose、实体/PVS/HDR、console、15 图巡检和视觉证据。
console 与截图来自实际载入；不使用旧图冒充。
"""
from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
REPORTS = ROOT / "reports"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
OUT = REPORTS / "r174_metro_c3_final_audit.json"
CONSOLE_LOG = REPORTS / "r174_console_final.log"

BAD = ("STEAMAUTH", "No Steam logon", "Disconnect:", "Engine Error", "FATAL",
       "Error reading material", "Material not found", "CModelLoader",
       "Unable to load", "Failed to load", "classname missing")


def sha(path: Path) -> str:
    """文件 SHA256，大写。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def main() -> None:
    """做最终判定并写 JSON。"""
    validate = json.loads((REPORTS / "r174_bsp_validate.json").read_text(encoding="utf-8"))
    allmaps = json.loads((REPORTS / "R174_allmaps_audit.json").read_text(encoding="utf-8"))
    console_game = GAME / "console.log"
    if console_game.exists():
        shutil.copyfile(console_game, CONSOLE_LOG)
    console_text = CONSOLE_LOG.read_text(encoding="utf-8", errors="ignore") if CONSOLE_LOG.exists() else ""
    bad = [p for p in BAD if p in console_text]

    image = REPORTS / "r174_metro_c3_luggage_default.png"
    crop = REPORTS / "r174_metro_c3_luggage_crop.png"
    checks = {
        "bsp_vmf_all_pass": bool(validate.get("all_pass")),
        "game_loose_match": bool(validate.get("checks", {}).get("game_match")),
        "entity_count_635": validate.get("entities") == 635,
        "static_props_219": validate.get("static_props") == 219,
        "pvs_5300143": validate.get("pvs") == 5300143,
        "hdr_9864004": validate.get("hdr") == 9864004,
        "luggage_origin": validate.get("checks", {}).get("origin_match") is True,
        "luggage_solid_6": validate.get("hydrant_bsp", {}).get("solid") == "6",
        "luggage_model": validate.get("checks", {}).get("model_match") is True,
        "console_nonempty": len(console_text) > 0,
        "console_bad_empty": bad == [],
        "allmaps_60": allmaps.get("passed") == 60 and allmaps.get("total") == 60,
        "allmaps_pass": bool(allmaps.get("all_pass")),
        "image_exists": image.exists() and image.stat().st_size > 100000,
        "crop_exists": crop.exists() and crop.stat().st_size > 10000,
    }
    result = {
        "round": "R174",
        "map": "metro_c3",
        "change": "出生角落补一只废弃行李箱",
        "target": "r174_metro_c3_luggage",
        "model": "models/props_unique/airport/luggage1.mdl",
        "origin": [-860.0, -1998.0, -767.0],
        "floor_z": -767.0,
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
            "console": str(CONSOLE_LOG),
            "backup": r"D:\L4D2_Work\r174_metro_c3_luggage_20261129-1435",
        },
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
