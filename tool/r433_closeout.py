# -*- coding: utf-8 -*-
"""R433 收口：master（M3-01 进度 + 验收结论）+ plan + state 六摘要轮转（R433..R428）。

行尾：master 纯 LF；plan / state 纯 CRLF。
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MASTER = ROOT / "reports" / "r88_master_plan.md"
PLAN = ROOT / "reports" / "r88_autopilot_plan.md"
STATE = ROOT / "reports" / "r88_autopilot_state.md"

MASTER_ADD = """
### M3-01 进度（R433 命名修复 + 三关换装 + c1 BOT 3/3，2026-12-06 02:45）

- **命名修复**：`tool\\build_type_campaign.ps1` 45,126 → 45,359 B（+233，纯 LF 838 行，PARSE_OK）；`$Name` 默认 `'campaign'` → `''`，为空时用 `$Type` 当前缀，杜绝「忘传 -Name 就产 campaign_c1..c3」的陷阱（R432 踩点）。
- **为何不改名复用**：`campaign_c1.vmf` 的 changelevel 目标写死 `campaign_c2`，mission 的 map 名也写死；只改文件名会断换关。故整类重跑（02:15–02:37，EXIT=0）。
- **三关产物**：VMF 1,879,428 / 2,739,705 / 3,639,963 B；BSP 14,621,636 / 15,544,284 / 21,208,928 B；NAV 212,267 / 245,247 / 179,378 B；VPK **65,242,169 B** 已装（addons 10；旧包备份 `D:\\L4D2_Work\\R433_backup\\maze_campaign.vpk.pre` 65,498,771 B）。
- **几何审计（maze_c1）**：`tool\\r433_vmf_audit_c1.py` 4/4——台面 [1280,1536,88 → 2048,2304,96]（768×768、顶 96）、梯段 16 块 × 28 深（顶 12..96）、y 1312..1536 与 2304..2528、**越界 0**。
- **日志**：三关 vbsp/vvis/vrad 0 LEAK / 0 FATAL / 0 ERROR；双端 BSP/NAV 同哈希 True。
- **smoke**：`maze_r433` 3/3 `loaded=True map_line=True bad=[]`，截图 1,610,638 / 1,719,459 / 1,798,158 B。
- **BOT**：`_r433_bot_probe`（maze_c1，实体 412→413）**3/3 登台**、max_z 96.03、各 87 帧；报告 `reports\\r433_bot_result.json`；实拍 `D:\\L4D2_Work\\shots\\l4d2_20261206_024143_292.png` 2,114,083 B；进程 0、探针 loose 0。

### M3-01 验收结论（R433，2026-12-06 02:45）——批次关闭

- ① 台面宽 ≥768 且不越大厅：**达标**（1280..2048，越界 0）。
- ② vbsp 0 LEAK / 0 ERROR / 0 FATAL：**达标**（三关日志 0 命中）。
- ③ 台面 nav 净宽 ≥96 且与坡脚连通：**部分达标**——`nav_analyze` 在本版引擎 coop 下不落 `_nav.txt`，二进制 .nav 无可靠结构体；现有证据为 2 张图（maze_alone、maze_c1）各 3/3 BOT 实走登台，属行为学替代证据。
- ④ BOT ≥3 次到台：**达标**（maze_alone 3/3、maze_c1 3/3）。
- 结论：M3-01 关闭（③ 记为「行为学证据替代」）；「NAV 净宽直接测量」移交 M4 工程化（需要可靠 nav 解析或单机下可用 `nav_show_area_info` 路径）。
"""

PLAN_ADD = """
## R433 收口（2026-12-06 02:13–02:45，M3-01 换装 + 验收关闭）

