# -*- coding: utf-8 -*-
"""R130 测试：在 metro_c3 出生房间西墙根摆一排车站员工储物柜。

只改 ENTITIES 与 PAK 偏移；其它 62 个 lump 与 DCT 原样保留。
先做 3 个柜子的测试版，确认朝向和尺度后再决定是否加第二组细节。
"""
import json
import shutil
import struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP = ROOT / "maps" / "campaign" / "metro_c3.bsp"
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\metro_c3.bsp")
REPORT = ROOT / "reports" / "r130_metro_c3_locker_audit.json"
LH, ENT, PAK = 12, 0, 40

# 出生点实测 pos(-794.39,-2019.36,-685.97)、ang(49.19,-179.62)，正对西墙内侧面 x=-978.4。
# 房间 384×384，地板 -768；lockers001a hull_min_z=-37.75，故 origin_z=-730.25 时脚底约 -768。
# 每个柜宽约 53（沿 Y），3 个间隔 7，排在西墙 x=-968，正面朝东（若模型朝向相反再转 180）。
PROPS = [
    {
        "name": "r130_locker_1",
        "model": "models/props/de_train/lockers001a.mdl",
        "origin": (-968.0, -2079.0, -730.25),
        "angles": (0.0, 0.0, 0.0),
        "note": "西墙储物柜第一组，靠南",
    },
    {
        "name": "r130_locker_2",
        "model": "models/props/de_train/lockers001a.mdl",
        "origin": (-968.0, -2019.0, -730.25),
        "angles": (0.0, 0.0, 0.0),
        "note": "西墙储物柜第二组，正对出生点",
    },
    {
        "name": "r130_locker_3",
        "model": "models/props/de_train/lockers001a.mdl",
        "origin": (-968.0, -1959.0, -730.25),
        "angles": (0.0, 0.0, 0.0),
        "note": "西墙储物柜第三组，靠北",
    },
]


def fmt(v):
    """把浮点写成 BSP 实体可读的两位小数。"""
    return f"{v:.2f}" if isinstance(v, float) else str(v)


def entity_block(p):
    """生成纯 BSP 实体块，不带 VMF 的 entity 关键字。"""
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
