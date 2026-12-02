# -*- coding: utf-8 -*-
"""R253：maze_alone 钢构走道 BOT/走台阶只读回归。

流程：
1) 备份游戏与工程 BSP/NAV/VMF；
2) 把临时探针 BSP/NAV 安装到游戏 maps，临时 VScript 装到 scripts/vscripts；
3) 单实例 1280x720 启动，先读 console 确认无致命错误；
4) 按 F9 三次生成三名 BOT，VScript 把主机钉在 z192 走道、BOT 投到低区 nav 面；
5) 30s/75s 各抓一张游戏窗口图，记录 75 秒位置日志；
6) 关闭游戏，恢复正式 BSP/NAV，删除临时脚本/cfg/探针文件。
只读回归：不改正式 VMF/BSP/NAV/材质/天气。
"""
from __future__ import annotations

import ctypes
import hashlib
import json
import re
import shutil
import subprocess
import sys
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
NUT_SRC = ROOT / "tool" / "r253_bot_probe.nut"
NUT_DST = L4D / "scripts" / "vscripts" / "r253_bot_probe.nut"
PROBE_BSP = ROOT / "maps" / "_r253_bot_probe.bsp"
PROBE_NAV = ROOT / "maps" / "_r253_bot_probe.nav"
PROJECT_BSP = ROOT / "maps" / f"{MAP}.bsp"
PROJECT_NAV = ROOT / "maps" / f"{MAP}.nav"
PROJECT_VMF = ROOT / "maps" / f"{MAP}.vmf"
CAMPAIGN_VMF = ROOT / "maps" / "campaign" / f"{MAP}.vmf"
CFG = L4D / "cfg" / "r253_bot_probe_f12.cfg"
OUT_SCREEN_30 = ROOT / "reports" / "r253_maze_alone_bot_f12_30s.png"
OUT_SCREEN_75 = ROOT / "reports" / "r253_maze_alone_bot_f12_75s.png"
OUT_CONSOLE = ROOT / "reports" / "r253_bot_probe_f12_console.log"
OUT_JSON = ROOT / "reports" / "r253_bot_probe_f12_audit.json"
OUT_MANIFEST = ROOT / "reports" / "r253_backup_manifest_f12.json"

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
    """只匹配真正影响载入/运行的错误，保留地图既有噪声不误判。"""
    return [p for p in BAD_PATTERNS if p in text]


def process_names() -> set[str]:
    """用 tasklist 读取当前进程名，避免 psutil 依赖。"""
    out = subprocess.run(["tasklist"], capture_output=True, text=True, encoding="utf-8", errors="ignore").stdout
    return {line.split()[0].lower() for line in out.splitlines() if line.strip()}


def find_window() -> int:
    """枚举标题含 Left 4 Dead 2 的顶层窗口。"""
    user32 = ctypes.windll.user32

    @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    def cb(h, _):
        title = ctypes.create_unicode_buffer(256)
        user32.GetWindowTextW(h, title, 256)
        if "Left 4 Dead 2" in title.value:
            found.append(h)
        return True

    found = []
    user32.EnumWindows(cb, 0)
    return found[0] if found else 0


def focus(hwnd: int) -> bool:
    """把游戏窗口切前台并确认前台句柄；失败则不盲按键。"""
    user32 = ctypes.windll.user32
    fg = user32.GetForegroundWindow()
    if fg != hwnd:
        target_thread = user32.GetWindowThreadProcessId(hwnd, None)
        fg_thread = user32.GetWindowThreadProcessId(fg, None)
        attached = False
        if target_thread and fg_thread and target_thread != fg_thread:
            attached = bool(user32.AttachThreadInput(fg_thread, target_thread, True))
        user32.ShowWindow(hwnd, 9)
        user32.BringWindowToTop(hwnd)
        user32.SetForegroundWindow(hwnd)
        time.sleep(0.4)
        if attached:
            user32.AttachThreadInput(fg_thread, target_thread, False)
    return user32.GetForegroundWindow() == hwnd


def tap_f12() -> None:
    """只发一次 F12，不加任何其他按键；F9 已被旧 config.cfg 占用为视图脚本。"""
    user32 = ctypes.windll.user32
    user32.keybd_event(0x7B, 0x58, 0, 0)
    time.sleep(0.08)
    user32.keybd_event(0x7B, 0x58, 2, 0)


