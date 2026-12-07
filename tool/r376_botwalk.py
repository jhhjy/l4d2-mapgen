# -*- coding: utf-8 -*-
"""R376：实机 BOT 走图探针（M3-03 玩法验收第一步）。

为什么要自己造测试图：
  正式图是装在 addons 里的 VPK，里面的 logic_script 跑的是 urban_random 随机事件层，
  我们无法在旁边挂一个 think 循环去驱动 BOT。做法是把工程侧 VMF 复制一份，
  只把 logic_script 的 `vscripts` 值从 `urban_random` 改成 `r376_botwalk`
  （两者都是 12 个字符，字节级等长替换，几何一字不动），编译成独立图名
  `_r376_cr_c2`，再重建 NAV。这样测试图与正式图几何完全相同，
  差别只是「由谁驱动 BOT」。

探针做什么：
  1) 每 0.25 s 扫一次 player，用 IsPlayerABot 区分真人与 BOT；
  2) 登记 BOT 后 6 s 用 CommandABot({cmd=1,pos=...,bot=...}) 下令走向换关触发体；
  3) 每秒打印一次位置 / NAV area / 与目标点的水平与垂直距离；
  4) 跨过 z=200/400/600 时各打一条 DECK 记录（邮轮四层甲板的硬证据）；
  5) 水平距离 < 220 且垂直差 < 140 判 REACHED；100 s 未到判 TIMEOUT。
  换关触发器在脚本里全部 Disable，避免中途换图把日志截断。

安全边界：
  只写 D:\\L4D2_Work\\R376_botwalk\\ 与游戏 maps\\ 下的 `_r376_*` 临时件，
  不碰工程侧 BSP/NAV/VPK，不改 addons；结束删临时脚本、cfg、loose BSP/NAV。

用法：
  python tool\\r376_botwalk.py --src-vmf <工程侧 c2 VMF> --name _r376_cr_c2 \
      --target 2260,0,648 --tag r376
"""
from __future__ import annotations

import argparse
import ctypes
import json
import re
import shutil
import subprocess
import time
from datetime import datetime
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
GAME = Path(r"D:\SteamLibrary\steamapps\common\Left 4 Dead 2")
L4D = GAME / "left4dead2"
CONSOLE = L4D / "console.log"
REPORTS = ROOT / "reports"
WORK = Path(r"D:\L4D2_Work\R376_botwalk")
PY = r"C:\Users\<user>\AppData\Local\Programs\Python\Python312\python.exe"
GEN_NAV = Path(r"D:\L4D2_Work\R372_nav\gen_nav.py")

BAD_PATTERNS = (
    "FATAL ERROR",
    "Engine Error",
    "Executable crashed",
    "Unable to load",
    "Failed to load",
    "CModelLoader",
)

POS_RE = re.compile(
    r"R376_POS t=([0-9.]+) i=(\d+) aid=(-?\d+) "
    r"x=(-?[0-9.]+) y=(-?[0-9.]+) z=(-?[0-9.]+) "
    r"d=([0-9.]+) dz=(-?[0-9.]+) v=([0-9.]+)"
)
DECK_RE = re.compile(r"R376_DECK t=([0-9.]+) z=([0-9.]+) level=(\d)")
REACH_RE = re.compile(r"R376_REACHED t=([0-9.]+) x=(-?[0-9.]+) y=(-?[0-9.]+) z=(-?[0-9.]+) d=([0-9.]+)")
LOAD_RE = re.compile(r"R376_SCRIPT_LOAD map=(\S+)")


