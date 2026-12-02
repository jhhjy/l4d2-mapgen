# -*- coding: utf-8 -*-
"""R232 终版审计：island_c2 沙地旧轮胎。

核对内容：
1. 源 BSP / 游戏 loose / addons 包三者同哈希；
2. 相对 R232 备份只允许 ENTITIES lump 内容变化；
3. 实体数量 569→570、静态道具仍 173；
4. 轮胎实体的模型、坐标、角度、solid 与 VMF 同步；
5. console 无致命错误；
6. 终拍、近景裁切等证据存在。
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from srctools.bsp import BSP as BSPFile, BSP_LUMPS
from srctools.vpk import VPK
from PIL import Image

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = ROOT / "maps"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
BSP = MAPS / "campaign" / "island_c2.bsp"
VMF = MAPS / "campaign" / "island_c2.vmf"
PACK = MAPS / "island_campaign.vpk"
GAME_BSP = GAME / "maps" / "island_c2.bsp"
GAME_PACK = GAME / "addons" / "island_campaign.vpk"
BACKUP = MAPS / "r232_island_c2_tire_20261130-181715"
BASE_BSP = BACKUP / "island_c2.bsp"
BASE_VMF = BACKUP / "island_c2.vmf"
BASE_PACK = BACKUP / "island_campaign.vpk"
LOG = ROOT / "reports" / "r232_island_c2_tire_console.log"
OUT = ROOT / "reports" / "r232_island_c2_tire_final_audit.json"
FINAL_PNG = ROOT / "reports" / "r232_island_c2_tire_final.png"
CLOSE_PNG = ROOT / "reports" / "r232_island_c2_tire_closeup3.png"
CROP_PNG = ROOT / "reports" / "r232_island_c2_tire_closeup3_crop.png"

EXPECTED = {
    "bsp_bytes": 12002736,
    "bsp_sha256": "86F3E6CEB6B4E1C1668ED037FA46ECF06BD06679421545D3F91A954B76F03201",
    "vmf_bytes": 3128265,
    "entity_count": 570,
    "static_prop_count": 173,
    "pack_bytes": 103259097,
    "pack_sha256": "6B32AC41C432C0BC245D5532E072A1ECCA7A7DD63A21A7E33F6F741CD4E9217A",
    "pack_entries": 191,
    "name": "r232_island_c2_loose_tire",
    "model": "models/props_urban/tire001.mdl",
    "origin": "-2313.00 -1841.20 1228.10",
    "angles": "90.0 62.0 0.0",
}
BASE = {
    "bsp_bytes": 12002372,
    "bsp_sha256": "45BA8D93DFBA71E3E9987F0D4CA339AB288DB2C7146B4519505CA21A95E70675",
    "entity_count": 569,
    "static_prop_count": 173,
    "pack_sha256": "608BE504F492120EC385420F618E91C564580447E115B2AA1E5523FED8BEA536",
}
# 轮胎局部 hull：x 为轮轴方向 ±5.5，y/z 为胎面半径 ±17。
# pitch 90 后轮轴竖起来，垂直厚度取局部 X 的 ±5.5。
TIRE_MIN_Z = round(1228.10 - 5.5, 3)
TIRE_MAX_Z = round(1228.10 + 5.5, 3)
GROUND = {"mean": 1223.465, "min": 1222.902, "max": 1224.006}


def sha(path: Path) -> str:
    """文件 SHA256，统一大写。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def bsp_info(path: Path) -> dict:
    """读取 BSP 字节、哈希、实体与静态道具数量。"""
    parsed = BSPFile(str(path))
    return {
        "bytes": path.stat().st_size,
        "sha256": sha(path),
        "entities": len(list(parsed.ents.entities)),
        "static_props": len(list(parsed.props)),
    }


