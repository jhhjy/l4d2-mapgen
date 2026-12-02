# -*- coding: utf-8 -*-
"""R276：同一机位拍“台面西缘”改前/改后对照图。

做法：把指定的正式 BSP/NAV 装进 left4dead2\\maps，进图后按 F9（cfg 绑定，
ASCII-only，避免 cfg 解析被中文注释干扰），执行 noclip + setpos 固定机位，
再用 r144_launch_capture 截图。先校验 console 里出现 R276_F9 才截图。

用法：
  python tool/r276_shot.py --bsp <bsp> --nav <nav> --out reports\\r276_wall_before.png --tag before
"""
from __future__ import annotations

import argparse
import ctypes
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
L4D = GAME / "left4dead2"
CONSOLE = L4D / "console.log"
CFG = L4D / "cfg" / "r276_shot.cfg"
MAP = "maze_alone"

# 机位：台面西侧空中的 noclip 视角，朝东看挡墙；两次拍摄完全一致。
POS = "1980 1900 232"
ANG = "0 0 0"
CHAIN = (
    "echo R276_F9;sv_cheats 1;noclip;setpos " + POS + ";setang " + ANG +
    ";r_drawviewmodel 0;cl_showpos 1"
)


def focus(hwnd: int) -> bool:
    """把游戏窗口切前台并核对。"""
    user32 = ctypes.windll.user32
    if user32.GetForegroundWindow() == hwnd:
        return True
    target_thread = user32.GetWindowThreadProcessId(hwnd, None)
    fg_thread = user32.GetWindowThreadProcessId(user32.GetForegroundWindow(), None)
    attached = False
    if target_thread and fg_thread and target_thread != fg_thread:
        attached = bool(user32.AttachThreadInput(fg_thread, target_thread, True))
    user32.ShowWindow(hwnd, 9)
    user32.BringWindowToTop(hwnd)
    user32.SetForegroundWindow(hwnd)
    time.sleep(0.4)
    if attached:
        user32.AttachThreadInput(fg_thread, target_thread, False)
    return user32.GetForegroundWindow() == hwnd


def find_window() -> int:
    """查找 Left 4 Dead 2 顶层窗口句柄。"""
    user32 = ctypes.windll.user32
    found = []

    @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    def cb(h, _):
        title = ctypes.create_unicode_buffer(256)
        user32.GetWindowTextW(h, title, 256)
        if "Left 4 Dead 2" in title.value:
            found.append(h)
        return True

    user32.EnumWindows(cb, 0)
    return found[0] if found else 0


def tap_f9() -> None:
    """注入一次 F9（VK 0x78，扫描码 0x43）。"""
    user32 = ctypes.windll.user32
    user32.keybd_event(0x78, 0x43, 0, 0)
    time.sleep(0.09)
    user32.keybd_event(0x78, 0x43, 2, 0)


def main() -> int:
    """执行一次安装、进图、定点、截图、关游戏。"""
    ap = argparse.ArgumentParser()
    ap.add_argument("--bsp", required=True)
    ap.add_argument("--nav", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--tag", default="shot")
    args = ap.parse_args()

    bsp = Path(args.bsp)
    nav = Path(args.nav)
    out = ROOT / args.out if not Path(args.out).is_absolute() else Path(args.out)
    log_out = ROOT / "reports" / f"r276_shot_{args.tag}.log"

    for name in ("left4dead2.exe", "vbsp.exe", "vvis.exe", "vrad.exe"):
        listing = subprocess.run(["tasklist", "/FI", f"IMAGENAME eq {name}"], capture_output=True,
                                 text=True, encoding="utf-8", errors="ignore").stdout
        if name.lower() in listing.lower():
            raise RuntimeError(f"已有 {name} 在运行，拒绝启动第二实例")

    shutil.copy2(bsp, L4D / "maps" / f"{MAP}.bsp")
    shutil.copy2(nav, L4D / "maps" / f"{MAP}.nav")
    # cfg 全部 ASCII：中文注释在 Source cfg 解析器里曾经把 bind 行打断。
    CFG.write_text(
        "// R276 temporary fixed-camera shot\n"
        f'bind F9 "{CHAIN}"\n',
        encoding="ascii",
    )
    CONSOLE.unlink(missing_ok=True)

    proc = subprocess.Popen([
        str(GAME / "left4dead2.exe"), "-game", "left4dead2",
        "-windowed", "-w", "1280", "-h", "720", "-noborder", "-novid",
        "-condebug", "-nopause", "-nocef", "-nogameoverlay",
        "+sv_cheats", "1", "+exec", CFG.name, "+map", MAP, "coop",
    ], cwd=str(GAME))

    loaded = False
    text = ""
    for _ in range(240):
        time.sleep(0.5)
        if CONSOLE.exists():
            text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
            if f"Map: {MAP}" in text and "MAZE_SPAWN_START" in text:
                loaded = True
                break
    if not loaded:
        proc.kill()
        raise RuntimeError("地图未在 120s 内加载完成")

    hwnd = 0
    for _ in range(60):
        hwnd = find_window()
        if hwnd:
            break
        time.sleep(0.3)
    if not hwnd:
        proc.kill()
        raise RuntimeError("没找到游戏窗口")

    # 先确认 bind 生效：console 里能看到 bind 列表含 F9（失败也不致命，靠 R276_F9 兜底）
    key_seen = False
    for attempt in range(3):
        if not focus(hwnd):
            time.sleep(1.0)
            continue
        # 出生流程还在跑时 setpos 会被出生点覆盖：首轮多等 8 秒。
        time.sleep(8.0 if attempt == 0 else 2.0)
        tap_f9()
        for _ in range(10):
            time.sleep(0.3)
            text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
            if text.count("R276_F9") >= attempt + 1:
                key_seen = True
                break
        if key_seen:
            break
    if not key_seen:
        proc.kill()
        raise RuntimeError("F9 未触发（console 无 R276_F9）")

    time.sleep(2.5)
    focus(hwnd)

    sys.path.insert(0, str(ROOT / "tool"))
    import r144_launch_capture as cap

    size = cap.screenshot(hwnd, out)
    text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
    shutil.copy2(CONSOLE, log_out)
    proc.kill()
    proc.wait(timeout=8)
    time.sleep(1.5)

    bad = [p for p in ("FATAL ERROR", "Engine Error", "Executable crashed",
                       "missing stringtable dictionary", "LEAK", "Unable to load")
           if p in text]
    result = {
        "tag": args.tag,
        "bsp": str(bsp),
        "bsp_bytes": bsp.stat().st_size,
        "nav_bytes": nav.stat().st_size,
        "out": str(out),
        "size": list(size) if size else [0, 0],
        "bytes": out.stat().st_size if out.exists() else 0,
        "pos_sent": POS,
        "ang_sent": ANG,
        "key_seen": key_seen,
        "f9_count": text.count("R276_F9"),
        "console_bad": bad,
        "console_copy": str(log_out),
    }
    (ROOT / "reports" / f"r276_shot_{args.tag}.json").write_text(
        json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