def build_nut(map_name: str, target, allow_changelevel: bool = False,
              follow_host: bool = False, gather_all: bool = False,
              gather_now: bool = False, pre_inputs=None,
              approach_axis: int = 0, approach_dir: int = 1,
              stage_dist: int = 320) -> str:
    """生成逻辑脚本实体专用探针（作为 logic_script 的 vscripts 执行，self 即该实体）。

    allow_changelevel=True 时保留换关触发器，用来验证「BOT 走到终点能否真的换关」；
    follow_host=True 时把真人玩家一起挪到 BOT 身边，满足合作模式「全队进触发体」的条件。
    """
    tx, ty, tz = target
    # 换关触发器处理：默认关闭（防换图截断日志）；测换关时保留
    if allow_changelevel:
        cl_block = 'Msg("R376_CHANGELEVEL_KEPT\\n");'
    else:
        cl_block = '''// 关闭本图所有换关体积，避免 BOT 一碰就换图、日志被截断
// R379：L4D2 的换关实体是 info_changelevel（笔刷），老名 trigger_changelevel 也一并关，兼容两类图
local chg = null;
local chg_n = 0;
local chg2 = null;
while ((chg = Entities.FindByClassname(chg, "trigger_changelevel")) != null)
{
    try { EntFireByHandle(chg, "Disable", "", 0, null, null); chg_n++; } catch (e) { }
}
while ((chg2 = Entities.FindByClassname(chg2, "info_changelevel")) != null)
{
    try { EntFireByHandle(chg2, "Disable", "", 0, null, null); chg_n++; } catch (e) { }
}
Msg("R376_CHANGELEVEL_DISABLED n=" + chg_n + "\\n");'''
    fh = "true" if follow_host else "false"
    ga = "true" if gather_all else "false"
    gn = "true" if gather_now else "false"
    # R387：前置输入列表，编译成 VScript 二维数组字面量 [["名","输入"], ...]
    pi_lit = "[" + ",".join('["%s","%s"]' % (n, i) for n, i in (pre_inputs or [])) + "]"
    # R387：穿越轴 0=x / 1=y，方向 +1 / -1，供 gather-now 定点穿越使用
    ax = 0 if approach_axis == 0 else 1
    dr = 1 if approach_dir >= 0 else -1
    sd = max(40, int(stage_dist))
    return f"""// R376 实机 BOT 走图探针（只读：不改几何；allow_changelevel={allow_changelevel}）
// 目标图：{map_name}；目标点：{tx},{ty},{tz}
Msg("R376_SCRIPT_LOAD map={map_name}\\n");

{cl_block}

self.ValidateScriptScope();
tick <- 0.0;
next_cmd <- 6.0;
next_log <- 0.0;
reached <- false;
timeout_at <- 100.0;
target <- Vector({tx}, {ty}, {tz});
bot <- null;
bot_first_at <- -1.0;
max_z <- -99999.0;
deck_hit <- [false, false, false];
players_logged <- false;
players_logged2 <- false;
gathered <- false;
crossed <- false;
pre_fired <- false;

// 打一次 player 名册：team=1 是旁观、team=2 是幸存者、bot 表示是否 AI
function DumpPlayers(tag)
{{
    local q = null;
    local pi = 0;
    while ((q = Entities.FindByClassname(q, "player")) != null)
    {{
        local isb = true;
        try {{ isb = IsPlayerABot(q); }} catch (e) {{ isb = true; }}
        local team = -1;
        try {{ team = q.GetTeam(); }} catch (e) {{ team = -1; }}
        local oo = q.GetOrigin();
        Msg("R376_PLAYER tag=" + tag + " i=" + pi + " bot=" + isb + " team=" + team
            + " x=" + oo.x + " y=" + oo.y + " z=" + oo.z + "\\n");
        pi++;
    }}
    Msg("R376_PLAYER_COUNT tag=" + tag + " n=" + pi + "\\n");
}}

// 找一只 BOT：用 IsPlayerABot 判定，避免把真人当 BOT（R265/R270 的老坑）
function PickBot()
{{
    local p = null;
    while ((p = Entities.FindByClassname(p, "player")) != null)
    {{
        local isb = false;
        try {{ isb = IsPlayerABot(p); }} catch (e) {{ isb = false; }}
        if (isb)
            return p;
    }}
    return null;
}}

function NavIdAt(pos)
{{
    local a = null;
    try {{ a = NavMesh.GetNearestNavArea(pos, 512, false, true); }} catch (e) {{ a = null; }}
    if (a == null)
    {{
        try {{ a = NavMesh.GetNearestNavArea(pos, 512, false, false); }} catch (e) {{ a = null; }}
    }}
    if (a == null)
        return -1;
    try {{ return a.GetID(); }} catch (e) {{ return -1; }}
}}

self.GetScriptScope().Think <- function()
{{
    tick = tick + 0.25;

    // R387：前置输入——某些图的出口触发体 OnMapSpawn 后被 logic_auto Disable，
    // 必须由任务链（例如集齐 3 台发电机后的继电器）Enable 才会响应 Touch。
    // --pre-input 在进图 8 s 按实体名 EntFire 一次，等价于玩家完成目标链，可重复传。
    if (!pre_fired && tick >= 8.0)
    {{
        pre_fired = true;
        local plist = {pi_lit};
        foreach (pp in plist)
        {{
            local ent = Entities.FindByName(null, pp[0]);
            local ok = false;
            if (ent != null)
            {{
                // R387：用字符串版 EntFire（EntFireByHandle 在本版本对 logic_relay 抛异常，实测 ok=false）
                try {{ EntFire(pp[0], pp[1], "", 0, null); ok = true; }} catch (e) {{ ok = false; }}
            }}
            Msg("R376_PRE_INPUT name=" + pp[0] + " input=" + pp[1]
                + " found=" + (ent != null) + " ok=" + ok + "\\n");
        }}
    }}

    // 进图 2 s / 15 s 各打一次 player 名册：确认本地玩家是否已生成为幸存者、
    // 有没有 spectator（team=1），这是 R377「不换关」的第一嫌疑。
    if (!players_logged && tick >= 2.0)
    {{
        players_logged = true;
        DumpPlayers("t2");
    }}
    if (!players_logged2 && tick >= 15.0)
    {{
        players_logged2 = true;
        DumpPlayers("t15");
    }}

    if (bot == null)
        bot = PickBot();
    if (bot != null && bot_first_at < 0)
    {{
        bot_first_at = tick;
        local o = bot.GetOrigin();
        Msg("R376_BOT_SEEN t=" + tick + " x=" + o.x + " y=" + o.y + " z=" + o.z
            + " aid=" + NavIdAt(o) + "\\n");
    }}

    // 测换关时把真人一起带到 BOT 身边：合作模式换关通常要求全队进入触发体
    if (bot != null && {fh})
    {{
        local p = null;
        while ((p = Entities.FindByClassname(p, "player")) != null)
        {{
            local isb = true;
            try {{ isb = IsPlayerABot(p); }} catch (e) {{ isb = true; }}
            if (!isb)
            {{
                local ob = bot.GetOrigin();
                p.SetOrigin(Vector(ob.x + 24, ob.y + 24, ob.z + 4));
                p.SetVelocity(Vector(0, 0, 0));
            }}
        }}
    }}

    // 测换关的第二步：BOT 到达后把全队 4 人一起摆进触发体，
    // 合作模式的 trigger_changelevel 通常要等「所有人都到」才换图。
    if (reached && {ga})
    {{
        local q = null;
        local gi = 0;
        while ((q = Entities.FindByClassname(q, "player")) != null)
        {{
            q.SetOrigin(Vector(target.x + (gi - 1) * 32, target.y + (gi % 2) * 32, target.z + 8));
            q.SetVelocity(Vector(0, 0, 0));
            gi++;
        }}
    }}

    // R379：定点验证换关 —— 不等 BOT 走完全程，进图 10 s 把全队摆到体积外，再逐帧推进。
    // 关键：直接 SetOrigin 到体积内部不会产生 Touch（R379 实测），必须让包围盒从「不重叠」跨到
    // 「重叠」，引擎才会给 info_changelevel 发 StartTouch。体积 x 半宽按 100u 估（本图 −100..+100）。
    if ({gn} && !gathered && tick >= 10.0)
    {{
        gathered = true;
        local g = null;
        local gi2 = 0;
        while ((g = Entities.FindByClassname(g, "player")) != null)
        {{
            // R387：穿越轴可配——maze 出口是 430×33×220 的「墙面片」，正确穿越方向是沿 y，
            // 沿 x 推只会在薄片内部平移到边缘，永远不产生 StartTouch（R385 两次失败的真因之一）。
            local sx = target.x - {dr} * {sd} + ({ax} == 0 ? gi2 * 24 : 0);
            local sy = target.y - {dr} * {sd} + ({ax} == 1 ? gi2 * 24 : 0);
            g.SetOrigin(Vector(sx, sy, target.z + 8));
            g.SetVelocity(Vector(0, 0, 0));
            gi2++;
        }}
        Msg("R376_GATHER_NOW t=" + tick + " n=" + gi2 + " staged=1 axis={ax} dir={dr}\\n");
    }}
    if ({gn} && gathered && !crossed && tick >= 10.0)
    {{
        local gg = null;
        local moved = 0;
        while ((gg = Entities.FindByClassname(gg, "player")) != null)
        {{
            local o = gg.GetOrigin();
            local off = ({ax} == 0 ? o.x - target.x : o.y - target.y);
            local need = false;
            if ({dr} > 0 && off < -40)
                need = true;
            if ({dr} < 0 && off > 40)
                need = true;
            if (need)
            {{
                // 用速度推进而不是 SetOrigin：SetOrigin 不跑物理，不产生 Touch
                if ({ax} == 0)
                    gg.SetVelocity(Vector(260 * {dr}, 0, 0));
                else
                    gg.SetVelocity(Vector(0, 260 * {dr}, 0));
                moved++;
            }}
            else
            {{
                gg.SetVelocity(Vector(0, 0, 0));
            }}
        }}
        if (moved == 0)
        {{
            crossed = true;
            Msg("R376_CROSS_DONE t=" + tick + "\\n");
        }}
    }}

    // 每 10 秒重下一次命令，防止 BOT 走两步又回去跟玩家
    if (bot != null && !reached && tick >= next_cmd)
    {{
        local ok = false;
        try {{ ok = CommandABot({{cmd = 1, pos = target, bot = bot}}); }} catch (e) {{ ok = false; }}
        Msg("R376_BOT_CMD t=" + tick + " ok=" + ok + "\\n");
        next_cmd = tick + 10.0;
    }}

    // 每秒记录一次位置与进度
    if (bot != null && tick >= next_log)
    {{
        local o = bot.GetOrigin();
        local v = Vector(0, 0, 0);
        try {{ v = bot.GetVelocity(); }} catch (e) {{ v = Vector(0, 0, 0); }}
        local dx = o.x - target.x;
        local dy = o.y - target.y;
        local d = sqrt(dx * dx + dy * dy);
        local dz = o.z - target.z;
        Msg("R376_POS t=" + tick + " i=0 aid=" + NavIdAt(o)
            + " x=" + o.x + " y=" + o.y + " z=" + o.z
            + " d=" + d + " dz=" + dz + " v=" + sqrt(v.x * v.x + v.y * v.y) + "\\n");
        if (o.z > max_z)
            max_z = o.z;

        // 四层甲板的 z 证据：208 / 416 / 640 是三层的甲板面
        if (!deck_hit[0] && o.z >= 200) {{ deck_hit[0] = true; Msg("R376_DECK t=" + tick + " z=" + o.z + " level=1\\n"); }}
        if (!deck_hit[1] && o.z >= 408) {{ deck_hit[1] = true; Msg("R376_DECK t=" + tick + " z=" + o.z + " level=2\\n"); }}
        if (!deck_hit[2] && o.z >= 632) {{ deck_hit[2] = true; Msg("R376_DECK t=" + tick + " z=" + o.z + " level=3\\n"); }}

        if (!reached && d < 220.0 && dz < 140.0 && dz > -220.0)
        {{
            reached = true;
            Msg("R376_REACHED t=" + tick + " x=" + o.x + " y=" + o.y + " z=" + o.z + " d=" + d + "\\n");
        }}
    }}

    if (!reached && tick >= timeout_at)
    {{
        Msg("R376_TIMEOUT t=" + tick + " max_z=" + max_z + "\\n");
        return -1;
    }}
    if (reached)
        return -1;
    return 0.25;
}};

AddThinkToEnt(self, "Think");
Msg("R376_THINK_START\\n");
"""


