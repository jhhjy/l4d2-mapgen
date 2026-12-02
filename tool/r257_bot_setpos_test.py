# -*- coding: utf-8 -*-
"""R257 第三步：不用 VScript 移动任何人。

流程：
1) 预载候选 NAV；2) 探针 BSP 只装只读位置脚本；
3) 控制台 setpos 把本地人类放上 z400 检修台；
4) sb_add 出 3 名 BOT，让 BOT 自己从屋顶地面寻路上台；
5) 75 秒实拍 + 每秒位置，判断 2/3 是否真正上 z400。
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
PROBE_MAP = "_r257_bot_probe"
FORMAL_MAP = "skyscraper_c2"
PROBE_BSP_SRC = ROOT / "maps" / f"{PROBE_MAP}.bsp"
PROBE_NAV_SRC = ROOT / "maps" / f"{PROBE_MAP}.nav"
GAME_BSP = L4D / "maps" / f"{PROBE_MAP}.bsp"
GAME_NAV = L4D / "maps" / f"{PROBE_MAP}.nav"
FORMAL_BSP = ROOT / "maps" / "campaign" / f"{FORMAL_MAP}.bsp"
GAME_FORMAL_BSP = L4D / "maps" / f"{FORMAL_MAP}.bsp"
GAME_FORMAL_NAV = L4D / "maps" / f"{FORMAL_MAP}.nav"
POS_NUT_SRC = ROOT / "tool" / "r257_pos_probe.nut"
NUT_DST = L4D / "scripts" / "vscripts" / "r257_bot_probe.nut"
CFG = L4D / "cfg" / "r257_bot_setpos.cfg"
CONSOLE = L4D / "console.log"
OUT_30 = ROOT / "reports" / "r257_skyscraper_c2_setpos_30s.png"
OUT_75 = ROOT / "reports" / "r257_skyscraper_c2_setpos_75s.png"
OUT_CONSOLE = ROOT / "reports" / "r257_skyscraper_c2_setpos_console.log"
OUT_JSON = ROOT / "reports" / "r257_skyscraper_c2_setpos_audit.json"
OUT_MANIFEST = ROOT / "reports" / "r257_setpos_manifest.json"

BAD_PATTERNS = (
    "FATAL ERROR", "Engine Error", "Executable crashed", "missing stringtable dictionary",
    "Unable to load", "Failed to load", "Material not found", "not precached",
    "CModelLoader", "Map coordinate extents are too large",
)


def sha(path: Path) -> str:
    """返回大写 SHA256；不存在返回空串。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper() if path.exists() else ""


def console_bad(text: str) -> list[str]:
    """只匹配跑图级致命错误。"""
    return [p for p in BAD_PATTERNS if p in text]


def process_names() -> set[str]:
    """用 tasklist 读进程名。"""
    out = subprocess.run(["tasklist"], capture_output=True, text=True, encoding="utf-8", errors="ignore").stdout
    return {line.split()[0].lower() for line in out.splitlines() if line.strip()}


def find_window() -> int:
    """只找标题含 Left 4 Dead 2 的顶层窗口。"""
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
    """切前台并核对前台句柄；失败不盲按键。"""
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


def tap_key(vk: int) -> None:
    """单键按下-抬起。"""
    user32 = ctypes.windll.user32
    user32.keybd_event(vk, 0x43, 0, 0)
    time.sleep(0.08)
    user32.keybd_event(vk, 0x43, 2, 0)


def parse_positions(text: str):
    """解析只读位置脚本。"""
    rows = []
    pat = re.compile(
        r"R257_POS2 t=([0-9.]+) i=(\d+) name=(.*?) "
        r"x=(-?[0-9.]+) y=(-?[0-9.]+) z=(-?[0-9.]+)"
    )
    for m in pat.finditer(text):
        rows.append({
            "t": float(m.group(1)), "i": int(m.group(2)), "name": m.group(3),
            "x": float(m.group(4)), "y": float(m.group(5)), "z": float(m.group(6)),
        })
    return rows


def on_deck(row: dict) -> bool:
    """R251 主台 z400 严格范围。"""
    if row["z"] < 399.0 or row["z"] > 401.5:
        return False
    return -3139.0 <= row["x"] <= -3057.0 and -333.0 <= row["y"] <= -238.0


