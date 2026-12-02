# -*- coding: utf-8 -*-
"""R147：在 island_c2 出生安全屋西墙、白毛巾架右侧挂一个救生圈。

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
OUT = ROOT / "reports" / "r147_island_c2_lifering_inject.json"
LH, ENT, PAK = 12, 0, 40
EXPECTED_SHA = "D655CE0A08648B7A2AB9EC19CB20427AEA8750CD0E548E8358F36665BDD4443F"
EXPECTED_ENT = (6697736, 132060)
EXPECTED_PAK = (6829796, 1578423)

PROP = {
    "name": "r147_island_c2_lifering",
    "classname": "prop_dynamic_override",
    "model": "models/props_urban/life_ring001.mdl",
    # 西墙内表面 x=-2502.26；救生圈厚 3.5，origin 贴在墙面前
    "origin": (-2500.50, -2385.00, 1320.00),
    # 模型默认平躺（法线 +Z）；pitch 90 转成竖挂，正面朝东对着出生点
    "angles": (90.0, 0.0, 0.0),
    "note": "出生安全屋西墙、R145 白毛巾架正上方；红白救生圈挂墙，避开 Coach 与手枪遮挡",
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
    return "\r\n".join(["entity", "{", '"id" "990004"'] + lines[1:-1] + ["}", ""])


def main() -> None:
    """注入救生圈并记录布局。"""
    raw = BSP.read_bytes()
    if sha(raw) != EXPECTED_SHA:
        raise SystemExit(f"源 BSP 哈希不符: {sha(raw)}")
    h = [struct.unpack_from("<iiii", raw, LH + i * 16) for i in range(64)]
    ent_off, ent_len = h[ENT][0], h[ENT][1]
    pak_off, pak_len = h[PAK][0], h[PAK][1]
    if (ent_off, ent_len, pak_off, pak_len) != (*EXPECTED_ENT, *EXPECTED_PAK):
        raise SystemExit(f"BSP 布局不符: ent={h[ENT]} pak={h[PAK]}")
    old_ent = raw[ent_off:ent_off + ent_len]
    if b"r147_island_c2_lifering" in old_ent:
        raise SystemExit("救生圈已存在")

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

    tmp = BSP.with_suffix(".bsp.r147tmp")
    tmp.write_bytes(final)
    if tmp.stat().st_size != len(raw) + len(new_ent):
        raise SystemExit("BSP 体积异常")
    shutil.move(str(tmp), str(BSP))
    shutil.copyfile(BSP, GAME_BSP)

    vmf = VMF.read_bytes()
    if b"r147_island_c2_lifering" not in vmf:
        if not vmf.endswith(b"\n"):
            vmf += b"\r\n"
        vmf += vmf_block().encode("utf-8")
        VMF.write_bytes(vmf)

    audit = {
        "round": "R147",
        "map": "island_c2",
        "change": "spawn safehouse west wall red-white life ring",
        "prop": PROP,
        "before": {
            "bsp_bytes": len(raw),
            "bsp_sha256": EXPECTED_SHA,
            "vmf_bytes": VMF.stat().st_size,
            "ent": [ent_off, ent_len],
            "pak": [pak_off, pak_len],
        },
        "after": {
            "bsp_bytes": BSP.stat().st_size,
            "bsp_sha256": sha(BSP),
            "vmf_bytes": VMF.stat().st_size,
            "ent": [pak_off, len(new_ent)],
            "pak": [pak_off + delta, pak_len],
            "body_delta": delta,
        },
        "expected": {
            "ent_count_delta": 1,
            "static_prop_delta": 1,
            "lump_payload_changes": ["ENTITIES"],
        },
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
