# -*- coding: utf-8 -*-
"""R137：island_c1 撤离货盘补一盏油灯与暖光。

只注入 3 个 BSP 实体：prop_dynamic 油灯、env_sprite 灯芯光晕、light_dynamic 暖光。
island_c1 的 PAKFILE 不在文件尾；插入 ENT 后所有 offset >= 旧 PAK 的 lump 统一后移。
"""
from __future__ import annotations

import hashlib
import json
import shutil
import struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP = ROOT / "maps" / "campaign" / "island_c1.bsp"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\island_c1.bsp")
OUT = ROOT / "reports" / "r137_island_c1_lantern_audit.json"
LH, ENT, PAK = 12, 0, 40

# R131 货盘顶面 743.82；油灯 hull min_z=-0.97，因此原点 744.79。
PROPS = [
    {
        "name": "r137_evac_lantern",
        "classname": "prop_dynamic",
        "model": "models/props_unique/spawn_apartment/lantern.mdl",
        "origin": (2728.0, -382.0, 744.79),
        "angles": (0.0, 0.0, 0.0),
        "note": "放在撤离货盘右后角的旧油灯",
    },
    {
        "name": "r137_lantern_glow",
        "classname": "env_sprite",
        "model": "sprites/glow01.vmt",
        "origin": (2728.0, -382.0, 760.0),
        "angles": (0.0, 0.0, 0.0),
        "rendercolor": "255 168 80",
        "renderamt": "160",
        "rendermode": "9",
        "scale": "0.30",
        "note": "油灯灯芯的暖色光晕",
    },
    {
        "name": "r137_lantern_light",
        "classname": "light_dynamic",
        "origin": (2728.0, -382.0, 758.0),
        "angles": (0.0, 0.0, 0.0),
        "_light": "255 176 92 255",
        "brightness": "2",
        "distance": "280",
        "lightworld": "1",
        "style": "0",
        "note": "只照亮撤离货盘与附近湿甲板",
    },
]


def sha(data: bytes) -> str:
    """SHA256 大写。"""
    return hashlib.sha256(data).hexdigest().upper()


def fmt(v: float) -> str:
    """浮点写成两位小数，避免 BSP 实体解析差异。"""
    return f"{v:.2f}"


def block(p: dict) -> str:
    """生成纯 BSP 实体块，不带 VMF 外层 entity 关键字。"""
    lines = [
        "{",
        f'"classname" "{p["classname"]}"',
        f'"targetname" "{p["name"]}"',
    ]
    if "model" in p:
        lines.append(f'"model" "{p["model"]}"')
    lines.append(f'"origin" "{fmt(p["origin"][0])} {fmt(p["origin"][1])} {fmt(p["origin"][2])}"')
    if "angles" in p:
        lines.append(f'"angles" "{fmt(p["angles"][0])} {fmt(p["angles"][1])} {fmt(p["angles"][2])}"')
    for key in ("rendercolor", "renderamt", "rendermode", "scale", "_light", "brightness", "distance", "lightworld", "style"):
        if key in p:
            lines.append(f'"{key}" "{p[key]}"')
    if p["classname"] == "prop_dynamic":
        lines.append('"solid" "0"')
        lines.append('"spawnflags" "0"')
    lines.append("}")
    return "\n".join(lines)


def main() -> None:
    """替换 ENTITIES，保留旧实体区并只后移 PAK 及之后的 lump。"""
    raw = BSP.read_bytes()
    assert len(raw) == 11_464_524, len(raw)
    h = [struct.unpack_from("<iiii", raw, LH + i * 16) for i in range(64)]
    ent_off, ent_len = h[ENT][0], h[ENT][1]
    pak_off, pak_len = h[PAK][0], h[PAK][1]
    assert ent_off == 6_568_708 and ent_len == 273_476, (ent_off, ent_len)
    assert pak_off == 6_842_184 and pak_len == 1_578_466, (pak_off, pak_len)

    old = raw[ent_off:ent_off + ent_len]
    new = old.rstrip(b"\x00 \t\r\n") + b"\n" + "\n".join(block(p) for p in PROPS).encode("utf-8") + b"\n"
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
    assert len(final) == len(raw) + len(new)

    tmp = BSP.with_suffix(".bsp.r137tmp")
    tmp.write_bytes(final)
    shutil.move(str(tmp), str(BSP))
    shutil.copyfile(BSP, GAME)

    audit = {
        "round": "R137",
        "map": "island_c1",
        "change": "evac pallet oil lantern + warm glow + dynamic light",
        "before_size": len(raw),
        "after_size": BSP.stat().st_size,
        "before_sha256": sha(raw),
        "after_sha256": sha(BSP.read_bytes()),
        "old_entity_offset": ent_off,
        "old_entity_length": ent_len,
        "new_entity_offset": pak_off,
        "new_entity_length": len(new),
        "old_pak_offset": pak_off,
        "new_pak_offset": pak_off + len(new),
        "pak_length": pak_len,
        "entities": PROPS,
        "status": "candidate",
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: audit[k] for k in ("before_size", "after_size", "new_entity_offset", "new_entity_length", "new_pak_offset", "pak_length")}, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