def focus_window() -> int:
    """找游戏窗口并切前台（导航脚本同款做法：抢不到前台就中止键控）。"""
    user32 = ctypes.windll.user32
    found = []

    @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
    def cb(h, _):
        t = ctypes.create_unicode_buffer(256)
        user32.GetWindowTextW(h, t, 256)
        if "Left 4 Dead 2" in t.value:
            found.append(h)
        return True

    user32.EnumWindows(cb, 0)
    if not found:
        return 0
    h = found[0]
    user32.ShowWindow(h, 9)
    user32.SetForegroundWindow(h)
    time.sleep(0.4)
    return h


def procs() -> set:
    out = subprocess.run(["tasklist"], capture_output=True, text=True, encoding="utf-8", errors="ignore").stdout
    return {ln.split()[0].lower() for ln in out.splitlines() if ln.strip()}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--src-vmf", required=True, help="工程侧同名 VMF（几何来源）")
    ap.add_argument("--script-token", default="urban_random",
                    help="VMF 里要替换成探针的 vscripts 名；源图没有脚本层时自动插入 logic_script")
    ap.add_argument("--name", required=True, help="测试图名，建议 _r376_* 前缀避免与 addon 冲突")
    ap.add_argument("--target", required=True, help="目标点 x,y,z（换关触发体中心）")
    ap.add_argument("--tag", default="r376")
    ap.add_argument("--reach-wait", type=int, default=140, help="等 BOT 走到目标的秒数上限")
    ap.add_argument("--allow-changelevel", action="store_true", help="保留换关触发器，测「走到终点能否换关」")
    ap.add_argument("--follow-host", action="store_true", help="把真人玩家一起挪到 BOT 身边，满足全队进触发体")
    ap.add_argument("--gather-all", action="store_true", help="BOT 到达后把全队 4 人一起摆进触发体，测换关")
    ap.add_argument("--gather-now", action="store_true", help="进图 10 s 直接把全队摆进触发体（定点验证 landmark，不等走图）")
    ap.add_argument("--post-reach-wait", type=int, default=30, help="到达后再等换关的秒数上限")
    # R380：打开引擎的 checkpoint 诊断（z_checkpoint_debug 1 会打印识别到的 checkpoint / 门 / 关联 area）
    ap.add_argument("--checkpoint-debug", action="store_true", help="启用 z_checkpoint_debug 1，打印引擎识别到的安全检查点与门")
    # R384：不传 +sv_cheats，用于验证地图自带指令（point_servercommand 的 changelevel）在正常游玩条件下是否仍生效
    ap.add_argument("--no-cheats", action="store_true", help="不启用 sv_cheats，模拟正常游玩条件")
    # R387：出口触发体被 logic_auto Disable 的图（如 maze），先按名字 EntFire 一次前置输入
    ap.add_argument("--pre-input", action="append", default=[], metavar="NAME:INPUT",
                    help="进图 8 s 触发一次输入，格式 实体名:输入名（可重复），如 maze_gate_unlock:Trigger")
    # R387：gather-now 的穿越轴——墙面片触发体（maze 430×33×220）必须沿薄的方向穿过去
    ap.add_argument("--approach", default="+x", choices=["+x", "-x", "+y", "-y"],
                    help="gather-now 的穿越轴与方向，默认 +x；maze 出口片应传 +y 或 -y")
    # R387：投放距离。默认 320；墙面片触发体可缩短到 60，减少沿途几何干扰与漂移
    ap.add_argument("--stage-dist", type=int, default=320,
                    help="gather-now 从目标点沿反向轴退多少单位投放，默认 320")
    args = ap.parse_args()

    target = [float(x) for x in args.target.split(",")]
    if len(target) != 3:
        raise SystemExit("--target 需要 x,y,z")

    # R387：解析前置输入（实体名:输入名），给 VScript 用
    pre_inputs = []
    for spec in args.pre_input:
        if ":" not in spec:
            raise SystemExit("--pre-input 需要 NAME:INPUT 形式，收到: " + spec)
        n, i = spec.split(":", 1)
        pre_inputs.append((n.strip(), i.strip()))

    # R387：解析穿越轴（+x/-x/+y/-y）
    axis_char = args.approach[1]
    approach_axis = 0 if axis_char == "x" else 1
    approach_dir = 1 if args.approach[0] == "+" else -1

    # 安全门：不允许与编译/另一个游戏实例并行
    names = procs()
    for n in ("left4dead2.exe", "vbsp.exe", "vvis.exe", "vrad.exe"):
        if n in names:
            raise SystemExit(f"已有 {n} 在运行，本轮不启游戏")

    WORK.mkdir(parents=True, exist_ok=True)
    REPORTS.mkdir(parents=True, exist_ok=True)
    started = datetime.now()

    # 1) 造测试 VMF：只替换 logic_script 的 vscripts 值（等长替换；几何零改动）
    #    R385：maze 这类图没有 logic_script（没有 VScript 事件层），改为插入一个只带探针
    #    脚本的 logic_script 实体——只加脚本钩子，不动任何笔刷与实体参数。
    src = Path(args.src_vmf)
    raw = src.read_bytes()
    token = args.script_token.encode("ascii")
    cnt = raw.count(token)
    vmf = WORK / f"{args.name}.vmf"
    if cnt == 1:
        vmf.write_bytes(raw.replace(token, b"r376_botwalk"))
        mode = f"{args.script_token} -> r376_botwalk (equal length)"
    elif cnt == 0:
        # 插在 cameras 段之前（VMF 结构要求 entity 在 cameras/cordons 之前）
        ent = (
            b'entity\r\n{\r\n\t"id" "900001"\r\n\t"classname" "logic_script"\r\n'
            b'\t"vscripts" "r376_botwalk"\r\n\teditor\r\n\t{\r\n'
            b'\t\t"color" "255 255 255"\r\n\t\t"visgroupshown" "1"\r\n'
            b'\t\t"visgroupautoshown" "1"\r\n\t}\r\n}\r\n'
        )
        idx = raw.rfind(b"\ncameras")
        new_raw = (raw + ent) if idx < 0 else (raw[:idx] + b"\r\n" + ent + raw[idx:])
        vmf.write_bytes(new_raw)
        mode = "insert logic_script (源图没有脚本层)"
    else:
        raise SystemExit(f"VMF 里 {args.script_token} 命中 {cnt} 次，预期 0 或 1 次，停止")
    audit = {
        "src_vmf": str(src), "src_bytes": len(raw),
        "test_vmf": str(vmf), "test_bytes": vmf.stat().st_size,
        "replace": mode,
        "crlf": raw.count(b"\r\n"), "bare_lf": raw.count(b"\n") - raw.count(b"\r\n"),
    }

    # 2) vbsp 冷编译（只编几何，不跑 vvis/vrad：NAV 不需要光照与 PVS）
    vbsp = GAME / "bin" / "vbsp.exe"
    r = subprocess.run([str(vbsp), "-game", str(L4D), str(vmf)], cwd=str(WORK),
                       capture_output=True, text=True, encoding="utf-8", errors="ignore")
    bsp = WORK / f"{args.name}.bsp"
    if r.returncode != 0 or not bsp.exists():
        raise SystemExit(f"vbsp 失败 rc={r.returncode}\n{r.stdout[-2000:]}\n{r.stderr[-2000:]}")
    audit["vbsp_rc"] = r.returncode
    audit["bsp_bytes"] = bsp.stat().st_size

    # 3) 重建 NAV（gen_nav.py 会临时把 BSP 放游戏 maps、按键生成后回写）
    r2 = subprocess.run([PY, str(GEN_NAV), "--map", args.name, "--bsp", str(bsp), "--wait", "150"],
                        capture_output=True, text=True, encoding="utf-8", errors="ignore")
    audit["navgen_rc"] = r2.returncode
    nav = GAME / "left4dead2" / "maps" / f"{args.name}.nav"
    if r2.returncode != 0 or not nav.exists():
        raise SystemExit(f"NAV 生成失败 rc={r2.returncode}\n{r2.stdout[-2000:]}\n{r2.stderr[-2000:]}")
    audit["nav_bytes"] = nav.stat().st_size

    # 4) 写探针脚本与 cfg
    nut = L4D / "scripts" / "vscripts" / "r376_botwalk.nut"
    nut.parent.mkdir(parents=True, exist_ok=True)
    nut.write_text(build_nut(args.name, target, args.allow_changelevel, args.follow_host,
                             args.gather_all, args.gather_now, pre_inputs,
                             approach_axis, approach_dir, args.stage_dist), encoding="utf-8")
    cfg = L4D / "cfg" / "r376_botwalk.cfg"
    # R384：--no-cheats 时整行不写 sv_cheats，模拟正常游玩条件
    cfg.write_text(
        "// R376 实机 BOT 走图：关小怪、关特殊感染者，避免干扰行进\n"
        + ("" if args.no_cheats else "sv_cheats 1\n")
        + "z_mob_spawn_min_size 0\n"
        + "z_mob_spawn_max_size 0\n"
        + "director_no_specials 1\n"
        + "r_drawviewmodel 0\n"
        # R380：只在调试时打开；引擎会打印 checkpoint / checkpoint door / 关联 area
        + ("z_checkpoint_debug 1\n" if args.checkpoint_debug else ""),
        encoding="utf-8",
    )
    CONSOLE.unlink(missing_ok=True)

    proc = None
    try:
        proc = subprocess.Popen([
            str(GAME / "left4dead2.exe"), "-game", "left4dead2",
            "-windowed", "-w", "1280", "-h", "720", "-noborder", "-novid",
            "-condebug", "-nopause", "-nocef", "-nogameoverlay",
            # R384：--no-cheats 时不带 +sv_cheats，其余参数不变
            *([] if args.no_cheats else ["+sv_cheats", "1"]),
            "+maxplayers", "4", "+exec", cfg.name,
            "+map", args.name, "coop",
        ], cwd=str(GAME))

        # 等进图
        text = ""
        deadline = time.time() + 150
        while time.time() < deadline:
            time.sleep(0.5)
            if CONSOLE.exists():
                text = CONSOLE.read_text(encoding="utf-8", errors="ignore")
                if f"Map: {args.name}" in text and "R376_THINK_START" in text:
                    break
        else:
            raise RuntimeError("进图或探针启动超时")

        focus_window()
        # 等 BOT 走到目标或超时
        deadline = time.time() + args.reach_wait
        while time.time() < deadline:
            time.sleep(1.0)
            text = CONSOLE.read_text(encoding="utf-8", errors="ignore") if CONSOLE.exists() else ""
            if "R376_REACHED" in text or "R376_TIMEOUT" in text:
                break
            # R379：定点验证模式不等走图，换图成功（出现第二张 Map）就提前结束等待
            if args.gather_now and text.count("Map: ") >= 2:
                break
        # 测换关：到达后再等一段时间，看 console 是否出现第二张地图
        if args.allow_changelevel:
            deadline2 = time.time() + args.post_reach_wait
            while time.time() < deadline2:
                time.sleep(1.0)
                text = CONSOLE.read_text(encoding="utf-8", errors="ignore") if CONSOLE.exists() else ""
                # R380：只认「第二张 Map 已加载」为换图完成；"Host_Changelevel" 只代表引擎已发起，
                # 还要等新图真正 load 完，不能提前杀进程（R380 首跑就因此只抓到发起、没抓到落地）。
                if text.count("Map: ") >= 2:
                    break
        # 收尾再读一次完整日志
        text = CONSOLE.read_text(encoding="utf-8", errors="ignore") if CONSOLE.exists() else ""

        # 5) 收尸：关游戏、清临时件
        if proc.poll() is None:
            proc.kill()
            try:
                proc.wait(timeout=10)
            except Exception:
                pass
        time.sleep(1.5)

        residual = [n for n in ("left4dead2.exe", "vbsp.exe", "vvis.exe", "vrad.exe") if n in procs()]

        lines = [ln.strip() for ln in text.splitlines() if ln.strip().startswith("R376_")]
        pos = []
        for ln in lines:
            m = POS_RE.search(ln)
            if m:
                pos.append({
                    "t": float(m.group(1)), "aid": int(m.group(3)),
                    "x": float(m.group(4)), "y": float(m.group(5)), "z": float(m.group(6)),
                    "d": float(m.group(7)), "dz": float(m.group(8)), "v": float(m.group(9)),
                })
        decks = []
        for ln in lines:
            m = DECK_RE.search(ln)
            if m:
                decks.append({"t": float(m.group(1)), "z": float(m.group(2)), "level": int(m.group(3))})
        reach = None
        for ln in lines:
            m = REACH_RE.search(ln)
            if m:
                reach = {"t": float(m.group(1)), "x": float(m.group(2)), "y": float(m.group(3)),
                         "z": float(m.group(4)), "d": float(m.group(5))}
                break
        timed_out = any("R376_TIMEOUT" in ln for ln in lines)

        result = {
            "round": "R376", "tag": args.tag, "map": args.name, "target": target,
            "audit": audit,
            "bot_seen": any("R376_BOT_SEEN" in ln for ln in lines),
            "deck_crossings": decks,
            "reached": reach is not None,
            "reached_at": reach,
            "timed_out": timed_out,
            "samples": len(pos),
            "max_z": max((p["z"] for p in pos), default=None),
            "min_distance": min((p["d"] for p in pos), default=None),
            "final_pos": pos[-1] if pos else None,
            "map_lines": [ln.strip() for ln in text.splitlines() if ln.strip().startswith("Map: ")][:4],
            "players": [ln for ln in lines if ln.startswith("R376_PLAYER")],
            "changelevel_seen": text.count("Map: ") >= 2,
            # R380：新增「换关已发起」判据——console 出现 Host_Changelevel 说明引擎接受了触发，
            # 是否真的落地到下一关还要看 changelevel_seen（第二张 Map）。
            "changelevel_cmd_seen": "Host_Changelevel" in text,
            # R387：前置输入执行记录（maze 这类出口被 Disable 的图靠它先把触发体 Enable）
            "pre_inputs": args.pre_input,
            "pre_input_log": [ln for ln in lines if ln.startswith("R376_PRE_INPUT")],
            "approach": args.approach,
            "console_bad": [p for p in BAD_PATTERNS if p in text],
            "residual_process": residual,
            "started": started.strftime("%Y-%m-%d %H:%M:%S"),
            "finished": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        }
        out_json = REPORTS / f"r376_botwalk_{args.name}.json"
        out_json.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
        shutil.copy2(CONSOLE, REPORTS / f"r376_botwalk_{args.name}_console.log")
        print(json.dumps(result, ensure_ascii=False, indent=2))
        return 0 if (reach and not result["console_bad"] and not residual) else 1

    finally:
        if proc is not None and proc.poll() is None:
            proc.kill()
            try:
                proc.wait(timeout=10)
            except Exception:
                pass
        nut.unlink(missing_ok=True)
        cfg.unlink(missing_ok=True)
        for p in (L4D / "maps" / f"{args.name}.bsp", L4D / "maps" / f"{args.name}.nav",
                  L4D / "maps" / f"{args.name}.nav01", L4D / "maps" / f"{args.name}_nav.txt"):
            p.unlink(missing_ok=True)


if __name__ == "__main__":
    raise SystemExit(main())
