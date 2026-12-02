# -*- coding: utf-8 -*-
"""R124 15 图全量静态巡检：BSP/DCT/实体/PVS/战役 VPK。"""
import hashlib
import io
import json
import re
import struct
import zipfile
from pathlib import Path

import srctools.bsp as B
from srctools.vpk import VPK

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
REPORTS = ROOT / "reports"

MAPS = [
    "island_c1", "island_c2", "island_c3",
    "wheat_c1", "wheat_c2", "wheat_c3",
    "maze_alone", "maze_c2", "maze_c3",
    "metro_c1", "metro_c2", "metro_c3",
    "skyscraper_c1", "skyscraper_c2", "skyscraper_c3",
]

PACK_MAPS = {
    "island_campaign.vpk": ["island_c1", "island_c2", "island_c3"],
    "wheat_campaign.vpk": ["wheat_c1", "wheat_c2", "wheat_c3"],
    "maze_campaign.vpk": ["maze_alone", "maze_c2", "maze_c3"],
}


def sha_bytes(data: bytes) -> str:
    """返回大写 SHA-256。"""
    return hashlib.sha256(data).hexdigest().upper()


def project_path(map_name: str) -> Path:
    """返回项目源 BSP 路径。"""
    if map_name in ("maze_alone", "maze_c3"):
        return ROOT / "maps" / f"{map_name}.bsp"
    return ROOT / "maps" / "campaign" / f"{map_name}.bsp"


def dct_info_bytes(data: bytes, map_name: str) -> dict:
    """从 BSP 字节里读 PAKFILE/DCT。"""
    entries = [struct.unpack_from("<iiii", data, 8 + i * 16) for i in range(64)]
    pak_off, pak_len = entries[40][1], entries[40][2]
    pak = data[pak_off:pak_off + pak_len]
    with zipfile.ZipFile(io.BytesIO(pak)) as z:
        names = z.namelist()
        if "stringtable_dictionary.dct" not in names:
            return {"has_dct": False, "pak_entries": len(names)}
        info = z.getinfo("stringtable_dictionary.dct")
        dct = z.read("stringtable_dictionary.dct")
    return {
        "has_dct": True,
        "dct_bytes": info.file_size,
        "dct_sha256": sha_bytes(dct),
        "dct_compress_type": info.compress_type,
        "bsp_paths": len(re.findall(("maps/" + map_name + ".bsp").encode(), dct)),
        "nav_paths": len(re.findall(("maps/" + map_name + ".nav").encode(), dct)),
        "test_residue": bool(re.search(b"r1[12][0-9]_", dct)),
        "pak_entries": len(names),
    }


def entity_info(data: bytes) -> dict:
    """统计 BSP entity lump 的实体数与缺 classname 块数。"""
    entries = [struct.unpack_from("<iiii", data, 8 + i * 16) for i in range(64)]
    off, length = entries[0][1], entries[0][2]
    text = data[off:off + length].decode("latin1", errors="ignore")
    blocks = re.findall(r"\{([^{}]*)\}", text)
    bad = [b for b in blocks if '"classname"' not in b]
    return {"entity_blocks": len(blocks), "classname_missing": len(bad)}


def pvs_info(path: Path) -> dict:
    """读 PVS 聚类与平均可见比例。"""
    bsp = B.BSP(str(path))
    vis = bsp.visibility
    clusters = len(vis.potentially_visible) if vis else 0
    ratios = []
    for arr in (vis.potentially_visible if vis else []):
        x = int.from_bytes(arr, "little")
        if clusters % 8:
            x &= (1 << clusters) - 1
        ratios.append(x.bit_count() / clusters)
    return {
        "clusters": clusters,
        "avg_visible_ratio": round(sum(ratios) / len(ratios), 4) if ratios else 0.0,
        "pvs_bytes": len(bsp.lumps[B.BSP_LUMPS.VISIBILITY].data),
    }


