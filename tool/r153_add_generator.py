# -*- coding: utf-8 -*-
"""R153：maze_c2 后院白色垃圾箱后侧补一台黄色移动发电机（纯视觉）。

手推车 models/props/cs_assault/handtruck.mdl 在 prop_dynamic_override / prop_dynamic
两种 classname 下均不渲染，已放弃；改用 R151 已实拍验证的 floodlight_generator_pose01_static。
发电机放在 R150 垃圾箱后侧，2m 高机身从垃圾箱上方露出，形成后院临时供电场景。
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
OUT = ROOT / "reports" / "r153_maze_c2_generator_inject.json"
LH, ENT, PAK = 12, 0, 40
EXPECTED_SHA = "066F7E0C8AAFE6DF28236A2E0A31B151EE8192696C580A9D20ECC807C274B75E"
EXPECTED_ENT = (12572792, 102440)
EXPECTED_PAK = (12675232, 1579037)

PROP = {
    "name": "r153_maze_c2_generator",
    "classname": "prop_dynamic_override",
    "model": "models/props_vehicles/floodlight_generator_pose01_static.mdl",
    # 门外后院：R150 白色垃圾箱 1970,300；发电机放它后侧 y=390 安全深度，越过后箱体的机头/灯架可见
    "origin": (1970.00, 390.00, 0.70),
    "angles": (0.0, 180.0, 0.0),
    "solid": 0,
    "skin": 0,
    "note": "黄色移动发电机；与 R150 白色旧垃圾箱组成后院临时供电/装卸场景，纯视觉无碰撞",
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
    """注入发电机并记录布局。"""
    raw = BSP.read_bytes()
    if sha(raw) != EXPECTED_SHA:
        raise SystemExit(f"源 BSP 哈希不符: {sha(raw)}")
    h = [struct.unpack_from("<iiii", raw, LH + i * 16) for i in range(64)]
    ent_off, ent_len = h[ENT][0], h[ENT][1]
    pak_off, pak_len = h[PAK][0], h[PAK][1]
    if (ent_off, ent_len) != EXPECTED_ENT or (pak_off, pak_len) != EXPECTED_PAK:
        raise SystemExit(f"BSP 布局不符: ent={h[ENT]} pak={h[PAK]}")
    old_ent = raw[ent_off:ent_off + ent_len]
    if b"r153_maze_c2_generator" in old_ent:
        raise SystemExit("发电机实体已存在")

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
    if b"r153_maze_c2_generator" not in vmf:
        if not vmf.endswith(b"\n"):
            vmf += b"\r\n"
        vmf += vmf_block().encode("utf-8")
        VMF.write_bytes(vmf)

    audit = {
        "round": "R153",
        "map": "maze_c2",
        "change": "rear yard generator behind R150 dumpster",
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

