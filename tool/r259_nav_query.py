# -*- coding: utf-8 -*-
"""R259：只读查询 3 面 NAV 的 area 与两段路径，不移动玩家。

用于定位 BOT 为什么停在 area 283：是 connector 面没生成，
还是 ground→connector / connector→step 没连上。
"""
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
BSP = ROOT / "maps" / f"{MAP}.bsp"
NAV = ROOT / "reports" / "r259_connected.nav"
NUT_SRC = ROOT / "tool" / "r259_nav_query.nut"
GAME_BSP = L4D / "maps" / f"{MAP}.bsp"
GAME_NAV = L4D / "maps" / f"{MAP}.nav"
NUT_DST = L4D / "scripts" / "vscripts" / "r257_bot_probe.nut"
CONSOLE = L4D / "console.log"
OUT_LOG = ROOT / "reports" / "r259_nav_query_console.log"
OUT = ROOT / "reports" / "r259_nav_query.json"


def sha(path: Path) -> str:
    """返回大写 SHA256。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper() if path.exists() else ""


def main() -> int:
    """启动一次只读查询。"""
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
        for path in (BSP, NAV, NUT_SRC):
            if not path.exists():
                raise RuntimeError(f"缺少 {path}")

        shutil.copy2(BSP, GAME_BSP)
        shutil.copy2(NAV, GAME_NAV)
        shutil.copy2(NUT_SRC, NUT_DST)
        CONSOLE.unlink(missing_ok=True)
        proc = subprocess.Popen([
            str(GAME / "left4dead2.exe"), "-game", "left4dead2",
            "-windowed", "-w", "1280", "-h", "720", "-noborder", "-novid",
            "-condebug", "-nopause", "-nocef", "-nogameoverlay",
            "+map", MAP, "coop",
        ], cwd=str(GAME))

        text = ""
        done = False
        for _ in range(120):
            time.sleep(0.5)
            if CONSOLE.exists():
                text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
                done = "R259Q_DONE" in text
                if done:
                    break
        shutil.copy2(CONSOLE, OUT_LOG)
        if proc.poll() is None:
            proc.kill()
            proc.wait(timeout=8)
        time.sleep(2.0)
        GAME_BSP.unlink(missing_ok=True)
        GAME_NAV.unlink(missing_ok=True)
        NUT_DST.unlink(missing_ok=True)

        lines = [line for line in text.splitlines() if line.startswith("R259Q_")]
        result = {
            "round": "R259-nav-query",
            "done": done,
            "nav_bytes": NAV.stat().st_size,
            "nav_sha256": sha(NAV),
            "query_lines": lines[-20:],
            "console_log": str(OUT_LOG),
            "temp_cleaned": not GAME_BSP.exists() and not GAME_NAV.exists(),
        }
        OUT.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if done else 1
    finally:
        if proc is not None and proc.poll() is None:
            proc.kill()
            try:
                proc.wait(timeout=8)
            except Exception:
                pass
        for path in (GAME_BSP, GAME_NAV, NUT_DST):
            path.unlink(missing_ok=True)


if __name__ == "__main__":
    raise SystemExit(main())
