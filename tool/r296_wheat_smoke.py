# -*- coding: utf-8 -*-
"""R296：wheat 三关 VPK 安装后的正式 smoke（只加载，不编译、不改图）。

流程（每关一次，串行，任何时候只允许一个游戏实例）：
1. 启动前先读既有 console.log，命中阻断错误就不启动（协议硬要求）；
2. 1280×720 窗口进图，等 console 出现 `Map: <地图名>`；
3. 再等 22 秒让 NAV、导演与物理跑完首轮 tick；
4. 读 console，统计 FATAL / Engine Error / Host_Error / NAV 类错误；
5. 截图固定走 tool\\capture-game.ps1（PrintWindow，落 D:\\L4D2_Work\\shots），
   绝不调用游戏内 screenshot，也不 bind 任何截图键；
6. 关掉本关进程再进下一关，最后汇总写 JSON。

退出码：0 三关全过；2 启动前 console 已有阻断错误；3 已有游戏实例；7 有图未通过。
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
import time
from pathlib import Path

import r144_launch_capture as cap

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
REPORTS = ROOT / "reports"
SHOT_DIR = Path(r"D:\L4D2_Work\shots")
CAPTURE_PS1 = ROOT / "tool" / "capture-game.ps1"

# 默认三关；也允许命令行只传一张（样板阶段用）。
MAPS = sys.argv[1:] or ["r293_wheat_c1", "r293_wheat_c2", "r293_wheat_c3"]

# 阻断级错误：出现任意一条即判定该关未通过。
BAD = (
    "STEAMAUTH", "No Steam logon", "Disconnect:", "Error reading material",
    "Material not found", "not precached", "CModelLoader", "MapEntity",
    "Engine Error", "Leak", "classname missing", "Unable to load", "Failed to load",
    "missing stringtable dictionary", "FATAL", "Host_Error",
    "nav file is outdated", "Navigation file is missing", "Error loading nav",
    "CNavMesh::Load", "SOLID_VPHYSICS static prop",
)


def bad_hits(text: str) -> list[str]:
    """返回命中的阻断错误模式，大小写不敏感。"""
    low = text.lower()
    return [p for p in BAD if p.lower() in low]


def read_log() -> str:
    """读 console.log；不存在就返回空串。"""
    if cap.LOG.exists():
        return cap.LOG.read_text(encoding="utf-8", errors="ignore")
    return ""


def capture_shot(map_name: str) -> dict:
    """调用官方截图脚本抓一张窗口图；返回路径/亮度/尺寸。"""
    if not CAPTURE_PS1.exists():
        return {"ok": False, "reason": "capture-game.ps1 不存在"}
    SHOT_DIR.mkdir(parents=True, exist_ok=True)
    proc = subprocess.run(
        [
            "pwsh", "-NoProfile", "-File", str(CAPTURE_PS1),
            "-Once", "-OutDir", str(SHOT_DIR),
        ],
        capture_output=True, text=True, timeout=180,
    )
    out = (proc.stdout or "") + (proc.stderr or "")
    info = {"ok": False, "exit": proc.returncode, "raw": out.strip().splitlines()[-3:]}
    for line in out.splitlines():
        if line.startswith("SHOT: "):
            # 形如：SHOT: D:\...\l4d2_xxx.png  123456 B  1280 x 720  bright=42.1
            parts = line[6:].split()
            info["ok"] = True
            info["path"] = parts[0]
            info["bytes"] = int(parts[1])
            info["width"] = int(parts[3])
            info["height"] = int(parts[5])
            info["bright"] = float(parts[6].split("=")[1])
        if line.startswith("ERR: "):
            info["reason"] = line[5:]
    if not info["ok"]:
        info.setdefault("reason", "capture-game 未返回 SHOT 行")
    return info


def run_one(map_name: str) -> dict:
    """启动一关，等图、审计 console、截图、关进程。"""
    if cap.LOG.exists():
        cap.LOG.unlink()

    proc = subprocess.Popen(
        [
            str(cap.EXE), "-novid", "-console", "-condebug", "-windowed",
            "-w", "1280", "-h", "720", "-nogameoverlay",
            "+cl_showpos", "1", "+map", map_name,
        ],
        cwd=str(cap.GAME_DIR),
    )
    result = {
        "map": map_name,
        "map_line": False,
        "loaded": False,
        "bad": [],
        "host_changelevel": 0,
        "credits": 0,
        "console_bytes": 0,
        "screenshot": None,
    }
    try:
        hwnd = 0
        for _ in range(120):
            hwnd = cap.find_window()
            if hwnd:
                break
            if proc.poll() is not None:
                result["exit_code"] = proc.returncode
                result["error"] = "GAME_EXITED_EARLY"
                print(f"[{map_name}] GAME_EXITED_EARLY={proc.returncode}")
                return result
            time.sleep(0.6)
        if not hwnd:
            result["error"] = "NO_GAME_WINDOW"
            print(f"[{map_name}] NO_GAME_WINDOW")
            return result

        cap.focus(hwnd)
        # r144 的 wait_map 读模块级 MAP，必须同步到本轮地图。
        cap.MAP = map_name
        result["map_line"] = cap.wait_map()
        # 等场景稳定：NAV 载入、导演选怪、物理首次 tick 都在这一段时间内。
        time.sleep(22.0)
        if proc.poll() is not None:
            result["exit_code"] = proc.returncode
            result["error"] = "RUNTIME_EXIT"
            print(f"[{map_name}] RUNTIME_EXIT={proc.returncode}")
            return result

        text = read_log()
        result["console_bytes"] = cap.LOG.stat().st_size if cap.LOG.exists() else 0
        result["bad"] = bad_hits(text)
        result["host_changelevel"] = text.count("Host_Changelevel")
        result["credits"] = text.count("credits")
        result["loaded"] = bool(result["map_line"]) and not result["bad"]

        cap.focus(hwnd)
        result["screenshot"] = capture_shot(map_name)
        # 每关的 console 单独留档，便于事后逐关复核。
        if cap.LOG.exists():
            shutil.copyfile(cap.LOG, REPORTS / f"r296_{map_name}_console.log")
        print(f"[{map_name}] loaded={result['loaded']} bad={result['bad']} "
              f"console={result['console_bytes']}B shot={result['screenshot'].get('path')}")
        return result
    finally:
        # 无论成功与否都关闭本关实例，避免下一关出现两个游戏进程。
        if proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=10)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=5)


def main() -> int:
    """主流程：启动前闸门 → 逐关 smoke → 汇总 JSON。"""
    pre_text = read_log()
    pre_bad = bad_hits(pre_text)
    print(f"PRE_CONSOLE_BYTES={len(pre_text.encode('utf-8'))} PRE_BAD={pre_bad}")
    if pre_bad:
        print("PRE_CONSOLE_ERROR_ABORT")
        return 2

    # 只允许一个游戏实例；已有窗口时不启动第二个。
    for _ in range(20):
        if not cap.find_window():
            break
        time.sleep(0.5)
    else:
        print("EXISTING_GAME_WINDOW")
        return 3

    results = []
    for name in MAPS:
        results.append(run_one(name))
        time.sleep(2.0)

    summary = {
        "round": "R296",
        "maps": results,
        "all_loaded": all(r.get("loaded") for r in results),
        "finished_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
    }
    out = REPORTS / ("r296_wheat_smoke.json" if len(MAPS) > 1 else f"r296_{MAPS[0]}_smoke.json")
    out.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps(summary, ensure_ascii=False, indent=2))
    return 0 if summary["all_loaded"] else 7


if __name__ == "__main__":
    raise SystemExit(main())
