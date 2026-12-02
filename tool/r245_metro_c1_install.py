# -*- coding: utf-8 -*-
"""R245：metro_c1 合并旧 DCT、同步 NAV 头并安装。

只换材质；不跑 nav_generate，沿用改前游戏 NAV，仅改头里的 bsp_size。
新编译的 cubemap 路径已变为 materials/maps/metro_c1，保留新 PAK，
只从旧 BSP 补 stringtable_dictionary.dct，避免混入旧路径资源。
"""
from __future__ import annotations

import hashlib
import io
import json
import shutil
import struct
import zipfile
from collections import Counter
from pathlib import Path

from srctools.bsp import BSP as BSPFile, BSP_LUMPS

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
BACKUP = Path(r"D:\L4D2_Work\r245_metro_c1_tactile_20261201-090651")
VMF = ROOT / "maps" / "campaign" / "metro_c1.vmf"
BSP = ROOT / "maps" / "campaign" / "metro_c1.bsp"
GAME_BSP = GAME / "maps" / "metro_c1.bsp"
GAME_NAV = GAME / "maps" / "metro_c1.nav"
OLD_BSP = BACKUP / "metro_c1_pre.bsp"
OLD_NAV = BACKUP / "game_metro_c1_pre.nav"
NEW_UNMERGED = BACKUP / "metro_c1_new_unmerged.bsp"
OUT = ROOT / "reports" / "r245_metro_c1_final_audit.json"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def pak_entries(path: Path) -> tuple[dict[str, bytes], dict[str, int]]:
    """读取 PAK 条目与压缩方法。"""
    b = BSPFile(path)
    raw = b.get_lump(BSP_LUMPS.PAKFILE)
    if not raw:
        return {}, {}
    data = {}
    methods = {}
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        for info in z.infolist():
            data[info.filename] = z.read(info.filename)
            methods[info.filename] = info.compress_type
    return data, methods


def write_pak(path: Path, entries: dict[str, bytes]) -> None:
    """统一 ZIP_STORED 写回，DCT 不允许 DEFLATE。"""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED, allowZip64=True) as z:
        for name, data in entries.items():
            z.writestr(name, data)
    b = BSPFile(path)
    b.replace_lump("PAKFILE", BSP_LUMPS.PAKFILE, buf.getvalue())
    b.save()


def ent_ids(path: Path) -> list[str]:
    b = BSPFile(path)
    return ["|".join([str(e["classname"]), str(e.get("targetname", "")), str(e.get("model", ""))]) for e in b.ents.entities]


