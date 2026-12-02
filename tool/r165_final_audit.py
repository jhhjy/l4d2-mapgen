# -*- coding: utf-8 -*-
"""R165：island_c2 西墙壁挂急救柜终版审计。

核对源 BSP/VMF、游戏 loose BSP、island_campaign.vpk 内 BSP、实体/静态道具、
除 ENTITIES 外 lump 是否不变、实拍与 console。
"""
from __future__ import annotations

import hashlib
import json
import re
import struct
from pathlib import Path

from PIL import Image, ImageChops
from srctools.bsp import BSP as BSPFile, BSP_LUMPS
from srctools.vpk import VPK

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = ROOT / "maps"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
BSP = MAPS / "campaign" / "island_c2.bsp"
VMF = MAPS / "campaign" / "island_c2.vmf"
BACKUP = MAPS / "r165_island_c2_firstaid_20261129-0912"
BASE_BSP = BACKUP / "island_c2.bsp"
BASE_VMF = BACKUP / "island_c2.vmf"
BASE_PACK = BACKUP / "island_campaign.vpk"
GAME_BSP = GAME / "maps" / "island_c2.bsp"
GAME_PACK = GAME / "addons" / "island_campaign.vpk"
PACK = MAPS / "island_campaign.vpk"
LOG = GAME / "console.log"
OUT = ROOT / "reports" / "r165_island_c2_final_audit.json"
FINAL_PNG = ROOT / "reports" / "r165_island_c2_firstaid_final.png"
BEFORE_PNG = ROOT / "reports" / "r165_island_c2_before_up.png"
COMPARE_PNG = ROOT / "reports" / "r165_island_c2_compare.png"
CROP_PNG = ROOT / "reports" / "r165_island_c2_firstaid_crop.png"
ROI = (685, 250, 790, 340)

EXPECTED = {
    "bsp_bytes": 12002372,
    "bsp_sha256": "45BA8D93DFBA71E3E9987F0D4CA339AB288DB2C7146B4519505CA21A95E70675",
    "vmf_bytes": 3127861,
    "vmf_sha256": "BF6351748FB96FDD7C2F9F81F4F9ADD0E0E6C5970294BF3B7A76BFE100F0D0CC",
    "ent": (6829796, 133176),
    "pak": (6962972, 1578423),
    "entity_count": 569,
    "static_prop_count": 173,
    "pack_bytes": 103805053,
    "pack_sha256": "DB3AC6025921DD190BAC747BB0867BBCEED093A35DAD835D75EC4B5C2293204D",
    "pack_entries": 191,
    "name": "r165_island_c2_firstaid",
    "model": "models/props_buildables/small_cabinet_firstaid.mdl",
    "origin": "-2492.50 -2340.00 1300.00",
}
BASE = {
    "bsp_bytes": 12001992,
    "bsp_sha256": "4FA43540D255FF795C631C1DD620A79DA4A8AEAE9C7E00CBAFD34BF7D5D4E459",
    "vmf_bytes": 3127441,
    "vmf_sha256": "EBF20DA90CB2D3C0275D800B1D24376BE08EDCC9D19978E3312DC86430B6791C",
    "entity_count": 568,
    "static_prop_count": 173,
    "pack_sha256": "66EA8820CCB0E87E35652CB2E43066290C9D7A28BEE9BC9BD342597F9CB8800D",
}


