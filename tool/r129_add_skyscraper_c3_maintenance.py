# -*- coding: utf-8 -*-
"""R129 在 skyscraper_c3 出生房间西墙根铺三段地面排水沟，并加油漆桶与工具桶。
只改 ENTITIES 与 PAK 偏移，其它 lump 和 DCT 原样保留。
"""
import json
import shutil
import struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP = ROOT / "maps" / "campaign" / "skyscraper_c3.bsp"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\skyscraper_c3.bsp")
REPORT = ROOT / "reports" / "r129_skyscraper_c3_drain_audit.json"
LH, ENT, PAK = 12, 0, 40

# 出生点实测 pos(-1455.39,2444.98,442.03)、ang(49.19,-179.63)，正对西墙内侧面 x=-1639.4。
# 玩家默认俯视地面，墙挂设备偏高，改为沿墙根铺一段 3 格排水沟，是封闭水泥房间的低位设施细节。
PROPS = [
    {
        "name": "r129_drain_1",
        "model": "models/props_urban/curb_drain001_32.mdl",
        "origin": (-1622.0, 2404.0, 376.0),
        "angles": (0.0, 90.0, 0.0),
        "solid": "6",
        "note": "西墙根排水沟第一段，下沉 4 单位让格栅贴近地面",
    },
    {
        "name": "r129_drain_2",
        "model": "models/props_urban/curb_drain001_32.mdl",
        "origin": (-1622.0, 2444.0, 376.0),
        "angles": (0.0, 90.0, 0.0),
        "solid": "6",
        "note": "西墙根排水沟第二段",
    },
    {
        "name": "r129_drain_3",
        "model": "models/props_urban/curb_drain001_32.mdl",
        "origin": (-1622.0, 2484.0, 376.0),
        "angles": (0.0, 90.0, 0.0),
        "solid": "6",
        "note": "西墙根排水沟第三段",
    },
    {
        "name": "r129_paintbucket",
        "model": "models/props_debris/paintbucket01.mdl",
        "origin": (-1604.0, 2426.0, 380.0),
        "angles": (0.0, 34.0, 0.0),
        "solid": "6",
        "note": "排水沟旁遗落的油漆桶，补维护间生活痕",
    },
    {
        "name": "r129_toolbucket",
        "model": "models/props_interiors/bucket_tools02.mdl",
        "origin": (-1604.0, 2486.0, 380.0),
        "angles": (0.0, -22.0, 0.0),
        "solid": "6",
        "note": "排水沟旁工具桶",
    },
]


def fmt(v):
    """把浮点数写成 BSP 实体可读的三位小数。"""
    return f"{v:.3f}" if isinstance(v, float) else str(v)


def entity_block(p):
    """生成纯 BSP 实体块，不能带 VMF 的 entity 关键字。"""
    return "\n".join([
        "{",
        '"classname" "prop_dynamic_override"',
        f'"targetname" "{p["name"]}"',
        f'"model" "{p["model"]}"',
        f'"origin" "{fmt(p["origin"][0])} {fmt(p["origin"][1])} {fmt(p["origin"][2])}"',
        f'"angles" "{fmt(p["angles"][0])} {fmt(p["angles"][1])} {fmt(p["angles"][2])}"',
        f'"solid" "{p.get("solid", "6")}"',
        '"spawnflags" "0"',
        '"rendermode" "0"',
        "}",
    ])


def main():
    raw = BSP.read_bytes()
    assert len(raw) == 22_927_408, len(raw)
    h = [struct.unpack_from("<iiii", raw, LH + i * 16) for i in range(64)]
    ent_off, ent_len = h[ENT][0], h[ENT][1]
    pak_off, pak_len = h[PAK][0], h[PAK][1]
    assert ent_off == 1036 and ent_len == 254_070, (ent_off, ent_len)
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

    tmp = BSP.with_suffix(".bsp.r129tmp")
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
    shutil.copyfile(BSP, GAME)
    print(json.dumps({k: audit[k] for k in ("before_size", "after_size", "new_entity_offset", "new_entity_length", "new_pak_offset", "pak_length")}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
