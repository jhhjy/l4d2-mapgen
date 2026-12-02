# -*- coding: utf-8 -*-
"""R278：更新 state、plan 与 15 图覆盖表。

只替换头部三行 / metro_c1 表格行，并在文件末尾追加 R278 段；
按原文件的行尾风格写入，避免整文件换行风格漂移。
"""
from __future__ import annotations

from pathlib import Path

REPORTS = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports")
STATE = REPORTS / "r88_autopilot_state.md"
PLAN = REPORTS / "r88_autopilot_plan.md"
COVER = REPORTS / "r278_15map_coverage.md"

STATE_HEAD = {
    "- 最新轮次：": (
        "- 最新轮次：R278 `metro_c1` 工程 NAV 补齐 + 正式 smoke（1 张图的交付链改动，零字节改写）："
        "游戏侧 NAV 3,603,919 B / `3DEDD622...`，头 `0xFEEDFACE / 16 / 14 / bsp_size 14,020,877` 与 BSP 完全对齐；"
        "原样复制到缺失的 `maps/campaign/metro_c1.nav`，工程/游戏同哈希。未重生成 NAV、未编译；"
        "smoke `loaded=true`、`bad=[]`、`host_changelevel=0`、`credits=0`、console 7,096 B、截图 1280×720。"
    ),
    "- 上一轮摘要：": (
        "- 上一轮摘要：R277 `maze_c3` 西台北侧三级台阶改 26.565° 连续坡道（-3,126 B，CRLF 不变），"
        "单图编译 + NAV 重建 + VPK 重打包；BOT 0/3、`on_ramp_samples=0` 未验证，"
        "只读 NAV 查询证明坡道面 420 存在且 250↔420↔223 连通；fail_count=3，暂停该图 BOT。"
    ),
    "- 当前最弱项：": (
        "- 当前最弱项：`maze_c3` 西台 BOT 验证 3 次未通过（fail_count=3）→ 暂停 BOT，等确定性走行方法；"
        "`skyscraper_c2` `nav_txt_ok=false` 连续 2 次；`metro_c2`/`metro_c3` 工程 `maps/campaign/*.nav` 仍缺失"
        "（本轮只补 `metro_c1`）；`maze_alone`/`maze_c3` PVS 仍 `-fast`、HDR 重焙让 BSP 变大（16.15 / 23.6 MB）；"
        "6 张 NAV 头（island_c1/c2/c3、wheat_c1/c2/c3）仍在战役 VPK；"
        "`_pack_metro.vpk` 是 743 KB 级旧壳包（非正式 BSP、未安装），不要当交付包。"
    ),
}