def sha(path: Path) -> str:
    """文件 SHA256，统一大写。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def bsp_info(path: Path) -> dict:
    """读取 BSP 头、实体数、静态道具数。"""
    raw = path.read_bytes()
    h = [struct.unpack_from("<iiii", raw, 12 + i * 16) for i in range(64)]
    parsed = BSPFile(str(path))
    return {
        "bytes": len(raw),
        "sha256": sha(path),
        "ent": [h[0][0], h[0][1]],
        "pak": [h[40][0], h[40][1]],
        "entities": len(list(parsed.ents.entities)),
        "static_props": len(list(parsed.props)),
    }


def changed_pixels() -> int:
    """统计 ROI 内前后差异明显的像素，量化新增物。"""
    b = Image.open(BEFORE_PNG).convert("RGB").crop(ROI)
    a = Image.open(FINAL_PNG).convert("RGB").crop(ROI)
    diff = ImageChops.difference(b, a).convert("L")
    return sum(1 for v in diff.getdata() if v > 30)


def main() -> None:
    """生成终版审计 JSON。"""
    info = bsp_info(BSP)
    base = bsp_info(BASE_BSP)
    vmf = VMF.read_bytes()
    game_sha = sha(GAME_BSP)
    pack = VPK(str(PACK))
    pack_names = sorted(pack.filenames())
    pack_bsp = pack["maps/island_c2.bsp"].read()
    base_pack = VPK(str(BASE_PACK))
    base_digest = {n: hashlib.sha256(base_pack[n].read()).hexdigest() for n in base_pack.filenames()}
    changed_entries = [
        n for n in pack_names
        if base_digest.get(n) != hashlib.sha256(pack[n].read()).hexdigest()
    ]

    log = LOG.read_text(encoding="utf-8", errors="ignore") if LOG.exists() else ""
    bad_patterns = re.findall(
        r"This map is not final|missing stringtable dictionary|Error reading material|"
        r"Material not found|not precached|CModelLoader|MapEntity|Engine Error|Leak|"
        r"classname missing|Unable to load|Failed to load", log, re.I
    )

    ents = BSPFile(str(BSP)).ents.entities
    prop = next((e for e in ents if e.get("targetname") == EXPECTED["name"]), None)
    prop_ok = bool(
        prop
        and prop.get("model") == EXPECTED["model"]
        and prop.get("origin") == EXPECTED["origin"]
        and prop.get("solid") == "0"
    )

    # 除 ENTITIES 外，其余 lump 内容应逐字节不变。
    b_new = BSPFile(str(BSP))
    b_old = BSPFile(str(BASE_BSP))
    changed = [
        lump.name for lump in BSP_LUMPS
        if b_new.lumps[lump].data != b_old.lumps[lump].data
    ]

    checks = {
        "bsp_bytes": info["bytes"] == EXPECTED["bsp_bytes"],
        "bsp_sha256": info["sha256"] == EXPECTED["bsp_sha256"],
        "vmf_bytes": len(vmf) == EXPECTED["vmf_bytes"],
        "vmf_sha256": hashlib.sha256(vmf).hexdigest().upper() == EXPECTED["vmf_sha256"],
        "vmf_has_cabinet": EXPECTED["name"].encode() in vmf,
        "ent_layout": tuple(info["ent"]) == EXPECTED["ent"],
        "pak_layout": tuple(info["pak"]) == EXPECTED["pak"],
        "entity_count": info["entities"] == EXPECTED["entity_count"],
        "static_prop_count": info["static_props"] == EXPECTED["static_prop_count"],
        "prop_values": prop_ok,
        "only_entities_changed": changed == ["ENTITIES"],
        "game_loose_matches": game_sha == EXPECTED["bsp_sha256"],
        "game_pack_matches": sha(GAME_PACK) == EXPECTED["pack_sha256"],
        "pack_bytes": PACK.stat().st_size == EXPECTED["pack_bytes"],
        "pack_sha256": sha(PACK) == EXPECTED["pack_sha256"],
        "pack_entries": len(pack_names) == EXPECTED["pack_entries"],
        "pack_changed_entry_only": changed_entries == ["maps/island_c2.bsp"],
        "pack_bsp_matches": hashlib.sha256(pack_bsp).hexdigest().upper() == EXPECTED["bsp_sha256"],
        "backup_exists": BASE_BSP.exists() and BASE_VMF.exists() and BASE_PACK.exists(),
        "console_nonempty": len(log.encode("utf-8")) > 0,
        "no_steam_logon": "No Steam logon" not in log,
        "host_changelevel_zero": "Host_Changelevel" not in log,
        "no_bad_lines": not bad_patterns,
        "final_png_exists": FINAL_PNG.exists(),
        "before_png_exists": BEFORE_PNG.exists(),
        "compare_png_exists": COMPARE_PNG.exists(),
        "crop_png_exists": CROP_PNG.exists(),
        "visible_change": changed_pixels() > 1000,
    }
    audit = {
        "round": "R165",
        "map": "island_c2",
        "change": "wall-mounted first aid cabinet right of the life ring",
        "source": info,
        "baseline": base,
        "vmf": {"bytes": len(vmf), "sha256": hashlib.sha256(vmf).hexdigest().upper()},
        "prop": {
            "name": EXPECTED["name"],
            "model": EXPECTED["model"],
            "origin": EXPECTED["origin"],
            "angles": "0.0 0.0 0.0",
            "solid": 0,
            "model_hull": "(-7.12,-12.49,-0.25)..(6.77,12.77,18.00)",
            "wall_gap_x": 0.38,
        },
        "pack": {
            "bytes": PACK.stat().st_size,
            "sha256": sha(PACK),
            "entries": len(pack_names),
            "changed_vs_backup": changed_entries,
            "game_pack_sha256": sha(GAME_PACK),
        },
        "game": {"loose_sha256": game_sha},
        "console": {
            "bytes": LOG.stat().st_size if LOG.exists() else 0,
            "text_bytes": len(log.encode("utf-8")),
            "bad_lines": bad_patterns,
        },
        "images": {
            "final": str(FINAL_PNG),
            "before": str(BEFORE_PNG),
            "compare": str(COMPARE_PNG),
            "crop": str(CROP_PNG),
            "roi": list(ROI),
            "changed_pixels": changed_pixels(),
        },
        "changed_lumps": changed,
        "checks": checks,
        "all_pass": all(checks.values()),
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
