# -*- coding: utf-8 -*-
"""R241 收口：把 R241 追加到自优化状态/计划，并更新“最新轮次”。"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
STATE = ROOT / "reports" / "r88_autopilot_state.md"
PLAN = ROOT / "reports" / "r88_autopilot_plan.md"

LATEST = (
    "- 最新轮次：R241 已完成 `maze_alone` 西侧悬挑走道 + 南端 12 级钢梯 45 个 brush 钢构材质分层；"
    "VMF 1,881,818 B / `C37F260E...`，BSP 11,364,143 B / `48D09FC4...`，424 实体 / 92 静态道具，"
    "PAKFILE 95 条；NAV 头 bsp_size 同步 11,364,143；正式 console 7,698 B，Map 1、camera 0、DCT 0、fatal 0，"
    "审计 `pass=true`；证据 `reports/r241_maze_alone_steel_walkway.png`。"
)

STATE_SECTION = """
## R241（2026-12-01）

- 目标图：`maze_alone`；`covered_maps` = maze_alone；15/15 已建，本轮实质改动 1/15；未跑 15 图全量，避免与单图编译争内存；下一次全量巡检仍在 R247 前。
- 只读审计：先审 `metro_c2`（出生 `-3724.56,2796.69,-736`、站台面 `-672`、6 条黄线、6 盏站台灯；报纸“悬浮”是模型底部形状）与 `skyscraper_c1`（真实出生 `-1346.2,-1309.97,607`；R180 的 `-13146.20` 是字体误读；黑块/白圈是湿沥青与路缘交界，不盲改）。最终聚焦 R229 遗留的 `maze_alone` 粉白走道。
- 改动：区域 `x 2060..2200 / y 1480..2080 / z -10..320` 内 45 个 `metal/metalwall003a` brush 分层：13 `metal/metalfloor001a`（走道板/踏板）、14 `metal/stairrail01_clean`（横杆）、18 `metal/ironmetal01`（立柱/底座）；5 个原 iron 支撑保留，1 个 `prodventa` 未动；区域 `metalwall003a` 0，全图剩余 83 个未动。几何/实体/NAV 节点未变。
- 数据：VMF 1,881,620→1,881,818 B / `B42BFDCF...`→`C37F260E...`；BSP 11,336,124→11,364,143 B / `884FD756...`→`48D09FC4...`，424 实体 / 92 静态道具；PAKFILE 95 条（2 cubemap + 92 vhv + `stringtable_dictionary.dct`）从备份移植；NAV 295,306 B / `85201B24...`，头 `bsp_size` 9,844,228→11,364,143，v16。
- 编译：VBSP/VVIS/VRAD 全 0，无 leak；pre-PAK BSP 9,071,860 B。
- 取证：临时 VScript 相机，脚底 `2140,2040,264`；client `pos 2140.00 2040.00 323.71 / ang 45 -90 0`；截图 1280×720，可见花纹钢板走道、12 级楼梯、深铁立柱、灰钢栏杆。临时 camera 已移除，正式 BSP 424 实体无 `logic_script`。
- 终审：`reports/r241_maze_alone_final_console.log` 7,698 B；Map 1、camera 0、DCT 0、fatal 0、`console_bad=[]`、`pass=true`；已知 1 条 `env_cubemap ... metalfloor001a` 非致命警告，未重建 cubemap。
- 资源：开始 4,744/16,011 MB，编译前 5,081 MB，结束 4,590 MB；无 `left4dead2/vbsp/vvis/vrad` 残留；staging、`_r241_camera`、`.prt`、`.log` 已清；备份 `D:\\L4D2_Work\\r241_maze_alone_steel_20261201-052612` 保留。
- 回收站：C 16,984→16,986 文件 / 2,196,085,021 B，D 8,596 文件 / 5,241,022,461 B；用户 SID 下 `$I0011D9510000.png` ACL FullControl 仍 Access denied；系统 SID `S-1-5-18` 拒绝访问；`SHEmptyRecycleBin` 也卡住 3 分钟；未清空，不宣称已清理。
- 局限/未闭环：未做 BOT/NAV/战斗/换关回归；NAV 未 `nav_generate`，仅同步头；cubemap 警告仍在；截图偏暗；用户未验收 R222–R241。
- 下一步：R242 优先 `metro_c3` / `skyscraper_c3` 只读审计；R247 前做 15 图全量巡检；仍单图单改动。
"""

PLAN_SECTION = """
## R241 maze_alone 走道/钢梯钢构材质分层（2026-12-01）

- 目标：收口 R229 遗留的 `maze_alone` 西侧悬挑走道 + 南端 12 级钢梯“粉白/纸片”问题；只改材质，不动几何/实体/NAV。
- 事实：区域 `x2060..2200 / y1480..2080 / z-10..320` 共 51 个 brush：5 `ironmetal01`、45 `metalwall003a`、1 `prodventa`；全图 `metalwall003a` 128 个，只改区域 45 个。
- 改动：45 个 `metalwall003a` 按包围盒形状分成 13 `metalfloor001a`（xsize≥40，走道板/踏板）、14 `stairrail01_clean`（zsize≤8，横杆）、18 `ironmetal01`（立柱/底座）；5 个原 iron 支撑保留。
- 数据：VMF 1,881,620→1,881,818 B / `B42BFDCF...`→`C37F260E...`；BSP 11,336,124→11,364,143 B / `884FD756...`→`48D09FC4...`，424 实体/92 props；PAKFILE 95 条；NAV 295,306 B / `85201B24...`，头 `bsp_size` 同步 11,364,143。
- 编译：VBSP/VVIS/VRAD 全 0，无 leak；pre-PAK BSP 9,071,860 B。
- 取证：临时 VScript 相机 `2140,2040,264` / `ang 45 -90 0`，1280×720；`r241_maze_alone_steel_walkway.png`；camera 已移除。
- 审计：`r241_maze_alone_final_audit.json` `pass=true`；console 7,698 B，Map 1、camera 0、DCT 0、fatal 0；已知 `env_cubemap ... metalfloor001a` 非致命警告。
- 资源：无残留；备份 `D:\\L4D2_Work\\r241_maze_alone_steel_20261201-052612`。
- 回收站：C 16,986 / D 8,596，SID 文件 ACL FullControl 仍 Access denied，未清空。
- 下一步：R242 审计 `metro_c3`/`skyscraper_c3`，选单图单改动；R247 前全量巡检。
"""


def append_section(path: Path, section: str) -> None:
    s = path.read_text(encoding="utf-8")
    if "## R241" in s:
        return
    path.write_text(s.rstrip() + "\n" + section.strip() + "\n", encoding="utf-8")


def update_latest(path: Path) -> None:
    lines = path.read_text(encoding="utf-8").splitlines()
    for i, line in enumerate(lines):
        if line.startswith("- 最新轮次："):
            lines[i] = LATEST
            break
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")


def main() -> int():
    update_latest(STATE)
    append_section(STATE, STATE_SECTION)
    append_section(PLAN, PLAN_SECTION)
    print("UPDATED", STATE)
    print("UPDATED", PLAN)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