def main():
    rows = []
    checks = []

    def add(name: str, ok: bool, value):
        """追加检查项。"""
        checks.append({"check": name, "pass": bool(ok), "value": value})

    for m in MAPS:
        src = project_path(m)
        game = GAME / "maps" / f"{m}.bsp"
        sraw = src.read_bytes()
        graw = game.read_bytes()
        ssha, gsha = sha_bytes(sraw), sha_bytes(graw)
        dct = dct_info_bytes(graw, m)
        ent = entity_info(graw)
        pvs = pvs_info(game)
        rows.append({
            "map": m,
            "project": str(src),
            "game": str(game),
            "project_bytes": len(sraw),
            "project_sha256": ssha,
            "game_bytes": len(graw),
            "game_sha256": gsha,
            "source_game_same": ssha == gsha,
            "dct": dct,
            "entities": ent,
            "pvs": pvs,
        })
        add(f"{m} 源/游戏同哈希", ssha == gsha, [ssha[:16], gsha[:16]])
        add(f"{m} 有 DCT", dct.get("has_dct") is True, dct.get("has_dct"))
        add(f"{m} DCT stored", dct.get("dct_compress_type") == 0, dct.get("dct_compress_type"))
        add(f"{m} 实体无缺 classname", ent["classname_missing"] == 0, ent)
        add(f"{m} PVS 可读", pvs["clusters"] > 0, pvs)

    # 三套战役包
    vpk_rows = []
    for pack_name, pack_maps in PACK_MAPS.items():
        p = GAME / "addons" / pack_name
        if not p.exists():
            vpk_rows.append({"pack": pack_name, "exists": False})
            add(f"{pack_name} 存在", False, str(p))
            continue
        v = VPK(str(p))
        names = list(v.filenames())
        infos = list(v.fileinfos())
        vpk_rows.append({
            "pack": pack_name,
            "exists": True,
            "bytes": p.stat().st_size,
            "sha256": sha_bytes(p.read_bytes()),
            "entries": len(names),
            "map_entries": {},
        })
        add(f"{pack_name} 条目数", len(names) > 0, len(names))
        for m in pack_maps:
            key = f"maps/{m}.bsp"
            idx = names.index(key) if key in names else -1
            if idx < 0:
                vpk_rows[-1]["map_entries"][m] = {"found": False}
                add(f"{pack_name} {m} 存在", False, key)
                continue
            data = infos[idx].read()
            info = {"found": True, "bytes": len(data), "sha256": sha_bytes(data)}
            info.update(dct_info_bytes(data, m))
            vpk_rows[-1]["map_entries"][m] = info
            add(f"{pack_name} {m} 与 loose 同哈希", info["sha256"] == sha_bytes((GAME / "maps" / f"{m}.bsp").read_bytes()), info["sha256"][:16])
            add(f"{pack_name} {m} 包内 DCT", info.get("has_dct") is True, info.get("has_dct"))

    anomaly = [r["map"] for r in rows if not r["source_game_same"] or not r["dct"].get("has_dct") or r["entities"]["classname_missing"]]
    add("15 图无静态异常", anomaly == [], anomaly)
    add("15 图 DCT 全覆盖", sum(1 for r in rows if r["dct"].get("has_dct")) == 15, sum(1 for r in rows if r["dct"].get("has_dct")))

    audit = {
        "round": "R124",
        "type": "15_map_static_inspection",
        "summary": {
            "checks": len(checks),
            "passed": sum(1 for c in checks if c["pass"]),
            "all_pass": all(c["pass"] for c in checks),
            "maps": len(rows),
            "dct_missing": [r["map"] for r in rows if not r["dct"].get("has_dct")],
            "entity_bad": [r["map"] for r in rows if r["entities"]["classname_missing"]],
            "hash_mismatch": [r["map"] for r in rows if not r["source_game_same"]],
        },
        "checks": checks,
        "maps": rows,
        "vpks": vpk_rows,
    }
    (REPORTS / "r124_static_audit.json").write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit["summary"], ensure_ascii=False, indent=2))
    for c in checks:
        if not c["pass"]:
            print("FAIL", c["check"], c["value"])
    return 0 if audit["summary"]["all_pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
