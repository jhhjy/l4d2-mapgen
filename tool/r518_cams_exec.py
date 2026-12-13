# -*- coding: utf-8 -*-
# =============================================================================
# r518_cams_exec.py —— R517 观察套件「24 机位」zero-key 命令序列生成器（离线）
#
# 本批纪律：不启游戏、不占实例、不联网、不装库；只读 shotplan JSON，产出
#   1) 扁平命令清单 txt（审阅 / +exec 备选，逐条排好）；
#   2) VMF 实体接线文本（logic_auto → logic_relay → point_servercommand，
#      output delay 串，零键控，不靠键盘）；
#   3) 机器可读 seq.json（每步绝对延迟 / 目标 / 输入 / 参数）。
#
# 通道依据（已实证，D:\L4D2_Work\_r517\reports\r517_p0_bypass_prep.md §八）：
#   logic_auto.OnMapSpawn → point_servercommand.Command(echo) 在引擎内执行，
#   console.log L206/L207 回显、Unknown command=0。本脚本把这条通道扩展成
#   24 机位的 Enable→截图→Disable 定时串。
#
# 判据（写死在本文件常量区，全部抄自 reports\r517_criteria.json「观察套件」，
#   不许改数；时间延迟是工程占位、非判据，实机校，见注释标明）。
#
# 用法（不开游戏）：
#   py -3 tool\r518_cams_exec.py --map all15_maze_c1
#     # 读 reports\r517_shotplan_all15_maze_c1.json；缺省回退 sample 结构
#   py -3 tool\r518_cams_exec.py --map <名> --plan <plan.json> --out <目录>
# =============================================================================

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

# ---------------------------------------------------------------------------
# 一、验收判据常量（抄自 reports\r517_criteria.json「观察套件」段，禁止改数）
# ---------------------------------------------------------------------------
N_FORMAL = 24                 # 观察套件.每图：6维×4=24，缺格不合格，不许降到16/12
DUP_ANGLE_DEG = 5.0           # 观察套件.机位：夹角<5° 且距<64u 判重复
DUP_DIST_U = 64.0             # （同上，距离侧）
ELEV_DOWN_DEG = 15.0          # 观察套件.机位：俯>15° 算带高差
ELEV_UP_DEG = 10.0            # 观察套件.机位：仰>10° 算带高差
ELEV_MIN_COUNT = 8            # 观察套件.机位：≥8 个机位带高差
FIXED_FOV = 75.0              # 观察套件.机位执行方式④：FOV 固定 75
FIXED_RESOLUTION = "1280 720"  # 观察套件.机位执行方式④：1280×720
CONTACT_SHEET = "6×4"         # 观察套件.拼版自检：6×4 contact sheet（不许省）

# 两段式分组（与 tool\r518_cams.py / sample stages 一致，格数不减，裁定36）
QUICK8_IDS = [1, 2, 3, 4, 9, 10, 17, 18]
REST16_IDS = [5, 6, 7, 8, 11, 12, 13, 14, 15, 16, 19, 20, 21, 22, 23, 24]

# ---------------------------------------------------------------------------
# 二、工程时间占位（非判据！非判据！非判据！实机校，不许当验收数引用）
#   来源：Source output delay 单位为秒；「Enable→等2帧→截图→Disable」的 2 帧
#   在 60fps 下 ≈0.033s，下面给余量。帧率/卡顿以实机 console 为准，本批不跑。
# ---------------------------------------------------------------------------
SETTLE_DELAY = 0.50          # OnMapSpawn 触发 q8 relay 前的落地等待（工程占位）
ENV_STEP_DELAY = 0.05        # 环境命令逐条错开（工程占位）
ENABLE_TO_SHOT = 0.10        # Enable→截图延迟（≥2帧=0.033s，留余量；工程占位）
SHOT_TO_DISABLE = 0.10       # 截图→Disable 延迟（工程占位）
SLOT_DELAY = 0.30            # 相邻机位槽位间隔（工程占位）

# 截图命令（历史链内已用 screenshot，见 reports\r517_selftest_tool.md §四）
SHOT_CMD = "screenshot"

