# -*- coding: utf-8 -*-
"""R120c 最终审计：麦田 c1/c3 DCT + GAME_LUMP 偏移修正 + VPK/进图/15图缺口。"""
from __future__ import annotations

import hashlib
import io
import json
import re
import sys
import zipfile
from pathlib import Path

from srctools.bsp import BSP, BSP_LUMPS
from srctools.vpk import VPK

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
sys.path.insert(0, str(ROOT / "tool"))
from r119_inject_island_dct import read_blobs  # noqa: E402

GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
MAPS = ROOT / "maps"
SOURCE = MAPS / "r120_wheat_dct_backup_20261128-145503"
GAMELUMP_BACKUP = MAPS / "r120_wheat_gamelump_backup_20261128-151124"
AUDIT_PATH = ROOT / "reports" / "r120_final_audit.json"

TARGET = {
    "wheat_c1": {
        "bytes": 15016700,
        "sha": "D6BE7F3B57C24C7DFFA154D4A1414903EDE06D2315BBA5A6687D2B80769E4C4F",
        "bsps": 2,
        "navs": 1,
        "dct_bytes": 1491692,
        "dct_sha": "C46E700C832B67FD7292D6AE7D3556E32EB3BB33954408C9B4DB2BECB62088BB",
        "props": 1656,
    },
    "wheat_c3": {
        "bytes": 15014648,
        "sha": "9796FE910E5E73E1563FE13A508ED9DF435AE0F6BF617E4A975AFE9F1B5E76B5",
        "bsps": 2,
        "navs": 1,
        "dct_bytes": 1491692,
        "dct_sha": "39CB48CE1EBBBC9410EEA4A2A1940225677C27DC90522AA14DE95D9102A25EEE",
        "props": 1658,
    },
}
CURRENT_VPK = {
    "bytes": 109491485,
    "sha": "0475AF1411D82F9DA3BAACA917C621FE55D1288D034748BE4DBB40741A7015CC",
    "entries": 201,
}


