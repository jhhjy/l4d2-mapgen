# -*- coding: utf-8 -*-
"""R257 三级踏步：只负责 nav_generate，等待完成后单独 nav_save。

之前把 nav_generate;nav_save 绑在同一键，nav_save 会立刻保存 42 字节空壳；
本脚本 F12 只生成，等 60 秒再按 F11 保存最终 NAV。
"""
from __future__ import annotations

import ctypes
import hashlib
import json
import shutil
import subprocess
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
L4D = GAME / "left4dead2"
MAP = "_r257_worlddeck_probe"
BSP = ROOT / "maps" / "campaign" / f"{MAP}.bsp"
GAME_BSP = L4D / "maps" / f"{MAP}.bsp"
GAME_NAV = L4D / "maps" / f"{MAP}.nav"
CFG = L4D / "cfg" / "r257_stair_navgen.cfg"
CONSOLE = L4D / "console.log"
OUT_JSON = ROOT / "reports" / "r257_worlddeck_navgen_audit.json"
OUT_LOG = ROOT / "reports" / "r257_worlddeck_navgen_console.log"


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
    """生成并保存。"""
    started = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = ROOT / "reports" / f"r257_worlddeck_navgen_backup_{started}"
    backup.mkdir(parents=True, exist_ok=True)
    proc = None
    try:
        task = subprocess.run(["tasklist"], capture_output=True, text=True, encoding="utf-8", errors="ignore").stdout
        names = {line.split()[0].lower() for line in task.splitlines() if line.strip()}
        for n in ("left4dead2.exe", "vbsp.exe", "vvis.exe", "vrad.exe"):
            if n in names:
                raise RuntimeError(f"已有 {n} 在运行")
        shutil.copy2(BSP, backup / "probe_bsp")
        shutil.copy2(BSP, GAME_BSP)
        CFG.write_text(
            "// R257 stair probe nav generate only\n"
            'bind F12 "echo R257_STAIR_GEN;nav_generate"\n'
            'bind F11 "echo R257_STAIR_SAVE;nav_save"\n'
            "sv_cheats 1\nr_drawviewmodel 0\ndirector_stop\n",
            encoding="utf-8",
        )
        CONSOLE.unlink(missing_ok=True)
        GAME_NAV.unlink(missing_ok=True)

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
                if f"Map: {MAP}" in text and "R257_STAIR" not in text:
                    break
        else:
            raise RuntimeError("探针图未启动")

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
        time.sleep(0.8)
        tap(0x7B)  # F12 nav_generate

        # 等异步生成完成；nav_generate 30MB 级图约 33 秒，留 60 秒余量。
        time.sleep(60.0)
        tap(0x7A)  # F11 nav_save（生成完成后再保存）
        time.sleep(8.0)
        # 再保存一次，防止第一次仍抢在收尾前。
        tap(0x7A)
        time.sleep(5.0)

        shutil.copy2(CONSOLE, OUT_LOG)
        if GAME_NAV.exists():
            shutil.copy2(GAME_NAV, backup / "generated_nav")
        nav_bytes = (backup / "generated_nav").stat().st_size if (backup / "generated_nav").exists() else 0
        nav_sha = sha(backup / "generated_nav")
        if proc.poll() is None:
            proc.kill()
            proc.wait(timeout=8)
        time.sleep(2.0)
        GAME_BSP.unlink(missing_ok=True)
        GAME_NAV.unlink(missing_ok=True)
        CFG.unlink(missing_ok=True)

        text = OUT_LOG.read_text(encoding="utf-8", errors="ignore")
        lines = [line for line in text.splitlines() if "R257_STAIR" in line or "Navigation map" in line or "Custom game-specific" in line]
        result = {
            "round": "R257-stair-navgen",
            "map": MAP,
            "generated_nav_bytes": nav_bytes,
            "generated_nav_sha256": nav_sha,
            "key_lines": lines[-12:],
            "console_log": str(OUT_LOG),
            "temp_cleaned": not GAME_NAV.exists() and not GAME_BSP.exists(),
            "backup_dir": str(backup),
        }
        OUT_JSON.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0

    finally:
        if proc is not None and proc.poll() is None:
            proc.kill()
            try:
                proc.wait(timeout=8)
            except Exception:
                pass
            try:
                GAME_BSP.unlink(missing_ok=True)
                GAME_NAV.unlink(missing_ok=True)
                CFG.unlink(missing_ok=True)
            except Exception as e:
                print("RESTORE_FAILED", e)


if __name__ == "__main__":
    raise SystemExit(main())

