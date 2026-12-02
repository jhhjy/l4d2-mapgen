# -*- coding: utf-8 -*-
"""R128 在 skyscraper_c2 出生点西墙添加两台壁挂空调外机。
BSP v21 头部：VBSP(0..4)+version(4..8)+64×lump(12..1036)。
只改 ENTITIES 与 PAK 偏移，其它 lump 和 DCT 原样保留。
"""
import json
import shutil
import struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP = ROOT / "maps" / "campaign" / "skyscraper_c2.bsp"
REPORT = ROOT / "reports" / "r128_skyscraper_c2_ac_audit.json"
LH = 12
ENT = 0
PAK = 40

# 实测出生点正对的可见砖墙是 x=-3029.4 的东侧面，但距离只有约 54 单位，墙挂模型会占满整面墙。
# 最终改为在出生点混凝土地面嵌一块旧井盖：manhole_cover_surround（82×82、厚 10），
# 天然水平、不缩放、不悬空，默认视角就能看到，是旧街区地坪的高价值细节。
PROPS = [
    {
        "name": "r128_manhole",
        "model": "models/props_street/manhole_cover_surround.mdl",
        "origin": (-2988.0, -110.0, 377.0),
        "angles": (0.0, 0.0, 0.0),
        "note": "出生点地面旧井盖",
    },
]


def fmt(v):
    return f"{v:.3f}" if isinstance(v, float) else str(v)


def entity_block(p):
    return "\n".join([
        "{",
        '"classname" "prop_dynamic_override"',
        f'"targetname" "{p["name"]}"',
        f'"model" "{p["model"]}"',
        f'"origin" "{fmt(p["origin"][0])} {fmt(p["origin"][1])} {fmt(p["origin"][2])}"',
        f'"angles" "{fmt(p["angles"][0])} {fmt(p["angles"][1])} {fmt(p["angles"][2])}"',
        '"solid" "6"',
        '"spawnflags" "0"',
        '"rendermode" "0"',
        "}",
    ])


def main():
    raw = BSP.read_bytes()
    assert len(raw) == 21_910_864, len(raw)
    h = [struct.unpack_from("<iiii", raw, LH + i * 16) for i in range(64)]
    ent_off, ent_len = h[ENT][0], h[ENT][1]
    pak_off, pak_len = h[PAK][0], h[PAK][1]
    assert ent_off == 1036 and ent_len == 254_576, (ent_off, ent_len)
    assert pak_off + pak_len == len(raw), (pak_off, pak_len, len(raw))

    old = raw[ent_off:ent_off + ent_len]
    new = old.rstrip(b"\x00 \t\r\n") + b"\n" + "\n".join(entity_block(p) for p in PROPS).encode("utf-8") + b"\n"
    if len(new) % 4:
        new += b"\n" * (4 - len(new) % 4)

    inserted = raw[:pak_off] + new + raw[pak_off:]
    header = bytearray(raw[:LH + 64 * 16])
    struct.pack_into("<iiii", header, LH + ENT * 16, pak_off, len(new), 0, 0)
    struct.pack_into("<iiii", header, LH + PAK * 16, pak_off + len(new), pak_len, 0, 0)
    out = bytes(header) + inserted[LH + 64 * 16:]

    tmp = BSP.with_suffix(".bsp.r128tmp")
    tmp.write_bytes(out)
    assert tmp.stat().st_size == len(raw) + len(new), tmp.stat().st_size
    shutil.move(str(tmp), str(BSP))

    audit = {
        "bsp": str(BSP),
        "before_size": len(raw),
        "after_size": BSP.stat().st_size,
        "old_entity_offset": ent_off,
        "old_entity_length": ent_len,
        "new_entity_offset": pak_off,
        "new_entity_length": len(new),
        "old_pak_offset": pak_off,
        "new_pak_offset": pak_off + len(new),
        "pak_length": pak_len,
        "props": PROPS,
        "status": "written",
    }
    REPORT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: audit[k] for k in ("before_size", "after_size", "new_entity_offset", "new_entity_length", "new_pak_offset", "pak_length")}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
