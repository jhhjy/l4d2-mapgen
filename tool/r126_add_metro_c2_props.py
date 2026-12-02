# -*- coding: utf-8 -*-
"""R126：在 metro_c2 出生站台补一组候车座椅与杂物。

只改 ENTITIES lump：把包含旧实体的新实体文本插入旧 PAKFILE 之前，
再原样复制旧 PAKFILE；GAME_LUMP、DCT、几何和地图 revision 全部不动。
"""
import hashlib
import io
import json
import re
import shutil
import struct
import zipfile
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
BACKUP = ROOT / "maps" / "r126_metro_c2_prop_backup_20261128-164100"
TARGET = ROOT / "maps" / "campaign" / "metro_c2.bsp"
OUT = ROOT / "reports" / "r126_metro_c2_prop_audit.json"

# 坐标基于出生平台顶面 -748：
# 长椅模型 hull_min_z=-1.0，所以 origin=-747.0；
# 椅面顶=-699.57，报纸 hull_min_z=-1.203，纸杯 hull_min_z=-6.043。
PROPS = [
    ("bench", "models/props_urban/bench001.mdl", (-3895, 2690, -747.0), "0 90 0"),
    ("can", "models/props_interiors/trashcan01.mdl", (-3895, 2860, -746.38), "0 0 0"),
    ("paper", "models/props/cs_militia/newspaperstack01.mdl", (-3825, 2845, -746.8), "0 20 0"),
    ("cup", "models/props_junk/garbage_coffeecup01a_fullsheet.mdl", (-3895, 2702, -719.8), "0 -30 0"),
]


def sha(data: bytes) -> str:
    """返回大写 SHA-256。"""
    return hashlib.sha256(data).hexdigest().upper()


def main() -> int:
    """注入实体并写回游戏 loose。"""
    if not TARGET.exists():
        raise SystemExit("缺少 metro_c2 当前 BSP")
    if not (BACKUP / "metro_c2.bsp").exists():
        raise SystemExit("缺少 R126 备份 BSP")

    raw = TARGET.read_bytes()
    entries = [struct.unpack_from("<iiii", raw, 8 + i * 16) for i in range(64)]
    ent_off, ent_len = entries[0][1], entries[0][2]
    pak_off, pak_len = entries[40][1], entries[40][2]
    old_ent = raw[ent_off:ent_off + ent_len]
    old_text = old_ent.rstrip(b"\x00").decode("latin1")
    old_pak = raw[pak_off:pak_off + pak_len]
    if not old_text.rstrip().endswith("}"):
        raise SystemExit("旧 entity lump 结构异常")
    if pak_off + pak_len != len(raw):
        raise SystemExit("PAKFILE 不在文件末尾，当前脚本不适用")

    addition = "\n"
    for key, model, origin, angles in PROPS:
        addition += (
            "{\n"
            '"classname" "prop_dynamic_override"\n'
            f'"targetname" "r126_detail_{key}"\n'
            f'"model" "{model}"\n'
            f'"origin" "{origin[0]} {origin[1]} {origin[2]}"\n'
            f'"angles" "{angles}"\n'
            '"solid" "6"\n'
            '"spawnflags" "0"\n'
            "}\n"
        )
    new_text = (old_text.rstrip() + addition + "\x00").encode("latin1")
    new_ent = new_text

    # 标准布局：新 ENTITIES 插在旧 PAKFILE 之前，PAK 整体后移。
    new_ent_off = pak_off
    new_pak_off = pak_off + len(new_ent)
    final = bytearray(raw[:pak_off] + new_ent + old_pak)
    struct.pack_into("<iiii", final, 8 + 0 * 16, 0, new_ent_off, len(new_ent), 0)
    struct.pack_into("<iiii", final, 8 + 40 * 16, 0, new_pak_off, pak_len, 0)

    # 结构校验：只允许 ENTITIES 和 PAKFILE 两个 header 变化。
    final_entries = [struct.unpack_from("<iiii", final, 8 + i * 16) for i in range(64)]
    if final_entries[0][1:3] != (new_ent_off, len(new_ent)):
        raise SystemExit("ENTITIES header 写入失败")
    if final_entries[40][1:3] != (new_pak_off, pak_len):
        raise SystemExit("PAKFILE header 写入失败")
    if final_entries[35][1:3] != entries[35][1:3]:
        raise SystemExit("GAME_LUMP 被移动")
    if final[8 + 64 * 16:8 + 64 * 16 + 4] != raw[8 + 64 * 16:8 + 64 * 16 + 4]:
        raise SystemExit("map revision 被改动")

    # 解析新实体，确认每块都有 classname，且 4 个 targetname 各出现一次。
    text = new_ent.decode("latin1")
    blocks = re.findall(r"\{([^{}]*)\}", text)
    bad = [b for b in blocks if '"classname"' not in b]
    added = [b for b in blocks if any(f'"targetname" "r126_detail_{x[0]}"' in b for x in PROPS)]
    if len(added) != len(PROPS) or bad:
        raise SystemExit(f"实体校验失败 added={len(added)} bad={len(bad)}")

    # PAKFILE 和 DCT 原样保留。
    with zipfile.ZipFile(io.BytesIO(old_pak)) as z:
        if "stringtable_dictionary.dct" not in z.namelist():
            raise SystemExit("原 PAKFILE 缺 DCT")
        dct_info = z.getinfo("stringtable_dictionary.dct")

    target_hash = sha(final)
    TARGET.write_bytes(final)
    shutil.copy2(TARGET, GAME / "maps" / "metro_c2.bsp")

    audit = {
        "round": "R126",
        "map": "metro_c2",
        "change": "append a grounded station bench group near spawn",
        "backup": str(BACKUP),
        "old_bytes": len(raw),
        "new_bytes": len(final),
        "delta_bytes": len(final) - len(raw),
        "old_entity_bytes": ent_len,
        "new_entity_bytes": len(new_ent),
        "old_entity_offset": ent_off,
        "new_entity_offset": new_ent_off,
        "new_pak_offset": new_pak_off,
        "pak_bytes": pak_len,
        "dct": {"bytes": dct_info.file_size, "compress_type": dct_info.compress_type},
        "props": [{"name": x[0], "model": x[1], "origin": x[2], "angles": x[3]} for x in PROPS],
        "entity_blocks": len(blocks),
        "added_blocks": len(added),
        "classname_missing": len(bad),
        "sha256": target_hash,
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
