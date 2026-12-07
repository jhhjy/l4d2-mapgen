# -*- coding: utf-8 -*-
"""R405b：修正 noclip 开关问题后，重拍 island 三关的转角近景。

R405 第一次实拍的教训：
  `noclip` 是开关命令，每个转角都发一次会把上一张图的 noclip 关掉，
  随后 `setpos` 直接失败（日志 `setpos into world, use noclip to unstick yourself!`），
  相机停在上一处，第二张图名不副实。
  本脚本先读日志判断当前 noclip 状态，只在 OFF 时补发，并在每次 setpos 后核对日志。

机位：
  站在折点沿入射线后退 140u 的中心线上，眼高 = 地形高度 + 40（引擎再加视点偏移），
  俯角 -14°，近距离看转角两侧路缘是否连续、有没有缝隙或尖刺。
"""

from __future__ import annotations

import json
import math
import time
from pathlib import Path
import sys

sys.path.insert(0, r"C:\Users\<user>\Documents\agent-workspace\default-workspace\tool")
import r405_island_street_shots as base

ART = Path(r"D:\L4D2_Work\ALL15_gen\island_r404m")
MAPS = base.MAPS


def last_map() -> str:
    """从日志里取最后一次 Map: 行。"""
    text = base.log_text()
    name = ""
    for line in text.splitlines():
        if line.startswith("Map: "):
            name = line[5:].strip()
    return name


def noclip_state() -> str:
    """读日志里最后一次 noclip ON/OFF。"""
    state = "unknown"
    for line in base.log_text().splitlines():
        if "noclip ON" in line:
            state = "on"
        elif "noclip OFF" in line:
            state = "off"
    return state


def ensure_noclip(hwnd: int) -> bool:
    """保证 noclip 处于开启状态。"""
    if noclip_state() != "on":
        base.send_command(hwnd, "noclip")
        time.sleep(0.4)
    return noclip_state() == "on"


def shoot_close(hwnd: int, meta: dict, corner_idx: int, map_tag: str) -> Path | None:
    """近景机位：后退 140u、俯角 -14°，并核对 setpos 是否真的落地。"""
    route = meta["route"]
    p_prev = route[corner_idx - 1]
    p_cur = route[corner_idx]
    dx = p_cur[0] - p_prev[0]
    dy = p_cur[1] - p_prev[1]
    length = math.hypot(dx, dy) or 1.0
    ux, uy = dx / length, dy / length
    sx = p_cur[0] - ux * 140.0
    sy = p_cur[1] - uy * 140.0
    sz = base.terrain_height(meta, sx, sy) + 40.0
    yaw = math.degrees(math.atan2(uy, ux))
    if not base.ensure_console_open(hwnd):
        print("CONSOLE_OPEN_FAIL", map_tag, corner_idx)
        return None
    base.send_command(hwnd, "sv_cheats 1")
    if not ensure_noclip(hwnd):
        print("NOCLIP_FAIL", map_tag, corner_idx)
        base.close_console(hwnd)
        return None
    mark = len(base.log_text())
    base.send_command(hwnd, f"setpos {sx:.2f} {sy:.2f} {sz:.2f}")
    base.send_command(hwnd, f"setang -14 {yaw:.2f} 0")
    time.sleep(0.4)
    fresh = base.log_text()[mark:]
    if "setpos into world" in fresh:
        print("SETPOS_FAIL", map_tag, corner_idx)
        base.close_console(hwnd)
        return None
    base.close_console(hwnd)
    time.sleep(2.2)
    return base.capture(f"r405b_{map_tag}_corner{corner_idx}_close")


def main() -> int:
    """按图依次重拍近景。"""
    hwnd = base.find_window()
    if not hwnd:
        print("NO_GAME_WINDOW")
        return 2
    base.focus(hwnd)
    results = []
    for map_name in MAPS:
        map_tag = map_name.rsplit("_", 1)[-1]
        meta = json.loads((ART / f"{map_name}.json").read_text(encoding="utf-8"))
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
            print("MAP", map_name, "BAD=", bad)
            if bad:
                break
            base.focus(hwnd)
        for corner_idx in (1, 2):
            shot = shoot_close(hwnd, meta, corner_idx, map_tag)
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
