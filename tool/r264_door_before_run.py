# -*- coding: utf-8 -*-
"""R264：用 VScript 自动相机探针拍检修口灯光，不依赖键控。

探针 BSP 是正式 BSP 的临时副本，只多一个 logic_script；
加载后 Think 自动设机位，6 秒后截图，然后杀进程并删除临时文件。
"""
from __future__ import annotations

import ctypes
import hashlib
import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
L4D = GAME / "left4dead2"
MAP = "_r264_door_before"
BSP = ROOT / "maps" / f"{MAP}.bsp"
GAME_BSP = L4D / "maps" / f"{MAP}.bsp"
NUT = ROOT / "tool" / "r264_door_cam.nut"
NUT_DST = L4D / "scripts" / "vscripts" / "r264_door_cam.nut"
CFG = L4D / "cfg" / "r264_door_before.cfg"
CONSOLE = L4D / "console.log"
OUT = ROOT / "reports" / "r264_skyscraper_c2_door_before.png"
OUT_LOG = ROOT / "reports" / "r264_door_before_console.log"
OUT_JSON = ROOT / "reports" / "r264_door_before.json"
BAD = ("FATAL ERROR", "Engine Error", "Executable crashed", "Unable to load", "Failed to load", "not precached")


def sha(path: Path) -> str:
    """大写 SHA256。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper() if path.exists() else ""


def find_window() -> int:
    """找游戏窗口。"""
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
    """用 AttachThreadInput 抢前台，失败返回 False，不盲操作。"""
    user32 = ctypes.windll.user32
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


def main() -> int:
    """启动相机探针并截图。"""
    proc = None
    installed = False
    restored = False
    pre_fatal = 0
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
                raise RuntimeError(f"已有 {name} 在运行")

        if CONSOLE.exists():
            pre_text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
            pre_fatal = pre_text.count("FATAL ERROR")

        shutil.copy2(BSP, GAME_BSP)
        shutil.copy2(NUT, NUT_DST)
        installed = True
        CFG.write_text(
            "// R264 door camera probe\nr_drawviewmodel 0\ndirector_stop\n",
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
        for _ in range(300):
            time.sleep(0.5)
            if CONSOLE.exists():
                text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
                if f"Map: {MAP}" in text:
                    break
        else:
            raise RuntimeError("相机探针未载入")

        hwnd = 0
        for _ in range(60):
            hwnd = find_window()
            if hwnd:
                break
            time.sleep(0.3)
        if not hwnd:
            raise RuntimeError("没找到游戏窗口")
        if not focus(hwnd):
            raise RuntimeError("游戏窗口未切前台")
        time.sleep(6.0)

        sys.path.insert(0, str(ROOT / "tool"))
        import r144_launch_capture as cap
        size = cap.screenshot(hwnd, OUT)

        text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
        OUT_LOG.write_text(text, encoding="utf-8", errors="ignore")
        bad = [p for p in BAD if p in text]
        if proc.poll() is None:
            proc.kill()
            proc.wait(timeout=8)
        time.sleep(2.0)
        GAME_BSP.unlink(missing_ok=True)
        NUT_DST.unlink(missing_ok=True)
        CFG.unlink(missing_ok=True)
        restored = True

        res = {
            "round": "R264-door-before",
            "map": MAP,
            "pre_console_fatal": pre_fatal,
            "loaded": f"Map: {MAP}" in text,
            "script_load": "R264_DOOR_CAM_LOAD" in text,
            "think_start": "R264_DOOR_CAM_THINK" in text,
            "cam_pos": "R264_CAM_POS" in text,
            "bad": bad,
            "screenshot": str(OUT),
            "screenshot_size": list(size),
            "screenshot_bytes": OUT.stat().st_size if OUT.exists() else 0,
            "screenshot_sha256": sha(OUT),
            "probe_bsp_bytes": BSP.stat().st_size,
            "probe_bsp_sha256": sha(BSP),
            "formal_bsp_sha256": sha(ROOT / "maps" / "campaign" / "skyscraper_c2.bsp"),
            "console_log": str(OUT_LOG),
            "temp_cleaned": not GAME_BSP.exists() and not NUT_DST.exists() and not CFG.exists(),
        }
        OUT_JSON.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0 if res["loaded"] and res["script_load"] and not bad else 1
    finally:
        if proc is not None and proc.poll() is None:
            proc.kill()
            try:
                proc.wait(timeout=8)
            except Exception:
                pass
        if installed and not restored:
            for path in (GAME_BSP, NUT_DST, CFG):
                try:
                    path.unlink(missing_ok=True)
                except Exception:
                    pass


if __name__ == "__main__":
    raise SystemExit(main())

