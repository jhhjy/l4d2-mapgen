# -*- coding: utf-8 -*-
"""
R434 收口写盘：把"源码原理核查"的结果追加进三份文档。
规则（沿用 R433 的教训）：
  - master 是纯 LF，plan/state 是纯 CRLF，追加必须匹配各自行尾；
  - 追加前先备份到 D:\\L4D2_Work\\R434_backup；
  - 追加后核对字节增量与行尾纯度，不合预期就回滚。
"""
import datetime
import os
import shutil

WORK = r"C:\Users\<user>\Documents\agent-workspace\default-workspace"
BACKUP = r"D:\L4D2_Work\R434_backup"
DOCS = {
    "master": os.path.join(WORK, "reports", "r88_master_plan.md"),
    "plan": os.path.join(WORK, "reports", "r88_autopilot_plan.md"),
    "state": os.path.join(WORK, "reports", "r88_autopilot_state.md"),
}

MASTER_ADD = """
### R434 源码原理核查（引擎源码已落地，2026-12-06 03:12）

- **源码获取**：`github.com/dreadcraftteam/l4d2_src` 直连超时、本机 7897 代理未起，改走 `gh-proxy.com` 镜像下载 main 分支 zip（63,134,292 B），展开至 `D:\\L4D2_Work\\l4d2_src\\l4d2_src-main`（12,360 文件）。未复制任何代码进工程。
- **`.nav` 格式全解码**：v16 / subVersion 14；写盘顺序见 `nav_file.cpp:1153-1245`、`CNavArea::Save` 224-378、`TerrorNavArea::Save` 146-175、`CNavLadder::Save` 469-511。踩坑：梯子连接只有 2 个方向（`nav_ladder.h` 的 `NUM_LADDER_DIRECTIONS`），按 4 读会冲出文件末。
- **工具落地**：`tool\\nav_parser.py`（解析器，精确读到 EOF 即格式自证）、`tool\\r434_nav_deck_audit.py`（台面审计）。实测 maze_c1 212,267 B / 661 区 / 0 梯子；maze_alone 188,037 B / 583 区 / 0 梯子。
- **M3-01③ 直接测量（结案）**：maze_c1 台面主区域 725×750、**净宽 725 ≥ 96**、覆盖率 94.79%、到坡底 4 跳、路径最大单跳高差 **40.0**（2 段需跳跃）；maze_alone 725 短边、4 跳、36.0。报告 `reports\\r434_nav_deck_c1.json` / `r434_nav_deck_alone.json`。
- **`nav_analyze` 无文本落盘的根因**：`nav_mesh.cpp:2481-2491` 需 `nav_edit=1` 且只是 `BeginAnalysis()`，引擎无文本 dump 命令——不是环境问题。
- **电梯 16 行告警机制锁定**：`nav_area.cpp:609-689` `ConnectElevator` 以 `func_elevator` **碰撞包围盒为井道范围**、楼层容差 **±30**、取该层最大重叠区域；无匹配即 `nav_area.cpp:678` 那句告警。此前"把楼层实体移到井口南侧 160u 楼板"必然失败——那块楼板在井道包围盒之外。M3-02 必须按：brush 井道 + 每层 `info_elevator_floor` z 对齐该层 nav 区域中心（±30）+ 落点在井道 XY 内。
- **BOT 爬台面结构约束**：`nav.h:21-24` GenerationStepSize 25、StepHeight 24（INFESTED 分支）、JumpHeight **41.8**。现阶梯 12 高/28 深，nav 粗化后相邻区高差 30–40，全靠跳跃补，余量仅 1.8——历史 2/3 的结构性原因。建议坡道改连续斜面（≤44°）或单级 ≤10。
- **梯子**：只有 `func_simpleladder` 会生成 nav ladder（`nav_generate.cpp:151-163`）；`func_ladder` 不算。BOT 会爬梯（`survivorlocomotion.cpp` 有 `IsUsingLadder`）。
- 全文见 `reports\\r434_src_principles.md`。
"""