def sha(path: Path) -> str:
    """文件 SHA256。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def count(text: str, pat: str) -> int:
    """统计固定字符串出现次数。"""
    return len(re.findall(re.escape(pat), text))


def dct_info(path: Path, map_name: str) -> dict:
    """读取 BSP PAKFILE 中的 DCT。"""
    bsp = BSP(str(path))
    data = bytes(bsp.lumps[BSP_LUMPS.PAKFILE].data)
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        names = z.namelist()
        if "stringtable_dictionary.dct" not in names:
            return {"has_dct": False, "pak_entries": names}
        d = z.read("stringtable_dictionary.dct")
        return {
            "has_dct": True,
            "pak_entries": names,
            "dct_bytes": len(d),
            "dct_sha": hashlib.sha256(d).hexdigest().upper(),
            "bsp_paths": len(re.findall((r"maps/" + map_name + r"\.bsp").encode(), d)),
            "nav_paths": len(re.findall((r"maps/" + map_name + r"\.nav").encode(), d)),
            "residue": bool(re.search(rb"r120|_r120|test_dct", d)),
        }


def main() -> int:
    """逐项执行，任何硬性项失败都不写 all_pass。"""
    checks: list[dict] = []

    def add(name: str, ok: bool, detail: object) -> None:
        """记录一项审计。"""
        checks.append({"check": name, "pass": bool(ok), "detail": detail})

    # 1) 15 图游戏 loose 存在
    all_maps = [
        "island_c1", "island_c2", "island_c3",
        "wheat_c1", "wheat_c2", "wheat_c3",
        "maze_alone", "maze_c2", "maze_c3",
        "metro_c1", "metro_c2", "metro_c3",
        "skyscraper_c1", "skyscraper_c2", "skyscraper_c3",
    ]
    missing_files = [m for m in all_maps if not (GAME / "maps" / f"{m}.bsp").exists()]
    add("15 game loose BSP exist", not missing_files, {"missing": missing_files})

    # 2-6) 每张 wheat 的地图/包/DCT/静态道具/GAME_LUMP
    for m, exp in TARGET.items():
        proj = MAPS / "campaign" / f"{m}.bsp"
        game = GAME / "maps" / f"{m}.bsp"
        add(f"{m} project bytes", proj.stat().st_size == exp["bytes"], proj.stat().st_size)
        add(f"{m} project sha", sha(proj) == exp["sha"], sha(proj))
        add(f"{m} game loose sync", game.exists() and sha(game) == exp["sha"], sha(game) if game.exists() else "missing")

        info = dct_info(proj, m)
        add(f"{m} has dct", info.get("has_dct") is True, info.get("pak_entries"))
        add(f"{m} dct bytes/sha", info.get("dct_bytes") == exp["dct_bytes"] and info.get("dct_sha") == exp["dct_sha"], {
            "bytes": info.get("dct_bytes"), "sha": info.get("dct_sha")
        })
        add(f"{m} dct paths", info.get("bsp_paths") == exp["bsps"] and info.get("nav_paths") == exp["navs"] and info.get("residue") is False, {
            "bsp_paths": info.get("bsp_paths"), "nav_paths": info.get("nav_paths"), "residue": info.get("residue")
        })

        bsp = BSP(str(proj))
        props = bsp.props
        add(f"{m} static props parse", len(props) == exp["props"] and all(p.model for p in props), {
            "count": len(props), "empty": sum(1 for p in props if not p.model)
        })

        # 只允许 PAKFILE 与 GAME_LUMP 变化；GAME_LUMP 仅内部绝对偏移变化。
        orig = SOURCE / f"{m}.bsp"
        cur_raw, cur_blobs, cur_rev = read_blobs(proj)
        old_raw, old_blobs, old_rev = read_blobs(orig)
        diff = [i for i in range(64) if i not in (BSP_LUMPS.PAKFILE.value, BSP_LUMPS.GAME_LUMP.value) and cur_blobs[i] != old_blobs[i]]
        add(f"{m} only pak/game lump changed", not diff and cur_rev == old_rev, {
            "other_lump_diffs": diff, "revision_same": cur_rev == old_rev
        })

    # 7) VPK 完整性
    pack = MAPS / "wheat_campaign.vpk"
    backup_pack = SOURCE / "wheat_campaign.vpk"
    game_pack = GAME / "addons" / "wheat_campaign.vpk"
    add("vpk bytes", pack.stat().st_size == CURRENT_VPK["bytes"], pack.stat().st_size)
    add("vpk sha", sha(pack) == CURRENT_VPK["sha"], sha(pack))
    add("vpk game sync", game_pack.exists() and sha(game_pack) == CURRENT_VPK["sha"], sha(game_pack) if game_pack.exists() else "missing")

    new = VPK(str(pack))
    old = VPK(str(backup_pack))
    new_names = {fi.name for fi in new.fileinfos()}
    old_names = {fi.name for fi in old.fileinfos()}
    new_info = {fi.name: fi for fi in new.fileinfos()}
    old_info = {fi.name: fi for fi in old.fileinfos()}
    add("vpk entry count", len(new_names) == CURRENT_VPK["entries"], len(new_names))
    add("vpk same entry set", new_names == old_names, {
        "added": sorted(new_names - old_names), "removed": sorted(old_names - new_names)
    })
    changed = []
    for name in sorted(new_names):
        if hashlib.sha256(new_info[name].read()).hexdigest() != hashlib.sha256(old_info[name].read()).hexdigest():
            changed.append(name)
    add("vpk only two BSP changed", changed == ["maps/wheat_c1.bsp", "maps/wheat_c3.bsp"], changed)

    # 8) DCT 盘点：7 有 / 8 缺
    inv = json.loads((ROOT / "reports" / "r120_dct_inventory.json").read_text(encoding="utf-8"))
    expected_with = ["island_c1", "island_c2", "island_c3", "wheat_c1", "wheat_c2", "wheat_c3", "metro_c3"]
    expected_missing = ["maze_alone", "maze_c2", "maze_c3", "metro_c1", "metro_c2", "skyscraper_c1", "skyscraper_c2", "skyscraper_c3"]
    add("dct inventory 7 with", sorted(inv.get("with_dct", [])) == sorted(expected_with), inv.get("with_dct"))
    add("dct inventory 8 missing", sorted(inv.get("missing_dct", [])) == sorted(expected_missing), inv.get("missing_dct"))

    # 9) 进图/R120 引擎错误
    for m in ("wheat_c1", "wheat_c3"):
        log = ROOT / "reports" / f"r120c_{m}_after_console.log"
        if not log.exists():
            add(f"{m} console exists", False, str(log))
            continue
        text = log.read_text(encoding="utf-8", errors="replace")
        add(f"{m} Host_NewGame", count(text, f"Host_NewGame on map {m}") >= 1, count(text, f"Host_NewGame on map {m}"))
        add(f"{m} missing/notfinal zero", count(text, "missing stringtable dictionary") == 0 and count(text, "This map is not final") == 0, {
            "missing": count(text, "missing stringtable dictionary"),
            "not_final": count(text, "This map is not final"),
        })
        add(f"{m} no model/engine/leak error", count(text, "CModelLoader::FindModel") == 0 and count(text, "ERROR") == 0 and count(text, "Leak") == 0, {
            "model": count(text, "CModelLoader::FindModel"),
            "error": count(text, "ERROR"),
            "leak": count(text, "Leak"),
        })

    # 10) GAME_LUMP 修正审计
    fix = json.loads((ROOT / "reports" / "r120_wheat_gamelump_fix_audit.json").read_text(encoding="utf-8"))
    fix_ok = all(
        r["game_lump"]["props_parsed"] == TARGET[r["map"]]["props"]
        and r["game_lump"]["empty_models"] == 0
        and r["bsp"]["non_gamelump_lump_diffs"] == []
        for r in fix["results"]
    )
    add("gamelump fix audit clean", fix_ok, fix["results"])

    # 11) 临时测试图不进入正式包
    add("vpk no test map", all("r120_dct_wheat" not in n for n in new_names), [n for n in new_names if "r120_dct" in n])

    all_pass = all(c["pass"] for c in checks)
    result = {
        "round": "R120c",
        "all_pass": all_pass,
        "checks_total": len(checks),
        "checks_pass": sum(1 for c in checks if c["pass"]),
        "checks": checks,
        "target": TARGET,
        "vpk": CURRENT_VPK,
        "dct_inventory": {"with": inv.get("with_dct"), "missing": inv.get("missing_dct")},
    }
    AUDIT_PATH.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({
        "all_pass": all_pass,
        "checks_total": len(checks),
        "checks_pass": result["checks_pass"],
        "failures": [c for c in checks if not c["pass"]],
    }, ensure_ascii=False, indent=2))
    return 0 if all_pass else 1


if __name__ == "__main__":
    raise SystemExit(main())
