# -*- coding: utf-8 -*-
"""R259：在合并后的 NAV 上显式连接三段：283↔10650、10650↔10651、10651↔10652。

文本里的连接在 nav_merge_mesh 后只有 10651↔10652 生效；
283→10650 与 10650→10651 均未通，BOT 停在 area 283。
本脚本不再依赖文本连接，三对全部用 nav_connect 重新连。
"""
from __future__ import annotations

import ctypes
import hashlib
import json
import shutil
import struct
import subprocess
import time
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
L4D = GAME / "left4dead2"
MAP = "_r257_bot_probe"
BSP = ROOT / "maps" / f"{MAP}.bsp"
NAV = ROOT / "reports" / "r259_after_merge.nav"
GAME_BSP = L4D / "maps" / f"{MAP}.bsp"
GAME_NAV = L4D / "maps" / f"{MAP}.nav"
CFG = L4D / "cfg" / "r259_connect_all.cfg"
CONSOLE = L4D / "console.log"
OUT_NAV = ROOT / "reports" / "r259_connected_all.nav"
OUT_LOG = ROOT / "reports" / "r259_connect_all_console.log"
OUT = ROOT / "reports" / "r259_connect_all_audit.json"


def sha(path: Path) -> str:
    """返回大写 SHA256。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper() if path.exists() else ""


def find_window() -> int:
    """找 Left 4 Dead 2 顶层窗口。"""
    user32 = ctypes.windll.user32
    found = []

    @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    def callback(hwnd, _):
        title = ctypes.create_unicode_buffer(256)
        user32.GetWindowTextW(hwnd, title, 256)
        if "Left 4 Dead 2" in title.value:
            found.append(hwnd)
        return True

    user32.EnumWindows(callback, 0)
    return found[0] if found else 0


def focus(hwnd: int) -> bool:
    """把游戏窗口切到前台并核对前台句柄。"""
    user32 = ctypes.windll.user32
    fg = user32.GetForegroundWindow()
    if fg == hwnd:
        return True
    target_thread = user32.GetWindowThreadProcessId(hwnd, None)
    fg_thread = user32.GetWindowThreadProcessId(fg, None)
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


def tap_key(vk: int) -> None:
    """只发一个虚拟键，不连点。"""
    user32 = ctypes.windll.user32
    user32.keybd_event(vk, 0x43, 0, 0)
    time.sleep(0.08)
    user32.keybd_event(vk, 0x43, 2, 0)


def main() -> int:
    """连接三对 NAV 面并保存。"""
    proc = None
    try:
        names = {
            line.split()[0].lower()
            for line in subprocess.run(
                ["tasklist"], capture_output=True, text=True, encoding="utf-8", errors="ignore"
            ).stdout.splitlines()
            if line.strip()
        }
        for name in ("left4dead2.exe", "vbsp.exe", "vvis.exe", "vrad.exe"):
            if name in names:
                raise RuntimeError(f"已有 {name} 在运行，拒绝启动第二实例")
        if not BSP.exists() or not NAV.exists():
            raise RuntimeError("缺少探针 BSP 或 after_merge NAV")
        shutil.copy2(BSP, GAME_BSP)
        shutil.copy2(NAV, GAME_NAV)
        CFG.write_text(
            "// R259 connect all three physical NAV pairs; one pair per key to avoid bind truncation\n"
            "sv_cheats 1\nr_drawviewmodel 0\ndirector_stop\n"
            'bind F12 "sv_cheats 1;nav_edit 1;echo R259_EDIT_ON"\n'
            'bind F11 "nav_clear_selected_set;nav_add_to_selected_set_by_id 283;'
            'nav_add_to_selected_set_by_id 10650;nav_connect;echo R259_C1"\n'
            'bind F10 "nav_clear_selected_set;nav_add_to_selected_set_by_id 10650;'
            'nav_add_to_selected_set_by_id 10651;nav_connect;echo R259_C2"\n'
            'bind F9 "nav_clear_selected_set;nav_add_to_selected_set_by_id 10651;'
            'nav_add_to_selected_set_by_id 10652;nav_connect;echo R259_C3;'
            'nav_save;echo R259_SAVE_DONE"\n',
            encoding="utf-8",
        )
        CONSOLE.unlink(missing_ok=True)

        proc = subprocess.Popen([
            str(GAME / "left4dead2.exe"), "-game", "left4dead2",
            "-windowed", "-w", "1280", "-h", "720", "-noborder", "-novid",
            "-condebug", "-nopause", "-nocef", "-nogameoverlay",
            "+exec", CFG.name, "+map", MAP, "coop",
        ], cwd=str(GAME))

        text = ""
        loaded = False
        for _ in range(300):
            time.sleep(0.5)
            if CONSOLE.exists():
                text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
                loaded = f"Map: {MAP}" in text
                if loaded:
                    break
        if not loaded:
            raise RuntimeError("探针图未载入")

        hwnd = 0
        for _ in range(60):
            hwnd = find_window()
            if hwnd:
                break
            time.sleep(0.3)
        if not hwnd:
            raise RuntimeError("没找到游戏窗口")
        if not focus(hwnd):
            raise RuntimeError("游戏窗口未能切前台，拒绝盲按键")
        time.sleep(1.0)
        tap_key(0x7B)  # F12 开启 nav_edit
        time.sleep(2.0)
        # 三对连接分三个键，避免长 bind 被控制台截断。
        tap_key(0x7A)  # F11 283 <-> 10650
        time.sleep(2.5)
        tap_key(0x79)  # F10 10650 <-> 10651
        time.sleep(2.5)
        tap_key(0x78)  # F9 10651 <-> 10652 + nav_save
        time.sleep(2.5)

        connect_done = False
        save_done = False
        for _ in range(120):
            time.sleep(0.5)
            text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
            connect_done = all(mark in text for mark in ("R259_C1", "R259_C2", "R259_C3"))
            save_done = "R259_SAVE_DONE" in text
            if connect_done and save_done:
                break

        shutil.copy2(CONSOLE, OUT_LOG)
        if GAME_NAV.exists():
            shutil.copy2(GAME_NAV, OUT_NAV)
        if proc.poll() is None:
            proc.kill()
            proc.wait(timeout=8)
        time.sleep(2.0)
        GAME_BSP.unlink(missing_ok=True)
        GAME_NAV.unlink(missing_ok=True)
        CFG.unlink(missing_ok=True)

        header = 0
        if OUT_NAV.exists():
            header = struct.unpack_from("<I", OUT_NAV.read_bytes(), 12)[0]
        lines = [line for line in text.splitlines() if line.startswith(("R259_", "Map:", "Error", "Unknown"))]
        result = {
            "round": "R259-connect-all",
            "connect_done": connect_done,
            "save_done": save_done,
            "connected_nav_bytes": OUT_NAV.stat().st_size if OUT_NAV.exists() else 0,
            "connected_nav_sha256": sha(OUT_NAV),
            "header_bsp_size": header,
            "probe_bsp_bytes": BSP.stat().st_size,
            "console_lines": lines[-16:],
            "console_log": str(OUT_LOG),
            "temp_cleaned": not GAME_BSP.exists() and not GAME_NAV.exists(),
        }
        OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if (connect_done and save_done and header == BSP.stat().st_size) else 1
    finally:
        if proc is not None and proc.poll() is None:
            proc.kill()
            try:
                proc.wait(timeout=8)
            except Exception:
                pass
        for path in (GAME_BSP, GAME_NAV, CFG):
            path.unlink(missing_ok=True)


if __name__ == "__main__":
    raise SystemExit(main())
