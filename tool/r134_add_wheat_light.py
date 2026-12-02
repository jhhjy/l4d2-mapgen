# -*- coding: utf-8 -*-
"""R134：wheat_c1 出生土屋加暖色顶灯（灯具模型 + light_dynamic）。"""
import json
import shutil
import struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP = ROOT / "maps" / "campaign" / "wheat_c1.bsp"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\wheat_c1.bsp")
REPORT = ROOT / "reports" / "r134_wheat_c1_light_audit.json"
LH, ENT, PAK = 12, 0, 40

# 房间 x -7346.5..-6946.5，y -7261.9..-6861.9，地面 539，天花 707。
# 灯具 bbox z -12.7..0，原点贴 707；动态灯在灯具下 17 单位。
PROPS = [
    {
        "classname": "prop_dynamic",
        "targetname": "r134_spawn_ceiling_lamp",
        "model": "models/props_urban/ceiling_light001.mdl",
        "origin": (-7146.49, -7061.85, 707.0),
        "angles": (0.0, 0.0, 0.0),
    },
    {
        "classname": "light_dynamic",
        "targetname": "r134_spawn_warm_light",
        "origin": (-7146.49, -7061.85, 690.0),
        "_light": "255 205 150 255",
        "brightness": "3",
        "distance": "430",
        "lightworld": "1",
        "style": "0",
    },
]


def entity_block(p):
    """生成纯 BSP 实体块。"""
    lines = ["{", f'"classname" "{p["classname"]}"', f'"targetname" "{p["targetname"]}"']
    if "model" in p:
        lines.append(f'"model" "{p["model"]}"')
        lines.append(f'"angles" "{p["angles"][0]:.2f} {p["angles"][1]:.2f} {p["angles"][2]:.2f}"')
        lines.append('"solid" "0"')
        lines.append('"spawnflags" "0"')
        lines.append('"rendermode" "0"')
        lines.append('"modelscale" "1.0"')
    lines.extend([
        f'"origin" "{p["origin"][0]:.2f} {p["origin"][1]:.2f} {p["origin"][2]:.2f}"',
    ])
    if p["classname"] == "light_dynamic":
        lines.extend([
            f'"_light" "{p["_light"]}"',
            f'"brightness" "{p["brightness"]}"',
            f'"distance" "{p["distance"]}"',
            f'"lightworld" "{p["lightworld"]}"',
            f'"style" "{p["style"]}"',
        ])
    lines.append("}")
    return "\n".join(lines)


def main():
    """插入灯具和动态灯实体，后移 PAK 后所有有数据的 lump。"""
    raw = BSP.read_bytes()
    assert len(raw) == 15_016_700, len(raw)
    h = [struct.unpack_from("<iiii", raw, LH + i * 16) for i in range(64)]
    ent_off, ent_len = h[ENT][0], h[ENT][1]
    pak_off, pak_len = h[PAK][0], h[PAK][1]
    assert ent_off == 1036 and ent_len == 233_360, (ent_off, ent_len)
    assert pak_off == 7_816_400 and pak_len == 1_578_530, (pak_off, pak_len)

    old = raw[ent_off:ent_off + ent_len]
    if b"r134_spawn_ceiling_lamp" in old:
        raise SystemExit("灯具实体已存在")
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

    tmp = BSP.with_suffix(".bsp.r134tmp")
    tmp.write_bytes(final)
    assert tmp.stat().st_size == len(raw) + len(new), tmp.stat().st_size
    shutil.move(str(tmp), str(BSP))
    shutil.copyfile(BSP, GAME)

    audit = {
        "round": "R134",
        "map": "wheat_c1",
        "change": "warm ceiling work light in spawn room",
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
