# -*- coding: utf-8 -*-
"""R372：引擎 NAV 路径探针（只读，判定「出生点 → 换关触发体」是否真的有路）。

背景：
  M3 要求 BOT 能从出生点走到关卡终点。历史做法是自己写走图脚本贴 W 顶，
  在四层甲板 / 台地这类立体图上是不可行的。本工具改用引擎自己的 NAV：
  NavMesh.GetNearestNavArea 把两端贴到最近的 NAV 面，
  NavMesh.GetNavAreasFromBuildPath 让引擎算一条路径，返回路径面数。
  引擎说有一条 N 个面的路，就等价于「BOT 在 NAV 层有路可走」；
  返回 false / count=0 才是真断链，再去查几何。

为什么走 script_execute：
  正式图是装在 addons 里的 VPK，没有挂探针用的 logic_script 实体；
  server.dll 里确认注册了 script_execute 命令，so 用 cfg 绑 F10 ->
  `script_execute r372_navpath` 在进图后手动触发一次，脚本跑完即打印日志。
  全程不生成 NAV、不改 BSP/VPK，脚本与 cfg 退出后删除。

用法：
  python tool\\r372_navpath_test.py --map all15_cruise_r354full_c1 --tag r372
输出：
  reports\\r372_navpath_<map>.json   探针结论（含路径面数、端点面中心）
  reports\\r372_navpath_<map>_console.log  原始 console 片段
"""
from __future__ import annotations

import argparse
import ctypes
import json
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
L4D = GAME / "left4dead2"
CONSOLE = L4D / "console.log"
POINTS = Path(r"D:\L4D2_Work\R372_nav\points.json")
NUT_DST = L4D / "scripts" / "vscripts" / "r372_navpath.nut"
CFG = L4D / "cfg" / "r372_navpath_test.cfg"
REPORTS = ROOT / "reports"

BAD_PATTERNS = (
    "FATAL ERROR",
    "Engine Error",
    "Executable crashed",
    "Unable to load",
    "Failed to load",
    "CModelLoader",
)


def focus_window() -> int:
    """找游戏窗口并切前台；返回窗口句柄，失败返回 0。"""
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