def parse_positions(text: str) -> tuple[list[dict], list[dict]]:
    """解析 R253_POS 行，返回 host 与 bot 的位置序列。"""
    host, bots = [], []
    pat = re.compile(
        r"R253_POS t=([0-9.]+) i=(\d+) (HOST|BOT) "
        r"x=(-?[0-9.]+) y=(-?[0-9.]+) z=(-?[0-9.]+)"
    )
    for m in pat.finditer(text):
        row = {
            "t": float(m.group(1)),
            "i": int(m.group(2)),
            "tag": m.group(3),
            "x": float(m.group(4)),
            "y": float(m.group(5)),
            "z": float(m.group(6)),
        }
        (host if row["tag"] == "HOST" else bots).append(row)
    return host, bots


def main() -> int:
    started = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = Path(rf"D:\L4D2_Work\r253_bot_probe_{started}")
    backup.mkdir(parents=True, exist_ok=True)
    proc: subprocess.Popen | None = None
    restored = False
    installed = False

    # 0) 安全门：已有游戏/编译进程就退出，避免双实例或抢占内存。
    names = process_names()
    for name in ("left4dead2.exe", "vbsp.exe", "vvis.exe", "vrad.exe"):
        if name in names:
            raise RuntimeError(f"已有 {name} 在运行，拒绝启动第二实例")
    maze_vpks = [p for p in (L4D / "addons").glob("*.vpk") if "maze" in p.name.lower()]
    if maze_vpks:
        raise RuntimeError(f"addons 有 maze VPK，会覆盖 loose：{[str(p) for p in maze_vpks]}")

    # 1) 备份：游戏副本、工程 BSP/NAV、两份 VMF、探针脚本。
    backup_files = {
        "game_bsp_pre.bsp": BSP,
        "game_nav_pre.nav": NAV,
        "project_bsp_pre.bsp": PROJECT_BSP,
        "project_nav_pre.nav": PROJECT_NAV,
        "project_vmf_pre.vmf": PROJECT_VMF,
        "campaign_vmf_pre.vmf": CAMPAIGN_VMF,
        "bot_script_pre.nut": NUT_SRC,
    }
    manifest = {"started": started, "backup_dir": str(backup), "files": {}}
    for name, src in backup_files.items():
        if not src.exists():
            continue
        shutil.copy2(src, backup / name)
        manifest["files"][name] = {"src": str(src), "bytes": src.stat().st_size, "sha256": sha(src)}

    try:
        # 2) 安装临时探针 BSP/NAV 与脚本；正式工程文件不动。
        if not PROBE_BSP.exists() or not PROBE_NAV.exists():
            raise RuntimeError("探针 BSP/NAV 不存在，先跑 r253_make_probe_bsp.py")
        shutil.copy2(PROBE_BSP, BSP)
        shutil.copy2(PROBE_NAV, NAV)
        shutil.copy2(NUT_SRC, NUT_DST)
        installed = True

        # 只绑定一次 sb_add；F12 在 config.cfg 中未占用，并加 echo 证明按键到达。
        CFG.write_text(
            "// R253 TEMP BOT PROBE\n"
            'bind F12 "echo R253_KEY_F12;sv_cheats 1;director_stop;sb_add;echo R253_SB_ADD_DONE"\n',
            encoding="utf-8",
        )

        if CONSOLE.exists():
            CONSOLE.unlink()

        proc = subprocess.Popen([
            str(GAME / "left4dead2.exe"), "-game", "left4dead2",
            "-windowed", "-w", "1280", "-h", "720", "-noborder", "-novid",
            "-condebug", "-nopause", "-nocef", "-nogameoverlay",
            "+sv_cheats", "1", "+exec", CFG.name, "+map", MAP, "coop",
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

        # 3) 按键前先读 console；这是用户强约束，不能跳过。
        script_ok = False
        for _ in range(60):
            time.sleep(0.5)
            text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
            if "R253_THINK_START" in text:
                script_ok = True
                break
        if not script_ok:
            raise RuntimeError("VScript 未加载/Think 未启动")
        bad_pre = console_bad(text)
        if bad_pre:
            raise RuntimeError(f"按键前 console 有致命错误：{bad_pre}")

        # 4) 三次 F12 生成 BOT，间隔 1.2 秒；echo 会证明按键是否到达。
        hwnd = 0
        for _ in range(50):
            hwnd = find_window()
            if hwnd:
                break
            time.sleep(0.3)
        if not hwnd:
            raise RuntimeError("没找到游戏窗口")
        if not focus(hwnd):
            raise RuntimeError("游戏窗口未能切前台，拒绝盲按键")
        time.sleep(1.0)
        for _ in range(3):
            tap_f12()
            time.sleep(1.2)

        # 5) 30 秒抓第一帧，75 秒抓终帧；抓窗口不抓桌面。
        sys.path.insert(0, str(ROOT / "tool"))
        import r144_launch_capture as cap
        time.sleep(27.0)
        focus(hwnd)
        size30 = cap.screenshot(hwnd, OUT_SCREEN_30)
        time.sleep(45.0)
        focus(hwnd)
        size75 = cap.screenshot(hwnd, OUT_SCREEN_75)

        text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
        shutil.copy2(CONSOLE, OUT_CONSOLE)
        bad_post = console_bad(text)
        host, bots = parse_positions(text)
        map_lines = text.count(f"Map: {MAP}")
        script_load = text.count("R253_SCRIPT_LOAD")
        teleport_end = "R253_TELEPORT_END" in text
        key_count = text.count("R253_KEY_F12")
        sb_done = text.count("R253_SB_ADD_DONE")
        player_logs = re.findall(r"^R253_PLAYER.*$", text, flags=re.M)
        player_names = re.findall(r"R253_PLAYER i=(\d+) name=(.*?) bot=", text)

        # 6) 先杀游戏，再恢复正式副本；任何异常都在 finally 里恢复。
        proc.kill()
        proc.wait(timeout=8)
        time.sleep(2.0)
        shutil.copy2(backup / "game_bsp_pre.bsp", BSP)
        shutil.copy2(backup / "game_nav_pre.nav", NAV)
        NUT_DST.unlink(missing_ok=True)
        CFG.unlink(missing_ok=True)
        restored = True

        # 7) 统计：BOT 是否真的生成、是否登上 z>=190 的走道板。
        bot_ids = sorted({r["i"] for r in bots})
        bot_summary = {}
        for i in bot_ids:
            rows = [r for r in bots if r["i"] == i]
            if not rows:
                continue
            bot_summary[str(i)] = {
                "samples": len(rows),
                "final": rows[-1],
                "max_z": max(r["z"] for r in rows),
                "on_deck": any(r["z"] >= 190.0 and r["y"] >= 1792.0 for r in rows),
            }
        host_final = host[-1] if host else None
        pass_test = (
            script_load >= 1 and teleport_end and len(bot_ids) >= 1
            and key_count >= 1 and sb_done >= 1
            and not bad_post and any(v["on_deck"] for v in bot_summary.values())
        )

        result = {
            "map": MAP,
            "mode": "readonly_bot_stairs",
            "pass": pass_test,
            "loaded": loaded,
            "script_load": script_load,
            "teleport_end": teleport_end,
            "key_f12_count": key_count,
            "sb_add_done_count": sb_done,
            "player_names": player_names,
            "player_logs": player_logs,
            "bot_count": len(bot_ids),
            "bot_summary": bot_summary,
            "host_final": host_final,
            "console_bytes": OUT_CONSOLE.stat().st_size if OUT_CONSOLE.exists() else 0,
            "console_bad_pre": bad_pre,
            "console_bad_post": bad_post,
            "map_lines": map_lines,
            "screenshot_30": {"path": str(OUT_SCREEN_30), "size": list(size30),
                              "bytes": OUT_SCREEN_30.stat().st_size, "sha256": sha(OUT_SCREEN_30)},
            "screenshot_75": {"path": str(OUT_SCREEN_75), "size": list(size75),
                              "bytes": OUT_SCREEN_75.stat().st_size, "sha256": sha(OUT_SCREEN_75)},
            "game_bsp_restored": sha(BSP) == sha(backup / "game_bsp_pre.bsp"),
            "game_nav_restored": sha(NAV) == sha(backup / "game_nav_pre.nav"),
            "project_bsp_unchanged": sha(PROJECT_BSP) == manifest["files"]["project_bsp_pre.bsp"]["sha256"],
            "project_nav_unchanged": sha(PROJECT_NAV) == manifest["files"]["project_nav_pre.nav"]["sha256"],
            "backup_dir": str(backup),
            "backup_manifest": str(OUT_MANIFEST),
        }
        OUT_JSON.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        manifest["final"] = result
        OUT_MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if pass_test else 1

    finally:
        # 游戏/编译只关闭本轮启动的实例。
        if proc is not None and proc.poll() is None:
            proc.kill()
            try:
                proc.wait(timeout=8)
            except Exception:
                pass
        # 恢复正式游戏副本；若备份存在且尚未恢复。
        if installed and not restored:
            try:
                if (backup / "game_bsp_pre.bsp").exists():
                    shutil.copy2(backup / "game_bsp_pre.bsp", BSP)
                if (backup / "game_nav_pre.nav").exists():
                    shutil.copy2(backup / "game_nav_pre.nav", NAV)
                NUT_DST.unlink(missing_ok=True)
                CFG.unlink(missing_ok=True)
            except Exception as exc:
                print("RESTORE_FAILED", exc, file=sys.stderr)
        # 无论成功失败，都保留备份目录，供下一轮追溯。


if __name__ == "__main__":
    raise SystemExit(main())