# 严格命名：r517_<map>_shot_<维度>_<序号>_<x>_<y>_<z>.png
PNG_NAME_RE = re.compile(r"^r517_.+_shot_D[1-6]_\d{2}_-?\d+_-?\d+_-?\d+\.png$")

# 路径定位：tool\ 在上一级 default-workspace 下，reports\ 与 tool\ 同级
TOOL_DIR = Path(__file__).resolve().parent
WORKSPACE_DIR = TOOL_DIR.parent
REPORTS_DIR = WORKSPACE_DIR / "reports"
SAMPLE_PLAN = REPORTS_DIR / "r517_shotplan_sample.json"

# 环境固定命令（序列开头设一次；mat_setvideomode / cl_drawhud / r_dynamic 必出）
ENV_REQUIRED = {
    "mat_setvideomode": "1280 720 1",
    "cl_drawhud": "0",
    "r_dynamic": "0",
}
# 附加环境（与 sample env 对齐；可被 plan.env 覆盖）
ENV_DEFAULT_EXTRA = {
    "sv_cheats": "1",
    "cl_crosshair": "0",
    "r_drawviewmodel": "0",
    "r_drawparticles": "0",
    "cl_particles_default_enabled": "0",
}


# ---------------------------------------------------------------------------
# 数据读取
# ---------------------------------------------------------------------------
def load_plan(plan_arg: str | None, map_name: str) -> tuple[dict, Path, bool]:
    """定位并读取 shotplan；缺正式文件 → 回退 sample 结构，返回 (plan, path, sample_mode)。"""
    # 优先命令行 --plan；否则 reports\r517_shotplan_<map>.json；再否则 sample。
    if plan_arg:
        p = Path(plan_arg)
    else:
        p = REPORTS_DIR / f"r517_shotplan_{map_name}.json"
        if not p.exists():
            p = SAMPLE_PLAN
    if not p.exists():
        print(f"[cams_exec] 错误：计划文件不存在（--plan 与 sample 均缺失）：{p}",
              file=sys.stderr)
        sys.exit(2)
    plan = json.loads(p.read_text(encoding="utf-8"))
    sample_mode = (p == SAMPLE_PLAN)
    return plan, p, sample_mode


def normalize_cameras(plan: dict) -> list[dict]:
    """规范化 cameras[]，补严格 png_name（序号制，不用中文 tag）。"""
    cams = []
    for raw in plan.get("cameras", []):
        xyz = raw.get("xyz", [0.0, 0.0, 0.0])
        x, y, z = (int(round(float(v))) for v in xyz)
        dim = raw.get("dim", "D1")
        # 序号取 pvc 后缀两位（pvc_D1_01 → 01）；缺省按维内顺序补
        pvc = raw.get("pvc", "")
        m = re.search(r"_(\d{2})$", pvc)
        seq = m.group(1) if m else "01"
        map_name = plan.get("meta", {}).get("map", "<map>")
        strict_png = f"r517_{map_name}_shot_{dim}_{seq}_{x}_{y}_{z}.png"
        cams.append({
            "cam_id": raw.get("cam_id", "?"),
            "pvc": pvc,
            "dim": dim,
            "tag": raw.get("tag", ""),
            "xyz": [float(xyz[0]), float(xyz[1]), float(xyz[2])],
            "pitch": float(raw.get("pitch", 0.0)),
            "yaw": float(raw.get("yaw", 0.0)),
            "fov": float(raw.get("fov", FIXED_FOV)),
            "stage": raw.get("stage", ""),
            "strict_png": strict_png,
            "orig_png_name": raw.get("png_name", ""),
            "note": raw.get("note", ""),
        })
    return cams


# ---------------------------------------------------------------------------
# 序列构建
# ---------------------------------------------------------------------------
def pick_stage_cams(cams: list[dict], stage: str) -> list[dict]:
    """按 stage 字段挑机位；sample 无 stage 时按数组顺序兜底。"""
    return [c for c in cams if c["stage"] == stage]


