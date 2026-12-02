# -*- coding: utf-8 -*-
"""R244：把材质、截图、console、相机清理结果并入最终审计。"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from PIL import Image
from srctools import vtf

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
AUDIT = ROOT / "reports" / "r244_metro_c2_final_audit.json"
CAM_AUDIT = ROOT / "reports" / "r244_metro_c2_camera_capture.json"
SMOKE_AUDIT = ROOT / "reports" / "r244_metro_c2_final_smoke.json"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def img_info(path: Path) -> dict:
    with Image.open(path) as im:
        return {"bytes": path.stat().st_size, "size": list(im.size)}


def main() -> int:
    audit = json.loads(AUDIT.read_text(encoding="utf-8"))
    cam = json.loads(CAM_AUDIT.read_text(encoding="utf-8"))
    smoke = json.loads(SMOKE_AUDIT.read_text(encoding="utf-8"))

    src_vmt = ROOT / "materials" / "coord2map" / "metro_tactile_yellow.vmt"
    src_vtf = ROOT / "materials" / "coord2map" / "metro_tactile_yellow.vtf"
    game_vmt = GAME / "materials" / "coord2map" / "metro_tactile_yellow.vmt"
    game_vtf = GAME / "materials" / "coord2map" / "metro_tactile_yellow.vtf"
    tex = vtf.VTF.read(src_vtf.open("rb"))

    audit["material"] = {
        "name": "coord2map/metro_tactile_yellow",
        "vmt_bytes": src_vmt.stat().st_size,
        "vmt_sha256": sha(src_vmt),
        "vtf_bytes": src_vtf.stat().st_size,
        "vtf_sha256": sha(src_vtf),
        "vtf_header": {"width": tex.width, "height": tex.height, "version": list(tex.version), "format": str(tex.format), "mipmaps": tex.mipmap_count},
        "game_vmt_sha256": sha(game_vmt),
        "game_vtf_sha256": sha(game_vtf),
        "game_copy_matches": sha(src_vmt) == sha(game_vmt) and sha(src_vtf) == sha(game_vtf),
        "look": "512×512 暗土黄盲道钉，圆点缩小、局部磨平、脏污/裂纹；非纯色塑料黄。",
    }
    audit["screenshots"] = {
        "tactile": {**img_info(ROOT / "reports" / "r244_metro_c2_tactile.png"), "camera": cam},
        "default": {**img_info(ROOT / "reports" / "r244_metro_c2_default.png"), "smoke": smoke},
    }
    audit["consoles"] = {
        "camera": {"bytes": cam["console_bytes"], "pass": cam["pass"], "bad": cam["console_bad"], "dct": cam["dct_warning"], "fatal": cam["fatal"]},
        "final": {"bytes": smoke["console_bytes"], "pass": smoke["pass"], "bad": smoke["console_bad"], "dct": smoke["stringtable_warning"], "fatal": smoke["fatal"], "extents": smoke["extents_error"], "camera_remains": smoke["camera_script_remains"]},
    }
    audit["compile"] = {
        "vbsp_exit": 0,
        "vvis_exit": 0,
        "vrad_exit": 0,
        "raw_bsp_bytes": 23835536,
        "raw_bsp_sha256": "91570619AC101D44A2BF7C7A46D5722E370E99E0AAD007A54A6D978862B75723",
        "unknown_light_specifier_count": 94,
        "unknown_light_specifier_note": "既有重复灯光参数警告，不阻断载入；不是 R244 新增。",
    }
    audit["camera_cleanup"] = {
        "formal_bsp_installed": sha(GAME / "maps" / "metro_c2.bsp") == audit["bsp"]["sha256_after"],
        "formal_nav_installed": sha(GAME / "maps" / "metro_c2.nav") == audit["nav"]["game_sha256"],
        "camera_script_exists": (GAME / "scripts" / "vscripts" / "r244_camera.nut").exists(),
        "camera_bsp_exists": (ROOT / "maps" / "_r244_camera_final.bsp").exists(),
        "camera_nav_exists": (ROOT / "maps" / "_r244_camera_final.nav").exists(),
    }
    audit["nav_note"] = (
        "改前游戏 NAV 头里的 bsp_size 是 15,074,648，而改前游戏 BSP 是 24,196,891，"
        "本身就是旧的不一致头；R244 只把 bsp_size 同步到 25,327,605，未 nav_generate，"
        "不能宣称 NAV 路径已重建。"
    )
    audit["next_step"] = (
        "R245 先只读审计 metro_c1 是否存在同类下层站台黄线；有则复用本材质做一致性，"
        "没有则转 island_c2 岸线/沙岸。R247 前做 15 图全量只读巡检。"
    )

    checks = [
        audit.get("pass") is True,
        audit["material"]["game_copy_matches"],
        cam["pass"] is True,
        smoke["pass"] is True,
        audit["camera_cleanup"]["formal_bsp_installed"],
        audit["camera_cleanup"]["formal_nav_installed"],
        not audit["camera_cleanup"]["camera_script_exists"],
        not audit["camera_cleanup"]["camera_bsp_exists"],
        not audit["camera_cleanup"]["camera_nav_exists"],
    ]
    audit["final_pass"] = all(checks)
    audit["checks"] = checks
    AUDIT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    return 0 if audit["final_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