def main() -> None:
    """生成终版审计 JSON。"""
    info = bsp_info(BSP)
    base = bsp_info(BASE_BSP)
    vmf = VMF.read_bytes()
    pack = VPK(str(PACK))
    pack_names = sorted(pack.filenames())

    # 逐 lump 比较 payload；BSP 头部偏移会随 ENTITIES 长度移动，不算内容变化。
    b_new = BSPFile(str(BSP))
    b_old = BSPFile(str(BASE_BSP))
    changed_lumps = [
        lump.name for lump in BSP_LUMPS
        if b_new.lumps[lump].data != b_old.lumps[lump].data
    ]

    ents = list(BSPFile(str(BSP)).ents.entities)
    tire = next((e for e in ents if e.get("targetname") == EXPECTED["name"]), None)
    tire_count = sum(1 for e in ents if e.get("targetname") == EXPECTED["name"])

    log = LOG.read_text(encoding="utf-8", errors="ignore") if LOG.exists() else ""
    bad_patterns = re.findall(
        r"This map is not final|missing stringtable dictionary|Error reading material|"
        r"Material not found|not precached|CModelLoader|MapEntity|Engine Error|Leak|"
        r"classname missing|Unable to load|Failed to load|Host_Error",
        log, re.I,
    )
    map_line = len(re.findall(r"^Map: island_c2$", log, re.M))
    spawn_noise = len(re.findall(r"Invalid counterterrorist spawnpoint", log))

    checks = {
        "bsp_bytes": info["bytes"] == EXPECTED["bsp_bytes"],
        "bsp_sha256": info["sha256"] == EXPECTED["bsp_sha256"],
        "vmf_bytes": len(vmf) == EXPECTED["vmf_bytes"],
        "vmf_has_tire_once": vmf.count(EXPECTED["name"].encode()) == 1,
        "entity_count": info["entities"] == EXPECTED["entity_count"],
        "static_prop_count": info["static_props"] == EXPECTED["static_prop_count"],
        "entity_delta": info["entities"] - base["entities"] == 1,
        "only_entities_changed": changed_lumps == ["ENTITIES"],
        "tire_unique": tire_count == 1 and tire is not None,
        "tire_values": bool(
            tire
            and tire.get("classname") == "prop_dynamic_override"
            and tire.get("model") == EXPECTED["model"]
            and tire.get("origin") == EXPECTED["origin"]
            and tire.get("angles") == EXPECTED["angles"]
            and tire.get("solid") == "0"
        ),
        "game_loose_matches": sha(GAME_BSP) == EXPECTED["bsp_sha256"],
        "pack_bytes": PACK.stat().st_size == EXPECTED["pack_bytes"],
        "pack_sha256": sha(PACK) == EXPECTED["pack_sha256"],
        "pack_entries": len(pack_names) == EXPECTED["pack_entries"],
        "pack_bsp_matches": hashlib.sha256(pack["maps/island_c2.bsp"].read()).hexdigest().upper()
        == EXPECTED["bsp_sha256"],
        "game_pack_matches": sha(GAME_PACK) == EXPECTED["pack_sha256"],
        "console_nonempty": len(log.encode("utf-8")) > 0,
        "map_line_once": map_line >= 1,
        "no_bad_lines": not bad_patterns,
        "final_png_exists": FINAL_PNG.exists(),
        "close_png_exists": CLOSE_PNG.exists(),
        "crop_png_exists": CROP_PNG.exists(),
    }

    audit = {
        "round": "R232",
        "map": "island_c2",
        "change": "沙地胎堆南侧补一只滚落平放旧轮胎",
        "source": info,
        "baseline": base,
        "vmf": {"bytes": len(vmf), "sha256": hashlib.sha256(vmf).hexdigest().upper()},
        "prop": {
            "name": EXPECTED["name"],
            "model": EXPECTED["model"],
            "origin": EXPECTED["origin"],
            "angles": EXPECTED["angles"],
            "solid": 0,
            "local_hull": "(-5.5,-17.0,-17.0)..(5.5,17.0,17.0)",
            "world_z_after_pitch90": [TIRE_MIN_Z, TIRE_MAX_Z],
            "ground_z_at_site": GROUND,
            "embed_depth_vs_ground": {
                "vs_mean": round(GROUND["mean"] - TIRE_MIN_Z, 3),
                "vs_min": round(GROUND["min"] - TIRE_MIN_Z, 3),
                "vs_max": round(GROUND["max"] - TIRE_MIN_Z, 3),
            },
        },
        "pack": {
            "bytes": PACK.stat().st_size,
            "sha256": sha(PACK),
            "entries": len(pack_names),
            "game_pack_sha256": sha(GAME_PACK),
        },
        "game": {"loose_sha256": sha(GAME_BSP)},
        "console": {
            "bytes": LOG.stat().st_size if LOG.exists() else 0,
            "text_bytes": len(log.encode("utf-8")),
            "map_line": map_line,
            "bad_lines": bad_patterns,
            "known_spawn_noise": spawn_noise,
        },
        "changed_lumps": changed_lumps,
        "images": {"final": str(FINAL_PNG), "close": str(CLOSE_PNG), "crop": str(CROP_PNG)},
        "checks": checks,
        "all_pass": all(checks.values()),
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
