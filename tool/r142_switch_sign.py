# -*- coding: utf-8 -*-
"""R142：把不渲染的 exit_sign001 换成官方门禁用 emergency_exit_sign。

exit_sign001 的 MDL 带 static_prop 标记，作为动态实体注入不渲染；
本脚本只替换 r142 实体块并修正 BSP lump 偏移，不改几何。
"""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP = ROOT / "maps" / "maze_alone.bsp"
VMF = ROOT / "maps" / "maze_alone.vmf"
GAME_BSP = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2\maps\maze_alone.bsp")
OUT = ROOT / "reports" / "r142_maze_alone_sign_switch.json"
LH, ENT, PAK = 12, 0, 40
EXPECTED_SHA = "2C54E22BDC9EF4FB4861C49C2A2DE10428D86DB0C5B480503F6D47031384324C"

PROP = {
    "name": "r142_maze_exit_sign",
    "classname": "prop_dynamic",
    "model": "models/props_doors/emergency_exit_sign.mdl",
    "origin": (1805.20, 160.00, 200.00),
    "angles": (0.0, 0.0, 0.0),
    "note": "官方动态门禁 EXIT 牌，背面在 x=1804 左墙，正面朝 +X 走廊",
}


def sha(data: bytes) -> str:
    """字节 SHA256。"""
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
    """VMF 可重编译实体块。"""
    lines = block().strip().splitlines()
    return "\r\n".join(["entity", '{', '"id" "990002"'] + lines[1:-1] + ["}", ""])


def replace_entity(text: str, new: str) -> str:
    """替换 targetname 对应的实体块，支持 BSP/VMF 两种包裹。"""
    idx = text.find('"targetname" "r142_maze_exit_sign"')
    if idx < 0:
        raise ValueError("未找到 r142 实体")
    start = text.rfind("{", 0, idx)
    if start < 0:
        raise ValueError("实体块左括号缺失")
    end = text.find("}", idx)
    if end < 0:
        raise ValueError("实体块右括号缺失")
    return text[:start] + new.strip() + text[end + 1:]


def main() -> None:
    """替换模型并同步 BSP/VMF 偏移。"""
    raw = BSP.read_bytes()
    if sha(raw) != EXPECTED_SHA:
        raise SystemExit(f"源 BSP 哈希不符: {sha(raw)}")
    h = [struct.unpack_from("<iiii", raw, LH + i * 16) for i in range(64)]
    ent_off, ent_len = h[ENT][0], h[ENT][1]
    pak_off, pak_len = h[PAK][0], h[PAK][1]
    old_ent = raw[ent_off:ent_off + ent_len].decode("utf-8")
    new_ent = replace_entity(old_ent, block()).encode("utf-8")
    if len(new_ent) % 4:
        new_ent += b"\n" * (4 - len(new_ent) % 4)

    delta = len(new_ent) - ent_len
    body = raw[:pak_off] + raw[pak_off:]
    final = bytearray(raw)
    # 用新 ENT 覆盖原 ENT 区；文件尾追加/裁掉 delta，再把 PAK 平移。
    if delta > 0:
        final = bytearray(raw) + bytearray(delta)
    elif delta < 0:
        final = bytearray(raw[:delta])
    final[ent_off:ent_off + ent_len] = new_ent[:ent_len]
    final = bytearray(raw[:ent_off]) + new_ent + raw[ent_off + ent_len:pak_off] + raw[pak_off:]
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
        "change": "exit_sign001 -> emergency_exit_sign (remove static_prop limitation)",
        "prop": PROP,
        "before": {"ent_offset": ent_off, "ent_length": ent_len, "pak_offset": pak_off, "bsp_bytes": len(raw), "sha256": sha(raw)},
        "after": {"ent_offset": ent_off, "ent_length": len(new_ent), "pak_offset": pak_off + delta, "bsp_bytes": BSP.stat().st_size, "sha256": sha(BSP.read_bytes()), "delta": delta},
        "vmf_has_model": "models/props_doors/emergency_exit_sign.mdl" in VMF.read_text(encoding="utf-8"),
        "status": "switched_pending_repack",
    }
    OUT.write_text(json.dumps(audit, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(audit, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
