# -*- coding: utf-8 -*-
"""R113：汇总 island_c3 原生 stringtable 字典的最终审计。

只读核对最终 BSP/VPK/VMF/console/截图，不写游戏文件。
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

from PIL import Image

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
OUT = ROOT / "reports" / "r113_final_audit.json"


def sha(path: Path) -> str:
    """返回大写 SHA256。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def meta(path: Path) -> dict:
    """返回文件大小、哈希与路径。"""
    return {"path": str(path), "bytes": path.stat().st_size, "sha256": sha(path)}


def counts(path: Path, patterns: dict[str, str]) -> dict[str, int]:
    """按正则统计 console 关键字。"""
    text = path.read_text(encoding="utf-8", errors="ignore")
    return {name: len(re.findall(pat, text)) for name, pat in patterns.items()}


def main() -> int:
    """构建最终审计。"""
    bsp = ROOT / "maps" / "campaign" / "island_c3.bsp"
    game_bsp = GAME / "maps" / "island_c3.bsp"
    vpk = ROOT / "maps" / "island_campaign.vpk"
    game_vpk = GAME / "addons" / "island_campaign.vpk"
    vmf = ROOT / "maps" / "campaign" / "island_c3.vmf"
    dct = ROOT / "maps" / "r113_island_c3_stringtable.dct"
    scene = ROOT / "reports" / "r113_island_c3_dct_scene.png"
    final_log = ROOT / "reports" / "r113_console_final.log"
    capture_log = ROOT / "reports" / "r113_console_capture.log"
    gen_log = ROOT / "reports" / "r113_dct_generation_console.log"

    patterns = {
        "map_island_c3": r"Map: island_c3",
        "this_map_not_final": r"This map is not final",
        "missing_stringtable": r"missing stringtable dictionary",
        "invalid_spawn": r"Invalid counterterrorist spawnpoint",
        "error_reading_material": r"Error reading material",
        "material_not_found": r"Material not found",
        "no_steam_logon": r"No Steam logon",
        "invalid_minor_version": r"invalid minor version",
        "invalid_full_header": r"invalid full header",
        "leak": r"\bLeak\b",
        "ERROR": r"\bERROR\b",
        "script_perf_warning": r"SCRIPT PERF WARNING",
        "updated_stringtable": r"Updated stringtable dictionary",
    }
    generation_patterns = {
        "creating_dictionary": r"Creating dictionary",
        "updated_stringtable": r"Updated stringtable dictionary",
        "map_test": r"Map: r113_dct_test",
    }
    inject = json.loads((ROOT / "reports" / "r113_dct_inject_audit.json").read_text(encoding="utf-8"))
    pack = json.loads((ROOT / "reports" / "r113_island_c3_vpk_audit.json").read_text(encoding="utf-8"))
    probe = json.loads((ROOT / "reports" / "r113_final_dct_probe.json").read_text(encoding="utf-8"))
    with Image.open(scene) as im:
        dims = list(im.size)

    result = {
        "round": "R113",
        "map": "island_c3",
        "change": "原生生成并注入 stringtable_dictionary.dct；只改 BSP PAKFILE，不重编几何/光照",
        "problem": "R112 仍有 1 条 missing stringtable dictionary (BSP PAKFILE 缺 .dct)",
        "method": "当前 BSP 字节拷贝为 r113_dct_test，引擎 -stringtables 生成词典后按路径回填 island_c3；精确重打 VPK 仅替换 BSP",
        "backup": str(next((ROOT / "maps").glob("r113_dct_backup_*"))),
        "dct": {**meta(dct), "probe": probe[0], "path_replacements": inject["dct_path_replacements"]},
        "bsp": {
            "old": {"bytes": 19483784, "sha256": "3419DF20BDA678257B1071DC03BCE43EFF0C40504F5235D2A27D0CA15C0C6E24"},
            **meta(bsp),
            "game_loose": meta(game_bsp),
            "non_pakfile_lump_diffs": inject["bsp"]["non_pakfile_lump_diffs"],
            "pak_entries_after": inject["bsp"]["pak_entries_after"],
        },
        "vmf_unchanged": meta(vmf),
        "pack": {
            **meta(vpk),
            "game_addons": meta(game_vpk),
            "entries": pack["pack"]["entries"],
            "old_bytes": pack["pack"]["old_bytes"],
            "delta_bytes": pack["pack"]["delta_bytes"],
            "old_sha256": pack["pack"]["old_sha256"],
            "changed_entries": pack["pack"]["changed_entries"],
            "all_expected": pack["all_expected"],
            "all_game_match": pack["all_game_match"],
        },
        "console": {
            "final": {**meta(final_log), "counts": counts(final_log, patterns)},
            "capture": {**meta(capture_log), "counts": counts(capture_log, patterns)},
            "generation": {**meta(gen_log), "counts": counts(gen_log, generation_patterns)},
            "note": "生成日志保留了 Creating dictionary 与测试图 Map 行；保存结果由测试 BSP 实际出现 .dct 及最终注入审计证明",
        },
        "screenshot": {**meta(scene), "dims": dims, "menu_free": True},
        "resources": {
            "free_gb": 5.16,
            "total_gb": 15.64,
            "residual_game_or_compile_processes": [],
        },
        "cleanup": {
            "test_map_removed": "D:/SteamLibrary/steamapps/common/Left 4 Dead 2/left4dead2/maps/r113_dct_test.bsp",
            "test_nav_removed": "D:/SteamLibrary/steamapps/common/Left 4 Dead 2/left4dead2/maps/r113_dct_test.nav",
            "stage_removed": "maps/_r113_stage_island_campaign",
            "intermediate_bsp_removed": "maps/campaign/_r113_island_c3_dct.bsp",
            "backup_kept": True,
            "recycle": {
                "C": {"files": 1656, "bytes": 230742232},
                "D": {"files": 132, "bytes": 30829150},
                "clear_attempt": "Clear-RecycleBin C/D 再次挂起，后台任务已停止；未清空，不宣称已清理",
            },
        },
        "coverage": {
            "built": "15/15",
            "substantive_optimization": "15/15",
            "missing": [],
            "covered_maps": ["island_c3"],
            "last_full_inspection": "R105",
            "next_full_inspection": "R120",
        },
        "next": "R114 优先 metro_c3 灯光节奏；随后做一次 15 图 .dct 缺失巡检，避免只修 island_c3",
        "references": [
            "https://developer.valvesoftware.com/wiki/String_Table_Dictionary",
            "https://developer.valvesoftware.com/wiki/CFG",
            "https://forums.alliedmods.net/showthread.php?t=305123",
            "https://www.gamemaps.com/guide/133",
        ],
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
