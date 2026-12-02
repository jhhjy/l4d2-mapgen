# -*- coding: utf-8 -*-
"""R162：maze_c2 出生室地面补一块木托盘。

只追加一条纯视觉实体，不改几何、光照、材质或换关；solid 0 不参与碰撞。
"""
from __future__ import annotations

import hashlib
import json
import shutil
import struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP = ROOT / "maps" / "campaign" / "metro_c1.bsp"
VMF = ROOT / "maps" / "campaign" / "metro_c1.vmf"
GAME_BSP = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\metro_c1.bsp")
OUT = ROOT / "reports" / "r162_metro_c1_bench_inject.json"
LH, ENT, PAK = 12, 0, 40
EXPECTED_SHA = "3FB1E90173E9101087C12756053ED547F313A2824BFA097631E85EDFAED5ABAE"
EXPECTED_ENT = (12575268, 75388)
EXPECTED_PAK = (12650656, 1840762)

PROP = {
    "name": "r162_metro_c1_bench",
    "classname": "prop_dynamic_override",
    "model": "models/props_trainstation/bench_indoor001a.mdl",
    # 地面 z=-746.5；模型 hull min z=-19.89，origin -726.60 让四脚落地
    "origin": (-2611.00, 4050.00, -726.60),
    "angles": (0.0, 0.0, 0.0),
    "solid": 0,
    "skin": 0,
    "note": "候车室后墙内侧的站台长椅；纯视觉，不参与碰撞"
}

def sha(data) -> str:
    """字节或路径的 SHA256，统一大写。"""
    if isinstance(data, (str, Path)):
        data = Path(data).read_bytes()
    return hashlib.sha256(data).hexdigest().upper()


def block() -> str:
    """BSP 纯实体块。"""
    parts = [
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
    ]
    return "\n".join(parts) + "\n"


def vmf_block() -> str:
    """VMF 可重编译实体块。"""
    lines = block().strip().splitlines()
    return "\r\n".join(["entity", "{", '"id" "990060"'] + lines[1:-1] + ["}", ""])


def main() -> None:
    """注入木托盘并记录布局。"""
    raw = BSP.read_bytes()
    if sha(raw) != EXPECTED_SHA:
        raise SystemExit(f"源 BSP 哈希不符: {sha(raw)}")
    h = [struct.unpack_from("<iiii", raw, LH + i * 16) for i in range(64)]
    ent_off, ent_len = h[ENT][0], h[ENT][1]
    pak_off, pak_len = h[PAK][0], h[PAK][1]
    if (ent_off, ent_len) != EXPECTED_ENT or (pak_off, pak_len) != EXPECTED_PAK:
        raise SystemExit(f"BSP 布局不符: ent={h[ENT]} pak={h[PAK]}")
    old_ent = raw[ent_off:ent_off + ent_len]
    if b"r162_metro_c1_bench" in old_ent:
        raise SystemExit("木托盘实体已存在")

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

    tmp = BSP.with_suffix(".bsp.r158tmp")
    tmp.write_bytes(final)
    if tmp.stat().st_size != len(raw) + delta:
        raise SystemExit(f"BSP 体积异常: {tmp.stat().st_size} != {len(raw) + delta}")
    shutil.move(str(tmp), str(BSP))
    shutil.copyfile(BSP, GAME_BSP)

    vmf = VMF.read_bytes()
    if b"r162_metro_c1_bench" not in vmf:
        if not vmf.endswith(b"\n"):
            vmf += b"\r\n"
        vmf += vmf_block().encode("utf-8")
        VMF.write_bytes(vmf)

    audit = {
        "round": "R162",
        "map": "metro_c1",
        "change": "indoor station bench against right wall of metro_c1 waiting room",
        "prop": PROP,
        "before": {
            "bsp_bytes": len(raw),
            "bsp_sha256": EXPECTED_SHA,
            "ent": list(EXPECTED_ENT),
            "pak": list(EXPECTED_PAK),
            "vmf_bytes": 2596198,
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
