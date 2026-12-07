# -*- coding: utf-8 -*-
"""R431 收口：master 进度段 + plan 收口段 + state 六摘要轮转。

写盘口径（沿用历轮）：
- master 纯 LF；plan 纯 CRLF；state 纯 CRLF。本脚本读原文保留行尾，只做追加/整行替换。
- state 六条摘要按「最新→上五」移位，标签必须与内容同轮次一致（R429 曾只移位不改标签）。
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MASTER = ROOT / "reports" / "r88_master_plan.md"
PLAN = ROOT / "reports" / "r88_autopilot_plan.md"
STATE = ROOT / "reports" / "r88_autopilot_state.md"

MASTER_ADD = """
### M3-01 进度（R431 样板 + 3-BOT 走图 3/3，2026-12-06 01:30）

- **根因（几何）**：旧几何台面 3 格（768）在中央大厅内，但两端梯段各 16 级 × 深 32 = 512，**各有一格（256）伸出 5×5 大厅**，梯脚插进走廊侧墙。route.json 记录 platform y0=1536 / y1=2304，梯段实占 1024..1536 与 2304..2816，而大厅只有 1280..2560——这就是 R281「BOT 到台 2/3」的物理解释。
- **改动**（`tool\\make_maze_alone.py` 194,422→195,181 B，纯 CRLF，py_compile 通过）：
  1. 梯段 16 级 × 升 6 × 深 32（512 深）→ **8 级 × 升 12 × 深 28（224 深）**，整段留在中央大厅内，梯脚离大厅墙留 32 平地过渡带；
  2. 台面宽度 2 格（512）→ **3 格（768）**，起点夹在大厅格子 `[mid-2, mid]` 内，不再贴边加宽到墙里；
  3. S 形换列改为**相邻格**（旧逻辑取对侧格，3 格宽会隔 2 格、路径拼接判不连续——首次生成已实测触发并修复）。
- **VMF 审计**（`tool\\r431_vmf_audit.py` → `reports\\r431_maze_deck_audit.json`）：台面板 1792,1536,88 → 2560,2304,96（768×768、顶面 96）；梯段 16 块 × 28 深，顶面 12/24/…/96；y 范围 1312..1536 与 2304..2528；**越出大厅 0 块**；4/4 判据 True。
- **编译**（`tool\\r431_compile_maze.ps1`）：vbsp / vvis -fast / vrad -both -fast 全 exit 0，BSP **14,155,260 B**（SHA `2BF680ED…`），起始可用内存 5.2 GB。
- **NAV**（`tool\\r431_nav_generate.ps1`）：进图 nav_generate + nav_save，NAV **188,037 B**（SHA `61FEC1AB…`）；BSP 被引擎改写为 **15,645,680 B**（+1,490,420），NAV header 已对齐 14,155,260→15,645,680。
- **BOT 走图**（`tool\\r431_bot_probe.nut` + `r431_bot_run.ps1`，探针 `_r431_bot_probe`，F10 触发以避开 Steam 截图键）：3 个 BOT 从大厅南侧地面（y1290/z1）出发，CommandABot 到台面中心 (2176,1920,100)；**3/3 登台，max_z 96.03，各 87 帧采样**，`pass=true`（`reports\\r431_bot_result.json`）；键控前/截图前两次 `CONSOLE_CLEAN=true`，进程 0，探针 BSP/NAV 与 NUT 跑完已删。**基线 R281 为 2/3**。
- **副作用与处理**：第一版用 F12 键时同时触发 Steam 截图（游戏内 screenshots 5 / Steam 库 jpg 5 / 缩略图 5），哨兵 `-Mode Purge -Since 01:13` 已隔离 15 个文件到 `D:\\L4D2_Work\\shot_quarantine\\20261206-012511`，复核「干净」；之后改用 F10。
- **未做**：maze 三关战役图（c1/c2/c3）尚未用新几何重建；`nav_analyze` 在本版引擎 coop 下不落 `_nav.txt`（console 无输出），本轮改为 BOT 实走判定。
"""

PLAN_ADD = """
## R431 收口（2026-12-06 01:14–01:30，M3-01 样板通过）

