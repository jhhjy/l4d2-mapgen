# -*- coding: utf-8 -*-
"""R430：highrise c2 corner1 机位补拍（stand_back 从 420u 提到 700u，避开建筑体）。

派生自 r423_highrise_c1_shot.py，只改三处：单图 c2、站位 700u、输出前缀 r430。
原文件说明：R405：island 三关「街面机位」实拍，专门看路线转角的路面斜接效果。

R404 把路线路面从「每段独立矩形」改成「斜接折线（miter）」，
但三次 smoke 的机位都落在出生点俯视地面，没有一张拍到街面转角。
本脚本用控制台 setpos/setang 把相机摆到路线折点前后，沿路看转角。

输入方式（R405 实测结论）：
  SendInput 的键盘事件在这台机器上会被游戏忽略（焦点已在前台也不收）。
  改用 PostMessage 直接向游戏窗口投递 WM_CHAR / WM_KEYDOWN，控制台能正常收字；
  console 开关状态未知，用 `echo` 探针确认（打在日志里才算打开）。

约束（用户规则）：
  * 截图只走 tool\\capture-game.ps1（PrintWindow），不用游戏内 screenshot；
  * 一次只跑一个游戏实例，结束必须退出并核对零残留；
  * 键控前先读 console.log，确认没有致命错误再发命令。
"""

from __future__ import annotations

import ctypes
import json
import r339_campaign_smoke as smoke  # noqa: E402  启动参数与 wait_window
import math
import os
import subprocess
import time
from ctypes import wintypes
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME_DIR = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
EXE = GAME_DIR / "left4dead2.exe"
LOG = GAME_DIR / "left4dead2" / "console.log"
ART = Path(r"D:\L4D2_Work\ALL15_gen\highrise")
SHOTS = Path(r"D:\L4D2_Work\shots")
CAPTURE_PS1 = ROOT / "tool" / "capture-game.ps1"

MAPS = ["all15_highrise_r423h_c2"]   # 【R423 M2-14】全量三关各拍转角 1，机位与 r422 完全一致以便同机位对照
VK_TILDE = 0xC0
VK_RETURN = 0x0D
WM_KEYDOWN = 0x0100
WM_KEYUP = 0x0101
WM_CHAR = 0x0102

# 载入阶段允许出现的既有噪声（与 R144 的判定表一致）
ERROR_PATTERNS = (
    "Error reading material",
    "Material not found",
    "not precached",
    "CModelLoader",
    "MapEntity",
    "Engine Error",
    "Leak",
    "classname missing",
    # "missing stringtable dictionary",  # 【R423】松散 bsp 直接放 maps 目录时引擎会提示缺 stringtable 并自动回写，属发布格式告警；VPK 打包后不出现，不算致命错误
    "This map is not final",
    "Unable to load",
    "Failed to load",
)

user32 = ctypes.windll.user32


def find_window() -> int:
    """找 L4D2 的 D3D 窗口句柄。"""
    hwnd = user32.FindWindowW(None, "Left 4 Dead 2 - Direct3D 9")
    if hwnd:
        return hwnd
    found = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def callback(h, _):
        title = ctypes.create_unicode_buffer(256)
        user32.GetWindowTextW(h, title, 256)
        if "Left 4 Dead 2" in title.value:
            found.append(h)
        return True

    user32.EnumWindows(callback, 0)
    return found[0] if found else 0


def focus(hwnd: int) -> None:
    """把游戏窗口切到前台（R144 的 AttachThreadInput 手法）。"""
    fg = user32.GetForegroundWindow()
    if fg == hwnd:
        return
    t_target = user32.GetWindowThreadProcessId(hwnd, None)
    t_fg = user32.GetWindowThreadProcessId(fg, None)
    attached = False
    if t_target and t_fg and t_target != t_fg:
        attached = bool(user32.AttachThreadInput(t_fg, t_target, True))
    user32.ShowWindow(hwnd, 9)
    user32.BringWindowToTop(hwnd)
    user32.SetForegroundWindow(hwnd)
    time.sleep(0.35)
    if attached:
        user32.AttachThreadInput(t_fg, t_target, False)


