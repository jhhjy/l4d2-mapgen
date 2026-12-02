# -*- coding: utf-8 -*-
"""R130：在 metro_c3 出生维护间西墙根摆一组车站员工储物柜与长椅。

只改 ENTITIES 与 PAK 偏移；其它 62 个 lump 与 DCT 原样保留。
前一版按 VMF 外层墙 x=-978 放在 x=-968，全部嵌进实际可见墙内；
实测 x=-858 才能让三种模型同时出现在默认画面里。
"""
import json
import shutil
import struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP = ROOT / "maps" / "campaign" / "metro_c3.bsp"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\metro_c3.bsp")
REPORT = ROOT / "reports" / "r130_metro_c3_staff_audit.json"
LH, ENT, PAK = 12, 0, 40

# 出生点实测 pos(-794.39,-2019.36,-685.97)、ang(49.19,-179.62)，正对西侧。
# 房间地板 -768；bench001 hull_min_z=-1.00，故 origin_z=-767；lockers001a hull_min_z=-37.75，故 -730.25。
# 储物柜 bank 深 21、宽 53；长椅长 78、深 34；都放在 x=-858，避开实际墙面。
PROPS = [
    {
        "name": "r130_staff_locker",
        "classname": "prop_dynamic",
        "model": "models/props/de_train/lockers001a.mdl",
        "origin": (-858.0, -1990.0, -730.25),
        "angles": (0.0, 0.0, 0.0),
        "note": "三开门员工储物柜，靠西墙右半侧",
    },
    {
        "name": "r130_staff_bench",
        "classname": "prop_dynamic",
        "model": "models/props_urban/bench001.mdl",
        "origin": (-858.0, -2060.0, -767.0),
        "angles": (0.0, 90.0, 0.0),
        "note": "候班长椅，靠西墙左半侧，与储物柜间隔约 31",
    },
]


def fmt(v):
    """把浮点数写成 BSP 实体可读的两位小数。"""
    return f"{v:.2f}" if isinstance(v, float) else str(v)


def entity_block(p):
    """生成纯 BSP 实体块，不带 VMF 的 entity 关键字。"""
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
    assert len(raw) == 36_074_922, len(raw)
    h = [struct.unpack_from("<iiii", raw, LH + i * 16) for i in range(64)]
    ent_off, ent_len = h[ENT][0], h[ENT][1]
    pak_off, pak_len = h[PAK][0], h[PAK][1]
    assert ent_off == 1036 and ent_len == 102_246, (ent_off, ent_len)
    assert pak_off == 33_973_199 and pak_off + pak_len == len(raw), (pak_off, pak_len)

    old = raw[ent_off:ent_off + ent_len]
    new = old.rstrip(b"\x00 \t\r\n") + b"\n" + "\n".join(entity_block(p) for p in PROPS).encode("utf-8") + b"\n"
    if len(new) % 4:
        new += b"\n" * (4 - len(new) % 4)

    inserted = raw[:pak_off] + new + raw[pak_off:]
    header = bytearray(raw[:LH + 64 * 16])
    struct.pack_into("<iiii", header, LH + ENT * 16, pak_off, len(new), 0, 0)
    struct.pack_into("<iiii", header, LH + PAK * 16, pak_off + len(new), pak_len, 0, 0)
    out = bytes(header) + inserted[LH + 64 * 16:]

    tmp = BSP.with_suffix(".bsp.r130tmp")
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
