# -*- coding: utf-8 -*-
"""R254：用 nav_mark_walkable 种子重建 maze_alone 的钢梯导航。

流程：备份 -> 安装带 r254_nav_marks 脚本的临时探针 BSP/NAV ->
单实例启动 -> 读 console 确认无致命错误 -> 脚本自动在 13 级踏步打种子
-> nav_generate_incremental -> nav_save -> 关闭游戏 -> 导出新 NAV 并同步头。
只读正式 VMF/BSP；不改几何，只生成 NAV 候选。
"""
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
MAP = "maze_alone"
BSP = L4D / "maps" / f"{MAP}.bsp"
NAV = L4D / "maps" / f"{MAP}.nav"
CONSOLE = L4D / "console.log"
NUT_SRC = ROOT / "tool" / "r254_nav_marks.nut"
NUT_DST = L4D / "scripts" / "vscripts" / "r254_nav_marks.nut"
PROBE_BSP = ROOT / "maps" / "_r254_nav_marks.bsp"
PROBE_NAV = ROOT / "maps" / "_r254_nav_marks.nav"
PROJECT_BSP = ROOT / "maps" / f"{MAP}.bsp"
PROJECT_NAV = ROOT / "maps" / f"{MAP}.nav"
OUT_NAV = ROOT / "maps" / "_r254_nav_marks_result.nav"
OUT_CONSOLE = ROOT / "reports" / "r254_nav_marks_console.log"
OUT_JSON = ROOT / "reports" / "r254_nav_marks_audit.json"

BAD_PATTERNS = (
    "FATAL ERROR",
    "Engine Error",
    "Executable crashed",
    "missing stringtable dictionary",
    "Unable to load",
    "Failed to load",
    "Material not found",
    "not precached",
    "CModelLoader",
)


