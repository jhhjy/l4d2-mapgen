# -*- coding: utf-8 -*-
"""R221e：文本级复制 brush，生成“桥面板 + 4 根落地柱”的跨路门架。

参考 brush：x 1780..1804、y 0..256、z 0..280。
桥面板：x 2150..2270、y 1800..2050、z 360..388。
四柱：24×24，z 0..360，位于面板四角。
"""
from __future__ import annotations

import re
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF_PATH = ROOT / "maps" / "maze_alone.vmf"
REF_BBOX = (1780, 1804, 0, 256, 0, 280)
BOXES = [
    # 桥面板
    (2150, 2270, 1800, 2050, 360, 388),
    # 四根柱
    (2156, 2180, 1806, 1830, 0, 360),
    (2240, 2264, 1806, 1830, 0, 360),
    (2156, 2180, 2020, 2044, 0, 360),
    (2240, 2264, 2020, 2044, 0, 360),
]
PLANE_RE = re.compile(r'"plane" "\(([^)]+)\) \(([^)]+)\) \(([^)]+)\)"')
ID_RE = re.compile(r'"id" "(\d+)"')


def find_blocks(src: str) -> list[tuple[int, int, str]]:
    """返回所有 solid 块及其区间。"""
    out = []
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
        out.append((start, end, src[start:end]))
    return out


def map_points(block: str, box: tuple[float, ...]) -> str:
    """把参考块里的面点映射到目标盒。"""
    def one(text: str) -> str:
        x, y, z = (float(v) for v in text.split())
        nx = box[0] + (x - REF_BBOX[0]) / (REF_BBOX[1] - REF_BBOX[0]) * (box[1] - box[0])
        ny = box[2] + (y - REF_BBOX[2]) / (REF_BBOX[3] - REF_BBOX[2]) * (box[3] - box[2])
        nz = box[4] + (z - REF_BBOX[4]) / (REF_BBOX[5] - REF_BBOX[4]) * (box[5] - box[4])
        return f"{nx:g} {ny:g} {nz:g}"

    return PLANE_RE.sub(
        lambda m: f'"plane" "({one(m.group(1))}) ({one(m.group(2))}) ({one(m.group(3))})"',
        block,
    )


def main() -> None:
    """复制参考 brush 生成面板和四柱。"""
    src = VMF_PATH.read_text(encoding="utf-8")
    ref = None
    for start, end, block in find_blocks(src):
        planes = PLANE_RE.findall(block)
        if len(planes) != 6:
            continue
        pts = [tuple(float(v) for v in p.split()) for triple in planes for p in triple]
        bb = (min(p[0] for p in pts), max(p[0] for p in pts),
              min(p[1] for p in pts), max(p[1] for p in pts),
              min(p[2] for p in pts), max(p[2] for p in pts))
        if all(abs(a - b) < 2 for a, b in zip(bb, REF_BBOX)):
            ref = (end, block)
            break
    if ref is None:
        raise RuntimeError("找不到参考 brush")

    end, block = ref
    next_id = max(int(x) for x in ID_RE.findall(src)) + 1
    chunks = []
    for box in BOXES:
        b = map_points(block, box)
        # 重编号 solid + 6 个 side
        def repl(_m: re.Match[str]) -> str:
            nonlocal next_id
            val = next_id
            next_id += 1
            return f'"id" "{val}"'
        b = ID_RE.sub(repl, b)
        chunks.append(b)
    out = src[:end] + "\n\t" + "\n\t".join(chunks) + src[end:]
    VMF_PATH.write_text(out, encoding="utf-8")
    print(f"OK added {len(BOXES)} brushes")


if __name__ == "__main__":
    main()
