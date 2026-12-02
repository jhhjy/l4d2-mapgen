# -*- coding: utf-8 -*-
"""R266 中央台阶 NAV 只读查询：加载现有探针 BSP/NAV，不执行 nav_generate，不碰正式文件。"""
from __future__ import annotations

import json
import shutil
import subprocess
import time
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
L4D = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
GAME = L4D
PROBE_MAP = "_R266_bot_probe"
PROBE_BSP_SRC = ROOT / "maps" / f"{PROBE_MAP}.bsp"
PROBE_NAV_SRC = ROOT / "maps" / f"{PROBE_MAP}.nav"
GAME_BSP = L4D / "left4dead2" / "maps" / f"{PROBE_MAP}.bsp"
GAME_NAV = L4D / "left4dead2" / "maps" / f"{PROBE_MAP}.nav"
NUT_SRC = ROOT / "tool" / "r266_bot_probe.nut"
NUT_DST = L4D / "left4dead2" / "scripts" / "vscripts" / "r266_bot_probe.nut"
CONSOLE = L4D / "left4dead2" / "console.log"
OUT_CONSOLE = ROOT / "reports" / "R266_center_nav_query_console.log"
OUT_JSON = ROOT / "reports" / "R266_center_nav_query.json"


def main() -> int:
    # 只允许在探针文件齐全时运行，避免误碰正式 maze_c2。
    if not PROBE_BSP_SRC.exists() or not PROBE_NAV_SRC.exists() or not NUT_SRC.exists():
        raise SystemExit("缺少探针 BSP/NAV/NUT")
    if GAME_BSP.exists() or GAME_NAV.exists() or NUT_DST.exists():
        raise SystemExit("游戏目录已有同名探针文件，先确认残留再运行")

    proc = None
    installed = False
    try:
        # 安装探针副本；正式 BSP/NAV 不受影响。
        shutil.copy2(PROBE_BSP_SRC, GAME_BSP)
        shutil.copy2(PROBE_NAV_SRC, GAME_NAV)
        shutil.copy2(NUT_SRC, NUT_DST)
        installed = True
        CONSOLE.unlink(missing_ok=True)

        proc = subprocess.Popen(
            [
                str(GAME / "left4dead2.exe"), "-game", "left4dead2",
                "-windowed", "-w", "1280", "-h", "720", "-noborder", "-novid",
                "-condebug", "-nopause", "-nocef", "-nogameoverlay",
                "+sv_cheats", "1", "+map", PROBE_MAP, "coop",
            ],
            cwd=str(GAME),
        )

        text = ""
        deadline = time.time() + 70.0
        while time.time() < deadline:
            time.sleep(0.5)
            if CONSOLE.exists():
                text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
                if "R266_NAVPATH_NEAR tag=c_step4_to_deck" in text:
                    break

        if CONSOLE.exists():
            shutil.copy2(CONSOLE, OUT_CONSOLE)
        lines = [
            ln.strip() for ln in text.splitlines()
            if ln.startswith(("R266_NAVAREA_NEAR", "R266_NAVPATH_NEAR", "R266_NAVCOUNT", "R266_NAV_READY"))
        ]
        result = {
            "round": "R266-nav-query",
            "ok": any("tag=c_step4_to_deck" in ln for ln in lines),
            "lines": lines,
            "console_bad": [],
            "probe_bsp_bytes": PROBE_BSP_SRC.stat().st_size,
            "probe_nav_bytes": PROBE_NAV_SRC.stat().st_size,
        }
        OUT_JSON.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if result["ok"] else 1

    finally:
        if proc is not None and proc.poll() is None:
            proc.kill()
            try:
                proc.wait(timeout=8)
            except Exception:
                pass
        time.sleep(1.0)
        if installed:
            # 清理探针临时文件；正式 map 文件不在此列。
            GAME_BSP.unlink(missing_ok=True)
            GAME_NAV.unlink(missing_ok=True)
            NUT_DST.unlink(missing_ok=True)


if __name__ == "__main__":
    raise SystemExit(main())
