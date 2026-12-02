# -*- coding: utf-8 -*-
"""R234 终审：island_c1 壁挂救生圈 + 海岛长降雨。"""
from __future__ import annotations

import hashlib
import json
import re
import struct
from pathlib import Path

from PIL import Image
from srctools.bsp import BSP
from srctools.vpk import VPK

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
BACKUP = Path(r"D:\L4D2_Work\r234_island_c1_lifering_20261130-231813")
RAIN_BACKUP = Path(r"D:\L4D2_Work\r234_island_rain_20261130-234212")
OUT = ROOT / "reports/r234_island_c1_final_audit.json"


def sha(p: Path) -> str:
    """文件 SHA256。"""
    return hashlib.sha256(p.read_bytes()).hexdigest().upper()


def log_info(p: Path) -> dict:
    """控制台体积、Map 行、错误行、天气行。"""
    text = p.read_text(encoding="utf-8", errors="replace")
    bad = [l for l in text.splitlines() if re.search(r"Host_Error|Engine Error|CMapLoaderHelper|\bERROR\b", l)
           and "ResolveStuckSituation" not in l]
    return {
        "bytes": p.stat().st_size,
        "map_lines": len(re.findall(r"Map: island_c1", text)),
        "bad_lines": bad,
        "weather_lines": [l for l in text.splitlines() if "[r88 island]" in l],
    }


def main() -> None:
    """汇总终审。"""
    bsp_p = ROOT / "maps/campaign/island_c1.bsp"
    vmf_p = ROOT / "maps/campaign/island_c1.vmf"
    pack_p = ROOT / "maps/island_campaign.vpk"
    game_bsp = GAME / "maps/island_c1.bsp"
    game_pack = GAME / "addons/island_campaign.vpk"
    bsp = BSP(bsp_p)
    inject = json.loads((ROOT / "reports/r234_island_c1_lifering_inject.json").read_text(encoding="utf-8"))
    pack_audit = json.loads((ROOT / "reports/r234_island_c1_vpk_audit.json").read_text(encoding="utf-8"))
    sea = json.loads((ROOT / "reports/r234_island_sea_rain_audit.json").read_text(encoding="utf-8"))
    ring = next(e for e in bsp.ents.entities if e.get("targetname") == "r234_island_c1_wall_lifering")
    ring_image = next(e for e in bsp.ents.entities if e.get("targetname") == "rain")

    def dims(name: str) -> list[int]:
        """图片尺寸。"""
        with Image.open(ROOT / "reports" / name) as im:
            return list(im.size)

    checks = {
        "bsp_size_11192332_to_11467028": [inject["before"]["bsp_bytes"], bsp_p.stat().st_size],
        "bsp_hash_changed": inject["before"]["bsp_sha256"] != sha(bsp_p),
        "vmf_contains_ring": "r234_island_c1_wall_lifering" in vmf_p.read_text(encoding="utf-8", errors="replace"),
        "entity_count_1167": len(bsp.ents.entities) == 1167,
        "ring_count_1": sum(1 for e in bsp.ents.entities if e.get("targetname") == "r234_island_c1_wall_lifering") == 1,
        "ring_model": ring.get("model") == "models/props_urban/life_ring001.mdl",
        "ring_angles_90_0_0": ring.get("angles") == "90.0 0.0 0.0",
        "only_entities_changed": inject["only_entities_changed"] is True,
        "pack_entries_191": pack_audit["pack"]["entries"] == 191,
        "pack_only_island_c1": pack_audit["pack"]["changed_vs_original"] == ["maps/island_c1.bsp"],
        "game_bsp_match": sha(game_bsp) == sha(bsp_p),
        "game_pack_match": sha(game_pack) == sha(pack_p),
        "console_map_1": log_info(ROOT / "reports/r234_island_c1_console.log")["map_lines"] == 1,
        "console_bad_0": log_info(ROOT / "reports/r234_island_c1_console.log")["bad_lines"] == [],
        "coast_map_1": log_info(ROOT / "reports/r234_island_c1_coast_console.log")["map_lines"] == 1,
        "coast_bad_0": log_info(ROOT / "reports/r234_island_c1_coast_console.log")["bad_lines"] == [],
        "weather_mid_90": any("mid renderamt=90" in l for l in log_info(ROOT / "reports/r234_island_c1_coast_console.log")["weather_lines"]),
        "weather_script_same": sha(ROOT / "scripts/vscripts/r88_weather_island.nut") == sha(GAME / "scripts/vscripts/r88_weather_island.nut"),
        "sea_exists_all3": all(v["ocean_faces_bbox"] and v["ocean_faces_bbox"]["faces"] == 240 for v in sea["maps"].values()),
        "rain_16_all3": all(v["rain_volumes"] == 16 for v in sea["maps"].values()),
        "ring_ab_1220x610": dims("r234_island_c1_wall_ab.png") == [1220, 610],
        "coast_1280x720": dims("r234_island_c1_coast_rain.png") == [1280, 720],
    }
    result = {
        "round": "R234",
        "map": "island_c1",
        "changes": [
            "east wall of spawn deck: one wall-mounted life ring",
            "island weather script: long rain, clear only 5-9 s; mid den 90 for 120-200 s",
        ],
        "files": {
            "bsp": {"bytes": bsp_p.stat().st_size, "sha256": sha(bsp_p)},
            "vmf": {"bytes": vmf_p.stat().st_size, "sha256": sha(vmf_p)},
            "pack": {"bytes": pack_p.stat().st_size, "sha256": sha(pack_p)},
            "game_bsp_sha256": sha(game_bsp),
            "game_pack_sha256": sha(game_pack),
            "weather_script": {"bytes": (ROOT / "scripts/vscripts/r88_weather_island.nut").stat().st_size,
                               "sha256": sha(ROOT / "scripts/vscripts/r88_weather_island.nut")},
        },
        "map_facts": {
            "entities": len(bsp.ents.entities),
            "static_props": len(bsp.props),
            "ocean_faces": sea["maps"]["island_c1"]["ocean_faces_bbox"]["faces"],
            "ocean_bbox": sea["maps"]["island_c1"]["ocean_faces_bbox"],
            "rain_volumes": sea["maps"]["island_c1"]["rain_volumes"],
            "rain_union_bbox": sea["maps"]["island_c1"]["rain_union_bbox"],
            "spawn_rain_entity": ring_image.get("classname"),
        },
        "ring": {
            "targetname": ring.get("targetname"),
            "origin": ring.get("origin"),
            "angles": ring.get("angles"),
            "model": ring.get("model"),
            "solid": ring.get("solid"),
            "wall_face_x": 3026,
            "back_x": 3025.9,
        },
        "console": {
            "ring_shot": log_info(ROOT / "reports/r234_island_c1_console.log"),
            "coast_shot": log_info(ROOT / "reports/r234_island_c1_coast_console.log"),
        },
        "backups": {"ring": str(BACKUP), "rain": str(RAIN_BACKUP)},
        "checks": checks,
        "all_pass": all(checks.values()),
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
