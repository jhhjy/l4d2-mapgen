# -*- coding: utf-8 -*-
"""R243：metro_c3 防滑条 BSP 合并 PAK、同步 NAV 头并安装。

本轮只改了 8 组首级踏步防滑条，不改 NAV 几何；沿用改前 NAV，
仅同步 bsp_size，避免整图 nav_generate 打乱 BOT 路径。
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
BACKUP = Path(r"D:\L4D2_Work\r243_metro_c3_threshold_20261201-063517")
VMF = ROOT / "maps" / "campaign" / "metro_c3.vmf"
BSP = ROOT / "maps" / "campaign" / "metro_c3.bsp"
GAME_BSP = GAME / "maps" / "metro_c3.bsp"
GAME_NAV = GAME / "maps" / "metro_c3.nav"
OUT = ROOT / "reports" / "r243_metro_c3_final_audit.json"


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def pak_entries(path: Path) -> dict[str, bytes]:
    """读取 BSP 内 PAKFILE，保留原始字节。"""
    b = BSPFile(path)
    raw = b.get_lump(BSP_LUMPS.PAKFILE)
    if not raw:
        return {}
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        return {name: z.read(name) for name in z.namelist()}


def write_pak(path: Path, entries: dict[str, bytes]) -> None:
    """按 ZIP_STORED 写回 PAK；R242 已复现 DCT 被压缩会导致引擎丢字典。"""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED, allowZip64=True) as z:
        for name, data in entries.items():
            z.writestr(name, data)
    b = BSPFile(path)
    b.replace_lump("PAKFILE", BSP_LUMPS.PAKFILE, buf.getvalue())
    b.save()


def main() -> int:
    if not BSP.exists():
        raise RuntimeError("新 BSP 不存在")
    old_bsp = BACKUP / "metro_c3_pre.bsp"
    old_pak = pak_entries(old_bsp)
    new_pak = pak_entries(BSP)
    merged = dict(old_pak)
    merged.update(new_pak)
    if "stringtable_dictionary.dct" not in merged:
        raise RuntimeError("合并后仍缺 DCT")
    write_pak(BSP, merged)

    b = BSPFile(BSP)
    ents = list(b.ents.entities)
    classes = Counter(e["classname"] for e in ents)
    static_count = len(b.props)
    pak_names = b.pakfile.namelist() if b.pakfile else []

    # 只做几何微调，不跑 nav_generate；用改前游戏 NAV，改 bsp_size。
    nav_raw = bytearray((BACKUP / "game_metro_c3_pre.nav").read_bytes())
    magic, version, subversion, reserved, old_nav_size = struct.unpack_from("<IHHII", nav_raw, 0)
    if magic != 0xFEEDFACE or version != 16 or subversion != 0:
        raise RuntimeError(f"NAV 头异常：{magic:#x} v{version}.{subversion}")
    new_size = BSP.stat().st_size
    struct.pack_into("<I", nav_raw, 12, new_size)
    GAME_NAV.write_bytes(bytes(nav_raw))
    shutil.copy2(BSP, GAME_BSP)

    # 装机后复核：游戏副本与 workspace 同哈希，DCT 仍存在。
    game_b = BSPFile(GAME_BSP)
    game_pak = game_b.pakfile.namelist() if game_b.pakfile else []
    audit = {
        "round": "R243",
        "map": "metro_c3",
        "change": "8 stair first-step yellow nosings at four elevators (func_detail)",
        "backup": str(BACKUP),
        "vmf": {"bytes": VMF.stat().st_size, "sha256": sha(VMF)},
        "bsp": {
            "bytes_before": old_bsp.stat().st_size,
            "sha256_before": sha(old_bsp),
            "bytes_after": BSP.stat().st_size,
            "sha256_after": sha(BSP),
            "entities": len(ents),
            "static_props": static_count,
            "prop_dynamic_entities": classes.get("prop_dynamic", 0),
            "prop_dynamic_override_entities": classes.get("prop_dynamic_override", 0),
            "func_brush_entities": classes.get("func_brush", 0),
            "func_detail_entities": classes.get("func_detail", 0),
            "class_counts_selected": {
                k: classes.get(k, 0) for k in ("func_brush", "func_detail", "prop_static", "prop_dynamic", "prop_dynamic_override")
            },
        },
        "entity_delta_explained": {
            "old_entities": 636,
            "new_entities": len(ents),
            "old_only": [
                {"classname": "prop_dynamic", "targetname": "r130_night_trash", "model": "models/props_interiors/trashcan01.mdl"},
                {"classname": "prop_dynamic", "targetname": "r130_night_paper", "model": "models/props/cs_militia/newspaperstack01.mdl"},
            ],
            "note": "旧 BSP 残留两个 VMF 已不存在的 r130 道具；本次重编译按当前 VMF 移除，r243 防滑条使用 func_detail 并合并进世界几何，不增加 BSP 点实体。",
        },
        "pak": {
            "old_entries": len(old_pak),
            "new_entries_before_merge": len(new_pak),
            "merged_entries": len(pak_names),
            "merged_names": sorted(pak_names),
            "dct": [x for x in pak_names if x.endswith(".dct")],
            "vhv_count": len([x for x in pak_names if x.endswith(".vhv")]),
            "compression": "ZIP_STORED",
        },
        "nav": {
            "game_bytes": GAME_NAV.stat().st_size,
            "game_sha256": sha(GAME_NAV),
            "old_bsp_size": old_nav_size,
            "new_bsp_size": new_size,
            "header": list(struct.unpack_from("<IHHII", nav_raw, 0)),
            "geometry_changed": True,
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
    if len(ents) != 634 or static_count != 219 or classes.get("func_brush", 0) != 16:
        audit["pass"] = False
        audit["fail_reason"] = f"entities={len(ents)} static={static_count} func_brush={classes.get('func_brush', 0)}"
    if not audit["pak"]["dct"] or not audit["game_copies"]["dct"]:
        audit["pass"] = False
        audit["fail_reason"] = "DCT 缺失"
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    print("WROTE", OUT)
    return 0 if audit["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
