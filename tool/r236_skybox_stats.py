# 说明：检查 c2 天空盒 solid 的 plane 坐标，找出残留 4714.71 与未扩展的顶/底块。
# -*- coding: utf-8 -*-
from __future__ import annotations

import re
from collections import Counter
from pathlib import Path

VMF = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\maps\campaign\island_c2.vmf")


def world_block(data: bytes) -> bytes:
    """取 worldspawn 块。"""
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
                return data[start:i + 1]
    raise ValueError("world 不闭合")


def solids(block: bytes):
    """枚举 solid。"""
    idx = 0
    while True:
        start = block.find(b"\r\n\tsolid\r\n\t{", idx)
        if start < 0:
            return
        brace = block.find(b"{", start)
        depth = 0
        for i in range(brace, len(block)):
            if block[i:i + 1] == b"{":
                depth += 1
            elif block[i:i + 1] == b"}":
                depth -= 1
                if depth == 0:
                    yield block[start:i + 1]
                    idx = i + 1
                    break


def main() -> None:
    """输出 plane 坐标统计与前几块样本。"""
    data = VMF.read_bytes()
    rows = []
    samples = []
    for sol in solids(world_block(data)):
        if sol.count(b"Tools/toolsskybox") < 6:
            continue
        pts = re.findall(rb'"plane" "\(([^)]*)\) \(([^)]*)\) \(([^)]*)\)"', sol)
        coords = []
        for tri in pts:
            for p in tri:
                coords.append([float(v) for v in p.split()])
        xx = [p[0] for p in coords]
        yy = [p[1] for p in coords]
        zz = [p[2] for p in coords]
        rows.append(
            (
                round(min(xx)), round(max(xx)), round(min(yy)), round(max(yy)),
                round(min(zz)), round(max(zz)),
                sol.count(b"4714.71"), sol.count(b"10000"), sol.count(b"10064"),
            )
        )
        if len(samples) < 3 and b"4714.71" in sol:
            samples.append(sol[:1200].decode("latin-1"))
        if len(samples) < 6 and b"10000" not in sol:
            samples.append(sol[:1200].decode("latin-1"))
    print("skybox solids:", len(rows))
    for key, count in Counter(rows).most_common():
        print(count, key)
    print("\n--- samples ---")
    for i, s in enumerate(samples):
        print(f"\n### sample {i}\n{s}")


if __name__ == "__main__":
    main()
