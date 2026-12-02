# -*- coding: utf-8 -*-
"""R166：wheat_c2 东北向土路右缘补一段低矮木围栏。

坐标来自 VMF 道路刷子与 BSP 地面采样：土路中心线约 45°，
默认出生点 6200,6200,551；围栏落点 6716.20,6277.80,519.25，
位于路右缘的麦茬带，底边贴地，solid 0 不参与碰撞。
"""
from __future__ import annotations

import hashlib
import json
import shutil
import struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP = ROOT / "maps" / "campaign" / "wheat_c2.bsp"
VMF = ROOT / "maps" / "campaign" / "wheat_c2.vmf"
GAME_BSP = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\wheat_c2.bsp")
OUT = ROOT / "reports" / "r166_wheat_c2_fence_inject.json"
LH, ENT, PAK = 12, 0, 40
EXPECTED_SHA = "9FEB6A60DDB24DC87C84669E68FE0D1CFDAFE6FF0BA1DA102FBB66A3E06357FB"
EXPECTED_ENT = (799172, 238530)
EXPECTED_PAK = (13623836, 1577214)
EXPECTED_VMF_BYTES = 2799851
EXPECTED_VMF_SHA = "2A8C2F67AFCD8A865155DD5CBC0A0DCFEA1A489B28507F6ABF3E6DBFE5C0BDD2"

PROP = {
    "name": "r166_wheat_c2_fence",
    "classname": "prop_dynamic_override",
    "model": "models/props_urban/wood_fence001_128.mdl",
    "origin": (6666.70, 6327.30, 521.25),
    "angles": (0.0, -45.0, 0.0),
    "solid": 0,
    "skin": 0,
    "note": "土路右缘实际路肩的低矮木围栏；模型底边 -0.25，origin 抬 0.25 贴地",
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
    """VMF 可重编译实体块，带 Hammer 所需的 editor 块。"""
    lines = block().strip().splitlines()
    return "\r\n".join([
        "entity",
        "{",
        '\t"id" "990016"',
        "\t" + "\r\n\t".join(lines[1:-1]),
        "\teditor",
        "\t{",
        '\t\t"color" "220 30 30"',
        '\t\t"visgroupshown" "1"',
        '\t\t"visgroupautoshown" "1"',
        '\t\t"logicalpos" "[0 0]"',
        "\t}",
        "}",
        "",
    ])


def main() -> None:
    """注入围栏并记录布局。"""
    raw = BSP.read_bytes()
    orig_size = len(raw)
    if sha(raw) != EXPECTED_SHA:
        raise SystemExit(f"源 BSP 哈希不符: {sha(raw)}")
    h = [struct.unpack_from("<iiii", raw, LH + i * 16) for i in range(64)]
    ent_off, ent_len = h[ENT][0], h[ENT][1]
    pak_off, pak_len = h[PAK][0], h[PAK][1]
    if (ent_off, ent_len) != EXPECTED_ENT or (pak_off, pak_len) != EXPECTED_PAK:
        raise SystemExit(f"BSP 布局不符: ent={h[ENT]} pak={h[PAK]}")
    ent_end = ent_off + ent_len
    old_ent = raw[ent_off:ent_end]
    if b"r166_wheat_c2_fence" in old_ent:
        raise SystemExit("围栏实体已存在")

    new_ent = old_ent.rstrip(b"\x00 \t\r\n") + b"\n" + block().encode("utf-8")
    if len(new_ent) % 4:
        new_ent += b"\n" * (4 - len(new_ent) % 4)

    delta = len(new_ent) - ent_len
    # 把新 ENT 追加到文件末尾，ENT 头指向新段；不移动 GAME_LUMP/PAK，
    # 避免 source 引擎内部 game lump 的绝对偏移被破坏。旧 ENT 作为历史段保留。
    new_ent_off = len(raw)
    if new_ent_off % 4:
        new_ent_off += 4 - new_ent_off % 4
        raw += b"\x00" * (4 - len(raw) % 4)
    body = raw + b"\x00" * (new_ent_off - len(raw)) + new_ent
    header = bytearray(raw[:LH + 64 * 16])
    for i, (off, length, ver, four) in enumerate(h):
        if i == ENT:
            off, length = new_ent_off, len(new_ent)
        struct.pack_into("<iiii", header, LH + i * 16, off, length, ver, four)
    final = bytes(header) + body[LH + 64 * 16:]

    tmp = BSP.with_suffix(".bsp.r166tmp")
    tmp.write_bytes(final)
    if tmp.stat().st_size != len(final):
        raise SystemExit(f"BSP 体积异常: {tmp.stat().st_size} != {len(final)}")
    shutil.move(str(tmp), str(BSP))
    shutil.copyfile(BSP, GAME_BSP)

    vmf = VMF.read_bytes()
    if len(vmf) != EXPECTED_VMF_BYTES or sha(vmf) != EXPECTED_VMF_SHA:
        raise SystemExit("VMF 基线不符")
    if b"r166_wheat_c2_fence" not in vmf:
        marker = b"cameras\r\n{"
        idx = vmf.rfind(marker)
        if idx < 0:
            marker = b"cameras\n{"
            idx = vmf.rfind(marker)
        if idx < 0:
            raise SystemExit("VMF 找不到 cameras 块")
        vmf = vmf[:idx] + vmf_block().encode("utf-8") + vmf[idx:]
        VMF.write_bytes(vmf)

    audit = {
        "round": "R166",
        "map": "wheat_c2",
        "change": "wood fence on the right edge of the NE dirt road",
        "prop": PROP,
        "before": {
            "bsp_bytes": orig_size,
            "bsp_sha256": EXPECTED_SHA,
            "ent": [ent_off, ent_len],
            "pak": [pak_off, pak_len],
            "vmf_bytes": EXPECTED_VMF_BYTES,
            "vmf_sha256": EXPECTED_VMF_SHA,
        },
        "after": {
            "bsp_bytes": BSP.stat().st_size,
            "bsp_sha256": sha(BSP),
            "vmf_bytes": VMF.stat().st_size,
            "ent": [new_ent_off, len(new_ent)],
            "pak": [pak_off, pak_len],
            "entity_delta_bytes": len(new_ent) - ent_len,
            "file_delta_bytes": BSP.stat().st_size - orig_size,
            "old_ent_retained": True,
            "lump_shift": 0,
        },
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
