# -*- coding: utf-8 -*-
"""把 R269 收口写入 state/plan，保留原文件换行风格。"""
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
STATE = ROOT / "reports" / "r88_autopilot_state.md"
PLAN = ROOT / "reports" / "r88_autopilot_plan.md"

new_top = (
    "- 最新轮次：R269 `maze_alone` 低区 z0 入口（见文末 R269 段）。"
    "2-solid 长坡 + 楼板 6159 西缘 136×60 坡口已正式编译/安装；"
    "BSP `10,820,162 B / C7D73896...`、NAV `325,360 B / 04379833...`，"
    "工程/游戏同哈希；坡顶 NAV `mid_to_top/top_to_main` 成立，但坡脚到低区地面 `count=0`，"
    "3-BOT 目标 1–3 的 `max_z` 仅 10.03/9.46/1.0，0/3 上坡；低区入口仍未闭环，fail_count=3。"
)

state_add = """
## R269 maze_alone 低区入口：长坡 + 楼板坡口（2026-12-02 07:29–08:12）

- 目标图：`maze_alone`；正式改动 1/15；发布包 0/15（`maze_campaign.vpk` 未同步）；未做全图巡检。
- 改动：`r269_low_entry_ramp` 2-solid 长坡 `x2184..2380 / y1628..1688 / z0..88`（顶面 x2184 z88→x2380 z1，23.935°）+ 接桥 `x2160..2184 / y1644..1656 / z0..93.606`；世界 brush `6159` 拆成 `6336/6343/6350`，在西缘保留 `x2184..2320 / y1628..1688 / z88..96` 的 136×60 坡口。VMF `1,877,283 B / A6505289...`，比改前 +6,868 B，CRLF 85,575、LF-only 0。
- 编译/安装：VBSP/VVIS/VRAD 全 0，无 leak/ERROR/FATAL、无 no visible sides；BSP `10,820,162 B / C7D73896...`，实体 424、静态道具 92、brush 1,014，DCT 在；NAV `325,360 B / 04379833...`，header 10,820,162；工程/游戏同哈希。
- NAV：`n=722`；`ramp_low nid=1698 c=2362.5,1637.5,1.74229`、`ramp_mid nid=2044 c=2300,1662.5,36.7441`、`ramp_top nid=2043 c=2237.5,1662.5,64.4864`；`mid_to_top ok=true count=1`、`top_to_main ok=true count=21`；但 `low_to_ramp_low ok=true count=0`，坡脚到低区地面未连接。
- BOT：探针 `_r269_bot_probe` 只加 `logic_script`；host 钉 `(2142,1925,193)`，目标 BOT 从 `(2260,1600,1)/(2300,1600,1)/(2360,1580,1)` 10/20/30 秒释放。`pass=false / bot_pass=false`，`console_bad_pre/post=[]`、`wrong_map=false`、`host_changelevel_count=0`；BOT1–3 `max_z=10.0313/9.46087/1.0`，最终 `(2667.94,1461.62,0.03125)/(2695.49,1429.58,0.03125)/(2031.97,1168.05,0.03125)`，`bots_on_westdeck=0`；t39.25 额外出现 idx3–5，未计入目标。
- 判定：坡顶有 NAV、上段路径成立，但低区入口仍失败；`maze_alone` 低区同类失败累计 3 次（R261/R263/R269）。BOT 截图是 host 走道视角，未形成坡体近景同机位视觉验收，不夸大。
- 资源：开始可用 5,384.4 MB；结束 5,001.8 MB / 16,010.8 MB；C 134,113,288,192 B、D 195,378,782,208 B 空闲；无游戏/编译残留。
- 回收站：清理前 C 3,373 文件 / 1,274,962,334 B、D 1,593 文件 / 897,605,640 B；`Clear-RecycleBin C/D` 后台作业均超时停止；复核 C 3,375 / 1,274,962,849 B、D 1,593 / 897,605,640 B，**C/D 均未清空**。
- 清理：探针/`.prt/.log`/NUT 归档 `D:\\L4D2_Work\\r269_probe_archive_20261202-0810`；改前/坡口/首次平顶/66 坡口/BOT 备份均在 `D:\\L4D2_Work`；锁释放。
- next_action：R270 换 `maze_c2`，只做 BOT 测法复核（无感染者、无换图、按区域 ID 记录），不改几何；若仍 0/3，转 `metro_c1` PVS 解压核验或 `skyscraper_c1` 旧 NAV/smoke。`maze_alone` 回头做必须先补坡脚与低区地面连接，并做坡体近景同机位对照。
- 报告：`reports/R269_maze_alone_低区入口_长坡与楼板坡口.md`；覆盖 `reports/r269_15map_coverage.md`；审计 `r269_deck_notch_patch.json`、`r269_low_entry_patch.json`、`r269_pak_dct.json`、`r269_nav_query_audit.json`、`R269_maze_alone_westdeck_bot_audit.json`。
- 信心指数：6.5/10（编译/哈希/NAV 坡顶/BOT 0/3 是硬证据；坡脚断点根因未确认、额外 3 名 BOT、无同机位视觉、VPK 未同步、回收站未清空是扣分项）。
"""

