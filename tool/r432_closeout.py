# -*- coding: utf-8 -*-
"""R432 收口：master 进度段 + plan 收口段 + state 六摘要轮转（R432..R427）。

行尾口径：master 纯 LF；plan / state 纯 CRLF。
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MASTER = ROOT / "reports" / "r88_master_plan.md"
PLAN = ROOT / "reports" / "r88_autopilot_plan.md"
STATE = ROOT / "reports" / "r88_autopilot_state.md"

MASTER_ADD = """
### M3-01 进度（R432 三关全量构建 + 3/3 smoke，2026-12-06 02:05）

- **命令**：`build_type_campaign.ps1 -Type maze -Compile -NavGenerate -Package -Install -Force`（后台任务 `b77f5b21`，01:30–01:55，EXIT=0）。
- **三关结果（全链 3/3 OK）**：
  - `campaign_c1`（城市）：VMF 1,879,432 B → BSP 14,621,656 B → NAV 212,267 B；`[vert] axis=y deckCells=9 run=(6,5)->(6,9) stairs=16`，**吃到新台面几何**；
  - `campaign_c2`（洞窟）：VMF 2,739,709 B → BSP 15,544,328 B → NAV 245,277 B；`[vert] 主路没有穿过中央大厅的连续直段，本图跳过垂直台地`；
  - `campaign_c3`（机械核心）：VMF 3,639,963 B → BSP 21,208,944 B → NAV 179,378 B；同样跳过垂直台地。
  - 三关 vbsp/vvis/vrad 无 LEAK / FATAL / ERROR 命中；NAV 阶段「工程/游戏 BSP 同哈希 True、NAV 同哈希 True」，其中 c1/c2/c3 均出现「BSP 被 nav_generate 改写 ~1,490,5xx B → 自动重跑第二遍对齐」（与 R431 单图同现象，属引擎 nav_generate 的固定行为，不是缺陷）。
- **命名踩坑（重要）**：脚本对 `-Name` 的默认值是 `campaign`，本轮没显式传 `-Name maze`，于是产出 `campaign_c1/c2/c3` 与 `campaign_campaign.vpk`（65,242,423 B），**不是**现役 `maze_campaign.vpk` 的命名。该包已被移出 addons 归档到 `D:\\L4D2_Work\\archive\\addons_dup\\R432\\campaign_campaign.vpk`，addons 恢复 10；三关 BSP/NAV 留在 `maps\\campaign_c*` 作为本轮证据，未替换现役 maze 战役包。下一轮重打包必须显式 `-Name maze`（或用 `-ReuseArtifacts` + 改名复用本次 BSP/NAV）。
- **smoke（`r339_campaign_smoke.py --tag campaign_r432`）**：首跑被上轮残留 console.log（10,464 B，含 STEAMAUTH / No Steam logon / Disconnect）触发预检中止（`PRE_CONSOLE_ERROR_ABORT`，未启游戏）；清日志重跑 **3/3 `loaded=True`、`map_line=True`、`bad=[]`**，报告 `reports\\r339_campaign_r432_smoke.json`，截图 `r339_campaign_c1/c2/c3.png`（1,601,520 / 1,743,343 / 1,799,854 B，落 `D:\\L4D2_Work\\shots`）。收尾：进程 0、addons 10、游戏 maps 下 `campaign_c*` loose 残留 0。
- **口径修正**：批次卡写的是「整宽缓坡」，实际落地为「8 级 × 升 12 × 深 28 的整宽阶梯 + 全程留在大厅内」（R431 已按证据落地），M3-01 的验收以本口径为准。
- **未做**：`campaign_c1` 的 3-BOT 走图（本轮只验了单图 `maze_alone` 3/3）；maze 战役包未重打未换装；`maze_c3` 西台 BOT 0/3 的历史问题未复测。
"""

PLAN_ADD = """
## R432 收口（2026-12-06 01:29–02:05，M3-01 三关全量）

