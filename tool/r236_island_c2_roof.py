# 说明：R236 第三步，把 c2 天空盒天顶扩到 ±10064，并补底板。
# -*- coding: utf-8 -*-
"""R236：island_c2 天空盒天顶/底板重建。

- 识别 16 块 2048x2048x32、z 5357..5389 的天顶瓦片；
- 保留第一块，x/y 扩到 ±10064，作为整张天顶；
- 删除其余 15 块；
- 复制第一块，z 改为 -320..-256，作为底板。
"""
from __future__ import annotations

import hashlib
import json
import re
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF = ROOT / "maps" / "campaign" / "island_c2.vmf"
OUT = ROOT / "reports" / "r236_island_c2_skybox_roof.json"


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


def bounds(solid: bytes):
    """取 solid 的 plane 坐标包围盒。"""
    pts = re.findall(rb'"plane" "\(([^)]*)\) \(([^)]*)\) \(([^)]*)\)"', solid)
    coords = [[float(v) for v in p.split()] for tri in pts for p in tri]
    return (
        min(p[0] for p in coords), max(p[0] for p in coords),
        min(p[1] for p in coords), max(p[1] for p in coords),
        min(p[2] for p in coords), max(p[2] for p in coords),
    )


def renumber(solid: bytes, start_id: int) -> bytes:
    """给复制的 solid 重新编号，避免与地图内 id 冲突。"""
    serial = [start_id]

    def repl(match: re.Match[bytes]) -> bytes:
        """逐个替换 id。"""
        value = str(serial[0]).encode()
        serial[0] += 1
        return match.group(1) + value + b'"'

    return re.sub(rb'("id" ")[0-9]+"', repl, solid)


def main() -> None:
    """重建天顶/底板并写报告。"""
    original = VMF.read_bytes()
    w_start, w_end, world = find_world(original)

    roof_ranges = []
    roof_solid = None
    for start, end in solid_ranges(world):
        solid = world[start:end]
        if solid.count(b"Tools/toolsskybox") < 6:
            continue
        x0, x1, y0, y1, z0, z1 = bounds(solid)
        if (
            abs((x1 - x0) - 2048) < 2
            and abs((y1 - y0) - 2048) < 2
            and abs(z0 - 5356.77) < 2
            and abs(z1 - 5388.77) < 2
        ):
            roof_ranges.append((start, end))
            if roof_solid is None:
                roof_solid = solid

    if roof_solid is None or len(roof_ranges) != 16:
        raise SystemExit(f"天顶瓦片异常：{len(roof_ranges)}")

    # 整张天顶：x/y 从 -4586.71..-2538.71 扩到 -10064..10064
    giant_roof = roof_solid.replace(b"-4586.71", b"-10064").replace(b"-2538.71", b"10064")

    # 底板：z 5356.77..5388.77 -> -320..-256，保持顶/底朝向
    giant_floor = giant_roof.replace(b"5356.77", b"-320").replace(b"5388.77", b"-256")
    giant_floor = renumber(giant_floor, 910000)

    # 只保留第一块天顶位置，其余 15 块删除
    first_start, first_end = roof_ranges[0]
    kept = []
    last = 0
    for idx, (start, end) in enumerate(roof_ranges):
        if idx == 0:
            kept.append(world[last:start])
            kept.append(giant_roof)
            last = end
        else:
            kept.append(world[last:start])
            last = end
    kept.append(world[last:])
    # world 最后一段以闭合大括号结尾；底板必须插在 world 内部，不能放到 world 外。
    body = b"".join(kept)
    if not body.endswith(b"}"):
        raise SystemExit("world 没有以 } 结尾")
    world2 = body[:-1] + b"\r\n" + giant_floor + b"\r\n}"

    result = original[:w_start] + world2 + original[w_end:]

    VMF.write_bytes(result)
    out = {
        "round": "R236",
        "map": "island_c2",
        "change": "天空盒天顶替换为整块 -10064..10064，补底板 -320..-256",
        "roof_tiles_removed": 15,
        "roof_tiles_kept": 1,
        "roof_xy": [-10064, 10064],
        "roof_z": [5357, 5389],
        "floor_z": [-320, -256],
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
