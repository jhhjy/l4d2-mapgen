# -*- coding: utf-8 -*-
"""R121 最终审计：maze 三图 DCT + maze_alone 实体修复 + VPK/进图/15图缺口。"""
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
BACKUP = MAPS / "r121_maze_dct_backup_20261128-151938"
AUDIT = ROOT / "reports" / "r121_final_audit.json"
PACK = MAPS / "maze_campaign.vpk"
GAME_PACK = GAME / "addons" / "maze_campaign.vpk"

TARGET = {
    "maze_alone": {
        "target": MAPS / "maze_alone.bsp",
        "base": MAPS / "maze_alone_fixed_entity.bsp",
        "bytes": 14167587,
        "sha": "6DC30ED0C932477D03DCAC481A32D2C5DCBFA7BFE6C16B28C76A05AACACEDCCE",
        "dct_bytes": 1491965,
        "dct_sha": "CAECDEE79609BA4BB8E8A7064170AFABFD4F1AB539794BAB552F7D95A7257759",
    },
    "maze_c2": {
        "target": MAPS / "campaign" / "maze_c2.bsp",
        "base": BACKUP / "maze_c2.bsp",
        "bytes": 14151832,
        "sha": "DD7B9B4236EA8A6F59E7DFFC9DE92628FF3C9D5063E4A517EEE28C88EF8D533C",
        "dct_bytes": 1492171,
        "dct_sha": "B8999EE00F4A510639AC44DD7C796DF73E17E0854233C533B11ABD3C4A0B0ACE",
    },
    "maze_c3": {
        "target": MAPS / "maze_c3.bsp",
        "base": BACKUP / "maze_c3.bsp",
        "bytes": 14497582,
        "sha": "3A43F5F1760F708DFB75A1035E4EEA8A0EA5160795E53BA65DEAB666DED08306",
        "dct_bytes": 1491921,
        "dct_sha": "79E835F67910E033D126CBDECC373C425BA4EAB90287EBB532C4EE2350FB1950",
    },
}
VPK_EXPECT = {
    "entries": 191,
    "bytes": 78357880,
    "sha": "C719D06125348019F96E1602B1167D9F827F020E64444CC79CE9514BB51ED0EA",
}


def sha(p: Path) -> str:
    """文件 SHA256。"""
    return hashlib.sha256(p.read_bytes()).hexdigest().upper()


def count(text: str, pat: str) -> int:
    """固定字符串统计。"""
    return len(re.findall(re.escape(pat), text))


def dct_info(path: Path, m: str) -> dict:
    """DCT 与 PAKFILE 检查。"""
    bsp = BSP(str(path))
    data = bytes(bsp.lumps[BSP_LUMPS.PAKFILE].data)
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        names = z.namelist()
        if "stringtable_dictionary.dct" not in names:
            return {"has_dct": False, "entries": names}
        d = z.read("stringtable_dictionary.dct")
        info = z.getinfo("stringtable_dictionary.dct")
        return {
            "has_dct": True,
            "entries": names,
            "bytes": len(d),
            "sha": hashlib.sha256(d).hexdigest().upper(),
            "compress_type": info.compress_type,
            "bsp_paths": len(re.findall((r"maps/" + m + r"\.bsp").encode(), d)),
            "nav_paths": len(re.findall((r"maps/" + m + r"\.nav").encode(), d)),
            "residue": bool(re.search(rb"r120|r121|_r121|test_dct", d)),
            "props": len(bsp.props),
        }


