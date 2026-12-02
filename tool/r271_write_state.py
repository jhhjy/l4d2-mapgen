# -*- coding: utf-8 -*-
"""R271 收尾：更新 state 顶部、追加 R271 段并同步 plan。

只改 Markdown 文档；不碰 VMF/BSP/NAV。保留原文件换行风格，尽量少改动。
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
STATE = ROOT / "reports" / "r88_autopilot_state.md"
PLAN = ROOT / "reports" / "r88_autopilot_plan.md"

LATEST = (
    "- 最新轮次：R271 `skyscraper_c1` NAV 头同步 + 正式 smoke（1 张正式改动，未编译）。"
    "NAV 头 `bsp_size` 25,638,724→20,444,545，仅偏移 12–14 三字节变化；工程/游戏 NAV 新哈希 "
    "`B6E363445E8B63CDE1B8C03F51FA54C79DE5AE0471EF24A03909D5AE11F46704`；BSP 未改。"
    "正式 smoke `map_line=true/loaded=true/bad=[]`，1280×720 截图已出；`skyscraper_c1` 旧 NAV 头/旧 smoke 债务关闭。"
)
PREV = (
    "- 上一轮摘要：R270 `maze_c2` BOT 测法复核；V5 干净 3-BOT 0/3、`max_z=0.0313`、"
    "无人进入 area `865/406`、fail_count=3；正式 VMF/BSP/NAV 未改；详见文末 R270 段。"
)
WEAK = (
    "- 当前最弱项：`maze_c2` V5 干净 3-BOT 仍 0/3（fail_count=3，根因未确认）；"
    "`maze_alone` 低区坡脚 `count=0`、BOT 0/3（fail_count=3）；`maze_c3` 西台单 BOT 未进 deck（fail_count=2）；"
    "`skyscraper_c2` BOT 2/3 且 `nav_txt_ok=false`；`metro_c1` PVS 仍待解压核验；"
    "剩余 6 张 NAV 头（island_c1/c2/c3、wheat_c1/c2/c3）仍在战役 VPK；6 图影子 BSP、6 图 DCT、"
    "`maze_campaign.vpk` 未同步仍在。`skyscraper_c1` 的 NAV 头/正式 smoke 已在本轮关闭。"
)

STATE_SECTION = r'''
## R271 skyscraper_c1 NAV 头同步 + 正式 smoke（2026-12-02 10:12–10:30）

- 目标图：`skyscraper_c1`；正式改动 1/15（仅 NAV 头 3 字节）；未改 VMF/BSP/几何，未编译、未跑 BOT；其余 14 图未动，未做 15 图全量巡检。
- 前置：无锁、无 `left4dead2/vbsp/vvis/vrad`；开始可用 5,210.0 MB / 16,010.8 MB；C 133,559,746,560 B、D 195,005,829,120 B 空闲；旧 console 35,234 B，未命中材质/模型/MapEntity/Engine Error/Leak/FATAL。
- 基线：工程与游戏 BSP 同为 20,444,545 B / `3B14CD9B605B0B7444871622722FC44D9191652950C246AA4592EA38210B7205`；游戏 NAV 6,726,061 B / `D0E2263253FDE493D33FF57DAC9D2C569847B01420BDB9F311C55D04C11ADA77`；工程 NAV 原本不存在；NAV v16 头 `bsp_size=25,638,724`，与当前 BSP 不同。
- 唯一正式改动：按 NAV v16 头偏移 12 将 `bsp_size` 改为 20,444,545；NAV 长度不变；逐字节复核仅偏移 12、13、14 三字节变化；工程新 NAV 与游戏 NAV 同哈希 `B6E363445E8B63CDE1B8C03F51FA54C79DE5AE0471EF24A03909D5AE11F46704`；BSP 零改动。
- smoke：第一次退出 7、`map_line=false`，但截图已是实际游戏画面；定位为测试器未设置 `r144_launch_capture` 模块级 `MAP`（默认 `maze_c3`）。修正 `cap.MAP=skyscraper_c1` 后重跑，`map_line=true / loaded=true / bad=[]`、`Host_Changelevel=0 / credits=0`；console 8,549 B，未命中 NAV/Engine/Leak/FATAL；截图 1280×720 / 1,514,800 B；测试后无游戏/编译进程。
- BSP 内容：实体 1,123、静态道具 653、PVS 3,168,927 B、HDR 5,229,188 B；本轮未编译，故无 VBSP/VVIS/VRAD 退出码与 leak 日志。
- 备份：`D:\L4D2_Work\r271_skyscraper_c1_nav_20261202-101246`；可再生成 `.prt/.log` 归档 `D:\L4D2_Work\r271_temp_archive_20261202-101724`；无 `.r271tmp` 残留。
- 结束资源：可用 5,534.5 MB / 16,010.8 MB；C 133,622,734,848 B、D 194,964,697,088 B 空闲；无游戏/编译进程。
- 回收站：清理前 C 3,725 文件 / 1,440,978,595 B、D 1,649 文件 / 977,104,238 B；`Clear-RecycleBin C/D` 后台作业均 20 秒超时停止；Shell COM 复核 2,206 项 / 2,417,439,474 B，**C/D 均未清空**，不虚报。
- 判定：`skyscraper_c1` 的“旧 NAV 头 / 旧 smoke”债务关闭；但这是头同步，不是 NAV 重生成，不能宣称全路径/BOT/战斗验收。
- next_action：R272 优先 `metro_c1` PVS 解压核验（只读，确认 2,358,668 B 是否全零），或 `skyscraper_c2` BOT 2/3 回归；不改 `skyscraper_c1` 几何。
- 报告：`reports/R271_skyscraper_c1_NAV头同步与smoke.md`；覆盖 `reports/r271_15map_coverage.md`；审计 `reports/r271_skyscraper_c1_nav_sync.json`、`reports/r271_skyscraper_c1_smoke.json`。
- 信心指数：8.5/10（NAV 头/哈希/三字节差/smoke/截图/console 是硬证据；未重生成 NAV、未 BOT/战斗、未编译、回收站未清空是扣分项）。
'''

PLAN_SECTION = r'''
## R271 skyscraper_c1 NAV 头同步 + 正式 smoke（2026-12-02 10:12–10:30）

- 目标图：`skyscraper_c1`；15/15 已建，本轮实质改动 1/15；只改 NAV 头，不动 BSP/VMF/几何，不编译。
- 问题：游戏 NAV 6,726,061 B 的 v16 头仍写旧 BSP 25,638,724；当前 BSP 20,444,545 B，工程无 NAV 副本。
- 改动：只改 NAV 头偏移 12 的 `bsp_size` 为 20,444,545；长度不变，逐字节仅偏移 12/13/14 变化；工程/游戏 NAV 同哈希 `B6E36344...`。
- smoke：第一次脚本误等 `maze_c3`，截图已实际进图；修正 `cap.MAP` 后 `loaded=true / bad=[]`，截图 1280×720，无换关/credits，console 无 NAV/Engine/Leak/FATAL；测试后进程关闭。
- 计数：实体 1,123、静态道具 653、PVS 3,168,927 B、HDR 5,229,188 B；未编译故无 VBSP/VVIS/VRAD 退出码。
- 备份：`D:\L4D2_Work\r271_skyscraper_c1_nav_20261202-101246`；临时 `.prt/.log` 归档 `D:\L4D2_Work\r271_temp_archive_20261202-101724`。
- 回收站：C 3,725 / 1,440,978,595 B、D 1,649 / 977,104,238 B；Clear-RecycleBin 超时，Shell COM 复核 2,206 项 / 2,417,439,474 B，**未清空**。
- 关闭：`skyscraper_c1` 旧 NAV 头/旧 smoke；未关闭：NAV 内容重生成、BOT/战斗、全图巡检。
- 下一步：R272 优先 `metro_c1` PVS 解压核验；备选 `skyscraper_c2` BOT 2/3；6 张 NAV 头（island 3、wheat 3）留给发布卫生轮。
- 证据：`reports/R271_skyscraper_c1_NAV头同步与smoke.md`、`reports/r271_15map_coverage.md`、`reports/r271_skyscraper_c1_nav_sync.json`、`reports/r271_skyscraper_c1_smoke.json`、`reports/r271_skyscraper_c1_smoke.png`。
- 信心指数：8.5/10。
'''


def update_state() -> None:
    text = STATE.read_text(encoding="utf-8")
    lines = text.splitlines()
    for i, line in enumerate(lines):
        if line.startswith("- 最新轮次："):
            lines[i] = LATEST
        elif line.startswith("- 上一轮摘要："):
            lines[i] = PREV
        elif line.startswith("- 当前最弱项："):
            lines[i] = WEAK
    text = "\n".join(lines)
    if not text.endswith("\n"):
        text += "\n"
    text += STATE_SECTION
    STATE.write_text(text, encoding="utf-8")


def update_plan() -> None:
    text = PLAN.read_text(encoding="utf-8")
    if not text.endswith("\n"):
        text += "\n"
    text += PLAN_SECTION
    PLAN.write_text(text, encoding="utf-8")


if __name__ == "__main__":
    update_state()
    update_plan()
    print("state/plan updated")
