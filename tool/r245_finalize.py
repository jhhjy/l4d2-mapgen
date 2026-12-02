# -*- coding: utf-8 -*-
"""R245：把材质、截图、console、相机清理与编译结果并入最终审计。"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from PIL import Image
from srctools import vtf

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
AUDIT = ROOT / "reports" / "r245_metro_c1_final_audit.json"
CAM_AUDIT = ROOT / "reports" / "r245_metro_c1_camera_capture.json"
SMOKE_AUDIT = ROOT / "reports" / "r245_metro_c1_final_smoke.json"
CLEANUP = ROOT / "reports" / "r245_metro_c1_camera_cleanup.json"
COMPILE_LOG = ROOT / "reports" / "r245_metro_c1_compile.log"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def img_info(path: Path) -> dict:
    with Image.open(path) as im:
        return {"bytes": path.stat().st_size, "size": list(im.size)}


def main() -> int:
    audit = json.loads(AUDIT.read_text(encoding="utf-8"))
    cam = json.loads(CAM_AUDIT.read_text(encoding="utf-8"))
    smoke = json.loads(SMOKE_AUDIT.read_text(encoding="utf-8"))
    cleanup = json.loads(CLEANUP.read_text(encoding="utf-8"))
    log_text = COMPILE_LOG.read_text(encoding="utf-8", errors="ignore")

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
        "look": "R244 做旧暗土黄盲道钉；本图手电近照会偏亮，但圆点/脏污/裂纹可见。",
    }
    audit["screenshots"] = {
        "tactile": {**img_info(ROOT / "reports" / "r245_metro_c1_tactile.png"), "camera": cam},
        "default": {**img_info(ROOT / "reports" / "r245_metro_c1_default.png"), "smoke": smoke},
    }
    audit["consoles"] = {
        "camera": {"bytes": cam["console_bytes"], "pass": cam["pass"], "bad": cam["console_bad"], "dct": cam["dct_warning"], "fatal": cam["fatal"]},
        "final": {"bytes": smoke["console_bytes"], "pass": smoke["pass"], "bad": smoke["console_bad"], "dct": smoke["stringtable_warning"], "fatal": smoke["fatal"], "extents": smoke["extents_error"], "camera_remains": smoke["camera_script_remains"]},
    }
    audit["compile"] = {
        "vbsp_exit": 0,
        "vvis_exit": 0,
        "vrad_exit": 0,
        "raw_bsp_bytes": 12529044,
        "raw_bsp_sha256": "D85C9A953999F9C2A3A23D37F6F3935545BFE0D618C716F685BB6ED88933DB7C",
        "log_bytes": COMPILE_LOG.stat().st_size,
        "unknown_light_specifier_count": log_text.count("unknown light specifier"),
        "leak": log_text.count("Leak"),
        "no_visible_sides": log_text.count("no visible sides"),
        "bounds_error": log_text.count("bounds out of range"),
        "fatal": log_text.count("FATAL"),
        "unknown_light_note": "既有灯光参数警告，不阻断载入；不是 R245 新增。",
    }
    audit["vmf_fix"] = json.loads((ROOT / "reports" / "r245_metro_c1_vmf_fix.json").read_text(encoding="utf-8"))
    audit["r125_restore"] = json.loads((ROOT / "reports" / "r245_r125_detail_restore.json").read_text(encoding="utf-8"))
    audit["camera_cleanup"] = cleanup
    audit["nav_note"] = (
        "改前游戏 NAV 头 bsp_size=11,362,392，而改前游戏 BSP=14,568,445，本身已不一致；"
        "R245 只把 bsp_size 同步到 14,020,877，未 nav_generate，不能宣称 NAV 路径重建。"
    )
    audit["next_step"] = (
        "R246 优先只读审计 island_c2 岸线湿沙/泡沫落点；不重复已有海面铺到地平线。"
        "R247 前做 15 图全量只读巡检。"
    )

    checks = [
        audit.get("pass") is True,
        audit["material"]["game_copy_matches"],
        cam["pass"] is True,
        smoke["pass"] is True,
        cleanup["pass"] is True,
        cleanup["source_bsp_matches_game"],
        cleanup["formal_nav_matches_backup"],
        not cleanup["camera_script_exists"],
        not cleanup["camera_bsp_exists"],
        not cleanup["camera_nav_exists"],
    ]
    audit["final_pass"] = all(checks)
    audit["checks"] = checks
    AUDIT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    return 0 if audit["final_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
