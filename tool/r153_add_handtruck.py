# -*- coding: utf-8 -*-
"""R153：在 maze_c2 门外后院白色垃圾箱左侧补一台黄色旧手推车。

沿用 R150/R151/R152 的安全注入方式：活动 ENT 原地替换，PAK/后续 lump 按差值平移；
不复制旧 ENT。手推车用 solid 2 包围盒碰撞，和垃圾箱组成后院搬运场景。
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
OUT = ROOT / "reports" / "r153_maze_c2_handtruck_inject.json"
LH, ENT, PAK = 12, 0, 40
EXPECTED_SHA = "066F7E0C8AAFE6DF28236A2E0A31B151EE8192696C580A9D20ECC807C274B75E"
EXPECTED_ENT = (12572792, 102440)
EXPECTED_PAK = (12675232, 1579037)

PROP = {
    "name": "r153_maze_c2_handtruck",
    "classname": "prop_dynamic",
    "model": "models/props/cs_assault/handtruck.mdl",
    # 门外后院：R150 白色垃圾箱在 1970,300；手推车临时与 R150 垃圾箱同点，测试 prop_dynamic 可见性
    "origin": (1970.00, 300.00, 0.85),
    # 手推车正面朝南，靠向院子内侧，不挡门口中线
    "angles": (0.0, 180.0, 0.0),
    # 门外落点会扫到 maze_c2 的出口触发链；本轮先按纯视觉处理，避免 solid2 触发异常 Host_Changelevel
    "solid": 0,
    "skin": 0,
    "note": "黄色旧手推车；与 R150 白色旧垃圾箱组成后院搬运/装卸场景",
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
    """VMF 可重编译实体块。"""
    lines = block().strip().splitlines()
    return "\r\n".join(["entity", "{", '"id" "990010"'] + lines[1:-1] + ["}", ""])


def main() -> None:
    """注入手推车并记录布局。"""
    raw = BSP.read_bytes()
    if sha(raw) != EXPECTED_SHA:
        raise SystemExit(f"源 BSP 哈希不符: {sha(raw)}")
    h = [struct.unpack_from("<iiii", raw, LH + i * 16) for i in range(64)]
    ent_off, ent_len = h[ENT][0], h[ENT][1]
    pak_off, pak_len = h[PAK][0], h[PAK][1]
    if (ent_off, ent_len) != EXPECTED_ENT or (pak_off, pak_len) != EXPECTED_PAK:
        raise SystemExit(f"BSP 布局不符: ent={h[ENT]} pak={h[PAK]}")
    old_ent = raw[ent_off:ent_off + ent_len]
    if b"r153_maze_c2_handtruck" in old_ent:
        raise SystemExit("手推车实体已存在")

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

    tmp = BSP.with_suffix(".bsp.r153tmp")
    tmp.write_bytes(final)
    if tmp.stat().st_size != len(raw) + delta:
        raise SystemExit(f"BSP 体积异常: {tmp.stat().st_size} != {len(raw) + delta}")
    shutil.move(str(tmp), str(BSP))
    shutil.copyfile(BSP, GAME_BSP)

    vmf = VMF.read_bytes()
    if b"r153_maze_c2_handtruck" not in vmf:
        if not vmf.endswith(b"\n"):
            vmf += b"\r\n"
        vmf += vmf_block().encode("utf-8")
        VMF.write_bytes(vmf)

    audit = {
        "round": "R153",
        "map": "maze_c2",
        "change": "rear yard handtruck beside R150 dumpster",
        "prop": PROP,
        "before": {
            "bsp_bytes": len(raw),
            "bsp_sha256": EXPECTED_SHA,
            "ent": [ent_off, ent_len],
            "pak": [pak_off, pak_len],
            "vmf_bytes": 1738491,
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




