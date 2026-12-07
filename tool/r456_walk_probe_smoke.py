# -*- coding: utf-8 -*-
"""r456：wheat c2 开门版「走路登乘」实测（VScript 驱动 + console 取证）。

流程：
  1. 单实例闸门；清旧 console.log；写临时 cfg（sv_cheats 1 / director_stop）。
  2. 1280×720 直进 loose 图 all15_wheat_r425w_c2_r456walk。
  3. 等 Map 行 → R456_WALK_READY → R456_WALK_RESULT（脚本全程约 62 秒）。
  4. 抓两张 PrintWindow 截图（D:\\L4D2_Work\\shots）。
  5. 解析 console 的 R456_* 行判定 PASS/FAIL；关进程并核对残留。
"""
from __future__ import annotations

import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
L4D = GAME / "left4dead2"
MAP = sys.argv[1] if len(sys.argv) > 1 else "all15_wheat_r425w_c2_r456walk"
CONSOLE = L4D / "console.log"
CFG = L4D / "cfg" / "r456_walk_probe.cfg"
SHOT_DIR = Path(r"D:\L4D2_Work\shots")
TAG = MAP.rsplit("_", 1)[-1]  # 例如 r457exit，用于证据文件命名
OUT_LOG = ROOT / "reports" / ("r456_walk_console_%s.log" % TAG)
OUT_JSON = ROOT / "reports" / ("r456_walk_probe_%s.json" % TAG)
BAD = (
    "FATAL ERROR",
    "Engine Error",
    "Executable crashed",
    "Unable to load",
    "Failed to load",
    "not precached",
)


def task_has(name: str) -> bool:
    """tasklist 里是否有指定进程。"""
    out = subprocess.run(
        ["tasklist"], capture_output=True, text=True, encoding="utf-8", errors="ignore"
    ).stdout.lower()
    return name.lower() in out


def wait_line(marker: str, timeout: float, poll: float = 0.4) -> tuple[bool, str]:
    """等 console 出现 marker；返回（是否出现，最新文本）。"""
    end = time.time() + timeout
    text = ""
    while time.time() < end:
        time.sleep(poll)
        if CONSOLE.exists():
            text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
            if marker in text:
                return True, text
    return False, text


def main() -> int:
    """执行一次完整走路登乘测试。"""
    proc = None
    try:
        for name in ("left4dead2.exe", "vbsp.exe", "vvis.exe", "vrad.exe"):
            if task_has(name):
                raise RuntimeError(f"已有 {name} 在运行，拒绝启动第二实例")

        SHOT_DIR.mkdir(parents=True, exist_ok=True)
        CONSOLE.unlink(missing_ok=True)
        CFG.parent.mkdir(parents=True, exist_ok=True)
        CFG.write_text(
            "// r456 walk-in probe\n"
            "sv_cheats 1\n"
            "r_drawviewmodel 0\n"
            "director_stop\n",
            encoding="utf-8",
        )

        proc = subprocess.Popen([
            str(GAME / "left4dead2.exe"),
            "-game", "left4dead2",
            "-windowed", "-w", "1280", "-h", "720", "-noborder",
            "-novid", "-condebug", "-nopause", "-nocef", "-nogameoverlay",
            "+exec", CFG.name, "+map", MAP,
        ], cwd=str(GAME))

        ok, text = wait_line(f"Map: {MAP}", 180)
        if not ok:
            raise RuntimeError("地图未载入（console 未见 Map: 行）")
        ok, text = wait_line("R456_WALK_READY", 60)
        if not ok:
            raise RuntimeError("VScript 未启动（未见 R456_WALK_READY）")

        sys.path.insert(0, str(ROOT / "tool"))
        import r144_launch_capture as cap

        hwnd = 0
        for _ in range(40):
            hwnd = cap.find_window()
            if hwnd:
                break
            time.sleep(0.3)
        shot_inside = None
        if hwnd:
            cap.focus(hwnd)
            time.sleep(0.8)
            shot_inside = SHOT_DIR / "r456_walk_inside.png"
            cap.screenshot(hwnd, shot_inside)

        ok, text = wait_line("R456_WALK_RESULT", 150)
        if not ok:
            raise RuntimeError("VScript 未给出 R456_WALK_RESULT")

        shot_final = None
        if hwnd:
            shot_final = SHOT_DIR / "r456_walk_final.png"
            cap.screenshot(hwnd, shot_final)

        text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
        OUT_LOG.write_text(text, encoding="utf-8", errors="ignore")
        bad = [p for p in BAD if p in text]
        result_line = next((ln.strip() for ln in text.splitlines() if "R456_WALK_RESULT" in ln), "")
        pass_ok = "R456_WALK_RESULT PASS" in result_line
        checks = [ln.strip() for ln in text.splitlines() if "R456 CHECK_" in ln]
        samples = [ln.strip() for ln in text.splitlines() if ln.strip().startswith("R456 ") and "host_x=" in ln]

        if proc.poll() is None:
            proc.kill()
            proc.wait(timeout=8)
        time.sleep(1.0)
        gone = not task_has("left4dead2.exe")
        CFG.unlink(missing_ok=True)

        res = {
            "map": MAP,
            "loaded": f"Map: {MAP}" in text,
            "result": result_line,
            "result_pass": pass_ok,
            "checks": checks,
            "samples": samples,
            "bad_console": bad,
            "shots": {
                "inside": {"path": str(shot_inside), "bytes": shot_inside.stat().st_size if shot_inside and shot_inside.exists() else 0},
                "final": {"path": str(shot_final), "bytes": shot_final.stat().st_size if shot_final and shot_final.exists() else 0},
            },
            "game_process_cleaned": gone,
            "console_log": str(OUT_LOG),
        }
        OUT_JSON.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0 if (res["loaded"] and pass_ok and not bad) else 1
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
