# -*- coding: utf-8 -*-
"""R267：maze_c3 西台定向 BOT 回归（只读，不生成/不改正式 NAV）。

流程：
1) 安装 _R267_bot_probe.bsp 与已对齐 header 的 NAV；不执行 nav_generate；
2) 先等地图与 VScript 载入，读 console 确认无致命错误，才按一次 F12；
3) F12 只执行 sb_add；VScript 把主机钉在西台面，3 名 BOT 从西台北侧
   地面释放，观察它们能否沿既有 NAV 走上西台；
4) 抓 30/75 秒窗口图，解析 R267_POS；正式 VMF/BSP/NAV 一字节不动。
"""
from __future__ import annotations

import ctypes
import hashlib
import json
import re
import shutil
import struct
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
L4D = GAME / "left4dead2"
PROBE_MAP = "_R267_bot_probe"
FORMAL_MAP = "maze_c3"
PROBE_BSP_SRC = ROOT / "maps" / f"{PROBE_MAP}.bsp"
PROBE_NAV_SRC = ROOT / "maps" / f"{PROBE_MAP}.nav"
GAME_BSP = L4D / "maps" / f"{PROBE_MAP}.bsp"
GAME_NAV = L4D / "maps" / f"{PROBE_MAP}.nav"
FORMAL_BSP = ROOT / "maps" / f"{FORMAL_MAP}.bsp"
FORMAL_NAV = ROOT / "maps" / f"{FORMAL_MAP}.nav"
GAME_FORMAL_BSP = L4D / "maps" / f"{FORMAL_MAP}.bsp"
GAME_FORMAL_NAV = L4D / "maps" / f"{FORMAL_MAP}.nav"
NUT_SRC = ROOT / "tool" / "r267_bot_probe.nut"
NUT_DST = L4D / "scripts" / "vscripts" / "r267_bot_probe.nut"
CFG = L4D / "cfg" / "r267_bot_probe.cfg"
CONSOLE = L4D / "console.log"
OUT_30 = ROOT / "reports" / "R267_maze_c3_westdeck_bot_30s.png"
OUT_75 = ROOT / "reports" / "R267_maze_c3_westdeck_bot_75s.png"
OUT_CONSOLE = ROOT / "reports" / "R267_maze_c3_westdeck_bot_console.log"
OUT_JSON = ROOT / "reports" / "R267_maze_c3_westdeck_bot_audit.json"
OUT_MANIFEST = ROOT / "reports" / "R267_bot_manifest.json"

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
    "Map coordinate extents are too large",
)


