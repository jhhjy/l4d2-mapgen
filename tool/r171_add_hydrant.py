# -*- coding: utf-8 -*-
"""R171：给 skyscraper_c1 右侧人行道加一只城市消防栓。

只追加一个 ENT 实体，不重复打包；BSP 的 ENT 与 PAK 连续，采用 ENT 尾插入，
保留 PVS/HDR/材质等原有字节。VMF 同步写同一实体，底边贴 595 地面。
"""
from __future__ import annotations

import hashlib
import json
import struct
from pathlib import Path

from srctools.math import Vec, Angle

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP_PATH = ROOT / "maps" / "campaign" / "skyscraper_c1.bsp"
VMF_PATH = ROOT / "maps" / "campaign" / "skyscraper_c1.vmf"
OUT = ROOT / "reports" / "r171_skyscraper_c1_hydrant_inject.json"

TARGET = "r171_skyscraper_c1_hydrant"
MODEL = "models/props_urban/fire_hydrant001.mdl"
ORIGIN = Vec(-1400.00, -1180.00, 595.75)
ANGLES = Angle(0.0, 0.0, 0.0)
FLOOR_Z = 595.0


def sha(path: Path) -> str:
    """文件 SHA256，大写。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def ent_block() -> str:
    """待追加的 BSP 实体文本（不含 entity 包装）。"""
    return (
        '{\n'
        f'"classname" "prop_dynamic_override"\n'
        f'"targetname" "{TARGET}"\n'
        f'"model" "{MODEL}"\n'
        f'"origin" "{ORIGIN.x:.2f} {ORIGIN.y:.2f} {ORIGIN.z:.2f}"\n'
        f'"angles" "{ANGLES.pitch:.2f} {ANGLES.yaw:.2f} {ANGLES.roll:.2f}"\n'
        '"solid" "0"\n'
        '"DisableShadows" "0"\n'
        '}\n'
    )


def vmf_block() -> str:
    """VMF 可重编译实体块，带稳定 id。"""
    lines = ent_block().strip().splitlines()
    return "\r\n".join(["entity", "{", '"id" "990171"'] + lines[1:-1] + ["}", ""])


def add_to_vmf() -> dict:
    """VMF 原始文本追加同实体；若已存在同名实体则拒绝。"""
    raw = VMF_PATH.read_bytes()
    if TARGET.encode("ascii") in raw:
        return {"target": TARGET, "already": True, "vmf_bytes": len(raw)}
    if not raw.endswith(b"\n"):
        raw += b"\r\n"
    VMF_PATH.write_bytes(raw + vmf_block().encode("utf-8"))
    return {"target": TARGET, "already": False, "append_bytes": len(vmf_block().encode("utf-8"))}


def add_to_bsp() -> dict:
    """BSP ENT 尾部插入一个实体，并平移后续 lump 偏移。"""
    raw = BSP_PATH.read_bytes()
    h = [struct.unpack_from("<iiii", raw, 12 + i * 16) for i in range(64)]
    ent_off, ent_len = h[0][0], h[0][1]
    pak_off, pak_len = h[40][0], h[40][1]
    if ent_off + ent_len != pak_off:
        raise SystemExit(f"ENT/PAK 不连续: {ent_off}+{ent_len} != {pak_off}")

    current = raw[ent_off:ent_off + ent_len]
    if TARGET.encode("ascii") in current:
        raise SystemExit("BSP 已存在同名消防栓")
    insert = ent_block().encode("ascii")
    # 必须去掉 ENT 尾部的 \0 和对齐空白，再追加；否则解析器在 \0 处截断。
    new_ent = current.rstrip(b"\x00 \t\r\n") + b"\n" + insert
    if len(new_ent) % 4:
        new_ent += b"\n" * (4 - len(new_ent) % 4)
    delta = len(new_ent) - ent_len

    # 保留头外的原始字节；ENT 替换为 new_ent，PAK 及之后整体平移。
    body = raw[:ent_off] + new_ent + raw[pak_off:]
    header_len = 12 + 64 * 16
    header = bytearray(raw[:header_len])
    for i, (off, length, version, fourcc) in enumerate(h):
        if i == 0:
            off, length = ent_off, len(new_ent)
        elif off >= pak_off and length:
            off += delta
        struct.pack_into("<iiii", header, 12 + i * 16, off, length, version, fourcc)
    final = bytes(header) + body[header_len:]

    tmp = BSP_PATH.with_suffix(".bsp.r171tmp")
    tmp.write_bytes(final)
    if tmp.stat().st_size != len(raw) + delta:
        actual = tmp.stat().st_size
        tmp.unlink()
        raise SystemExit(f"BSP 体积异常: {actual} != {len(raw) + delta}")
    tmp.replace(BSP_PATH)
    return {
        "target": TARGET,
        "ent_off": ent_off,
        "old_ent_len": ent_len,
        "new_ent_len": len(new_ent),
        "insert_bytes": delta,
        "old_pak_off": pak_off,
        "new_pak_off": pak_off + delta,
    }


def main() -> None:
    """依次写 VMF/BSP，输出注入记录。"""
    vmf_result = add_to_vmf()
    bsp_result = add_to_bsp()
    result = {
        "round": "R171",
        "map": "skyscraper_c1",
        "target": TARGET,
        "model": MODEL,
        "origin": [ORIGIN.x, ORIGIN.y, ORIGIN.z],
        "angles": [ANGLES.pitch, ANGLES.yaw, ANGLES.roll],
        "floor_z": FLOOR_Z,
        "bottom_z": ORIGIN.z - 0.75,
        "classname": "prop_dynamic_override",
        "solid": 0,
        "vmf": vmf_result,
        "bsp": bsp_result,
        "bsp_bytes": BSP_PATH.stat().st_size,
        "bsp_sha256": sha(BSP_PATH),
        "vmf_bytes": VMF_PATH.stat().st_size,
        "vmf_sha256": sha(VMF_PATH),
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
