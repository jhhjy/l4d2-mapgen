# -*- coding: utf-8 -*-
"""elevator_test4 自动功能验收：载入、拍照、读 console、判定四段行程。

规则：
  * 只启动一个游戏实例；已有 left4dead2/vbsp/vvis/vrad 就拒绝运行。
  * 等 Map 载入后再等脚本的 BOARD/SETTLE/结果；截图不拍加载画面。
  * 1280×720 单窗口，不切菜单，不拍桌面。
  * 结束关闭游戏，保留 console.log 与截图证据。
"""
from __future__ import annotations

import hashlib
import json
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
L4D = GAME / "left4dead2"
MAP = "elevator_test4"
CONSOLE = L4D / "console.log"
CFG = L4D / "cfg" / "elevator_test4_smoke.cfg"
SHOT_DIR = ROOT / "reports" / "elevator_test4"
OUT_LOG = ROOT / "reports" / "elevator_test4_console.log"
OUT_JSON = ROOT / "reports" / "elevator_test4_smoke.json"
BAD = (
    "FATAL ERROR",
    "Engine Error",
    "Executable crashed",
    "Unable to load",
    "Failed to load",
    "not precached",
    "missing stringtable dictionary",
)


def sha(path: Path) -> str:
    """大写 SHA256；文件不存在返回空串。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper() if path.exists() else ""


def task_has(name: str) -> bool:
    """tasklist 里是否有指定进程。"""
    out = subprocess.run(
        ["tasklist"], capture_output=True, text=True, encoding="utf-8", errors="ignore"
    ).stdout.lower()
    return name.lower() in out


def wait_line(marker: str, timeout: float, poll: float = 0.4) -> tuple[bool, str]:
    """等 console 出现 marker，返回（是否出现，最新文本）。"""
    end = time.time() + timeout
    while time.time() < end:
        time.sleep(poll)
        if CONSOLE.exists():
            text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
            if marker in text:
                return True, text
    return False, CONSOLE.read_text(encoding="utf-8", errors="ignore") if CONSOLE.exists() else ""


def main() -> int:
    """载入测试图并完成四段电梯验收。"""
    proc = None
    try:
        # 0. 单实例检查：编译/游戏残留会污染内存与窗口。
        for name in ("left4dead2.exe", "vbsp.exe", "vvis.exe", "vrad.exe"):
            if task_has(name):
                raise RuntimeError(f"已有 {name} 在运行，拒绝启动第二实例")

        SHOT_DIR.mkdir(parents=True, exist_ok=True)
        for old in SHOT_DIR.glob("elevator_test4_*.png"):
            old.unlink(missing_ok=True)
        CONSOLE.unlink(missing_ok=True)
        CFG.parent.mkdir(parents=True, exist_ok=True)
        CFG.write_text(
            "// elevator_test4 smoke\n"
            "sv_cheats 1\n"
            "r_drawviewmodel 0\n"
            "director_stop\n",
            encoding="utf-8",
        )

        # 1. 启动单实例，窗口 1280×720，不打开控制台窗口，只写 console.log。
        proc = subprocess.Popen([
            str(GAME / "left4dead2.exe"),
            "-game", "left4dead2",
            "-windowed", "-w", "1280", "-h", "720", "-noborder",
            "-novid", "-condebug", "-nopause", "-nocef", "-nogameoverlay",
            "+exec", CFG.name, "+map", MAP,
        ], cwd=str(GAME))

        # 2. 等 Map 载入，再等脚本 BOARD/SETTLE。
        ok, text = wait_line(f"Map: {MAP}", 150)
        if not ok:
            raise RuntimeError("测试图未载入（console 未见 Map: elevator_test4）")
        ok, text = wait_line("ELEV_TEST4 SETTLE", 45)
        if not ok:
            raise RuntimeError("VScript 未进入 SETTLE（脚本或实体链路异常）")

        sys.path.insert(0, str(ROOT / "tool"))
        import r144_launch_capture as cap

        hwnd = 0
        for _ in range(40):
            hwnd = cap.find_window()
            if hwnd:
                break
            time.sleep(0.3)
        if not hwnd:
            raise RuntimeError("未找到 Left 4 Dead 2 窗口")
        cap.focus(hwnd)
        time.sleep(0.8)

        # 3. 站稳后先拍一张轿厢内；再等到顶层拍顶层现场。
        shot_inside = SHOT_DIR / "elevator_test4_inside.png"
        size_inside = cap.screenshot(hwnd, shot_inside)

        ok, text = wait_line("ELEV_TEST4 AFTER_UP", 25)
        if not ok:
            raise RuntimeError("脚本未走到 AFTER_UP")
        shot_top = SHOT_DIR / "elevator_test4_top.png"
        size_top = cap.screenshot(hwnd, shot_top)

        # 4. 等最终判定；即使失败也保留现场。
        ok, text = wait_line("ELEV_TEST4_RESULT", 30)
        if not ok:
            raise RuntimeError("脚本未给出 ELEV_TEST4_RESULT")
        shot_final = SHOT_DIR / "elevator_test4_final.png"
        size_final = cap.screenshot(hwnd, shot_final)
        time.sleep(0.4)

        text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
        OUT_LOG.write_text(text, encoding="utf-8", errors="ignore")
        bad = [p for p in BAD if p in text]
        result_line = next((ln.strip() for ln in text.splitlines() if "ELEV_TEST4_RESULT" in ln), "")
        result_pass = "ELEV_TEST4_RESULT PASS" in result_line
        check_lines = [ln.strip() for ln in text.splitlines() if "ELEV_TEST4 CHECK_" in ln]

        # 5. 关游戏，确认进程清理。
        if proc is not None and proc.poll() is None:
            proc.kill()
            proc.wait(timeout=8)
        time.sleep(1.0)
        game_gone = not task_has("left4dead2.exe")
        CFG.unlink(missing_ok=True)

        game_bsp = L4D / "maps" / f"{MAP}.bsp"
        game_nut = L4D / "scripts" / "vscripts" / f"{MAP}.nut"
        res = {
            "map": MAP,
            "loaded": f"Map: {MAP}" in text,
            "result": result_line,
            "result_pass": result_pass,
            "checks": check_lines,
            "bad_console": bad,
            "console_lines": [ln.strip() for ln in text.splitlines() if "ELEV_TEST4" in ln][-30:],
            "game_bsp_bytes": game_bsp.stat().st_size if game_bsp.exists() else 0,
            "game_bsp_sha256": sha(game_bsp),
            "game_nut_bytes": game_nut.stat().st_size if game_nut.exists() else 0,
            "game_nut_sha256": sha(game_nut),
            "shots": {
                "inside": {"path": str(shot_inside), "size": list(size_inside),
                           "bytes": shot_inside.stat().st_size if shot_inside.exists() else 0,
                           "sha256": sha(shot_inside)},
                "top": {"path": str(shot_top), "size": list(size_top),
                        "bytes": shot_top.stat().st_size if shot_top.exists() else 0,
                        "sha256": sha(shot_top)},
                "final": {"path": str(shot_final), "size": list(size_final),
                          "bytes": shot_final.stat().st_size if shot_final.exists() else 0,
                          "sha256": sha(shot_final)},
            },
            "game_process_cleaned": game_gone,
            "cfg_cleaned": not CFG.exists(),
            "console_log": str(OUT_LOG),
        }
        OUT_JSON.write_text(json.dumps(res, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(res, ensure_ascii=False, indent=2))
        return 0 if (res["loaded"] and result_pass and not bad) else 1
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
