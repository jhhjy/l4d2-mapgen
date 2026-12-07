# -*- coding: utf-8 -*-
"""R430 收口：master 追加 M2-16 进度、plan 追加收口、state 六条摘要整块重排。
六条摘要改为「按内容重组 + 统一标签」，避免 R429 那次的标签漏改。
"""
from __future__ import annotations

import os

W = r"C:\Users\<user>\Documents\agent-workspace\default-workspace\reports"
MASTER = os.path.join(W, "r88_master_plan.md")
PLAN = os.path.join(W, "r88_autopilot_plan.md")
STATE = os.path.join(W, "r88_autopilot_state.md")

MASTER_ADD = """
### M2-16 进度（R430 highrise c2 corner1 补拍，2026-12-06 00:57）

- **做法**：从 `r423_highrise_c1_shot.py` 派生一次性脚本 `tool\\r430_c2_corner1_shot.py`（单图 c2、`stand_back` 420→700u、输出前缀 r430），引擎启动/控制台/截图链路不变。
- **结果**：`SHOT_OK D:\\L4D2_Work\\shots\\r430_highrise_c2_corner1.png`（2,260,803 B，1280×720），曝光 **148.3 / 15.85%**（near_white 13.8%），亮度 > 5、裁剪 < 50%，验收 ①②④ 满足；console `BAD=[]`；游戏进程已杀、残留 0。
- **画面判定**：机位落在街面，右侧转角楼的路缘石绕角连续、铺装可见，不再落入建筑体内；画面带 HUD 与一行 `sv_cheats` 控制台文字，属取证用可接受画面，不作为交付截图。
- **判定**：M2-13 遗留的 1/6 机位缺口补齐（6/6）；街面裁剪 15.85% 与 R423 记录的 highrise 街面 16.01–23.50% 同档，符合预期。
"""

PLAN_ADD = """
## R430 收口（约 4 分钟，R429 接力）

- **动作**：M2-16 立卡 + highrise c2 corner1 700u 补拍。
- **结果**：`r430_highrise_c2_corner1.png` 2,260,803 B，曝光 148.3 / 15.85%（near_white 13.8），console BAD=[]，进程 0。
- **判定**：M2-13 六机位缺口补齐（6/6）；画面在街面、路缘绕角连续，不在建筑体内。
- **链路终止原因**：00:57 收口，整条链（R429+R430）从 00:19:40 起约 37 分钟；R430 子项完成后剩余预算不足以再开新批次（M3-01 台面重设计需 20 分钟以上），按 26.4① 终止；next_action 已写 state。
"""

NEW_LATEST = ("- 最新轮次：R430 **M2-16 highrise c2 corner1 补拍（M2-13 六机位补齐）**：派生 `r430_c2_corner1_shot.py`"
              "（stand_back 420→700u），实拍 `D:\\L4D2_Work\\shots\\r430_highrise_c2_corner1.png` 2,260,803 B，"
              "曝光 148.3/15.85%、console BAD=[]、进程 0；画面在街面、路缘绕角连续，不再落进建筑体。")

R430_WEAK = ("- **R430 更新**：M2-13 街面转角六机位缺口补齐（6/6），highrise c2 corner1 以 700u 后退站位取证成功。"
             "当前最弱项回到 M2-15 残留的 island c1 亮度（131.8–138.7，差 2–8 点，可选 0.75 重建）；"
             "其次 M3-01 maze 台面 / M3-02 电梯竖井未开工。")

NEW_CLOSE = ("- 最近轮次收口：R430（2026-12-06 00:55–00:57；M2-16 highrise c2 corner1 700u 补拍成功，M2-13 六机位补齐）；"
             "R429 见上一条")

NEW_NEXT = ("- next_action：M2-15/M2-16 已收口。下一轮从批次队列取 M3-01（maze 台面与梯段重设计）或 M3-02（电梯独立竖井）："
            "先在 master 补批次卡，再做单图样板；若用户要求先压 island c1 亮度，则改 `--tone-min 0.75` 整包重建（约 24 分钟）。")

LABELS = ["- 最新轮次：", "- 上一轮摘要：", "- 上两轮摘要：", "- 上三轮摘要：", "- 上四轮摘要：", "- 上五轮摘要："]


def read(p):
    with open(p, "rb") as f:
        return f.read().decode("utf-8")


def write(p, t):
    with open(p, "wb") as f:
        f.write(t.encode("utf-8"))


def main():
    # master
    t = read(MASTER)
    assert "\r\n" not in t
    assert "### M2-16 进度（R430" not in t
    t = t.rstrip("\n") + "\n" + MASTER_ADD.strip("\n") + "\n"
    write(MASTER, t)
    assert "\r\n" not in t
    print("master BYTES", len(t.encode("utf-8")), "LF", t.count("\n"), "CRLF", t.count("\r\n"))

    # plan
    t = read(PLAN)
    assert t.count("\r\n") == t.count("\n")
    assert "## R430 收口" not in t
    t = t.rstrip("\r\n") + "\r\n" + PLAN_ADD.strip("\n").replace("\n", "\r\n") + "\r\n"
    write(PLAN, t)
    assert t.count("\r\n") == t.count("\n")
    print("plan BYTES", len(t.encode("utf-8")), "CRLF", t.count("\r\n"))

    # state
    t = read(STATE)
    assert t.count("\r\n") == t.count("\n")
    lines = t.split("\r\n")
    idx = [i for i, s in enumerate(lines) if any(s.startswith(lb) for lb in LABELS)]
    assert len(idx) == 6, "摘要行数 %d" % len(idx)
    assert idx == list(range(idx[0], idx[0] + 6)), "六条摘要不连续"
    start = idx[0]
    bodies = [lines[i].split("：", 1)[1] for i in range(start, start + 6)]
    assert bodies[0].startswith("R429"), bodies[0][:20]
    new_bodies = [NEW_LATEST.split("：", 1)[1]] + bodies[:5]
    lines[start:start + 6] = [LABELS[k] + new_bodies[k] for k in range(6)]
    # R430 最弱项行
    j = [i for i, s in enumerate(lines) if s.startswith("- **R429 更新**")]
    assert len(j) == 1
    lines.insert(j[0] + 1, R430_WEAK)
    # 收口 / next_action
    k = [i for i, s in enumerate(lines) if s.startswith("- 最近轮次收口：")]
    assert len(k) == 1
    lines[k[0]] = NEW_CLOSE
    n = [i for i, s in enumerate(lines) if s.startswith("- next_action：")]
    assert len(n) == 1
    lines[n[0]] = NEW_NEXT
    t2 = "\r\n".join(lines)
    write(STATE, t2)
    assert t2.count("\r\n") == t2.count("\n")
    print("state BYTES", len(t2.encode("utf-8")), "CRLF", t2.count("\r\n"))
    print("CLOSEOUT_R430_OK")


if __name__ == "__main__":
    main()
