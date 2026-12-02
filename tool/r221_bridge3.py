# -*- coding: utf-8 -*-
"""R221c：文本级复制参考 brush，生成天桥，避开 srctools 重导出的问题。

参考 brush：x 1780..1804、y 0..256、z 0..280。
目标：x 2150..2270、y 1800..2050、z 300..328。
"""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF_PATH = ROOT / "maps" / "maze_alone.vmf"
REF_BBOX = (1780, 1804, 0, 256, 0, 280)
TARGET = (2150, 2270, 1800, 2050, 300, 328)
PLANE_RE = re.compile(r'"plane" "\(([^)]+)\) \(([^)]+)\) \(([^)]+)\)"')
ID_RE = re.compile(r'"id" "(\d+)"')


def map_point(text: str) -> str:
    """把参考 brush 的平面点映射到目标包围盒。"""
    x, y, z = (float(v) for v in text.split())
    nx = TARGET[0] + (x - REF_BBOX[0]) / (REF_BBOX[1] - REF_BBOX[0]) * (TARGET[1] - TARGET[0])
    ny = TARGET[2] + (y - REF_BBOX[2]) / (REF_BBOX[3] - REF_BBOX[2]) * (TARGET[3] - TARGET[2])
    nz = TARGET[4] + (z - REF_BBOX[4]) / (REF_BBOX[5] - REF_BBOX[4]) * (TARGET[5] - TARGET[4])
    return f"{nx:g} {ny:g} {nz:g}"


def main() -> None:
    """定位参考 solid，复制并改写后插回 world。"""
    src = VMF_PATH.read_text(encoding="utf-8")
    # 找具有参考包围盒、6 个面的 solid
    solids = []
    for m in re.finditer(r"solid\s*\{", src):
        start = m.start()
        depth = 0
        end = None
        for i in range(m.end() - 1, len(src)):
            if src[i] == "{":
                depth += 1
            elif src[i] == "}":
                depth -= 1
                if depth == 0:
                    end = i + 1
                    break
        block = src[start:end]
        planes = PLANE_RE.findall(block)
        if len(planes) != 6:
            continue
        pts = [tuple(float(v) for v in p.split()) for triple in planes for p in triple]
        xs = [p[0] for p in pts]
        ys = [p[1] for p in pts]
        zs = [p[2] for p in pts]
        bb = (min(xs), max(xs), min(ys), max(ys), min(zs), max(zs))
        if all(abs(a - b) < 2 for a, b in zip(bb, REF_BBOX)):
            solids.append((start, end, block))

    if len(solids) != 1:
        raise RuntimeError(f"参考 brush 数量异常: {len(solids)}")
    start, end, block = solids[0]

    # 新 id 取全图最大 +1，solid 和 6 个 side 依次重编号
    max_id = max(int(x) for x in ID_RE.findall(src))
    counter = [max_id]

    def next_id(_match: re.Match[str]) -> str:
        counter[0] += 1
        return f'"id" "{counter[0]}"'

    new_block = ID_RE.sub(next_id, block)
    new_block = PLANE_RE.sub(
        lambda m: f'"plane" "({map_point(m.group(1))}) ({map_point(m.group(2))}) ({map_point(m.group(3))})"',
        new_block,
    )
    out = src[:end] + "\n\t" + new_block + src[end:]
    VMF_PATH.write_text(out, encoding="utf-8")
    print(f"OK ref_id={ID_RE.search(block).group(1)} new_id={max_id + 1}")


if __name__ == "__main__":
    main()
