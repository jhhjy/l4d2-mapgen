# -*- coding: utf-8 -*-
"""R407：wheat c1 街面转角实拍（一次性机位，复用 R405 的稳定链路）。

与 R405d 的差别只有三点：
  1) 目标换成 wheat r407w c1（`ART` 与地图名）；
  2) 自己负责启动游戏（用 r339 smoke 的同一套启动参数），拍完退出；
  3) 截图命名 `r407w_wheat_c1_corner*`，仍只落 `D:\\L4D2_Work\\shots`。
按键前先清空并预检 console.log（协议第 7 条），有错就不按键直接退。
"""

from __future__ import annotations

import json
import math
import sys
import time
from pathlib import Path

sys.path.insert(0, r"C:\Users\<user>\Documents\agent-workspace\default-workspace\tool")
import r405_island_street_shots as base          # noqa: E402  复用窗口/控制台/截图基础设施
import r339_campaign_smoke as smoke             # noqa: E402  复用启动参数与 wait_window
import r405d_island_corner_stable as d          # noqa: E402  复用 road_tops / nearest_road_z / capture_nowindow

ART = Path(r"D:\L4D2_Work\ALL15_gen\wheat")
MAP_NAME = "all15_wheat_r407w_c1"


def shoot(hwnd: int, meta: dict, tops, corner_idx: int) -> Path | None:
    """关暂停菜单 → 聚焦 → setpos → 抓图（与 R405d 同口径）。"""
    route = meta["route"]
    p_prev, p_cur = route[corner_idx - 1], route[corner_idx]
    dx, dy = p_cur[0] - p_prev[0], p_cur[1] - p_prev[1]
    length = math.hypot(dx, dy) or 1.0
    ux, uy = dx / length, dy / length
    sx, sy = p_cur[0] - ux * 180.0, p_cur[1] - uy * 180.0
    rz = d.nearest_road_z(tops, sx, sy)
    yaw = math.degrees(math.atan2(uy, ux))
    for lift in (8.0, 150.0):
        base.focus(hwnd)
        if not base.ensure_console_open(hwnd):
            print("CONSOLE_OPEN_FAIL", corner_idx)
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
            return d.capture_nowindow(f"r407w_wheat_c1_corner{corner_idx}")
        print("SETPOS_RETRY", corner_idx, "lift", lift)
        base.close_console(hwnd)
        time.sleep(0.6)
    return None


def main() -> int:
    """启动 → 等图 → 预检 → 拍两个转角 → 退出。"""
    if base.LOG.exists():
        base.LOG.unlink()
    proc = smoke.subprocess.Popen(
        [str(base.EXE), "-novid", "-console", "-condebug", "-windowed",
         "-w", "1280", "-h", "720", "-nogameoverlay", "+map", MAP_NAME],
        cwd=str(base.GAME_DIR),
    )
    hwnd = smoke.wait_window(proc)
    if not hwnd:
        print("NO_GAME_WINDOW exit=", proc.poll())
        return 2
    base.focus(hwnd)
    base.MAP = MAP_NAME
    if not base.wait_map(MAP_NAME):
        print("WAIT_MAP_FAIL")
        base.quit_game(hwnd)
        return 3
    time.sleep(20.0)
    errs = base.console_errors()
    print("PRECHECK_CONSOLE_ERRORS=", errs)
    if errs:
        print("ABORT_BEFORE_KEYPRESS")
        base.quit_game(hwnd)
        return 4

    meta = json.loads((ART / f"{MAP_NAME}.json").read_text(encoding="utf-8"))
    tops = d.road_tops(ART / f"{MAP_NAME}.vmf")
    print("ROAD_TOPS=", len(tops), "route_n=", len(meta["route"]))
    results = []
    for corner in (1, 2):
        p = shoot(hwnd, meta, tops, corner)
        if p:
            results.append((corner, str(p), p.stat().st_size))
            print("SHOT_OK", p, p.stat().st_size)
        else:
            print("SHOT_FAIL", corner)
    base.quit_game(hwnd)
    for _ in range(20):
        if proc.poll() is not None:
            break
        time.sleep(1.0)
    print("GAME_EXIT=", proc.poll())
    print("RESULTS=", results)
    return 0 if results else 6


if __name__ == "__main__":
    raise SystemExit(main())
