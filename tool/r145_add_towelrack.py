# -*- coding: utf-8 -*-
"""R145：在 island_c2 出生安全屋西墙挂一组白毛巾架。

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
BSP = ROOT / "maps" / "campaign" / "island_c2.bsp"
VMF = ROOT / "maps" / "campaign" / "island_c2.vmf"
GAME_BSP = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\island_c2.bsp")
OUT = ROOT / "reports" / "r145_island_c2_towelrack_inject.json"
LH, ENT, PAK = 12, 0, 40
EXPECTED_SHA = "A8B1E03672FD6A469A3E1DF32672EFA565462D4C7FDE1CD2E040F14C58FE0C14"
EXPECTED_ENT = (1036, 131692)
EXPECTED_PAK = (6697736, 1578423)

PROP = {
    "name": "r145_island_c2_towelrack",
    "classname": "prop_dynamic_override",
    "model": "models/props_interiors/towel_rack.mdl",
    "origin": (-2501.00, -2385.00, 1242.00),
    "angles": (0.0, 0.0, 0.0),
    "note": "出生安全屋西墙、准星左侧空白墙；白毛巾架挂在墙面上，位置避开武器与队友",
}


def sha(data: bytes) -> str:
    """字节 SHA256，统一大写。"""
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
        '"skin" "0"',
        '"modelscale" "1.0"',
        '"disableshadows" "0"',
        '"fademindist" "-1"',
        '"fademaxdist" "0"',
        "}",
    ]) + "\n"


def vmf_block() -> str:
    """VMF 可重编译实体块。"""
    lines = block().strip().splitlines()
    return "\r\n".join(["entity", "{", '"id" "990010"'] + lines[1:-1] + ["}", ""])


def main() -> None:
    """注入毛巾架并记录布局。"""
    raw = BSP.read_bytes()
    if sha(raw) != EXPECTED_SHA:
        raise SystemExit(f"源 BSP 哈希不符: {sha(raw)}")
    h = [struct.unpack_from("<iiii", raw, LH + i * 16) for i in range(64)]
    ent_off, ent_len = h[ENT][0], h[ENT][1]
    pak_off, pak_len = h[PAK][0], h[PAK][1]
    if (ent_off, ent_len) != EXPECTED_ENT or (pak_off, pak_len) != EXPECTED_PAK:
        raise SystemExit(f"BSP 布局不符: ent={h[ENT]} pak={h[PAK]}")
    old_ent = raw[ent_off:ent_off + ent_len]
    if b"r145_island_c2_towelrack" in old_ent:
        raise SystemExit("毛巾架实体已存在")

    new_ent = old_ent.rstrip(b"\x00 \t\r\n") + b"\n" + block().encode("utf-8")
    if len(new_ent) % 4:
        new_ent += b"\n" * (4 - len(new_ent) % 4)

    delta = len(new_ent) - ent_len
    body = raw[:pak_off] + new_ent + raw[pak_off:]
    header = bytearray(raw[:LH + 64 * 16])
    for i, (off, length, ver, four) in enumerate(h):
        if i == ENT:
            off, length = pak_off, len(new_ent)
        elif off >= pak_off and length:
            off += len(new_ent)
        struct.pack_into("<iiii", header, LH + i * 16, off, length, ver, four)
    final = bytes(header) + body[LH + 64 * 16:]

    tmp = BSP.with_suffix(".bsp.r145tmp")
    tmp.write_bytes(final)
    if tmp.stat().st_size != len(raw) + len(new_ent):
        raise SystemExit("BSP 体积异常")
    shutil.move(str(tmp), str(BSP))
    shutil.copyfile(BSP, GAME_BSP)

    vmf = VMF.read_bytes()
    if b"r145_island_c2_towelrack" not in vmf:
        if not vmf.endswith(b"\n"):
            vmf += b"\r\n"
        vmf += vmf_block().encode("utf-8")
        VMF.write_bytes(vmf)

    audit = {
        "round": "R145",
        "map": "island_c2",
        "change": "spawn safehouse west wall white towel rack",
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
            "delta": delta,
        },
        "vmf_bytes": VMF.stat().st_size,
        "vmf_has_entity": b"r145_island_c2_towelrack" in VMF.read_bytes(),
        "status": "injected_pending_repack",
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
