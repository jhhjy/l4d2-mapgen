# -*- coding: utf-8 -*-
"""R264：正式 skyscraper_c2 载入 smoke + 检修口灯光实拍。

先读旧 console.log 确认无致命报错，再启动单实例；地图载入后、
按键 F8 前再次检查 console，无 fatal 才 setpos 到洞口中心拍照。
"""
from __future__ import annotations

import ctypes
import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
L4D = GAME / "left4dead2"
MAP = "skyscraper_c2"
CONSOLE = L4D / "console.log"
CFG = L4D / "cfg" / "r264_formal_smoke.cfg"
OUT_PNG = ROOT / "reports" / "r264_skyscraper_c2_formal_smoke.png"
OUT_DOOR = ROOT / "reports" / "r264_skyscraper_c2_door_visual.png"
OUT_LOG = ROOT / "reports" / "r264_skyscraper_c2_formal_smoke.log"
OUT = ROOT / "reports" / "r264_formal_smoke.json"
BAD = (
    "FATAL ERROR",
    "Engine Error",
    "Executable crashed",
    "Unable to load",
    "Failed to load",
    "not precached",
    "missing stringtable dictionary",
)


def sha(path: Path) -> str:
    """大写 SHA256。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper() if path.exists() else ""


def find_window() -> int:
    """找 Left 4 Dead 2 窗口。"""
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
    """切前台并核对。"""
    user32 = ctypes.windll.user32
    user32.ShowWindow(hwnd, 9)
    user32.BringWindowToTop(hwnd)
    user32.SetForegroundWindow(hwnd)
    time.sleep(0.4)
    return user32.GetForegroundWindow() == hwnd


def tap(vk: int) -> None:
    """单键。"""
    user32 = ctypes.windll.user32
    user32.keybd_event(vk, 0x43, 0, 0)
    time.sleep(0.08)
    user32.keybd_event(vk, 0x43, 2, 0)


def main() -> int:
    """正式 smoke + 洞口实拍。"""
    proc = None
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

        CFG.write_text(
            "// R264 formal smoke + service light camera\n"
            "sv_cheats 1\nr_drawviewmodel 0\ndirector_stop\n"
            'bind F8 "setpos -2895 -280 380;setang 0 270 0;echo R264_DOOR_CAM"\n',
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
            raise RuntimeError("正式图未载入")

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
        time.sleep(8.0)

        # 键控前强制复查 console；有致命错误立即中止，不盲按 F8。
        text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
        bad_before_key = [p for p in BAD if p in text]
        if bad_before_key:
            raise RuntimeError(f"按键前 console 有致命报错: {bad_before_key}")

        sys.path.insert(0, str(ROOT / "tool"))
        import r144_launch_capture as cap
        size_default = cap.screenshot(hwnd, OUT_PNG)

        tap(0x77)  # F8：洞口中心，朝西看洞内灯光
        time.sleep(3.5)
        size_door = cap.screenshot(hwnd, OUT_DOOR)

        text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
        OUT_LOG.write_text(text, encoding="utf-8", errors="ignore")
        bad = [p for p in BAD if p in text]
        if proc.poll() is None:
            proc.kill()
            proc.wait(timeout=8)
        time.sleep(2.0)
        CFG.unlink(missing_ok=True)

        game_nav = L4D / "maps" / f"{MAP}.nav"
        game_bsp = L4D / "maps" / f"{MAP}.bsp"
        res = {
            "round": "R264-formal-smoke",
            "map": MAP,
            "pre_console_fatal": pre_fatal,
            "loaded": f"Map: {MAP}" in text,
            "door_cam_seen": "R264_DOOR_CAM" in text,
            "bad_before_key": bad_before_key,
            "bad": bad,
            "screenshot": str(OUT_PNG),
            "screenshot_size": list(size_default),
            "screenshot_bytes": OUT_PNG.stat().st_size if OUT_PNG.exists() else 0,
            "screenshot_sha256": sha(OUT_PNG),
            "door_screenshot": str(OUT_DOOR),
            "door_screenshot_size": list(size_door),
            "door_screenshot_bytes": OUT_DOOR.stat().st_size if OUT_DOOR.exists() else 0,
            "door_screenshot_sha256": sha(OUT_DOOR),
            "formal_bsp_bytes": game_bsp.stat().st_size,
            "formal_bsp_sha256": sha(game_bsp),
            "formal_nav_bytes": game_nav.stat().st_size,
            "formal_nav_sha256": sha(game_nav),
            "formal_nav_header": int.from_bytes(game_nav.read_bytes()[12:16], "little"),
            "temp_cleaned": not CFG.exists(),
        }
        OUT.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0 if (not bad and res["loaded"]) else 1
    finally:
        if proc is not None and proc.poll() is None:
            proc.kill()
            try:
                proc.wait(timeout=8)
            except Exception:
                pass


if __name__ == "__main__":
    raise SystemExit(main())