- **接力**：R431 01:29 收口后 Release→Claim，本会话续跑（26.2）；未重读三份文档，直接从 next_action 取「三关全量」。
- **构建**：一次跑完整类三关（生成 → vbsp/vvis/vrad → nav_generate → 打包 → 安装），后台任务 `b77f5b21`，EXIT=0，01:30 起 01:55 止。c1 吃到新台面（deckCells=9 / run=(6,5)->(6,9) / stairs=16），c2/c3 主路不穿大厅、按设计跳过台地。
- **数据**：BSP 14,621,656 / 15,544,328 / 21,208,944 B；NAV 212,267 / 245,277 / 179,378 B；VPK 65,242,423 B；三关双端同哈希 True；日志 0 LEAK / 0 FATAL / 0 ERROR。
- **事故与纠正**：忘了显式 `-Name maze`，脚本用默认 `campaign` 命名，装出第 11 个 addon（`campaign_campaign.vpk`）。已即时移出 addons 归档 `D:\\L4D2_Work\\archive\\addons_dup\\R432\\`，addons 回 10；未动现役 `maze_campaign.vpk`。
- **smoke**：首跑 `PRE_CONSOLE_ERROR_ABORT`（旧 console.log 里 STEAMAUTH/Disconnect 残留），清日志重跑 **3/3 `bad=[]`、`map_line=True`**；截图 1.60/1.74/1.80 MB；收尾进程 0、loose 残留 0。
- **链路终止**：R432 单轮结束（01:29–02:05，约 36 分钟，未到 55 分钟预算，但重命名/换装需要用户口径之外的设计决定，按 26.4③ 近似处理——下一步必须显式决定 `-Name maze` 复用还是整跑，故留给整点 cron）。
"""

STATE_SUMMARIES = [
    ("最新轮次", "R432 **M3-01 三关全量构建 + smoke 3/3（c1 吃到新台面）**：`build_type_campaign -Type maze -Compile -NavGenerate -Package -Install -Force` 一次跑通，EXIT=0（01:30–01:55）；c1 `[vert] deckCells=9 run=(6,5)->(6,9) stairs=16`，c2/c3 主路不穿中央大厅、按设计跳过台地；BSP 14,621,656 / 15,544,328 / 21,208,944 B，NAV 212,267 / 245,277 / 179,378 B，VPK 65,242,423 B，双端同哈希 True、0 LEAK/0 FATAL/0 ERROR；**踩坑：漏传 `-Name maze`，产出默认 `campaign_c1..c3` 与第 11 个 addon，包已归档 `addons_dup\\R432\\`、addons 回 10、现役 maze 包未动**；smoke 首跑被旧 console.log 的 STEAMAUTH 预检拦下，清日志后 **3/3 `bad=[]`**（截图 1.60/1.74/1.80 MB），收尾进程 0、loose 残留 0。"),
    ("上一轮摘要", "R431 **M3-01 maze 台面/梯段重设计样板通过（BOT 2/3→3/3）**：定位旧梯段 512 深各伸出 5×5 大厅一格、插进走廊墙（route.json platform 1536..2304 vs 大厅 1280..2560）；改 8 级 × 升 12 × 深 28（224 深，整段留在大厅内）+ 台面 2 格→3 格（768，夹在大厅内）+ S 形换列改相邻格；`make_maze_alone.py` 194,422→195,181 B（CRLF，py_compile OK）；VMF 1,711,855 B、BSP 14,155,260→15,645,680 B（nav_generate 改写）、NAV 188,037 B；VMF 审计 4/4（越界 0）；3-BOT 探针 **3/3 登台**，max_z 96.03、各 87 帧、`pass=true`；F12 曾触发 5 张 Steam 截图，已 Purge 隔离并改用 F10。"),
    ("上两轮摘要", "R430 **M2-16 highrise c2 corner1 补拍（M2-13 六机位补齐）**：派生 `r430_c2_corner1_shot.py`（stand_back 420→700u），实拍 `D:\\L4D2_Work\\shots\\r430_highrise_c2_corner1.png` 2,260,803 B，曝光 148.3/15.85%、console BAD=[]、进程 0；画面在街面、路缘绕角连续，不再落进建筑体。"),
    ("上三轮摘要", "R429 **M2-15 island c1 定格 0.72 并整包重建（M2-15 三类收口）**：`$LevelExtraArgs` island c1 0.70→0.72（44,907→45,126 B，纯 LF 834 行，PARSE_OK）；`all15_island_r429i` 全链 3/3 OK（BSP 16,799,816 / 18,157,988 / 18,174,028 B、NAV 5,129,543 / 6,145,701 / 5,438,706 B、VPK **78,611,466 B** 已装、vbsp 0 LEAK/0 FATAL/0 ERROR、双端同哈希 6/6、smoke 3/3 bad=[]）；c1 三帧 131.8 / 138.7 / 132.8（裁剪 8.13–8.28%，降 63.4–64.0%），亮度均值 134.4 **未入 140–170**；0.72 探针的 141.8/140.6 未在重建后复现 → **vrad 烘焙噪声 ±8 点远大于 0.02 步进，单帧亮度区分不了 0.70/0.72，裁剪才是硬判据**。"),
    ("上四轮摘要", "R428 **M2-15 island c1 曝光微调探针（0.72 双指标通过）**：单关重建 `all15_island_r428p_c1`（BSP 15,309,812 B，与 0.70 样板同尺寸 → 岛图几何确定，差异只在曝光/烘焙），VMF 内 `SetAutoExposureMin,0.72`；连测两帧 **141.8/8.00%、140.6/8.47%**（基线 174.1/22.60%，裁剪降 64.7%/62.5%），亮度全入 140–170、帧间差 1.2 点，比 0.70 的四测（130.8–147.7）稳。下一轮改脚本并整包重建三关即可闭合 M2-15。"),
    ("上五轮摘要", "R427 **M2-15 island 定标 + 三关全量（3/3 类型完成）**：`$LevelExtraArgs` 增加 island c1 `--tone-min 0.70`（44,608→44,907 B，纯 LF，PARSE_OK）；样板 c1 重建 + smoke 146.4/6.81% 通过后，全量 `all15_island_r426i` 3/3 OK：BSP 16,799,816 / 18,157,988 / 18,174,028 B、NAV 5,129,363 / 6,141,556 / 5,438,051 B、VPK **78,606,486 B** 已装（旧 r421i 包归档 `addons_dup\\R427`，addons 10）、vbsp 0 LEAK/0 FATAL/0 UNBOUNDED（3 条 ERROR 均为可选清理步骤缺 srctools）、smoke 3/3 `map_line=True bad=[]`；出生机位 c1 174.1/22.60%→**135.5/7.36%**（同 BSP 再测 3 次：147.7/130.8/132.1，裁剪 6.90–8.53%，即裁剪降幅 62.2–69.5% 稳定达标；亮度单帧摆动 ±8.5，均值 136.5，只能按区间看）、c2 131.3/12.25%→140.7/12.84%、c3 110.0/2.07%→103.4/2.05%（两关未加 tone 参数，属重编译漂移）。"),
]

NEXT_ACTION = "R433：把 R432 的三关产物接进 maze 战役——显式 `-Name maze`，优先 `-ReuseArtifacts`（把 maps\\campaign_c1..c3 的 BSP/NAV 改名为 maze_c1..3 后打包）以省 20 分钟编译；装 VPK 后 smoke 3/3；随后用 `r431_bot_probe.nut` 改点测 `campaign_c1` 台面 3-BOT。若复用失败则整跑 `-Type maze -Name maze`。"


def read(path: Path) -> str:
    with path.open("r", encoding="utf-8", newline="") as fh:
        return fh.read()


def write(path: Path, text: str) -> None:
    with path.open("w", encoding="utf-8", newline="") as fh:
        fh.write(text)


def append_master() -> None:
    raw = read(MASTER)
    assert "\r\n" not in raw
    text = raw.rstrip("\n") + "\n" + MASTER_ADD
    write(MASTER, text)
    print("master ->", MASTER.stat().st_size)


def append_plan() -> None:
    raw = read(PLAN)
    block = PLAN_ADD.replace("\n", "\r\n")
    text = raw.rstrip("\r\n") + "\r\n" + block
    write(PLAN, text)
    b = PLAN.read_bytes()
    print("plan ->", len(b), "crlf", b.count(b"\r\n"), "lf_only", b.count(b"\n") - b.count(b"\r\n"))


def rewrite_state() -> None:
    raw = read(STATE)
    lines = raw.split("\r\n")
    prefixes = ["- 最新轮次：", "- 上一轮摘要：", "- 上两轮摘要：", "- 上三轮摘要：", "- 上四轮摘要：", "- 上五轮摘要："]
    for (label, body), pref in zip(STATE_SUMMARIES, prefixes):
        hit = [i for i, ln in enumerate(lines) if ln.startswith(pref)]
        assert len(hit) == 1, f"{label} 命中 {len(hit)}"
        lines[hit[0]] = pref + body
    for i, ln in enumerate(lines):
        if ln.startswith("- 最近轮次收口："):
            lines[i] = "- 最近轮次收口：R432（2026-12-06 01:29–02:05；三关全量构建 3/3 + smoke 3/3，c1 吃到新台面；包名踩坑已归档）"
        if ln.startswith("- next_action："):
            lines[i] = "- next_action：" + NEXT_ACTION
    idx = [i for i, ln in enumerate(lines) if ln.startswith("- **R431 更新**")]
    assert len(idx) == 1
    lines.insert(idx[0] + 1,
                 "- **R432 更新**：三关全量已在新几何上跑通（c1 有台面、c2/c3 设计上无台面），但包名落成默认 `campaign`、未换装现役 maze 包——当前最弱项＝maze 战役包仍是 12-03 旧几何，需 R433 显式 `-Name maze` 复用/重跑；其次 M3-01 第③条 NAV 净宽仍只有行为学证据。")
    write(STATE, "\r\n".join(lines))
    b = STATE.read_bytes()
    print("state ->", len(b), "crlf", b.count(b"\r\n"), "lf_only", b.count(b"\n") - b.count(b"\r\n"), "lines", len(lines))


if __name__ == "__main__":
    append_master()
    append_plan()
    rewrite_state()
