# -*- coding: utf-8 -*-
"""R269：maze_alone 西台单 BOT 分级释放回归（只读，不生成/不改正式 NAV）。

流程：
1) 安装 _r269_bot_probe.bsp 与已对齐 header 的 NAV；不执行 nav_generate；
2) 先等地图与 VScript 载入，读 console 确认无致命错误，才按 F12；
3) F12 一次生成 3 名 BOT；脚本把每名 BOT 固定在各自出生点，
   按 10 秒间隔逐个释放（不是同时放行），观察各自能否走上西台；
4) 抓 30/90 秒窗口图，解析 R269_POS；正式 VMF/BSP/NAV 一字节不动。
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
PROBE_MAP = "_r269_bot_probe"
FORMAL_MAP = "maze_alone"
PROBE_BSP_SRC = ROOT / "maps" / f"{PROBE_MAP}.bsp"
PROBE_NAV_SRC = ROOT / "maps" / f"{PROBE_MAP}.nav"
GAME_BSP = L4D / "maps" / f"{PROBE_MAP}.bsp"
GAME_NAV = L4D / "maps" / f"{PROBE_MAP}.nav"
FORMAL_VMF = ROOT / "maps" / f"{FORMAL_MAP}.vmf"
FORMAL_BSP = ROOT / "maps" / f"{FORMAL_MAP}.bsp"
FORMAL_NAV = ROOT / "maps" / f"{FORMAL_MAP}.nav"
GAME_FORMAL_BSP = L4D / "maps" / f"{FORMAL_MAP}.bsp"
GAME_FORMAL_NAV = L4D / "maps" / f"{FORMAL_MAP}.nav"
NUT_SRC = ROOT / "tool" / "r269_bot_probe.nut"
NUT_DST = L4D / "scripts" / "vscripts" / "r269_bot_probe.nut"
CFG = L4D / "cfg" / "r269_bot_probe.cfg"
CONSOLE = L4D / "console.log"
OUT_A = ROOT / "reports" / "R269_maze_alone_westdeck_single_a.png"
OUT_B = ROOT / "reports" / "R269_maze_alone_westdeck_single_b.png"
OUT_CONSOLE = ROOT / "reports" / "R269_maze_alone_westdeck_bot_console.log"
OUT_JSON = ROOT / "reports" / "R269_maze_alone_westdeck_bot_audit.json"
OUT_MANIFEST = ROOT / "reports" / "R269_bot_manifest.json"

# 只把真正影响载入/运行的错误列为致命；已知引擎/地图噪声单独计数，
# 不能把 R267 的 Invalid counterterrorist spawnpoint 误报成本轮失败。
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
    "LEAK",
)
KNOWN_NOISE = (
    "Invalid counterterrorist spawnpoint",
    "Unable to access ChromeHTMLController",
)


def sha(path: Path) -> str:
    """返回大写 SHA256；不存在返回空串。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper() if path.exists() else ""


def console_bad(text: str) -> list[str]:
    """只匹配真正影响载入/运行的错误。"""
    return [p for p in BAD_PATTERNS if p in text]