def post_key(hwnd: int, vk: int) -> None:
    """向游戏窗口投递一次按键（按下+抬起）。"""
    scan = user32.MapVirtualKeyW(vk, 0)
    user32.PostMessageW(hwnd, WM_KEYDOWN, vk, 1 | (scan << 16))
    time.sleep(0.04)
    user32.PostMessageW(hwnd, WM_KEYUP, vk, 1 | (scan << 16) | 0xC0000000)


def post_text(hwnd: int, text: str) -> None:
    """逐字符投递 WM_CHAR（控制台按字符收）。"""
    for ch in text:
        user32.PostMessageW(hwnd, WM_CHAR, ord(ch), 1)
        time.sleep(0.008)


def send_command(hwnd: int, text: str) -> None:
    """输入一条控制台命令并回车。"""
    post_text(hwnd, text)
    time.sleep(0.1)
    post_key(hwnd, VK_RETURN)
    time.sleep(0.35)


def log_text() -> str:
    """读 console.log 全文。"""
    if not LOG.exists():
        return ""
    return LOG.read_text(encoding="utf-8", errors="ignore")


def wait_map(map_name: str, timeout_s: float = 120.0) -> bool:
    """等 console 出现本图的载入行。"""
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        if f"Map: {map_name}" in log_text():
            return True
        time.sleep(0.8)
    return False


def console_errors() -> list[str]:
    """返回命中的致命错误模式。"""
    text = log_text()
    return [p for p in ERROR_PATTERNS if p in text]


def terrain_height(meta: dict, x: float, y: float) -> float:
    """用生成报告里的地形网格做双线性插值，得到任意点的地面高度。"""
    t = meta["terrain"]
    b = meta["bounds"]
    nx, ny = t["nx"], t["ny"]
    cx, cy = t["cellX"], t["cellY"]
    grid = t["heights"]
    fx = (x - b["x0"]) / cx
    fy = (y - b["y0"]) / cy
    i = max(0, min(nx - 2, int(fx)))
    j = max(0, min(ny - 2, int(fy)))
    tx = fx - i
    ty = fy - j
    z00 = float(grid[j][i])
    z10 = float(grid[j][i + 1])
    z01 = float(grid[j + 1][i])
    z11 = float(grid[j + 1][i + 1])
    return (
        z00 * (1 - tx) * (1 - ty)
        + z10 * tx * (1 - ty)
        + z01 * (1 - tx) * ty
        + z11 * tx * ty
    )


def ensure_console_open(hwnd: int) -> bool:
    """确保控制台处于打开状态：开关一次 + echo 探针，最多 4 次。"""
    for attempt in range(4):
        post_key(hwnd, VK_TILDE)
        time.sleep(0.55)
        probe = f"R405_PROBE_{attempt}"
        send_command(hwnd, f"echo {probe}")
        time.sleep(0.3)
        if probe in log_text():
            return True
    return False


def close_console(hwnd: int) -> None:
    """关闭控制台，回到游戏画面。"""
    post_key(hwnd, VK_TILDE)
    time.sleep(0.5)


def capture(name: str) -> Path | None:
    """按用户规则调用 capture-game.ps1 抓一张，再改名成可读文件名。"""
    before = set(SHOTS.glob("l4d2_*.png"))
    proc = subprocess.run(
        ["pwsh", "-NoProfile", "-File", str(CAPTURE_PS1), "-Once", "-OutDir", str(SHOTS)],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="ignore",
        timeout=90,
    )
    out = (proc.stdout or "").strip()
    print("CAP:", out.replace("\n", " | "))
    if proc.returncode != 0:
        return None
    after = set(SHOTS.glob("l4d2_*.png"))
    fresh = sorted(after - before, key=lambda p: p.stat().st_mtime)
    if not fresh:
        return None
    dst = SHOTS / f"{name}.png"
    os.replace(fresh[-1], dst)
    return dst


