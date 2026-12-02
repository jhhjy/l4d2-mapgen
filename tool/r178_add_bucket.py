# R178：maze_alone 拖把桶旁补一只金属清水桶，单次 ENT 插入
from __future__ import annotations

import hashlib
import json
import struct
from pathlib import Path

from srctools.math import Angle, Vec

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP_PATH = ROOT / "maps" / "maze_alone.bsp"
VMF_PATH = ROOT / "maps" / "maze_alone.vmf"
OUT = ROOT / "reports" / "r178_maze_alone_clearbucket_inject.json"

TARGET = "r178_maze_alone_clearbucket"
MODEL = "models/props_junk/metalbucket01a.mdl"
ORIGIN = Vec(2065.00, -25.00, 2.00)
ANGLES = Angle(0.0, 25.0, 0.0)
FLOOR_Z = 2.00


def sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def ent_block() -> str:
    """BSP 实体块；solid 0 只做视觉，避免再踩无碰撞 solid 6 的坑。"""
    return (
        '{\n'
        '"classname" "prop_dynamic_override"\n'
        f'"targetname" "{TARGET}"\n'
        f'"model" "{MODEL}"\n'
        f'"origin" "{ORIGIN.x:.2f} {ORIGIN.y:.2f} {ORIGIN.z:.2f}"\n'
        f'"angles" "{ANGLES.pitch:.2f} {ANGLES.yaw:.2f} {ANGLES.roll:.2f}"\n'
        '"solid" "0"\n'
        '"modelscale" "1.0"\n'
        '"spawnflags" "0"\n'
        '"rendermode" "0"\n'
        '}\n'
    )


def vmf_block() -> str:
    lines = ent_block().strip().splitlines()
    return "\r\n".join(["entity", "{", '"id" "990179"'] + lines[1:-1] + ["}", ""])


def add_to_vmf() -> dict:
    raw = VMF_PATH.read_bytes()
    if TARGET.encode("ascii") in raw:
        raise SystemExit("VMF 已存在同名水桶")
    if not raw.endswith(b"\n"):
        raw += b"\r\n"
    VMF_PATH.write_bytes(raw + vmf_block().encode("utf-8"))
    return {"target": TARGET, "append_bytes": len(vmf_block().encode("utf-8"))}


def add_to_bsp() -> dict:
    raw = BSP_PATH.read_bytes()
    h = [struct.unpack_from("<iiii", raw, 12 + i * 16) for i in range(64)]
    ent_off, ent_len = h[0][0], h[0][1]
    pak_off, pak_len = h[40][0], h[40][1]
    if ent_off + ent_len != pak_off:
        raise SystemExit(f"ENT/PAK 不连续: {ent_off}+{ent_len} != {pak_off}")
    current = raw[ent_off:ent_off + ent_len]
    if TARGET.encode("ascii") in current:
        raise SystemExit("BSP 已存在同名水桶")
    insert = ent_block().encode("ascii")
    new_ent = current.rstrip(b"\x00 \t\r\n") + b"\n" + insert
    new_ent += b"\n" * ((4 - len(new_ent) % 4) % 4)
    delta = len(new_ent) - ent_len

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

    tmp = BSP_PATH.with_suffix(".bsp.r178tmp")
    tmp.write_bytes(final)
    if tmp.stat().st_size != len(raw) + delta:
        tmp.unlink()
        raise SystemExit("BSP 体积异常")
    tmp.replace(BSP_PATH)
    return {
        "ent_off": ent_off,
        "old_ent_len": ent_len,
        "new_ent_len": len(new_ent),
        "insert_bytes": delta,
        "old_pak_off": pak_off,
        "new_pak_off": pak_off + delta,
    }


def main() -> None:
    vmf_result = add_to_vmf()
    bsp_result = add_to_bsp()
    result = {
        "round": "R178",
        "map": "maze_alone",
        "target": TARGET,
        "model": MODEL,
        "origin": [ORIGIN.x, ORIGIN.y, ORIGIN.z],
        "angles": [ANGLES.pitch, ANGLES.yaw, ANGLES.roll],
        "floor_z": FLOOR_Z,
        "classname": "prop_dynamic_override",
        "solid": 0,
        "modelscale": 1.0,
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
