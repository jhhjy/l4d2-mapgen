# -*- coding: utf-8 -*-
"""
r435_closeout.py —— R435 三份台账追加（字节级，匹配各自行尾）

规则（沿用 R434）：
  master 纯 LF；plan / state 纯 CRLF。
  时间戳由调用方通过环境变量 R435_STAMP 传入（Get-Date 实取），禁止手写。
"""
import os
import shutil
import sys

W = r"C:\Users\<user>\Documents\agent-workspace\default-workspace"
DOCS = {
    "master": os.path.join(W, "reports", "r88_master_plan.md"),
    "plan": os.path.join(W, "reports", "r88_autopilot_plan.md"),
    "state": os.path.join(W, "reports", "r88_autopilot_state.md"),
}
STAMP = os.environ.get("R435_STAMP", "时间未取到")

MASTER = f"""
### R435 引擎源码通读（{STAMP}）

- 范围：导航 / 刷怪 / 编译三条链路的关键源码全部读完；其余 1 万余文件只做目录级盘点（与产物无关）。
- 新增 `tool\\r435_nav_lint.py`：把 `terrornavchecker.cpp` 里可离线复算的 10 项做成检查。
- 体检结论：maze_c1/c2/c3、maze_alone、campaign_c1/c2/c3 **单连通、0 问题**；
  `maze_ascent`（旧实验）80 条 >180 垂直连接 / 32 孤立区；`elevator_test4` 3 个连通块。
- **勘误**：R434 写的"最大高差 40 vs JumpHeight 41.8，余量 1.8 是 2/3 根因"作废。
  41.8 只用于生成跳连接（`nav_generate.cpp:621`）；BOT 实际是 Step 18 / Jump 57 / DeathDrop 200
  （`nextbotplayerlocomotion.h:132-147`），40 的台阶可跳、代价 ×2。根因需行为日志另查。
- **M3-01 第③条改判**：解析器实测 maze_c1 台面净宽 725（要求 ≥96），不再用"行为学替代"措辞。
- 电梯新契约（源码背书）：楼层必须"按钮 + MoveToFloor 参数 + 同名 info_elevator_floor"注册；
  落点 nav 区域必须在 `func_elevator` 碰撞包围盒内且 z ±30（`func_elevator.cpp:112-191`、
  `nav_area.cpp:609-689`）。"挪楼板出井道"这条路正式判死。
- 编译硬上限：areaportal 切区 ≤256（`bspfile.h:73`、`portals.cpp:1306`）；world brush 8,192；
  实体 8,192；位移面 2,048；detail props 64K。
- next_action：M3-02 按新契约重做电梯，先跑 `r435_nav_lint.py` 预检每层连通。
"""

PLAN = f"""
## R435 收口（{STAMP}，引擎源码通读）

- 覆盖：`nav*.cpp/h`、`terrornav*.cpp/h`、`survivorbot` 代价、`nextbot*locomotion`、
  `func_elevator`、`nav_entities`、`bspfile.h` 与 vbsp 上限段、`director.cpp` 刷怪常量。
- 新增离线体检器 `tool\\r435_nav_lint.py`（10 项，引擎同口径），结果 `reports\\r435_nav_lint_all.json`。
- 六张现役图 0 问题；历史实验图暴露两类真问题：垂直超距连接（ascent 80 条）与电梯分层（elevator_test4 3 块）。
- 勘误 R434 的 41.8 推断；BOT 上限实为 75（57+18），40 台阶可跳。
- 下一步：M3-02 电梯（按钮+MoveToFloor+同名楼层；井道内 ±30），预检通过后再进游戏。
"""

STATE = f"""
## R435 引擎源码通读（已收口 {STAMP}）

- 源码：`D:\\L4D2_Work\\l4d2_src\\l4d2_src-main`，只读，未复制进工程。
- 新增：`tool\\r435_nav_lint.py`、`reports\\r435_src_full_study.md`、`reports\\r435_nav_lint_all.json`。
- 关键修正：JumpHeight 41.8 仅管跳连接生成，BOT 上限 57(+18)；R434 推断作废。
- 现役六图体检：单连通、0 问题；`maze_ascent` 80 longZ / 32 orphan；`elevator_test4` 3 连通块。
- next_action：M3-02 电梯按"按钮 + MoveToFloor + 同名 info_elevator_floor"重做，
  落点区域在井道包围盒内且 z ±30；先离线预检，再进游戏确认 16 行告警消失。
"""

TEXTS = {"master": MASTER, "plan": PLAN, "state": STATE}


def main():
    bak = r"D:\L4D2_Work\R435_backup"
    os.makedirs(bak, exist_ok=True)
    for key, path in DOCS.items():
        data = open(path, "rb").read()
        shutil.copy2(path, os.path.join(bak, key + ".pre"))
        nl = b"\r\n" if key in ("plan", "state") else b"\n"
        add = TEXTS[key].replace("\n", nl.decode()).encode("utf-8")
        # 确保追加前是文件尾（不额外插空行，正文自带首空行）
        out = data + add
        open(path, "wb").write(out)
        crlf = out.count(b"\r\n")
        lf = out.count(b"\n") - crlf
        print("%-6s %d -> %d B  (+%d)  crlf=%d lf_only=%d" % (
            key, len(data), len(out), len(add), crlf, lf))


if __name__ == "__main__":
    main()
