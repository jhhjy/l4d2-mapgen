# -*- coding: utf-8 -*-
"""R235 泡沫测试：在 island_c1 西侧海面加 3 个 shoreline 泡沫 sprite。

只追加 ENT 实体，不改任何 brush/lump 偏移；BSP 的 ENT 在文件末尾，追加后只改 ENT 长度。
"""
from __future__ import annotations

import hashlib
import json
import struct
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
BSP = ROOT / "maps" / "campaign" / "island_c1.bsp"
VMF = ROOT / "maps" / "campaign" / "island_c1.vmf"
OUT = ROOT / "reports" / "r235_foam_test.json"

SPRITES = [
    (-3400.0, -3000.0, -1.0),
    (-3500.0, -2900.0, -1.0),
    (-3600.0, -3100.0, -1.0),
]


def sha(path: Path) -> str:
    """文件 SHA256。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def block(x: float, y: float, z: float, idx: int) -> str:
    """生成一个 shoreline 泡沫 env_sprite 实体块。"""
    return (
        "{\n"
        '"classname" "env_sprite"\n'
        '"targetname" "r235_foam_test_%d"\n'
        '"model" "effects/shoreline.vmt"\n'
        f'"origin" "{x:.2f} {y:.2f} {z:.2f}"\n'
        '"scale" "3.0"\n'
        '"renderamt" "160"\n'
        '"rendercolor" "255 255 255"\n'
        '"rendermode" "9"\n'
        '"framerate" "0"\n'
        '"spawnflags" "0"\n'
        "}\n"
    ) % idx


def vmf_block(x: float, y: float, z: float, idx: int) -> str:
    """生成 VMF 实体块。"""
    return (
        "entity\n"
        "{\n"
        f'"id" "{990235 + idx}"\n'
        '"classname" "env_sprite"\n'
        f'"targetname" "r235_foam_test_{idx}"\n'
        '"model" "effects/shoreline.vmt"\n'
        f'"origin" "{x:.2f} {y:.2f} {z:.2f}"\n'
        '"scale" "3.0"\n'
        '"renderamt" "160"\n'
        '"rendercolor" "255 255 255"\n'
        '"rendermode" "9"\n'
        '"framerate" "0"\n'
        '"spawnflags" "0"\n'
        "}\n"
    )


def main() -> None:
    """把 3 个测试 sprite 追加进 BSP ENT 和 VMF。"""
    raw = BSP.read_bytes()
    off, length = struct.unpack_from("<ii", raw, 12)
    ent = raw[off:off + length]
    if b"r235_foam_test_" in ent:
        raise SystemExit("测试实体已存在，先回滚再跑")
    ent2 = ent.rstrip(b"\x00")
    if not ent2.endswith(b"\n"):
        ent2 += b"\n"
    for i, (x, y, z) in enumerate(SPRITES, 1):
        ent2 += block(x, y, z, i).encode("utf-8")
    ent2 += b"\x00"
    raw2 = bytearray(raw[:off] + ent2 + raw[off + length:])
    struct.pack_into("<i", raw2, 16, len(ent2))
    BSP.write_bytes(bytes(raw2))

    vmf = VMF.read_bytes()
    if b"r235_foam_test_" in vmf:
        raise SystemExit("VMF 测试实体已存在")
    add = "".join(vmf_block(x, y, z, i) for i, (x, y, z) in enumerate(SPRITES, 1)).encode("utf-8")
    VMF.write_bytes(vmf + add)

    result = {
        "round": "R235-test",
        "map": "island_c1",
        "sprite_count": len(SPRITES),
        "coords": SPRITES,
        "bsp": {
            "bytes_before": len(raw),
            "bytes_after": len(raw2),
            "ent_before": length,
            "ent_after": len(ent2),
            "ent_offset": off,
            "sha_after": sha(BSP),
            "only_ent_appended": True,
        },
        "vmf": {"bytes_before": len(vmf), "bytes_after": VMF.stat().st_size, "sha256": sha(VMF)},
    }
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
