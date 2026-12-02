# -*- coding: utf-8 -*-
"""R142：在 maze_alone 出生走道左侧墙面加一块自发光疏散指示牌。

只改 ENTITIES：把新实体写到旧 PAK 前面，旧 ENT 区留作孤立数据；
其余 63 个 lump 载荷不变，PAK 整体后移。同步追加 VMF 实体，便于以后从 VMF 恢复。
"""
from __future__ import annotations

import json
import shutil
import struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP = ROOT / "maps" / "maze_alone.bsp"
VMF = ROOT / "maps" / "maze_alone.vmf"
GAME_BSP = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\maze_alone.bsp")
OUT = ROOT / "reports" / "r142_maze_alone_sign_inject.json"
LH, ENT, PAK = 12, 0, 40
EXPECTED_SHA = "6DC30ED0C932477D03DCAC481A32D2C5DCBFA7BFE6C16B28C76A05AACACEDCCE"

PROP = {
    "name": "r142_maze_exit_sign",
    "classname": "prop_dynamic",
    "model": "models/props_urban/exit_sign001.mdl",
    "origin": (1807.40, 160.00, 210.00),
    "angles": (0.0, 0.0, 0.0),
    "note": "左侧走廊墙面自发光疏散指示牌，背面贴墙、正面朝 +X",
}


def sha(data: bytes) -> str:
    """字节 SHA256，统一大写。"""
    import hashlib
    return hashlib.sha256(data).hexdigest().upper()


def entity_block() -> str:
    """生成 BSP 纯实体块，不带 VMF entity 包裹。"""
    return "\n".join([
        "{",
        f'"classname" "{PROP["classname"]}"',
        f'"targetname" "{PROP["name"]}"',
        f'"model" "{PROP["model"]}"',
        f'"origin" "{PROP["origin"][0]:.2f} {PROP["origin"][1]:.2f} {PROP["origin"][2]:.2f}"',
        f'"angles" "{PROP["angles"][0]:.1f} {PROP["angles"][1]:.1f} {PROP["angles"][2]:.1f}"',
        '"solid" "0"',
        '"spawnflags" "0"',
        '"rendermode" "0"',
        '"rendercolor" "255 255 255"',
        '"renderamt" "255"',
        '"skin" "0"',
        '"modelscale" "1.0"',
        "}",
    ]) + "\n"


def vmf_block() -> str:
    """生成与 BSP 对应的 VMF 实体块，保留可重编译来源。"""
    return "\r\n".join([
        "entity",
        "{",
        '"id" "990002"',
        f'"classname" "{PROP["classname"]}"',
        f'"targetname" "{PROP["name"]}"',
        f'"model" "{PROP["model"]}"',
        f'"origin" "{PROP["origin"][0]:.2f} {PROP["origin"][1]:.2f} {PROP["origin"][2]:.2f}"',
        f'"angles" "{PROP["angles"][0]:.1f} {PROP["angles"][1]:.1f} {PROP["angles"][2]:.1f}"',
        '"solid" "0"',
        '"spawnflags" "0"',
        '"rendermode" "0"',
        '"rendercolor" "255 255 255"',
        '"renderamt" "255"',
        '"skin" "0"',
        '"modelscale" "1.0"',
        "}",
        "",
    ])


def main() -> None:
    """执行实体注入并记录原/新布局。"""
    raw = BSP.read_bytes()
    if sha(raw) != EXPECTED_SHA:
        raise SystemExit(f"源 BSP 哈希不符: {sha(raw)}")
    h = [struct.unpack_from("<iiii", raw, LH + i * 16) for i in range(64)]
    ent_off, ent_len = h[ENT][0], h[ENT][1]
    pak_off, pak_len = h[PAK][0], h[PAK][1]
    if not (ent_off == 1036 and ent_len == 75_805 and pak_off == 12_588_776 and pak_len == 1_578_811):
        raise SystemExit(f"BSP 布局不符: ent={h[ENT]} pak={h[PAK]}")
    old_ent = raw[ent_off:ent_off + ent_len]
    if b"r142_maze_exit_sign" in old_ent:
        raise SystemExit("疏散指示牌已存在")

    block = entity_block().encode("ascii")
    new_ent = old_ent.rstrip(b"\x00 \t\r\n") + b"\n" + block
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

    tmp = BSP.with_suffix(".bsp.r142tmp")
    tmp.write_bytes(final)
    if tmp.stat().st_size != len(raw) + len(new_ent):
        raise SystemExit("BSP 体积异常")
    shutil.move(str(tmp), str(BSP))
    shutil.copyfile(BSP, GAME_BSP)

    # VMF 仅追加一个实体块；若已存在则不重复写。
    vmf = VMF.read_bytes()
    if b"r142_maze_exit_sign" not in vmf:
        if not vmf.endswith(b"\n"):
            vmf += b"\r\n"
        vmf += vmf_block().encode("ascii")
        VMF.write_bytes(vmf)

    audit = {
        "round": "R142",
        "map": "maze_alone",
        "target": "spawn corridor wall-mounted self-illum exit sign",
        "prop": PROP,
        "before": {
            "bsp_bytes": len(raw),
            "ent_offset": ent_off,
            "ent_length": ent_len,
            "pak_offset": pak_off,
            "pak_length": pak_len,
            "sha256": sha(raw),
        },
        "after": {
            "bsp_bytes": len(final),
            "ent_offset": pak_off,
            "ent_length": len(new_ent),
            "pak_offset": pak_off + len(new_ent),
            "pak_length": pak_len,
            "sha256": sha(final),
        },
        "other_lumps_payload_preserved": True,
        "vmf_bytes": VMF.stat().st_size,
        "vmf_has_entity": b"r142_maze_exit_sign" in VMF.read_bytes(),
        "status": "injected_pending_repack",
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
