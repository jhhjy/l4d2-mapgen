# -*- coding: utf-8 -*-
"""R272 收尾：更新 state/plan，不改地图文件。

更新内容：
1. state 顶部“最新轮次/上一轮摘要/当前最弱项”改为 R272；
2. state 文末追加 R272 完整段；
3. plan 的 metro_c1 行更新为当前 BSP/PVS；
4. plan 文末追加 R272 段。
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
STATE = ROOT / "reports" / "r88_autopilot_state.md"
PLAN = ROOT / "reports" / "r88_autopilot_plan.md"

LATEST = (
    "- 最新轮次：R272 `metro_c1` PVS 解压核验 + 正式 smoke（0 张正式地图改动，未编译）。"
    "PVS `2,358,668 B` 解压后非零：3,256 cluster、6,342,274 个置位 bit、3,256 个自可见位、0 个全零行；"
    "`pvs_pass=true`。工程/游戏 BSP 同哈希 `7400E52C...`；游戏 NAV 头 `bsp_size=14,020,877`；"
    "smoke `map_line=true/loaded=true/bad=[]`，1280×720 截图已出。`metro_c1` PVS 债务关闭。"
)
PREV = (
    "- 上一轮摘要：R271 `skyscraper_c1` NAV 头同步 + 正式 smoke；NAV 头 `bsp_size` 25,638,724→20,444,545，"
    "仅偏移 12–14 三字节变化；工程/游戏 NAV 同哈希 `B6E36344...`；BSP 未改；smoke "
    "`map_line=true/loaded=true/bad=[]`。"
)
WEAKEST = (
    "- 当前最弱项：`maze_c2` V5 干净 3-BOT 仍 0/3（fail_count=3，根因未确认）；"
    "`maze_alone` 低区入口 BOT 0/3（fail_count=3）；`maze_c3` 西台单 BOT 未进 deck（fail_count=2）；"
    "`skyscraper_c2` BOT 2/3 且 `nav_txt_ok=false`；`metro_c1` PVS 已核验非零、PVS 债务关闭，"
    "但工程 NAV 缺失、BOT/战斗未测。剩余 6 张 NAV 头（island_c1/c2/c3、wheat_c1/c2/c3）仍在战役 VPK；"
    "6 图影子 BSP、6 图 DCT、`maze_campaign.vpk` 未同步仍在。"
)

STATE_SECTION = """

## R272 metro_c1 PVS 解压核验 + 正式 smoke（2026-12-02 10:44–11:10）

- 目标图：`metro_c1`；正式地图改动 0/15（只读 PVS 核验 + 正式加载 smoke，未改 VMF/BSP/NAV/VPK，未编译、未跑 BOT）；发布包 0/15；未做全图巡检。
- 前置：无锁、无 `left4dead2/vbsp/vvis/vrad` 残留；开始可用 5,191.3 MB / 16,010.8 MB；C 133,658,816,512 B、D 194,964,697,088 B 空闲；旧 console 8,549 B，阻断模式 `PRE_BAD=[]`。
- 基线：工程/游戏 BSP 同为 `14,020,877 B / 7400E52CD287375212ECB60223463229F2056AEE4170929D1CB96398B0C6C6DC`；游戏 NAV `3,603,919 B / 3DEDD622A412863A938AA038955E5E41FD3F18B02EF42C9A1B4344241811237C`，v16 头 `magic=0xFEEDFACE/version=16/subversion=14/bsp_size=14,020,877`；工程 `maps/campaign/metro_c1.nav` 不存在，本轮未复制/未重建。
- PVS：`VISIBILITY` `2,358,668 B`，`cluster_count=3,256`；解压 PVS `1,325,192 B / 10,601,536 bit`，置位 `6,342,274`（59.8241%），全零行 `0`，自可见位 `3,256`；PAS 置位 `7,976,368`（75.2379%）；`pvs_pass=true`。不是“PVS 0/全零”。
- 内容：实体 480、静态道具 159、visleaf 6,049；BSP PAK/DCT 未动。
- smoke：`tool/r272_metro_c1_smoke.py` 单实例 1280×720 `+map metro_c1`，等 24 秒；`map_line=true / loaded=true / bad=[]`、`Host_Changelevel=0 / credits=0`；console 7,096 B，仅 `Map: metro_c1`，无材质/模型/NAV/Engine/Leak/FATAL 阻断；正则 10 条 `ERROR` 均为 `counterterrorist spawnpoint` 子串。截图 `1280×720 / 1,432,971 B / E0A20FAB...`；测试后无游戏/编译进程。
- 备份：`D:\\L4D2_Work\\r272_metro_c1_pvs_20261202-104459`（工程 BSP/VMF、游戏 BSP/NAV、改前 console）；临时归档：`D:\\L4D2_Work\\r272_temp_archive_20261202-104837`（旧 `_vbsp_metro_c1.log`、`_vrad_metro_c1.log`）。
- 资源结束：可用 5,285.4 MB / 16,010.8 MB；C 133,596,856,320 B、D 194,943,905,792 B 空闲；无 `left4dead2/vbsp/vvis/vrad` 残留。
- 回收站：清理前 C 1,464 文件 / 1,440,997,049 B、D 790 文件 / 976,947,376 B；`Clear-RecycleBin -DriveLetter C,D -Force` 后台作业 20 秒未完成，停止后 `Failed`；复核 C 1,466 / 1,441,003,813 B、D 790 / 976,947,376 B，**C/D 均未清空**，不虚报。
- 判定：`metro_c1` PVS 债务关闭；这是静态 BSP 解压核验 + 默认出生点 smoke，不等于 BOT/战斗/换关/全视角验收；工程 NAV 缺失是交付链欠账，不能写“NAV 已重建”。
- next_action：R273 优先 `skyscraper_c2` BOT 2/3 回归，或 `maze_alone` 低区入口单变量几何复核；`metro_c1` PVS 不再作为 backlog；继续 `metro_c1` 应先补工程 NAV 交付链或做站台细节同机位对照。
- 报告：`reports/R272_metro_c1_PVS解压核验与smoke.md`；覆盖 `reports/r272_15map_coverage.md`；审计 `reports/r272_metro_c1_pvs_check.json`、`reports/r272_metro_c1_smoke.json`。
- 信心指数：8.0/10（PVS 双端解压统计、工程/游戏 BSP 同哈希、NAV 头对齐、正式 smoke/截图/console 是硬证据；未编译、未 BOT/战斗/换关、工程 NAV 缺失、回收站未清空是扣分项）。
"""

PLAN_SECTION = """

