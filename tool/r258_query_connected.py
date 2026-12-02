# -*- coding: utf-8 -*-
"""R258：加载已连接的 NAV，查询 area 283→10650→台面 的整条 BOT 路径。"""
from __future__ import annotations

import ctypes
import hashlib
import json
import shutil
import subprocess
import time
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
L4D = GAME / "left4dead2"
MAP = "_r257_bot_probe"
BSP = Path(r"D:\L4D2_Work\r257_temp_archive_20261201-185546\_r257_bot_probe.bsp")
NAV = ROOT / "reports" / "r258_connected.nav"
GAME_BSP = L4D / "maps" / f"{MAP}.bsp"
GAME_NAV = L4D / "maps" / f"{MAP}.nav"
CFG = L4D / "cfg" / "r258_query_connected.cfg"
CONSOLE = L4D / "console.log"
NUT_SRC = ROOT / "tool" / "r258_manual_nav_query.nut"
NUT = L4D / "scripts" / "vscripts" / "r257_bot_probe.nut"
OUT_LOG = ROOT / "reports" / "r258_query_connected_console.log"
OUT = ROOT / "reports" / "r258_query_connected_audit.json"


def sha(p: Path) -> str:
    """SHA256。"""
    return hashlib.sha256(p.read_bytes()).hexdigest().upper() if p.exists() else ""


def find_window() -> int:
    """找窗口。"""
    u = ctypes.windll.user32
    found = []

    @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    def cb(h, _):
        title = ctypes.create_unicode_buffer(256)
        u.GetWindowTextW(h, title, 256)
        if "Left 4 Dead 2" in title.value:
            found.append(h)
        return True

    u.EnumWindows(cb, 0)
    return found[0] if found else 0


def focus(h: int) -> bool:
    """切前台。"""
    u = ctypes.windll.user32
    if u.GetForegroundWindow() == h:
        return True
    fg = u.GetForegroundWindow()
    t1 = u.GetWindowThreadProcessId(h, None)
    t2 = u.GetWindowThreadProcessId(fg, None)
    at = False
    if t1 and t2 and t1 != t2:
        at = bool(u.AttachThreadInput(t2, t1, True))
    u.ShowWindow(h, 9)
    u.BringWindowToTop(h)
    u.SetForegroundWindow(h)
    time.sleep(0.4)
    if at:
        u.AttachThreadInput(t2, t1, False)
    return u.GetForegroundWindow() == h


def main() -> int:
    """查询连接后路径。"""
    proc = None
    try:
        out = subprocess.run(["tasklist"], capture_output=True, text=True, encoding="utf-8", errors="ignore").stdout
        names = {line.split()[0].lower() for line in out.splitlines() if line.strip()}
        for n in ("left4dead2.exe", "vbsp.exe", "vvis.exe", "vrad.exe"):
            if n in names:
                raise RuntimeError(f"已有 {n} 在运行")
        if not BSP.exists() or not NAV.exists():
            raise RuntimeError("缺少 BSP 或 connected NAV")
        shutil.copy2(BSP, GAME_BSP)
        shutil.copy2(NAV, GAME_NAV)
        shutil.copy2(NUT_SRC, NUT)
        CFG.write_text("// R258 query connected\nr_drawviewmodel 0\ndirector_stop\n", encoding="utf-8")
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
                if "R258_DONE" in text:
                    break
        else:
            raise RuntimeError("查询未完成")
        shutil.copy2(CONSOLE, OUT_LOG)
        if proc.poll() is None:
            proc.kill()
            proc.wait(timeout=8)
        time.sleep(2.0)
        GAME_BSP.unlink(missing_ok=True)
        GAME_NAV.unlink(missing_ok=True)
        NUT.unlink(missing_ok=True)
        CFG.unlink(missing_ok=True)

        lines = [line for line in text.splitlines() if line.startswith(("R258_", "Map:"))]
        result = {
            "round": "R258-query-connected",
            "nav_sha256": sha(NAV),
            "query_lines": lines[-30:],
            "console_log": str(OUT_LOG),
            "temp_cleaned": not GAME_BSP.exists() and not GAME_NAV.exists(),
        }
        OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    finally:
        if proc is not None and proc.poll() is None:
            proc.kill()
            try:
                proc.wait(timeout=8)
            except Exception:
                pass


if __name__ == "__main__":
    raise SystemExit(main())
