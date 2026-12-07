# -*- coding: utf-8 -*-
"""R405c：用 VMF 实测路面高度重摆街面机位（修 R405b 的插值偏低）。

R405b 的教训：
  地形网格双线性插值算出的高度比实际路面低 8~90u，`setpos` 目标点落进地面，
  引擎直接拒绝并打印 `setpos into world, use noclip to unstick yourself!`，
  相机停在原地，拍到的不是目标转角。
  修法：直接解析 VMF 里 `blacktop_ext_*` 的水平顶面，取最近顶面 z 作为路面高度。

机位：
  折点沿入射线后退 180u，z = 路面 z + 8（引擎再加视点偏移 ≈ 眼高 70u），
  俯角 -18°，HUD 与手持武器都关掉，画面只留路面与环境。
"""

from __future__ import annotations

import json
import math
import re
import sys
import time
from pathlib import Path

sys.path.insert(0, r"C:\Users\<user>\Documents\agent-workspace\default-workspace\tool")
import r405_island_street_shots as base

ART = Path(r"D:\L4D2_Work\ALL15_gen\island_r404m")
MAPS = base.MAPS


def road_tops(vmf_path: Path) -> list[tuple[float, float, float]]:
    """解析 VMF，返回所有 blacktop 水平顶面的 (cx, cy, z)。"""
    txt = vmf_path.read_text(encoding="utf-8", errors="ignore")
    tops: list[tuple[float, float, float]] = []
    for m in re.finditer(r"side\s*\{(.*?)\n\s*\}", txt, re.S):
        block = m.group(1)
        if "blacktop_ext" not in block:
            continue
        pm = re.search(r'"plane"\s*"\(([^)]+)\)\s*\(([^)]+)\)\s*\(([^)]+)\)"', block)
        if not pm:
            continue
        pts = [[float(t) for t in g.split()] for g in pm.groups()]
        (x1, y1, z1), (x2, y2, z2), (x3, y3, z3) = pts
        ux, uy, uz = x2 - x1, y2 - y1, z2 - z1
        vx, vy, vz = x3 - x1, y3 - y1, z3 - z1
        nx, ny, nz = uy * vz - uz * vy, uz * vx - ux * vz, ux * vy - uy * vx
        ln = math.sqrt(nx * nx + ny * ny + nz * nz) or 1.0
        if abs(nz / ln) < 0.9:
            continue
        tops.append(((x1 + x2 + x3) / 3.0, (y1 + y2 + y3) / 3.0, (z1 + z2 + z3) / 3.0))
    return tops


def nearest_road_z(tops: list[tuple[float, float, float]], x: float, y: float) -> float:
    """取离 (x,y) 最近的顶面 z。"""
    best = min(tops, key=lambda t: (t[0] - x) ** 2 + (t[1] - y) ** 2)
    return best[2]


def last_map() -> str:
    """日志里最后一次 Map: 名称。"""
    name = ""
    for line in base.log_text().splitlines():
        if line.startswith("Map: "):
            name = line[5:].strip()
    return name


def shoot_corner(hwnd: int, meta: dict, tops: list[tuple[float, float, float]], corner_idx: int, map_tag: str) -> Path | None:
    """后退 180u 的街面近景，z 用 VMF 实测路面高度。"""
    route = meta["route"]
    p_prev = route[corner_idx - 1]
    p_cur = route[corner_idx]
    dx = p_cur[0] - p_prev[0]
    dy = p_cur[1] - p_prev[1]
    length = math.hypot(dx, dy) or 1.0
    ux, uy = dx / length, dy / length
    sx = p_cur[0] - ux * 180.0
    sy = p_cur[1] - uy * 180.0
    rz = nearest_road_z(tops, sx, sy)
    yaw = math.degrees(math.atan2(uy, ux))
    for lift in (8.0, 120.0):
        if not base.ensure_console_open(hwnd):
            print("CONSOLE_OPEN_FAIL", map_tag, corner_idx)
            return None
        base.send_command(hwnd, "sv_cheats 1")
        mark = len(base.log_text())
        base.send_command(hwnd, f"setpos {sx:.2f} {sy:.2f} {rz + lift:.2f}")
        base.send_command(hwnd, f"setang -18 {yaw:.2f} 0")
        base.send_command(hwnd, "r_drawviewmodel 0")
        base.send_command(hwnd, "cl_drawhud 0")
        time.sleep(0.35)
        if "setpos into world" not in base.log_text()[mark:]:
            break
        print("SETPOS_RETRY", map_tag, corner_idx, "lift", lift)
        base.close_console(hwnd)
        time.sleep(0.6)
    base.close_console(hwnd)
    time.sleep(1.4)
    return base.capture(f"r405c_{map_tag}_corner{corner_idx}")


def main() -> int:
    """逐图逐折点重拍。"""
    hwnd = base.find_window()
    if not hwnd:
        print("NO_GAME_WINDOW")
        return 2
    base.focus(hwnd)
    results = []
    for map_name in MAPS:
        map_tag = map_name.rsplit("_", 1)[-1]
        meta = json.loads((ART / f"{map_name}.json").read_text(encoding="utf-8"))
        tops = road_tops(ART / f"{map_name}.vmf")
        print("MAP", map_name, "tops=", len(tops))
        if last_map() != map_name:
            if not base.ensure_console_open(hwnd):
                print("CONSOLE_OPEN_FAIL_SWITCH", map_name)
                break
            base.send_command(hwnd, f"map {map_name}")
            base.close_console(hwnd)
            if not base.wait_map(map_name):
                print("MAP_LINE_WAIT_FAIL", map_name)
                break
            time.sleep(15.0)
            bad = base.console_errors()
            print("BAD=", bad)
            if bad:
                break
            base.focus(hwnd)
        for corner_idx in (1, 2):
            shot = shoot_corner(hwnd, meta, tops, corner_idx, map_tag)
            if shot:
                results.append((map_name, corner_idx, str(shot), shot.stat().st_size))
                print("SHOT_OK", shot, shot.stat().st_size)
            else:
                print("SHOT_FAIL", map_name, corner_idx)
    print("RESULTS=", len(results))
    for r in results:
        print("R:", r)
    return 0 if results else 6


if __name__ == "__main__":
    raise SystemExit(main())