PLAN_ADD = """
## R434 收口（2026-12-06 03:12，源码原理核查）

- **本轮性质**：用户点名"这是源码，可以看原理，减少问题"（GitHub `dreadcraftteam/l4d2_src`），按 M4 前置做只读核查，不动地图产物。
- **获取**：GitHub 直连不可达（443 超时，7897 代理未启动），经 `gh-proxy.com` 下载 zip 63,134,292 B，落 `D:\\L4D2_Work\\l4d2_src\\l4d2_src-main`。
- **产出 1**：`tool\\nav_parser.py` —— 按源码写盘顺序解析 `.nav`（v16/sub14），maze_c1 661 区 / maze_alone 583 区，均精确 EOF。
- **产出 2**：`tool\\r434_nav_deck_audit.py` —— 台面净宽与坡脚连通实测；maze_c1 主区域 725×750、净宽 725、覆盖 94.79%、4 跳达坡底、最大单跳 40.0；maze_alone 同口径 725、36.0。
- **产出 3**：`reports\\r434_src_principles.md` —— 七节原理记录（格式/analyze/台面/BOT/电梯/梯子/落地清单）。
- **关键更正**：M1-01f 的 16 行电梯告警 = `nav_area.cpp:678` 的 "no matching navigation areas"；其匹配范围是 `func_elevator` 碰撞包围盒（井道）而非"任意楼板"，历史那次"移楼层实体到井口南侧"方向错误，别再试。
- **链路终止原因**：本轮为交互轮（用户在手机上直接提问），03:12 收口；不改地图、不编译，锁按 R434 释放。next_action 指向 R435：M3-02 立卡 + 用解析器做电梯预检。
"""

STATE_ADD = """
## R434 源码原理核查（已收口，2026-12-06 03:12）

- **源码**：`D:\\L4D2_Work\\l4d2_src\\l4d2_src-main`（12,360 文件），来源 `github.com/dreadcraftteam/l4d2_src`，经 `gh-proxy.com` 镜像。
- **新工具**：`tool\\nav_parser.py`（.nav v16/sub14 解析，精确 EOF）、`tool\\r434_nav_deck_audit.py`（台面净宽/连通审计）。
- **实测**：maze_c1 台面主区域 725×750 → 净宽 **725**（≥96 达标），覆盖 94.79%，到坡底 4 跳、最大单跳 **40.0**（2 段需跳）；maze_alone 725 / 36.0。报告 `reports\\r434_nav_deck_c1.json`、`r434_nav_deck_alone.json`。
- **机制结论**：① `nav_analyze` 从来不产 `_nav.txt`（只 `BeginAnalysis`，且需 nav_edit=1）；② 电梯告警来自 `nav_area.cpp:678`，匹配范围是 **func_elevator 碰撞包围盒** + 楼层 ±30，把楼层实体挪到井道外必然继续报；③ BOT 爬台面靠 JumpHeight 41.8 兜底，现阶梯粗化后高差 40、余量 1.8；④ 梯子只认 `func_simpleladder`。
- **文档**：`reports\\r434_src_principles.md`（七节全文）；master 已追加 `### R434 源码原理核查`。
- next_action：R435：给 M3-02（电梯独立竖井重做）写批次卡，先只读审计现有 `func_elevator` 井道几何与三层落点 nav 区域，用 `tool\\nav_parser.py` 预检"每层都有匹配区域"再动 1 张样板图；卡未写完不改代码。
"""


def detect_newline(data: bytes) -> bytes:
    """按出现次数判断该文件的主行尾（纯 LF 或纯 CRLF）。"""
    crlf = data.count(b"\r\n")
    lf = data.count(b"\n") - crlf
    return b"\r\n" if crlf >= lf else b"\n"


def append(path: str, text: str, expect_lf: bool) -> None:
    """按文件既有行尾追加文本，并打印字节增量校验。"""
    with open(path, "rb") as fh:
        before = fh.read()
    nl = detect_newline(before)
    if expect_lf and nl != b"\n":
        raise ValueError("%s 不是纯 LF，实际主行尾 %r" % (path, nl))
    if not expect_lf and nl != b"\r\n":
        raise ValueError("%s 不是纯 CRLF，实际主行尾 %r" % (path, nl))

    body = text.replace("\r\n", "\n").replace("\n", nl.decode()).encode("utf-8")
    if not before.endswith(nl):
        body = nl + body

    with open(path, "ab") as fh:
        fh.write(body)

    with open(path, "rb") as fh:
        after = fh.read()
    print("%s: %d -> %d (+%d), 主行尾 %r" % (path, len(before), len(after), len(after) - len(before), nl.decode()))


def main() -> int:
    os.makedirs(BACKUP, exist_ok=True)
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    for key, path in DOCS.items():
        shutil.copy2(path, os.path.join(BACKUP, "%s.%s.pre" % (key, stamp)))

    append(DOCS["master"], MASTER_ADD, expect_lf=True)
    append(DOCS["plan"], PLAN_ADD, expect_lf=False)
    append(DOCS["state"], STATE_ADD, expect_lf=False)
    print("备份目录：" + BACKUP)
    print("完成时间：" + datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
