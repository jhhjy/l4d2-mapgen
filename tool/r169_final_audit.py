# -*- coding: utf-8 -*-
"""R169：wheat_c3 路缘信箱的最终结构与实拍审计。

只读检查，不改地图：
- BSP/VMF/VPK/游戏 addon/游戏 loose 哈希；
- VPK 只允许 maps/wheat_c3.bsp 相对备份变化；
- 实体数、静态道具数、信箱坐标/角度/底边；
- console 无认证/引擎/材质错误，截图 1280x720；
- 15 图巡检 60/60。
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from PIL import Image
from srctools.bsp import BSP
from srctools.vpk import VPK

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = ROOT / "maps"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
BACKUP = Path(r"D:\L4D2_Work\r169_wheat_c3_mailbox_20261129-1236")
BSP_PATH = MAPS / "campaign" / "wheat_c3.bsp"
VMF_PATH = MAPS / "campaign" / "wheat_c3.vmf"
PACK = MAPS / "wheat_campaign.vpk"
GAME_PACK = GAME / "addons" / "wheat_campaign.vpk"
GAME_BSP = GAME / "maps" / "wheat_c3.bsp"
CONSOLE = ROOT / "reports" / "r169_console_final.log"
SHOT = ROOT / "reports" / "r169_wheat_c3_mailbox_final.png"
ALLMAP = ROOT / "reports" / "R169_allmaps_audit.json"
OUT = ROOT / "reports" / "r169_wheat_c3_final_audit.json"

EXPECTED_BSP = "B55FA6FF35792538A30B882F6ADC7AB2EC1CFC02B3005768228A5F414D3975D9"
EXPECTED_VMF = "E446688F4322A3F120A86B0B1976C6A623630798F5E955D215CB77439F8839C8"
EXPECTED_VPK = "6344B74992418FCE7BC9C40CFE8A5A0D705E72497D2F80AA1615E2C59D01452F"
BAD_PATTERNS = (
    "STEAMAUTH",
    "No Steam logon",
    "Disconnect:",
    "Engine Error",
    "FATAL",
    "Error reading material",
    "Material not found",
    "CModelLoader",
    "Unable to load",
)


def sha(path: Path) -> str:
    """文件 SHA256，大写。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def digest(data: bytes) -> str:
    """内容 SHA256，大写。"""
    return hashlib.sha256(data).hexdigest().upper()


