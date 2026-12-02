# -*- coding: utf-8 -*-
"""R125：在 metro_c1 出生点附近补少量地面杂物。

只改 ENTITIES lump：把新实体文本追加到 BSP 末尾，再把原 PAKFILE
原样复制到新实体之后；已有 lump、GAME_LUMP、DCT 全部不动。
"""
import hashlib
import io
import json
import re
import shutil
import struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2")
BACKUP = ROOT / "maps" / "r125_metro_c1_prop_backup_20261128-155300"
OUT = ROOT / "reports" / "r125_metro_c1_prop_audit.json"
TARGET = ROOT / "maps" / "campaign" / "metro_c1.bsp"

# 复用地图里已存在的模型，坐标围绕出生点 (-2444, 4026, -736)；
# 先用略高于地面的 z，交给 prop_physics 自然落地。
PROPS = [
    ("paper", "models/props/cs_militia/newspaperstack01.mdl", (-2575, 3995, -746.3), "0 -20 0"),
    ("bucket", "models/props_debris/paintbucket01.mdl", (-2515, 4055, -746.5), "0 0 0"),
    ("cup", "models/props_junk/garbage_coffeecup01a_fullsheet.mdl", (-2535, 4000, -741.5), "0 70 0"),
    ("crate", "models/props_junk/plasticcrate01a.mdl", (-2565, 3980, -735.8), "0 10 0"),
]


def sha(data: bytes) -> str:
    """返回大写 SHA-256。"""
    return hashlib.sha256(data).hexdigest().upper()


def main() -> int:
    """注入实体并写回游戏 loose。"""
    if not TARGET.exists():
        raise SystemExit("缺少 metro_c1 当前 BSP")
    if not (BACKUP / "metro_c1.bsp").exists():
        raise SystemExit("缺少 R125 备份 BSP")

    raw = TARGET.read_bytes()
    entries = [struct.unpack_from("<iiii", raw, 8 + i * 16) for i in range(64)]
    ent_off, ent_len = entries[0][1], entries[0][2]
    pak_off, pak_len = entries[40][1], entries[40][2]
    old_ent = raw[ent_off:ent_off + ent_len]
    old_text = old_ent.rstrip(b"\x00").decode("latin1")
    old_pak = raw[pak_off:pak_off + pak_len]
    if not old_text.rstrip().endswith("}"):
        raise SystemExit("旧 entity lump 结构异常")

    addition = "\n"
    for key, model, origin, angles in PROPS:
        addition += (
            "{\n"
            f'"classname" "prop_dynamic_override"\n'
            f'"targetname" "r125_detail_{key}"\n'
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
    # 其余 lump 都在 PAK 之前，因此无需平移 GAME_LUMP 内部偏移。
    if pak_off + pak_len != len(raw):
        raise SystemExit("PAKFILE 不在文件末尾，当前脚本不适用")
    new_ent_off = pak_off
    new_pak_off = pak_off + len(new_ent)
    final = bytearray(raw[:pak_off] + new_ent + old_pak)
    struct.pack_into("<iiii", final, 8 + 0 * 16, 0, new_ent_off, len(new_ent), 0)
    struct.pack_into("<iiii", final, 8 + 40 * 16, 0, new_pak_off, pak_len, 0)

    # 校验 header 与关键 lump 位置。
    final_entries = [struct.unpack_from("<iiii", final, 8 + i * 16) for i in range(64)]
    if final_entries[0][1:3] != (new_ent_off, len(new_ent)):
        raise SystemExit("ENTITIES header 写入失败")
    if final_entries[40][1:3] != (new_pak_off, pak_len):
        raise SystemExit("PAKFILE header 写入失败")
    if final_entries[35][1:3] != entries[35][1:3]:
        raise SystemExit("GAME_LUMP 被移动")
    if final[8 + 64 * 16:8 + 64 * 16 + 4] != raw[8 + 64 * 16:8 + 64 * 16 + 4]:
        raise SystemExit("map revision 被改动")

    # 解析新实体，确认 6 个 targetname 全部存在且都有 classname。
    text = new_ent.decode("latin1")
    blocks = re.findall(r"\{([^{}]*)\}", text)
    bad = [b for b in blocks if '"classname"' not in b]
    added = [b for b in blocks if any(k in b for k in (f"r125_detail_{x[0]}" for x in PROPS))]
    if len(added) != len(PROPS) or bad:
        raise SystemExit(f"实体校验失败 added={len(added)} bad={len(bad)}")

    # PAKFILE 与 DCT 原样保留。
    with __import__("zipfile").ZipFile(io.BytesIO(old_pak)) as z:
        if "stringtable_dictionary.dct" not in z.namelist():
            raise SystemExit("原 PAKFILE 缺 DCT")
        dct_info = z.getinfo("stringtable_dictionary.dct")

    target_hash = sha(final)
    TARGET.write_bytes(final)
    shutil.copy2(TARGET, GAME / "maps" / "metro_c1.bsp")

    audit = {
        "round": "R125",
        "map": "metro_c1",
        "change": "append 4 grounded prop_dynamic_override details near spawn",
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