## R272 metro_c1 PVS 解压核验 + 正式 smoke（2026-12-02 10:44–11:10）

- 目标：`metro_c1` 单图只读核验；不编译、不改地图。
- 结果：`VISIBILITY` `2,358,668 B`，`cluster_count=3,256`；PVS 置位 `6,342,274`、自可见 `3,256`、全零行 `0`；`pvs_pass=true`。PVS 0 待核验债务关闭。
- BSP：工程/游戏 `14,020,877 B / 7400E52C...` 同哈希；实体 480、静态道具 159、visleaf 6,049。
- NAV：游戏 `3,603,919 B / 3DEDD622...`，v16 头 `bsp_size=14,020,877`；工程 `maps/campaign/metro_c1.nav` 缺失，未复制/未重建。
- smoke：`map_line=true / loaded=true / bad=[] / Host_Changelevel=0 / credits=0`；console 7,096 B；截图 `r272_metro_c1_smoke.png` 1280×720 / 1,432,971 B。
- 资源：开始 5,191.3 MB，结束 5,285.4 MB / 16,010.8 MB；C/D 空间充足；无游戏/编译残留；锁已释放。
- 回收站：C 1,466 文件 / 1,441,003,813 B、D 790 文件 / 976,947,376 B；20 秒作业超时 `Failed`，**C/D 均未清空**。
- 下一步：R273 优先 `skyscraper_c2` BOT 2/3 回归，或 `maze_alone` 低区入口单变量几何；`metro_c1` PVS 不再作为 backlog。
"""


def replace_prefix(lines: list[str], prefix: str, replacement: str) -> bool:
    """替换第一条以 prefix 开头的行，返回是否命中。"""
    for idx, line in enumerate(lines):
        if line.startswith(prefix):
            lines[idx] = replacement
            return True
    return False


def main() -> int:
    state_text = STATE.read_text(encoding="utf-8")
    state_lines = state_text.splitlines()
    replace_prefix(state_lines, "- 最新轮次：", LATEST)
    replace_prefix(state_lines, "- 上一轮摘要：", PREV)
    replace_prefix(state_lines, "- 当前最弱项：", WEAKEST)
    state_new = "\n".join(state_lines).rstrip() + "\n"
    if "## R272 metro_c1 PVS" not in state_new:
        state_new += STATE_SECTION
    STATE.write_text(state_new, encoding="utf-8", newline="\n")

    plan_text = PLAN.read_text(encoding="utf-8")
    plan_lines = plan_text.splitlines()
    for idx, line in enumerate(plan_lines):
        if line.startswith("| metro_c1 |"):
            plan_lines[idx] = (
                "| metro_c1 | 14,020,877 B / 480 ents / 159 static props / PVS 2,358,668 | "
                "R245 盲道钉；R272 PVS 非零 + 正式 smoke；下一步工程 NAV 或站台细节 |"
            )
            break
    plan_new = "\n".join(plan_lines).rstrip() + "\n"
    if "## R272 metro_c1 PVS" not in plan_new:
        plan_new += PLAN_SECTION
    PLAN.write_text(plan_new, encoding="utf-8", newline="\n")

    print("UPDATED", STATE)
    print("UPDATED", PLAN)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
