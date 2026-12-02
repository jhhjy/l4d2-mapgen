# -*- coding: utf-8 -*-
"""R280：在临时探针上跑一次只读 NAV 诊断（不起 BOT、不改正式 NAV）。

流程：
1. 启动前审计旧 console，命中阻断模式就不启动；
2. 安装 _R280_maze_navprobe.bsp/.nav 与 r280_navprobe.nut，单实例 1280×720 进图；
3. 等 R280Q_DONE，关游戏并保存 console；
4. 解析 R280Q_ 行写 JSON，清理游戏侧探针文件，核对正式 BSP/NAV 哈希未变。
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
PROBE_MAP = "_R280_maze_navprobe"
PROBE_BSP = ROOT / "maps" / f"{PROBE_MAP}.bsp"
PROBE_NAV = ROOT / "maps" / f"{PROBE_MAP}.nav"
GAME_BSP = L4D / "maps" / f"{PROBE_MAP}.bsp"
GAME_NAV = L4D / "maps" / f"{PROBE_MAP}.nav"
NUT_SRC = ROOT / "tool" / "r280_navprobe.nut"
NUT_DST = L4D / "scripts" / "vscripts" / "r280_navprobe.nut"
CFG = L4D / "cfg" / "r280_navquery.cfg"
CONSOLE = L4D / "console.log"
OUT_CONSOLE = ROOT / "reports" / "R280_navquery_console.log"
OUT_JSON = ROOT / "reports" / "R280_navquery.json"
FORMAL_BSP = ROOT / "maps" / "maze_alone.bsp"
FORMAL_NAV = ROOT / "maps" / "maze_alone.nav"
GAME_FORMAL_BSP = L4D / "maps" / "maze_alone.bsp"
GAME_FORMAL_NAV = L4D / "maps" / "maze_alone.nav"

BAD = (
    "STEAMAUTH", "No Steam logon", "Disconnect:", "Error reading material",
    "Material not found", "not precached", "CModelLoader", "MapEntity",
    "Engine Error", "Leak", "classname missing", "Unable to load", "Failed to load",
    "missing stringtable dictionary", "FATAL", "nav file is outdated",
    "Navigation file is missing", "Error loading nav", "CNavMesh::Load",
    "SCRIPT ERROR", "AN ERROR HAS OCCURRED",
)


def sha(path: Path) -> str:
    """返回大写 SHA256。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper()


def bad_hits(text: str) -> list[str]:
    """返回命中的阻断错误模式，大小写不敏感。"""
    low = text.lower()
    return [p for p in BAD if p.lower() in low]


def process_running(name: str) -> bool:
    """用 tasklist 检查进程是否残留。"""
    out = subprocess.run(["tasklist", "/FI", f"IMAGENAME eq {name}"],
                         capture_output=True, text=True, encoding="utf-8", errors="ignore").stdout
    return name.lower() in out.lower()


def main() -> int:
    """安装探针、启动单实例、等待查询完成并清理。"""
    for name in ("left4dead2.exe", "vbsp.exe", "vvis.exe", "vrad.exe"):
        if process_running(name):
            raise RuntimeError(f"已有 {name} 在运行")

    for p in (PROBE_BSP, PROBE_NAV, NUT_SRC):
        assert p.exists(), f"缺少探针前置文件：{p}"

    pre_text = CONSOLE.read_text(encoding="utf-8", errors="ignore") if CONSOLE.exists() else ""
    pre_bad = bad_hits(pre_text)
    started = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = Path(r"D:\L4D2_Work") / f"R280_navquery_{started}"
    backup.mkdir(parents=True, exist_ok=True)
    if CONSOLE.exists():
        shutil.copy2(CONSOLE, backup / "console_pre.log")
    before = {
        "formal_bsp_sha256": sha(FORMAL_BSP),
        "formal_nav_sha256": sha(FORMAL_NAV),
        "game_bsp_sha256": sha(GAME_FORMAL_BSP),
        "game_nav_sha256": sha(GAME_FORMAL_NAV),
    }
    result = {
        "round": "R280",
        "map": "maze_alone",
        "mode": "readonly_nav_diagnosis_2138",
        "probe_map": PROBE_MAP,
        "pre_console_bytes": CONSOLE.stat().st_size if CONSOLE.exists() else 0,
        "pre_console_bad": pre_bad,
        "done": False,
        "lines": [],
        "console": str(OUT_CONSOLE),
        "backup": str(backup),
        "formal_before": before,
    }
    if pre_bad:
        result["abort"] = "PRE_CONSOLE_ERROR_ABORT"
        OUT_JSON.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 2

    proc = None
    text = ""
    try:
        # 安装探针；正式 maze_alone 文件不动。
        for src, dst in ((PROBE_BSP, GAME_BSP), (PROBE_NAV, GAME_NAV), (NUT_SRC, NUT_DST)):
            if dst.exists():
                dst.unlink()
            shutil.copy2(src, dst)
        CFG.write_text("cl_showpos 1\nr_drawviewmodel 0\n", encoding="utf-8")
        if CONSOLE.exists():
            CONSOLE.unlink()

        proc = subprocess.Popen([
            str(GAME / "left4dead2.exe"), "-game", "left4dead2",
            "-windowed", "-w", "1280", "-h", "720", "-noborder", "-novid",
            "-condebug", "-nopause", "-nocef", "-nogameoverlay",
            "+sv_cheats", "1", "+maxplayers", "4", "+exec", CFG.name,
            "+map", PROBE_MAP, "coop",
        ], cwd=str(GAME))

        text = ""
        for _ in range(300):
            time.sleep(0.5)
            if CONSOLE.exists():
                text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
                if "R280Q_DONE" in text:
                    result["done"] = True
                    break
    finally:
        if proc is not None and proc.poll() is None:
            proc.kill()
            try:
                proc.wait(timeout=8)
            except subprocess.TimeoutExpired:
                proc.kill()
        time.sleep(2)

    if CONSOLE.exists():
        shutil.copy2(CONSOLE, OUT_CONSOLE)
        text = CONSOLE.read_text(encoding="utf-8", errors="ignore")

    lines = [ln.strip() for ln in text.splitlines() if ln.strip().startswith("R280Q_")]
    result["lines"] = lines
    result["navcount"] = next((ln.split("n=")[-1] for ln in lines if ln.startswith("R280Q_NAVCOUNT")), None)
    result["byid"] = [ln for ln in lines if ln.startswith("R280Q_BYID")]
    result["scan"] = [ln for ln in lines if ln.startswith("R280Q_SCAN")]
    result["paths"] = [ln for ln in lines if ln.startswith("R280Q_PATH")]
    result["chains"] = [ln for ln in lines if ln.startswith("R280Q_CHAIN")]
    result["script_errors"] = [ln for ln in lines if "SCRIPT ERROR" in ln or "AN ERROR" in ln]

    after = {
        "formal_bsp_sha256": sha(FORMAL_BSP),
        "formal_nav_sha256": sha(FORMAL_NAV),
        "game_bsp_sha256": sha(GAME_FORMAL_BSP),
        "game_nav_sha256": sha(GAME_FORMAL_NAV),
    }
    result["formal_after"] = after
    result["formal_unchanged"] = before == after

    # 清理游戏侧探针；把探针源文件归档到 D 盘备份目录。
    for p in (GAME_BSP, GAME_NAV, NUT_DST, CFG):
        if p.exists():
            p.unlink()
    for p in (PROBE_BSP, PROBE_NAV, NUT_SRC):
        if p.exists():
            shutil.copy2(p, backup / p.name)
            p.unlink()

    OUT_JSON.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result["done"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