- **定位**：state 的 next_action 指向 M3-01（maze 台面与梯段重设计）；A0.1 只读锁 `LOCK_ABSENT`，01:13:54 `CLAIM_OK round=R431`；安全门 RAM 5.32 GB / C 124.22 GB / D 144.91 GB / 进程 0。
- **立卡**：master 追加 `批次卡 M3-01`（目标 / 影响面 / 验收口径 / 回滚点 / 预计 2 轮 / 起止）；备份 `D:\\L4D2_Work\\R431_backup\\`（make_maze_alone.py.pre 194,422 B + maze_alone.vmf/.bsp/.nav 三件）。
- **证据驱动**：先用 `maps\\maze_alone.route.json` 的 platform y0=1536/y1=2304 与 5×5 大厅 1280..2560 对照，确认旧梯段 512 深各伸出一格、插进走廊墙；据此定「梯段缩进大厅 + 台面加宽到 3 格」的重设计，而不是继续调步高。
- **改动与验证**：生成器 194,422→195,181 B（CRLF，py_compile OK）；VMF 1,711,855 B（旧 1,878,825，梯段变短）；VMF 审计 4/4；BSP 14,155,260 B；NAV 188,037 B（BSP 15,645,680 B）。
- **BOT**：自建最小探针（不依赖旧 r275 的坡道坐标），3/3 登台、max_z 96.03、87 帧/只、console 两次干净、进程 0；基线 2/3 → 3/3。
- **踩坑记录**：① F12 是 Steam 截图热键，会污染截图库，改用 F10 并跑哨兵 Purge；② `nav_analyze` 在本版 coop 下不产出 `_nav.txt`，不要在这条路上继续耗；③ 3 格台面后旧 S 形换列按 2 格宽写死，会判路径不连续并静默退回直线，需同时改相邻格逻辑。
- **链路终止**：R431 单轮结束（01:13:54–01:30 许，约 16 分钟）；A0.6 语义下由 R432 接力做 maze 三关全量重建。
"""

STATE_SUMMARIES = [
    ("最新轮次", "R431 **M3-01 maze 台面/梯段重设计样板通过（BOT 2/3→3/3）**：定位旧梯段 512 深各伸出 5×5 大厅一格、插进走廊墙（route.json platform 1536..2304 vs 大厅 1280..2560）；改 8 级 × 升 12 × 深 28（224 深，整段留在大厅内）+ 台面 2 格→3 格（768，夹在大厅内）+ S 形换列改相邻格；`make_maze_alone.py` 194,422→195,181 B（CRLF，py_compile OK）；VMF 1,711,855 B、BSP 14,155,260→15,645,680 B（nav_generate 改写）、NAV 188,037 B；VMF 审计 4/4（越界 0）；3-BOT 探针 **3/3 登台**，max_z 96.03、各 87 帧、`pass=true`；F12 曾触发 5 张 Steam 截图，已 Purge 隔离并改用 F10。"),
    ("上一轮摘要", "R430 **M2-16 highrise c2 corner1 补拍（M2-13 六机位补齐）**：派生 `r430_c2_corner1_shot.py`（stand_back 420→700u），实拍 `D:\\L4D2_Work\\shots\\r430_highrise_c2_corner1.png` 2,260,803 B，曝光 148.3/15.85%、console BAD=[]、进程 0；画面在街面、路缘绕角连续，不再落进建筑体。"),
    ("上两轮摘要", "R429 **M2-15 island c1 定格 0.72 并整包重建（M2-15 三类收口）**：`$LevelExtraArgs` island c1 0.70→0.72（44,907→45,126 B，纯 LF 834 行，PARSE_OK）；`all15_island_r429i` 全链 3/3 OK（BSP 16,799,816 / 18,157,988 / 18,174,028 B、NAV 5,129,543 / 6,145,701 / 5,438,706 B、VPK **78,611,466 B** 已装、vbsp 0 LEAK/0 FATAL/0 ERROR、双端同哈希 6/6、smoke 3/3 bad=[]）；c1 三帧 131.8 / 138.7 / 132.8（裁剪 8.13–8.28%，降 63.4–64.0%），亮度均值 134.4 **未入 140–170**；0.72 探针的 141.8/140.6 未在重建后复现 → **vrad 烘焙噪声 ±8 点远大于 0.02 步进，单帧亮度区分不了 0.70/0.72，裁剪才是硬判据**。"),
    ("上三轮摘要", "R428 **M2-15 island c1 曝光微调探针（0.72 双指标通过）**：单关重建 `all15_island_r428p_c1`（BSP 15,309,812 B，与 0.70 样板同尺寸 → 岛图几何确定，差异只在曝光/烘焙），VMF 内 `SetAutoExposureMin,0.72`；连测两帧 **141.8/8.00%、140.6/8.47%**（基线 174.1/22.60%，裁剪降 64.7%/62.5%），亮度全入 140–170、帧间差 1.2 点，比 0.70 的四测（130.8–147.7）稳。下一轮改脚本并整包重建三关即可闭合 M2-15。"),
    ("上四轮摘要", "R427 **M2-15 island 定标 + 三关全量（3/3 类型完成）**：`$LevelExtraArgs` 增加 island c1 `--tone-min 0.70`（44,608→44,907 B，纯 LF，PARSE_OK）；样板 c1 重建 + smoke 146.4/6.81% 通过后，全量 `all15_island_r426i` 3/3 OK：BSP 16,799,816 / 18,157,988 / 18,174,028 B、NAV 5,129,363 / 6,141,556 / 5,438,051 B、VPK **78,606,486 B** 已装（旧 r421i 包归档 `addons_dup\\R427`，addons 10）、vbsp 0 LEAK/0 FATAL/0 UNBOUNDED（3 条 ERROR 均为可选清理步骤缺 srctools）、smoke 3/3 `map_line=True bad=[]`；出生机位 c1 174.1/22.60%→**135.5/7.36%**（同 BSP 再测 3 次：147.7/130.8/132.1，裁剪 6.90–8.53%，即裁剪降幅 62.2–69.5% 稳定达标；亮度单帧摆动 ±8.5，均值 136.5，只能按区间看）、c2 131.3/12.25%→140.7/12.84%、c3 110.0/2.07%→103.4/2.05%（两关未加 tone 参数，属重编译漂移）。"),
    ("上五轮摘要", "R426 **M2-15 metro 定标 + 全量（2/3 类型完成）**：探针加 `--levels`（3,750→3,935 B）、构建脚本加 `$LevelExtraArgs` 按关卡参数表（43,752→44,608 B）；metro c1 探针默认 162.9/19.69% → min 0.80 **150.2/6.19%**，取 0.80。样板 c1（BSP 11,220,328 B、smoke loaded、154.8/6.77%）通过后全量 `all15_metro_r426m` 3/3 OK：BSP 12,708,288 / 15,550,652 / 16,239,052 B、NAV 1,480,081 / 3,298,326 / 2,211,058 B、VPK **60,253,133 B** 已装、addons 10、双端同哈希 6/6、0 LEAK/0 FATAL/0 UNBOUNDED、smoke 3/3 `map_line=true bad=[]`；出生机位 c1 171.4/20.20%→**147.7/6.51%**（−67.8%）、c2 168.8/15.94%→**151.7/5.21%**（−67.3%）、c3 131.3/4.55%→132.1/5.66%（保持默认不压）。island c1 探针已预跑：min **0.70** 得 143.8/8.46%（−57.9%），下一轮直接重建。"),
]

NEXT_ACTION = "R432：沿用 M3-01 卡做**全量**——用新几何整包重建 maze 三关（`build_type_campaign.ps1 -Type maze -Compile -NavGenerate -Package -Install`），逐图抓 vbsp 日志与 NAV、跑 smoke；三关 BOT 验收复用 `r431_bot_probe.nut`/`r431_bot_run.ps1` 的探针法（每图一次，F10 触发）。island c1 的 0.75 备选仍在队列，不抢跑。"


def read(path: Path) -> str:
    with path.open("r", encoding="utf-8", newline="") as fh:
        return fh.read()


def write(path: Path, text: str) -> None:
    with path.open("w", encoding="utf-8", newline="") as fh:
        fh.write(text)


def append_master() -> None:
    raw = read(MASTER)
    assert "\r\n" not in raw
    before = len(raw.encode("utf-8"))
    text = raw.rstrip("\n") + "\n" + MASTER_ADD
    write(MASTER, text)
    print("master", before, "->", MASTER.stat().st_size)


def append_plan() -> None:
    raw = read(PLAN)
    assert "\r\n" in raw
    crlf = raw.count("\r\n")
    before = len(raw.encode("utf-8"))
    block = PLAN_ADD.replace("\n", "\r\n")
    text = raw.rstrip("\r\n") + "\r\n" + block
    write(PLAN, text)
    b = PLAN.read_bytes()
    print("plan", before, "->", len(b), "crlf", b.count(b"\r\n"), "lf_only", b.count(b"\n") - b.count(b"\r\n"), "pre", crlf)


def rewrite_state() -> None:
    raw = read(STATE)
    assert "\r\n" in raw
    lines = raw.split("\r\n")
    prefixes = ["- 最新轮次：", "- 上一轮摘要：", "- 上两轮摘要：", "- 上三轮摘要：", "- 上四轮摘要：", "- 上五轮摘要："]
    for (label, body), pref in zip(STATE_SUMMARIES, prefixes):
        hit = [i for i, ln in enumerate(lines) if ln.startswith(pref)]
        assert len(hit) == 1, f"{label} 行数 {len(hit)}"
        lines[hit[0]] = pref + body

    # 最近轮次收口 与 next_action 各一行
    for i, ln in enumerate(lines):
        if ln.startswith("- 最近轮次收口："):
            lines[i] = "- 最近轮次收口：R431（2026-12-06 01:13–01:30；M3-01 样板通过：梯段缩进大厅 + 台面 3 格，3-BOT 3/3 登台）；R430 见上一条"
        if ln.startswith("- next_action："):
            lines[i] = "- next_action：" + NEXT_ACTION

    # 最弱项区追加一行 R431 更新（放在 R430 更新之后）
    idx = [i for i, ln in enumerate(lines) if ln.startswith("- **R430 更新**")]
    assert len(idx) == 1
    lines.insert(idx[0] + 1,
                 "- **R431 更新**：M3-01 样板通过——旧梯段各伸出一格插进走廊墙是 BOT 2/3 的物理解释；新几何 8 级 × 224 深、台面 768×768，3-BOT 3/3 登台（max_z 96.03）。当前最弱项＝maze 三关战役图仍是旧几何（需全量重建），其次 M2-15 island c1 亮度 0.75 备选。")

    text = "\r\n".join(lines)
    write(STATE, text)
    b = STATE.read_bytes()
    print("state bytes", len(b), "crlf", b.count(b"\r\n"), "lf_only", b.count(b"\n") - b.count(b"\r\n"), "lines", len(lines))


def main() -> None:
    append_master()
    append_plan()
    rewrite_state()


if __name__ == "__main__":
    main()