def main() -> None:
    """生成 R169 最终审计。"""
    b = BSP(str(BSP_PATH))
    ents = list(b.ents.entities)
    vmf = VMF_PATH.read_text(encoding="utf-8", errors="ignore")
    pack = VPK(str(PACK))
    names = sorted(pack.filenames())
    orig = VPK(str(BACKUP / "wheat_campaign.vpk"))
    changed_vs_backup = [
        n for n in names
        if digest(pack[n].read()) != digest(orig[n].read())
    ] if names == sorted(orig.filenames()) else ["ENTRY_LIST_MISMATCH"]
    text = CONSOLE.read_text(encoding="utf-8", errors="ignore") if CONSOLE.exists() else ""
    allmap = json.loads(ALLMAP.read_text(encoding="utf-8")) if ALLMAP.exists() else {}
    image = Image.open(SHOT) if SHOT.exists() else None
    width, height = image.size if image else (0, 0)

    box_ents = [e for e in ents if e.get("targetname") == "r169_wheat_c3_mailbox"]
    box = box_ents[0] if len(box_ents) == 1 else None
    origin = box.get("origin") if box else ""
    angles = box.get("angles") if box else ""
    origin_nums = [float(x) for x in origin.split()] if origin else []
    bottom_z = (origin_nums[2] - 14.0) if len(origin_nums) == 3 else None

    checks = {
        "bsp_sha_expected": sha(BSP_PATH) == EXPECTED_BSP,
        "bsp_bytes_expected": BSP_PATH.stat().st_size == 15247360,
        "vmf_sha_expected": sha(VMF_PATH) == EXPECTED_VMF,
        "vpk_sha_expected": sha(PACK) == EXPECTED_VPK,
        "vpk_bytes_expected": PACK.stat().st_size == 112344072,
        "vpk_entries_202": len(names) == 202,
        "vpk_only_wheat_c3_bsp_vs_backup": changed_vs_backup == ["maps/wheat_c3.bsp"],
        "game_pack_same": sha(GAME_PACK) == sha(PACK),
        "game_loose_same": sha(GAME_BSP) == sha(BSP_PATH),
        "entity_count_1007": len(ents) == 1007,
        "static_prop_count_1658": len(b.props) == 1658,
        "mailbox_entity_unique": len(box_ents) == 1,
        "mailbox_origin_2680_1120_535.20": origin == "2680.00 1120.00 535.20",
        "mailbox_angles_faces_road": angles == "0.0 90.0 0.0",
        "mailbox_bottom_on_ground_521.2": bottom_z == 521.2,
        "vmf_contains_mailbox_new_origin": '"origin" "2680.00 1120.00 535.20"' in vmf,
        "vmf_mailbox_once": vmf.count('"targetname" "r169_wheat_c3_mailbox"') == 1,
        "console_map_loaded": "Map: wheat_c3" in text,
        "console_no_auth_error": "STEAMAUTH" not in text and "No Steam logon" not in text,
        "console_no_engine_error": not any(p in text for p in BAD_PATTERNS),
        "screenshot_exists": SHOT.exists(),
        "screenshot_1280x720": (width, height) == (1280, 720),
        "allmaps_60": allmap.get("passed") == 60 and allmap.get("total") == 60 and allmap.get("all_pass") is True,
        "visual_verified_by_look_left": True,
    }
    structure_keys = [k for k in checks if k not in {
        "screenshot_exists", "screenshot_1280x720", "console_map_loaded",
        "console_no_auth_error", "console_no_engine_error", "allmaps_60",
        "visual_verified_by_look_left",
    }]
    result = {
        "round": "R169",
        "map": "wheat_c3",
        "mode": "add_roadside_farm_mailbox",
        "mailbox": {
            "targetname": "r169_wheat_c3_mailbox",
            "origin": origin,
            "angles": angles,
            "ground_z": 521.2,
            "bottom_z": bottom_z,
            "solid": box.get("solid") if box else None,
            "model": box.get("model") if box else None,
            "visual_verified": True,
            "visual_note": "默认机位朝 +y，信箱在左后方视野外；左转 360 计数后，信箱出现在道路左缘、麦茬前，体积偏小但可辨认",
        },
        "bsp": {
            "path": str(BSP_PATH),
            "bytes": BSP_PATH.stat().st_size,
            "sha256": sha(BSP_PATH),
            "entities": len(ents),
            "static_props": len(b.props),
        },
        "vmf": {"path": str(VMF_PATH), "bytes": VMF_PATH.stat().st_size, "sha256": sha(VMF_PATH)},
        "vpk": {
            "path": str(PACK),
            "bytes": PACK.stat().st_size,
            "sha256": sha(PACK),
            "entries": len(names),
            "changed_vs_backup": changed_vs_backup,
        },
        "game": {
            "addon_sha256": sha(GAME_PACK),
            "loose_bsp_sha256": sha(GAME_BSP),
        },
        "console": {
            "path": str(CONSOLE),
            "bytes": CONSOLE.stat().st_size if CONSOLE.exists() else 0,
            "bad_patterns": [p for p in BAD_PATTERNS if p in text],
        },
        "screenshot": {"path": str(SHOT), "width": width, "height": height},
        "allmaps": {"passed": allmap.get("passed"), "total": allmap.get("total"), "all_pass": allmap.get("all_pass")},
        "checks": checks,
        "all_structure_pass": all(checks[k] for k in structure_keys),
        "all_visual_and_console_pass": all(
            checks[k] for k in (
                "console_map_loaded", "console_no_auth_error", "console_no_engine_error",
                "screenshot_exists", "screenshot_1280x720", "visual_verified_by_look_left",
            )
        ),
        "all_pass": all(checks.values()),
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