- **锁**：02:13:53 `LOCK_ABSENT`，02:13:57 `CLAIM_OK round=R433`；安全门 RAM 5.65 GB / C 124 GB / D 144.44 GB / 阻塞进程 0。
- **代码改动**：`build_type_campaign.ps1` 45,126→45,359 B（默认命名按类型，+233，纯 LF 838 行，PARSE_OK）；备份 `D:\\L4D2_Work\\R433_backup\\`（脚本 + 三份文档 + 旧 maze 包 + 旧 maze_c2/c3 六件）。
- **关键决策**：放弃「改名复用」——`campaign_c1.vmf` 的 changelevel 目标是 `campaign_c2`、mission 也写死名，改名会断换关；改整类重跑换正确命名。
- **构建**：02:15–02:37，EXIT=0；三关 BSP 14,621,636 / 15,544,284 / 21,208,928 B、NAV 212,267 / 245,247 / 179,378 B、VPK 65,242,169 B 已装。
- **验收**：VMF 审计 4/4（越界 0）、日志 0/0/0、smoke 3/3、maze_c1 BOT 3/3；M3-01 关闭，第③条以行为学证据替代。
- **链路终止原因（26.5）**：02:45 收口，整链 32 分钟；剩余预算不足以安全开启 M3-02（电梯独立竖井要先只读审计再动代码，预计 ≥40 分钟），按 `26.4 ①` 收口，next_action 指向 M3-02 立卡 + 审计。
"""

STATE_SUMMARIES = [
    ("最新轮次", "R433 **M3-01 命名修复 + 三关换装 + c1 BOT 3/3（批次关闭）**：`build_type_campaign.ps1` 45,126→45,359 B（`-Name` 默认空、按 `$Type` 命名，+233，纯 LF 838 行，PARSE_OK）；放弃改名复用（changelevel/mission 写死名会断换关），整类重跑 02:15–02:37 EXIT=0；maze_c1..c3 BSP 14,621,636 / 15,544,284 / 21,208,928 B、NAV 212,267 / 245,247 / 179,378 B、VPK **65,242,169 B** 已装（addons 10，旧包备份 R433_backup）；VMF 审计 4/4（台面 1280..2048 × 1536..2304、z88..96、越界 0）、日志 0 LEAK/0 FATAL/0 ERROR、双端同哈希、smoke 3/3 `bad=[]`；`_r433_bot_probe` **3/3 登台**（max_z 96.03、87 帧/只、实体 412→413），实拍 `l4d2_20261206_024143_292.png` 2,114,083 B；进程 0、探针 0。"),
    ("上一轮摘要", "R432 **M3-01 三关全量构建 + smoke 3/3（c1 吃到新台面）**：`build_type_campaign -Type maze -Compile -NavGenerate -Package -Install -Force` 一次跑通，EXIT=0（01:30–01:55）；c1 `[vert] deckCells=9 run=(6,5)->(6,9) stairs=16`，c2/c3 主路不穿中央大厅、按设计跳过台地；BSP 14,621,656 / 15,544,328 / 21,208,944 B，NAV 212,267 / 245,277 / 179,378 B，VPK 65,242,423 B，双端同哈希 True、0 LEAK/0 FATAL/0 ERROR；**踩坑：漏传 `-Name maze`，产出默认 `campaign_c1..c3` 与第 11 个 addon，包已归档 `addons_dup\\R432\\`、addons 回 10、现役 maze 包未动**；smoke 首跑被旧 console.log 的 STEAMAUTH 预检拦下，清日志后 **3/3 `bad=[]`**（截图 1.60/1.74/1.80 MB），收尾进程 0、loose 残留 0。"),
    ("上两轮摘要", "R431 **M3-01 maze 台面/梯段重设计样板通过（BOT 2/3→3/3）**：定位旧梯段 512 深各伸出 5×5 大厅一格、插进走廊墙（route.json platform 1536..2304 vs 大厅 1280..2560）；改 8 级 × 升 12 × 深 28（224 深，整段留在大厅内）+ 台面 2 格→3 格（768，夹在大厅内）+ S 形换列改相邻格；`make_maze_alone.py` 194,422→195,181 B（CRLF，py_compile OK）；VMF 1,711,855 B、BSP 14,155,260→15,645,680 B（nav_generate 改写）、NAV 188,037 B；VMF 审计 4/4（越界 0）；3-BOT 探针 **3/3 登台**，max_z 96.03、各 87 帧、`pass=true`；F12 曾触发 5 张 Steam 截图，已 Purge 隔离并改用 F10。"),
    ("上三轮摘要", "R430 **M2-16 highrise c2 corner1 补拍（M2-13 六机位补齐）**：派生 `r430_c2_corner1_shot.py`（stand_back 420→700u），实拍 `D:\\L4D2_Work\\shots\\r430_highrise_c2_corner1.png` 2,260,803 B，曝光 148.3/15.85%、console BAD=[]、进程 0；画面在街面、路缘绕角连续，不再落进建筑体。"),
    ("上四轮摘要", "R429 **M2-15 island c1 定格 0.72 并整包重建（M2-15 三类收口）**：`$LevelExtraArgs` island c1 0.70→0.72（44,907→45,126 B，纯 LF 834 行，PARSE_OK）；`all15_island_r429i` 全链 3/3 OK（BSP 16,799,816 / 18,157,988 / 18,174,028 B、NAV 5,129,543 / 6,145,701 / 5,438,706 B、VPK **78,611,466 B** 已装、vbsp 0 LEAK/0 FATAL/0 ERROR、双端同哈希 6/6、smoke 3/3 bad=[]）；c1 三帧 131.8 / 138.7 / 132.8（裁剪 8.13–8.28%，降 63.4–64.0%），亮度均值 134.4 **未入 140–170**；0.72 探针的 141.8/140.6 未在重建后复现 → **vrad 烘焙噪声 ±8 点远大于 0.02 步进，单帧亮度区分不了 0.70/0.72，裁剪才是硬判据**。"),
    ("上五轮摘要", "R428 **M2-15 island c1 曝光微调探针（0.72 双指标通过）**：单关重建 `all15_island_r428p_c1`（BSP 15,309,812 B，与 0.70 样板同尺寸 → 岛图几何确定，差异只在曝光/烘焙），VMF 内 `SetAutoExposureMin,0.72`；连测两帧 **141.8/8.00%、140.6/8.47%**（基线 174.1/22.60%，裁剪降 64.7%/62.5%），亮度全入 140–170、帧间差 1.2 点，比 0.70 的四测（130.8–147.7）稳。下一轮改脚本并整包重建三关即可闭合 M2-15。"),
]

NEXT_ACTION = "R434：M3-02（电梯独立竖井重做）先立卡再动手——只读审计生成器里的 elevator/shaft 段与 M1-01f 的 16 行告警来源，写清目标/影响面/验收/回滚点/预计轮数，选定 1 张样板图；卡未写完不动代码。"


def read(p: Path) -> str:
    with p.open("r", encoding="utf-8", newline="") as fh:
        return fh.read()


def write(p: Path, text: str) -> None:
    with p.open("w", encoding="utf-8", newline="") as fh:
        fh.write(text)


def append_master() -> None:
    raw = read(MASTER)
    assert "\r\n" not in raw
    write(MASTER, raw.rstrip("\n") + "\n" + MASTER_ADD)
    print("master", MASTER.stat().st_size)


def append_plan() -> None:
    raw = read(PLAN)
    write(PLAN, raw.rstrip("\r\n") + "\r\n" + PLAN_ADD.replace("\n", "\r\n"))
    b = PLAN.read_bytes()
    print("plan", len(b), "lf_only", b.count(b"\n") - b.count(b"\r\n"))


def rewrite_state() -> None:
    raw = read(STATE)
    lines = raw.split("\r\n")
    prefs = ["- 最新轮次：", "- 上一轮摘要：", "- 上两轮摘要：", "- 上三轮摘要：", "- 上四轮摘要：", "- 上五轮摘要："]
    for (label, body), pref in zip(STATE_SUMMARIES, prefs):
        hit = [i for i, ln in enumerate(lines) if ln.startswith(pref)]
        assert len(hit) == 1, f"{label} 命中 {len(hit)}"
        lines[hit[0]] = pref + body
    for i, ln in enumerate(lines):
        if ln.startswith("- 最近轮次收口："):
            lines[i] = "- 最近轮次收口：R433（2026-12-06 02:13–02:45；命名修复 + 三关换装 + c1 BOT 3/3，M3-01 关闭）"
        if ln.startswith("- next_action："):
            lines[i] = "- next_action：" + NEXT_ACTION
    idx = [i for i, ln in enumerate(lines) if ln.startswith("- **R432 更新**")]
    assert len(idx) == 1
    lines.insert(idx[0] + 1,
                 "- **R433 更新**：M3-01 已关闭（命名修复 + maze_c1..c3 换装 + c1 BOT 3/3，VPK 65,242,169 B 已装）；第③条 NAV 净宽仍只有行为学证据。当前最弱项＝M3-02 电梯独立竖井（0 次尝试）、M1-01f 16 行告警未解；其次 island c1 亮度 0.75 备选。")
    write(STATE, "\r\n".join(lines))
    b = STATE.read_bytes()
    print("state", len(b), "lf_only", b.count(b"\n") - b.count(b"\r\n"), "lines", len(lines))


if __name__ == "__main__":
    append_master()
    append_plan()
    rewrite_state()
