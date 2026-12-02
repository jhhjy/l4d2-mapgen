# -*- coding: utf-8 -*-
"""R142：把 EXIT 牌移到出生室可见横墙，修正遮挡。

原位置 (1805,160,200) 在 y=24 横墙之后，出生点不可见；
新位置 (1848,22.8,150) 在横墙南面、面向玩家，仍在同一面墙。
"""
from __future__ import annotations

import hashlib
import json
import shutil
import struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP = ROOT / "maps" / "maze_alone.bsp"
VMF = ROOT / "maps" / "maze_alone.vmf"
GAME_BSP = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\maze_alone.bsp")
OUT = ROOT / "reports" / "r142_maze_alone_sign_reposition.json"
LH, ENT, PAK = 12, 0, 40
EXPECTED_SHA = "696AE52FEB783C05D306DF9A67A07D4BA52388B4298088B1E0ED7509BCB48A83"

PROP = {
    "name": "r142_maze_exit_sign",
    "classname": "prop_dynamic",
    "model": "models/props_doors/emergency_exit_sign.mdl",
    "origin": (1848.00, 22.80, 150.00),
    "angles": (0.0, 270.0, 0.0),
    "note": "出生室北侧横墙南面，面朝南，正对出生点",
}


def sha(data: bytes) -> str:
    """字节 SHA256。"""
    return hashlib.sha256(data).hexdigest().upper()


def entity_block() -> str:
    """BSP 纯实体块，保留官方动态牌常用字段。"""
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
        '"disableshadows" "1"',
        '"glowstate" "0"',
        '"glowrange" "128"',
        '"glowcolor" "255 255 255"',
        '"fademindist" "-1"',
        '"fademaxdist" "0"',
        "}",
    ]) + "\n"


def vmf_block() -> str:
    """VMF 实体块。"""
    lines = entity_block().strip().splitlines()
    return "\r\n".join(["entity", '{', '"id" "990002"'] + lines[1:-1] + ["}", ""])


def replace_entity(text: str, new: str) -> str:
    """替换 targetname 对应的实体块。"""
    idx = text.find('"targetname" "r142_maze_exit_sign"')
    if idx < 0:
        raise ValueError("未找到 r142 实体")
    start = text.rfind("{", 0, idx)
    end = text.find("}", idx)
    if start < 0 or end < 0:
        raise ValueError("实体块边界缺失")
    return text[:start] + new.strip() + text[end + 1:]


def main() -> None:
    """改位置/朝向并维护 BSP 头部偏移。"""
    raw = BSP.read_bytes()
    if sha(raw) != EXPECTED_SHA:
        raise SystemExit(f"源 BSP 哈希不符: {sha(raw)}")
    h = [struct.unpack_from("<iiii", raw, LH + i * 16) for i in range(64)]
    ent_off, ent_len = h[ENT][0], h[ENT][1]
    pak_off, pak_len = h[PAK][0], h[PAK][1]
    old_ent = raw[ent_off:ent_off + ent_len].decode("utf-8")
    new_ent = replace_entity(old_ent, entity_block()).encode("utf-8")
    if len(new_ent) % 4:
        new_ent += b"\n" * (4 - len(new_ent) % 4)
    delta = len(new_ent) - ent_len
    final = bytearray(raw[:ent_off]) + bytearray(new_ent) + raw[ent_off + ent_len:pak_off] + raw[pak_off:]
    header = bytearray(final[:LH + 64 * 16])
    for i, (off, length, ver, four) in enumerate(h):
        if i == ENT:
            off, length = ent_off, len(new_ent)
        elif off >= pak_off and length:
            off += delta
        struct.pack_into("<iiii", header, LH + i * 16, off, length, ver, four)
    final[:LH + 64 * 16] = header

    tmp = BSP.with_suffix(".bsp.r142tmp")
    tmp.write_bytes(bytes(final))
    if tmp.stat().st_size != len(raw) + delta:
        raise SystemExit("BSP 体积异常")
    shutil.move(str(tmp), str(BSP))
    shutil.copyfile(BSP, GAME_BSP)

    vmf = VMF.read_text(encoding="utf-8")
    vmf_new = replace_entity(vmf, vmf_block())
    VMF.write_text(vmf_new, encoding="utf-8", newline="")

    audit = {
        "round": "R142",
        "map": "maze_alone",
        "change": "move EXIT sign from occluded corridor wall to spawn-room cross wall",
        "prop": PROP,
        "before": {"ent_length": ent_len, "pak_offset": pak_off, "bsp_bytes": len(raw), "sha256": sha(raw)},
        "after": {"ent_length": len(new_ent), "pak_offset": pak_off + delta, "bsp_bytes": BSP.stat().st_size, "sha256": sha(BSP.read_bytes()), "delta": delta},
        "vmf_has_entity": "r142_maze_exit_sign" in VMF.read_text(encoding="utf-8"),
        "status": "repositioned_pending_repack",
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