plan_add = """
## R269 maze_alone 低区入口：长坡 + 楼板坡口（2026-12-02 07:29–08:12）

- 决策：R268 后换 `maze_alone`；R261 主坡/ R263 38° 侧坡失败后，采用 23.935° 长坡 + 主坡接桥 + 楼板西缘坡口，避免重复 38° 单坡。
- 结果：2-solid 长坡 + 136×60 坡口已写入并单图编译/安装；VMF `1,877,283 B / A6505289...`、BSP `10,820,162 B / C7D73896...`、NAV `325,360 B / 04379833...`，实体 424/静态道具 92/brush 1,014，工程/游戏同哈希。
- NAV：坡顶 `ramp_top nid=2043` 已生成，`mid_to_top count=1`、`top_to_main count=21`；但 `low_to_ramp_low count=0`，坡脚与低区地面仍未连接。
- BOT：host 钉 `(2142,1925,193)`，3 名目标 BOT 从低区分级释放；`max_z=10.0313/9.46087/1.0`，0/3 到 z88 坡顶/ z192 走道，`pass=false`。t39.25 额外 3 名 BOT 未计入。
- 结论：低区入口仍未闭环；`maze_alone` 低区 fail_count=3。坡顶有面但坡脚断点，不能宣称已修复；无同机位坡体视觉对照。
- 资源/清理：结束可用 5,001.8 MB；C/D 空间充足；探针归档；回收站 C/D 清空作业超时，**未清空**。
- 下一步 R270：`maze_c2` BOT 测法复核（无感染者、无换图、按 NAV area ID），不改几何；若仍 0/3，转 `metro_c1` PVS 或 `skyscraper_c1` 旧 NAV/smoke。`maze_alone` 回头做先补坡脚连接并做近景对照。
- 报告/覆盖：`reports/R269_maze_alone_低区入口_长坡与楼板坡口.md`、`reports/r269_15map_coverage.md`。
- 信心指数：6.5/10。
"""


def append(path: Path, block: str) -> None:
    """按原文件换行风格追加一段。"""
    raw = path.read_bytes().decode("utf-8")
    crlf = raw.count("\r\n")
    lf = raw.count("\n")
    eol = "\r\n" if crlf > lf - crlf else "\n"
    if not raw.endswith(eol):
        raw += eol
    raw += block.replace("\n", eol)
    path.write_bytes(raw.encode("utf-8"))


def main() -> int:
    """更新 state 顶部最新轮次并追加 R269；plan 追加 R269。"""
    raw = STATE.read_bytes().decode("utf-8")
    lines = raw.splitlines(keepends=True)
    changed = False
    for i, line in enumerate(lines):
        if line.startswith("- 最新轮次："):
            lines[i] = new_top + ("\r\n" if line.endswith("\r\n") else "\n")
            changed = True
            break
    if not changed:
        raise RuntimeError("state 未找到最新轮次行")
    STATE.write_bytes("".join(lines).encode("utf-8"))
    append(STATE, state_add)
    append(PLAN, plan_add)
    print("OK")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
