# -*- coding: utf-8 -*-
"""R257：预载候选 NAV，读取 GetNearestNavArea 的台面/踏步查询结果。"""
from __future__ import annotations

import hashlib
import json
import shutil
import struct
import subprocess
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
L4D = GAME / "left4dead2"
PROBE_MAP = "_r257_worlddeck_probe"
BSP = ROOT / "maps" / f"{PROBE_MAP}.bsp"
NAV = ROOT / "maps" / f"{PROBE_MAP}.nav"
GAME_BSP = L4D / "maps" / f"{PROBE_MAP}.bsp"
GAME_NAV = L4D / "maps" / f"{PROBE_MAP}.nav"
CFG = L4D / "cfg" / "r257_nav_nearest.cfg"
CONSOLE = L4D / "console.log"
NUT = L4D / "scripts" / "vscripts" / "r257_bot_probe.nut"
OUT = ROOT / "reports" / "r257_worlddeck_nav_nearest_audit.json"
OUT_LOG = ROOT / "reports" / "r257_worlddeck_nav_nearest_console.log"


def sha(p: Path) -> str:
    """SHA256。"""
    return hashlib.sha256(p.read_bytes()).hexdigest().upper() if p.exists() else ""


def main() -> int:
    """启动探针图并收集查询日志；只读候选 NAV。"""
    started = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = ROOT / "reports" / f"r257_worlddeck_nav_nearest_backup_{started}"
    backup.mkdir(parents=True, exist_ok=True)
    proc = None
    try:
        out = subprocess.run(["tasklist"], capture_output=True, text=True, encoding="utf-8", errors="ignore").stdout
        names = {line.split()[0].lower() for line in out.splitlines() if line.strip()}
        for n in ("left4dead2.exe", "vbsp.exe", "vvis.exe", "vrad.exe"):
            if n in names:
                raise RuntimeError(f"已有 {n} 在运行")
        shutil.copy2(BSP, backup / "probe_bsp")
        shutil.copy2(NAV, backup / "probe_nav")

        shutil.copy2(BSP, GAME_BSP)
        data = bytearray(NAV.read_bytes())
        struct.pack_into("<I", data, 12, BSP.stat().st_size)
        GAME_NAV.write_bytes(data)
        shutil.copy2(ROOT / "tool" / "r257_nav_nearest.nut", NUT)

        CFG.write_text(
            "// R257 nearest nav only\nsv_cheats 1\ndirector_stop\nr_drawviewmodel 0\n",
            encoding="utf-8",
        )
        CONSOLE.unlink(missing_ok=True)
        proc = subprocess.Popen([
            str(GAME / "left4dead2.exe"), "-game", "left4dead2",
            "-windowed", "-w", "1280", "-h", "720", "-noborder", "-novid",
            "-condebug", "-nopause", "-nocef", "-nogameoverlay",
            "+exec", CFG.name, "+map", PROBE_MAP, "coop",
        ], cwd=str(GAME))

        text = ""
        for _ in range(300):
            time.sleep(0.5)
            if CONSOLE.exists():
                text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
                if f"Map: {PROBE_MAP}" in text and "R257_NEAR_DONE" in text:
                    break
        else:
            raise RuntimeError("探针图/查询脚本未完成")

        shutil.copy2(CONSOLE, OUT_LOG)
        if proc.poll() is None:
            proc.kill()
            proc.wait(timeout=8)
        time.sleep(2.0)
        GAME_BSP.unlink(missing_ok=True)
        GAME_NAV.unlink(missing_ok=True)
        NUT.unlink(missing_ok=True)
        CFG.unlink(missing_ok=True)

        result = {
            "round": "R257-nav-nearest",
            "probe_bsp_bytes": BSP.stat().st_size,
            "probe_bsp_sha256": sha(BSP),
            "probe_nav_bytes": NAV.stat().st_size,
            "probe_nav_sha256": sha(NAV),
            "console_log": str(OUT_LOG),
            "query_lines": [
                line for line in text.splitlines()
                if line.startswith(("R257_NEAR_", "R257_NAVCOUNT"))
            ],
            "temp_cleaned": not GAME_NAV.exists() and not GAME_BSP.exists(),
            "backup_dir": str(backup),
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
            try:
                GAME_BSP.unlink(missing_ok=True)
                GAME_NAV.unlink(missing_ok=True)
                NUT.unlink(missing_ok=True)
                CFG.unlink(missing_ok=True)
            except Exception as e:
                print("RESTORE_FAILED", e)


if __name__ == "__main__":
    raise SystemExit(main())

