# -*- coding: utf-8 -*-
"""R119 最终审计：DCT 清单、c1/c2 注入与清理、VPK、console 全链路核对。"""
from __future__ import annotations

import hashlib
import io
import json
import re
import zipfile
from pathlib import Path

from srctools.bsp import BSP, BSP_LUMPS

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
OUT = ROOT / "reports" / "r119_final_audit.json"


def sha(path: Path) -> str:
    """返回文件 SHA256。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def count(path: Path, pattern: str) -> int:
    """统计 console 文本里的关键行数量。"""
    if not path.exists():
        return -1
    return len(re.findall(pattern, path.read_text(encoding="utf-8", errors="ignore")))


def bsp_pak(name: str) -> tuple[dict, list[str]]:
    """读取 BSP PAKFILE 条目，并核对 c1/c2 的 dct 与 stale。"""
    path = ROOT / "maps" / "campaign" / f"{name}.bsp"
    bsp = BSP(str(path))
    pak = bytes(bsp.lumps[BSP_LUMPS.PAKFILE].data)
    with zipfile.ZipFile(io.BytesIO(pak)) as z:
        names = z.namelist()
        dct = z.read("stringtable_dictionary.dct") if "stringtable_dictionary.dct" in names else b""
    return {
        "path": str(path),
        "bytes": path.stat().st_size,
        "sha256": sha(path),
        "pak_entries": names,
        "has_dct": "stringtable_dictionary.dct" in names,
        "has_stale": "stale.txt" in names,
        "dct_bytes": len(dct),
        "dct_sha256": hashlib.sha256(dct).hexdigest().upper() if dct else None,
        "dct_target_bsp_count": dct.count(f"maps/{name}.bsp".encode("ascii")),
        "test_path_residue": b"r119_dct_" in dct,
    }, names


def main() -> int:
    """汇总并断言所有 R119 验收条件。"""
    inventory = json.loads((ROOT / "reports" / "r119_dct_inventory.json").read_text(encoding="utf-8"))
    inject = json.loads((ROOT / "reports" / "r119_island_dct_inject_audit.json").read_text(encoding="utf-8"))
    cleanup = json.loads((ROOT / "reports" / "r119_island_dct_cleanup_audit.json").read_text(encoding="utf-8"))
    vpk = json.loads((ROOT / "reports" / "r119_island_dct_vpk_audit_v2.json").read_text(encoding="utf-8"))

    c1, _ = bsp_pak("island_c1")
    c2, _ = bsp_pak("island_c2")
    c3, _ = bsp_pak("island_c3")
    vpk_path = ROOT / "maps" / "island_campaign.vpk"
    game_vpk = GAME / "addons" / "island_campaign.vpk"

    logs = {
        "c1_before": ROOT / "reports" / "r116_island_c1_after_pot20_south_console.log",
        "c2_before": ROOT / "reports" / "r117_island_c2_after_pot32_console.log",
        "c1_after": ROOT / "reports" / "r119_island_c1_after_console.log",
        "c2_after": ROOT / "reports" / "r119_island_c2_after_console.log",
        "c1_gen": ROOT / "reports" / "r119_dct_c1_generation_console.log",
        "c2_gen": ROOT / "reports" / "r119_dct_c2_generation_console.log",
    }
    console_counts = {}
    for label, path in logs.items():
        console_counts[label] = {
            "path": str(path),
            "bytes": path.stat().st_size if path.exists() else 0,
            "sha256": sha(path) if path.exists() else None,
            "map_c1": count(path, r"Map: island_c1"),
            "map_c2": count(path, r"Map: island_c2"),
            "not_final": count(path, r"This map is not final"),
            "missing_dictionary": count(path, r"missing stringtable dictionary"),
            "creating_dictionary": count(path, r"Creating dictionary"),
            "updated_dictionary": count(path, r"Updated stringtable dictionary saved"),
            "ERROR": count(path, r"ERROR"),
            "Leak": count(path, r"Leak"),
            "material_not_found": count(path, r"Material not found"),
        }

    vmf = {
        "c1": {
            "path": str(ROOT / "maps" / "campaign" / "island_c1.vmf"),
            "sha256": sha(ROOT / "maps" / "campaign" / "island_c1.vmf"),
        },
        "c2": {
            "path": str(ROOT / "maps" / "campaign" / "island_c2.vmf"),
            "sha256": sha(ROOT / "maps" / "campaign" / "island_c2.vmf"),
        },
    }
    expected_vmf = {
        "c1": "7EBDA9902741E7EEA7C65C1F2417A844145966DF493E3F89D494D2FE331938F6",
        "c2": "3F86B41553F056CB59E6ED8842F1ADB41B20E45B487380EA3EBAC060AA999C07",
    }

    checks = {
        "inventory_15_maps": len(inventory["inventory"]) == 15,
        "inventory_has_dct_5": inventory["has_dct_count"] == 5,
        "inventory_missing_dct_10": inventory["missing_dct_count"] == 10,
        "c1_dct_present": c1["has_dct"] and c1["dct_bytes"] > 1_000_000,
        "c2_dct_present": c2["has_dct"] and c2["dct_bytes"] > 1_000_000,
        "c1_stale_removed": not c1["has_stale"],
        "c2_stale_removed": not c2["has_stale"],
        "c1_path_count_2": c1["dct_target_bsp_count"] == 2 and not c1["test_path_residue"],
        "c2_path_count_2": c2["dct_target_bsp_count"] == 2 and not c2["test_path_residue"],
        "inject_non_pak_identical": all(
            r["all_non_pak_lumps_identical"] and not r["bsp"]["non_pakfile_lump_diffs"]
            for r in inject["results"]
        ),
        "cleanup_non_pak_identical": all(
            not r["bsp"]["non_pakfile_lump_diffs"] for r in cleanup["results"]
        ),
        "vpk_two_entries_changed": vpk["all_expected"] and set(vpk["pack"]["changed_entries"]) == {
            "maps/island_c1.bsp", "maps/island_c2.bsp"
        },
        "vpk_game_match": sha(vpk_path) == sha(game_vpk) == vpk["pack"]["new_sha256"],
        "c1_after_not_final_0": console_counts["c1_after"]["not_final"] == 0,
        "c1_after_missing_0": console_counts["c1_after"]["missing_dictionary"] == 0,
        "c2_after_not_final_0": console_counts["c2_after"]["not_final"] == 0,
        "c2_after_missing_0": console_counts["c2_after"]["missing_dictionary"] == 0,
        "c1_before_was_bad": console_counts["c1_before"]["not_final"] == 1 and console_counts["c1_before"]["missing_dictionary"] == 1,
        "c2_before_was_bad": console_counts["c2_before"]["not_final"] == 1 and console_counts["c2_before"]["missing_dictionary"] == 1,
        "vmf_unchanged": vmf["c1"]["sha256"] == expected_vmf["c1"] and vmf["c2"]["sha256"] == expected_vmf["c2"],
        "test_maps_removed": not (GAME / "maps" / "r119_dct_c1.bsp").exists() and not (GAME / "maps" / "r119_dct_c2.bsp").exists(),
    }
    all_pass = all(checks.values())

    result = {
        "round": "R119",
        "maps": ["island_c1", "island_c2"],
        "change": "native dct injected into c1/c2 and bspzip stale.txt marker removed; only PAKFILE touched; VPK replaced exactly two BSPs",
        "inventory": {
            "has_dct_count": inventory["has_dct_count"],
            "missing_dct_count": inventory["missing_dct_count"],
            "missing_maps": [x["map"] for x in inventory["inventory"] if not x["has_dct"]],
            "has_dct_maps": [x["map"] for x in inventory["inventory"] if x["has_dct"]],
        },
        "bsp": {"island_c1": c1, "island_c2": c2, "island_c3_control": c3},
        "vmf": vmf,
        "vpk": vpk["pack"],
        "console": console_counts,
        "checks": checks,
        "all_pass": all_pass,
        "backup": {
            "pre_dct": str(ROOT / "maps" / "r119_island_dct_backup_20261128-144441"),
            "pre_stale_cleanup": str(ROOT / "maps" / "r119_island_dct_cleanup_20261128-144850"),
        },
        "next": "R120 先补 wheat_c1/c3 的原生 DCT；其余 8 张按 wheat→maze→metro→skyscraper 轮转。全图巡检顺延 R121。",
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    if not all_pass:
        raise SystemExit("R119 最终审计未全通过")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
