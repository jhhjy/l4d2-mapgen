# -*- coding: utf-8 -*-
"""R375：NAV 面 z 分布转储 + 分段连通探针（只读）。

要回答两个问题（cruise c2：上层甲板是否真的零 NAV、断在哪一跳）：
  1) 引擎 NAV 面到底分布在哪些高度？——优先用 NavMesh.GetAllNavAreas() 遍历，
     若该 API 在本引擎不存在，退化为「分层网格采样」：在 z=40/250/460/690 四个高度
     铺 x/y 网格，逐点 GetNearestNavArea，统计命中的面中心 z 直方图。
  2) 四层甲板之间的楼梯是否可上行？——按生成器真实楼梯坐标做分段探针：
     货舱→一层、一层→二层、二层→露天、露天→换关体。
     全部走 NavMesh.GetNavAreasFromBuildPath，返回路径面数即引擎真值。

为什么不用引擎自带 nav 分析工具：L4D2 没有开放 nav 面枚举的稳定命令行；
script_execute 是唯一在「已安装 VPK + 无 logic_script」条件下可用的通道。

用法：
  python tool\\r375_navdump.py --map all15_cruise_r354full_c2 --tag r375
输出：
  reports\\r375_navdump_<map>.json
"""
from __future__ import annotations

import argparse
import ctypes
import json
import shutil
import subprocess
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
L4D = GAME / "left4dead2"
CONSOLE = L4D / "console.log"
NUT_DST = L4D / "scripts" / "vscripts" / "r375_navdump.nut"
CFG = L4D / "cfg" / "r375_navdump_test.cfg"
REPORTS = ROOT / "reports"

BAD_PATTERNS = (
    "FATAL ERROR",
    "Engine Error",
    "Executable crashed",
    "Unable to load",
    "Failed to load",
    "CModelLoader",
)

# cruise c2 的分段点位（来自 gen_cruise.mjs：Z_HOLD=0 / Z_D1=208 / Z_D2=416 / Z_D3=640）
# 每段 b 点都取「上一层甲板面 + 8」，避免正好贴在板底。
PAIRS = [
    ("spawn_to_hold_north", [-1792, 0, 32], [-1500, 0, 40]),
    ("stair1_bottom_to_top", [-900, 0, 16], [-460, 0, 216]),
    ("deck1_to_stair2_top", [-300, 0, 216], [540, 0, 424]),
    ("deck2_to_stair3_top", [1100, -420, 424], [1660, -420, 648]),
    ("deck3_to_exit", [1700, -420, 648], [2260, 0, 648]),
]

GRID_Z = (40, 250, 460, 690)
GRID_X = list(range(-2400, 2401, 200))
GRID_Y = (-600, -300, 0, 300, 600)


def focus_window() -> int:
    """找游戏窗口并切前台；返回窗口句柄，失败 0。"""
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
    if not found:
        return 0
    h = found[0]
    user32.ShowWindow(h, 9)
    user32.BringWindowToTop(h)
    user32.SetForegroundWindow(h)
    time.sleep(0.5)
    return h


def tap_key(vk: int) -> None:
    """敲一次键（按下再抬起）。"""
    user32 = ctypes.windll.user32
    user32.keybd_event(vk, 0x43, 0, 0)
    time.sleep(0.08)
    user32.keybd_event(vk, 0x43, 2, 0)