def on_top(row: dict) -> bool:
    """z400 顶层表面，含北踏步上方边界。"""
    if row["z"] < 399.0 or row["z"] > 401.5:
        return False
    return -3139.0 <= row["x"] <= -3057.0 and -333.0 <= row["y"] <= -224.0


def main() -> int:
    """执行 setpos + 3 BOT 实拍测试，不写回正式 NAV。"""
    started = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = ROOT / "reports" / f"r257_setpos_backup_{started}"
    backup.mkdir(parents=True, exist_ok=True)
    proc = None
    installed = False
    restored = False

    names = process_names()
    for name in ("left4dead2.exe", "vbsp.exe", "vvis.exe", "vrad.exe"):
        if name in names:
            raise RuntimeError(f"已有 {name} 在运行，拒绝启动第二实例")
    sky_vpks = [p for p in (L4D / "addons").glob("*.vpk") if "skyscraper" in p.name.lower()]
    if sky_vpks:
        raise RuntimeError(f"addons 有 skyscraper VPK：{[str(p) for p in sky_vpks]}")
    if not PROBE_BSP_SRC.exists() or not PROBE_NAV_SRC.exists():
        raise RuntimeError("探针 BSP/NAV 不存在，先跑第一步")

    manifest = {
        "started": started,
        "backup_dir": str(backup),
        "probe_bsp": {"bytes": PROBE_BSP_SRC.stat().st_size, "sha256": sha(PROBE_BSP_SRC)},
        "probe_nav": {"bytes": PROBE_NAV_SRC.stat().st_size, "sha256": sha(PROBE_NAV_SRC)},
        "formal_bsp": {"bytes": FORMAL_BSP.stat().st_size, "sha256": sha(FORMAL_BSP)},
        "game_formal_nav_pre": {"bytes": GAME_FORMAL_NAV.stat().st_size, "sha256": sha(GAME_FORMAL_NAV)},
        "game_formal_bsp_pre": {"bytes": GAME_FORMAL_BSP.stat().st_size, "sha256": sha(GAME_FORMAL_BSP)},
    }
    for name, src in {
        "probe_bsp": PROBE_BSP_SRC,
        "probe_nav": PROBE_NAV_SRC,
        "game_formal_nav_pre": GAME_FORMAL_NAV,
        "game_formal_bsp_pre": GAME_FORMAL_BSP,
    }.items():
        shutil.copy2(src, backup / name)
    shutil.copy2(POS_NUT_SRC, backup / "r257_pos_probe.nut")
    OUT_MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    try:
        shutil.copy2(PROBE_BSP_SRC, GAME_BSP)
        # 候选 NAV 头写探针 BSP 大小，才能被游戏接受。
        nav_bytes = bytearray(PROBE_NAV_SRC.read_bytes())
        struct.pack_into("<I", nav_bytes, 12, PROBE_BSP_SRC.stat().st_size)
        GAME_NAV.write_bytes(nav_bytes)
        shutil.copy2(POS_NUT_SRC, NUT_DST)
        installed = True

        # F10 把本地人类放上 z400；F12 再加 3 名 BOT，让它们自己寻路。
        CFG.write_text(
            "// R257 SETPOS: human on deck, bots path naturally\n"
            'bind F10 "echo R257_SETPOS_KEY;setpos -3095 -315 400;setang 10 90 0;echo R257_SETPOS_DONE"\n'
            'bind F12 "echo R257_SETPOS_SBADD;sb_add;sb_add;sb_add;echo R257_SETPOS_SBADD_DONE"\n'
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
                script_ok = "R257_POS_THINK_START" in text
                if loaded and script_ok:
                    break
        if not loaded:
            raise RuntimeError("探针图未载入")
        if not script_ok:
            raise RuntimeError("只读位置脚本未启动")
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
        tap_key(0x79)  # F10 = setpos
        time.sleep(1.2)
        text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
        setpos_seen = "R257_SETPOS_DONE" in text
        if not setpos_seen:
            raise RuntimeError("F10 setpos 未触发")

        tap_key(0x7B)  # F12 = sb_add 三次
        time.sleep(1.0)
        text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
        sbadd_seen = "R257_SETPOS_SBADD_DONE" in text
        if not sbadd_seen:
            raise RuntimeError("F12 sb_add 未触发")

        sys.path.insert(0, str(ROOT / "tool"))
        import r144_launch_capture as cap
        time.sleep(28.0)
        focus(hwnd)
        size30 = cap.screenshot(hwnd, OUT_30)
        time.sleep(45.0)
        focus(hwnd)
        size75 = cap.screenshot(hwnd, OUT_75)

        text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
        shutil.copy2(CONSOLE, OUT_CONSOLE)
        bad_post = console_bad(text)
        rows = parse_positions(text)
        names = []
        for r in rows:
            if r["name"] not in names:
                names.append(r["name"])
        # 人类是地图开始时唯一玩家；若已有 BOT，按角色名排除。
        human_name = names[0] if names else "?"
        character_names = {"Coach", "Ellis", "Nick", "Rochelle", "Zoey", "Louis", "Bill", "Francis"}
        bot_names = [n for n in names if n != human_name and n not in character_names]
        if not bot_names:
            bot_names = [n for n in names if n != human_name]

        human_rows = [r for r in rows if r["name"] == human_name]
        human_final = human_rows[-1] if human_rows else None
        bot_summary = {}
        on_deck_count = 0
        on_top_count = 0
        for n in bot_names:
            rs = [r for r in rows if r["name"] == n]
            if not rs:
                continue
            d = any(on_deck(r) for r in rs)
            t = any(on_top(r) for r in rs)
            if d:
                on_deck_count += 1
            if t:
                on_top_count += 1
            bot_summary[n] = {
                "samples": len(rs),
                "final": rs[-1],
                "max_z": max(r["z"] for r in rs),
                "on_deck": d,
                "on_top": t,
            }

        map_names = re.findall(r"^Map:\s*(\S+)", text, re.M)
        wrong_maps = sorted({n for n in map_names if n != PROBE_MAP})
        wrong_map = bool(wrong_maps)

        human_on_deck = bool(human_final and on_deck(human_final))
        bot_pass = len(bot_names) >= 3 and on_deck_count >= 2 and human_on_deck
        top_pass = len(bot_names) >= 3 and on_top_count >= 2 and human_on_deck
        pass_test = bot_pass and not bad_pre and not bad_post and not wrong_map

        proc.kill()
        proc.wait(timeout=8)
        time.sleep(2.0)
        GAME_BSP.unlink(missing_ok=True)
        GAME_NAV.unlink(missing_ok=True)
        NUT_DST.unlink(missing_ok=True)
        CFG.unlink(missing_ok=True)
        restored = True

        result = {
            "round": "R257-setpos",
            "map": FORMAL_MAP,
            "mode": "setpos_human_on_deck_sbadd3_natural_bot_path",
            "pass": pass_test,
            "bot_pass": bot_pass,
            "top_pass": top_pass,
            "human_on_deck": human_on_deck,
            "console_bad_pre": bad_pre,
            "console_bad_post": bad_post,
            "setpos_seen": setpos_seen,
            "sbadd_seen": sbadd_seen,
            "human_name": human_name,
            "bot_names": bot_names,
            "bots_on_deck": on_deck_count,
            "bots_on_top": on_top_count,
            "bot_summary": bot_summary,
            "human_final": human_final,
            "names": names,
            "map_names": map_names,
            "wrong_map": wrong_map,
            "probe_nav_bytes": PROBE_NAV_SRC.stat().st_size,
            "probe_nav_sha256": sha(PROBE_NAV_SRC),
            "formal_nav_bytes": GAME_FORMAL_NAV.stat().st_size,
            "formal_nav_sha256": sha(GAME_FORMAL_NAV),
            "formal_bsp_bytes": FORMAL_BSP.stat().st_size,
            "formal_bsp_sha256": sha(FORMAL_BSP),
            "formal_bsp_unchanged": sha(FORMAL_BSP) == manifest["formal_bsp"]["sha256"],
            "game_formal_bsp_unchanged": sha(GAME_FORMAL_BSP) == manifest["game_formal_bsp_pre"]["sha256"],
            "game_nav_changed": sha(GAME_FORMAL_NAV) != manifest["game_formal_nav_pre"]["sha256"],
            "screenshot_30": {"path": str(OUT_30), "size": list(size30), "bytes": OUT_30.stat().st_size, "sha256": sha(OUT_30)},
            "screenshot_75": {"path": str(OUT_75), "size": list(size75), "bytes": OUT_75.stat().st_size, "sha256": sha(OUT_75)},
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
