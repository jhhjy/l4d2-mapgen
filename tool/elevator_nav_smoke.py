# -*- coding: utf-8 -*-
"""elevator_test4 NAV 探针：启动游戏、触发 nav_generate、等地图重载、收 .nav。"""
from __future__ import annotations

import hashlib
import json
import subprocess
import time
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
L4D = GAME / "left4dead2"
MAP = "elevator_test4"
CONSOLE = L4D / "console.log"
CFG = L4D / "cfg" / "elevator_nav_smoke.cfg"
NAV = L4D / "maps" / f"{MAP}.nav"
NAV_COPY = ROOT / "maps" / f"{MAP}.nav"
OUT_LOG = ROOT / "reports" / "elevator_nav_console.log"
OUT_JSON = ROOT / "reports" / "elevator_nav_smoke.json"


def sha(path: Path) -> str:
    """大写 SHA256；不存在返回空串。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper() if path.exists() else ""


def task_has(name: str) -> bool:
    """tasklist 里是否有指定进程。"""
    out = subprocess.run(["tasklist"], capture_output=True, text=True, encoding="utf-8", errors="ignore").stdout.lower()
    return name.lower() in out


def main() -> int:
    """执行 NAV 生成探针。"""
    proc = None
    try:
        for name in ("left4dead2.exe", "vbsp.exe", "vvis.exe", "vrad.exe"):
            if task_has(name):
                raise RuntimeError(f"已有 {name} 在运行，拒绝启动第二实例")

        CONSOLE.unlink(missing_ok=True)
        NAV.unlink(missing_ok=True)
        CFG.parent.mkdir(parents=True, exist_ok=True)
        CFG.write_text("// elevator nav smoke\nsv_cheats 1\ndirector_stop\n", encoding="utf-8")

        proc = subprocess.Popen([
            str(GAME / "left4dead2.exe"),
            "-game", "left4dead2",
            "-windowed", "-w", "1280", "-h", "720", "-noborder",
            "-novid", "-condebug", "-nopause", "-nocef", "-nogameoverlay",
            "+exec", CFG.name, "+map", MAP,
        ], cwd=str(GAME))

        # 等地图载入 + NAV 脚本启动
        text = ""
        loaded = False
        deadline = time.time() + 150
        while time.time() < deadline:
            time.sleep(0.5)
            if CONSOLE.exists():
                text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
                if "ELEV_NAV_THINK_START" in text:
                    loaded = True
                    break
        if not loaded:
            raise RuntimeError("NAV 脚本未启动")

        # 等 nav_generate 触发；随后等引擎重载后脚本输出 SKIP
        generated = False
        deadline = time.time() + 40
        while time.time() < deadline:
            time.sleep(0.5)
            text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
            if ("ELEV_NAV_GENERATE" in text) or ("ELEV_NAV_GENERATE_INCREMENTAL" in text):
                generated = True
                break
        if not generated:
            raise RuntimeError("未触发 nav_generate")

        skipped = False
        deadline = time.time() + 180
        while time.time() < deadline:
            time.sleep(0.5)
            text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
            if ("ELEV_NAV_SKIP" in text) or ("ELEV_NAV_SKIP_ALREADY_DONE" in text) or ("ELEV_NAV_INCREMENTAL_DONE" in text):
                skipped = True
                break
        # 给文件写入留 2 秒
        time.sleep(2.0)

        nav_exists = NAV.exists()
        if nav_exists:
            NAV_COPY.write_bytes(NAV.read_bytes())

        text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
        OUT_LOG.write_text(text, encoding="utf-8", errors="ignore")
        if proc is not None and proc.poll() is None:
            proc.kill()
            proc.wait(timeout=8)
        time.sleep(1.0)
        game_gone = not task_has("left4dead2.exe")
        CFG.unlink(missing_ok=True)

        res = {
            "map": MAP,
            "nav_script_started": loaded,
            "nav_generate_triggered": generated,
            "nav_finished": skipped,
            "nav_exists": nav_exists,
            "nav_bytes": NAV.stat().st_size if nav_exists else 0,
            "nav_sha256": sha(NAV),
            "nav_copy": str(NAV_COPY) if nav_exists else "",
            "console_log": str(OUT_LOG),
            "game_process_cleaned": game_gone,
            "cfg_cleaned": not CFG.exists(),
            "console_lines": [ln.strip() for ln in text.splitlines() if "ELEV_NAV" in ln or "Map:" in ln][-30:],
        }
        OUT_JSON.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0 if (generated and nav_exists and game_gone) else 1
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
