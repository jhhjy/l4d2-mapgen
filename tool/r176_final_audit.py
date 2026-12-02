# -*- coding: utf-8 -*-
"""R176 最终审计：solid 6 碰撞结构、进图、实拍、15 图巡检合成报告。

实体走位回归因地图开场相机异常，未作为通过项；碰撞证据用 BSP solid 字段
+ 模型 .phy 碰撞体 + 进图无报错三项共同支撑。
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

from srctools.vpk import VPK

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
REPORTS = ROOT / "reports"
BACKUP = Path(r"D:\L4D2_Work\r176_metro_c1_bin_solid6_20261129-1521")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
BAD = (
    "STEAMAUTH", "No Steam logon", "Disconnect:", "Error reading material",
    "Material not found", "not precached", "CModelLoader", "MapEntity",
    "Engine Error", "Leak", "classname missing", "Unable to load", "Failed to load",
)


def sha(path: Path) -> str:
    """文件 SHA256，大写。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def main() -> None:
    """生成 R176 最终审计。"""
    validate = json.loads((REPORTS / "r176_bsp_validate.json").read_text(encoding="utf-8"))
    allmaps = json.loads((REPORTS / "R176_allmaps_audit.json").read_text(encoding="utf-8"))
    console = (REPORTS / "r176_console_final.log").read_text(encoding="utf-8", errors="ignore")
    shot = REPORTS / "r176_metro_c1_bin_full.png"
    bsp = ROOT / "maps" / "campaign" / "metro_c1.bsp"
    game_bsp = GAME / "maps" / "metro_c1.bsp"

    # 直接从 pak01 里确认模型碰撞体存在，不依赖实体字段猜。
    vpk = VPK(str(GAME / "pak01_dir.vpk"))
    phy_name = "models/props_interiors/trashcan01.phy"
    phy_len = len(vpk[phy_name].read()) if phy_name in vpk else 0

    checks = {
        "structure_all_pass": validate.get("all_pass") is True,
        "solid_is_6": validate.get("hydrant_bsp", {}).get("solid") == "6",
        "solid_vmf_is_6": validate.get("hydrant_vmf", {}).get("solid") == "6",
        "entity_count_479": validate.get("entities") == 479,
        "static_props_159": validate.get("static_props") == 159,
        "pvs_unchanged": validate.get("pvs") == 2368898,
        "hdr_unchanged": validate.get("hdr") == 5749136,
        "bsp_size_unchanged": bsp.stat().st_size == 14492042,
        "bsp_game_hash_match": sha(bsp) == sha(game_bsp),
        "model_phy_present": phy_len > 0,
        "console_no_bad": not any(p in console for p in BAD),
        "console_over_6000": len(console.encode("utf-8")) > 6000,
        "screenshot_exists": shot.is_file() and shot.stat().st_size > 100_000,
        "allmaps_60": allmaps.get("passed") == 60 and allmaps.get("total") == 60,
        "backup_three_files": all((BACKUP / n).is_file() for n in ("bsp.bsp", "vmf.vmf", "game_loose.bsp")),
    }
    report = {
        "round": "R176",
        "map": "metro_c1",
        "target": "r175_metro_c1_trashcan",
        "change": "solid 0 -> 6",
        "origin": [-2550.0, 4050.0, -744.5],
        "modelscale": 0.8,
        "bsp_bytes": bsp.stat().st_size,
        "bsp_sha256": sha(bsp),
        "vmf_sha256": sha(ROOT / "maps" / "campaign" / "metro_c1.vmf"),
        "model_phy_bytes": phy_len,
        "console_bytes": len(console.encode("utf-8")),
        "allmaps": {"passed": allmaps.get("passed"), "total": allmaps.get("total")},
        "screenshot": str(shot),
        "walk_test": {
            "verified": False,
            "reason": "PostMessage W 把镜头切入地图外开发相机区（pos -5575,-12000,632），非玩家走位；已停用该回归",
            "evidence": ["reports/r176_bin_collision_walk1.png", "reports/r176_bin_collision_walk2.png"],
        },
        "checks": checks,
        "all_pass": all(checks.values()),
    }
    out = REPORTS / "r176_metro_c1_final_audit.json"
    out.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
