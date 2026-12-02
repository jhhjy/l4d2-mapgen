# -*- coding: utf-8 -*-
"""R277：只读 NAV 查询跑一次（不起 BOT、不动正式 NAV）。

把 r277_navprobe.nut 以探针 BSP 引用的脚本名安装进游戏，加载 _R277_bot_probe，
等 R277Q_DONE 后关游戏并把 console 拷到 reports。
"""
from __future__ import annotations

import json
import shutil
import subprocess
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
L4D = GAME / "left4dead2"
PROBE_MAP = "_R277_bot_probe"
GAME_BSP = L4D / "maps" / f"{PROBE_MAP}.bsp"
GAME_NAV = L4D / "maps" / f"{PROBE_MAP}.nav"
NUT_SRC = ROOT / "tool" / "r277_navprobe.nut"
NUT_DST = L4D / "scripts" / "vscripts" / "r277_bot_probe.nut"
CFG = L4D / "cfg" / "r277_navquery.cfg"
CONSOLE = L4D / "console.log"
OUT_CONSOLE = ROOT / "reports" / "R277_navquery_console.log"
OUT_JSON = ROOT / "reports" / "R277_navquery.json"


def main() -> int:
    """安装探针、启动单实例、等待查询完成。"""
    started = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = Path(r"D:\L4D2_Work") / f"R277_navquery_{started}"
    backup.mkdir(parents=True, exist_ok=True)

    for name in ("left4dead2.exe", "vbsp.exe", "vvis.exe", "vrad.exe"):
        out = subprocess.run(["tasklist", "/FI", f"IMAGENAME eq {name}"], capture_output=True, text=True,
                             encoding="utf-8", errors="ignore").stdout
        if name.lower() in out.lower():
            raise RuntimeError(f"已有 {name} 在运行")

    if not (ROOT / "maps" / f"{PROBE_MAP}.bsp").exists():
        raise RuntimeError("探针 BSP 不存在")
    if GAME_BSP.exists():
        GAME_BSP.unlink()
    if GAME_NAV.exists():
        GAME_NAV.unlink()

    shutil.copy2(ROOT / "maps" / f"{PROBE_MAP}.bsp", GAME_BSP)
    shutil.copy2(ROOT / "maps" / f"{PROBE_MAP}.nav", GAME_NAV)
    shutil.copy2(NUT_SRC, NUT_DST)
    CFG.write_text("cl_showpos 1\nr_drawviewmodel 0\n", encoding="utf-8")
    if CONSOLE.exists():
        shutil.copy2(CONSOLE, backup / "console_pre.log")
        CONSOLE.unlink()

    proc = subprocess.Popen([
        str(GAME / "left4dead2.exe"), "-game", "left4dead2",
        "-windowed", "-w", "1280", "-h", "720", "-noborder", "-novid",
        "-condebug", "-nopause", "-nocef", "-nogameoverlay",
        "+sv_cheats", "1", "+maxplayers", "4", "+exec", CFG.name, "+map", PROBE_MAP, "coop",
    ], cwd=str(GAME))

    text = ""
    done = False
    for _ in range(240):
        time.sleep(0.5)
        if CONSOLE.exists():
            text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
            if "R277Q_DONE" in text:
                done = True
                break

    proc.kill()
    proc.wait(timeout=8)
    time.sleep(2)
    if CONSOLE.exists():
        shutil.copy2(CONSOLE, OUT_CONSOLE)

    lines = [ln.strip() for ln in text.splitlines() if ln.strip().startswith("R277Q_")]
    result = {
        "round": "R277",
        "mode": "readonly_nav_query",
        "done": done,
        "console": str(OUT_CONSOLE),
        "lines": lines,
        "backup": str(backup),
    }
    OUT_JSON.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if done else 1


if __name__ == "__main__":
    raise SystemExit(main())