def build_nut(map_name: str) -> str:
    """拼探针脚本：先转储 NAV 面 z 分布，再跑五段连通。"""
    def vec(p):
        return f"Vector({p[0]}, {p[1]}, {p[2]})"

    pair_body = "\n".join(
        f'R375Pair("{tag}", {vec(a)}, {vec(b)});' for tag, a, b in PAIRS
    )
    grid_x = ", ".join(str(v) for v in GRID_X)
    grid_y = ", ".join(str(v) for v in GRID_Y)
    grid_z = ", ".join(str(v) for v in GRID_Z)

    return f"""// R375 NAV 面 z 分布转储 + 楼梯分段探针（只读：不生成 NAV、不改地图文件）
// 目标图：{map_name}
Msg("R375_LOAD map={map_name}\\n");

// ---------- 一、API 能力探测 ----------
try
{{
    foreach (k, v in NavMesh)
    {{
        Msg("R375_KEY " + k + "\\n");
    }}
}}
catch (e)
{{
    Msg("R375_KEY_ERR " + e + "\\n");
}}
try
{{
    Msg("R375_COUNT n=" + NavMesh.GetNavAreaCount() + "\\n");
}}
catch (e)
{{
    Msg("R375_COUNT n=-1\\n");
}}

// ---------- 二、全量面枚举（若 API 存在） ----------
local allOk = false;
local arr = null;
try
{{
    arr = NavMesh.GetAllNavAreas();
    allOk = (arr != null);
}}
catch (e)
{{
    allOk = false;
}}
if (allOk)
{{
    local bucket = {{}};
    local n = 0;
    foreach (a in arr)
    {{
        local c = a.GetCenter();
        local key = (c.z / 64).tointeger() * 64;
        if (!(key in bucket)) bucket[key] <- 0;
        bucket[key] = bucket[key] + 1;
        n = n + 1;
    }}
    Msg("R375_ALL n=" + n + "\\n");
    foreach (k, v in bucket)
    {{
        Msg("R375_ZBUCKET z=" + k + " n=" + v + "\\n");
    }}
}}
else
{{
    Msg("R375_ALL n=-1 (GetAllNavAreas unavailable)\\n");
}}

// ---------- 三、分层网格采样（不依赖枚举 API 的独立口径） ----------
local gx = [{grid_x}];
local gy = [{grid_y}];
local gz = [{grid_z}];
local hist = {{}};
local miss = {{}};
foreach (z in gz)
{{
    local hit = 0;
    local total = 0;
    foreach (x in gx)
    {{
        foreach (y in gy)
        {{
            total = total + 1;
            local a = null;
            try {{ a = NavMesh.GetNearestNavArea(Vector(x, y, z), 512, false, false); }} catch (e) {{ a = null; }}
            if (a != null)
            {{
                local c = a.GetCenter();
                local key = (c.z / 64).tointeger() * 64;
                if (!(key in hist)) hist[key] <- 0;
                hist[key] = hist[key] + 1;
                hit = hit + 1;
            }}
        }}
    }}
    Msg("R375_GRID z=" + z + " hit=" + hit + " total=" + total + "\\n");
}}
foreach (k, v in hist)
{{
    Msg("R375_GRIDBUCKET z=" + k + " n=" + v + "\\n");
}}

// ---------- 四、分段连通 ----------
function R375Pair(tag, apos, bpos)
{{
    local a = null;
    local b = null;
    try {{ a = NavMesh.GetNearestNavArea(apos, 512, false, true); }} catch (e) {{ a = null; }}
    if (a == null) {{ try {{ a = NavMesh.GetNearestNavArea(apos, 512, false, false); }} catch (e) {{ a = null; }} }}
    try {{ b = NavMesh.GetNearestNavArea(bpos, 512, false, true); }} catch (e) {{ b = null; }}
    if (b == null) {{ try {{ b = NavMesh.GetNearestNavArea(bpos, 512, false, false); }} catch (e) {{ b = null; }} }}

    local path = {{}};
    local ok = false;
    if (a != null && b != null)
    {{
        try {{ ok = NavMesh.GetNavAreasFromBuildPath(a, b, bpos, 30000, 2, false, path); }} catch (e) {{ ok = false; }}
    }}
    Msg("R375_PAIR tag=" + tag
        + " a=" + (a != null ? "1" : "0")
        + " b=" + (b != null ? "1" : "0")
        + " ok=" + (ok ? "1" : "0")
        + " count=" + path.len() + "\\n");
    if (a != null) {{ local ca = a.GetCenter(); Msg("R375_A tag=" + tag + " id=" + a.GetID() + " c=" + ca.x + "," + ca.y + "," + ca.z + "\\n"); }}
    if (b != null) {{ local cb = b.GetCenter(); Msg("R375_B tag=" + tag + " id=" + b.GetID() + " c=" + cb.x + "," + cb.y + "," + cb.z + "\\n"); }}
}}

{pair_body}
Msg("R375_DONE\\n");
"""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--map", required=True, help="已安装 VPK 内的地图名")
    ap.add_argument("--tag", default="r375")
    ap.add_argument("--wait", type=int, default=120, help="等待进图秒数上限")
    args = ap.parse_args()

    # 安全门：一次只跑一个游戏实例
    out = subprocess.run(["tasklist"], capture_output=True, text=True, encoding="utf-8", errors="ignore").stdout
    names = {ln.split()[0].lower() for ln in out.splitlines() if ln.strip()}
    for n in ("left4dead2.exe", "vbsp.exe", "vvis.exe", "vrad.exe"):
        if n in names:
            raise SystemExit(f"已有 {n} 在运行，本轮不启游戏")

    REPORTS.mkdir(parents=True, exist_ok=True)
    NUT_DST.parent.mkdir(parents=True, exist_ok=True)
    NUT_DST.write_text(build_nut(args.map), encoding="utf-8")
    CFG.write_text(
        "// R375 NAV 面 z 分布探针：进图后 F10 执行一次\n"
        "sv_cheats 1\n"
        'bind F10 "script_execute r375_navdump"\n'
        "r_drawviewmodel 0\n",
        encoding="utf-8",
    )
    CONSOLE.unlink(missing_ok=True)

    proc = None
    started = datetime.now()
    try:
        proc = subprocess.Popen(
            [
                str(GAME / "left4dead2.exe"), "-game", "left4dead2",
                "-windowed", "-w", "1280", "-h", "720", "-noborder", "-novid",
                "-condebug", "-nopause", "-nocef", "-nogameoverlay",
                "+sv_cheats", "1", "+exec", CFG.name, "+map", args.map, "coop",
            ],
            cwd=str(GAME),
        )

        # 1) 等进图
        text = ""
        deadline = time.time() + args.wait
        while time.time() < deadline:
            time.sleep(0.5)
            if CONSOLE.exists():
                text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
                if f"Map: {args.map}" in text:
                    break
        else:
            raise RuntimeError("进图超时，console 未出现 Map 行")

        # 2) 场景稳定后敲 F10
        time.sleep(3.0)
        focus_window()
        tap_key(0x79)  # F10

        # 3) 等探针结束（网格采样 + 五段路径，给 120 秒）
        deadline = time.time() + 120
        while time.time() < deadline:
            time.sleep(0.5)
            text = CONSOLE.read_text(encoding="utf-8", errors="ignore") if CONSOLE.exists() else ""
            if "R375_DONE" in text:
                break
        else:
            focus_window()
            tap_key(0x79)
            deadline = time.time() + 60
            while time.time() < deadline:
                time.sleep(0.5)
                text = CONSOLE.read_text(encoding="utf-8", errors="ignore") if CONSOLE.exists() else ""
                if "R375_DONE" in text:
                    break

        lines = [ln.strip() for ln in text.splitlines() if ln.strip().startswith("R375_")]
        bad = [p for p in BAD_PATTERNS if p in text]

        # 4) 关游戏并核对零残留
        if proc.poll() is None:
            proc.kill()
            try:
                proc.wait(timeout=10)
            except Exception:
                pass
        time.sleep(1.5)
        out2 = subprocess.run(["tasklist"], capture_output=True, text=True, encoding="utf-8", errors="ignore").stdout
        names2 = {ln.split()[0].lower() for ln in out2.splitlines() if ln.strip()}
        residual = [n for n in ("left4dead2.exe", "vbsp.exe", "vvis.exe", "vrad.exe") if n in names2]

        console_copy = REPORTS / f"r375_navdump_{args.map}_console.log"
        if CONSOLE.exists():
            shutil.copy2(CONSOLE, console_copy)

        def grab(prefix: str) -> dict:
            out_map = {}
            for ln in lines:
                if not ln.startswith(prefix):
                    continue
                for token in ln[len(prefix):].strip().split():
                    if "=" in token:
                        k, v = token.split("=", 1)
                        try:
                            out_map[k] = int(v)
                        except ValueError:
                            out_map[k] = v
            return out_map

        keys = [ln[len("R375_KEY "):] for ln in lines if ln.startswith("R375_KEY ")]
        all_line = next((ln for ln in lines if ln.startswith("R375_ALL")), "")
        zbuckets = {}
        for ln in lines:
            if ln.startswith("R375_ZBUCKET"):
                d = grab("R375_ZBUCKET")
                if "z" in d:
                    zbuckets[str(d["z"])] = d.get("n")
        grid = [grab("R375_GRID") for ln in lines if ln.startswith("R375_GRID ")]
        grid_hist = {}
        for ln in lines:
            if ln.startswith("R375_GRIDBUCKET"):
                d = grab("R375_GRIDBUCKET")
                if "z" in d:
                    grid_hist[str(d["z"])] = d.get("n")

        pairs = []
        for ln in lines:
            if not ln.startswith("R375_PAIR"):
                continue
            rec = {"tag": "", "a_found": False, "b_found": False, "ok": False, "count": -1}
            for token in ln.split():
                if token.startswith("tag="):
                    rec["tag"] = token.split("=", 1)[1]
                elif token.startswith("a="):
                    rec["a_found"] = token.split("=")[1] == "1"
                elif token.startswith("b="):
                    rec["b_found"] = token.split("=")[1] == "1"
                elif token.startswith("ok="):
                    rec["ok"] = token.split("=")[1] == "1"
                elif token.startswith("count="):
                    rec["count"] = int(token.split("=")[1])
            pairs.append(rec)

        result = {
            "round": "R375",
            "tag": args.tag,
            "map": args.map,
            "nav_api_keys": keys,
            "nav_all_line": all_line,
            "nav_z_buckets": zbuckets,
            "grid_samples": grid,
            "grid_z_buckets": grid_hist,
            "pairs": pairs,
            "console_bad": bad,
            "residual_process": residual,
            "started": started.strftime("%Y-%m-%d %H:%M:%S"),
            "finished": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "lines": lines,
        }
        out_json = REPORTS / f"r375_navdump_{args.map}.json"
        out_json.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps({k: v for k, v in result.items() if k != "lines"}, ensure_ascii=False, indent=2))
        return 0 if (not bad and not residual and pairs) else 1

    finally:
        if proc is not None and proc.poll() is None:
            proc.kill()
            try:
                proc.wait(timeout=10)
            except Exception:
                pass
        NUT_DST.unlink(missing_ok=True)
        CFG.unlink(missing_ok=True)


if __name__ == "__main__":
    raise SystemExit(main())
