# -*- coding: utf-8 -*-
"""R133：在 island_c3 出生点前方沙滩加一条搁浅的小艇。"""
import json
import shutil
import struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP = ROOT / "maps" / "campaign" / "island_c3.bsp"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\island_c3.bsp")
REPORT = ROOT / "reports" / "r133_island_c3_boat_audit.json"
LH, ENT, PAK = 12, 0, 40

# floor_at(-2300,-1850)=628.2；boat001 hull min_z=-39.1 -> origin 667.3。
PROPS = [
    {
        "name": "r133_beached_skiff",
        "classname": "prop_dynamic",
        "model": "models/props_urban/boat001.mdl",
        "origin": (-2300.0, -1850.0, 667.3),
        "angles": (0.0, 75.0, 0.0),
        "note": "搁浅在湿沙上的小艇，纯视觉、无碰撞",
    },
]


def entity_block(p):
    """生成纯 BSP 实体块，不带 VMF entity 关键字。"""
    lines = ["{", f'"classname" "{p["classname"]}"', f'"targetname" "{p["name"]}"',
             f'"model" "{p["model"]}"',
             f'"origin" "{p["origin"][0]:.2f} {p["origin"][1]:.2f} {p["origin"][2]:.2f}"',
             f'"angles" "{p["angles"][0]:.2f} {p["angles"][1]:.2f} {p["angles"][2]:.2f}"',
             '"solid" "0"', '"spawnflags" "0"', '"rendermode" "0"', '"modelscale" "1.0"', "}"]
    return "\n".join(lines)


def main():
    """把船实体插入 ENT，并整体后移 PAK 之后的 lump。"""
    raw = BSP.read_bytes()
    assert len(raw) == 20_977_188, len(raw)
    h = [struct.unpack_from("<iiii", raw, LH + i * 16) for i in range(64)]
    ent_off, ent_len = h[ENT][0], h[ENT][1]
    pak_off, pak_len = h[PAK][0], h[PAK][1]
    assert ent_off == 1036 and ent_len == 128_308, (ent_off, ent_len)
    assert pak_off == 10_508_908 and pak_len == 1_580_447, (pak_off, pak_len)

    old = raw[ent_off:ent_off + ent_len]
    if b"r133_beached_skiff" in old:
        raise SystemExit("船实体已存在")
    blocks = "\n".join(entity_block(p) for p in PROPS).encode("utf-8")
    new = old.rstrip(b"\x00 \t\r\n") + b"\n" + blocks + b"\n"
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

    tmp = BSP.with_suffix(".bsp.r133tmp")
    tmp.write_bytes(final)
    assert tmp.stat().st_size == len(raw) + len(new), tmp.stat().st_size
    shutil.move(str(tmp), str(BSP))
    shutil.copyfile(BSP, GAME)

    audit = {
        "round": "R133",
        "map": "island_c3",
        "change": "beached skiff on wet sand",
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
