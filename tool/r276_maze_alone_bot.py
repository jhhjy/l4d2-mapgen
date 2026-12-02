# -*- coding: utf-8 -*-
"""R275：maze_alone 低区入口 NAV 连通性 + 3-BOT CommandABot 回归。

只读探针：正式 maze_alone 的 VMF/BSP/NAV 一字节不动。
- 3 个目标 BOT 从低区地面起步，登记后显式 CommandABot 到台面 z193；
- 同一局内记录坡脚栅格 NAV area 与 6 条 BuildPath，区分“NAV 不通”与“BOT 不听话”；
- 主机判定用 IsPlayerABot，并记录 host_in_survivors（本地玩家可能开局旁观）；
- 禁用换关/特殊感染者，不执行 nav_generate、不重编译。
"""
from __future__ import annotations

import ctypes
import hashlib
import json
import math
import re
import shutil
import struct
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

# 模式：deck = 目标台面（验证低区能否上台）；ramp = 目标坡顶（验证 R269 长坡本身可走）。
MODE = sys.argv[1] if len(sys.argv) > 1 else "deck"
SUFFIX = "" if MODE == "deck" else f"_{MODE}"

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
L4D = GAME / "left4dead2"
PROBE_MAP = "_r275_bot_probe"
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
NUT_SRC = ROOT / "tool" / "r275_bot_probe.nut"
NUT_DST = L4D / "scripts" / "vscripts" / "r275_bot_probe.nut"
CFG = L4D / "cfg" / "r275_bot_probe.cfg"
CONSOLE = L4D / "console.log"
OUT_A = ROOT / "reports" / f"R276_maze_alone_bot_low_a{SUFFIX}.png"
OUT_B = ROOT / "reports" / f"R276_maze_alone_bot_ramp_b{SUFFIX}.png"
OUT_C = ROOT / "reports" / f"R276_maze_alone_bot_deck_c{SUFFIX}.png"
OUT_CONSOLE = ROOT / "reports" / f"R276_maze_alone_bot_console{SUFFIX}.log"
OUT_JSON = ROOT / "reports" / f"R276_maze_alone_bot_audit{SUFFIX}.json"
OUT_MANIFEST = ROOT / "reports" / f"R276_bot_manifest{SUFFIX}.json"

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
POS_RE = re.compile(
    r"R275_POS t=([0-9.]+) i=(\d+) (HOST|BOT) aid=(-?\d+) "
    r"x=(-?[0-9.]+) y=(-?[0-9.]+) z=(-?[0-9.]+) "
    r"vx=(-?[0-9.]+) vy=(-?[0-9.]+) vz=(-?[0-9.]+)"
)
AREA_RE = re.compile(r"R275_NAVAREA tag=(\S+) id=(-?\d+) c=(\S+)")
PATH_RE = re.compile(
    r"R275_NAVPATH tag=(\S+) a=(\w+) b=(\w+) ok=(\w+) count=(\d+) aid_a=(-?\d+) aid_b=(-?\d+)"
)
GRID_RE = re.compile(r"R275_FOOT_GRID x=([0-9.]+) y=([0-9.]+) id=(-?\d+)")
ADJ_RE = re.compile(r"R275_ADJ tag=(\S+) a=(-?\d+) b=(-?\d+) conn=(\w+)")
HOST_DECISION_RE = re.compile(r"R275_HOST_DECISION lsh_bot=(\w+) human=(\w+) host_bot=(\w+)")
HOST_CONTEXT_RE = re.compile(r"R275_HOST_CONTEXT host_in_survivors=(\w+) survivors=(\d+)")
BOT_NEW_RE = re.compile(r"R275_BOT_NEW idx=(\d+) .+ bot=(\w+)")
BOT_CMD_RE = re.compile(r"R275_BOT_CMD idx=(\d+) ok=(\w+)")


