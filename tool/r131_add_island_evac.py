# -*- coding: utf-8 -*-
"""R131：island_c1 出生甲板放一组撤离遗留物（木托盘+救生圈）。

island_c1 的 PAKFILE 不在文件末尾，PAK 后还有 lump；插入 ENT 后需要把
所有 offset >= 旧 PAK offset 的 lump 统一后移，不能只改 ENT/PAK。
"""
import json
import shutil
import struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP = ROOT / "maps" / "campaign" / "island_c1.bsp"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\island_c1.bsp")
REPORT = ROOT / "reports" / "r131_island_c1_evac_audit.json"
LH, ENT, PAK = 12, 0, 40

# floor_at(2700,-339)=732.0，托盘 hull min_z=-6.18 -> origin 738.18；托顶 743.82；
# 救生圈 min_z=-1.75 -> 745.57。行李箱模型 41 单位过高且不支持 modelscale，弃用。
PROPS = [
    {
        "name": "r131_evac_pallet",
        "classname": "prop_physics",
        "model": "models/props_junk/wood_pallet001a.mdl",
        "origin": (2700.0, -339.0, 738.18),
        "angles": (0.0, 0.0, 0.0),
        "note": "撤离遗留木托盘，正前方空地",
    },
    {
        "name": "r131_evac_ring",
        "classname": "prop_dynamic",
        "model": "models/props_urban/life_ring001.mdl",
        "origin": (2696.0, -345.0, 745.57),
        "angles": (0.0, 0.0, 0.0),
        "note": "托盘中央偏左救生圈，平放",
    },
]


def fmt(v):
    """浮点写成 BSP 可读的两位小数。"""
    return f"{v:.2f}" if isinstance(v, float) else str(v)


def entity_block(p):
    """生成纯 BSP 实体块，不带 VMF entity 关键字。"""
    lines = [
        "{",
        f'"classname" "{p["classname"]}"',
        f'"targetname" "{p["name"]}"',
        f'"model" "{p["model"]}"',
        f'"origin" "{fmt(p["origin"][0])} {fmt(p["origin"][1])} {fmt(p["origin"][2])}"',
        f'"angles" "{fmt(p["angles"][0])} {fmt(p["angles"][1])} {fmt(p["angles"][2])}"',
        '"solid" "6"',
        '"spawnflags" "0"',
        '"rendermode" "0"',
    ]
    if "modelscale" in p:
        lines.append(f'"modelscale" "{p["modelscale"]}"')
    lines.append("}")
    return "\n".join(lines)


def main():
    raw = BSP.read_bytes()
    assert len(raw) == 11_191_048, len(raw)
    h = [struct.unpack_from("<iiii", raw, LH + i * 16) for i in range(64)]
    ent_off, ent_len = h[ENT][0], h[ENT][1]
    pak_off, pak_len = h[PAK][0], h[PAK][1]
    assert ent_off == 1036 and ent_len == 273_045, (ent_off, ent_len)
    assert pak_off == 6_568_708 and pak_len == 1_578_466, (pak_off, pak_len)

    old = raw[ent_off:ent_off + ent_len]
    new = old.rstrip(b"\x00 \t\r\n") + b"\n" + "\n".join(entity_block(p) for p in PROPS).encode("utf-8") + b"\n"
    if len(new) % 4:
        new += b"\n" * (4 - len(new) % 4)

    out = raw[:pak_off] + new + raw[pak_off:]
    header = bytearray(raw[:LH + 64 * 16])
    for i, (off, length, ver, four) in enumerate(h):
        if i == ENT:
            off, length = pak_off, len(new)
        elif off >= pak_off and length:
            off += len(new)
        struct.pack_into("<iiii", header, LH + i * 16, off, length, ver, four)
    final = bytes(header) + out[LH + 64 * 16:]

    tmp = BSP.with_suffix(".bsp.r131tmp")
    tmp.write_bytes(final)
    assert tmp.stat().st_size == len(raw) + len(new), tmp.stat().st_size
    shutil.move(str(tmp), str(BSP))
    shutil.copyfile(BSP, GAME)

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
        "status": "candidate",
    }
    REPORT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: audit[k] for k in ("before_size", "after_size", "new_entity_offset", "new_entity_length", "new_pak_offset", "pak_length")}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
