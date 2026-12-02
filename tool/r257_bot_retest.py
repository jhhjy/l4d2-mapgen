# -*- coding: utf-8 -*-
"""R257 第二步：预载已生成 NAV 做 BOT 回归 + nav_analyze 文本转储。

第一次运行证明 nav_generate 能生成 NAV，但同轮换图后 BOT 只到北踏步 z388；
本脚本不再重新生成 NAV，而是把 r257_probe_nav.nav 直接装回游戏，
观察 BOT 在稳定 NAV 下能否上 z400 主台，并用 nav_analyze 导出所有 NAV 面中心。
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
PROBE_MAP = "_r257_bot_probe"
FORMAL_MAP = "skyscraper_c2"
PROBE_BSP_SRC = ROOT / "maps" / f"{PROBE_MAP}.bsp"
PROBE_NAV_SRC = ROOT / "maps" / f"{PROBE_MAP}.nav"
GAME_BSP = L4D / "maps" / f"{PROBE_MAP}.bsp"
GAME_NAV = L4D / "maps" / f"{PROBE_MAP}.nav"
FORMAL_BSP = ROOT / "maps" / "campaign" / f"{FORMAL_MAP}.bsp"
GAME_FORMAL_BSP = L4D / "maps" / f"{FORMAL_MAP}.bsp"
GAME_FORMAL_NAV = L4D / "maps" / f"{FORMAL_MAP}.nav"
NUT_SRC = ROOT / "tool" / "r258_bot_edge.nut"
NUT_DST = L4D / "scripts" / "vscripts" / "r257_bot_probe.nut"
CFG = L4D / "cfg" / "r257_bot_retest.cfg"
CONSOLE = L4D / "console.log"
NAV_TXT = L4D / "maps" / f"{PROBE_MAP}_nav.txt"
OUT_30 = ROOT / "reports" / "r257_skyscraper_c2_retest_30s.png"
OUT_75 = ROOT / "reports" / "r257_skyscraper_c2_retest_75s.png"
OUT_CONSOLE = ROOT / "reports" / "r257_skyscraper_c2_retest_console.log"
OUT_JSON = ROOT / "reports" / "r257_skyscraper_c2_retest_audit.json"
OUT_NAV_TXT = ROOT / "reports" / "r257_skyscraper_c2_nav.txt"
OUT_MANIFEST = ROOT / "reports" / "r257_retest_manifest.json"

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
    """游戏窗口切前台并核对前台句柄；失败不盲按键。"""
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
    """只发一个虚拟键，不连点。"""
    user32 = ctypes.windll.user32
    user32.keybd_event(vk, 0x43, 0, 0)
    time.sleep(0.08)
    user32.keybd_event(vk, 0x43, 2, 0)


def parse_positions(text: str):
    """解析 R257_POS。"""
    host, bots = [], []
    pat = re.compile(
        r"R257_POS t=([0-9.]+) i=(\d+) (HOST|BOT) "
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


def on_deck(row: dict) -> bool:
    """判断是否站在 R251 主台 z400；只认主台，不算 z388 踏步。"""
    if row["z"] < 399.0 or row["z"] > 401.5:
        return False
    return -3139.0 <= row["x"] <= -3057.0 and -333.0 <= row["y"] <= -238.0


def on_top(row: dict) -> bool:
    """判断是否站上 z400 顶层表面；含北踏步上方，防止主台边界读数偏差。"""
    if row["z"] < 399.0 or row["z"] > 401.5:
        return False
    return -3139.0 <= row["x"] <= -3057.0 and -333.0 <= row["y"] <= -224.0


def main() -> int:
    """预载 NAV，执行 BOT 回归与 nav_analyze，仅在通过时写正式 NAV。"""
    started = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = ROOT / "reports" / f"r257_retest_backup_{started}"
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
    (backup / "r257_bot_probe.nut").write_text(NUT_SRC.read_text(encoding="utf-8"), encoding="utf-8")
    OUT_MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    try:
        shutil.copy2(PROBE_BSP_SRC, GAME_BSP)
        shutil.copy2(PROBE_NAV_SRC, GAME_NAV)
        shutil.copy2(NUT_SRC, NUT_DST)
        installed = True

        # F12 只加 BOT；F9 只做 nav_analyze，不触发 nav_generate。
        CFG.write_text(
            "// R257 RETEST: preseeded NAV, BOT only\n"
            'bind F12 "echo R257_RETEST_KEY;sb_add;sb_add;sb_add;echo R257_RETEST_SB_ADD_DONE"\n'
            'bind F9 "echo R257_ANALYZE_KEY;sv_cheats 1;nav_analyze"\n'
            "r_drawviewmodel 0\n"
            "cl_showpos 1\n"
            "director_stop\n",
            encoding="utf-8",
        )
        CONSOLE.unlink(missing_ok=True)
        NAV_TXT.unlink(missing_ok=True)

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
                script_ok = "R257_THINK_START" in text
                if loaded and script_ok:
                    break
        if not loaded:
            raise RuntimeError("预载 NAV 的探针地图没载入")
        if not script_ok:
            raise RuntimeError("VScript 未启动")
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
        tap_key(0x7B)  # F12 = sb_add

        key_seen = False
        for _ in range(40):
            time.sleep(0.3)
            text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
            if "R257_RETEST_KEY" in text:
                key_seen = True
                break
        if not key_seen:
            raise RuntimeError("F12 未触发 sb_add")

        # 给 BOT 75 秒走上台阶；30/75 秒各抓一张。
        sys.path.insert(0, str(ROOT / "tool"))
        import r144_launch_capture as cap
        time.sleep(25.0)
        focus(hwnd)
        size30 = cap.screenshot(hwnd, OUT_30)
        time.sleep(45.0)
        focus(hwnd)
        size75 = cap.screenshot(hwnd, OUT_75)

        text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
        bad_post = console_bad(text)
        host, bots = parse_positions(text)
        bot_ids = sorted({r["i"] for r in bots})
        on_deck_count = 0
        on_top_count = 0
        bot_summary = {}
        for i in bot_ids:
            rows = [r for r in bots if r["i"] == i]
            if not rows:
                continue
            sample_on_deck = any(on_deck(r) for r in rows)
            sample_on_top = any(on_top(r) for r in rows)
            if sample_on_deck:
                on_deck_count += 1
            if sample_on_top:
                on_top_count += 1
            bot_summary[str(i)] = {
                "samples": len(rows),
                "final": rows[-1],
                "max_z": max(r["z"] for r in rows),
                "on_deck": sample_on_deck,
                "on_deck_samples": sum(1 for r in rows if on_deck(r)),
                "on_top": sample_on_top,
                "on_top_samples": sum(1 for r in rows if on_top(r)),
            }

        host_final = host[-1] if host else None
        map_names = re.findall(r"^Map:\s*(\S+)", text, re.M)
        wrong_maps = sorted({n for n in map_names if n != PROBE_MAP})
        wrong_map = bool(wrong_maps)

        # F9 生成 nav_analyze 文本；按 F9 前已确认载入无错。
        focus(hwnd)
        tap_key(0x78)  # F9 = nav_analyze
        nav_txt_ok = False
        for _ in range(80):
            time.sleep(0.5)
            if NAV_TXT.exists() and NAV_TXT.stat().st_size > 1000:
                nav_txt_ok = True
                break

        text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
        shutil.copy2(CONSOLE, OUT_CONSOLE)
        bad_after = console_bad(text)
        if NAV_TXT.exists():
            shutil.copy2(NAV_TXT, OUT_NAV_TXT)

        # 先关游戏，再判断是否可写正式 NAV。
        proc.kill()
        proc.wait(timeout=8)
        time.sleep(2.0)

        bot_pass = (
            host_final is not None
            and len(bot_ids) >= 2
            and on_deck_count >= 2
            and not wrong_map
        )
        top_surface_pass = (
            host_final is not None
            and len(bot_ids) >= 2
            and on_top_count >= 2
            and not wrong_map
        )
        nav_pass = GAME_NAV.exists() and GAME_NAV.stat().st_size >= 100000
        pass_test = bot_pass and nav_pass and nav_txt_ok and not bad_pre and not bad_after

        # 只在 BOT 真正站上主台时替换正式 NAV；否则保留旧 NAV。
        if pass_test:
            formal_bytes = bytearray(GAME_NAV.read_bytes())
            struct.pack_into("<I", formal_bytes, 12, FORMAL_BSP.stat().st_size)
            GAME_FORMAL_NAV.write_bytes(formal_bytes)

        GAME_BSP.unlink(missing_ok=True)
        GAME_NAV.unlink(missing_ok=True)
        NUT_DST.unlink(missing_ok=True)
        CFG.unlink(missing_ok=True)
        restored = True

        nav_centers = []
        if OUT_NAV_TXT.exists():
            txt = OUT_NAV_TXT.read_text(encoding="utf8", errors="ignore")
            nav_centers = [
                [float(a), float(b), float(c)]
                for a, b, c in re.findall(r"Center Position:\s*([-\d.]+),\s*([-\d.]+),\s*([-\d.]+)", txt)
            ]

        # 统计检修台附近的 NAV 面中心，便于下一轮决定修 NAV 还是降台。
        near = [
            p for p in nav_centers
            if -3170 <= p[0] <= -3020 and -380 <= p[1] <= -100
        ]
        near_sorted = sorted(near, key=lambda p: (p[1], p[0]))[:40]

        result = {
            "round": "R257-retest",
            "map": FORMAL_MAP,
            "mode": "preseeded_nav_bot_roofdeck_retest",
            "pass": pass_test,
            "bot_pass": bot_pass,
            "top_surface_pass": top_surface_pass,
            "nav_txt_ok": nav_txt_ok,
            "console_bad_pre": bad_pre,
            "console_bad_post": bad_post,
            "console_bad_after": bad_after,
            "key_seen": key_seen,
            "bot_ids": bot_ids,
            "bots_on_deck": on_deck_count,
            "bots_on_top": on_top_count,
            "bot_summary": bot_summary,
            "host_final": host_final,
            "map_names": map_names,
            "wrong_map": wrong_map,
            "nav_centers_total": len(nav_centers),
            "nav_centers_near_deck": len(near),
            "nav_centers_near_deck_sample": near_sorted,
            "probe_nav_bytes": PROBE_NAV_SRC.stat().st_size,
            "probe_nav_sha256": sha(PROBE_NAV_SRC),
            "formal_nav_bytes": GAME_FORMAL_NAV.stat().st_size,
            "formal_nav_sha256": sha(GAME_FORMAL_NAV),
            "formal_bsp_bytes": FORMAL_BSP.stat().st_size,
            "formal_bsp_sha256": sha(FORMAL_BSP),
            "formal_bsp_unchanged": sha(FORMAL_BSP) == manifest["formal_bsp"]["sha256"],
            "game_formal_bsp_unchanged": sha(GAME_FORMAL_BSP) == manifest["game_formal_bsp_pre"]["sha256"],
            "game_nav_changed": sha(GAME_FORMAL_NAV) != manifest["game_formal_nav_pre"]["sha256"],
            "nav_txt_bytes": OUT_NAV_TXT.stat().st_size if OUT_NAV_TXT.exists() else 0,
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

