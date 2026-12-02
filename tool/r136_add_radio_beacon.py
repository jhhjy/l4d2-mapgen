# -*- coding: utf-8 -*-
"""R136：在 wheat_c3 军用卡车西侧补一台无线电发电机与红色信标。"""
import json
import shutil
import struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP = ROOT / "maps" / "campaign" / "wheat_c3.bsp"
GAME_BSP = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\wheat_c3.bsp")
REPORT = ROOT / "reports" / "r136_wheat_c3_radio_audit.json"
LH, ENT, PAK = 12, 0, 40

# 地面 z=519，模型最低 z=-0.6，原点放 520 贴地；模型高 324。
# 卡车包围盒约 x 3018..3320，y 1295..1654；发电机放在卡车西侧，避免穿插。
PROPS = [
    {
        "classname": "prop_dynamic",
        "targetname": "r136_signal_generator",
        "model": "models/props_vehicles/radio_generator.mdl",
        "origin": (2900.0, 1400.0, 520.0),
        "angles": (0.0, 0.0, 0.0),
    },
    {
        "classname": "env_sprite",
        "targetname": "r136_signal_beacon",
        "model": "sprites/glow01.vmt",
        "origin": (2900.0, 1400.0, 846.0),
        "rendercolor": "255 48 28",
        "renderamt": "200",
        "rendermode": "9",
        "scale": "0.7",
    },
    {
        "classname": "light_dynamic",
        "targetname": "r136_signal_light",
        "origin": (2900.0, 1400.0, 840.0),
        "_light": "255 52 32 255",
        "brightness": "2",
        "distance": "230",
        "lightworld": "1",
        "style": "0",
    },
]


def entity_block(p):
    """生成纯 BSP 实体块，不依赖 VMF 编辑器字段。"""
    lines = ["{", f'"classname" "{p["classname"]}"', f'"targetname" "{p["targetname"]}"']
    if "model" in p:
        lines.append(f'"model" "{p["model"]}"')
    if "angles" in p:
        lines.append(f'"angles" "{p["angles"][0]:.2f} {p["angles"][1]:.2f} {p["angles"][2]:.2f}"')
        lines.extend([
            '"solid" "0"',
            '"spawnflags" "0"',
            '"rendermode" "0"',
            '"modelscale" "1.0"',
        ])
    lines.append(f'"origin" "{p["origin"][0]:.2f} {p["origin"][1]:.2f} {p["origin"][2]:.2f}"')
    if p["classname"] == "env_sprite":
        lines.extend([
            f'"rendercolor" "{p["rendercolor"]}"',
            f'"renderamt" "{p["renderamt"]}"',
            f'"rendermode" "{p["rendermode"]}"',
            f'"scale" "{p["scale"]}"',
            '"framerate" "0"',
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
    """插入实体块；ENT 插在旧 PAK 前，PAK 及其后所有有数据的 lump 后移。"""
    raw = BSP.read_bytes()
    assert len(raw) == 15_014_648, len(raw)
    h = [struct.unpack_from("<iiii", raw, LH + i * 16) for i in range(64)]
    ent_off, ent_len = h[ENT][0], h[ENT][1]
    pak_off, pak_len = h[PAK][0], h[PAK][1]
    assert ent_off == 1036 and ent_len == 230_978, (ent_off, ent_len)
    assert pak_off == 7_814_348 and pak_len == 1_578_530, (pak_off, pak_len)

    old = raw[ent_off:ent_off + ent_len]
    if b"r136_signal_generator" in old:
        raise SystemExit("R136 实体已存在")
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

    tmp = BSP.with_suffix(".bsp.r136tmp")
    tmp.write_bytes(final)
    assert tmp.stat().st_size == len(raw) + len(new), tmp.stat().st_size
    shutil.move(str(tmp), str(BSP))
    shutil.copyfile(BSP, GAME_BSP)

    audit = {
        "round": "R136",
        "map": "wheat_c3",
        "change": "radio generator and red signal beacon beside army truck",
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
