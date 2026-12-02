# -*- coding: utf-8 -*-
"""R263：只读运行 NAV 查询探针，检查低区→侧坡→主坡→走道连通性。

流程：备份游戏/工程 BSP+NAV → 安装临时探针 BSP/NAV 与 VScript →
单实例 1280×720 启动 → 等 R269_QUERY_DONE → 关闭游戏 →
恢复正式 BSP/NAV，保存 console 与 JSON。全程不按键、不改正式地图。
"""
from __future__ import annotations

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
MAP = "maze_alone"
BSP = L4D / "maps" / f"{MAP}.bsp"
NAV = L4D / "maps" / f"{MAP}.nav"
CONSOLE = L4D / "console.log"
PROBE_BSP = ROOT / "maps" / "_r269_nav_query.bsp"
PROBE_NAV = ROOT / "maps" / "_r269_nav_query.nav"
PROJECT_BSP = ROOT / "maps" / f"{MAP}.bsp"
PROJECT_NAV = ROOT / "maps" / f"{MAP}.nav"
NUT_SRC = ROOT / "tool" / "r269_nav_query.nut"
NUT_DST = L4D / "scripts" / "vscripts" / f"r269_nav_query.nut"
OUT_CONSOLE = ROOT / "reports" / "r269_nav_query_console.log"
OUT_JSON = ROOT / "reports" / "r269_nav_query_audit.json"

BAD = ("FATAL ERROR", "Engine Error", "Executable crashed", "missing stringtable dictionary",
       "Unable to load", "Failed to load", "Material not found", "not precached", "CModelLoader")


def sha(path: Path) -> str:
    """返回大写 SHA256。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper() if path.exists() else ""


def process_names() -> set[str]:
    """列出当前进程名，防止第二实例。"""
    out = subprocess.run(["tasklist"], capture_output=True, text=True, encoding="utf-8", errors="ignore").stdout
    return {line.split()[0].lower() for line in out.splitlines() if line.strip()}


def main() -> int:
    """执行探针并恢复正式文件。"""
    for name in ("left4dead2.exe", "vbsp.exe", "vvis.exe", "vrad.exe"):
        if name in process_names():
            raise RuntimeError(f"已有 {name} 在运行，拒绝启动第二实例")

    started = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = Path(rf"D:\L4D2_Work\r269_nav_query_{started}")
    backup.mkdir(parents=True, exist_ok=True)
    for src, name in ((BSP, "game_bsp_pre.bsp"), (NAV, "game_nav_pre.nav"),
                      (PROJECT_BSP, "project_bsp_pre.bsp"), (PROJECT_NAV, "project_nav_pre.nav")):
        if src.exists():
            shutil.copy2(src, backup / name)

    proc: subprocess.Popen | None = None
    restored = False
    installed = False
    try:
        if not PROBE_BSP.exists() or not PROBE_NAV.exists():
            raise RuntimeError("探针 BSP/NAV 不存在，先跑 r263_make_nav_query_bsp.py")
        shutil.copy2(PROBE_BSP, BSP)
        shutil.copy2(PROBE_NAV, NAV)
        shutil.copy2(NUT_SRC, NUT_DST)
        installed = True
        if CONSOLE.exists():
            CONSOLE.unlink()

        proc = subprocess.Popen([
            str(GAME / "left4dead2.exe"), "-game", "left4dead2",
            "-windowed", "-w", "1280", "-h", "720", "-noborder", "-novid",
            "-condebug", "-nopause", "-nocef", "-nogameoverlay", "+map", MAP, "coop",
        ], cwd=str(GAME))
        loaded = False
        for _ in range(240):
            time.sleep(0.5)
            if CONSOLE.exists():
                text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
                if f"Map: {MAP}" in text:
                    loaded = True
                    break
        if not loaded:
            raise RuntimeError("地图没加载")

        done = False
        for _ in range(180):
            time.sleep(0.5)
            text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
            if "R269_QUERY_DONE" in text:
                done = True
                break
        if not done:
            raise RuntimeError("NAV 查询没有完成")
        time.sleep(2.0)
        text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
        shutil.copy2(CONSOLE, OUT_CONSOLE)
        bad = [p for p in BAD if p in text]
        proc.kill()
        proc.wait(timeout=8)
        time.sleep(2.0)
        proc = None
        # 无论成功失败都恢复正式文件，避免游戏 maps 留探针。
        shutil.copy2(backup / "game_bsp_pre.bsp", BSP)
        shutil.copy2(backup / "game_nav_pre.nav", NAV)
        NUT_DST.unlink(missing_ok=True)
        restored = True

        result = {
            "loaded": loaded,
            "done": done,
            "console_bad": bad,
            "probe_bsp_bytes": PROBE_BSP.stat().st_size,
            "probe_nav_bytes": PROBE_NAV.stat().st_size,
            "probe_nav_sha": sha(PROBE_NAV),
            "query_lines": [x for x in text.splitlines() if x.startswith("R269_QUERY")],
            "game_bsp_restored": sha(BSP) == sha(backup / "game_bsp_pre.bsp"),
            "game_nav_restored": sha(NAV) == sha(backup / "game_nav_pre.nav"),
            "backup_dir": str(backup),
        }
        OUT_JSON.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if loaded and done and not bad else 1
    finally:
        if proc is not None and proc.poll() is None:
            proc.kill()
            try:
                proc.wait(timeout=8)
            except Exception:
                pass
        if installed and not restored:
            try:
                if (backup / "game_bsp_pre.bsp").exists():
                    shutil.copy2(backup / "game_bsp_pre.bsp", BSP)
                if (backup / "game_nav_pre.nav").exists():
                    shutil.copy2(backup / "game_nav_pre.nav", NAV)
                NUT_DST.unlink(missing_ok=True)
            except Exception as exc:
                print("RESTORE_FAILED", exc)


if __name__ == "__main__":
    raise SystemExit(main())

