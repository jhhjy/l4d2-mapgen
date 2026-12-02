# -*- coding: utf-8 -*-
"""R132：island_c2 出生安全屋门内侧补撤离遗留燃料/工具（两个小体量道具）。

island_c2 的 PAKFILE 不在文件末尾：PAK 6,697,736 + 1,578,423 = 8,276,159，
文件总长 11,737,136；插入 ENT 后所有 offset >= 旧 PAK 且有数据的 lump 都要后移。
"""
import json
import shutil
import struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP = ROOT / "maps" / "campaign" / "island_c2.bsp"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\island_c2.bsp")
REPORT = ROOT / "reports" / "r132_island_c2_supplies_audit.json"
LH, ENT, PAK = 12, 0, 40

# 房间地面顶面 1208.0（VMF brush 9944 z 1160..1208）；东门洞 y -2431..-2319。
# gascan hull min_z=-10.719 -> 1218.72；metal bucket min_z=-9.030 -> 1217.03。
PROPS = [
    {
        "name": "r132_gascan_right",
        "classname": "prop_physics",
        "model": "models/props_junk/gascan001a.mdl",
        "origin": (-2478.0, -2288.0, 1218.72),
        "angles": (0.0, 18.0, 0.0),
        "note": "西墙根应急汽油桶",
    },
    {
        "name": "r132_bait_bucket",
        "classname": "prop_physics",
        "model": "models/props_junk/metalbucket01a.mdl",
        "origin": (-2478.0, -2462.0, 1217.03),
        "angles": (0.0, 0.0, 0.0),
        "note": "西墙根铁皮桶",
    },
]


def fmt(v):
    """两位小数，BSP 可读。"""
    return f"{v:.2f}"


def entity_block(p):
    """生成纯 BSP 实体块。"""
    return "\n".join([
        "{",
        f'"classname" "{p["classname"]}"',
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
    assert len(raw) == 11_737_136, len(raw)
    h = [struct.unpack_from("<iiii", raw, LH + i * 16) for i in range(64)]
    ent_off, ent_len = h[ENT][0], h[ENT][1]
    pak_off, pak_len = h[PAK][0], h[PAK][1]
    assert ent_off == 1036 and ent_len == 131_692, (ent_off, ent_len)
    assert pak_off == 6_697_736 and pak_len == 1_578_423, (pak_off, pak_len)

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

    tmp = BSP.with_suffix(".bsp.r132tmp")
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

