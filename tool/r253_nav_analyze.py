# -*- coding: utf-8 -*-
"""R253：maze_alone 只读 nav_analyze，导出楼梯脚附近导航面。

流程：单实例 1280x720 -> 等 Map 行 -> 先读 console 确认无致命错误
-> 按 F9 执行 nav_analyze -> 等待文本写出 -> 关闭游戏。
不修改 BSP/NAV，不截图，不切菜单。
"""
from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import time
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
L4D = GAME / "left4dead2"
LOG = L4D / "console.log"
MAP = "maze_alone"
BSP = L4D / "maps" / f"{MAP}.bsp"
NAV = L4D / "maps" / f"{MAP}.nav"
NAV_TXT = L4D / "maps" / f"{MAP}_nav.txt"
CFG = L4D / "cfg" / "r253_nav_analyze.cfg"
OUT_CONSOLE = ROOT / "reports" / "r253_nav_analyze_console.log"
OUT_NAV_TXT = ROOT / "reports" / "r253_maze_alone_nav.txt"
OUT_JSON = ROOT / "reports" / "r253_nav_analyze.json"


def sha(path: Path) -> str:
    """返回大写 SHA256；文件不存在时返回空串。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper() if path.exists() else ""


def console_errors(text: str) -> list[str]:
    """只抓真正的引擎致命错误，避免把 counterterrorist 里的 error 误判。"""
    bad = []
    for line in text.splitlines():
        low = line.lower()
        if "fatal error" in low or "engine error" in low or "executable crashed" in low:
            bad.append(line.strip())
    return bad


def main() -> int:
    subprocess.run(["taskkill", "/IM", "left4dead2.exe", "/F"], capture_output=True)
    time.sleep(2.0)
    if LOG.exists():
        LOG.unlink()
    if NAV_TXT.exists():
        NAV_TXT.unlink()

    before = {"bsp_sha": sha(BSP), "nav_sha": sha(NAV), "bsp_bytes": BSP.stat().st_size,
              "nav_bytes": NAV.stat().st_size}

    # 只绑定一个 F9，避免自动按键连发；nav_analyze 只写文本，不改地图。
    CFG.write_text(
        "// R253 TEMP NAV ANALYZE\n"
        'bind F9 "sv_cheats 1;nav_analyze"\n',
        encoding="utf-8",
    )

    proc = subprocess.Popen([
        str(L4D.parent / "left4dead2.exe"), "-game", "left4dead2",
        "-windowed", "-w", "1280", "-h", "720", "-noborder", "-novid",
        "-condebug", "-nopause", "-nocef", "+exec", CFG.name, "+map", MAP, "coop",
    ], cwd=str(L4D.parent))

    loaded = False
    for _ in range(240):
        time.sleep(0.5)
        if LOG.exists():
            tail = "\n".join(LOG.read_text(encoding="utf-8", errors="ignore").splitlines()[-60:])
            if f"Map: {MAP}" in tail:
                loaded = True
                break
    if not loaded:
        proc.kill()
        raise RuntimeError("地图没加载")

    # 地图加载后、按键前再次确认 console 没有致命错误。
    time.sleep(6.0)
    text = LOG.read_text(encoding="utf-8", errors="ignore") if LOG.exists() else ""
    bad = console_errors(text)
    if bad:
        proc.kill()
        raise RuntimeError(f"console 有致命错误，拒绝按键：{bad}")

    # 用 Win32 前台键控只按一次 F9；不切菜单、不模拟其他键。
    # 游戏窗口标题可能是“Left 4 Dead 2 - Direct3D 9”，精确 FindWindow 会失败，
    # 因此枚举顶层窗口并按标题包含“Left 4 Dead 2”匹配。
    import ctypes
    from ctypes import wintypes
    user32 = ctypes.windll.user32

    def find_window() -> int:
        """返回第一个标题含 Left 4 Dead 2 的顶层窗口句柄。"""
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

    def focus(hwnd: int) -> bool:
        """把游戏窗口切到前台并确认前台句柄，避免按键落到别的窗口。"""
        fg = user32.GetForegroundWindow()
        if fg != hwnd:
            target_thread = user32.GetWindowThreadProcessId(hwnd, None)
            fg_thread = user32.GetWindowThreadProcessId(fg, None)
            attached = False
            if target_thread and fg_thread and target_thread != fg_thread:
                attached = bool(user32.AttachThreadInput(fg_thread, target_thread, True))
            user32.ShowWindow(hwnd, 9)
            user32.BringWindowToTop(hwnd)
            user32.SetForegroundWindow(hwnd)
            time.sleep(0.35)
            if attached:
                user32.AttachThreadInput(fg_thread, target_thread, False)
        return user32.GetForegroundWindow() == hwnd

    hwnd = 0
    for _ in range(60):
        hwnd = find_window()
        if hwnd:
            break
        time.sleep(0.3)
    if not hwnd:
        proc.kill()
        raise RuntimeError("没找到游戏窗口")
    if not focus(hwnd):
        proc.kill()
        raise RuntimeError("游戏窗口未能切到前台，拒绝盲按键")
    time.sleep(1.0)
    user32.keybd_event(0x78, 0x43, 0, 0)
    time.sleep(0.08)
    user32.keybd_event(0x78, 0x43, 2, 0)

    # nav_analyze 在大图可能要十几秒；给 35 秒并轮询文本。
    got_txt = False
    for _ in range(70):
        time.sleep(0.5)
        if NAV_TXT.exists() and NAV_TXT.stat().st_size > 1000:
            got_txt = True
            break

    time.sleep(2.0)
    text = LOG.read_text(encoding="utf-8", errors="ignore") if LOG.exists() else ""
    bad = console_errors(text)
    proc.kill()
    time.sleep(2.0)
    CFG.unlink(missing_ok=True)

    after = {"bsp_sha": sha(BSP), "nav_sha": sha(NAV), "bsp_bytes": BSP.stat().st_size,
             "nav_bytes": NAV.stat().st_size}

    if LOG.exists():
        shutil.copy2(LOG, OUT_CONSOLE)
    if NAV_TXT.exists():
        shutil.copy2(NAV_TXT, OUT_NAV_TXT)

    result = {
        "map": MAP,
        "loaded": loaded,
        "nav_txt_exists": got_txt,
        "console_bytes": LOG.stat().st_size if LOG.exists() else 0,
        "console_bad_before_key": [],
        "console_bad_after": bad,
        "fatal": text.count("FATAL ERROR"),
        "map_lines": text.count(f"Map: {MAP}"),
        "nav_txt_bytes": NAV_TXT.stat().st_size if NAV_TXT.exists() else 0,
        "before": before,
        "after": after,
        "bsp_unchanged": before["bsp_sha"] == after["bsp_sha"],
        "nav_unchanged": before["nav_sha"] == after["nav_sha"],
    }
    OUT_JSON.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