def sha(path: Path) -> str:
    """返回大写 SHA256；不存在返回空串。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper() if path.exists() else ""


def console_bad(text: str) -> list[str]:
    """只抓影响载入/运行的致命错误，保留地图既有噪声。"""
    return [p for p in BAD_PATTERNS if p in text]


def process_names() -> set[str]:
    """读取当前进程名，防止双实例或编译抢占。"""
    out = subprocess.run(["tasklist"], capture_output=True, text=True, encoding="utf-8", errors="ignore").stdout
    return {line.split()[0].lower() for line in out.splitlines() if line.strip()}


def main() -> int:
    started = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = Path(rf"D:\L4D2_Work\r254_nav_marks_{started}")
    backup.mkdir(parents=True, exist_ok=True)
    proc: subprocess.Popen | None = None
    restored = False

    names = process_names()
    for name in ("left4dead2.exe", "vbsp.exe", "vvis.exe", "vrad.exe"):
        if name in names:
            raise RuntimeError(f"已有 {name} 在运行，拒绝启动第二实例")
    maze_vpks = [p for p in (L4D / "addons").glob("*.vpk") if "maze" in p.name.lower()]
    if maze_vpks:
        raise RuntimeError(f"addons 有 maze VPK，会覆盖 loose：{[str(p) for p in maze_vpks]}")

    # 备份游戏与工程的正式 BSP/NAV/VMF，测试结束必须恢复。
    for src, name in (
        (BSP, "game_bsp_pre.bsp"),
        (NAV, "game_nav_pre.nav"),
        (PROJECT_BSP, "project_bsp_pre.bsp"),
        (PROJECT_NAV, "project_nav_pre.nav"),
        (ROOT / "maps" / "maze_alone.vmf", "project_vmf_pre.vmf"),
    ):
        if src.exists():
            shutil.copy2(src, backup / name)

    try:
        if not PROBE_BSP.exists() or not PROBE_NAV.exists():
            raise RuntimeError("探针 BSP/NAV 不存在，先跑 r254_make_nav_marks_bsp.py")
        shutil.copy2(PROBE_BSP, BSP)
        shutil.copy2(PROBE_NAV, NAV)
        shutil.copy2(NUT_SRC, NUT_DST)
        if CONSOLE.exists():
            CONSOLE.unlink()

        proc = subprocess.Popen([
            str(GAME / "left4dead2.exe"), "-game", "left4dead2",
            "-windowed", "-w", "1280", "-h", "720", "-noborder", "-novid",
            "-condebug", "-nopause", "-nocef", "-nogameoverlay",
            "+sv_cheats", "1", "+map", MAP, "coop",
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

        # 按键前强约束：先读 console；本脚本不按键，但生成前也要确认无致命错误。
        script_ok = False
        for _ in range(60):
            time.sleep(0.5)
            text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
            if "R254_NAV_MARK_LOAD" in text:
                script_ok = True
                break
        if not script_ok:
            raise RuntimeError("VScript 未加载")
        bad_pre = console_bad(text)
        if bad_pre:
            raise RuntimeError(f"生成前 console 有致命错误：{bad_pre}")

        # 等脚本完成 16 个种子并发出 nav_generate。
        started = False
        for _ in range(90):
            time.sleep(0.5)
            if CONSOLE.exists():
                text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
                if "R254_NAV_GENERATE" in text:
                    started = True
                    break
        if not started:
            raise RuntimeError("NAV 生成命令没有发出")

        # 关键：nav_generate 是异步的，必须等引擎完整走完
        # Creating/Connecting/Merging 和最后的 Visibility 统计，不能按 R254_NAV_SAVE 提前收尾。
        done = False
        for _ in range(300):
            time.sleep(0.5)
            if CONSOLE.exists():
                text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
                after = text[text.find("R254_NAV_GENERATE"):]
                if ("NavMesh Visibility List Lengths" in after
                        and "Navigation map" in after
                        and "Creating navigation areas" in after):
                    done = True
                    break
        if not done:
            raise RuntimeError("NAV 全量生成没有完成")

        # 生成完成后再给 5 秒落盘。
        time.sleep(5.0)
        text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
        shutil.copy2(CONSOLE, OUT_CONSOLE)
        bad_post = console_bad(text)
        if bad_post:
            raise RuntimeError(f"生成后 console 有致命错误：{bad_post}")

        # 导出新 NAV 到工程 maps 候选，并把头部 bsp_size 同步到正式 BSP。
        if not NAV.exists():
            raise RuntimeError("游戏 maps 没有生成 NAV")
        shutil.copy2(NAV, OUT_NAV)
        nav = bytearray(OUT_NAV.read_bytes())
        struct.pack_into("<I", nav, 12, PROJECT_BSP.stat().st_size)
        OUT_NAV.write_bytes(nav)

        proc.kill()
        time.sleep(2.0)
        proc = None

        # 恢复游戏正式 BSP/NAV；新 NAV 只留在工程候选，不覆盖正式。
        shutil.copy2(PROJECT_BSP, BSP)
        shutil.copy2(PROJECT_NAV, NAV)
        restored = True

        result = {
            "map": MAP,
            "loaded": loaded,
            "done": done,
            "console_bad_pre": [],
            "console_bad_post": bad_post,
            "console_bytes": CONSOLE.stat().st_size if CONSOLE.exists() else 0,
            "new_nav_bytes": OUT_NAV.stat().st_size,
            "new_nav_sha256": sha(OUT_NAV),
            "nav_area_lines": [
                line for line in text.splitlines()
                if line.startswith("R254_NAV_AREA") or line.startswith("R254_NAV_PATH")
                or line.startswith("R254_NAV_COUNT")
            ],
            "nav_move_lines": sum(1 for line in text.splitlines() if line.startswith("R254_NAV_MOVE")),
            "nav_mark_lines": sum(1 for line in text.splitlines() if line.startswith("R254_NAV_MARK")),
            "generate_line": "R254_NAV_GENERATE" in text,
            "save_line": "R254_NAV_SAVE" in text,
            "game_restored": restored,
            "backup_dir": str(backup),
        }
        OUT_JSON.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0
    finally:
        if proc is not None:
            proc.kill()
            time.sleep(1.0)
        if not restored:
            try:
                shutil.copy2(PROJECT_BSP, BSP)
                shutil.copy2(PROJECT_NAV, NAV)
            except Exception:
                pass


if __name__ == "__main__":
    raise SystemExit(main())
