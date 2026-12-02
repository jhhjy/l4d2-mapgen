# -*- coding: utf-8 -*-
"""R148：在 maze_c3 长走廊右侧补一盏黄色便携施工泛光灯。

只改 ENTITIES：新实体放在旧 PAK 前，PAK 后移；其余 63 个 lump 载荷不变。
同步追加 VMF 实体，便于以后从 VMF 重编译。
"""
from __future__ import annotations

import hashlib
import json
import shutil
import struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP = ROOT / "maps" / "maze_c3.bsp"
VMF = ROOT / "maps" / "maze_c3.vmf"
GAME_BSP = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\maze_c3.bsp")
OUT = ROOT / "reports" / "r148_maze_c3_floodlight_inject.json"
LH, ENT, PAK = 12, 0, 40
EXPECTED_SHA = "6EF07E40D2B02C0A7796439F8ED97B295B9B8DE220B0FAF0CA5A3080E67EC59D"
EXPECTED_ENT = (12994291, 75828)
EXPECTED_PAK = (13070119, 1578755)

PROP = {
    "name": "r148_maze_c3_floodlight",
    "classname": "prop_dynamic_override",
    "model": "models/props_equipment/light_floodlight.mdl",
    # 右墙内表面 x≈2036；模型 x 范围 -19.22..24.46，origin 2008 时不会插墙
    "origin": (1985.00, 100.00, 34.90),
    # 灯头朝西（-X）照向走廊，不照墙
    "angles": (0.0, 180.0, 0.0),
    "note": "长走廊右侧、R146 警示桶后方；黄色便携施工泛光灯，灯头朝走廊，x=1985 从右墙前侧退出避免被墙挡住",
}


def sha(data) -> str:
    """字节或路径的 SHA256，统一大写。"""
    if isinstance(data, (str, Path)):
        data = Path(data).read_bytes()
    return hashlib.sha256(data).hexdigest().upper()


def block() -> str:
    """BSP 纯实体块。"""
    return "\n".join([
        "{",
        f'"classname" "{PROP["classname"]}"',
        f'"targetname" "{PROP["name"]}"',
        f'"model" "{PROP["model"]}"',
        f'"origin" "{PROP["origin"][0]:.2f} {PROP["origin"][1]:.2f} {PROP["origin"][2]:.2f}"',
        f'"angles" "{PROP["angles"][0]:.1f} {PROP["angles"][1]:.1f} {PROP["angles"][2]:.1f}"',
        '"solid" "6"',
        '"spawnflags" "0"',
        '"rendermode" "0"',
        '"rendercolor" "255 255 255"',
        '"renderamt" "255"',
        '"skin" "1"',
        '"modelscale" "1.0"',
        '"disableshadows" "0"',
        '"fademindist" "-1"',
        '"fademaxdist" "0"',
        "}",
    ]) + "\n"


def vmf_block() -> str:
    """VMF 可重编译实体块。"""
    lines = block().strip().splitlines()
    return "\r\n".join(["entity", "{", '"id" "990005"'] + lines[1:-1] + ["}", ""])


def main() -> None:
    """注入泛光灯并记录布局。"""
    raw = BSP.read_bytes()
    if sha(raw) != EXPECTED_SHA:
        raise SystemExit(f"源 BSP 哈希不符: {sha(raw)}")
    h = [struct.unpack_from("<iiii", raw, LH + i * 16) for i in range(64)]
    ent_off, ent_len = h[ENT][0], h[ENT][1]
    pak_off, pak_len = h[PAK][0], h[PAK][1]
    if (ent_off, ent_len) != EXPECTED_ENT or (pak_off, pak_len) != EXPECTED_PAK:
        raise SystemExit(f"BSP 布局不符: ent={h[ENT]} pak={h[PAK]}")
    old_ent = raw[ent_off:ent_off + ent_len]
    if b"r148_maze_c3_floodlight" in old_ent:
        raise SystemExit("泛光灯实体已存在")

    new_ent = old_ent.rstrip(b"\x00 \t\r\n") + b"\n" + block().encode("utf-8")
    if len(new_ent) % 4:
        new_ent += b"\n" * (4 - len(new_ent) % 4)

    body = raw[:pak_off] + new_ent + raw[pak_off:]
    header = bytearray(raw[:LH + 64 * 16])
    for i, (off, length, ver, four) in enumerate(h):
        if i == ENT:
            off, length = pak_off, len(new_ent)
        elif off >= pak_off and length:
            off += len(new_ent)
        struct.pack_into("<iiii", header, LH + i * 16, off, length, ver, four)
    final = bytes(header) + body[LH + 64 * 16:]

    tmp = BSP.with_suffix(".bsp.r148tmp")
    tmp.write_bytes(final)
    if tmp.stat().st_size != len(raw) + len(new_ent):
        raise SystemExit("BSP 体积异常")
    shutil.move(str(tmp), str(BSP))
    shutil.copyfile(BSP, GAME_BSP)

    vmf = VMF.read_bytes()
    if b"r148_maze_c3_floodlight" not in vmf:
        if not vmf.endswith(b"\n"):
            vmf += b"\r\n"
        vmf += vmf_block().encode("utf-8")
        VMF.write_bytes(vmf)

    audit = {
        "round": "R148",
        "map": "maze_c3",
        "change": "long corridor right side yellow portable work floodlight",
        "prop": PROP,
        "before": {
            "bsp_bytes": len(raw),
            "bsp_sha256": EXPECTED_SHA,
            "ent": [ent_off, ent_len],
            "pak": [pak_off, pak_len],
        },
        "after": {
            "bsp_bytes": BSP.stat().st_size,
            "bsp_sha256": sha(BSP),
            "vmf_bytes": VMF.stat().st_size,
            "ent": [pak_off, len(new_ent)],
            "pak": [pak_off + len(new_ent), pak_len],
            "appended_entity_bytes": len(new_ent),
            "file_delta_bytes": BSP.stat().st_size - len(raw),
        },
        "expected": {
            "ent_count_delta": 1,
            "static_prop_delta": 0,
            "lump_payload_changes": ["ENTITIES"],
        },
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
