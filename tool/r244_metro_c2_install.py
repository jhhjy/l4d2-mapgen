# -*- coding: utf-8 -*-
"""R244： metro_c2 合并旧 PAK/DCT、同步 NAV 头并安装。

只换材质，不改几何；沿用改前 NAV，仅同步 bsp_size，不跑 nav_generate。
R242 教训：PAK 一律 ZIP_STORED，避免 DCT 被压缩后引擎丢字典。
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
BACKUP = Path(r"D:\L4D2_Work\r244_metro_c2_tactile_20261201-075521")
VMF = ROOT / "maps" / "campaign" / "metro_c2.vmf"
BSP = ROOT / "maps" / "campaign" / "metro_c2.bsp"
GAME_BSP = GAME / "maps" / "metro_c2.bsp"
GAME_NAV = GAME / "maps" / "metro_c2.nav"
OUT = ROOT / "reports" / "r244_metro_c2_final_audit.json"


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
    """按 ZIP_STORED 写回 PAK；DCT 不允许 DEFLATE。"""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_STORED, allowZip64=True) as z:
        for name, data in entries.items():
            z.writestr(name, data)
    b = BSPFile(path)
    b.replace_lump("PAKFILE", BSP_LUMPS.PAKFILE, buf.getvalue())
    b.save()


def ent_ids(path: Path) -> list[str]:
    b = BSPFile(path)
    return [
        "|".join([e["classname"], e.get("targetname", ""), e.get("model", "")])
        for e in b.ents.entities
    ]


def main() -> int:
    if not BSP.exists():
        raise RuntimeError("新 BSP 不存在")
    old_bsp = BACKUP / "metro_c2_pre.bsp"
    new_unmerged = BACKUP / "metro_c2_new_unmerged.bsp"
    if not new_unmerged.exists():
        shutil.copy2(BSP, new_unmerged)

    old_pak = pak_entries(old_bsp)
    new_pak = pak_entries(BSP)
    if "stringtable_dictionary.dct" not in old_pak:
        raise RuntimeError("改前 BSP 也没有 DCT，不能补")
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

    # 只做材质替换，不跑 nav_generate；沿用改前游戏 NAV，改 bsp_size。
    nav_raw = bytearray((BACKUP / "game_metro_c2_pre.nav").read_bytes())
    magic, version, subversion, reserved, old_nav_size = struct.unpack_from("<IHHII", nav_raw, 0)
    if magic != 0xFEEDFACE or version != 16 or subversion != 0:
        raise RuntimeError(f"NAV 头异常：{magic:#x} v{version}.{subversion}")
    new_size = BSP.stat().st_size
    struct.pack_into("<I", nav_raw, 12, new_size)
    GAME_NAV.write_bytes(bytes(nav_raw))
    shutil.copy2(BSP, GAME_BSP)

    old_ents = ent_ids(old_bsp)
    new_ents = [e for e in ent_ids(BSP)]
    old_set = Counter(old_ents)
    new_set = Counter(new_ents)
    old_only = sorted((old_set - new_set).elements())
    new_only = sorted((new_set - old_set).elements())

    game_b = BSPFile(GAME_BSP)
    game_pak = game_b.pakfile.namelist() if game_b.pakfile else []
    audit = {
        "round": "R244",
        "map": "metro_c2",
        "change": "8 lower platform edge strips -> coord2map/metro_tactile_yellow",
        "backup": str(BACKUP),
        "vmf": {"bytes": VMF.stat().st_size, "sha256": sha(VMF)},
        "bsp": {
            "bytes_before": old_bsp.stat().st_size,
            "sha256_before": sha(old_bsp),
            "bytes_after": BSP.stat().st_size,
            "sha256_after": sha(BSP),
            "unmerged_bytes": new_unmerged.stat().st_size,
            "unmerged_sha256": sha(new_unmerged),
            "entities": len(ents),
            "static_props": static_count,
            "class_counts": {
                k: classes.get(k, 0) for k in
                ("func_brush", "func_detail", "prop_static", "prop_dynamic", "prop_dynamic_override")
            },
        },
        "entity_delta_explained": {
            "old_entities": len(old_ents),
            "new_entities": len(new_ents),
            "old_only": old_only,
            "new_only": new_only,
            "note": "4 个 r126_detail_* 是旧 BSP 残留、当前 VMF 已不存在的细节道具；重编译按当前 VMF 移除，不是本轮删除。",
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

    # 通过条件：实体只少 4 个旧 r126 细节；无新增点实体；静态不变；DCT/PAK 完整。
    if len(ents) != 708 or static_count != 217:
        audit["pass"] = False
        audit["fail_reason"] = f"entities={len(ents)} static={static_count}"
    if new_only:
        audit["pass"] = False
        audit["fail_reason"] = "出现意外新增实体：" + str(new_only)
    if len(old_only) != 4 or any("r126_detail_" not in x for x in old_only):
        audit["pass"] = False
        audit["fail_reason"] = "实体损失不等于 4 个 r126 旧道具：" + str(old_only)
    if not audit["pak"]["dct"] or not audit["game_copies"]["dct"]:
        audit["pass"] = False
        audit["fail_reason"] = "DCT 缺失"
    if len(pak_names) != 38:
        audit["pass"] = False
        audit["fail_reason"] = f"PAK 条目 {len(pak_names)} != 38"
    if audit["game_copies"]["bsp_sha256"] != audit["bsp"]["sha256_after"]:
        audit["pass"] = False
        audit["fail_reason"] = "游戏 BSP 与源 BSP 哈希不一致"
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    print("WROTE", OUT)
    return 0 if audit["pass"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
