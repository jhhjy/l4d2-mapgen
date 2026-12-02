# -*- coding: utf-8 -*-
"""R169：island 章节启动异常后改用可正常加载的 wheat_c3，补一个农场信箱。

落点 2830,880,535.20 位于出生点 3000,1000 前方左侧田边，地面采样
coord2map/wheat_rut 顶面 521.2；mail_box001 模型 hull 底边 -14，
因此 origin z=535.2 时底边正好 521.2，不悬空。
实体为 prop_dynamic_override、solid 0，纯视觉，不参与碰撞。
"""
from __future__ import annotations

import hashlib
import json
import shutil
import struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP = ROOT / "maps" / "campaign" / "wheat_c3.bsp"
VMF = ROOT / "maps" / "campaign" / "wheat_c3.vmf"
GAME_BSP = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\wheat_c3.bsp")
OUT = ROOT / "reports" / "r169_wheat_c3_mailbox_inject.json"
LH, ENT, PAK = 12, 0, 40
EXPECTED_SHA = "0775EAA510FD3ED4F72A50C6E28084A41C61FD67768829DE6951739B83D3E6E7"
EXPECTED_ENT = (7814348, 232352)
EXPECTED_PAK = (8046700, 1578530)
EXPECTED_VMF_BYTES = 2653463

PROP = {
    "name": "r169_wheat_c3_mailbox",
    "classname": "prop_dynamic_override",
    "model": "models/props_urban/mail_box001.mdl",
    "origin": (2830.00, 880.00, 535.20),
    "angles": (0.0, 90.0, 0.0),
    "solid": 0,
    "skin": 0,
    "note": "出生点前方左侧田边农场信箱，底边贴 wheat_rut 地面 521.2，纯视觉",
}


def sha(data) -> str:
    """字节或路径的 SHA256，统一大写。"""
    if isinstance(data, (str, Path)):
        data = Path(data).read_bytes()
    return hashlib.sha256(data).hexdigest().upper()


def block() -> str:
    """BSP 纯实体块，字段与现有视觉实体保持一致。"""
    return "\n".join([
        "{",
        f'"classname" "{PROP["classname"]}"',
        f'"targetname" "{PROP["name"]}"',
        f'"model" "{PROP["model"]}"',
        f'"origin" "{PROP["origin"][0]:.2f} {PROP["origin"][1]:.2f} {PROP["origin"][2]:.2f}"',
        f'"angles" "{PROP["angles"][0]:.1f} {PROP["angles"][1]:.1f} {PROP["angles"][2]:.1f}"',
        f'"solid" "{PROP["solid"]}"',
        '"spawnflags" "0"',
        '"rendermode" "0"',
        '"rendercolor" "255 255 255"',
        '"renderamt" "255"',
        f'"skin" "{PROP["skin"]}"',
        '"modelscale" "1.0"',
        '"disableshadows" "0"',
        '"fademindist" "-1"',
        '"fademaxdist" "0"',
        "}",
    ]) + "\n"


def vmf_block() -> str:
    """VMF 可重编译实体块，使用未占用 id。"""
    lines = block().strip().splitlines()
    return "\r\n".join(["entity", "{", '"id" "990020"'] + lines[1:-1] + ["}", ""])


def main() -> None:
    """把信箱插入 ENT 并同步游戏 loose BSP。"""
    raw = BSP.read_bytes()
    if sha(raw) != EXPECTED_SHA:
        raise SystemExit(f"源 BSP 哈希不符: {sha(raw)}")
    h = [struct.unpack_from("<iiii", raw, LH + i * 16) for i in range(64)]
    ent_off, ent_len = h[ENT][0], h[ENT][1]
    pak_off, pak_len = h[PAK][0], h[PAK][1]
    if (ent_off, ent_len) != EXPECTED_ENT or (pak_off, pak_len) != EXPECTED_PAK:
        raise SystemExit(f"BSP 布局不符: ent={h[ENT]} pak={h[PAK]}")
    if ent_off + ent_len != pak_off:
        raise SystemExit("ENT 与 PAK 之间存在额外段，本轮不做二次追加")
    old_ent = raw[ent_off:ent_off + ent_len]
    if b"r169_wheat_c3_mailbox" in old_ent:
        raise SystemExit("信箱实体已存在")

    new_ent = old_ent.rstrip(b"\x00 \t\r\n") + b"\n" + block().encode("utf-8")
    if len(new_ent) % 4:
        new_ent += b"\n" * (4 - len(new_ent) % 4)

    delta = len(new_ent) - ent_len
    body = raw[:ent_off] + new_ent + raw[pak_off:]
    header = bytearray(raw[:LH + 64 * 16])
    for i, (off, length, ver, four) in enumerate(h):
        if i == ENT:
            off, length = ent_off, len(new_ent)
        elif off >= pak_off and length:
            off += delta
        struct.pack_into("<iiii", header, LH + i * 16, off, length, ver, four)
    final = bytes(header) + body[LH + 64 * 16:]

    tmp = BSP.with_suffix(".bsp.r169tmp")
    tmp.write_bytes(final)
    if tmp.stat().st_size != len(raw) + delta:
        raise SystemExit(f"BSP 体积异常: {tmp.stat().st_size} != {len(raw) + delta}")
    shutil.move(str(tmp), str(BSP))
    shutil.copyfile(BSP, GAME_BSP)

    vmf = VMF.read_bytes()
    if len(vmf) != EXPECTED_VMF_BYTES:
        raise SystemExit(f"VMF 体积不符: {len(vmf)}")
    if b"r169_wheat_c3_mailbox" not in vmf:
        if not vmf.endswith(b"\n"):
            vmf += b"\r\n"
        vmf += vmf_block().encode("utf-8")
        VMF.write_bytes(vmf)

    audit = {
        "round": "R169",
        "map": "wheat_c3",
        "change": "farm mailbox at left field edge",
        "prop": PROP,
        "before": {
            "bsp_bytes": len(raw),
            "bsp_sha256": EXPECTED_SHA,
            "ent": [ent_off, ent_len],
            "pak": [pak_off, pak_len],
            "vmf_bytes": EXPECTED_VMF_BYTES,
        },
        "after": {
            "bsp_bytes": BSP.stat().st_size,
            "bsp_sha256": sha(BSP),
            "vmf_bytes": VMF.stat().st_size,
            "ent": [ent_off, len(new_ent)],
            "pak": [pak_off + delta, pak_len],
            "entity_delta_bytes": delta,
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