def build_env_commands(plan: dict) -> list[tuple[str, str]]:
    """合并环境命令：三条必出打头 → 默认附加/plan.env → fov 75 收尾。

    返回 [(cvar, value), ...]，序列开头设一次。
    """
    # 三条必出（mat_setvideomode / cl_drawhud / r_dynamic）固定打头，覆盖 plan.env
    required = list(ENV_REQUIRED.items())
    # 附加环境：默认值 + plan.env 覆盖
    merged = dict(ENV_DEFAULT_EXTRA)
    merged.update(plan.get("env", {}))
    extra = [(k, str(v)) for k, v in merged.items()
             if k not in ENV_REQUIRED]
    cmds = required + extra
    # fov 75 作为序列开头一次的兜底命令（权威 FOV 仍写在 pvc fieldofview）
    cmds.append(("fov", f"{FIXED_FOV:.0f}"))
    return cmds


def build_steps(cams: list[dict], env_cmds: list[tuple[str, str]]) -> tuple[list[dict], list[dict]]:
    """生成两步：env 环境步 + 两段式机位步。

    返回 (env_steps, cam_steps)；cam_steps 每项含 stage/cam/pvc/delay/target/input/params。
    """
    env_steps = []
    t = SETTLE_DELAY
    for k, v in env_cmds:
        t += ENV_STEP_DELAY
        env_steps.append({
            "stage": "env", "delay": round(t, 2),
            "target": "r517_srv", "input": "Command", "params": f"{k} {v}",
        })

    cam_steps = []
    # quick8 段
    t = SETTLE_DELAY + len(env_cmds) * ENV_STEP_DELAY
    for c in pick_stage_cams(cams, "quick8"):
        t += SLOT_DELAY
        t_enable = round(t, 2)
        t_shot = round(t + ENABLE_TO_SHOT, 2)
        t_disable = round(t + ENABLE_TO_SHOT + SHOT_TO_DISABLE, 2)
        cam_steps.append({
            "stage": "quick8", "cam": c["cam_id"], "pvc": c["pvc"],
            "delay": t_enable, "target": c["pvc"], "input": "Enable", "params": "",
        })
        cam_steps.append({
            "stage": "quick8", "cam": c["cam_id"], "pvc": c["pvc"],
            "delay": t_shot, "target": "r517_srv", "input": "Command",
            "params": SHOT_CMD,
        })
        cam_steps.append({
            "stage": "quick8", "cam": c["cam_id"], "pvc": c["pvc"],
            "delay": t_disable, "target": c["pvc"], "input": "Disable", "params": "",
        })

    # rest16 段：独立 relay，不在 quick8 后自动串（快筛确认前不触发）
    for c in pick_stage_cams(cams, "rest16"):
        t += SLOT_DELAY
        t_enable = round(t, 2)
        t_shot = round(t + ENABLE_TO_SHOT, 2)
        t_disable = round(t + ENABLE_TO_SHOT + SHOT_TO_DISABLE, 2)
        cam_steps.append({
            "stage": "rest16", "cam": c["cam_id"], "pvc": c["pvc"],
            "delay": t_enable, "target": c["pvc"], "input": "Enable", "params": "",
        })
        cam_steps.append({
            "stage": "rest16", "cam": c["cam_id"], "pvc": c["pvc"],
            "delay": t_shot, "target": "r517_srv", "input": "Command",
            "params": SHOT_CMD,
        })
        cam_steps.append({
            "stage": "rest16", "cam": c["cam_id"], "pvc": c["pvc"],
            "delay": t_disable, "target": c["pvc"], "input": "Disable", "params": "",
        })
    return env_steps, cam_steps


