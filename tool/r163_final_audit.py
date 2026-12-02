# -*- coding: utf-8 -*-
"""R163：skyscraper_c1 酒店行李推车终版审计。

核对源 BSP/VMF、游戏 loose BSP、实体/静态道具数量、除 ENT/PAK 外 lump 是否不变、
实拍图与 console 错误。
"""
from __future__ import annotations

import hashlib
import json
import re
import struct
from pathlib import Path

from PIL import Image
from srctools.bsp import BSP as BSPFile, BSP_LUMPS

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = ROOT / "maps"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
BSP = MAPS / "campaign" / "skyscraper_c1.bsp"
VMF = MAPS / "campaign" / "skyscraper_c1.vmf"
BACKUP = MAPS / "r163_skyscraper_c1_hotelcart_20261129-0820"
BASE_BSP = BACKUP / "skyscraper_c1.bsp"
BASE_VMF = BACKUP / "skyscraper_c1.vmf"
GAME_BSP = GAME / "maps" / "skyscraper_c1.bsp"
LOG = GAME / "console.log"
OUT = ROOT / "reports" / "r163_skyscraper_c1_final_audit.json"
FINAL_PNG = ROOT / "reports" / "r163_skyscraper_c1_hotelcart_up2.png"
BEFORE_PNG = ROOT / "reports" / "r163_skyscraper_c1_before_up.png"
CROP_PNG = ROOT / "reports" / "r163_skyscraper_c1_hotelcart_crop.png"

EXPECTED = {
    "bsp_bytes": 20444321,
    "bsp_sha256": "FC428A3FD8E649DDABFC686DB07038C8D155E36253F444E380C687A4814497DA",
    "vmf_bytes": 5379642,
    "vmf_sha256": "3F27334576EF401AA677E7543F66CA81E1A69A5178F1E221A7156CD0013C90FE",
    "ent": (18617136, 248744),
    "pak": (18865880, 1578441),
    "entity_count": 1122,
    "static_prop_count": 653,
    "prop_name": "r163_skyscraper_c1_hotelcart",
    "model": "models/props_interiors/hotel_cart.mdl",
    "origin": "-1460.00 -1240.00 596.00",
}
BASE = {
    "bsp_bytes": 20443949,
    "bsp_sha256": "501E4A3E19E7357AE03C8077CDCF0F1D662310561A8F24D6968F17E354529E7B",
    "vmf_bytes": 5379230,
    "vmf_sha256": "864E01E1430F3188DECD5E0492CB391ECFF25E173C218033260D9C6AEAFC78D0",
    "entity_count": 1121,
    "static_prop_count": 653,
}
ROI = (760, 30, 1160, 320)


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


def yellow_count(path: Path) -> int:
    """统计 ROI 内黄袋像素，量化新增物。"""
    image = Image.open(path).convert("RGB").crop(ROI)
    count = 0
    for r, g, b in image.getdata():
        if r > 135 and g > 105 and b < 95 and r > g + 8:
            count += 1
    return count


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

    ent_text = BSPFile(str(BSP)).ents.entities
    prop = next((e for e in ent_text if "targetname" in e and e["targetname"] == EXPECTED["prop_name"]), None)
    prop_ok = bool(prop and prop["model"] == EXPECTED["model"] and prop["origin"] == EXPECTED["origin"] and prop["solid"] == "0")

    # 除 ENTITIES 和 PAKFILE 外，全部 lump 内容应逐字节不变；PAKFILE 只可能移动偏移。
    b_new = BSPFile(str(BSP))
    b_old = BSPFile(str(BASE_BSP))
    changed = []
    for lump in BSP_LUMPS:
        data_new = b_new.lumps[lump].data
        data_old = b_old.lumps[lump].data
        if data_new != data_old:
            changed.append(lump.name)

    checks = {
        "bsp_bytes": info["bytes"] == EXPECTED["bsp_bytes"],
        "bsp_sha256": info["sha256"] == EXPECTED["bsp_sha256"],
        "vmf_bytes": len(vmf) == EXPECTED["vmf_bytes"],
        "vmf_sha256": hashlib.sha256(vmf).hexdigest().upper() == EXPECTED["vmf_sha256"],
        "vmf_has_cart": EXPECTED["prop_name"].encode() in vmf,
        "ent_layout": tuple(info["ent"]) == EXPECTED["ent"],
        "pak_layout": tuple(info["pak"]) == EXPECTED["pak"],
        "entity_count": info["entities"] == EXPECTED["entity_count"],
        "static_prop_count": info["static_props"] == EXPECTED["static_prop_count"],
        "prop_values": prop_ok,
        "only_entities_changed": changed == ["ENTITIES"],
        "game_loose_matches": game_sha == EXPECTED["bsp_sha256"],
        "backup_exists": BASE_BSP.exists() and BASE_VMF.exists(),
        "no_campaign_vpk": not (MAPS / "skyscraper_campaign.vpk").exists(),
        "console_nonempty": len(log.encode("utf-8")) > 0,
        "host_changelevel_zero": "Host_Changelevel" not in log,
        "no_bad_lines": not bad_patterns,
        "final_png_exists": FINAL_PNG.exists(),
        "before_png_exists": BEFORE_PNG.exists(),
        "crop_png_exists": CROP_PNG.exists(),
        "yellow_visible": yellow_count(FINAL_PNG) > 1000,
    }
    audit = {
        "round": "R163",
        "map": "skyscraper_c1",
        "change": "single hotel housekeeping cart on the right side of the spawn loading mat",
        "source": info,
        "baseline": base,
        "vmf": {"bytes": len(vmf), "sha256": hashlib.sha256(vmf).hexdigest().upper()},
        "prop": {
            "name": EXPECTED["prop_name"],
            "model": EXPECTED["model"],
            "origin": EXPECTED["origin"],
            "angles": "0.0 15.0 0.0",
            "solid": 0,
        },
        "game": {"loose_sha256": game_sha},
        "console": {"bytes": len(log.encode("utf-8")), "bad_lines": bad_patterns},
        "images": {
            "final": str(FINAL_PNG),
            "before": str(BEFORE_PNG),
            "crop": str(CROP_PNG),
            "roi": list(ROI),
            "yellow_pixels_before": yellow_count(BEFORE_PNG),
            "yellow_pixels_after": yellow_count(FINAL_PNG),
        },
        "changed_lumps": changed,
        "checks": checks,
        "all_pass": all(checks.values()),
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
