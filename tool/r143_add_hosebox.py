# -*- coding: utf-8 -*-
"""R143：在 maze_c2 出生室北墙右侧加一个旧消防水带箱。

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
BSP = ROOT / "maps" / "maze_c2.bsp"
VMF = ROOT / "maps" / "maze_c2.vmf"
GAME_BSP = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\maze_c2.bsp")
OUT = ROOT / "reports" / "r143_maze_c2_hosebox_inject.json"
LH, ENT, PAK = 12, 0, 40
EXPECTED_SHA = "DD7B9B4236EA8A6F59E7DFFC9DE92628FF3C9D5063E4A517EEE28C88EF8D533C"

PROP = {
    "name": "r143_maze_c2_hosebox",
    "classname": "prop_dynamic_override",
    "model": "models/props_equipment/firehosebox01.mdl",
    "origin": (2004.00, -6.10, 100.00),
    "angles": (0.0, 270.0, 0.0),
    "note": "出生室北墙右侧、门洞旁；牌背贴 y=0 墙面，正面朝出生点；红箱+玻璃水带",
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
    return "\r\n".join(["entity", "{", '"id" "990003"'] + lines[1:-1] + ["}", ""])


def main() -> None:
    """注入消防水带箱并记录布局。"""
    raw = BSP.read_bytes()
    if sha(raw) != EXPECTED_SHA:
        raise SystemExit(f"源 BSP 哈希不符: {sha(raw)}")
    h = [struct.unpack_from("<iiii", raw, LH + i * 16) for i in range(64)]
    ent_off, ent_len = h[ENT][0], h[ENT][1]
    pak_off, pak_len = h[PAK][0], h[PAK][1]
    if (ent_off, ent_len, pak_off, pak_len) != (1177124, 101721, 12572792, 1579037):
        raise SystemExit(f"BSP 布局不符: ent={h[ENT]} pak={h[PAK]}")
    old_ent = raw[ent_off:ent_off + ent_len]
    if b"r143_maze_c2_hosebox" in old_ent:
        raise SystemExit("消防水带箱已存在")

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

    tmp = BSP.with_suffix(".bsp.r143tmp")
    tmp.write_bytes(final)
    if tmp.stat().st_size != len(raw) + len(new_ent):
        raise SystemExit("BSP 体积异常")
    shutil.move(str(tmp), str(BSP))
    shutil.copyfile(BSP, GAME_BSP)

    vmf = VMF.read_bytes()
    if b"r143_maze_c2_hosebox" not in vmf:
        if not vmf.endswith(b"\n"):
            vmf += b"\r\n"
        vmf += vmf_block().encode("utf-8")
        VMF.write_bytes(vmf)

    audit = {
        "round": "R143",
        "map": "maze_c2",
        "change": "spawn room north wall fire hose cabinet",
        "canonicalization": {
            "note": "项目根 BSP 原为 16,853,460 B / A5AF9C... 的旧版；先替换为游戏实际 14,151,832 B / DD7B9B... 版本",
            "before_bytes": 16853460,
            "before_sha256": "A5AF9CFA12CE91575FBA98F19E6CC271CBFEEAAEE7B8EF426519ABDCADA883FD",
            "canonical_bytes": 14151832,
            "canonical_sha256": EXPECTED_SHA,
        },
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
        "vmf_has_entity": b"r143_maze_c2_hosebox" in VMF.read_bytes(),
        "status": "injected_pending_repack",
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