# ---------------------------------------------------------------------------
# 产物落盘
# ---------------------------------------------------------------------------
def write_seq_txt(map_name: str, env_steps: list[dict], cam_steps: list[dict],
                  sample_mode: bool, out: Path) -> Path:
    """扁平命令清单（审阅 / +exec 备选），echo 标记两段式分段。"""
    lines = [
        f"// R517 24机位 zero-key 命令序列（离线生成，未启游戏）｜地图 {map_name}",
        f"// 判据：24格齐全 / 夹角<{DUP_ANGLE_DEG}°且距<{DUP_DIST_U}u 判重复 / "
        f"高差≥{ELEV_MIN_COUNT}（俯>{ELEV_DOWN_DEG}°/仰>{ELEV_UP_DEG}°）/ "
        f"FOV{FIXED_FOV:.0f} / {FIXED_RESOLUTION} / {CONTACT_SHEET} contact sheet",
    ]
    if sample_mode:
        lines.append("// ⚠ SAMPLE_MODE：未找到正式 shotplan，用 sample 结构演示，非24格。")
    lines.append("// --- 环境固定（序列开头设一次）---")
    for s in env_steps:
        lines.append(f"{s['params']}")
    lines.append("")
    lines.append("// === STAGE quick8 BEGIN（8格快筛）===")
    lines.append("echo R517_Q8_BEGIN")
    for s in cam_steps:
        if s["stage"] != "quick8":
            continue
        if s["input"] == "Enable":
            lines.append(f"ent_fire {s['pvc']} Enable")
        elif s["input"] == "Disable":
            lines.append(f"ent_fire {s['pvc']} Disable")
        else:
            lines.append(f"{s['params']}")
    lines.append("echo R517_Q8_END")
    lines.append("// === STOP：快筛确认前不触发 rest16；快筛不过即停 ===")
    lines.append("")
    lines.append("// === STAGE rest16 BEGIN（人工确认后单独触发 r517_relay_r16）===")
    lines.append("echo R517_R16_BEGIN")
    for s in cam_steps:
        if s["stage"] != "rest16":
            continue
        if s["input"] == "Enable":
            lines.append(f"ent_fire {s['pvc']} Enable")
        elif s["input"] == "Disable":
            lines.append(f"ent_fire {s['pvc']} Disable")
        else:
            lines.append(f"{s['params']}")
    lines.append("echo R517_R16_END")
    path = out / f"r517_camseq_{map_name}_seq.txt"
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return path


def _relay_block(name: str, env_steps: list[dict], cam_steps: list[dict],
                 stage: str) -> str:
    """生成一个 logic_relay 的 connections 文本（output delay 串）。"""
    outs = []
    if stage == "quick8":
        for s in env_steps:
            outs.append(
                f'\t\t"OnTrigger" "r517_srv,Command,{s["params"]},{s["delay"]:.2f},-1"')
    for s in cam_steps:
        if s["stage"] != stage:
            continue
        if s["input"] in ("Enable", "Disable"):
            outs.append(
                f'\t\t"OnTrigger" "{s["target"]},{s["input"]},{s["delay"]:.2f},-1"')
        else:
            outs.append(
                f'\t\t"OnTrigger" "r517_srv,Command,{s["params"]},{s["delay"]:.2f},-1"')
    body = "\n".join(outs)
    return (
        "entity\n{\n"
        f'\t"classname" "logic_relay"\n'
        f'\t"targetname" "{name}"\n'
        "\tconnections\n\t{\n"
        f"{body}\n"
        "\t}\n}\n"
    )


def write_vmf_txt(map_name: str, env_steps: list[dict], cam_steps: list[dict],
                  sample_mode: bool, out: Path) -> Path:
    """VMF 实体接线：point_servercommand + logic_auto + 两个 logic_relay。

    - logic_auto.OnMapSpawn → r517_relay_q8.Trigger（零键控，不靠键盘）；
    - r517_relay_r16 不接 OnMapSpawn，快筛确认后由外部单独 Trigger。
    """
    # point_servercommand：所有控制台命令的执行落点
    srv_block = (
        "entity\n{\n"
        '\t"classname" "point_servercommand"\n'
        '\t"targetname" "r517_srv"\n}\n'
    )
    # logic_auto：图载入即触发 q8 relay（已实证通道：OnMapSpawn→Command）
    auto_block = (
        "entity\n{\n"
        '\t"classname" "logic_auto"\n'
        "\tconnections\n\t{\n"
        f'\t\t"OnMapSpawn" "r517_relay_q8,Trigger,,{SETTLE_DELAY:.2f},-1"\n'
        "\t}\n}\n"
    )
    blocks = [
        "// R517 24机位 zero-key 实体接线（离线生成，未启游戏）",
        f"// 地图 {map_name}；SAMPLE_MODE={sample_mode}",
        "",
        srv_block,
        auto_block,
        _relay_block("r517_relay_q8", env_steps, cam_steps, "quick8"),
        _relay_block("r517_relay_r16", env_steps, cam_steps, "rest16"),
    ]
    path = out / f"r517_camseq_{map_name}_vmf.txt"
    path.write_text("\n".join(blocks) + "\n", encoding="utf-8")
    return path


