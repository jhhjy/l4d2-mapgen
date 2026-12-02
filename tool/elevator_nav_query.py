# -*- coding: utf-8 -*-
"""NAV 生成后只读查询：启动一次、等查询完成、抓 console。"""
from __future__ import annotations

import json
import subprocess
import time
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
L4D = GAME / "left4dead2"
MAP = "elevator_test4"
CONSOLE = L4D / "console.log"
CFG = L4D / "cfg" / "elevator_nav_query.cfg"
OUT_LOG = ROOT / "reports" / "elevator_nav_query_console.log"
OUT_JSON = ROOT / "reports" / "elevator_nav_query.json"


def task_has(name: str) -> bool:
    out = subprocess.run(["tasklist"], capture_output=True, text=True, encoding="utf-8", errors="ignore").stdout.lower()
    return name.lower() in out


def main() -> int:
    proc = None
    try:
        for name in ("left4dead2.exe", "vbsp.exe", "vvis.exe", "vrad.exe"):
            if task_has(name):
                raise RuntimeError(f"已有 {name} 在运行")

        CONSOLE.unlink(missing_ok=True)
        CFG.parent.mkdir(parents=True, exist_ok=True)
        CFG.write_text("// elevator nav query\nsv_cheats 1\ndirector_stop\n", encoding="utf-8")
        proc = subprocess.Popen([
            str(GAME / "left4dead2.exe"),
            "-game", "left4dead2",
            "-windowed", "-w", "1280", "-h", "720", "-noborder",
            "-novid", "-condebug", "-nopause", "-nocef", "-nogameoverlay",
            "+exec", CFG.name, "+map", MAP,
        ], cwd=str(GAME))

        text = ""
        done = False
        deadline = time.time() + 150
        while time.time() < deadline:
            time.sleep(0.5)
            if CONSOLE.exists():
                text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
                if "ELEV_QUERY_DONE" in text:
                    done = True
                    break
        if not done:
            raise RuntimeError("NAV 查询未完成")

        OUT_LOG.write_text(text, encoding="utf-8", errors="ignore")
        if proc is not None and proc.poll() is None:
            proc.kill()
            proc.wait(timeout=8)
        time.sleep(1.0)
        CFG.unlink(missing_ok=True)
        res = {
            "map": MAP,
            "query_done": done,
            "console_log": str(OUT_LOG),
            "game_process_cleaned": not task_has("left4dead2.exe"),
            "cfg_cleaned": not CFG.exists(),
            "console_lines": [ln.strip() for ln in text.splitlines() if "ELEV_QUERY" in ln or "Map:" in ln][-40:],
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
