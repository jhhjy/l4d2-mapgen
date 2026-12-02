# -*- coding: utf-8 -*-
"""R250 终审：核对 VMF/BSP/PAK/DCT/VPK/NAV/证据/清理结果。"""
from __future__ import annotations

import hashlib
import json
import struct
from pathlib import Path

from PIL import Image
from srctools.bsp import BSP

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAPS = ROOT / "maps"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
REPORTS = ROOT / "reports"
BACKUP = Path(r"D:\L4D2_Work\r250_maze_c3_lowdeck_20261201-122323")
OUT = REPORTS / "r250_maze_c3_final_audit.json"


def sha(path: Path) -> str:
    """返回文件 SHA256（大写）。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def json_load(path: Path) -> dict:
    """读 JSON，缺失时返回空字典。"""
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def check(name: str, ok: bool, detail: str = "") -> dict:
    """生成一条检查项。"""
    return {"name": name, "pass": bool(ok), "detail": detail}


def main() -> int:
    """汇总本轮全部可复核证据。"""
    campaign_vmf = MAPS / "campaign" / "maze_c3.vmf"
    root_vmf = MAPS / "maze_c3.vmf"
    campaign_bsp = MAPS / "campaign" / "maze_c3.bsp"
    root_bsp = MAPS / "maze_c3.bsp"
    game_bsp = GAME / "maps" / "maze_c3.bsp"
    game_nav = GAME / "maps" / "maze_c3.nav"
    campaign_nav = MAPS / "campaign" / "maze_c3.nav"
    vpk = MAPS / "maze_campaign.vpk"
    vpk_audit = json_load(REPORTS / "r250_maze_c3_vpk_audit.json")
    cleanup = json_load(REPORTS / "r250_maze_c3_cleanup.json")
    after = json_load(REPORTS / "r250_maze_c3_camera_capture_after.json")
    before = json_load(REPORTS / "r250_maze_c3_camera_capture_before.json")
    smoke = json_load(REPORTS / "r250_maze_c3_final_smoke.json")
    # 正式 BSP 解析
    bsp = BSP(str(campaign_bsp))
    # srctools 的 bsp.ents 是 VMF 对象，实体列表在 .entities。
    try:
        ent_list = list(bsp.ents.entities)
    except Exception:
        ent_list = []
    static_props = len(list(bsp.static_props())) if callable(getattr(bsp, "static_props", None)) else len(getattr(bsp, "static_props", []))
    ent_text = "".join(str(e) for e in ent_list) if ent_list else ""
    pak_off, pak_len, pak_ver, pak_four = struct.unpack_from("<iiii", campaign_bsp.read_bytes(), 12 + 40 * 16)
    pak_names = []
    dct_bytes = 0
    dct_sha = ""
    if pak_len:
        import io
        import zipfile
        z = zipfile.ZipFile(io.BytesIO(campaign_bsp.read_bytes()[pak_off:pak_off + pak_len]))
        pak_names = z.namelist()
        if "stringtable_dictionary.dct" in pak_names:
            dct_data = z.read("stringtable_dictionary.dct")
            dct_bytes = len(dct_data)
            dct_sha = hashlib.sha256(dct_data).hexdigest().upper()
    # 相机日志
    def log_info(path: Path) -> dict:
        text = path.read_text(encoding="utf-8", errors="ignore") if path.exists() else ""
        return {
            "exists": path.exists(),
            "bytes": path.stat().st_size if path.exists() else 0,
            "map": text.count("Map: maze_c3"),
            "credits": text.count("Map: credits"),
            "fatal": text.count("FATAL ERROR"),
            "bad": [x for x in ("Material not found", "Error reading material", "No Steam logon", "Incompatible pack file") if x in text],
        }
    after_log = log_info(REPORTS / "r250_maze_c3_camera_console_after.log")
    before_log = log_info(REPORTS / "r250_maze_c3_camera_console_before.log")
    smoke_log = log_info(REPORTS / "r250_maze_c3_final_console.log")
    images = {}
    for name in ("r250_maze_c3_lowdeck_before.png", "r250_maze_c3_lowdeck_after.png", "r250_maze_c3_default.png", "r250_maze_c3_lowdeck_compare.png"):
        p = REPORTS / name
        if p.exists():
            with Image.open(p) as im:
                images[name] = {"bytes": p.stat().st_size, "size": list(im.size)}
    nav_bytes = game_nav.read_bytes() if game_nav.exists() else b""
    nav_header = struct.unpack_from("<I", nav_bytes, 12)[0] if len(nav_bytes) >= 16 else 0
    checks = [
        check("campaign_vmf", campaign_vmf.exists() and campaign_vmf.stat().st_size == 3637947 and sha(campaign_vmf) == "65155557A795E6B3142141959C3B4A2646E17F3B2C509F0D7A5AD9A280BCE8D0"),
        check("root_vmf_synced", root_vmf.exists() and sha(root_vmf) == sha(campaign_vmf)),
        check("campaign_bsp", campaign_bsp.exists() and campaign_bsp.stat().st_size == 15805799 and sha(campaign_bsp) == "768A177D445FAE92EA3300B53EAD8B49C8CD7F75F8F52A420123CE49A7AE6175"),
        check("root_bsp_synced", root_bsp.exists() and sha(root_bsp) == sha(campaign_bsp)),
        check("game_bsp_matches", game_bsp.exists() and sha(game_bsp) == sha(campaign_bsp)),
        check("entities_653", len(ent_list) == 653 or ent_text.count("classname") >= 653),
        check("static_props_243", static_props == 243),
        check("func_detail_33", (campaign_vmf.read_text(encoding="utf-8", errors="ignore").count("func_detail") == 33)),
        check("props_restored_5", all(name in ent_text for name in ("r144_maze_c3_firepipe", "r146_maze_c3_barrel", "r148_maze_c3_floodlight", "r151_maze_c3_generator", "r160_maze_c3_trashcan"))),
        check("pak_entries_3", len(pak_names) == 3 and "stringtable_dictionary.dct" in pak_names),
        check("dct_size_hash", dct_bytes == 1491921 and dct_sha == "79E835F67910E033D126CBDECC373C425BA4EAB90287EBB532C4EE2350FB1950"),
        check("pak_header", (pak_off, pak_len, pak_ver, pak_four) == (14227044, 1578755, 0, 0)),
        check("vpk_audit_pass", bool(vpk_audit.get("pass")) and vpk_audit.get("changed") == ["maps/maze_c3.bsp"]),
        check("vpk_c3_matches", vpk_audit.get("c3_bsp_file_sha256") == sha(campaign_bsp) and vpk_audit.get("c3_bsp_pack_sha256") == sha(campaign_bsp)),
        check("vpk_c2_alone_unchanged", bool(vpk_audit.get("c2_bsp_unchanged")) and bool(vpk_audit.get("maze_alone_bsp_unchanged"))),
        check("game_addons_no_maze_vpk", not (GAME / "addons" / "maze_campaign.vpk").exists()),
        check("nav_old_not_generated", game_nav.exists() and game_nav.stat().st_size == 21544),
        check("no_camera_in_formal_bsp", "r250_camera" not in ent_text and "r250_view" not in ent_text),
        check("before_camera_pass", bool(before.get("pass")) and before_log["map"] == 1 and before_log["credits"] == 0),
        check("after_camera_evidence", bool(after.get("pass")) and after_log["map"] == 1 and after_log["credits"] == 0 and after_log["bad"] == []),
        check("default_smoke_pass", bool(smoke.get("pass")) and smoke_log["map"] == 1 and smoke_log["credits"] == 0 and smoke_log["bad"] == []),
        check("images_1280_720", images.get("r250_maze_c3_lowdeck_before.png", {}).get("size") == [1280, 720] and images.get("r250_maze_c3_lowdeck_after.png", {}).get("size") == [1280, 720] and images.get("r250_maze_c3_default.png", {}).get("size") == [1280, 720]),
        check("compare_image", images.get("r250_maze_c3_lowdeck_compare.png", {}).get("size") == [1280, 1440]),
        check("cleanup_pass", bool(cleanup.get("pass"))),
        check("backup_kept", BACKUP.exists() and (BACKUP / "campaign_maze_c3_pre.vmf").exists() and (BACKUP / "maze_campaign_pre.vpk").exists()),
    ]
    result = {
        "round": "R250",
        "map": "maze_c3",
        "passed": sum(1 for c in checks if c["pass"]),
        "total": len(checks),
        "pass": all(c["pass"] for c in checks),
        "checks": checks,
        "bsp": {
            "bytes": campaign_bsp.stat().st_size,
            "sha256": sha(campaign_bsp),
            "entities": len(ent_list),
            "static_props": static_props,
            "pak_offset": pak_off,
            "pak_bytes": pak_len,
            "pak_version": pak_ver,
            "pak_four": pak_four,
            "pak_entries": pak_names,
            "dct_bytes": dct_bytes,
            "dct_sha256": dct_sha,
        },
        "nav": {
            "bytes": game_nav.stat().st_size,
            "sha256": sha(game_nav),
            "header_bsp_size": nav_header,
            "matches_formal_bsp": nav_header == campaign_bsp.stat().st_size,
            "note": "未 nav_generate；旧 NAV 头部与新 BSP 不一致。",
        },
        "vpk": {
            "bytes": vpk.stat().st_size if vpk.exists() else 0,
            "sha256": sha(vpk) if vpk.exists() else "",
            "entries": vpk_audit.get("entries", 0),
        },
        "evidence": {
            "before": str(REPORTS / "r250_maze_c3_lowdeck_before.png"),
            "after": str(REPORTS / "r250_maze_c3_lowdeck_after.png"),
            "compare": str(REPORTS / "r250_maze_c3_lowdeck_compare.png"),
            "default": str(REPORTS / "r250_maze_c3_default.png"),
        },
        "images": images,
        "logs": {"before": before_log, "after": after_log, "smoke": smoke_log},
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
