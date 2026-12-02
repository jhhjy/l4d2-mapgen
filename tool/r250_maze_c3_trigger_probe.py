# -*- coding: utf-8 -*-
"""R250：检查 c3 trigger_changelevel 的 brush 范围，定位误触发 credits 的原因。"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF_PATH = ROOT / "maps" / "campaign" / "maze_c3.vmf"
OUT = ROOT / "reports" / "r250_maze_c3_trigger_probe.json"
PLANE_RE = re.compile(r'"plane" "\(([^)]+)\) \(([^)]+)\) \(([^)]+)\)"')
MAT_RE = re.compile(r'"material" "([^"]+)"')


def block_end(src: str, open_brace: int) -> int:
    """从 { 开始做括号配对。"""
    depth = 0
    in_q = False
    esc = False
    for i in range(open_brace, len(src)):
        ch = src[i]
        if in_q:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_q = False
            continue
        if ch == '"':
            in_q = True
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return i + 1
    raise ValueError


def bbox(block: str):
    """从 6 个 plane 求 bbox。"""
    planes = PLANE_RE.findall(block)
    if len(planes) != 6:
        return None
    pts = [tuple(float(v) for v in p.split()) for triple in planes for p in triple]
    return [round(min(p[i] for p in pts), 2) for i in range(3)] + \
           [round(max(p[i] for p in pts), 2) for i in range(3)]


def main() -> int:
    """查找 credits 换关触发器及其 brush。"""
    src = VMF_PATH.read_bytes().decode("utf-8")
    out = []
    for m in re.finditer(r"\bentity\s*\{", src):
        s = m.start()
        ob = src.index("{", s)
        e = block_end(src, ob)
        block = src[s:e]
        if "trigger_changelevel" not in block or "credits" not in block:
            continue
        head = block[:block.find("solid") if "solid" in block else len(block)]
        solids = []
        for sm in re.finditer(r"\bsolid\s*\{", block):
            ss = sm.start()
            so = block.index("{", ss)
            se = block_end(block, so)
            sblock = block[ss:se]
            bb = bbox(sblock)
            solids.append({"bbox": bb, "materials": sorted(set(MAT_RE.findall(sblock)))})
        out.append({
            "start": s,
            "end": e,
            "head": head[:1200],
            "solid_count": len(solids),
            "solids": solids,
        })
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(out, ensure_ascii=False, indent=2))
    print("WROTE", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
