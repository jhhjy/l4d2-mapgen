# -*- coding: utf-8 -*-
"""R127 在 skyscraper_c1 出生点侧墙边注入街面/巷口杂物。
BSP v20 头部布局：VBSP(0..4) + version(4..8) + 64×lump(12..1036)。
只改 ENTITIES lump，PAK lump 后移，其它 lump 与 DCT 原样保留。
"""
import json
import shutil
import struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP = ROOT / "maps" / "campaign" / "skyscraper_c1.bsp"
REPORT = ROOT / "reports" / "r127_skyscraper_c1_prop_audit.json"
LUMP_HEADER = 12
LUMP_ENTITIES = 0
LUMP_PAK = 40

# 已核验模型：pallet 脚底 -6.18，纸箱脚底 -14.07，报箱脚底 -1.82，雪糕筒脚底 -0.25。
# 地面顶面 z=595；pallet 顶面 606.82，纸箱放在 pallet 上时 origin=606.82+14.07。
PROPS = [
    {
        "name": "r127_crate",
        "model": "models/props_crates/static_crate_40.mdl",
        "origin": (-1485.0, -1335.0, 596.01),
        "angles": (0.0, 18.0, 0.0),
        "note": "西墙根的木箱",
    },
    {
        "name": "r127_trashcan",
        "model": "models/props_interiors/trashcan01.mdl",
        "origin": (-1490.0, -1265.0, 596.62),
        "angles": (0.0, 0.0, 0.0),
        "note": "西墙根的金属垃圾桶",
    },
    {
        "name": "r127_traffic_cone",
        "model": "models/props_fortifications/orange_cone001_reference.mdl",
        "origin": (-1450.0, -1305.0, 595.25),
        "angles": (0.0, 0.0, 0.0),
        "note": "墙根前的橙色雪糕筒",
    },
]


def fmt(v):
    return f"{v:.3f}" if isinstance(v, float) else str(v)


def entity_block(prop):
    lines = ["{"]
    lines.append('"classname" "prop_dynamic_override"')
    lines.append(f'"targetname" "{prop["name"]}"')
    lines.append(f'"model" "{prop["model"]}"')
    lines.append(f'"origin" "{fmt(prop["origin"][0])} {fmt(prop["origin"][1])} {fmt(prop["origin"][2])}"')
    lines.append(f'"angles" "{fmt(prop["angles"][0])} {fmt(prop["angles"][1])} {fmt(prop["angles"][2])}"')
    lines.append('"solid" "6"')
    lines.append('"spawnflags" "0"')
    lines.append('"rendermode" "0"')
    lines.append("}")
    return "\n".join(lines)


def main():
    raw = BSP.read_bytes()
    assert len(raw) == 20_195_577, f"unexpected BSP size {len(raw)}"
    header = [struct.unpack_from("<iiii", raw, LUMP_HEADER + i * 16) for i in range(64)]
    ent_off, ent_len = header[LUMP_ENTITIES][0], header[LUMP_ENTITIES][1]
    pak_off, pak_len = header[LUMP_PAK][0], header[LUMP_PAK][1]
    assert ent_off == 1036 and ent_len == 247654, (ent_off, ent_len)
    assert pak_off + pak_len == len(raw), (pak_off, pak_len, len(raw))

    old_entities = raw[ent_off:ent_off + ent_len]
    new_entities = old_entities.rstrip(b"\x00 \t\r\n")
    if not new_entities.endswith(b"}"):
        raise RuntimeError("old ENTITIES does not end with }")
    additions = "\n".join(entity_block(p) for p in PROPS) + "\n"
    new_entities = new_entities + b"\n" + additions.encode("utf-8")
    # 实体块必须 4 字节对齐，填充只用空白，不会影响实体解析。
    if len(new_entities) % 4:
        new_entities += b"\n" * (4 - len(new_entities) % 4)

    inserted = raw[:pak_off] + new_entities + raw[pak_off:]
    new_header = bytearray(raw[:LUMP_HEADER + 64 * 16])
    struct.pack_into("<iiii", new_header, LUMP_HEADER + LUMP_ENTITIES * 16,
                     pak_off, len(new_entities), 0, 0)
    struct.pack_into("<iiii", new_header, LUMP_HEADER + LUMP_PAK * 16,
                     pak_off + len(new_entities), pak_len, 0, 0)
    out = bytes(new_header) + inserted[LUMP_HEADER + 64 * 16:]

    tmp = BSP.with_suffix(".bsp.r127tmp")
    tmp.write_bytes(out)
    assert tmp.stat().st_size == len(raw) + len(new_entities), tmp.stat().st_size
    shutil.move(str(tmp), str(BSP))

    audit = {
        "bsp": str(BSP),
        "before_size": len(raw),
        "after_size": BSP.stat().st_size,
        "old_entity_offset": ent_off,
        "old_entity_length": ent_len,
        "new_entity_offset": pak_off,
        "new_entity_length": len(new_entities),
        "old_pak_offset": pak_off,
        "new_pak_offset": pak_off + len(new_entities),
        "pak_length": pak_len,
        "props": PROPS,
        "status": "written",
    }
    REPORT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: audit[k] for k in ("before_size", "after_size", "new_entity_offset", "new_entity_length", "new_pak_offset", "pak_length")}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