def console_noise(text: str) -> dict[str, int]:
    """记录已知引擎/地图噪声条数，避免把它们当成本轮新增错误。"""
    return {p: text.count(p) for p in KNOWN_NOISE}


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
    """解析 R269_POS，返回 host 与 bots 的采样列表。"""
    host, bots = [], []
    pat = re.compile(
        r"R269_POS t=([0-9.]+) i=(\d+) (HOST|BOT) "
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
    """判断采样是否已上到主坡顶/走道：x2100..2180 / y1800..2050 / z192 左右。"""
    return (
        2100 <= row["x"] <= 2180
        and 1800 <= row["y"] <= 2050
        and 188.0 <= row["z"] <= 200.0
    )


def bot_new_count(text: str) -> int:
    """统计 VScript 已登记的 BOT 数量。"""
    return len(re.findall(r"^R269_BOT_NEW idx=", text, re.M))


def main() -> int:
    """执行一次单实例、分级释放的 BOT 回归。"""
    started = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = Path(r"D:\L4D2_Work") / f"R269_bot_backup_{started}"
    backup.mkdir(parents=True, exist_ok=True)
    proc = None
    installed = False

    names = process_names()
    for name in ("left4dead2.exe", "vbsp.exe", "vvis.exe", "vrad.exe"):
        if name in names:
            raise RuntimeError(f"已有 {name} 在运行，拒绝启动第二实例")

    # 只检查会被游戏自动挂载的 *.vpk；.bak 备份不参与挂载，不算冲突。
    maze_vpks = [p for p in (L4D / "addons").glob("*.vpk") if "maze" in p.name.lower()]
    if maze_vpks:
        raise RuntimeError(f"addons 有 maze VPK，会覆盖 loose：{[str(p) for p in maze_vpks]}")
    for p in (GAME_BSP, GAME_NAV, NUT_DST, CFG):
        if p.exists():
            raise RuntimeError(f"游戏目录已有 R269 残留：{p}")

    if not PROBE_BSP_SRC.exists() or not PROBE_NAV_SRC.exists() or not NUT_SRC.exists():
        raise RuntimeError("探针 BSP/NAV/NUT 缺失，先跑 r268_make_probe.py")

    manifest = {
        "started": started,
        "backup_dir": str(backup),
        "probe_bsp_source": {"bytes": PROBE_BSP_SRC.stat().st_size, "sha256": sha(PROBE_BSP_SRC)},
        "probe_nav_source": {"bytes": PROBE_NAV_SRC.stat().st_size, "sha256": sha(PROBE_NAV_SRC)},
        "formal_vmf_pre": {"bytes": FORMAL_VMF.stat().st_size, "sha256": sha(FORMAL_VMF)},
        "formal_bsp_pre": {"bytes": FORMAL_BSP.stat().st_size, "sha256": sha(FORMAL_BSP)},
        "formal_nav_pre": {"bytes": FORMAL_NAV.stat().st_size, "sha256": sha(FORMAL_NAV)},
        "game_formal_bsp_pre": {"bytes": GAME_FORMAL_BSP.stat().st_size, "sha256": sha(GAME_FORMAL_BSP)},
        "game_formal_nav_pre": {"bytes": GAME_FORMAL_NAV.stat().st_size, "sha256": sha(GAME_FORMAL_NAV)},
    }
    for name, src in {
        "formal_vmf_pre": FORMAL_VMF,
        "formal_bsp_pre": FORMAL_BSP,
        "formal_nav_pre": FORMAL_NAV,
        "game_formal_bsp_pre": GAME_FORMAL_BSP,
        "game_formal_nav_pre": GAME_FORMAL_NAV,
    }.items():
        shutil.copy2(src, backup / name)
    if CONSOLE.exists():
        shutil.copy2(CONSOLE, backup / "console_pre.log")
    shutil.copy2(NUT_SRC, backup / "r269_bot_probe.nut")
    OUT_MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    try:
        shutil.copy2(PROBE_BSP_SRC, GAME_BSP)
        shutil.copy2(PROBE_NAV_SRC, GAME_NAV)
        shutil.copy2(NUT_SRC, NUT_DST)
        installed = True

        # 一次生成 3 名 BOT，之后由 VScript 按 10/20/30 秒逐个释放；
        # F12 同时开 god 并压普通感染者，避免 host 被围死导致镜头离开西台。
        CFG.write_text(
            "// R269 TEMP STAGED-BOT PROBE: three sb_add, no nav_generate\n"
            'bind F12 "echo R269_KEY_F12;sv_cheats 1;god 1;z_common_limit 0;'
            'z_mob_spawn_min_size 0;z_mob_spawn_max_size 0;'
            'sb_add;sb_add;sb_add;echo R269_SB_ADD_ONE"\n'
            "r_drawviewmodel 0\n"
            "cl_showpos 1\n"
            "director_stop\n"
            "z_common_limit 0\n"
            "z_mob_spawn_min_size 0\n"
            "z_mob_spawn_max_size 0\n",
            encoding="utf-8",
        )
        CONSOLE.unlink(missing_ok=True)

        proc = subprocess.Popen([
            str(GAME / "left4dead2.exe"), "-game", "left4dead2",
            "-windowed", "-w", "1280", "-h", "720", "-noborder", "-novid",
            "-condebug", "-nopause", "-nocef", "-nogameoverlay",
            "+sv_cheats", "1", "+maxplayers", "4", "+exec", CFG.name, "+map", PROBE_MAP, "coop",
        ], cwd=str(GAME))

        loaded = False
        script_ok = False
        text = ""
        for _ in range(300):
            time.sleep(0.5)
            if CONSOLE.exists():
                text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
                loaded = f"Map: {PROBE_MAP}" in text
                script_ok = "R269_THINK_START" in text
                if loaded and script_ok:
                    break
        if not loaded:
            raise RuntimeError("探针地图没载入")
        if not script_ok:
            raise RuntimeError("VScript 未加载/Think 未启动")

        bad_pre = console_bad(text)
        noise_pre = console_noise(text)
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

        # 每次只生成 1 名 BOT；最多 5 次，直到 VScript 记录 3 名 BOT。
        key_seen = False
        for attempt in range(5):
            if not focus(hwnd):
                time.sleep(0.5)
                if not focus(hwnd):
                    raise RuntimeError(f"第 {attempt + 1} 次按键前窗口失焦")
            tap_f12()
            time.sleep(0.5)
            text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
            if "R269_KEY_F12" in text:
                key_seen = True
            # 给 sb_add 与 VScript 足够时间登记；每 2 秒检查一次。
            for _ in range(10):
                time.sleep(2.0)
                text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
                if bot_new_count(text) >= 3:
                    break
            if bot_new_count(text) >= 3:
                break
            time.sleep(8.0)
        # sb_add 的 console 回显可能晚于按键循环最后一读；以最终日志为准再判一次。
        text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
        key_seen = key_seen or "R269_KEY_F12" in text
        if not key_seen:
            raise RuntimeError("F12 未触发，拒绝继续盲等")

        # 等 3 名 BOT 全部登记；若只登记 1-2 名，仍继续记录失败，不盲补。
        for _ in range(60):
            time.sleep(1.0)
            text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
            if "R269_FULL_TEAM" in text:
                break
        # 3 名 BOT 全部登记后，等 40 秒让最晚释放的第三名也有观察窗口；
        # 第二次截图只再等 10 秒，避免拖到 102 秒触发地图自带 changelevel credits。
        time.sleep(40.0)

        sys.path.insert(0, str(ROOT / "tool"))
        import r144_launch_capture as cap
        focus(hwnd)
        size_a = cap.screenshot(hwnd, OUT_A)
        time.sleep(10.0)
        focus(hwnd)
        size_b = cap.screenshot(hwnd, OUT_B)

        text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
        shutil.copy2(CONSOLE, OUT_CONSOLE)
        bad_post = console_bad(text)
        noise_post = console_noise(text)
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
        nav_area_lines = [line.strip() for line in text.splitlines() if "R269_NAVAREA" in line]
        nav_path_lines = [line.strip() for line in text.splitlines() if "R269_NAVPATH" in line]
        bot_new_lines = [line.strip() for line in text.splitlines() if "R269_BOT_NEW" in line]
        bot_release_lines = [line.strip() for line in text.splitlines() if "R269_BOT_RELEASE" in line]
        nav_query_ok = any("tag=west_deck " in line and " id=" in line for line in nav_area_lines)
        path_ok = any(
            "tag=ground_center_to_westdeck" in line and "ok=true" in line and "count=" in line
            and "count=0" not in line
            for line in nav_path_lines
        )
        sb_done = len(bot_new_lines) >= 3 or text.count("R269_SB_ADD_ONE") >= 3
        full_team = "R269_FULL_TEAM" in text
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
            "round": "R269",
            "map": FORMAL_MAP,
            "mode": "readonly_single_bot_staged_westdeck_probe",
            "pass": pass_test,
            "bot_pass": bot_pass,
            "nav_query_ok": nav_query_ok,
            "path_ok": path_ok,
            "console_bad_pre": bad_pre,
            "console_bad_post": bad_post,
            "console_noise_pre": noise_pre,
            "console_noise_post": noise_post,
            "sb_add_done": sb_done,
            "full_team": full_team,
            "key_f12_count": text.count("R269_KEY_F12"),
            "bot_new_count": len(bot_new_lines),
            "bot_ids_all": bot_ids,
            "bot_ids": target_ids,
            "bots_on_westdeck": on_deck_count,
            "bot_summary": bot_summary,
            "bot_new_lines": bot_new_lines,
            "bot_release_lines": bot_release_lines,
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
            "screenshot_a": {"path": str(OUT_A), "size": list(size_a), "bytes": OUT_A.stat().st_size, "sha256": sha(OUT_A)},
            "screenshot_b": {"path": str(OUT_B), "size": list(size_b), "bytes": OUT_B.stat().st_size, "sha256": sha(OUT_B)},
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
        if installed:
            try:
                GAME_BSP.unlink(missing_ok=True)
                GAME_NAV.unlink(missing_ok=True)
                NUT_DST.unlink(missing_ok=True)
                CFG.unlink(missing_ok=True)
            except Exception as exc:
                print("RESTORE_FAILED", exc, file=sys.stderr)


if __name__ == "__main__":
    raise SystemExit(main())

