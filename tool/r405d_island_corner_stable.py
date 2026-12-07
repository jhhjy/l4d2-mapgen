# -*- coding: utf-8 -*-
"""R405d：稳定版街面机位拍摄（修自动暂停与焦点丢失）。

R405c 的教训：
  窗口失去焦点后 L4D2 单人会自动暂停到 ESC 菜单，此时 `setpos` 一律被拒
  （日志 `setpos into world, use noclip to unstick yourself!`）。
  修法：
    1) 每次摆机位前先 `cancelselect` 关掉暂停菜单，并重新聚焦游戏窗口；
    2) 调 capture-game.ps1 时加 CREATE_NO_WINDOW，避免 pwsh 控制台抢焦点；
    3) setpos 失败时自动抬到 +150 再试一次，仍失败才记错。
"""

from __future__ import annotations

import json
import math
import re
import subprocess
import sys
import time
from pathlib import Path

sys.path.insert(0, r"C:\Users\<user>\Documents\agent-workspace\default-workspace\tool")
import r405_island_street_shots as base

ART = Path(r"D:\L4D2_Work\ALL15_gen\island_r404m")
MAPS = base.MAPS
NO_WINDOW = 0x08000000


def road_tops(vmf_path: Path) -> list[tuple[float, float, float]]:
    """解析 VMF，返回 blacktop 水平顶面的 (cx, cy, z)。"""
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
    return min(tops, key=lambda t: (t[0] - x) ** 2 + (t[1] - y) ** 2)[2]


def last_map() -> str:
    """日志里最后一次 Map: 名称。"""
    name = ""
    for line in base.log_text().splitlines():
        if line.startswith("Map: "):
            name = line[5:].strip()
    return name


def capture_nowindow(name: str) -> Path | None:
    """带 CREATE_NO_WINDOW 调 capture-game.ps1，抓到后改名。"""
    before = set(base.SHOTS.glob("l4d2_*.png"))
    proc = subprocess.run(
        ["pwsh", "-NoProfile", "-File", str(base.CAPTURE_PS1), "-Once", "-OutDir", str(base.SHOTS)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="ignore",
        timeout=90,
        creationflags=NO_WINDOW,
    )
    out = (proc.stdout or "").strip().replace("\n", " | ")
    print("CAP:", out)
    if proc.returncode != 0:
        return None
    fresh = sorted(set(base.SHOTS.glob("l4d2_*.png")) - before, key=lambda p: p.stat().st_mtime)
    if not fresh:
        return None
    dst = base.SHOTS / f"{name}.png"
    base.os.replace(fresh[-1], dst)
    return dst


def shoot(hwnd: int, meta: dict, tops: list[tuple[float, float, float]], corner_idx: int, map_tag: str) -> Path | None:
    """关暂停菜单 → 聚焦 → setpos → 抓图。"""
    route = meta["route"]
    p_prev, p_cur = route[corner_idx - 1], route[corner_idx]
    dx, dy = p_cur[0] - p_prev[0], p_cur[1] - p_prev[1]
    length = math.hypot(dx, dy) or 1.0
    ux, uy = dx / length, dy / length
    sx, sy = p_cur[0] - ux * 180.0, p_cur[1] - uy * 180.0
    rz = nearest_road_z(tops, sx, sy)
    yaw = math.degrees(math.atan2(uy, ux))
    for lift in (8.0, 150.0):
        base.focus(hwnd)
        if not base.ensure_console_open(hwnd):
            print("CONSOLE_OPEN_FAIL", map_tag, corner_idx)
            return None
        base.send_command(hwnd, "cancelselect")
        base.send_command(hwnd, "sv_cheats 1")
        mark = len(base.log_text())
        base.send_command(hwnd, f"setpos {sx:.2f} {sy:.2f} {rz + lift:.2f}")
        base.send_command(hwnd, f"setang -18 {yaw:.2f} 0")
        base.send_command(hwnd, "r_drawviewmodel 0")
        base.send_command(hwnd, "cl_drawhud 0")
        time.sleep(0.35)
        if "setpos into world" not in base.log_text()[mark:]:
            base.close_console(hwnd)
            time.sleep(1.3)
            return capture_nowindow(f"r405d_{map_tag}_corner{corner_idx}")
        print("SETPOS_RETRY", map_tag, corner_idx, "lift", lift)
        base.close_console(hwnd)
        time.sleep(0.6)
    return None


def main() -> int:
    """三图六机位。"""
    hwnd = base.find_window()
    if not hwnd:
        print("NO_GAME_WINDOW")
        return 2
    if not base.wait_map("all15_island_r404m_c1"):
        print("WAIT_C1_FAIL")
        return 3
    base.focus(hwnd)
    time.sleep(3.0)
    results = []
    for map_name in MAPS:
        map_tag = map_name.rsplit("_", 1)[-1]
        meta = json.loads((ART / f"{map_name}.json").read_text(encoding="utf-8"))
        tops = road_tops(ART / f"{map_name}.vmf")
        if last_map() != map_name:
            base.focus(hwnd)
            if not base.ensure_console_open(hwnd):
                print("CONSOLE_FAIL_SWITCH", map_name)
                break
            base.send_command(hwnd, "cancelselect")
            mark = len(base.log_text())
            base.send_command(hwnd, f"map {map_name}")
            base.close_console(hwnd)
            ok = False
            for _ in range(80):
                time.sleep(1.0)
                if f"Map: {map_name}" in base.log_text()[mark:]:
                    ok = True
                    break
            if not ok:
                print("MAP_FAIL", map_name)
                break
            time.sleep(14.0)
            print("MAP", map_name, "BAD=", base.console_errors())
            base.focus(hwnd)
        for corner_idx in (1, 2):
            shot = shoot(hwnd, meta, tops, corner_idx, map_tag)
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
