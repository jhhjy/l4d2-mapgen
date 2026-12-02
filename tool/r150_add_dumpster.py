# -*- coding: utf-8 -*-
"""R150：在 maze_c2 出生室门外右侧补一个白色旧垃圾箱。

只改 ENTITIES：新实体放在当前活动 ENT 区内，PAK 后移；其余 63 个 lump 载荷不变。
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
OUT = ROOT / "reports" / "r150_maze_c2_dumpster_inject.json"
LH, ENT, PAK = 12, 0, 40
EXPECTED_SHA = "FE77B97E55F9D7DA3ED33640F63E46B5B4FFC21C23F8339B9C66380BDF93B693"
EXPECTED_ENT = (12572792, 102084)
EXPECTED_PAK = (12674876, 1579037)

PROP = {
    "name": "r150_maze_c2_dumpster",
    "classname": "prop_dynamic_override",
    "model": "models/props_junk/dumpster_2.mdl",
    # 门外后院地面 z=0；模型 min z=-0.25，origin 0.30 贴地
    "origin": (1970.00, 300.00, 0.30),
    # yaw 270：让另一侧长边朝向出生室
    "angles": (0.0, 270.0, 0.0),
    # solid 2=包围盒碰撞：solid 6(VPhysics) 在本图会触发异常换关，2 实测 45 秒稳定
    "solid": 2,
    "note": "出生室门外右后方；白色旧垃圾箱+黄色 CAUTION 牌；与 R143 消防箱形成入口两侧的杂物层次",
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
    return "\r\n".join(["entity", "{", '"id" "990007"'] + lines[1:-1] + ["}", ""])


def main() -> None:
    """注入垃圾箱并记录布局。"""
    raw = BSP.read_bytes()
    if sha(raw) != EXPECTED_SHA:
        raise SystemExit(f"源 BSP 哈希不符: {sha(raw)}")
    h = [struct.unpack_from("<iiii", raw, LH + i * 16) for i in range(64)]
    ent_off, ent_len = h[ENT][0], h[ENT][1]
    pak_off, pak_len = h[PAK][0], h[PAK][1]
    if (ent_off, ent_len) != EXPECTED_ENT or (pak_off, pak_len) != EXPECTED_PAK:
        raise SystemExit(f"BSP 布局不符: ent={h[ENT]} pak={h[PAK]}")
    old_ent = raw[ent_off:ent_off + ent_len]
    if b"r150_maze_c2_dumpster" in old_ent:
        raise SystemExit("垃圾箱实体已存在")

    new_ent = old_ent.rstrip(b"\x00 \t\r\n") + b"\n" + block().encode("utf-8")
    if len(new_ent) % 4:
        new_ent += b"\n" * (4 - len(new_ent) % 4)

    # 当前活动 ENT 紧贴 PAK，原地替换活动 ENT；PAK 按差值平移。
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

    tmp = BSP.with_suffix(".bsp.r150tmp")
    tmp.write_bytes(final)
    if tmp.stat().st_size != len(raw) + delta:
        raise SystemExit(f"BSP 体积异常: {tmp.stat().st_size} != {len(raw) + delta}")
    shutil.move(str(tmp), str(BSP))
    shutil.copyfile(BSP, GAME_BSP)

    vmf = VMF.read_bytes()
    if b"r150_maze_c2_dumpster" not in vmf:
        if not vmf.endswith(b"\n"):
            vmf += b"\r\n"
        vmf += vmf_block().encode("utf-8")
        VMF.write_bytes(vmf)

    audit = {
        "round": "R150",
        "map": "maze_c2",
        "change": "outside spawn doorway white dumpster with caution sign",
        "prop": PROP,
        "before": {
            "bsp_bytes": len(raw),
            "bsp_sha256": EXPECTED_SHA,
            "ent": [ent_off, ent_len],
            "pak": [pak_off, pak_len],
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