def sha(path: Path) -> str:
    """返回大写 SHA256；不存在返回空串。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper() if path.exists() else ""


def console_bad(text: str) -> list[str]:
    """只匹配真正影响载入/运行的错误。"""
    return [p for p in BAD_PATTERNS if p in text]


def console_noise(text: str) -> dict[str, int]:
    """记录已知引擎噪声，避免误报。"""
    return {p: text.count(p) for p in KNOWN_NOISE}


def process_names() -> set[str]:
    """读取进程名，拒绝双实例/编译并行。"""
    out = subprocess.run(["tasklist"], capture_output=True, text=True,
                         encoding="utf-8", errors="ignore").stdout
    return {line.split()[0].lower() for line in out.splitlines() if line.strip()}


def find_window() -> int:
    """查找 Left 4 Dead 2 顶层窗口。"""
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
    """把游戏窗口切前台并核对，失败不盲按键。"""
    user32 = ctypes.windll.user32
    if user32.GetForegroundWindow() == hwnd:
        return True
    target_thread = user32.GetWindowThreadProcessId(hwnd, None)
    fg_thread = user32.GetWindowThreadProcessId(user32.GetForegroundWindow(), None)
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
    """只按一次 F12；一次 F12 内只发 3 个 sb_add。"""
    user32 = ctypes.windll.user32
    user32.keybd_event(0x7B, 0x58, 0, 0)
    time.sleep(0.08)
    user32.keybd_event(0x7B, 0x58, 2, 0)


def main() -> int:
    """执行一次单实例、无感染者、无换图的低区入口回归。"""
    started = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = Path(r"D:\L4D2_Work") / f"R276_bot_backup_{started}"
    backup.mkdir(parents=True, exist_ok=True)
    proc = None
    installed = False

    names = process_names()
    for name in ("left4dead2.exe", "vbsp.exe", "vvis.exe", "vrad.exe"):
        if name in names:
            raise RuntimeError(f"已有 {name} 在运行，拒绝启动第二实例")
    maze_vpks = [p for p in (L4D / "addons").glob("*.vpk") if "maze" in p.name.lower()]
    if maze_vpks:
        raise RuntimeError(f"addons 有 maze VPK，会覆盖 loose：{[str(p) for p in maze_vpks]}")
    if not PROBE_BSP_SRC.exists() or not PROBE_NAV_SRC.exists():
        raise RuntimeError("探针 BSP/NAV 缺失，先跑 r275_make_probe.py")
    if not NUT_SRC.exists():
        raise RuntimeError("探针 NUT 缺失")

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
    # 改前备份：正式 VMF/BSP/NAV 与游戏侧 BSP/NAV 各存一份。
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
    shutil.copy2(NUT_SRC, backup / "r275_bot_probe.nut")
    OUT_MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    try:
        shutil.copy2(PROBE_BSP_SRC, GAME_BSP)
        shutil.copy2(PROBE_NAV_SRC, GAME_NAV)
        # ramp 模式把目标点从台面改成坡顶；其余逻辑与 deck 模式一致。
        nut_text = NUT_SRC.read_text(encoding="utf-8")
        if MODE == "ramp":
            nut_text = nut_text.replace(
                "deck_target <- Vector(2137.5, 1925.0, 193.0);",
                "deck_target <- Vector(2237.5, 1662.5, 67.0);",
            )
            if "Vector(2237.5, 1662.5, 67.0)" not in nut_text:
                raise RuntimeError("ramp 目标点替换失败")
        elif MODE == "top":
            nut_text = nut_text.replace(
                "deck_target <- Vector(2137.5, 1925.0, 193.0);",
                "deck_target <- Vector(2137.5, 1650.0, 92.0);",
            )
            if "Vector(2137.5, 1650.0, 92.0)" not in nut_text:
                raise RuntimeError("top 目标点替换失败")
        NUT_DST.write_text(nut_text, encoding="utf-8")
        installed = True

        CFG.write_text(
            "// R275 TEMP BOT/NAV PROBE: three sb_add, no nav_generate\n"
            'bind F12 "echo R275_KEY_F12;sv_cheats 1;god 1;z_common_limit 0;'
            'z_mob_spawn_min_size 0;z_mob_spawn_max_size 0;director_no_specials 1;'
            'sb_add;sb_add;sb_add;echo R275_SB_ADD_DONE"\n'
            "r_drawviewmodel 0\n"
            "cl_showpos 1\n"
            "director_stop\n"
            "director_no_specials 1\n"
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
            "+sv_cheats", "1", "+maxplayers", "4", "+exec", CFG.name,
            "+map", PROBE_MAP, "coop",
        ], cwd=str(GAME))

        loaded = False
        script_ok = False
        text = ""
        for _ in range(300):
            time.sleep(0.5)
            if CONSOLE.exists():
                text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
                loaded = f"Map: {PROBE_MAP}" in text
                script_ok = "R275_THINK_START" in text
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
        changelevel_disabled = "R275_DISABLE_CHANGELEVEL" in text
        if not changelevel_disabled:
            raise RuntimeError("VScript 未执行换关禁用")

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
        for _ in range(20):
            time.sleep(0.5)
            text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
            if "R275_KEY_F12" in text:
                key_seen = True
                break
        if not key_seen:
            raise RuntimeError("F12 未触发，拒绝继续盲等")

        full_team = False
        for _ in range(60):
            time.sleep(1.0)
            text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
            if "R275_FULL_TEAM" in text:
                full_team = True
                break
        bot_seen = "R275_BOT_SEEN" in text
        if not bot_seen:
            raise RuntimeError("没有 BOT 登记，测法无效")

        sys.path.insert(0, str(ROOT / "tool"))
        import r144_launch_capture as cap

        # 命令下达后 10 秒：BOT 应在低区起步/接近坡脚。
        time.sleep(10.0)
        focus(hwnd)
        size_a = cap.screenshot(hwnd, OUT_A)

        # 再 35 秒：BOT 应在坡体中段或已上坡。
        time.sleep(35.0)
        focus(hwnd)
        size_b = cap.screenshot(hwnd, OUT_B)

        # 再 30 秒：判定是否到台面。
        time.sleep(30.0)
        focus(hwnd)
        size_c = cap.screenshot(hwnd, OUT_C)

        text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
        shutil.copy2(CONSOLE, OUT_CONSOLE)
        bad_post = console_bad(text)
        noise_post = console_noise(text)

        host_rows, bot_rows = [], []
        for m in POS_RE.finditer(text):
            row = {
                "t": float(m.group(1)), "i": int(m.group(2)), "tag": m.group(3),
                "aid": int(m.group(4)), "x": float(m.group(5)), "y": float(m.group(6)),
                "z": float(m.group(7)),
            }
            (host_rows if row["tag"] == "HOST" else bot_rows).append(row)

        decisions = list(HOST_DECISION_RE.finditer(text))
        host_decision_line = decisions[-1].group(0) if decisions else ""
        host_not_bot = bool(decisions and decisions[-1].group(3).lower() == "false")
        ctx = HOST_CONTEXT_RE.search(text)
        host_in_survivors = bool(ctx and ctx.group(1).lower() == "true")
        local_player_spectator = not host_in_survivors
        bot_identity = {int(m.group(1)): m.group(2).lower() == "true" for m in BOT_NEW_RE.finditer(text)}
        target_bot_identity_ok = all(bot_identity.get(i) is True for i in range(3))
        cmd_lines = [ln.strip() for ln in text.splitlines() if ln.startswith("R275_BOT_CMD")]
        cmd_matches = list(BOT_CMD_RE.finditer(text))
        cmd_count = len(cmd_matches)
        cmd_ok_all = bool(cmd_matches) and all(m.group(2).lower() == "true" for m in cmd_matches)

        area_ids = {}
        for m in AREA_RE.finditer(text):
            area_ids[m.group(1)] = int(m.group(2))
        path_counts = {}
        for m in PATH_RE.finditer(text):
            path_counts[m.group(1)] = {
                "a": m.group(2), "b": m.group(3), "ok": m.group(4),
                "count": int(m.group(5)), "aid_a": int(m.group(6)), "aid_b": int(m.group(7)),
            }
        foot_grid = [
            {"x": float(m.group(1)), "y": float(m.group(2)), "id": int(m.group(3))}
            for m in GRID_RE.finditer(text)
        ]
        adj = [
            {"tag": m.group(1), "a": int(m.group(2)), "b": int(m.group(3)), "conn": m.group(4)}
            for m in ADJ_RE.finditer(text)
        ]

        ramp_ids = {area_ids.get(k, -1) for k in ("ramp_low", "ramp_mid", "ramp_top", "main_join")} - {-1}
        deck_id = area_ids.get("deck", -1)
        ramp_top_id = area_ids.get("ramp_top", -1)
        main_join_id = area_ids.get("main_join", -1)

        bot_ids = sorted({r["i"] for r in bot_rows})
        target_ids = [i for i in bot_ids if 1 <= i <= 3]
        extra_ids = [i for i in bot_ids if i not in target_ids]

        def dist(a: dict, b: dict) -> float:
            """三维欧氏距离。"""
            return math.sqrt((a["x"] - b["x"]) ** 2 + (a["y"] - b["y"]) ** 2 + (a["z"] - b["z"]) ** 2)

        bot_summary = {}
        for i in bot_ids:
            rows = [r for r in bot_rows if r["i"] == i]
            if not rows:
                continue
            first, last = rows[0], rows[-1]
            area_seq = []
            last_aid = None
            for r in rows:
                if r["aid"] != last_aid:
                    area_seq.append({"t": r["t"], "aid": r["aid"], "z": r["z"]})
                    last_aid = r["aid"]
            # 目标判定：deck 模式看 z192 台面；ramp 模式看长坡上段；top 模式看主坡接口 z89.6。
            if MODE == "ramp":
                reached_target = any(
                    (r["aid"] == ramp_top_id)
                    or (r["z"] >= 60.0 and 2190.0 <= r["x"] <= 2270.0 and 1620.0 <= r["y"] <= 1700.0)
                    for r in rows
                )
            elif MODE == "top":
                reached_target = any(
                    (r["aid"] == main_join_id)
                    or (r["z"] >= 86.0 and 2100.0 <= r["x"] <= 2175.0 and 1620.0 <= r["y"] <= 1680.0)
                    for r in rows
                )
            else:
                reached_target = any(
                    (r["aid"] == deck_id)
                    or (r["z"] >= 188.0 and 2090.0 <= r["x"] <= 2200.0 and 1840.0 <= r["y"] <= 2010.0)
                    for r in rows
                )
            bot_summary[str(i)] = {
                "samples": len(rows),
                "first": first,
                "last": last,
                "max_z": max(r["z"] for r in rows),
                "unique_area_ids": sorted({r["aid"] for r in rows}),
                "area_sequence": area_seq,
                "total_disp": round(dist(first, last), 3),
                "moved_total": dist(first, last) >= 20.0,
                "entered_ramp_area": any(r["aid"] in ramp_ids for r in rows),
                "reached_deck_area": reached_target,
            }

        target_summary = {str(i): bot_summary[str(i)] for i in target_ids if str(i) in bot_summary}
        bots_reached_deck = sum(1 for v in target_summary.values() if v["reached_deck_area"])
        bot_pass = len(target_ids) == 3 and len(target_summary) == 3 and bots_reached_deck == 3

        host_final = host_rows[-1] if host_rows else None
        host_at_deck = bool(
            host_final and host_final["z"] >= 188.0
            and 2090.0 <= host_final["x"] <= 2200.0
        )
        map_names = re.findall(r"^Map:\s*(\S+)", text, re.M)
        wrong_maps = sorted({n for n in map_names if n != PROBE_MAP})
        wrong_map = bool(wrong_maps)
        host_changelevel = text.count("Host_Changelevel")
        credits = text.count("credits")
        survivor_max = max([int(m.group(1)) for m in re.finditer(r"R275_SURVIVOR_COUNT n=(\d+)", text)] or [0])
        special_lines = [ln.strip() for ln in text.splitlines() if ln.startswith("R275_SPECIAL_KILL")]

        # NAV 是否跨过坡脚：地面与坡脚 area 的路径计数是核心判据。
        low_to_ramp = path_counts.get("foot_east_to_ramp_low", {}).get("count", -1)
        low_a_to_ramp = path_counts.get("low_a_to_ramp_low", {}).get("count", -1)
        ramp_chain_ok = all(
            path_counts.get(k, {}).get("ok") == "true" and path_counts.get(k, {}).get("count", 0) > 0
            for k in ("ramp_low_to_ramp_mid", "ramp_mid_to_ramp_top", "ramp_top_to_main_join")
        )
        nav_query_ok = all(area_ids.get(k, -1) != -1 for k in ("low_a", "ramp_low", "ramp_mid", "ramp_top", "main_join", "deck"))
        foot_grid_connected = len({g["id"] for g in foot_grid if g["id"] != -1}) <= 2

        test_valid = (
            loaded and key_seen and full_team and bot_seen
            and not bad_pre and not bad_post
            and host_not_bot
            and not wrong_map
            and host_changelevel == 0
            and credits == 0
            and len(target_ids) == 3
            and target_bot_identity_ok
            and cmd_count == 3 and cmd_ok_all
            and survivor_max >= 4
            and text.count("R275_KEY_F12") == 1
            and len(special_lines) == 0
        )
        pass_test = test_valid and bot_pass

        if test_valid and not bot_pass:
            if all(not v["entered_ramp_area"] for v in target_summary.values()):
                failure_class = "never_entered_ramp_area"
            elif any(v["entered_ramp_area"] and not v["reached_deck_area"] for v in target_summary.values()):
                failure_class = "stopped_on_or_after_ramp"
            else:
                failure_class = "bot_not_on_deck_unknown"
        else:
            failure_class = ""

        proc.kill()
        proc.wait(timeout=8)
        time.sleep(2.0)

        probe_nav_header = struct.unpack_from("<I", PROBE_NAV_SRC.read_bytes(), 12)[0]
        formal_nav_header = struct.unpack_from("<I", FORMAL_NAV.read_bytes(), 12)[0]

        result = {
            "round": "R276",
            "map": FORMAL_MAP,
            "mode": "readonly_nav_connectivity_and_commandabot",
            "target_mode": MODE,
            "pass": pass_test,
            "test_valid": test_valid,
            "bot_pass": bot_pass,
            "failure_class": failure_class,
            "console_bad_pre": bad_pre,
            "console_bad_post": bad_post,
            "console_noise_pre": noise_pre,
            "console_noise_post": noise_post,
            "host_decision_line": host_decision_line,
            "host_not_bot": host_not_bot,
            "host_in_survivors": host_in_survivors,
            "local_player_spectator": local_player_spectator,
            "host_at_deck": host_at_deck,
            "target_bot_identity_ok": target_bot_identity_ok,
            "bot_command_lines": cmd_lines,
            "bot_command_count": cmd_count,
            "bot_command_ok": cmd_ok_all,
            "changelevel_disabled": changelevel_disabled,
            "survivor_count_max": survivor_max,
            "special_kill_lines": special_lines,
            "key_f12_count": text.count("R275_KEY_F12"),
            "sb_add_done": "R275_SB_ADD_DONE" in text,
            "bot_seen": bot_seen,
            "full_team": full_team,
            "bot_ids_all": bot_ids,
            "target_bot_ids": target_ids,
            "extra_bot_ids": extra_ids,
            "bots_reached_deck": bots_reached_deck,
            "bots_reached_target": bots_reached_deck,
            "bot_summary": bot_summary,
            "target_bot_summary": target_summary,
            "host_final": host_final,
            "map_names": map_names,
            "wrong_map": wrong_map,
            "host_changelevel_count": host_changelevel,
            "credits_count": credits,
            "nav_area_ids": area_ids,
            "ramp_area_ids": sorted(ramp_ids),
            "deck_area_id": deck_id,
            "path_counts": path_counts,
            "low_to_ramp_count": low_to_ramp,
            "low_a_to_ramp_count": low_a_to_ramp,
            "ramp_chain_ok": ramp_chain_ok,
            "nav_query_ok": nav_query_ok,
            "foot_grid": foot_grid,
            "foot_grid_area_count": len({g["id"] for g in foot_grid if g["id"] != -1}),
            "foot_grid_connected": foot_grid_connected,
            "adjacency": adj,
            "probe_bsp_bytes": PROBE_BSP_SRC.stat().st_size,
            "probe_bsp_sha256": sha(PROBE_BSP_SRC),
            "probe_nav_bytes": PROBE_NAV_SRC.stat().st_size,
            "probe_nav_sha256": sha(PROBE_NAV_SRC),
            "probe_nav_header": probe_nav_header,
            "formal_vmf_bytes": FORMAL_VMF.stat().st_size,
            "formal_vmf_sha256": sha(FORMAL_VMF),
            "formal_bsp_bytes": FORMAL_BSP.stat().st_size,
            "formal_bsp_sha256": sha(FORMAL_BSP),
            "formal_nav_bytes": FORMAL_NAV.stat().st_size,
            "formal_nav_sha256": sha(FORMAL_NAV),
            "formal_nav_header": formal_nav_header,
            "game_formal_bsp_sha256": sha(GAME_FORMAL_BSP),
            "game_formal_nav_sha256": sha(GAME_FORMAL_NAV),
            "formal_unchanged": (
                sha(FORMAL_VMF) == manifest["formal_vmf_pre"]["sha256"]
                and sha(FORMAL_BSP) == manifest["formal_bsp_pre"]["sha256"]
                and sha(FORMAL_NAV) == manifest["formal_nav_pre"]["sha256"]
            ),
            "screenshot_low_a": {"path": str(OUT_A), "size": list(size_a) if size_a else [0, 0],
                                 "bytes": OUT_A.stat().st_size if OUT_A.exists() else 0, "sha256": sha(OUT_A)},
            "screenshot_ramp_b": {"path": str(OUT_B), "size": list(size_b) if size_b else [0, 0],
                                  "bytes": OUT_B.stat().st_size if OUT_B.exists() else 0, "sha256": sha(OUT_B)},
            "screenshot_deck_c": {"path": str(OUT_C), "size": list(size_c) if size_c else [0, 0],
                                  "bytes": OUT_C.stat().st_size if OUT_C.exists() else 0, "sha256": sha(OUT_C)},
            "console_bytes": OUT_CONSOLE.stat().st_size,
            "backup_dir": str(backup),
        }
        OUT_JSON.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        manifest["result"] = result
        OUT_MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if test_valid else 1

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