def main() -> int:
    if not BSP.exists():
        raise RuntimeError("新 BSP 不存在")
    if not NEW_UNMERGED.exists():
        shutil.copy2(BSP, NEW_UNMERGED)

    old_pak, old_methods = pak_entries(OLD_BSP)
    new_pak, new_methods = pak_entries(BSP)
    if "stringtable_dictionary.dct" not in old_pak:
        raise RuntimeError("改前 BSP 没有 DCT，不能补")
    if "stringtable_dictionary.dct" in new_pak:
        raise RuntimeError("新 BSP 已有 DCT，不重复合并")
    merged = dict(new_pak)
    merged["stringtable_dictionary.dct"] = old_pak["stringtable_dictionary.dct"]
    write_pak(BSP, merged)

    b = BSPFile(BSP)
    ents = list(b.ents.entities)
    classes = Counter(str(e["classname"]) for e in ents)
    static_count = len(list(b.props))
    pak_names = b.pakfile.namelist() if b.pakfile else []

    # NAV 沿用改前几何，只同步头里的 bsp_size。
    nav = bytearray(OLD_NAV.read_bytes())
    magic, version, subversion, reserved, old_nav_size = struct.unpack_from("<IHHII", nav, 0)
    if magic != 0xFEEDFACE or version != 16 or subversion != 0:
        raise RuntimeError(f"NAV 头异常：{magic:#x} v{version}.{subversion}")
    new_size = BSP.stat().st_size
    struct.pack_into("<I", nav, 12, new_size)
    GAME_NAV.write_bytes(bytes(nav))
    shutil.copy2(BSP, GAME_BSP)

    old_ents = ent_ids(OLD_BSP)
    new_ents = ent_ids(BSP)
    old_set = Counter(old_ents)
    new_set = Counter(new_ents)
    old_only = sorted((old_set - new_set).elements())
    new_only = sorted((new_set - old_set).elements())

    game_b = BSPFile(GAME_BSP)
    game_pak = game_b.pakfile.namelist() if game_b.pakfile else []
    audit = {
        "round": "R245",
        "map": "metro_c1",
        "change": "8 lower platform edge strips -> coord2map/metro_tactile_yellow",
        "backup": str(BACKUP),
        "vmf": {"bytes": VMF.stat().st_size, "sha256": sha(VMF)},
        "bsp": {
            "bytes_before": OLD_BSP.stat().st_size,
            "sha256_before": sha(OLD_BSP),
            "bytes_after": BSP.stat().st_size,
            "sha256_after": sha(BSP),
            "unmerged_bytes": NEW_UNMERGED.stat().st_size,
            "unmerged_sha256": sha(NEW_UNMERGED),
            "entities": len(ents),
            "static_props": static_count,
            "class_counts": {k: classes.get(k, 0) for k in ("func_brush", "func_detail", "prop_static", "prop_dynamic", "prop_dynamic_override")},
        },
        "entity_delta_explained": {
            "old_entities": len(old_ents),
            "new_entities": len(new_ents),
            "old_only": old_only,
            "new_only": new_only,
            "note": "重编译前已把旧 BSP 的 4 个 r125_detail_* 补回 VMF；新旧实体完全一致。",
        },
        "pak": {
            "old_entries": len(old_pak),
            "new_entries_before_merge": len(new_pak),
            "merged_entries": len(pak_names),
            "merged_names": sorted(pak_names),
            "dct": [x for x in pak_names if x.endswith(".dct")],
            "vhv_count": len([x for x in pak_names if x.endswith(".vhv")]),
            "compression": "ZIP_STORED",
            "old_methods_all_stored": all(v == 0 for v in old_methods.values()),
            "new_methods_all_stored": all(v == 0 for v in new_methods.values()),
        },
        "nav": {
            "game_bytes": GAME_NAV.stat().st_size,
            "game_sha256": sha(GAME_NAV),
            "old_bsp_size": old_nav_size,
            "new_bsp_size": new_size,
            "header": list(struct.unpack_from("<IHHII", nav, 0)),
            "geometry_changed": False,
            "nav_generate": False,
        },
        "game_copies": {
            "bsp_bytes": GAME_BSP.stat().st_size,
            "bsp_sha256": sha(GAME_BSP),
            "nav_bytes": GAME_NAV.stat().st_size,
            "nav_sha256": sha(GAME_NAV),
            "dct": [x for x in game_pak if x.endswith(".dct")],
        },
        "pass": True,
    }
    if len(ents) != 480 or static_count != 159:
        audit["pass"] = False
        audit["fail_reason"] = f"entities={len(ents)} static={static_count}"
    if new_only or old_only:
        audit["pass"] = False
        audit["fail_reason"] = "实体差异：" + str({"old_only": old_only, "new_only": new_only})
    if not audit["pak"]["dct"] or not audit["game_copies"]["dct"]:
        audit["pass"] = False
        audit["fail_reason"] = "DCT 缺失"
    if len(pak_names) != 14:
        audit["pass"] = False
        audit["fail_reason"] = f"PAK 条目 {len(pak_names)} != 14"
    if audit["game_copies"]["bsp_sha256"] != audit["bsp"]["sha256_after"]:
        audit["pass"] = False
        audit["fail_reason"] = "游戏 BSP 与源 BSP 哈希不一致"
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    print("WROTE", OUT)
    return 0 if audit["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
