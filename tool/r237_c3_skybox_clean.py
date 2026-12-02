# 说明：R237 重建 c2 天空盒：删除全部旧 skybox solid，生成 6 面封闭盒。
# -*- coding: utf-8 -*-
"""R237：island_c3 干净天空盒。

边界：x/y ±8000，z -320..5388.77。
墙厚 64，顶/底厚 32；水体在 ±7936 接内壁。
"""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF = ROOT / "maps" / "campaign" / "island_c3.vmf"
OUT = ROOT / "reports" / "r237_island_c3_skybox_clean.json"

X0, X1 = -8000.0, 8000.0
Y0, Y1 = -8000.0, 8000.0
Z0, Z1 = -320.0, 5600.0
ROOF_Z0, ROOF_Z1 = 5600.0, 5632.0
WALL = 64.0
SLAB = 32.0


def sha(data: bytes) -> str:
    """字节 SHA256。"""
    return hashlib.sha256(data).hexdigest().upper()


def find_world(data: bytes) -> tuple[int, int, bytes]:
    """取 worldspawn 范围。"""
    idx = data.find(b'"classname" "worldspawn"')
    start = data.rfind(b"world", 0, idx)
    brace = data.find(b"{", start)
    depth = 0
    for i in range(brace, len(data)):
        if data[i:i + 1] == b"{":
            depth += 1
        elif data[i:i + 1] == b"}":
            depth -= 1
            if depth == 0:
                return start, i + 1, data[start:i + 1]
    raise ValueError("world 不闭合")


def solid_ranges(block: bytes):
    """枚举 solid 范围。"""
    idx = 0
    while True:
        start = block.find(b"\r\n\tsolid\r\n\t{", idx)
        if start < 0:
            break
        brace = block.find(b"{", start)
        depth = 0
        for i in range(brace, len(block)):
            if block[i:i + 1] == b"{":
                depth += 1
            elif block[i:i + 1] == b"}":
                depth -= 1
                if depth == 0:
                    yield start, i + 1
                    idx = i + 1
                    break


def make_brush(
    ids: list[int],
    x0: float, x1: float, y0: float, y1: float, z0: float, z1: float,
) -> bytes:
    """生成一个 6 面 skybox cuboid，平面法线朝外。"""
    def p(x: float, y: float, z: float) -> str:
        """格式化平面点。"""
        return f"({x:g} {y:g} {z:g})"

    planes = [
        # 顶面：法线朝内（朝下）
        f"{p(x0, y0, z1)} {p(x1, y1, z1)} {p(x1, y0, z1)}",
        # 底面：法线朝内（朝上）
        f"{p(x0, y0, z0)} {p(x1, y0, z0)} {p(x1, y1, z0)}",
        # 西面：法线朝内（朝 +X）
        f"{p(x0, y0, z0)} {p(x0, y1, z0)} {p(x0, y0, z1)}",
        # 东面：法线朝内（朝 -X）
        f"{p(x1, y0, z0)} {p(x1, y0, z1)} {p(x1, y1, z0)}",
        # 南面：法线朝内（朝 +Y）
        f"{p(x0, y0, z0)} {p(x0, y0, z1)} {p(x1, y0, z0)}",
        # 北面：法线朝内（朝 -Y）
        f"{p(x0, y1, z0)} {p(x1, y1, z0)} {p(x0, y1, z1)}",
    ]
    text = [f'\r\n\tsolid\r\n\t{{\r\n\t\t"id" "{ids[0]}"']
    for i, plane in enumerate(planes, 1):
        text.append(
            f'\r\n\t\tside\r\n\t\t{{\r\n\t\t\t"id" "{ids[i]}"\r\n'
            f'\t\t\t"plane" "{plane}"\r\n'
            f'\t\t\t"material" "Tools/toolsskybox"\r\n'
            f'\t\t\t"uaxis" "[1 0 0 0] 0.25"\r\n'
            f'\t\t\t"vaxis" "[0 1 0 0] 0.25"\r\n'
            f'\t\t\t"rotation" "0"\r\n'
            f'\t\t\t"lightmapscale" "32"\r\n'
            f'\t\t\t"smoothing_groups" "0"\r\n'
            f'\t\t}}'
        )
    text.append("\r\n\t}\r\n")
    return "".join(text).encode()


def main() -> None:
    """删除旧天空盒并生成 6 面盒。"""
    original = VMF.read_bytes()
    w_start, w_end, world = find_world(original)
    removed = 0
    kept = []
    last = 0
    for start, end in solid_ranges(world):
        solid = world[start:end]
        if solid.count(b"Tools/toolsskybox") >= 6:
            kept.append(world[last:start])
            last = end
            removed += 1
    kept.append(world[last:])
    if removed != 146:
        raise SystemExit(f"删除天空盒数量异常：{removed}")

    # 6 个封闭盒：四壁 + 顶 + 底
    brushes = [
        (X0, X0 + WALL, Y0, Y1, Z0, ROOF_Z0),
        (X1 - WALL, X1, Y0, Y1, Z0, ROOF_Z0),
        (X0, X1, Y0, Y0 + WALL, Z0, ROOF_Z0),
        (X0, X1, Y1 - WALL, Y1, Z0, ROOF_Z0),
        (X0, X1, Y0, Y1, ROOF_Z0, ROOF_Z1),
        (X0, X1, Y0, Y1, Z0, Z0 + SLAB),
    ]
    next_id = 930000
    parts = [b"".join(kept)[:-1]]
    for b in brushes:
        ids = list(range(next_id, next_id + 7))
        next_id += 7
        parts.append(make_brush(ids, *b))
    world2 = b"".join(parts) + b"\r\n}"

    result = original[:w_start] + world2 + original[w_end:]
    VMF.write_bytes(result)
    out = {
        "round": "R237",
        "map": "island_c3",
        "change": "删除 146 个旧天空盒 solid，生成 6 面封闭盒 ±8000",
        "removed_skybox_solids": removed,
        "new_brushes": 6,
        "bounds": {"x": [X0, X1], "y": [Y0, Y1], "z": [Z0, Z1]},
        "water_xy": 7936,
        "vmf": {
            "bytes_before": len(original),
            "bytes_after": len(result),
            "sha256_before": sha(original),
            "sha256_after": sha(result),
        },
    }
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

