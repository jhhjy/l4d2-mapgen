# -*- coding: utf-8 -*-
"""R257：skyscraper_c2 屋顶检修台 NAV 重建 + BOT 上台阶回归。

流程：
1) 把 _r257_bot_probe.bsp 与 VScript 装到游戏，单实例 1280x720 启动；
2) 先读 console 确认地图载入且无致命错误，才按 F12；
3) F12 顺序执行 nav_generate、nav_save、sb_add；VScript 把主机钉在检修台面，
   BOT 先压在台面北侧屋顶地面，NAV 就绪后释放，观察 75 秒位置；
4) 抓 30/75 秒窗口图；只有在 NAV 有效且至少 2 名 BOT 站上台面时才写回正式 NAV；
5) 关闭游戏、删除临时探针与脚本，保留备份与证据。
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
FORMAL_NAV = None  # 本图没有 project loose NAV；正式 NAV 只在游戏 maps 下
GAME_FORMAL_BSP = L4D / "maps" / f"{FORMAL_MAP}.bsp"
GAME_FORMAL_NAV = L4D / "maps" / f"{FORMAL_MAP}.nav"
NUT_SRC = ROOT / "tool" / "r257_bot_probe.nut"
NUT_DST = L4D / "scripts" / "vscripts" / "r257_bot_probe.nut"
CFG = L4D / "cfg" / "r257_bot_probe.cfg"
CONSOLE = L4D / "console.log"
OUT_30 = ROOT / "reports" / "r257_skyscraper_c2_bot_30s.png"
OUT_75 = ROOT / "reports" / "r257_skyscraper_c2_bot_75s.png"
OUT_CONSOLE = ROOT / "reports" / "r257_skyscraper_c2_bot_console.log"
OUT_JSON = ROOT / "reports" / "r257_skyscraper_c2_bot_audit.json"
OUT_NAV = ROOT / "reports" / "r257_probe_nav.nav"
OUT_MANIFEST = ROOT / "reports" / "r257_bot_manifest.json"
DO_NAVGEN = True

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
    """用 tasklist 读进程名，避免额外依赖。"""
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


def tap_f12() -> None:
    """只发 F12；F12 用于本探针的 NAV 生成，不与 F10 截图混用。"""
    user32 = ctypes.windll.user32
    user32.keybd_event(0x7B, 0x58, 0, 0)
    time.sleep(0.08)
    user32.keybd_event(0x7B, 0x58, 2, 0)


def parse_positions(text: str):
    """解析 R257_POS，并区分 host/bot。"""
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
    """判断一个采样是否落在 R251 检修台顶面。

    主台 x -3141..-3055 / y -335..-236 / z400；留 2 单位内缩，
    只认主台面，不把北踏步 z388 或屋顶地面 z376 算作上台。
    """
    if row["z"] < 399.0 or row["z"] > 401.5:
        return False
    return -3139.0 <= row["x"] <= -3057.0 and -333.0 <= row["y"] <= -238.0


def main() -> int:
    """执行一次单实例 NAV 生成 + BOT 回归，并仅在通过时写正式 NAV。"""
    started = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = ROOT / "reports" / f"r257_bot_backup_{started}"
    backup.mkdir(parents=True, exist_ok=True)
    proc = None
    installed = False
    restored = False

    # 0) 安全门：禁止双实例 / 编译并行；skyscraper addon 会覆盖 loose。
    names = process_names()
    for name in ("left4dead2.exe", "vbsp.exe", "vvis.exe", "vrad.exe"):
        if name in names:
            raise RuntimeError(f"已有 {name} 在运行，拒绝启动第二实例")
    sky_vpks = [p for p in (L4D / "addons").glob("*.vpk") if "skyscraper" in p.name.lower()]
    if sky_vpks:
        raise RuntimeError(f"addons 有 skyscraper VPK，会覆盖 loose：{[str(p) for p in sky_vpks]}")

    manifest = {
        "started": started,
        "backup_dir": str(backup),
        "probe_bsp_source": {"bytes": PROBE_BSP_SRC.stat().st_size, "sha256": sha(PROBE_BSP_SRC)},
        "formal_bsp_pre": {"bytes": FORMAL_BSP.stat().st_size, "sha256": sha(FORMAL_BSP)},
        "game_formal_nav_pre": {"bytes": GAME_FORMAL_NAV.stat().st_size, "sha256": sha(GAME_FORMAL_NAV)},
        "game_formal_bsp_pre": {"bytes": GAME_FORMAL_BSP.stat().st_size, "sha256": sha(GAME_FORMAL_BSP)},
    }
    for name, src in {
        "probe_bsp": PROBE_BSP_SRC,
        "formal_bsp_pre": FORMAL_BSP,
        "game_formal_nav_pre": GAME_FORMAL_NAV,
        "game_formal_bsp_pre": GAME_FORMAL_BSP,
    }.items():
        shutil.copy2(src, backup / name)
    (backup / "r257_bot_probe.nut").write_text(NUT_SRC.read_text(encoding="utf-8"), encoding="utf-8")
    OUT_MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    try:
        # 1) 安装临时探针；正式 BSP/VMF/NAV 不动。
        if not PROBE_BSP_SRC.exists():
            raise RuntimeError("探针 BSP 不存在，先跑 r257_make_probe_bsp.py")
        shutil.copy2(PROBE_BSP_SRC, GAME_BSP)
        GAME_NAV.unlink(missing_ok=True)
        PROBE_NAV_SRC.unlink(missing_ok=True)
        shutil.copy2(NUT_SRC, NUT_DST)
        installed = True

        CFG.write_text(
            "// R257 TEMP NAV + BOT PROBE\n"
            'bind F12 "echo R257_KEY_F12;sv_cheats 1;'
            + ("nav_generate;nav_save;echo R257_NAV_DONE;" if DO_NAVGEN else "")
            + 'sb_add;echo R257_SB_ADD_DONE"\n'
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

        # 2) 载入与预检；必须在地图脚本启动后、按键之前读 console。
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
            raise RuntimeError("探针地图没载入")
        if not script_ok:
            raise RuntimeError("VScript 未加载/Think 未启动")
        bad_pre = console_bad(text)
        if bad_pre:
            raise RuntimeError(f"按键前 console 有致命错误：{bad_pre}")

        # 3) 只按一次 F12；若 echo 未到再补按一次，绝不在 nav_generate 期间连点。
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
            if "R257_KEY_F12" in text:
                key_seen = True
                break
        if not key_seen:
            focus(hwnd)
            tap_f12()
            time.sleep(1.0)
            text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
            key_seen = "R257_KEY_F12" in text
        if not key_seen:
            raise RuntimeError("F12 未触发，拒绝继续盲等")

        # 4) 等 NAV 生成 + BOT 添加完成（大图给 300 秒）。
        nav_done = not DO_NAVGEN
        sb_done = False
        for _ in range(600):
            time.sleep(0.5)
            text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
            if DO_NAVGEN:
                nav_done = "R257_NAV_DONE" in text
            sb_done = "R257_SB_ADD_DONE" in text
            if nav_done and sb_done:
                break

        # 5) 等脚本释放 BOT，再抓 30/75 秒窗口图；只抓游戏窗口。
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
        bot_summary = {}
        on_deck_count = 0
        for i in bot_ids:
            rows = [r for r in bots if r["i"] == i]
            if not rows:
                continue
            sample_on_deck = any(on_deck(r) for r in rows)
            if sample_on_deck:
                on_deck_count += 1
            bot_summary[str(i)] = {
                "samples": len(rows),
                "final": rows[-1],
                "max_z": max(r["z"] for r in rows),
                "on_deck": sample_on_deck,
                "on_deck_samples": sum(1 for r in rows if on_deck(r)),
            }
        host_final = host[-1] if host else None
        nav_exists = GAME_NAV.exists()
        nav_valid = nav_exists and GAME_NAV.stat().st_size >= 100000
        map_names = re.findall(r"^Map:\s*(\S+)", text, re.M)
        map_lines = map_names.count(PROBE_MAP)
        wrong_maps = sorted({n for n in map_names if n != PROBE_MAP})
        wrong_map = bool(wrong_maps)
        host_changelevel = text.count("Host_Changelevel")

        nav_pass = (
            loaded and key_seen and nav_done and sb_done
            and not bad_post and nav_valid
        )
        bot_pass = (
            host_final is not None
            and len(bot_ids) >= 2
            and on_deck_count >= 2
            and not wrong_map
        )
        pass_test = nav_pass and bot_pass

        # 6) 先关游戏；只有 NAV 有效且 BOT 通过才写正式 NAV。
        proc.kill()
        proc.wait(timeout=8)
        time.sleep(2.0)
        nav_exists = GAME_NAV.exists()
        nav_valid = nav_exists and GAME_NAV.stat().st_size >= 100000
        if nav_valid:
            shutil.copy2(GAME_NAV, OUT_NAV)
            shutil.copy2(GAME_NAV, ROOT / "maps" / f"{PROBE_MAP}.nav")
            if DO_NAVGEN and pass_test:
                formal_bytes = bytearray(GAME_NAV.read_bytes())
                struct.pack_into("<I", formal_bytes, 12, FORMAL_BSP.stat().st_size)
                GAME_FORMAL_NAV.write_bytes(formal_bytes)
                # 本图没有 project loose NAV；若以后新增，必须同步同一哈希。
                if FORMAL_NAV is not None:
                    FORMAL_NAV.write_bytes(formal_bytes)

        # 7) 恢复临时安装；正式 BSP/NAV（已更新）保留。
        GAME_BSP.unlink(missing_ok=True)
        GAME_NAV.unlink(missing_ok=True)
        NUT_DST.unlink(missing_ok=True)
        CFG.unlink(missing_ok=True)
        restored = True

        probe_nav_header = None
        formal_nav_header = None
        if nav_valid:
            probe_nav_header = struct.unpack_from("<I", OUT_NAV.read_bytes(), 12)[0]
        if GAME_FORMAL_NAV.exists():
            formal_nav_header = struct.unpack_from("<I", GAME_FORMAL_NAV.read_bytes(), 12)[0]

        result = {
            "round": "R257",
            "map": FORMAL_MAP,
            "mode": "nav_generate_and_bot_roofdeck_probe",
            "pass": pass_test,
            "nav_pass": nav_pass,
            "bot_pass": bot_pass,
            "console_bad_pre": bad_pre,
            "console_bad_post": bad_post,
            "nav_done": nav_done,
            "sb_add_done": sb_done,
            "key_f12_count": text.count("R257_KEY_F12"),
            "bot_ids": bot_ids,
            "bots_on_deck": on_deck_count,
            "bot_summary": bot_summary,
            "host_final": host_final,
            "map_names": map_names,
            "map_lines": map_lines,
            "wrong_maps": wrong_maps,
            "wrong_map": wrong_map,
            "host_changelevel_count": host_changelevel,
            "nav_exists": nav_exists,
            "probe_nav_bytes": OUT_NAV.stat().st_size if nav_exists else 0,
            "probe_nav_sha256": sha(OUT_NAV) if nav_exists else "",
            "probe_nav_header": probe_nav_header,
            "formal_nav_bytes": GAME_FORMAL_NAV.stat().st_size if GAME_FORMAL_NAV.exists() else 0,
            "formal_nav_sha256": sha(GAME_FORMAL_NAV),
            "formal_nav_header": formal_nav_header,
            "formal_bsp_bytes": FORMAL_BSP.stat().st_size,
            "formal_bsp_sha256": sha(FORMAL_BSP),
            "game_formal_bsp_bytes": GAME_FORMAL_BSP.stat().st_size,
            "game_formal_bsp_sha256": sha(GAME_FORMAL_BSP),
            "project_bsp_unchanged": sha(FORMAL_BSP) == manifest["formal_bsp_pre"]["sha256"],
            "game_bsp_unchanged": sha(GAME_FORMAL_BSP) == manifest["game_formal_bsp_pre"]["sha256"],
            "game_nav_changed": sha(GAME_FORMAL_NAV) != manifest["game_formal_nav_pre"]["sha256"],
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
