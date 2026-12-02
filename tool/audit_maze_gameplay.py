# -*- coding: utf-8 -*-
"""迷宫玩法链审计：确认出口房间、三桶油、三台发电机和出口触发确实能串起来。

用法（在工程根目录）：
    python tool/audit_maze_gameplay.py maps/maze_alone.vmf

为什么单独写这个：
    · 主题审计只看材质、实体数量和格子连通性，不检查“实体是否落在密封区里”；
    · 2026-11-24 就踩过一次：发电机写在出口外墙之外，编译不报错、BFS 也通，
      但玩家永远按不到，三桶油玩法直接断链；
    · 这里用 VMF 的实体平面坐标做硬校验，不依赖游戏内试玩。
"""
from __future__ import annotations

import json
import re
import sys
from collections import deque
from pathlib import Path

# 抓“目标名 + 随后的第一个 solid 底面平面”。VMF 里实体的 targetname 在 solid 之前。
GEN_RE = re.compile(
    r'"targetname"\s+"maze_generator_(\d)".*?solid\s*\{.*?"plane"\s+'
    r'"\(([-\d.]+)\s+([-\d.]+)\s+[-\d.]+\)\s+'
    r'\(([-\d.]+)\s+([-\d.]+)\s+[-\d.]+\)\s+'
    r'\(([-\d.]+)\s+([-\d.]+)\s+[-\d.]+\)',
    re.S,
)
TRIG_RE = re.compile(
    r'"targetname"\s+"maze_exit_trigger".*?solid\s*\{.*?"plane"\s+'
    r'"\(([-\d.]+)\s+([-\d.]+)\s+[-\d.]+\)\s+'
    r'\(([-\d.]+)\s+([-\d.]+)\s+[-\d.]+\)\s+'
    r'\(([-\d.]+)\s+([-\d.]+)\s+[-\d.]+\)',
    re.S,
)


def _gen_bounds(m: re.Match) -> tuple[float, float, float, float]:
    """发电机底面三点 → (x0, y0, x1, y1)；第三点给真正的 y1。"""
    return float(m.group(2)), float(m.group(3)), float(m.group(4)), float(m.group(7))


def _trig_bounds(m: re.Match) -> tuple[float, float, float, float]:
    """触发体底面三点 → (x0, y0, x1, y1)。"""
    return float(m.group(1)), float(m.group(2)), float(m.group(3)), float(m.group(6))


def audit(vmf_path: Path) -> dict:
    text = vmf_path.read_text(encoding="utf8", errors="ignore")
    route_path = vmf_path.with_suffix(".route.json")
    route = json.loads(route_path.read_text(encoding="utf8")) if route_path.exists() else {}

    # 出口房间的内边界：世界墙 24 厚，门洞 GATE=110，房间左右各外扩 220。
    grid = route.get("grid", {})
    n = int(grid.get("N", 15))
    cell = int(grid.get("CELL", 256))
    x0 = int(grid.get("X0", 0))
    y0 = int(grid.get("Y0", 0))
    w = int(grid.get("W", n * cell))
    gate = int(route.get("gate", {}).get("width", 110))
    gx = (w - gate) // 2 + x0
    room_left = gx - 220 + 24
    room_right = gx + gate + 220 - 24
    room_top = y0 + w
    room_bottom = y0 + w + 496

    gens = []
    for m in GEN_RE.finditer(text):
        bx0, by0, bx1, by1 = _gen_bounds(m)
        gens.append({
            "index": int(m.group(1)),
            "x0": bx0, "y0": by0, "x1": bx1, "y1": by1,
            "insideExitRoom": bx0 >= room_left and bx1 <= room_right
                             and by0 >= room_top and by1 <= room_bottom,
        })
    gens.sort(key=lambda g: g["index"])

    mtr = TRIG_RE.search(text)
    trigger = None
    if mtr:
        tx0, ty0, tx1, ty1 = _trig_bounds(mtr)
        trigger = {
            "x0": tx0, "y0": ty0, "x1": tx1, "y1": ty1,
            "nearOuterWall": ty0 >= room_top + 400 and ty1 <= room_bottom,
        }

    # VMF 的实体连接用 ESC (\x1b) 分隔字段，不是普通空格；审计前先统一成 |，
    # 否则 “maze_exit_trigger<ESC>Disable” 这类真实连接会被正则漏掉。
    norm = text.replace("\x1b", "|")
    trigger_disabled_on_spawn = bool(re.search(
        r'"OnMapSpawn"\s+"maze_exit_trigger\|Disable', norm))
    trigger_enabled_on_gate = bool(re.search(
        r'"OnTrigger"\s+"maze_exit_trigger\|Enable', norm))
    gas_max_3 = bool(re.search(
        r'"max"\s+"3".{0,300}"targetname"\s+"maze_gas_counter"', norm, re.S))
    gas_cans = len(re.findall(r'"classname"\s+"weapon_gascan"', text))
    generator_add_outputs = len(re.findall(
        r'"OnPressed"\s+"maze_gas_counter\|Add\|1', norm))

    # 格子 BFS：证明出生格到出口格有开放边路径，和实体的房间校验互补。
    conn = None
    if route:
        nn = route["cells"]["N"]
        adj = {i: set() for i in range(nn * nn)}
        for a, b in route["cells"]["edges"]:
            adj[a].add(b)
            adj[b].add(a)
        spawn = route["cells"]["spawnCell"][1] * nn + route["cells"]["spawnCell"][0]
        exitc = route["cells"]["exitCell"][1] * nn + route["cells"]["exitCell"][0]
        seen = {spawn}
        q = deque([spawn])
        while q:
            cur = q.popleft()
            for nxt in adj[cur]:
                if nxt not in seen:
                    seen.add(nxt)
                    q.append(nxt)
        conn = {"exitReachable": exitc in seen, "reachableCells": len(seen), "totalCells": nn * nn}

    checks = {
        "threeGenerators": len(gens) == 3,
        "allGeneratorsInsideExitRoom": all(g["insideExitRoom"] for g in gens),
        "exitTriggerNearOuterWall": bool(trigger and trigger["nearOuterWall"]),
        "exitTriggerDisabledOnSpawn": trigger_disabled_on_spawn,
        "exitTriggerEnabledWhenGateUnlocks": trigger_enabled_on_gate,
        "gasCounterMax3": gas_max_3,
        "threeGasCans": gas_cans == 3,
        "threeGeneratorAddOutputs": generator_add_outputs == 3,
    }
    return {
        "vmf": str(vmf_path),
        "theme": route.get("theme"),
        "themeLabel": route.get("themeLabel"),
        "seed": route.get("seed"),
        "exitRoom": {"left": room_left, "right": room_right, "top": room_top, "bottom": room_bottom},
        "generators": gens,
        "exitTrigger": trigger,
        "gasCans": gas_cans,
        "connectivity": conn,
        "checks": checks,
        "pass": all(checks.values()) and (conn is None or conn["exitReachable"]),
    }


def main(argv: list[str]) -> int:
    if not argv:
        print("usage: python tool/audit_maze_gameplay.py maps/*.vmf")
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
    report = Path(__file__).resolve().parent.parent / "reports" / "maze_gameplay_audit_20261124.json"
    report.parent.mkdir(parents=True, exist_ok=True)
    report.write_text(text, encoding="utf8")
    print(f"\nreport: {report}")
    return 0 if all(x["pass"] for x in out) else 1


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