def sha(path: Path) -> str:
    """返回大写 SHA256；不存在返回空串。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper() if path.exists() else ""


def console_bad(text: str) -> list[str]:
    """只匹配真正影响载入/运行的错误。"""
    return [p for p in BAD_PATTERNS if p in text]


def process_names() -> set[str]:
    """读取进程名，拒绝双实例/编译并行。"""
    out = subprocess.run(["tasklist"], capture_output=True, text=True, encoding="utf-8", errors="ignore").stdout
    return {line.split()[0].lower() for line in out.splitlines() if line.strip()}


def find_window() -> int:
    """找 Left 4 Dead 2 顶层窗口。"""
    user32 = ctypes.windll.user32
    found = []

    @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    def cb(h, _):
        title = ctypes.create_unicode_buffer(256)
        user32.GetWindowTextW(h, title, 256)
        if "Left 4 Dead 2" in title.value:
            found.append(h)
        return True

    user32.EnumWindows(cb, 0)
    return found[0] if found else 0


def focus(hwnd: int) -> bool:
    """把游戏窗口切到前台并核对；失败不盲按键。"""
    user32 = ctypes.windll.user32
    fg = user32.GetForegroundWindow()
    if fg == hwnd:
        return True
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
    """按一次 F12；只用于 sb_add，不触发 nav_generate。"""
    user32 = ctypes.windll.user32
    user32.keybd_event(0x7B, 0x58, 0, 0)
    time.sleep(0.08)
    user32.keybd_event(0x7B, 0x58, 2, 0)


def parse_positions(text: str):
    """解析 R267_POS，返回 host 与 bots 的采样列表。"""
    host, bots = [], []
    pat = re.compile(
        r"R267_POS t=([0-9.]+) i=(\d+) (HOST|BOT) "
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


def on_westdeck(row: dict) -> bool:
    """判断采样是否在西台面：x1696..1840 / y1468..1600 / z24 左右。"""
    return (
        1696 <= row["x"] <= 1840
        and 1468 <= row["y"] <= 1600
        and 23.0 <= row["z"] <= 27.0
    )


def main() -> int:
    """执行一次单实例定向 BOT 回归。"""
    started = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = ROOT / "reports" / f"R267_bot_backup_{started}"
    backup.mkdir(parents=True, exist_ok=True)
    proc = None
    installed = False
    restored = False

    names = process_names()
    for name in ("left4dead2.exe", "vbsp.exe", "vvis.exe", "vrad.exe"):
        if name in names:
            raise RuntimeError(f"已有 {name} 在运行，拒绝启动第二实例")
    maze_vpks = [p for p in (L4D / "addons").glob("*.vpk") if "maze" in p.name.lower()]
    if maze_vpks:
        raise RuntimeError(f"addons 有 maze VPK，会覆盖 loose：{[str(p) for p in maze_vpks]}")

    if not PROBE_BSP_SRC.exists() or not PROBE_NAV_SRC.exists():
        raise RuntimeError("探针 BSP/NAV 缺失，先跑 r267_make_probe.py")

    manifest = {
        "started": started,
        "backup_dir": str(backup),
        "probe_bsp_source": {"bytes": PROBE_BSP_SRC.stat().st_size, "sha256": sha(PROBE_BSP_SRC)},
        "probe_nav_source": {"bytes": PROBE_NAV_SRC.stat().st_size, "sha256": sha(PROBE_NAV_SRC)},
        "formal_bsp_pre": {"bytes": FORMAL_BSP.stat().st_size, "sha256": sha(FORMAL_BSP)},
        "formal_nav_pre": {"bytes": FORMAL_NAV.stat().st_size, "sha256": sha(FORMAL_NAV)},
        "game_formal_bsp_pre": {"bytes": GAME_FORMAL_BSP.stat().st_size, "sha256": sha(GAME_FORMAL_BSP)},
        "game_formal_nav_pre": {"bytes": GAME_FORMAL_NAV.stat().st_size, "sha256": sha(GAME_FORMAL_NAV)},
    }
    for name, src in {
        "probe_bsp": PROBE_BSP_SRC,
        "probe_nav": PROBE_NAV_SRC,
        "formal_bsp_pre": FORMAL_BSP,
        "formal_nav_pre": FORMAL_NAV,
        "game_formal_bsp_pre": GAME_FORMAL_BSP,
        "game_formal_nav_pre": GAME_FORMAL_NAV,
    }.items():
        shutil.copy2(src, backup / name)
    shutil.copy2(NUT_SRC, backup / "r267_bot_probe.nut")
    OUT_MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    try:
        shutil.copy2(PROBE_BSP_SRC, GAME_BSP)
        shutil.copy2(PROBE_NAV_SRC, GAME_NAV)
        shutil.copy2(NUT_SRC, NUT_DST)
        installed = True

        CFG.write_text(
            "// R267 TEMP WESTDECK BOT PROBE: only sb_add, never nav_generate\n"
            'bind F12 "echo R267_KEY_F12;sv_cheats 1;sb_add;sb_add;sb_add;echo R267_SB_ADD_DONE"\n'
            "r_drawviewmodel 0\n"
            "cl_showpos 1\n"
            "director_stop\n",
            encoding="utf-8",
        )
        CONSOLE.unlink(missing_ok=True)

        proc = subprocess.Popen([
            str(GAME / "left4dead2.exe"), "-game", "left4dead2",
            "-windowed", "-w", "1280", "-h", "720", "-noborder", "-novid",
            "-condebug", "-nopause", "-nocef", "-nogameoverlay",
            "+sv_cheats", "1", "+exec", CFG.name, "+map", PROBE_MAP, "coop",
        ], cwd=str(GAME))

        loaded = False
        script_ok = False
        text = ""
        for _ in range(300):
            time.sleep(0.5)
            if CONSOLE.exists():
                text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
                loaded = f"Map: {PROBE_MAP}" in text
                script_ok = "R267_THINK_START" in text
                if loaded and script_ok:
                    break
        if not loaded:
            raise RuntimeError("探针地图没载入")
        if not script_ok:
            raise RuntimeError("VScript 未加载/Think 未启动")
        bad_pre = console_bad(text)
        if bad_pre:
            raise RuntimeError(f"按键前 console 有致命错误：{bad_pre}")

        hwnd = 0
        for _ in range(60):
            hwnd = find_window()
            if hwnd:
                break
            time.sleep(0.3)
        if not hwnd:
            raise RuntimeError("没找到游戏窗口")
        if not focus(hwnd):
            raise RuntimeError("游戏窗口未能切前台，拒绝盲按键")
        time.sleep(1.0)
        tap_f12()
        key_seen = False
        for _ in range(30):
            time.sleep(0.3)
            text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
            if "R267_KEY_F12" in text:
                key_seen = True
                break
        if not key_seen:
            focus(hwnd)
            tap_f12()
            time.sleep(1.0)
            text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
            key_seen = "R267_KEY_F12" in text
        if not key_seen:
            raise RuntimeError("F12 未触发，拒绝继续盲等")

        sb_done = False
        for _ in range(180):
            time.sleep(0.5)
            text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
            sb_done = "R267_SB_ADD_DONE" in text
            if sb_done:
                break

        # sb_add 有时分帧生成 BOT；等到 host+3 到齐再开始计时，
        # 避免把晚生成的 BOT 出生点当成寻路失败。
        full_team = False
        for _ in range(180):
            time.sleep(0.5)
            text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
            full_team = "R267_FULL_TEAM" in text
            if full_team:
                break

        sys.path.insert(0, str(ROOT / "tool"))
        import r144_launch_capture as cap
        time.sleep(25.0)
        focus(hwnd)
        size30 = cap.screenshot(hwnd, OUT_30)
        time.sleep(45.0)
        focus(hwnd)
        size75 = cap.screenshot(hwnd, OUT_75)

        text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
        shutil.copy2(CONSOLE, OUT_CONSOLE)
        bad_post = console_bad(text)
        host, bots = parse_positions(text)
        bot_ids = sorted({r["i"] for r in bots})
        target_ids = bot_ids[:3]
        bot_summary = {}
        on_deck_count = 0
        for i in bot_ids:
            rows = [r for r in bots if r["i"] == i]
            if not rows:
                continue
            sample_on_deck = any(on_westdeck(r) for r in rows)
            if sample_on_deck and i in target_ids:
                on_deck_count += 1
            bot_summary[str(i)] = {
                "samples": len(rows),
                "final": rows[-1],
                "max_z": max(r["z"] for r in rows),
                "on_westdeck": sample_on_deck,
                "on_westdeck_samples": sum(1 for r in rows if on_westdeck(r)),
            }

        host_final = host[-1] if host else None
        map_names = re.findall(r"^Map:\s*(\S+)", text, re.M)
        wrong_maps = sorted({n for n in map_names if n != PROBE_MAP})
        wrong_map = bool(wrong_maps)
        host_changelevel = text.count("Host_Changelevel")
        nav_area_lines = [line.strip() for line in text.splitlines() if "R267_NAVAREA" in line]
        nav_path_lines = [line.strip() for line in text.splitlines() if "R267_NAVPATH" in line]
        nav_query_ok = any("tag=west_deck " in line and " id=" in line for line in nav_area_lines)
        path_ok = any(
            "tag=ground_to_westdeck" in line and "ok=true" in line and "count=" in line
            and "count=0" not in line
            for line in nav_path_lines
        )
        bot_pass = (
            host_final is not None
            and len(target_ids) >= 3
            and on_deck_count >= 3
            and not wrong_map
        )
        pass_test = (
            loaded and key_seen and sb_done and full_team
            and not bad_pre and not bad_post
            and host_final is not None and nav_query_ok and path_ok
            and bot_pass and not wrong_map
        )

        proc.kill()
        proc.wait(timeout=8)
        time.sleep(2.0)
        probe_nav_header = struct.unpack_from("<I", PROBE_NAV_SRC.read_bytes(), 12)[0]
        formal_nav_header = struct.unpack_from("<I", FORMAL_NAV.read_bytes(), 12)[0]

        result = {
            "round": "R267",
            "map": FORMAL_MAP,
            "mode": "readonly_targeted_westdeck_bot_probe",
            "pass": pass_test,
            "bot_pass": bot_pass,
            "nav_query_ok": nav_query_ok,
            "path_ok": path_ok,
            "console_bad_pre": bad_pre,
            "console_bad_post": bad_post,
            "sb_add_done": sb_done,
            "full_team": full_team,
            "key_f12_count": text.count("R267_KEY_F12"),
            "bot_ids_all": bot_ids,
            "bot_ids": target_ids,
            "bots_on_westdeck": on_deck_count,
            "bot_summary": bot_summary,
            "host_final": host_final,
            "map_names": map_names,
            "wrong_maps": wrong_maps,
            "wrong_map": wrong_map,
            "host_changelevel_count": host_changelevel,
            "nav_area_lines": nav_area_lines,
            "nav_path_lines": nav_path_lines,
            "probe_nav_bytes": PROBE_NAV_SRC.stat().st_size,
            "probe_nav_sha256": sha(PROBE_NAV_SRC),
            "probe_nav_header": probe_nav_header,
            "formal_nav_bytes": FORMAL_NAV.stat().st_size,
            "formal_nav_sha256": sha(FORMAL_NAV),
            "formal_nav_header": formal_nav_header,
            "formal_bsp_bytes": FORMAL_BSP.stat().st_size,
            "formal_bsp_sha256": sha(FORMAL_BSP),
            "game_formal_bsp_sha256": sha(GAME_FORMAL_BSP),
            "game_formal_nav_sha256": sha(GAME_FORMAL_NAV),
            "project_bsp_unchanged": sha(FORMAL_BSP) == manifest["formal_bsp_pre"]["sha256"],
            "formal_nav_unchanged": sha(FORMAL_NAV) == manifest["formal_nav_pre"]["sha256"],
            "screenshot_30": {"path": str(OUT_30), "size": list(size30), "bytes": OUT_30.stat().st_size, "sha256": sha(OUT_30)},
            "screenshot_75": {"path": str(OUT_75), "size": list(size75), "bytes": OUT_75.stat().st_size, "sha256": sha(OUT_75)},
            "console_bytes": OUT_CONSOLE.stat().st_size,
            "backup_dir": str(backup),
        }
        OUT_JSON.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        manifest["result"] = result
        OUT_MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if pass_test else 1

    finally:
        if proc is not None and proc.poll() is None:
            proc.kill()
            try:
                proc.wait(timeout=8)
            except Exception:
                pass
        if installed and not restored:
            try:
                GAME_BSP.unlink(missing_ok=True)
                GAME_NAV.unlink(missing_ok=True)
                NUT_DST.unlink(missing_ok=True)
                CFG.unlink(missing_ok=True)
            except Exception as exc:
                print("RESTORE_FAILED", exc, file=sys.stderr)


if __name__ == "__main__":
    raise SystemExit(main())