def write_seq_json(map_name: str, env_steps: list[dict], cam_steps: list[dict],
                   sample_mode: bool, out: Path) -> Path:
    """机器可读步骤清单（含绝对延迟、目标、输入、参数）。"""
    data = {
        "map": map_name,
        "sample_mode": sample_mode,
        "criteria": {
            "formal": N_FORMAL, "dup_angle_deg": DUP_ANGLE_DEG,
            "dup_dist_u": DUP_DIST_U, "elev_down_deg": ELEV_DOWN_DEG,
            "elev_up_deg": ELEV_UP_DEG, "elev_min_count": ELEV_MIN_COUNT,
            "fixed_fov": FIXED_FOV, "fixed_resolution": FIXED_RESOLUTION,
            "contact_sheet": CONTACT_SHEET,
            "quick8_ids": QUICK8_IDS, "rest16_ids": REST16_IDS,
        },
        "env_steps": env_steps,
        "cam_steps": cam_steps,
    }
    path = out / f"r517_camseq_{map_name}_seq.json"
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


# ---------------------------------------------------------------------------
# 静态核对（离线，仅打印警告；不启游戏）
# ---------------------------------------------------------------------------
def static_checks(cams: list[dict], sample_mode: bool) -> list[str]:
    """打印格数/FOV/命名静态核对，返回警告清单。"""
    warns = []
    if len(cams) != N_FORMAL and not sample_mode:
        warns.append(f"机位 {len(cams)} ≠ {N_FORMAL}（缺格不合格）")
    bad_fov = [c["cam_id"] for c in cams if abs(c["fov"] - FIXED_FOV) > 0.01]
    if bad_fov:
        warns.append(f"FOV 非{FIXED_FOV:.0f}：{bad_fov}")
    bad_name = [c["cam_id"] for c in cams if not PNG_NAME_RE.match(c["orig_png_name"])]
    if bad_name:
        warns.append(f"原 png_name 不合规（脚本已改严格序号制）：{bad_name}")
    for w in warns:
        print(f"[cams_exec] 警告：{w}")
    return warns


# ---------------------------------------------------------------------------
# 主流程
# ---------------------------------------------------------------------------
def main() -> int:
    ap = argparse.ArgumentParser(description="R517 24机位 zero-key 命令序列生成（离线）")
    ap.add_argument("--map", default="<map>", help="地图短名")
    ap.add_argument("--plan", help="指定 shotplan JSON（缺省按 map 找，再缺省回退 sample）")
    ap.add_argument("--out", help="产物目录（缺省 reports\\）")
    args = ap.parse_args()

    plan, plan_path, sample_mode = load_plan(args.plan, args.map)
    cams = normalize_cameras(plan)
    env_cmds = build_env_commands(plan)
    env_steps, cam_steps = build_steps(cams, env_cmds)

    out_dir = Path(args.out) if args.out else REPORTS_DIR
    out_dir.mkdir(parents=True, exist_ok=True)

    static_checks(cams, sample_mode)

    f1 = write_seq_txt(args.map, env_steps, cam_steps, sample_mode, out_dir)
    f2 = write_vmf_txt(args.map, env_steps, cam_steps, sample_mode, out_dir)
    f3 = write_seq_json(args.map, env_steps, cam_steps, sample_mode, out_dir)

    print(f"[cams_exec] 计划源：{plan_path}（sample_mode={sample_mode}）")
    print(f"[cams_exec] 环境步 {len(env_steps)} 条，机位步 {len(cam_steps)} 条"
          f"（quick8={sum(1 for s in cam_steps if s['stage']=='quick8')}，"
          f"rest16={sum(1 for s in cam_steps if s['stage']=='rest16')}）")
    print(f"[cams_exec] 产物：\n  {f1}\n  {f2}\n  {f3}")
    print("[cams_exec] 离线生成完毕；未启游戏、未占实例。")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
