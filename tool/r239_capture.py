# -*- coding: utf-8 -*-
"""R239：wheat_c3 终包实拍；只保留 VPK 内的 BSP/脚本，验证包可独立载入。"""
from __future__ import annotations

import atexit
import shutil
import subprocess
import time
from pathlib import Path

import r144_launch_capture as cap
import r239_console

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MAP = "wheat_c3"
cap.MAP = MAP  # wait_map 读取模块级 MAP；不设置会一直等 maze_c3 而误报载入失败。
GAME = cap.GAME_DIR / "left4dead2"
BSP = GAME / "maps" / "wheat_c3.bsp"
BSP_TMP = BSP.with_suffix(".bsp.r239tmp")
SCRIPT = GAME / "scripts" / "vscripts" / "r88_weather_wheat_c3.nut"
SCRIPT_TMP = SCRIPT.with_suffix(".nut.r239tmp")
MOVED: list[tuple[Path, Path]] = []


def restore() -> None:
    """恢复临时移走的 loose BSP/脚本，避免留下半安装状态。"""
    for original, temporary in MOVED:
        if original.exists():
            original.unlink()
        if temporary.exists():
            temporary.rename(original)


atexit.register(restore)


def move_loose() -> None:
    """把 loose 文件移开，强制游戏只从 wheat_campaign.vpk 读取。"""
    for original, temporary in ((BSP, BSP_TMP), (SCRIPT, SCRIPT_TMP)):
        if original.exists():
            if temporary.exists():
                temporary.unlink()
            original.rename(temporary)
            MOVED.append((original, temporary))


def main() -> int:
    """启动、等图、发 setpos、截图、关闭并恢复 loose 文件。"""
    subprocess.run(["taskkill", "/IM", "left4dead2.exe", "/F"], capture_output=True)
    time.sleep(2.0)
    move_loose()
    if cap.LOG.exists():
        cap.LOG.unlink()
    subprocess.Popen([
        str(cap.EXE), "-novid", "-console", "-condebug", "-windowed", "-w", "1280", "-h", "720",
        "+map", MAP,
    ], cwd=str(cap.GAME_DIR))
    hwnd = 0
    for _ in range(100):
        hwnd = cap.find_window()
        if hwnd:
            break
        time.sleep(0.6)
    if not hwnd:
        print("NO_GAME_WINDOW")
        return 2
    time.sleep(2.0)
    cap.focus(hwnd)
    if not cap.wait_map():
        print("MAP_LINE_WAIT_FAIL")
        return 3
    time.sleep(16.0)
    text = cap.LOG.read_text(encoding="utf-8", errors="ignore") if cap.LOG.exists() else ""
    # geometry 已经载入；缺 stringtable dictionary 是 c3 既有发布警告，R238 c1 同样存在，
    # 不作为本轮中断条件，但仍写入报告与下一轮候选，避免把警告当成已修复。
    known = [x for x in cap.console_errors(text) if x == "missing stringtable dictionary"]
    bad = [x for x in cap.console_errors(text) if x != "missing stringtable dictionary"]
    print("PRE_BAD", bad, "KNOWN_WARN", known)
    if bad:
        print("CONSOLE_ERROR_ABORT")
        return 4
    # 出生点可能在室内；用控制台移动到 2000,2000 的开阔麦田，高度 700 高于田面 519。
    r239_console.send(["sv_cheats 1", "setpos 2000 2000 700", "setang 0 0 8"])
    time.sleep(1.5)
    out = ROOT / "reports" / "r239_wheat_c3_rain_final.png"
    size = cap.screenshot(hwnd, out)
    text = cap.LOG.read_text(encoding="utf-8", errors="ignore") if cap.LOG.exists() else ""
    shutil.copy2(cap.LOG, ROOT / "reports" / "r239_wheat_c3_final_console.log")
    print("SIZE", size, "CONSOLE_BYTES", len(text))
    print("MAP", text.count("Map: wheat_c3"), "EXTENTS", text.count("Map coordinate extents"),
          "FATAL", text.count("FATAL ERROR"))
    print("NEW_RAIN", text.count("[r88 wheat_c3]"), "STORM", text.count("[r88 wheat_c3 storm]"),
          "LEGACY", text.count("[r88 weather]"))
    print("BAD", cap.console_errors(text))
    print("SAVED", out)
    subprocess.run(["taskkill", "/IM", "left4dead2.exe", "/F"], capture_output=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
