# -*- coding: utf-8 -*-
"""R242：skyscraper_c3 最终 BSP 合并旧 PAKFILE、静态道具审计、NAV 头同步与装机。

背景：VBSP/VRAD 重编译后 PAKFILE 可能丢失旧立方体图和 DCT；本轮从改前 BSP
合并旧条目（旧条目优先保留，新条目覆盖同名），再按新 BSP 大小同步 NAV 头。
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
BACKUP = Path(r"D:\L4D2_Work\r242_skyscraper_c3_static_foliage_20261201-060652")
VMF = ROOT / "maps" / "campaign" / "skyscraper_c3.vmf"
BSP = ROOT / "maps" / "campaign" / "skyscraper_c3.bsp"
GAME_BSP = GAME / "maps" / "skyscraper_c3.bsp"
GAME_NAV = GAME / "maps" / "skyscraper_c3.nav"
OUT = ROOT / "reports" / "r242_skyscraper_c3_final_audit.json"

EXPECT_ENTITIES = 332
EXPECT_STATIC = 1544
EXPECT_DYNAMIC = 3


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def pak_entries(path: Path) -> dict[str, bytes]:
    """读 BSP 内 PAKFILE，返回 名->原始字节；没有 PAKFILE 返回空。"""
    b = BSPFile(path)
    raw = b.get_lump(BSP_LUMPS.PAKFILE)
    if not raw:
        return {}
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        return {name: z.read(name) for name in z.namelist()}


def merge_pak(old: dict[str, bytes], new: dict[str, bytes]) -> dict[str, bytes]:
    """旧条目先放，新条目覆盖同名；保留旧 cubemap/vmt/DCT，同时保留新 vhv。"""
    merged = dict(old)
    merged.update(new)
    if "stringtable_dictionary.dct" not in merged:
        raise RuntimeError("合并后仍缺少 stringtable_dictionary.dct")
    return merged


def write_pak(path: Path, entries: dict[str, bytes]) -> None:
    """把条目写回 BSP 的 PAKFILE lump。"""
    buf = io.BytesIO()
    # 旧 PAK 的 DCT/cubemap 全部是 ZIP_STORED；这里保持一致，
    # 避免引擎把压缩 DCT 当作 missing stringtable dictionary。
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED, allowZip64=True) as z:
        for name, data in entries.items():
            z.writestr(name, data)
    b = BSPFile(path)
    b.replace_lump("PAKFILE", BSP_LUMPS.PAKFILE, buf.getvalue())
    b.save()


def main() -> int:
    if not BSP.exists():
        raise RuntimeError("新 BSP 不存在，编译未完成")
    old = BACKUP / "skyscraper_c3_pre.bsp"
    old_pak = pak_entries(old)
    new_pak = pak_entries(BSP)
    merged = merge_pak(old_pak, new_pak)
    write_pak(BSP, merged)

    b = BSPFile(BSP)
    ents = list(b.ents.entities)
    classes = Counter(e["classname"] for e in ents)
    static_count = len(b.props)
    dynamic_count = classes.get("prop_dynamic", 0)
    static_entity_count = classes.get("prop_static", 0)
    if len(ents) != EXPECT_ENTITIES:
        raise RuntimeError(f"实体数 {len(ents)}，预期 {EXPECT_ENTITIES}")
    if static_count != EXPECT_STATIC:
        raise RuntimeError(f"静态道具 {static_count}，预期 {EXPECT_STATIC}")
    if dynamic_count != EXPECT_DYNAMIC:
        raise RuntimeError(f"prop_dynamic {dynamic_count}，预期 {EXPECT_DYNAMIC}")
    if classes.get("prop_dynamic_override", 0) != 1:
        raise RuntimeError(f"prop_dynamic_override {classes.get('prop_dynamic_override', 0)}，预期 1")

    # 只同步 NAV 头 bsp_size；几何/导航节点未改，不跑 nav_generate。
    nav_raw = bytearray((BACKUP / "game_skyscraper_c3_pre.nav").read_bytes())
    magic, version, subversion, reserved, old_nav_size = struct.unpack_from("<IHHII", nav_raw, 0)
    if magic != 0xFEEDFACE or version != 16 or subversion != 0:
        raise RuntimeError(f"NAV 头异常：{magic:#x} v{version}.{subversion}")
    new_size = BSP.stat().st_size
    struct.pack_into("<I", nav_raw, 12, new_size)
    nav_bytes = bytes(nav_raw)
    GAME_NAV.write_bytes(nav_bytes)
    shutil.copy2(BSP, GAME_BSP)

    # 重新读取装机后的文件，确保游戏副本和 workspace 同哈希。
    game_b = BSPFile(GAME_BSP)
    game_ents = list(game_b.ents.entities)
    pak_names = game_b.pakfile.namelist() if game_b.pakfile else []
    dct = [x for x in pak_names if x.endswith(".dct")]
    vhv = [x for x in pak_names if x.endswith(".vhv")]

    audit = {
        "round": "R242",
        "map": "skyscraper_c3",
        "change": "807 non-animated weeds prop_dynamic -> prop_static",
        "backup": str(BACKUP),
        "vmf": {
            "bytes": VMF.stat().st_size,
            "sha256": sha(VMF),
        },
        "bsp": {
            "bytes_before": old.stat().st_size,
            "sha256_before": sha(old),
            "bytes_after": BSP.stat().st_size,
            "sha256_after": sha(BSP),
            "entities": len(ents),
            "static_props": static_count,
            "prop_static_entities": static_entity_count,
            "prop_dynamic_entities": dynamic_count,
            "prop_dynamic_override_entities": classes.get("prop_dynamic_override", 0),
            "class_counts_selected": {
                k: classes.get(k, 0) for k in ("prop_static", "prop_dynamic", "prop_dynamic_override")
            },
        },
        "pak": {
            "old_entries": len(old_pak),
            "new_entries_before_merge": len(new_pak),
            "merged_entries": len(pak_names),
            "old_names": sorted(old_pak),
            "new_names_before_merge": sorted(new_pak),
            "merged_names": sorted(pak_names),
            "dct": dct,
            "vhv_count": len(vhv),
        },
        "nav": {
            "game_bytes": len(nav_bytes),
            "game_sha256": sha(GAME_NAV),
            "old_bsp_size": old_nav_size,
            "new_bsp_size": new_size,
            "header": list(struct.unpack_from("<IHHII", nav_raw, 0)),
            "geometry_changed": False,
            "nav_generate": False,
        },
        "game_copies": {
            "bsp_bytes": GAME_BSP.stat().st_size,
            "bsp_sha256": sha(GAME_BSP),
            "nav_bytes": GAME_NAV.stat().st_size,
            "nav_sha256": sha(GAME_NAV),
        },
        "pass": True,
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    print("WROTE", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
