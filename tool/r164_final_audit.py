# -*- coding: utf-8 -*-
"""R164：metro_c2 中央拉杆箱终版审计。

核对源 BSP/VMF、游戏 loose BSP、实体/静态道具数量、除 ENT 外 lump 是否不变、
实拍图、对照图与 console 错误。
"""
from __future__ import annotations

import hashlib
import json
import re
import struct
from pathlib import Path

from PIL import Image, ImageChops
from srctools.bsp import BSP as BSPFile, BSP_LUMPS

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = ROOT / "maps"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
BSP = MAPS / "campaign" / "metro_c2.bsp"
VMF = MAPS / "campaign" / "metro_c2.vmf"
BACKUP = MAPS / "r164_metro_c2_suitcase_20261129-0845"
BASE_BSP = BACKUP / "metro_c2.bsp"
BASE_VMF = BACKUP / "metro_c2.vmf"
GAME_BSP = GAME / "maps" / "metro_c2.bsp"
LOG = GAME / "console.log"
OUT = ROOT / "reports" / "r164_metro_c2_final_audit.json"
FINAL_PNG = ROOT / "reports" / "r164_metro_c2_suitcase_final.png"
BEFORE_PNG = ROOT / "reports" / "r164_metro_c2_before.png"
COMPARE_PNG = ROOT / "reports" / "r164_metro_c2_compare.png"
CROP_PNG = ROOT / "reports" / "r164_metro_c2_suitcase_crop.png"
ROI = (485, 120, 735, 315)

EXPECTED = {
    "bsp_bytes": 24196891,
    "bsp_sha256": "A838F8A0F142D60278392639A4566D8DD07579BB40D63263365A20281055D8CF",
    "vmf_bytes": 5577248,
    "vmf_sha256": "1A749B71A47E90463B21138A839A8CD5521F321A7D210A613E38727C4C7060F9",
    "ent": (21458501, 115376),
    "pak": (21573877, 2623014),
    "entity_count": 712,
    "static_prop_count": 217,
    "prop_name": "r164_metro_c2_suitcase",
    "model": "models/props_unique/airport/luggage3.mdl",
    "origin": "-3800.00 2790.00 -745.00",
}
BASE = {
    "bsp_bytes": 24196524,
    "bsp_sha256": "34DCE467EE167852EE0F211F3D8DF7EF6855AD539DD0784F1F21FC93B441538C",
    "vmf_bytes": 5576840,
    "vmf_sha256": "84073A71502A86DD1B1B500E5EB02569C7969CBAF1D1456638A7EEE4473996A1",
    "entity_count": 711,
    "static_prop_count": 217,
}


def sha(path: Path) -> str:
    """文件 SHA256，统一大写。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def bsp_info(path: Path) -> dict:
    """读取 BSP 头、实体数、静态道具数。"""
    raw = path.read_bytes()
    h = [struct.unpack_from("<iiii", raw, 12 + i * 16) for i in range(64)]
    return {
        "bytes": len(raw),
        "sha256": sha(path),
        "ent": [h[0][0], h[0][1]],
        "pak": [h[40][0], h[40][1]],
        "entities": len(list(BSPFile(str(path)).ents.entities)),
        "static_props": len(list(BSPFile(str(path)).props)),
    }


def changed_pixels() -> int:
    """统计 ROI 内前后差异明显的像素，量化新增物。"""
    b = Image.open(BEFORE_PNG).convert("RGB").crop(ROI)
    a = Image.open(FINAL_PNG).convert("RGB").crop(ROI)
    diff = ImageChops.difference(b, a).convert("L")
    return sum(1 for v in diff.getdata() if v > 35)


def main() -> None:
    """生成终版审计 JSON。"""
    info = bsp_info(BSP)
    base = bsp_info(BASE_BSP)
    vmf = VMF.read_bytes()
    game_sha = sha(GAME_BSP)
    log = LOG.read_text(encoding="utf-8", errors="ignore") if LOG.exists() else ""
    bad_patterns = re.findall(
        r"This map is not final|missing stringtable dictionary|Error reading material|"
        r"Material not found|not precached|CModelLoader|MapEntity|Engine Error|Leak|"
        r"classname missing", log, re.I
    )

    ents = BSPFile(str(BSP)).ents.entities
    prop = next((e for e in ents if "targetname" in e and e["targetname"] == EXPECTED["prop_name"]), None)
    prop_ok = bool(prop and prop["model"] == EXPECTED["model"] and prop["origin"] == EXPECTED["origin"] and prop["solid"] == "0")

    # 除 ENTITIES 外，其余 lump 内容应逐字节不变；PAKFILE 仅移动偏移，内容相同。
    b_new = BSPFile(str(BSP))
    b_old = BSPFile(str(BASE_BSP))
    changed = []
    for lump in BSP_LUMPS:
        if b_new.lumps[lump].data != b_old.lumps[lump].data:
            changed.append(lump.name)

    checks = {
        "bsp_bytes": info["bytes"] == EXPECTED["bsp_bytes"],
        "bsp_sha256": info["sha256"] == EXPECTED["bsp_sha256"],
        "vmf_bytes": len(vmf) == EXPECTED["vmf_bytes"],
        "vmf_sha256": hashlib.sha256(vmf).hexdigest().upper() == EXPECTED["vmf_sha256"],
        "vmf_has_suitcase": EXPECTED["prop_name"].encode() in vmf,
        "ent_layout": tuple(info["ent"]) == EXPECTED["ent"],
        "pak_layout": tuple(info["pak"]) == EXPECTED["pak"],
        "entity_count": info["entities"] == EXPECTED["entity_count"],
        "static_prop_count": info["static_props"] == EXPECTED["static_prop_count"],
        "prop_values": prop_ok,
        "only_entities_changed": changed == ["ENTITIES"],
        "game_loose_matches": game_sha == EXPECTED["bsp_sha256"],
        "backup_exists": BASE_BSP.exists() and BASE_VMF.exists(),
        "no_campaign_vpk": not (MAPS / "metro_campaign.vpk").exists(),
        "console_nonempty": len(log.encode("utf-8")) > 0,
        "host_changelevel_zero": "Host_Changelevel" not in log,
        "no_bad_lines": not bad_patterns,
        "final_png_exists": FINAL_PNG.exists(),
        "before_png_exists": BEFORE_PNG.exists(),
        "compare_png_exists": COMPARE_PNG.exists(),
        "crop_png_exists": CROP_PNG.exists(),
        "visible_change": changed_pixels() > 1000,
    }
    audit = {
        "round": "R164",
        "map": "metro_c2",
        "change": "single tan hard-shell suitcase at the centre of the waiting room floor",
        "source": info,
        "baseline": base,
        "vmf": {"bytes": len(vmf), "sha256": hashlib.sha256(vmf).hexdigest().upper()},
        "prop": {
            "name": EXPECTED["prop_name"],
            "model": EXPECTED["model"],
            "origin": EXPECTED["origin"],
            "angles": "0.0 0.0 0.0",
            "solid": 0,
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
