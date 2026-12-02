# -*- coding: utf-8 -*-
"""R266：预载候选 NAV 后只跑 nav_analyze，导出所有 NAV 面中心。

不生成 NAV、不移动玩家、不写正式 NAV。用于判定 z400 检修台顶面
到底有没有 NAV 面，弥补 BOT 实走受出生/闲置状态干扰的问题。
"""
from __future__ import annotations

import ctypes
import hashlib
import json
import shutil
import struct
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
L4D = GAME / "left4dead2"
PROBE_MAP = "_R266_bot_probe"
PROBE_BSP_SRC = ROOT / "maps" / f"{PROBE_MAP}.bsp"
PROBE_NAV_SRC = ROOT / "maps" / f"{PROBE_MAP}.nav"
GAME_BSP = L4D / "maps" / f"{PROBE_MAP}.bsp"
GAME_NAV = L4D / "maps" / f"{PROBE_MAP}.nav"
NAV_TXT = L4D / "maps" / f"{PROBE_MAP}_nav.txt"
CFG = L4D / "cfg" / "r266_nav_analyze.cfg"
CONSOLE = L4D / "console.log"
OUT_TXT = ROOT / "reports" / "r266_nav_analyze.txt"
OUT_CONSOLE = ROOT / "reports" / "r266_nav_analyze_console.log"
OUT_JSON = ROOT / "reports" / "r266_nav_analyze_audit.json"

BAD = ("FATAL ERROR", "Engine Error", "Executable crashed", "Unable to load", "Failed to load")


def sha(p: Path) -> str:
    """SHA256。"""
    return hashlib.sha256(p.read_bytes()).hexdigest().upper() if p.exists() else ""


def find_window() -> int:
    """找游戏窗口。"""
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
    """切前台并核对。"""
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


def tap(vk: int) -> None:
    """单键。"""
    u = ctypes.windll.user32
    u.keybd_event(vk, 0x43, 0, 0)
    time.sleep(0.08)
    u.keybd_event(vk, 0x43, 2, 0)


def main() -> int:
    """跑 nav_analyze；只读候选 NAV。"""
    started = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = ROOT / "reports" / f"r266_nav_analyze_backup_{started}"
    backup.mkdir(parents=True, exist_ok=True)
    proc = None
    installed = False
    restored = False

    out = subprocess.run(["tasklist"], capture_output=True, text=True, encoding="utf-8", errors="ignore").stdout
    names = {line.split()[0].lower() for line in out.splitlines() if line.strip()}
    for n in ("left4dead2.exe", "vbsp.exe", "vvis.exe", "vrad.exe"):
        if n in names:
            raise RuntimeError(f"已有 {n} 在运行")
    sky = [p for p in (L4D / "addons").glob("*.vpk") if "skyscraper" in p.name.lower()]
    if sky:
        raise RuntimeError(f"addons 有 skyscraper VPK: {sky}")
    if not PROBE_BSP_SRC.exists() or not PROBE_NAV_SRC.exists():
        raise RuntimeError("探针 BSP/NAV 缺失")

    shutil.copy2(PROBE_BSP_SRC, backup / "probe_bsp")
    shutil.copy2(PROBE_NAV_SRC, backup / "probe_nav")
    try:
        shutil.copy2(PROBE_BSP_SRC, GAME_BSP)
        nav = bytearray(PROBE_NAV_SRC.read_bytes())
        struct.pack_into("<I", nav, 12, PROBE_BSP_SRC.stat().st_size)
        GAME_NAV.write_bytes(nav)
        installed = True

        CFG.write_text(
            "// R266 nav_analyze only\n"
            'bind F9 "echo R266_ANALYZE_ONLY;sv_cheats 1;nav_edit 1;nav_analyze;nav_edit 0"\n'
            "r_drawviewmodel 0\n"
            "director_stop\n",
            encoding="utf-8",
        )
        CONSOLE.unlink(missing_ok=True)
        NAV_TXT.unlink(missing_ok=True)

        proc = subprocess.Popen([
            str(GAME / "left4dead2.exe"), "-game", "left4dead2",
            "-windowed", "-w", "1280", "-h", "720", "-noborder", "-novid",
            "-condebug", "-nopause", "-nocef", "-nogameoverlay",
            "+sv_cheats", "1", "+exec", CFG.name, "+map", PROBE_MAP, "coop",
        ], cwd=str(GAME))

        text = ""
        for _ in range(300):
            time.sleep(0.5)
            if CONSOLE.exists():
                text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
                if f"Map: {PROBE_MAP}" in text:
                    break
        else:
            raise RuntimeError("探针图未载入")

        h = 0
        for _ in range(60):
            h = find_window()
            if h:
                break
            time.sleep(0.3)
        if not h:
            raise RuntimeError("没找到窗口")
        if not focus(h):
            raise RuntimeError("窗口未切前台")
        time.sleep(1.0)
        tap(0x78)  # F9

        ok = False
        for _ in range(300):  # 最多等 150 秒
            time.sleep(0.5)
            if NAV_TXT.exists() and NAV_TXT.stat().st_size > 1000:
                ok = True
                break

        text = CONSOLE.read_text(encoding="utf-8", errors="ignore") if CONSOLE.exists() else ""
        shutil.copy2(CONSOLE, OUT_CONSOLE)
        if NAV_TXT.exists():
            shutil.copy2(NAV_TXT, OUT_TXT)
        bad = [p for p in BAD if p in text]

        # nav_analyze 结束或超时后关闭游戏。
        if proc.poll() is None:
            proc.kill()
            proc.wait(timeout=8)
        time.sleep(2.0)
        GAME_BSP.unlink(missing_ok=True)
        GAME_NAV.unlink(missing_ok=True)
        CFG.unlink(missing_ok=True)
        restored = True

        result = {
            "round": "R266-nav-analyze",
            "nav_txt_ok": ok,
            "nav_txt_bytes": OUT_TXT.stat().st_size if OUT_TXT.exists() else 0,
            "console_bad": bad,
            "probe_nav_bytes": PROBE_NAV_SRC.stat().st_size,
            "probe_nav_sha256": sha(PROBE_NAV_SRC),
            "game_nav_temp_cleaned": not GAME_NAV.exists(),
            "backup_dir": str(backup),
        }
        OUT_JSON.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if ok else 1

    finally:
        if proc is not None and proc.poll() is None:
            proc.kill()
            try:
                proc.wait(timeout=8)
            except Exception:
                pass
        if installed and not restored:
            try:
                GAME_BSP.unlink(missing_ok=True)
                GAME_NAV.unlink(missing_ok=True)
                CFG.unlink(missing_ok=True)
            except Exception as e:
                print("RESTORE_FAILED", e, file=sys.stderr)


if __name__ == "__main__":
    raise SystemExit(main())
