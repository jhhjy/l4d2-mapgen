# -*- coding: utf-8 -*-
"""R250：c3 小型净空候选扫描（160×160 / 192×160 / 224×192）。

c3 是 256 间距的密集网格，288×240 大平台在 y2000..3000 无落点。
改扫更小 footprint，优先找中央主线附近、能放下“错位侧台”的净空块。
只读。
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
VMF_PATH = ROOT / "maps" / "campaign" / "maze_c3.vmf"
OUT = ROOT / "reports" / "r250_maze_c3_small_clear_scan.json"
PLANE_RE = re.compile(r'"plane" "\(([^)]+)\) \(([^)]+)\) \(([^)]+)\)"')
MAT_RE = re.compile(r'"material" "([^"]+)"')
CLASS_RE = re.compile(r'"classname" "([^"]+)"')
ORIGIN_RE = re.compile(r'"origin" "([^"]+)"')
TARGET_RE = re.compile(r'"targetname" "([^"]+)"')


def block_end(src: str, open_brace: int) -> int:
    """从 { 开始做括号配对，返回 } 之后位置。"""
    depth = 0
    in_quote = False
    esc = False
    for i in range(open_brace, len(src)):
        ch = src[i]
        if in_quote:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_quote = False
            continue
        if ch == '"':
            in_quote = True
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                return i + 1
    raise ValueError("VMF 括号不配对")


def parse_solids(src: str):
    """提取 solid bbox/material。"""
    rows = []
    for m in re.finditer(r"\bsolid\s*\{", src):
        s = m.start()
        ob = src.index("{", s)
        e = block_end(src, ob)
        block = src[s:e]
        planes = PLANE_RE.findall(block)
        if len(planes) != 6:
            continue
        pts = [tuple(float(v) for v in p.split()) for triple in planes for p in triple]
        bb = (min(p[0] for p in pts), max(p[0] for p in pts),
              min(p[1] for p in pts), max(p[1] for p in pts),
              min(p[2] for p in pts), max(p[2] for p in pts))
        mats = [m.lower() for m in MAT_RE.findall(block)]
        if any(m.startswith("tools/") for m in mats):
            continue
        rows.append({"bbox": bb, "materials": sorted(set(mats))})
    return rows


def parse_entities(src: str):
    """提取点实体 class/origin/target。"""
    rows = []
    for m in re.finditer(r"\bentity\s*\{", src):
        s = m.start()
        ob = src.index("{", s)
        e = block_end(src, ob)
        block = src[s:e]
        cls = CLASS_RE.search(block)
        org = ORIGIN_RE.search(block)
        tgt = TARGET_RE.search(block)
        if cls and org:
            try:
                x, y, z = (float(v) for v in org.group(1).split())
            except ValueError:
                continue
            rows.append({"classname": cls.group(1), "origin": (x, y, z),
                         "targetname": tgt.group(1) if tgt else ""})
    return rows


def main() -> int:
    """枚举小 footprint 净空块。"""
    src = VMF_PATH.read_bytes().decode("utf-8")
    solids = parse_solids(src)
    entities = parse_entities(src)
    # 只有从地面起、高度 >=24 的 solid 才会挡住低台脚印；薄地板不算。
    blockers = [s for s in solids if s["bbox"][4] <= 16 and s["bbox"][5] >= 24]
    risky = [e for e in entities if e["classname"].startswith(
        ("prop_", "weapon_", "item_", "info_player", "info_director", "env_"))]
    all_candidates = {}
    for w, d in ((160, 160), (192, 160), (224, 192), (256, 192)):
        cands = []
        for cx in range(1600, 2201, 16):
            for cy in range(-100, 3201, 16):
                rect = (cx - w / 2, cx + w / 2, cy - d / 2, cy + d / 2)
                bad_s = None
                for s in blockers:
                    b = s["bbox"]
                    if min(rect[1], b[1]) - max(rect[0], b[0]) > 0.5 and \
                            min(rect[3], b[3]) - max(rect[2], b[2]) > 0.5:
                        bad_s = b
                        break
                if bad_s:
                    continue
                bad_e = None
                for e in risky:
                    x, y, _z = e["origin"]
                    if rect[0] <= x <= rect[1] and rect[2] <= y <= rect[3]:
                        bad_e = e
                        break
                if bad_e:
                    continue
                cands.append({"center": [cx, cy], "rect": [cx - w / 2, cx + w / 2, cy - d / 2, cy + d / 2]})
        all_candidates[f"{w}x{d}"] = cands
        print(f"SIZE {w}x{d} COUNT {len(cands)}")
        for c in cands[:20]:
            print(c)
    OUT.write_text(json.dumps({
        "round": "R250", "map": "maze_c3",
        "blocker_count": len(blockers),
        "risky_count": len(risky),
        "candidates": all_candidates,
    }, ensure_ascii=False, indent=2), encoding="utf-8")
    print("WROTE", OUT)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