def main() -> int:
    """执行审计。"""
    checks = []

    def add(name: str, ok: bool, detail: object) -> None:
        """记录一项。"""
        checks.append({"check": name, "pass": bool(ok), "detail": detail})

    all_maps = [
        "island_c1", "island_c2", "island_c3", "wheat_c1", "wheat_c2", "wheat_c3",
        "maze_alone", "maze_c2", "maze_c3", "metro_c1", "metro_c2", "metro_c3",
        "skyscraper_c1", "skyscraper_c2", "skyscraper_c3",
    ]
    missing = [m for m in all_maps if not (GAME / "maps" / f"{m}.bsp").exists()]
    add("15 game loose BSP exist", not missing, missing)

    for m, exp in TARGET.items():
        target: Path = exp["target"]
        game = GAME / "maps" / f"{m}.bsp"
        if not target.exists() or not game.exists():
            add(f"{m} files exist", False, {"target": str(target), "game": str(game)})
            continue
        add(f"{m} target bytes", target.stat().st_size == exp["bytes"], target.stat().st_size)
        add(f"{m} target sha", sha(target) == exp["sha"], sha(target))
        add(f"{m} game sync", sha(game) == exp["sha"], sha(game))

        info = dct_info(target, m)
        add(f"{m} has dct", info.get("has_dct") is True, info.get("entries"))
        add(f"{m} dct bytes/sha", info.get("bytes") == exp["dct_bytes"] and info.get("sha") == exp["dct_sha"], {
            "bytes": info.get("bytes"), "sha": info.get("sha")
        })
        add(f"{m} dct stored", info.get("compress_type") == 0, info.get("compress_type"))
        add(f"{m} dct paths", info.get("bsp_paths") == 2 and info.get("nav_paths") == 1 and info.get("residue") is False, {
            "bsp": info.get("bsp_paths"), "nav": info.get("nav_paths"), "residue": info.get("residue")
        })
        add(f"{m} props parse", info.get("props") == 243, info.get("props"))

        base: Path = exp["base"]
        if not base.exists():
            add(f"{m} base exists", False, str(base))
            continue
        _, base_blobs, base_rev = read_blobs(base)
        _, tar_blobs, tar_rev = read_blobs(target)
        diffs = [i for i in range(64) if tar_blobs[i] != base_blobs[i]]
        add(f"{m} only PAKFILE changed", diffs == [BSP_LUMPS.PAKFILE.value], diffs)
        add(f"{m} GAME_LUMP untouched", tar_blobs[BSP_LUMPS.GAME_LUMP.value] == base_blobs[BSP_LUMPS.GAME_LUMP.value], len(tar_blobs[BSP_LUMPS.GAME_LUMP.value]))
        add(f"{m} revision preserved", tar_rev == base_rev, {"base": base_rev.hex(), "target": tar_rev.hex()})

    # maze_alone 两个实体的 classname 修复
    bsp = BSP(str(TARGET["maze_alone"]["target"]))
    bad = [(i, e.get("classname")) for i, e in enumerate(bsp.ents.entities) if not e.get("classname")]
    targets = {t: [] for t in ("maze_detail_r39_pallet", "maze_detail_r39_trash")}
    for e in bsp.ents.entities:
        if e.get("targetname") in targets:
            targets[e["targetname"]].append(e.get("classname"))
    add("maze_alone no missing classname", not bad, bad)
    add("maze_alone two classnames", all(v == ["prop_dynamic_override"] for v in targets.values()), targets)

    # VPK
    if not PACK.exists() or not GAME_PACK.exists():
        add("maze vpk exist", False, [str(PACK), str(GAME_PACK)])
    else:
        add("maze vpk bytes", PACK.stat().st_size == VPK_EXPECT["bytes"], PACK.stat().st_size)
        add("maze vpk sha", sha(PACK) == VPK_EXPECT["sha"], sha(PACK))
        add("maze vpk game sync", sha(GAME_PACK) == VPK_EXPECT["sha"], sha(GAME_PACK))
        new = VPK(str(PACK))
        old = VPK(str(BACKUP / "maze_campaign.vpk"))
        ni = {f.name: f for f in new.fileinfos()}
        oi = {f.name: f for f in old.fileinfos()}
        add("maze vpk entries", len(ni) == VPK_EXPECT["entries"], len(ni))
        changed = [n for n in sorted(ni) if hashlib.sha256(ni[n].read()).hexdigest() != hashlib.sha256(oi[n].read()).hexdigest()]
        add("maze vpk only three", changed == ["maps/maze_alone.bsp", "maps/maze_c2.bsp", "maps/maze_c3.bsp"], changed)
        add("maze vpk no test", all("r121" not in n for n in ni), [n for n in ni if "r121" in n])

    # 进图
    for m in TARGET:
        log = ROOT / "reports" / f"r121_{m}_after_console.log"
        if not log.exists():
            add(f"{m} console exists", False, str(log))
            continue
        text = log.read_text(encoding="utf-8", errors="replace")
        add(f"{m} Host_NewGame", count(text, f"Host_NewGame on map {m}") >= 1, count(text, f"Host_NewGame on map {m}"))
        add(f"{m} missing/notfinal zero", count(text, "missing stringtable dictionary") == 0 and count(text, "This map is not final") == 0, {
            "missing": count(text, "missing stringtable dictionary"), "notfinal": count(text, "This map is not final")
        })
        add(f"{m} no classname/model/error", all(count(text, k) == 0 for k in ("classname missing from entity", "CModelLoader::FindModel", "ERROR", "Leak")), {
            "classname": count(text, "classname missing from entity"),
            "model": count(text, "CModelLoader::FindModel"),
            "error": count(text, "ERROR"),
            "leak": count(text, "Leak"),
        })

    # DCT 盘点
    inv = json.loads((ROOT / "reports" / "r121_dct_inventory.json").read_text(encoding="utf-8"))
    expected_with = ["island_c1", "island_c2", "island_c3", "wheat_c1", "wheat_c2", "wheat_c3", "maze_alone", "maze_c2", "maze_c3", "metro_c3"]
    expected_missing = ["metro_c1", "metro_c2", "skyscraper_c1", "skyscraper_c2", "skyscraper_c3"]
    add("dct inventory 10 with", sorted(inv.get("with_dct", [])) == sorted(expected_with), inv.get("with_dct"))
    add("dct inventory 5 missing", sorted(inv.get("missing_dct", [])) == sorted(expected_missing), inv.get("missing_dct"))

    all_pass = all(c["pass"] for c in checks)
    result = {
        "round": "R121",
        "all_pass": all_pass,
        "checks_total": len(checks),
        "checks_pass": sum(1 for c in checks if c["pass"]),
        "checks": checks,
        "target": {k: {kk: vv for kk, vv in v.items() if kk in ("bytes", "sha", "dct_bytes", "dct_sha")} for k, v in TARGET.items()},
        "vpk": VPK_EXPECT,
        "dct_inventory": {"with": inv.get("with_dct"), "missing": inv.get("missing_dct")},
    }
    AUDIT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({
        "all_pass": all_pass,
        "checks_total": len(checks),
        "checks_pass": result["checks_pass"],
        "failures": [c for c in checks if not c["pass"]],
    }, ensure_ascii=False, indent=2))
    return 0 if all_pass else 1


if __name__ == "__main__":
    raise SystemExit(main())