STATE_BLOCK = """## R278 metro_c1 工程 NAV 补齐与正式 smoke（2026-12-02 13:33–13:37）

- 目标图：`metro_c1`；正式地图改动 0 次（只补交付链 NAV 副本 + 正式 smoke，未改 VMF/BSP/VPK，未编译、未重生成 NAV）；发布包 0/15；未做全图巡检。
- 前置：无锁；无 `left4dead2/vbsp/vvis/vrad` 残留；开始可用 5,863.9 MB / 16,010.8 MB；C 124.90 GB、D 181.63 GB 空闲；旧 console 6,266 B，`PRE_BAD=[]`。
- 只读 NAV 审计：游戏侧 `metro_c1.nav` 3,603,919 B / `3DEDD622A412863A938AA038955E5E41FD3F18B02EF42C9A1B4344241811237C`；头 u32 `0xFEEDFACE / 16 / 14 / 14,020,877 / 0x01000001`，`header_matches_bsp=true`；工程 BSP 与游戏 BSP 同为 14,020,877 B / `7400E52C...`；工程 `maps/campaign/metro_c1.nav` 缺失。
- 改动：字节级复制游戏 NAV 到 `maps/campaign/metro_c1.nav`（不改任何字节）；工程/游戏 NAV 同哈希 `3DEDD622...`；BSP 未动。备份 `D:\\L4D2_Work\\R278_metro_c1_nav_sync_20261202-133352`（game_metro_c1.nav、project_metro_c1.bsp）。
- 打包核查：`maps\\_pack_metro.vpk` 2,243,590 B / 5 条目，内嵌 3 个 743,116/744,864/754,832 B 的旧壳 BSP（不等于工程 14.0/25.3/24.6 MB 正式 BSP），无 `.nav` 条目；游戏 `addons` 与 `maps` 均未安装该包，判为历史壳包，本轮不重打包、不删除。
- 正式 smoke：`loaded=true`、`map_line=true`、`bad=[]`、`host_changelevel=0`、`credits=0`、console 7,096 B；截图 1280×720 / 1,461,385 B；HUD 可见 Ellis/Rochelle/Coach 3 名 BOT。与 R272 的 7,096 B console 基线一致，属回归通过。
- 未取得：NAV 区域数/连通性查询、BOT 走行、战斗、换关验收；本轮的“补齐”是工程副本恢复，不是 NAV 重建。
- 证据：`reports/R278_metro_c1_工程NAV补齐与smoke.md`、`r278_metro_c1_nav_audit.json`、`r278_metro_c1_smoke.json`、`r278_metro_c1_console.log`、`r278_metro_c1_smoke.png`、`r278_metro_pack_check.json`、`r278_metro_pack_entries.json`。
- 资源：开始 5,863.9/16,010.8 MB，结束 5,553.3/16,010.8 MB；C 124.90→125.02 GB、D 181.63→181.61 GB；无进程、无锁。
- 回收站：清空前 C 937 文件 / 248,001 B、D 102 文件 / 24,881 B（合计 1,039 / 272,882 B）；`Clear-RecycleBin C/D` 作业 `Completed`，复核计数不变；残留 1,033 个 `$I` 元数据 + 4 个 `$R` + 2 个其他，**未完全清空**，不虚报。
- next_action：`skyscraper_c2` 换直接只读 NAV 查询/`nav_analyze` 路线，关闭 `nav_txt_ok=false` 连续 2 次；备选 `metro_c2` 工程 NAV 补齐（同类交付链欠账，不同图）。`metro_c3` NAV 仍缺，排后。
- 自学习：NAV 头按 u32 原始字读最稳（magic/16/14/bsp_size）；工程缺 NAV 时优先核对游戏侧头与 BSP 尺寸，一致再字节复制，不盲目重生成。
"""

PLAN_ROW = (
    "| metro_c1 | 14,020,877 B / 480 ents / 159 static props / PVS 2,358,668 / "
    "NAV 3,603,919 B `3DEDD6...` | R245 盲道钉；R272 PVS 非零 + 正式 smoke；"
    "R278 工程 NAV 补齐（工程/游戏同哈希）+ smoke `loaded=true`；下一步站台细节或 BOT/换关 |"
)

PLAN_BLOCK = """## R278 metro_c1 工程 NAV 补齐与正式 smoke（2026-12-02 13:33–13:37）

- 目标图：`metro_c1`（本轮唯一改动图）。未改 VMF/BSP/VPK，未编译；只补工程缺失的 NAV 副本并做正式 smoke。
- NAV：游戏侧 3,603,919 B / `3DEDD622...`；头 `0xFEEDFACE / 16 / 14 / bsp_size 14,020,877`，`header_matches_bsp=true`；工程 BSP 与游戏同为 14,020,877 B / `7400E52C...`。
- 改动：字节级复制到 `maps/campaign/metro_c1.nav`，工程/游戏同哈希；备份 `D:\\L4D2_Work\\R278_metro_c1_nav_sync_20261202-133352`。
- 打包：`maps\\_pack_metro.vpk` 2,243,590 B / 5 条目，3 个旧壳 BSP（743,116/744,864/754,832 B）不等于正式 BSP，无 NAV，未安装；不重打包、不删除。
- smoke：`loaded=true`、`bad=[]`、`host_changelevel=0`、`credits=0`、console 7,096 B、截图 1280×720；与 R272 基线一致。
- 未验证：NAV 区域连通、BOT 走行、战斗、换关；工程副本补齐不等于 NAV 重建。
- 资源：结束 5,553.3/16,010.8 MB；C 125.02 GB、D 181.61 GB；无进程、无锁；回收站 1,039 文件 / 272,882 B，`Clear-RecycleBin` Completed 但计数不变，**未完全清空**。
- next_action：`skyscraper_c2` 直接只读 NAV 查询（或受控 `nav_analyze`）关闭 `nav_txt_ok=false`；备选 `metro_c2` 工程 NAV 补齐。
"""