def build_nut(map_name: str, pairs) -> str:
    """拼出本图专用的探针脚本（点位内嵌，避免 VScript 读文件）。

    pairs: [(tag, apos[3], bpos[3]), ...]，一次进图可跑多组，用来定位断链段。
    """
    def vec(p):
        return f"Vector({p[0]}, {p[1]}, {p[2]})"

    body = "\n".join(
        f'R372Pair("{tag}", {vec(a)}, {vec(b)});' for tag, a, b in pairs
    )
    return f"""// R372 引擎 NAV 路径探针（只读：不生成 NAV、不改任何地图文件）
// 目标图：{map_name}；本次共 {len(pairs)} 组点位
Msg("R372_LOAD map={map_name}\\n");

try
{{
    Msg("R372_COUNT n=" + NavMesh.GetNavAreaCount() + "\\n");
}}
catch (e)
{{
    Msg("R372_COUNT n=-1\\n");
}}

function R372Pair(tag, apos, bpos)
{{
    local a = null;
    local b = null;
    // 先按「向下找地面」贴面；找不到再放开地面约束重试一次，
    // 因为邮轮部分换关触发体挂在顶层天花下方，地面在触发点上方。
    try {{ a = NavMesh.GetNearestNavArea(apos, 512, false, true); }} catch (e) {{ a = null; }}
    if (a == null) {{ try {{ a = NavMesh.GetNearestNavArea(apos, 512, false, false); }} catch (e) {{ a = null; }} }}
    try {{ b = NavMesh.GetNearestNavArea(bpos, 512, false, true); }} catch (e) {{ b = null; }}
    if (b == null) {{ try {{ b = NavMesh.GetNearestNavArea(bpos, 512, false, false); }} catch (e) {{ b = null; }} }}

    local path = {{}};
    local ok = false;
    if (a != null && b != null)
    {{
        try
        {{
            ok = NavMesh.GetNavAreasFromBuildPath(a, b, bpos, 30000, 2, false, path);
        }}
        catch (e) {{ ok = false; }}
    }}

    Msg("R372_PAIR tag=" + tag
        + " a=" + (a != null ? "1" : "0")
        + " b=" + (b != null ? "1" : "0")
        + " ok=" + (ok ? "1" : "0")
        + " count=" + path.len() + "\\n");

    if (a != null)
    {{
        local c = a.GetCenter();
        Msg("R372_A tag=" + tag + " id=" + a.GetID() + " c=" + c.x + "," + c.y + "," + c.z + "\\n");
    }}
    if (b != null)
    {{
        local c = b.GetCenter();
        Msg("R372_B tag=" + tag + " id=" + b.GetID() + " c=" + c.x + "," + c.y + "," + c.z + "\\n");
    }}
}}

{body}
Msg("R372_DONE\\n");
"""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--map", required=True, help="已安装 VPK 内的地图名，如 all15_cruise_r354full_c1")
    ap.add_argument("--tag", default="r372", help="报告标签")
    ap.add_argument("--wait", type=int, default=120, help="等待进图秒数上限")
    ap.add_argument("--pairs-file", default="", help="可选：多组点位 JSON，[{tag,a:[x,y,z],b:[x,y,z]}]，用于定位断链段")
    args = ap.parse_args()

    pts = json.loads(POINTS.read_text(encoding="utf-8"))
    if args.map not in pts:
        raise SystemExit(f"points.json 里没有 {args.map}")
    rec = pts[args.map]
    spawn = rec.get("spawn")
    exits = rec.get("exits") or []
    if not spawn or not exits or not exits[0].get("point"):
        raise SystemExit(f"{args.map} 缺 spawn 或 exit point")
    exit_pt = exits[0]["point"]
    exit_map = exits[0].get("map") or "?"

    # 组点位：默认只有「出生点 → 换关触发体」一组；多组模式由外部 JSON 提供。
    if args.pairs_file:
        pairs = []
        for item in json.loads(Path(args.pairs_file).read_text(encoding="utf-8")):
            pairs.append((item["tag"], item["a"], item["b"]))
    else:
        pairs = [("spawn_to_exit", spawn, exit_pt)]
    if not pairs:
        raise SystemExit("没有任何点位组")

    # 安全门：不允许和编译/另一个游戏实例并行
    out = subprocess.run(["tasklist"], capture_output=True, text=True, encoding="utf-8", errors="ignore").stdout
    names = {ln.split()[0].lower() for ln in out.splitlines() if ln.strip()}
    for n in ("left4dead2.exe", "vbsp.exe", "vvis.exe", "vrad.exe"):
        if n in names:
            raise SystemExit(f"已有 {n} 在运行，本轮不启游戏")

    REPORTS.mkdir(parents=True, exist_ok=True)
    NUT_DST.parent.mkdir(parents=True, exist_ok=True)
    NUT_DST.write_text(build_nut(args.map, pairs), encoding="utf-8")
    CFG.write_text(
        "// R372 NAV 路径探针：进图后由 R372 脚本按 F10 执行一次\n"
        "sv_cheats 1\n"
        'bind F10 "script_execute r372_navpath"\n'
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

        # 1) 等进图：console 出现 Map: <map>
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

        # 2) 等场景稳定一点再敲 F10，避免按键被加载过程吞掉
        time.sleep(3.0)
        focus_window()
        tap_key(0x79)  # F10

        # 3) 等探针跑完
        deadline = time.time() + 60
        while time.time() < deadline:
            time.sleep(0.5)
            text = CONSOLE.read_text(encoding="utf-8", errors="ignore") if CONSOLE.exists() else ""
            if "R372_DONE" in text:
                break
        else:
            # 没跑完也再敲一次，部分情况第一次按键丢
            focus_window()
            tap_key(0x79)
            deadline = time.time() + 40
            while time.time() < deadline:
                time.sleep(0.5)
                text = CONSOLE.read_text(encoding="utf-8", errors="ignore") if CONSOLE.exists() else ""
                if "R372_DONE" in text:
                    break

        lines = [ln.strip() for ln in text.splitlines() if ln.strip().startswith("R372_")]
        bad = [p for p in BAD_PATTERNS if p in text]

        # 4) 关游戏并确认零残留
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

        console_copy = REPORTS / f"r372_navpath_{args.map}_console.log"
        if CONSOLE.exists():
            shutil.copy2(CONSOLE, console_copy)

        # 解析每一组点位（多组模式用来定位断在哪一段）
        parsed = []
        for ln in lines:
            if not ln.startswith("R372_PAIR"):
                continue
            rec2 = {"tag": "", "a_found": False, "b_found": False, "ok": False, "count": -1}
            for token in ln.split():
                if token.startswith("tag="):
                    rec2["tag"] = token.split("=", 1)[1]
                elif token.startswith("a="):
                    rec2["a_found"] = token.split("=")[1] == "1"
                elif token.startswith("b="):
                    rec2["b_found"] = token.split("=")[1] == "1"
                elif token.startswith("ok="):
                    rec2["ok"] = token.split("=")[1] == "1"
                elif token.startswith("count="):
                    rec2["count"] = int(token.split("=")[1])
            parsed.append(rec2)
        primary = next((p for p in parsed if p["tag"] == "spawn_to_exit"), parsed[0] if parsed else None)
        ok = bool(primary and primary["ok"])
        count = primary["count"] if primary else -1
        result = {
            "round": "R372",
            "tag": args.tag,
            "map": args.map,
            "spawn": spawn,
            "exit_point": exit_pt,
            "exit_map": exit_map,
            "path_ok": ok,
            "path_area_count": count,
            "pairs": parsed,
            "nav_area_total": next((ln.split("n=")[1] for ln in lines if ln.startswith("R372_COUNT")), "?"),
            "console_bad": bad,
            "residual_process": residual,
            "started": started.strftime("%Y-%m-%d %H:%M:%S"),
            "finished": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "lines": lines,
        }
        out_json = REPORTS / f"r372_navpath_{args.map}.json"
        out_json.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if (ok and not bad and not residual) else 1

    finally:
        if proc is not None and proc.poll() is None:
            proc.kill()
            try:
                proc.wait(timeout=10)
            except Exception:
                pass
        # 清理临时脚本与 cfg（不留任何探针文件）
        NUT_DST.unlink(missing_ok=True)
        CFG.unlink(missing_ok=True)


if __name__ == "__main__":
    raise SystemExit(main())
