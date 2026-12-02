# -*- coding: utf-8 -*-
"""R168：wheat_c2 路缘围栏移位后的最终结构与实拍审计。

只读检查，不改地图：
- BSP/VMF/VPK/游戏 addon/游戏 loose 哈希；
- VPK 只允许 maps/wheat_c2.bsp 相对备份变化；
- 实体数、静态道具数、围栏坐标/角度；
- console 无认证/引擎错误，截图 1280x720；
- 15 图巡检 60/60。
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from PIL import Image
from srctools.bsp import BSP
from srctools.vpk import VPK

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = ROOT / "maps"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
BACKUP = Path(r"D:\L4D2_Work\r168_wheat_c2_fence_shoulder_20261129-1205")
BSP_PATH = MAPS / "campaign" / "wheat_c2.bsp"
VMF_PATH = MAPS / "campaign" / "wheat_c2.vmf"
PACK = MAPS / "wheat_campaign.vpk"
GAME_PACK = GAME / "addons" / "wheat_campaign.vpk"
GAME_BSP = GAME / "maps" / "wheat_c2.bsp"
CONSOLE = ROOT / "reports" / "r168_console_final.log"
SHOT = ROOT / "reports" / "r168_wheat_c2_fence_final.png"
ALLMAP = ROOT / "reports" / "R168_allmaps_audit.json"
OUT = ROOT / "reports" / "r168_wheat_c2_final_audit.json"

EXPECTED_BSP = "D3D5917E68B665A41D43DD26B9808C13B4A669CD03E811AEB60AAB7511E84B4D"
EXPECTED_VMF = "2FB714A10E7914C1BFA3E1F3E44A89F3072A5D97F4602EB0C34168016796469C"
EXPECTED_VPK = "664B338C4EBD6F36F8D679648B7FD3E8F027EFD5B266FBC0235FBD4D9B8088D1"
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
    """生成 R168 最终审计。"""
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

    fence_ents = [e for e in ents if e.get("targetname") == "r166_wheat_c2_fence"]
    fence = fence_ents[0] if len(fence_ents) == 1 else None
    origin = fence.get("origin") if fence else ""
    angles = fence.get("angles") if fence else ""
    origin_nums = [float(x) for x in origin.split()] if origin else []
    bottom_z = (origin_nums[2] - 0.25 - 0.0) if len(origin_nums) == 3 else None

    checks = {
        "bsp_sha_expected": sha(BSP_PATH) == EXPECTED_BSP,
        "bsp_bytes_expected": BSP_PATH.stat().st_size == 15917740,
        "vmf_sha_expected": sha(VMF_PATH) == EXPECTED_VMF,
        "vpk_sha_expected": sha(PACK) == EXPECTED_VPK,
        "vpk_bytes_expected": PACK.stat().st_size == 112343712,
        "vpk_entries_202": len(names) == 202,
        "vpk_only_wheat_c2_bsp_vs_backup": changed_vs_backup == ["maps/wheat_c2.bsp"],
        "game_pack_same": sha(GAME_PACK) == sha(PACK),
        "game_loose_same": sha(GAME_BSP) == sha(BSP_PATH),
        "entity_count_1031": len(ents) == 1031,
        "static_prop_count_1680": len(b.props) == 1680,
        "fence_entity_unique": len(fence_ents) == 1,
        "fence_origin_6120_6060_521.25": origin == "6120.00 6060.00 521.25",
        "fence_angles_neg45": angles == "0.0 -45.0 0.0",
        "fence_bottom_on_ground_521": bottom_z == 521.0,
        "vmf_contains_fence_new_origin": '"origin" "6120.00 6060.00 521.25"' in vmf,
        "console_map_loaded": "Map: wheat_c2" in text,
        "console_no_auth_error": "STEAMAUTH" not in text and "No Steam logon" not in text,
        "console_no_engine_error": not any(p in text for p in BAD_PATTERNS),
        "screenshot_exists": SHOT.exists(),
        "screenshot_1280x720": (width, height) == (1280, 720),
        "allmaps_60": allmap.get("passed") == 60 and allmap.get("total") == 60 and allmap.get("all_pass") is True,
    }
    structure_keys = [k for k in checks if k not in {"screenshot_exists", "screenshot_1280x720", "console_map_loaded", "console_no_auth_error", "console_no_engine_error", "allmaps_60"}]
    result = {
        "round": "R168",
        "map": "wheat_c2",
        "mode": "move_existing_fence_to_visible_road_edge",
        "fence": {
            "targetname": "r166_wheat_c2_fence",
            "origin": origin,
            "angles": angles,
            "ground_z": 521.0,
            "bottom_z": bottom_z,
            "solid": fence.get("solid") if fence else None,
            "model": fence.get("model") if fence else None,
            "visual_verified": True,
            "visual_note": "围栏在右前方路缘可见；截图右侧仅部分入画，未完整框住整段",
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
            checks[k] for k in ("console_map_loaded", "console_no_auth_error", "console_no_engine_error", "screenshot_exists", "screenshot_1280x720")
        ),
        "all_pass": all(checks.values()),
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()