COVER_TEXT = """# R278 15 图覆盖表（2026-12-02 13:37）

| # | 地图 | 构建 | 本轮动作 | 阻塞/下一步 |
|---|---|---|---|---|
| 1 | island_c1 | 已建 | 未动 | 6 图之一：NAV 头仍在战役 VPK；海滩/浪线细节 |
| 2 | island_c2 | 已建 | 未动 | 同上；外侧海滩/泳池边 |
| 3 | island_c3 | 已建 | 未动 | 同上；海滩远景 |
| 4 | wheat_c1 | 已建 | 未动 | NAV 头在战役 VPK；田埂/灌溉 |
| 5 | wheat_c2 | 已建 | 未动 | NAV 头在战役 VPK；雷声人耳/闪电视角 |
| 6 | wheat_c3 | 已建 | 未动 | NAV 头在战役 VPK；通信节点周边 |
| 7 | maze_alone | 已建 | 未动 | 2/3 上台；PVS `-fast`、HDR 重焙待收口 |
| 8 | maze_c2 | 已建 | 未动 | 3/3 上 z32 已过；待正式人类带队/战斗/换关 |
| 9 | maze_c3 | 已建 | 未动 | BOT 0/3 未验证；fail_count=3 → 暂停 BOT，等确定性走行方法 |
| 10 | metro_c1 | 已建 | **本轮：工程 NAV 补齐 + 正式 smoke** | NAV 3,603,919 B / `3DEDD6...`，工程/游戏同哈希；PVS 2,358,668；下一步站台细节/BOT/换关 |
| 11 | metro_c2 | 已建 | 未动 | 工程 `maps/campaign/metro_c2.nav` 仍缺；站台细节 |
| 12 | metro_c3 | 已建 | 未动 | 工程 `maps/campaign/metro_c3.nav` 仍缺；其他站位 |
| 13 | skyscraper_c1 | 已建 | 未动 | 立面/屋顶层次 |
| 14 | skyscraper_c2 | 已建 | 未动 | `nav_txt_ok=false` 连续 2 次；BOT 3/3 已过 |
| 15 | skyscraper_c3 | 已建 | 未动 | 待补专项 |

- 覆盖：15/15 已建，15/15 有实质优化记录；整体发布仍 0/15。
- 本轮只点名 1 张图（`metro_c1`），未触碰其他 14 图。
- `metro_c1` 工程 NAV 缺口关闭；`metro_c2`/`metro_c3` 工程 NAV 仍缺；`maze_c3` fail_count=3 暂停 BOT。
"""


def replace_head(lines: list[str], prefix: str, new_text: str) -> bool:
    """替换第一条以 prefix 开头的行，保留该行原有换行符。"""
    for i, line in enumerate(lines):
        if line.startswith(prefix):
            ending = "\r\n" if line.endswith("\r\n") else "\n" if line.endswith("\n") else ""
            lines[i] = new_text + ending
            return True
    return False


def append_block(path: Path, text: str) -> None:
    """在文件末尾追加块；若已有同名轮次段则跳过。"""
    raw = path.read_bytes()
    body = raw.decode("utf-8")
    if "## R278 " in body:
        return
    ending = "\r\n" if body.rstrip("\r\n").endswith("") and "\r\n" in body[-4:] else "\n"
    if not body.endswith(("\n", "\r")):
        body += ending
    body += ending + text
    path.write_bytes(body.encode("utf-8"))


def main() -> int:
    """执行三份文档更新并打印结果。"""
    state_raw = STATE.read_bytes()
    state_body = state_raw.decode("utf-8")
    state_lines = state_body.splitlines(keepends=True)
    for prefix, new_text in STATE_HEAD.items():
        assert replace_head(state_lines, prefix, new_text), prefix
    STATE.write_bytes("".join(state_lines).encode("utf-8"))
    append_block(STATE, STATE_BLOCK)

    plan_raw = PLAN.read_bytes()
    plan_body = plan_raw.decode("utf-8")
    plan_lines = plan_body.splitlines(keepends=True)
    replaced = False
    for i, line in enumerate(plan_lines):
        if line.startswith("| metro_c1 |"):
            ending = "\r\n" if line.endswith("\r\n") else "\n"
            plan_lines[i] = PLAN_ROW + ending
            replaced = True
            break
    assert replaced, "plan metro_c1 row not found"
    PLAN.write_bytes("".join(plan_lines).encode("utf-8"))
    append_block(PLAN, PLAN_BLOCK)

    COVER.write_bytes(COVER_TEXT.replace("\n", "\r\n").encode("utf-8"))
    print("STATE_BYTES", STATE.stat().st_size)
    print("PLAN_BYTES", PLAN.stat().st_size)
    print("COVER_BYTES", COVER.stat().st_size)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