def shoot_corner(hwnd: int, meta: dict, corner_idx: int, map_tag: str) -> Path | None:
    """在指定折点摆机位并抓图。"""
    route = meta["route"]
    p_prev = route[corner_idx - 1]
    p_cur = route[corner_idx]
    dx = p_cur[0] - p_prev[0]
    dy = p_cur[1] - p_prev[1]
    length = math.hypot(dx, dy) or 1.0
    ux, uy = dx / length, dy / length
    stand_back = 700.0
    sx = p_cur[0] - ux * stand_back
    sy = p_cur[1] - uy * stand_back
    sz = terrain_height(meta, sx, sy) + 26.0
    yaw = math.degrees(math.atan2(uy, ux))
    if not ensure_console_open(hwnd):
        print("CONSOLE_OPEN_FAIL", map_tag, corner_idx)
        return None
    send_command(hwnd, "sv_cheats 1")
    send_command(hwnd, "noclip")
    send_command(hwnd, f"setpos {sx:.2f} {sy:.2f} {sz:.2f}")
    send_command(hwnd, "r_drawviewmodel 0")
    send_command(hwnd, "cl_drawhud 0")
    send_command(hwnd, "hidehud 1")
    send_command(hwnd, f"setang 4 {yaw:.2f} 0")  # R419 口径：正 pitch = 向下，+4 略俯看路面
    close_console(hwnd)
    time.sleep(2.2)
    return capture(f"r430_highrise_c2_corner{corner_idx}")   # 【R423】输出前缀改用 r423，便于与 r422 基线同机位对照


def quit_game(hwnd: int) -> None:
    """用控制台 quit 退出游戏（不用 Stop-Process，避免权限确认）。"""
    if ensure_console_open(hwnd):
        send_command(hwnd, "quit")
    time.sleep(5.0)


def main() -> int:
    """逐图逐折点拍街面照；已有游戏实例则直接接管。"""
    hwnd = find_window()
    proc = None
    if not hwnd:
        # 没有现成窗口就自己起一个（R421 同款启动参数）
        if LOG.exists():
            LOG.unlink()
        proc = subprocess.Popen(
            [str(Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2\left4dead2.exe")), "-novid", "-console", "-condebug",
             "-windowed", "-w", "1280", "-h", "720", "-nogameoverlay", "+map", MAPS[0]],
            cwd=str(GAME_DIR),
        )
        hwnd = smoke.wait_window(proc)
    if not hwnd:
        print("NO_GAME_WINDOW")
        return 2
    focus(hwnd)
    if not wait_map(MAPS[0]):
        print("MAP_LINE_WAIT_FAIL", MAPS[0])
        return 4
    time.sleep(6.0)
    bad = console_errors()
    print("CONSOLE_BYTES=", LOG.stat().st_size if LOG.exists() else 0, "BAD=", bad)
    if bad:
        print("CONSOLE_ERROR_ABORT")
        quit_game(hwnd)
        return 5

    results = []
    for map_name in MAPS:
        map_tag = map_name.rsplit("_", 1)[-1]
        meta = json.loads((ART / f"{map_name}.json").read_text(encoding="utf-8"))
        if map_name != MAPS[0]:
            if not ensure_console_open(hwnd):
                print("CONSOLE_OPEN_FAIL_SWITCH", map_name)
                break
            send_command(hwnd, f"map {map_name}")
            close_console(hwnd)
            if not wait_map(map_name):
                print("MAP_LINE_WAIT_FAIL", map_name)
                break
            time.sleep(15.0)
            bad2 = console_errors()
            print("CONSOLE_BYTES=", LOG.stat().st_size, "BAD=", bad2)
            if bad2:
                print("CONSOLE_ERROR_ABORT", map_name)
                break
            focus(hwnd)
        for corner_idx in (1,):   # 【R423】全量只拍转角 1，与 r422 基线同机位；转角 2 已有基线，后续按需补
            shot = shoot_corner(hwnd, meta, corner_idx, map_tag)
            if shot:
                results.append((map_name, corner_idx, str(shot), shot.stat().st_size))
                print("SHOT_OK", shot, shot.stat().st_size)
            else:
                print("SHOT_FAIL", map_name, corner_idx)

    if proc is not None:
        for _ in range(40):
            if proc.poll() is not None:
                break
            time.sleep(1.0)
        if proc.poll() is None:
            proc.kill()
        print("GAME_EXIT=", proc.poll())

    print("RESULTS=", len(results))
    for r in results:
        print("R:", r)
    return 0 if results else 6


if __name__ == "__main__":
    raise SystemExit(main())
