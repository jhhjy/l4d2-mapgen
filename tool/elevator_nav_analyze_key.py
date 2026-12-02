# -*- coding: utf-8 -*-
"""电梯 NAV 按键分析：cfg 绑定 F9 -> 加载地图 -> 安全检查 -> 按 F9 -> 等 analyze 完成 -> nav_save。
只对 elevator_test4 使用；不改 VMF/BSP。
"""
from __future__ import annotations

import ctypes
import json
import shutil
import subprocess
import time
from ctypes import wintypes
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
L4D = GAME / "left4dead2"
MAP = "elevator_test4"
CONSOLE = L4D / "console.log"
CFG = L4D / "cfg" / "elevator_nav_f9.cfg"
NAV = L4D / "maps" / f"{MAP}.nav"
NAV_COPY = ROOT / "maps" / f"{MAP}.nav"
OUT_LOG = ROOT / "reports" / "elevator_nav_f9_console.log"
OUT_JSON = ROOT / "reports" / "elevator_nav_f9.json"


def task_has(name: str) -> bool:
    out = subprocess.run(["tasklist"], capture_output=True, text=True, encoding="utf-8", errors="ignore").stdout.lower()
    return name.lower() in out


def sha(path: Path) -> str:
    import hashlib
    return hashlib.sha256(path.read_bytes()).hexdigest().upper() if path.exists() else ""


def main() -> int:
    proc = None
    try:
        if any(task_has(n) for n in ("left4dead2.exe", "vbsp.exe", "vvis.exe", "vrad.exe")):
            raise RuntimeError("已有游戏/编译进程")
        CONSOLE.unlink(missing_ok=True)
        CFG.write_text(
            "// elevator NAV F9 analyze\n"
            'bind F9 \"sv_cheats 1;nav_edit 1;echo F9_EDIT_ON;nav_analyze;echo F9_ANALYZE_END;nav_save\"\n',
            encoding="utf-8",
        )
        before = {"nav_bytes": NAV.stat().st_size if NAV.exists() else 0, "nav_sha": sha(NAV)}
        proc = subprocess.Popen([
            str(GAME / "left4dead2.exe"), "-game", "left4dead2",
            "-windowed", "-w", "1280", "-h", "720", "-noborder",
            "-novid", "-condebug", "-nopause", "-nocef", "-nogameoverlay",
            "+exec", CFG.name, "+map", MAP, "coop",
        ], cwd=str(GAME))
        text = ""
        loaded = False
        for _ in range(240):
            time.sleep(0.5)
            if CONSOLE.exists():
                text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
                if f"Map: {MAP}" in text:
                    loaded = True
                    break
        if not loaded:
            raise RuntimeError("地图没加载")
        # 按键前必须确认 console 无致命错误；否则拒绝键控（用户硬约束）。
        time.sleep(4.0)
        text = CONSOLE.read_text(encoding="utf-8", errors="ignore") if CONSOLE.exists() else ""
        errors = [ln.strip() for ln in text.splitlines()
                  if any(k in ln.lower() for k in ("fatal error", "engine error", "executable crashed"))]
        if errors:
            raise RuntimeError("console 有致命错误，拒绝按键：" + "; ".join(errors[-5:]))

        user32 = ctypes.windll.user32

        def find_window() -> int:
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
            raise RuntimeError("没找到游戏窗口")
        if not focus(hwnd):
            raise RuntimeError("游戏窗口未能切到前台，拒绝盲按键")
        time.sleep(1.0)
        user32.keybd_event(0x78, 0x43, 0, 0)
        time.sleep(0.08)
        user32.keybd_event(0x78, 0x43, 2, 0)

        done = False
        for _ in range(180):
            time.sleep(0.5)
            if CONSOLE.exists():
                text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
                if "F9_ANALYZE_END" in text:
                    done = True
                    break
        if not done:
            raise RuntimeError("F9 analyze 未完成")
        # 等 nav_save 落盘
        time.sleep(3.0)
        if proc is not None and proc.poll() is None:
            proc.kill()
            proc.wait(timeout=8)
        time.sleep(1.0)
        CFG.unlink(missing_ok=True)
        after = {"nav_bytes": NAV.stat().st_size if NAV.exists() else 0, "nav_sha": sha(NAV)}
        if NAV.exists():
            shutil.copy2(NAV, NAV_COPY)
        if CONSOLE.exists():
            shutil.copy2(CONSOLE, OUT_LOG)
        res = {
            "done": done,
            "loaded": loaded,
            "errors_before_key": errors,
            "before": before,
            "after": after,
            "game_process_cleaned": not task_has("left4dead2.exe"),
            "console_lines": [ln.strip() for ln in text.splitlines()
                              if any(k in ln for k in ("F9_", "Finding hiding", "Finding encounter", "Navigation map", "nav_analyze", "ELEV_"))][-60:],
            "console_log": str(OUT_LOG),
            "nav_copy": str(NAV_COPY),
        }
        OUT_JSON.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0 if done else 1
    finally:
        if proc is not None and proc.poll() is None:
            proc.kill()
            try:
                proc.wait(timeout=8)
            except Exception:
                pass
        CFG.unlink(missing_ok=True)


if __name__ == "__main__":
    raise SystemExit(main())
