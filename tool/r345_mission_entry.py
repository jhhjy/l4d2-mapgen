# -*- coding: utf-8 -*-
"""R345：启动到主菜单（不带 +map），抓 console 里 MissionManager 的扫描结果。

为什么这么做：
  静态审计只能证明 mission 文件格式合法（Name 全字母数字、Map 都能解析到 bsp）；
  但 R340 踩过「Name 带下划线被引擎拒绝注册」的坑——那条结论正是从 console 里
  的 MissionManager 日志里读出来的。所以战役入口能不能真的注册，必须看引擎自己
  怎么说，不能靠推断。

流程：
  1) 清掉旧 console.log（避免上一轮残留干扰判断）；
  2) 以「无 +map」方式启动到主菜单，让引擎在启动阶段扫描 missions；
  3) 等 45 秒，把 console.log 里所有 Mission 相关行抓出来；
  4) 收起游戏（taskkill /T），释放内存；
  5) 打印 MISSION_LINES / REJECT_LINES / all15 命中情况，供上层判据。
"""
from __future__ import annotations

import re
import subprocess
import time
from pathlib import Path

import r144_launch_capture as cap

OUT_DIR = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports")
WAIT_SCAN_S = 45.0


def mission_lines(text: str) -> list[str]:
    """抓出所有提到 mission 的行（大小写不敏感），保留原文。"""
    out = []
    for line in text.splitlines():
        if re.search(r"mission", line, re.I):
            out.append(line.strip())
    return out


def main() -> int:
    """启动主菜单、抓 mission 扫描日志、收尾。"""
    log = cap.LOG
    if log.exists():
        log.unlink()
    if cap.find_window():
        print("GAME_ALREADY_RUNNING_ABORT")
        return 5

    proc = subprocess.Popen(
        [str(cap.EXE), "-novid", "-console", "-condebug", "-windowed", "-w", "1280", "-h", "720"],
        cwd=str(cap.GAME_DIR),
    )
    print(f"PID={proc.pid}")

    hwnd = 0
    for _ in range(120):
        hwnd = cap.find_window()
        if hwnd:
            break
        time.sleep(0.6)
    if not hwnd:
        print("NO_GAME_WINDOW")
        return 2
    print(f"WINDOW_OK={hwnd}")

    # 主菜单加载 + mission 扫描需要时间，给足 45 秒
    time.sleep(WAIT_SCAN_S)

    text = log.read_text(encoding="utf-8", errors="ignore") if log.exists() else ""
    lines = mission_lines(text)
    rejects = [ln for ln in lines if "alphanumeric" in ln.lower() or "only" in ln.lower()]
    hits = [ln for ln in lines if "all15" in ln.lower()]

    print(f"CONSOLE_BYTES={log.stat().st_size if log.exists() else 0}")
    print(f"MISSION_LINES={len(lines)} REJECT_LINES={len(rejects)} ALL15_HITS={len(hits)}")
    for ln in lines[:40]:
        print("ML| " + ln)
    for ln in rejects[:20]:
        print("RJ| " + ln)

    # 存档原始 console 片段，供复核
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    (OUT_DIR / "r345_mission_menu_console.txt").write_text(
        "\n".join(lines), encoding="utf-8"
    )

    subprocess.run(["taskkill", "/PID", str(proc.pid), "/T", "/F"], capture_output=True)
    for _ in range(20):
        if not cap.find_window():
            break
        time.sleep(0.5)
    print("GAME_CLOSED=" + ("1" if not cap.find_window() else "0"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())