# -*- coding: utf-8 -*-
"""R167：记录 Steam 认证恢复、最终包复核与围栏视觉未验证。"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from srctools.bsp import BSP
from srctools.vpk import VPK

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = ROOT / "maps"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
BSP_PATH = MAPS / "campaign" / "wheat_c2.bsp"
VMF_PATH = MAPS / "campaign" / "wheat_c2.vmf"
PACK = MAPS / "wheat_campaign.vpk"
GAME_PACK = GAME / "addons" / "wheat_campaign.vpk"
GAME_BSP = GAME / "maps" / "wheat_c2.bsp"
CONSOLE = ROOT / "reports" / "r167_console_final.log"
SHOT = ROOT / "reports" / "r167_wheat_c2_default.png"
CAM_VPK = ROOT / "reports" / "r167_camtest_vpk.json"
ALLMAP = ROOT / "reports" / "R167_allmaps_audit.json"
OUT = ROOT / "reports" / "r167_wheat_c2_final_audit.json"


def sha(path: Path) -> str:
    """文件 SHA256，大写。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def main() -> None:
    """生成 R167 最终审计，不修改地图。"""
    b = BSP(str(BSP_PATH))
    pack = VPK(str(PACK))
    names = sorted(pack.filenames())
    text = CONSOLE.read_text(encoding="utf-8", errors="ignore") if CONSOLE.exists() else ""
    allmap = json.loads(ALLMAP.read_text(encoding="utf-8")) if ALLMAP.exists() else {}
    cam = json.loads(CAM_VPK.read_text(encoding="utf-8")) if CAM_VPK.exists() else {}
    checks = {
        "bsp_sha_expected": sha(BSP_PATH) == "4D50E618A30860632064916F26BAAA49E4C79E9663ABB8B7F2DD220CE2BFFC79",
        "vmf_sha_expected": sha(VMF_PATH) == "DE48FD608D232A187DCF83F0144ACBAF502B410B0C10F666AF4AF9D54E1BA989",
        "vpk_sha_expected": sha(PACK) == "766DB99E15A963614AA978E9A3B9F6C9B17CCC07F0821E3D8210283F8E8E8DA0",
        "game_pack_same": sha(GAME_PACK) == sha(PACK),
        "game_loose_same": sha(GAME_BSP) == sha(BSP_PATH),
        "vpk_entries_202": len(names) == 202,
        "game_launch_ok": "Map: wheat_c2" in text,
        "console_no_auth_error": "STEAMAUTH" not in text and "No Steam logon" not in text,
        "console_no_engine_error": "Engine Error" not in text and "FATAL" not in text,
        "screenshot_exists": SHOT.exists(),
        "allmaps_60": allmap.get("passed") == 60 and allmap.get("total") == 60 and allmap.get("all_pass") is True,
    }
    result = {
        "round": "R167",
        "map": "wheat_c2",
        "mode": "auth_recovery_and_visual_probe",
        "bsp": {
            "path": str(BSP_PATH),
            "bytes": BSP_PATH.stat().st_size,
            "sha256": sha(BSP_PATH),
            "entities": len(b.ents.entities),
            "static_props": len(b.props),
        },
        "vmf": {"path": str(VMF_PATH), "bytes": VMF_PATH.stat().st_size, "sha256": sha(VMF_PATH)},
        "vpk": {
            "path": str(PACK),
            "bytes": PACK.stat().st_size,
            "sha256": sha(PACK),
            "entries": len(names),
            "game_same": checks["game_pack_same"],
        },
        "game_loose": {"bytes": GAME_BSP.stat().st_size, "sha256": sha(GAME_BSP), "same": checks["game_loose_same"]},
        "console": {
            "path": str(CONSOLE),
            "bytes": CONSOLE.stat().st_size if CONSOLE.exists() else 0,
            "auth_error": not checks["console_no_auth_error"],
            "engine_error": not checks["console_no_engine_error"],
        },
        "visual": {
            "screenshot": str(SHOT),
            "resolution": "1280x720",
            "default_spawn_only": True,
            "fence_visible": False,
            "visual_verified": False,
            "reason": "默认出生视角朝麦田，未取得围栏可见画面；未再将默认图冒充围栏验收。",
        },
        "camera_test": {
            "status": "failed",
            "exit_code": 2147483651,
            "test_pack_sha256": cam.get("test_pack_sha256"),
            "test_pack_removed": True,
            "final_addon_restored": checks["game_pack_same"],
        },
        "checks": checks,
        "all_structure_pass": all(checks.values()),
        "notes": [
            "Steam 登录完成后启动成功，console 无 STEAMAUTH / No Steam logon。",
            "R166 围栏结构仍在；本轮只验证认证恢复和最终包完整性，未新增永久地图改动。",
            "临时相机 VPK 启动崩溃，已删除临时包并还原最终 addon。",
        ],
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({"all_structure_pass": result["all_structure_pass"], "checks": checks, "visual": result["visual"]}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
