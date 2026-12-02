# -*- coding: utf-8 -*-
"""R259：只读定位挡住 area 283 与北踏步的建筑外墙 brush。

输出该 solid 的 bbox、在 VMF 中的字符区间、所属 world/entity 上下文，
供下一步精确拆分门洞使用；本脚本不写 VMF。
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF = ROOT / "maps" / "campaign" / "skyscraper_c2.vmf"
OUT = ROOT / "reports" / "r259_wall_locate.json"
TARGET = (-3045.4, -3029.4, -460.8, -60.8, 352.0, 544.0)
PLANE_RE = re.compile(r'"plane" "\(([^)]+)\) \(([^)]+)\) \(([^)]+)\)"')


def block_end(src: str, open_brace: int) -> int:
    """括号配对。"""
    depth = 0
    quote = False
    esc = False
    for i in range(open_brace, len(src)):
        ch = src[i]
        if quote:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                quote = False
            continue
        if ch == '"':
            quote = True
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return i + 1
    raise ValueError("括号不配对")


def bbox(block: str):
    """从平面求 bbox。"""
    planes = PLANE_RE.findall(block)
    if len(planes) != 6:
        return None
    pts = [tuple(float(v) for v in p.split()) for triple in planes for p in triple]
    return (min(p[0] for p in pts), max(p[0] for p in pts),
            min(p[1] for p in pts), max(p[1] for p in pts),
            min(p[2] for p in pts), max(p[2] for p in pts))


def main() -> int:
    """扫描全部 solid 并输出目标墙。"""
    src = VMF.read_text(encoding="utf-8")
    world = re.search(r"\bworld\s*\{", src)
    world_start = world.start() if world else -1
    world_end = block_end(src, src.index("{", world_start)) if world else -1
    matches = []
    for match in re.finditer(r"\bsolid\s*\{", src):
        start = match.start()
        end = block_end(src, src.index("{", start))
        block = src[start:end]
        bb = bbox(block)
        if not bb:
            continue
        if all(abs(bb[i] - TARGET[i]) < 0.05 for i in range(6)):
            in_world = world_start <= start < world_end
            # 找最近的 entity 头，判断是否在 brush entity 内。
            prev_entity = max(src.rfind("entity", 0, start), -1)
            matches.append({
                "start": start,
                "end": end,
                "bbox": bb,
                "in_world": in_world,
                "prev_entity_start": prev_entity,
                "prev_entity_head": src[prev_entity:prev_entity + 120] if prev_entity >= 0 else "",
                "block_prefix": block[:260],
                "materials": re.findall(r'"material" "([^"]+)"', block),
                "block_chars": len(block),
            })
    result = {"target": TARGET, "matches": matches, "count": len(matches)}
    OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
