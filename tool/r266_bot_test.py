# -*- coding: utf-8 -*-
"""R266：maze_c2 U 台 NAV 重建 + BOT 上台阶回归（临时探针，不改正式 BSP）。

流程：
1) 把 _R266_bot_probe.bsp 与 VScript 装到游戏，单实例 1280x720 启动；
2) 先读 console 确认地图已载入且无致命错误，才按 F12；
3) F12 顺序执行 nav_generate、nav_save、sb_add；VScript 把主机钉在 U 台面，
   BOT 先压在北侧地面，NAV 就绪后释放，观察 70 秒位置；
4) 抓 30/75 秒窗口图；生成 probe NAV 后，复制为正式 maze_c2.nav 并同步 header；
5) 关闭游戏、删除临时脚本/cfg，保留备份与探针证据。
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
PROBE_MAP = "_R266_bot_probe"
FORMAL_MAP = "maze_c2"
PROBE_BSP_SRC = ROOT / "maps" / f"{PROBE_MAP}.bsp"
PROBE_NAV_SRC = ROOT / "maps" / f"{PROBE_MAP}.nav"
GAME_BSP = L4D / "maps" / f"{PROBE_MAP}.bsp"
GAME_NAV = L4D / "maps" / f"{PROBE_MAP}.nav"
FORMAL_BSP = ROOT / "maps" / f"{FORMAL_MAP}.bsp"
FORMAL_NAV = ROOT / "maps" / f"{FORMAL_MAP}.nav"
GAME_FORMAL_BSP = L4D / "maps" / f"{FORMAL_MAP}.bsp"
GAME_FORMAL_NAV = L4D / "maps" / f"{FORMAL_MAP}.nav"
NUT_SRC = ROOT / "tool" / "R266_bot_probe.nut"
NUT_DST = L4D / "scripts" / "vscripts" / "R266_bot_probe.nut"
CFG = L4D / "cfg" / "R266_bot_probe.cfg"
CONSOLE = L4D / "console.log"
OUT_30 = ROOT / "reports" / "R266_maze_c2_bot_30s.png"
OUT_75 = ROOT / "reports" / "R266_maze_c2_bot_75s.png"
OUT_CONSOLE = ROOT / "reports" / "R266_maze_c2_bot_console.log"
OUT_JSON = ROOT / "reports" / "R266_maze_c2_bot_audit.json"
OUT_NAV = ROOT / "reports" / "R266_probe_nav.nav"
OUT_MANIFEST = ROOT / "reports" / "R266_bot_manifest.json"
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
    """只匹配真正影响载入/运行的错误，保留地图既有出生点噪声。"""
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
    """只发 F12；F12 未占用，F9 被旧 config 的视图脚本占用。"""
    user32 = ctypes.windll.user32
    user32.keybd_event(0x7B, 0x58, 0, 0)
    time.sleep(0.08)
    user32.keybd_event(0x7B, 0x58, 2, 0)


def parse_positions(text: str):
    """解析 R266_POS，并区分 host/bot。"""
    host, bots = [], []
    pat = re.compile(
        r"R266_POS t=([0-9.]+) i=(\d+) (HOST|BOT) "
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
    backup = ROOT / "reports" / f"R266_bot_backup_{started}"
    backup.mkdir(parents=True, exist_ok=True)
    proc = None
    installed = False
    restored = False
    run_result = {}

    # 0) 安全门：禁止双实例 / 编译并行。
    names = process_names()
    for name in ("left4dead2.exe", "vbsp.exe", "vvis.exe", "vrad.exe"):
        if name in names:
            raise RuntimeError(f"已有 {name} 在运行，拒绝启动第二实例")
    maze_vpks = [p for p in (L4D / "addons").glob("*.vpk") if "maze" in p.name.lower()]
    if maze_vpks:
        raise RuntimeError(f"addons 有 maze VPK，会覆盖 loose：{[str(p) for p in maze_vpks]}")

    manifest = {
        "started": started,
        "backup_dir": str(backup),
        "probe_bsp_source": {"bytes": PROBE_BSP_SRC.stat().st_size, "sha256": sha(PROBE_BSP_SRC)},
        "formal_bsp_pre": {"bytes": FORMAL_BSP.stat().st_size, "sha256": sha(FORMAL_BSP)},
        "formal_nav_pre": {"bytes": FORMAL_NAV.stat().st_size, "sha256": sha(FORMAL_NAV)},
        "game_formal_bsp_pre": {"bytes": GAME_FORMAL_BSP.stat().st_size, "sha256": sha(GAME_FORMAL_BSP)},
        "game_formal_nav_pre": {"bytes": GAME_FORMAL_NAV.stat().st_size, "sha256": sha(GAME_FORMAL_NAV)},
    }
    for name, src in {
        "probe_bsp": PROBE_BSP_SRC,
        "formal_bsp_pre": FORMAL_BSP,
        "formal_nav_pre": FORMAL_NAV,
        "game_formal_bsp_pre": GAME_FORMAL_BSP,
        "game_formal_nav_pre": GAME_FORMAL_NAV,
    }.items():
        shutil.copy2(src, backup / name)
    (backup / "R266_bot_probe.nut").write_text(NUT_SRC.read_text(encoding="utf-8"), encoding="utf-8")
    OUT_MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    try:
        # 1) 安装临时探针；正式 BSP/NAV/VMF 不动。
        if not PROBE_BSP_SRC.exists():
            raise RuntimeError("探针 BSP 不存在，先跑 R266_compile_probe.ps1")
        shutil.copy2(PROBE_BSP_SRC, GAME_BSP)
        GAME_NAV.unlink(missing_ok=True)
        if PROBE_NAV_SRC.exists():
            shutil.copy2(PROBE_NAV_SRC, GAME_NAV)
        shutil.copy2(NUT_SRC, NUT_DST)
        installed = True

        CFG.write_text(
            "// R266 TEMP NAV + BOT PROBE\n"
            'bind F12 "echo R266_KEY_F12;sv_cheats 1;'
            + ("nav_generate;nav_save;echo R266_NAV_DONE;" if DO_NAVGEN else "")
            + 'sb_add;echo R266_SB_ADD_DONE"\n'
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
        for _ in range(300):
            time.sleep(0.5)
            if CONSOLE.exists():
                text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
                loaded = f"Map: {PROBE_MAP}" in text
                script_ok = "R266_THINK_START" in text
                if loaded and script_ok:
                    break
        if not loaded:
            raise RuntimeError("探针地图没载入")
        if not script_ok:
            raise RuntimeError("VScript 未加载/Think 未启动")
        bad_pre = console_bad(text)
        if bad_pre:
            raise RuntimeError(f"按键前 console 有致命错误：{bad_pre}")
        run_result["console_bad_pre"] = bad_pre
        run_result["loaded"] = True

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
            if "R266_KEY_F12" in text:
                key_seen = True
                break
        if not key_seen:
            focus(hwnd)
            tap_f12()
            time.sleep(1.0)
            text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
            key_seen = "R266_KEY_F12" in text

        # 4) 等 NAV 生成（如果本轮需要）+ BOT 添加完成；纯回放不等待 NAV_DONE。
        nav_done = not DO_NAVGEN
        sb_done = False
        for _ in range(600):
            time.sleep(0.5)
            text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
            if DO_NAVGEN:
                nav_done = "R266_NAV_DONE" in text
            sb_done = "R266_SB_ADD_DONE" in text
            if nav_done and sb_done:
                break
        run_result["key_f12_count"] = text.count("R266_KEY_F12")
        run_result["nav_done"] = nav_done
        run_result["sb_add_done"] = sb_done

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
        for i in bot_ids:
            rows = [r for r in bots if r["i"] == i]
            if not rows:
                continue
            bot_summary[str(i)] = {
                "samples": len(rows),
                "final": rows[-1],
                "max_z": max(r["z"] for r in rows),
                "on_platform": any(r["z"] >= 30.0 and r["y"] >= 1500.0 for r in rows),
            }
        host_final = host[-1] if host else None
        map_lines = text.count(f"Map: {PROBE_MAP}")
        wrong_map = "Map: maze_c3" in text
        # 本轮目标是 3/3 BOT 都能从北侧地面经中央新台阶上台；
        # 只要一名留地面，bot_pass 就为 False，不能再用“任意一人上台”判定。
        bot_pass = (
            len(bot_ids) >= 3
            and all(v["on_platform"] for v in bot_summary.values())
        )
        pass_test = (
            loaded and key_seen and nav_done and sb_done
            and not bad_post and host_final is not None
            and bot_pass
            and not wrong_map
        )

        # 6) 关游戏，复制 probe NAV；先保留 probe 头，再写正式 NAV 头。
        proc.kill()
        proc.wait(timeout=8)
        time.sleep(2.0)
        nav_exists = GAME_NAV.exists()
        nav_valid = nav_exists and GAME_NAV.stat().st_size >= 100000
        if nav_valid:
            shutil.copy2(GAME_NAV, OUT_NAV)
            shutil.copy2(GAME_NAV, ROOT / "maps" / f"{PROBE_MAP}.nav")
            # 只要 NAV 真正生成且有效，就写回正式 NAV 并同步游戏；
            # BOT 是否 3/3 只作为单独验收字段，不能因为 BOT 失败丢掉有效 NAV。
            if DO_NAVGEN and nav_done and nav_valid:
                formal_bytes = bytearray(GAME_NAV.read_bytes())
                struct.pack_into("<I", formal_bytes, 12, FORMAL_BSP.stat().st_size)
                FORMAL_NAV.write_bytes(formal_bytes)
                shutil.copy2(FORMAL_NAV, GAME_FORMAL_NAV)
        elif nav_exists:
            shutil.copy2(GAME_NAV, OUT_NAV)

        # 7) 恢复临时安装；正式 BSP/NAV（已更新）保留。
        GAME_BSP.unlink(missing_ok=True)
        GAME_NAV.unlink(missing_ok=True)
        NUT_DST.unlink(missing_ok=True)
        CFG.unlink(missing_ok=True)
        restored = True

        probe_nav_header = None
        formal_nav_header = None
        if nav_exists:
            probe_nav_header = struct.unpack_from("<I", OUT_NAV.read_bytes(), 12)[0]
            formal_nav_header = struct.unpack_from("<I", FORMAL_NAV.read_bytes(), 12)[0]

        result = {
            "round": "R266",
            "map": FORMAL_MAP,
            "mode": "readonly_bot_stairs_probe",
            "pass": pass_test,
            "bot_pass": bot_pass,
            "console_bad_pre": bad_pre,
            "console_bad_post": bad_post,
            "nav_done": nav_done,
            "sb_add_done": sb_done,
            "key_f12_count": run_result.get("key_f12_count", 0),
            "bot_ids": bot_ids,
            "bot_summary": bot_summary,
            "host_final": host_final,
            "map_lines": map_lines,
            "wrong_map": wrong_map,
            "nav_exists": nav_exists,
            "probe_nav_bytes": OUT_NAV.stat().st_size if nav_exists else 0,
            "probe_nav_sha256": sha(OUT_NAV) if nav_exists else "",
            "probe_nav_header": probe_nav_header,
            "formal_nav_bytes": FORMAL_NAV.stat().st_size if nav_exists else 0,
            "formal_nav_sha256": sha(FORMAL_NAV) if nav_exists else "",
            "formal_nav_header": formal_nav_header,
            "formal_bsp_bytes": FORMAL_BSP.stat().st_size,
            "formal_bsp_sha256": sha(FORMAL_BSP),
            "game_formal_bsp_sha256": sha(GAME_FORMAL_BSP),
            "game_formal_nav_sha256": sha(GAME_FORMAL_NAV),
            "project_bsp_unchanged": sha(FORMAL_BSP) == manifest["formal_bsp_pre"]["sha256"],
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
