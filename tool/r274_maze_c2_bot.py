# -*- coding: utf-8 -*-
"""R274：maze_c2 BOT 测法复核（只读探针，不改正式 BSP/NAV/VMF）。

核心改动只在测试方法：
- 主机先在北侧地面 12 秒，给 BOT 一个可跟随的起点，再移到 U 台面；
- BOT 出生点只设置一次，不再每 tick 强制 SetOrigin；
- 每个采样同时记录 NAV area ID，区分“没进入坡道”与“在坡道中段停住”；
- 禁用换关触发器、central panic、普通感染者，避免 R266/R268 的污染；
- 不执行 nav_generate，不写正式 NAV，不重编译。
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

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
L4D = GAME / "left4dead2"
PROBE_MAP = "_r274_bot_probe_v5"
FORMAL_MAP = "maze_c2"
PROBE_BSP_SRC = ROOT / "maps" / f"{PROBE_MAP}.bsp"
PROBE_NAV_SRC = ROOT / "maps" / f"{PROBE_MAP}.nav"
GAME_BSP = L4D / "maps" / f"{PROBE_MAP}.bsp"
GAME_NAV = L4D / "maps" / f"{PROBE_MAP}.nav"
FORMAL_VMF = ROOT / "maps" / f"{FORMAL_MAP}.vmf"
FORMAL_BSP = ROOT / "maps" / f"{FORMAL_MAP}.bsp"
FORMAL_NAV = ROOT / "maps" / f"{FORMAL_MAP}.nav"
GAME_FORMAL_BSP = L4D / "maps" / f"{FORMAL_MAP}.bsp"
GAME_FORMAL_NAV = L4D / "maps" / f"{FORMAL_MAP}.nav"
NUT_SRC = ROOT / "tool" / "r274_bot_probe_v5.nut"
NUT_DST = L4D / "scripts" / "vscripts" / "r274_bot_probe_v5.nut"
CFG = L4D / "cfg" / "r274_bot_probe_v5.cfg"
CONSOLE = L4D / "console.log"
OUT_A = ROOT / "reports" / "R274_maze_c2_bot_ground_a_v5.png"
OUT_B = ROOT / "reports" / "R274_maze_c2_bot_deck_b_v5.png"
OUT_C = ROOT / "reports" / "R274_maze_c2_bot_deck_c_v5.png"
OUT_CONSOLE = ROOT / "reports" / "R274_maze_c2_bot_console_v5.log"
OUT_JSON = ROOT / "reports" / "R274_maze_c2_bot_method_audit_v5.json"
OUT_MANIFEST = ROOT / "reports" / "R274_bot_manifest_v5.json"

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
    r"R274_POS t=([0-9.]+) i=(\d+) (HOST|BOT) aid=(-?\d+) "
    r"x=(-?[0-9.]+) y=(-?[0-9.]+) z=(-?[0-9.]+) "
    r"vx=(-?[0-9.]+) vy=(-?[0-9.]+) vz=(-?[0-9.]+) phase=(ground|deck)"
)
AREA_RE = re.compile(r"R274_NAVAREA tag=(\S+) id=(-?\d+) c=(\S+)")
PATH_RE = re.compile(r"R274_NAVPATH tag=(\S+) a=(\w+) b=(\w+) ok=(\w+) count=(\d+)")
HOST_DECISION_RE = re.compile(
    r"R274_HOST_DECISION lsh_bot=(\w+) human=(\w+) host_bot=(\w+)"
)
HOST_CONTEXT_RE = re.compile(
    r"R274_HOST_CONTEXT host_in_survivors=(\w+) survivors=(\d+)"
)
BOT_NEW_RE = re.compile(r"R274_BOT_NEW idx=(\d+) .+ bot=(\w+)")
BOT_CMD_RE = re.compile(r"R274_BOT_CMD idx=(\d+) ok=(\w+)")


def sha(path: Path) -> str:
    """返回大写 SHA256；不存在返回空串。"""
    return hashlib.sha256(path.read_bytes()).hexdigest().upper() if path.exists() else ""


def console_bad(text: str) -> list[str]:
    """只匹配真正影响载入/运行的错误。"""
    return [p for p in BAD_PATTERNS if p in text]


def console_noise(text: str) -> dict[str, int]:
    """记录已知引擎/地图噪声，避免误报为本轮新增。"""
    return {p: text.count(p) for p in KNOWN_NOISE}


def process_names() -> set[str]:
    """读取进程名，拒绝双实例/编译并行。"""
    out = subprocess.run(["tasklist"], capture_output=True, text=True, encoding="utf-8", errors="ignore").stdout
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
    """只按一次 F12；一次 F12 内只发 3 个 sb_add。"""
    user32 = ctypes.windll.user32
    user32.keybd_event(0x7B, 0x58, 0, 0)
    time.sleep(0.08)
    user32.keybd_event(0x7B, 0x58, 2, 0)


def dist(a: dict, b: dict) -> float:
    """三维欧氏距离。"""
    return math.sqrt((a["x"] - b["x"]) ** 2 + (a["y"] - b["y"]) ** 2 + (a["z"] - b["z"]) ** 2)


def parse_positions(text: str):
    """解析 R274_POS；返回 host 与 bots，bots 以稳定 i 索引。"""
    host, bots = [], []
    for m in POS_RE.finditer(text):
        row = {
            "t": float(m.group(1)),
            "i": int(m.group(2)),
            "tag": m.group(3),
            "aid": int(m.group(4)),
            "x": float(m.group(5)),
            "y": float(m.group(6)),
            "z": float(m.group(7)),
            "vx": float(m.group(8)),
            "vy": float(m.group(9)),
            "vz": float(m.group(10)),
            "phase": m.group(11),
        }
        (host if row["tag"] == "HOST" else bots).append(row)
    return host, bots


def main() -> int:
    """执行一次单实例、无感染者、无换图的 BOT 测法复核。"""
    started = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup = Path(r"D:\L4D2_Work") / f"R274_bot_backup_v5_{started}"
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
        raise RuntimeError("探针 BSP/NAV 缺失，先跑 r274_make_probe.py")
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
    shutil.copy2(NUT_SRC, backup / "r274_bot_probe_v5.nut")
    OUT_MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    try:
        # 安装临时探针；正式 BSP/NAV 不动。
        shutil.copy2(PROBE_BSP_SRC, GAME_BSP)
        shutil.copy2(PROBE_NAV_SRC, GAME_NAV)
        shutil.copy2(NUT_SRC, NUT_DST)
        installed = True

        # V3 一次 F12 发 3 个 sb_add；team=2 过滤后只保留 3 名目标幸存者，
        # 重复发 sb_add 会把 Tank/额外幸存者混进玩家数组，V1 已踩过这个坑。
        CFG.write_text(
            "// R274 V3 TEMP BOT METHOD PROBE: three sb_add, no nav_generate\n"
            'bind F12 "echo R274_KEY_F12;sv_cheats 1;god 1;z_common_limit 0;'
            'z_mob_spawn_min_size 0;z_mob_spawn_max_size 0;director_no_specials 1;'
            'sb_add;sb_add;sb_add;echo R274_SB_ADD_DONE"\n'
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
            "+sv_cheats", "1", "+maxplayers", "4", "+exec", CFG.name, "+map", PROBE_MAP, "coop",
        ], cwd=str(GAME))

        # 先等地图与 VScript 载入；按键前必须读 console 确认无致命错误。
        loaded = False
        script_ok = False
        text = ""
        for _ in range(300):
            time.sleep(0.5)
            if CONSOLE.exists():
                text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
                loaded = f"Map: {PROBE_MAP}" in text
                script_ok = "R274_THINK_START" in text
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
        # 换关禁用日志是测试有效性的关键；如果没有，不盲测。
        changelevel_disabled = "R274_DISABLE_CHANGELEVEL" in text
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
            if "R274_KEY_F12" in text:
                key_seen = True
                break
        if not key_seen:
            raise RuntimeError("F12 未触发，拒绝继续盲等")

        # 等 3 名 BOT 登记；只按一次 F12，不补按。
        full_team = False
        for _ in range(60):
            time.sleep(1.0)
            text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
            if "R274_FULL_TEAM" in text:
                full_team = True
                break
        bot_seen = "R274_BOT_SEEN" in text
        if not bot_seen:
            raise RuntimeError("没有 BOT 登记，测法无效")

        # 抓地面阶段证据：BOT 先在主机地面目标附近起步。
        time.sleep(6.0)
        sys.path.insert(0, str(ROOT / "tool"))
        import r144_launch_capture as cap
        focus(hwnd)
        size_a = cap.screenshot(hwnd, OUT_A)

        # 等主机切到台面，再给 BOT 25 秒寻路上坡。
        for _ in range(40):
            time.sleep(0.5)
            text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
            if "R274_PHASE t=" in text and "phase=deck" in text:
                break
        time.sleep(25.0)
        focus(hwnd)
        size_b = cap.screenshot(hwnd, OUT_B)
        time.sleep(20.0)
        focus(hwnd)
        size_c = cap.screenshot(hwnd, OUT_C)

        text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
        shutil.copy2(CONSOLE, OUT_CONSOLE)
        bad_post = console_bad(text)
        noise_post = console_noise(text)

        host, bots = parse_positions(text)
        host_decisions = list(HOST_DECISION_RE.finditer(text))
        host_decision = host_decisions[-1] if host_decisions else None
        host_decision_line = host_decision.group(0) if host_decision else ""
        # R274：主机必须是真人；若最终 listen host 是 BOT，本轮测法直接判无效。
        host_not_bot = bool(host_decision and host_decision.group(3).lower() == "false")
        host_context = HOST_CONTEXT_RE.search(text)
        host_in_survivors = bool(
            host_context and host_context.group(1).lower() == "true"
        )
        local_player_spectator = not host_in_survivors
        bot_identity = {
            int(m.group(1)): m.group(2).lower() == "true"
            for m in BOT_NEW_RE.finditer(text)
        }
        target_bot_identity_ok = all(bot_identity.get(i) is True for i in range(3))
        cmd_lines = [ln.strip() for ln in text.splitlines() if ln.startswith("R274_BOT_CMD")]
        cmd_matches = list(BOT_CMD_RE.finditer(text))
        cmd_count = len(cmd_matches)
        cmd_ok_all = bool(cmd_matches) and all(m.group(2).lower() == "true" for m in cmd_matches)
        bot_ids = sorted({r["i"] for r in bots})
        area_lines = [ln.strip() for ln in text.splitlines() if ln.startswith("R274_NAVAREA")]
        path_lines = [ln.strip() for ln in text.splitlines() if ln.startswith("R274_NAVPATH ")]
        path_area_lines = [ln.strip() for ln in text.splitlines() if ln.startswith("R274_NAVPATH_AREA")]
        bot_new_lines = [ln.strip() for ln in text.splitlines() if ln.startswith("R274_BOT_NEW")]
        clean_lines = [ln.strip() for ln in text.splitlines() if ln.startswith("R274_CLEAN")]
        survivor_lines = [ln.strip() for ln in text.splitlines() if ln.startswith("R274_SURVIVOR_COUNT")]
        special_lines = [ln.strip() for ln in text.splitlines() if ln.startswith("R274_SPECIAL_KILL")]

        area_ids = {}
        for m in AREA_RE.finditer(text):
            area_ids[m.group(1)] = int(m.group(2))
        path_counts = {}
        for m in PATH_RE.finditer(text):
            path_counts[m.group(1)] = {
                "a": m.group(2), "b": m.group(3), "ok": m.group(4), "count": int(m.group(5))
            }
        ramp_ids = {area_ids.get(k, -1) for k in ("ramp_low", "ramp_mid", "ramp_high")} - {-1}
        deck_id = area_ids.get("deck", -1)

        bot_summary = {}
        for i in bot_ids:
            rows = [r for r in bots if r["i"] == i]
            if not rows:
                continue
            ground_rows = [r for r in rows if r["phase"] == "ground"]
            deck_rows = [r for r in rows if r["phase"] == "deck"]
            first = rows[0]
            last = rows[-1]
            last_ground = ground_rows[-1] if ground_rows else None
            last_deck = deck_rows[-1] if deck_rows else None
            ground_disp = dist(first, last_ground) if last_ground is not None else 0.0
            deck_disp = dist(deck_rows[0], last_deck) if deck_rows else 0.0
            total_disp = dist(first, last)
            area_seq = []
            last_aid = None
            for r in rows:
                if r["aid"] != last_aid:
                    area_seq.append({"t": r["t"], "aid": r["aid"], "z": r["z"]})
                    last_aid = r["aid"]
            bot_summary[str(i)] = {
                "samples": len(rows),
                "first": first,
                "last": last,
                "last_ground": last_ground,
                "last_deck": last_deck,
                "max_z": max(r["z"] for r in rows),
                "min_z": min(r["z"] for r in rows),
                "max_area_id": max(r["aid"] for r in rows),
                "unique_area_ids": sorted({r["aid"] for r in rows}),
                "area_sequence": area_seq,
                "ground_disp": round(ground_disp, 3),
                "deck_disp": round(deck_disp, 3),
                "total_disp": round(total_disp, 3),
                "moved_ground": ground_disp >= 20.0,
                "moved_total": total_disp >= 20.0,
                "entered_ramp_area": any(r["aid"] in ramp_ids for r in rows),
                # 台面不只一个 NAV area（1256/1217 都是 U 台顶面）；用 z 高度兜底，
                # 避免 BOT 站在相邻顶面 area 时被误判为“没上台”。
                "reached_deck_area": any(
                    (r["aid"] == deck_id)
                    or (r["z"] >= 31.5 and 1700.0 <= r["x"] <= 2100.0 and 1420.0 <= r["y"] <= 1750.0)
                    for r in rows
                ),
            }

        host_final = host[-1] if host else None
        map_names = re.findall(r"^Map:\s*(\S+)", text, re.M)
        wrong_maps = sorted({n for n in map_names if n != PROBE_MAP})
        wrong_map = bool(wrong_maps)
        host_changelevel = text.count("Host_Changelevel")
        credits = text.count("credits")
        nav_count_lines = [ln.strip() for ln in text.splitlines() if ln.startswith(("R274_NAVCOUNT", "R274_NAV_READY"))]
        boss_disabled = (
            "R274_DISABLE_BOSS_TRIGGER" in text
            and "R274_KILL_TANK_SPAWN" in text
            and "R274_KILL_WITCH_SPAWN" in text
        )
        boss_tank_count = text.count("MAZE_BOSS_TANK")
        survivor_max = max([int(m.group(1)) for m in re.finditer(r"R274_SURVIVOR_COUNT n=(\d+)", text)] or [0])
        nav_query_ok = all(area_ids.get(k, -1) != -1 for k in ("ground_center", "ramp_low", "ramp_mid", "ramp_high", "deck"))
        path_ok = all(
            path_counts.get(k, {}).get("ok") == "true" and path_counts.get(k, {}).get("count", 0) > 0
            for k in ("ground_center_to_deck", "ground_bot0_to_deck", "ground_bot1_to_deck", "ground_bot2_to_deck")
        )
        # V4 只把最先登记的 idx=1..3 当目标；第 4 个补位 BOT 单独记录，不混入判定。
        target_ids = [i for i in bot_ids if 1 <= i <= 3]
        extra_ids = [i for i in bot_ids if i not in target_ids]
        target_summary = {
            str(i): bot_summary[str(i)] for i in target_ids if str(i) in bot_summary
        }
        bot_pass = (
            len(target_ids) == 3
            and len(target_summary) == 3
            and all(v["reached_deck_area"] for v in target_summary.values())
        )
        ai_control_ok = any(v["moved_ground"] for v in target_summary.values())
        frozen_all = all(v["total_disp"] < 5.0 for v in target_summary.values())
        host_at_deck = bool(
            host_final
            and host_final.get("phase") == "deck"
            and abs(host_final.get("z", 0.0) - 32.0) <= 2.0
        )
        test_valid = (
            loaded and key_seen and full_team and bot_seen
            and not bad_pre and not bad_post
            and host_not_bot
            and host_at_deck
            and not wrong_map
            and host_changelevel == 0
            and credits == 0
            and nav_count_lines
            and nav_query_ok and path_ok
            and len(target_ids) == 3
            and len(bot_new_lines) >= 3
            and target_bot_identity_ok
            and cmd_count == 3
            and cmd_ok_all
            and survivor_max >= 4
            and boss_disabled
            and boss_tank_count == 0
            and not special_lines
            and text.count("R274_KEY_F12") == 1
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

        # 关游戏并清理临时探针；正式 BSP/NAV 从未写入。
        proc.kill()
        proc.wait(timeout=8)
        time.sleep(2.0)
        probe_nav_header = struct.unpack_from("<I", PROBE_NAV_SRC.read_bytes(), 12)[0]
        formal_nav_header = struct.unpack_from("<I", FORMAL_NAV.read_bytes(), 12)[0]

        result = {
            "round": "R274",
            "map": FORMAL_MAP,
            "mode": "readonly_bot_method_control_probe",
            "pass": pass_test,
            "test_valid": test_valid,
            "bot_pass": bot_pass,
            "failure_class": failure_class,
            "ai_control_ok": ai_control_ok,
            "frozen_all": frozen_all,
            "nav_query_ok": nav_query_ok,
            "path_ok": path_ok,
            "console_bad_pre": bad_pre,
            "console_bad_post": bad_post,
            "console_noise_pre": noise_pre,
            "console_noise_post": noise_post,
            "host_decision_line": host_decision_line,
            "host_not_bot": host_not_bot,
            "host_in_survivors": host_in_survivors,
            "local_player_spectator": local_player_spectator,
            "target_bot_identity_ok": target_bot_identity_ok,
            "bot_command_lines": cmd_lines,
            "bot_command_count": cmd_count,
            "bot_command_ok": cmd_ok_all,
            "host_is_player_abot_fix": True,
            "changelevel_disabled": changelevel_disabled,
            "boss_disabled": boss_disabled,
            "boss_tank_count": boss_tank_count,
            "survivor_count_max": survivor_max,
            "survivor_count_lines": survivor_lines,
            "special_kill_lines": special_lines,
            "key_f12_count": text.count("R274_KEY_F12"),
            "sb_add_done": "R274_SB_ADD_DONE" in text,
            "bot_seen": bot_seen,
            "full_team": full_team,
            "bot_new_count": len(bot_new_lines),
            "bot_ids_all": bot_ids,
            "target_bot_ids": target_ids,
            "extra_bot_ids": extra_ids,
            "extra_bot_count": len(extra_ids),
            "bots_reached_deck": sum(1 for v in target_summary.values() if v["reached_deck_area"]),
            "bot_summary": bot_summary,
            "target_bot_summary": target_summary,
            "host_final": host_final,
            "map_names": map_names,
            "wrong_maps": wrong_maps,
            "wrong_map": wrong_map,
            "host_changelevel_count": host_changelevel,
            "credits_count": credits,
            "nav_area_ids": area_ids,
            "ramp_area_ids": sorted(ramp_ids),
            "deck_area_id": deck_id,
            "path_counts": path_counts,
            "nav_area_lines": area_lines,
            "nav_path_lines": path_lines,
            "nav_path_area_lines": path_area_lines,
            "bot_new_lines": bot_new_lines,
            "clean_lines": clean_lines,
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
            "screenshot_ground": {"path": str(OUT_A), "size": list(size_a) if size_a else [0, 0], "bytes": OUT_A.stat().st_size if OUT_A.exists() else 0, "sha256": sha(OUT_A)},
            "screenshot_deck_b": {"path": str(OUT_B), "size": list(size_b) if size_b else [0, 0], "bytes": OUT_B.stat().st_size if OUT_B.exists() else 0, "sha256": sha(OUT_B)},
            "screenshot_deck_c": {"path": str(OUT_C), "size": list(size_c) if size_c else [0, 0], "bytes": OUT_C.stat().st_size if OUT_C.exists() else 0, "sha256": sha(OUT_C)},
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
