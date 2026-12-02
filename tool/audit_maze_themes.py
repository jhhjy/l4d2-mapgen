# -*- coding: utf-8 -*-
"""主题化迷宫审计：材质清单、实体计数、刷怪点合法性、route 图连通性。

用法（在工程根目录）：
    python tool/audit_maze_themes.py maps/maze_*_test.vmf

为什么要单独审计：
    · VBSP 只检查几何/实体合法性，不检查"玩家从出生点能不能走到出口"；
    · 主题换了墙材质和庭院形状后，最容易出的问题就是某个岩室把唯一通路切断；
    · route.json 里已经有完整的开放边表，直接 BFS 就能证明连通性，不需要进游戏。
"""
from __future__ import annotations

import json
import re
import sys
from collections import Counter, deque
from pathlib import Path

MAT_RE = re.compile(r'"material"\s+"([^"]+)"')
CLASS_RE = re.compile(r'"classname"\s+"([^"]+)"')


def audit(vmf_path: Path) -> dict:
    text = vmf_path.read_text(encoding="utf8", errors="ignore")
    mats = Counter(m.lower() for m in MAT_RE.findall(text))
    classes = Counter(CLASS_RE.findall(text))
    # 刷怪点落在实心墙里会被引擎丢弃，这里只统计数量，具体合法性由 vbsp 日志的
    # "Invalid spawnpoint" 判断（本脚本不重复做碰撞查询）。
    solid_count = len(re.findall(r"^\s*solid\s*$", text, re.MULTILINE))
    entity_count = len(re.findall(r"^\s*entity\s*$", text, re.MULTILINE))

    route_path = vmf_path.with_suffix(".route.json")
    route = json.loads(route_path.read_text(encoding="utf8")) if route_path.exists() else {}
    conn = None
    if route:
        n = route["cells"]["N"]
        edges = route["cells"]["edges"]
        adj = {i: set() for i in range(n * n)}
        for a, b in edges:
            adj[a].add(b)
            adj[b].add(a)
        spawn = route["cells"]["spawnCell"][1] * n + route["cells"]["spawnCell"][0]
        exitc = route["cells"]["exitCell"][1] * n + route["cells"]["exitCell"][0]
        q = deque([spawn])
        seen = {spawn}
        while q:
            cur = q.popleft()
            for nxt in adj[cur]:
                if nxt not in seen:
                    seen.add(nxt)
                    q.append(nxt)
        conn = {"spawn": spawn, "exit": exitc, "exitReachable": exitc in seen,
                "reachableCells": len(seen), "totalCells": n * n}

    return {
        "vmf": str(vmf_path),
        "theme": route.get("theme"),
        "themeLabel": route.get("themeLabel"),
        "seed": route.get("seed"),
        "solids": solid_count,
        "entities": entity_count,
        "materials": dict(mats.most_common()),
        "classes": dict(classes.most_common()),
        "connectivity": conn,
    }


def main(argv: list[str]) -> int:
    if not argv:
        print("usage: python tool/audit_maze_themes.py maps/*.vmf")
        return 2
    out = []
    for item in argv:
        p = Path(item)
        if not p.is_absolute():
            p = Path.cwd() / p
        if not p.exists():
            print(f"[skip] {p} not found")
            continue
        out.append(audit(p))
    text = json.dumps(out, ensure_ascii=False, indent=1)
    print(text)
    # 同时落一份工程报告，方便后面和编译日志、截图一起归档
    report = Path(__file__).resolve().parent.parent / "reports" / "maze_theme_audit_20261124.json"
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(text, encoding="utf8")
    print(f"\nreport: {report}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
