# -*- coding: utf-8 -*-
"""R430：写 M2-16 批次卡到 master（纯 LF），并从 R423 的 highrise 机位脚本派生 c2 专用版本。"""
from __future__ import annotations

import os

W = r"C:\Users\<user>\Documents\agent-workspace\default-workspace"
MASTER = os.path.join(W, "reports", "r88_master_plan.md")
SRC = os.path.join(W, "tool", "r423_highrise_c1_shot.py")
DST = os.path.join(W, "tool", "r430_c2_corner1_shot.py")

CARD = """
### 批次 M2-16：highrise c2 corner1 机位补拍（stand_back 700u）

- **目标**：补上 M2-13 遗留的 1/6 街面转角缺口——highrise c2 的 corner1 机位原先 420u 站位落进建筑体，改用 700u 后退站位重拍一张可读实拍。
- **影响面**：只新增一次性脚本 `tool\\r430_c2_corner1_shot.py`（复用 `r423_highrise_c1_shot.py` 的启动/控制台/截图链路）；不改生成器、不改 BSP、不改 addons。
- **验收口径**：① 截图存在且非全黑（亮度 > 5、裁剪 < 50%）；② 能看到街面转角路缘而非墙体内部；③ console 无阻断错误（bad=[]）；④ 数值写回 master 与本轮 plan。
- **回滚点**：删除 `tool\\r430_c2_corner1_shot.py` 与对应截图即可，无工程副作用。
- **预计轮数**：1 轮（约 10 分钟）。
- **起止时间**：2026-12-06 00:55 – 01:14（预定）。
- **进度**：立卡。
"""


def main():
    with open(MASTER, "rb") as f:
        t = f.read().decode("utf-8")
    assert "\r\n" not in t, "master 应纯 LF"
    assert "### 批次 M2-16" not in t
    t = t.rstrip("\n") + "\n" + CARD.strip("\n") + "\n"
    with open(MASTER, "wb") as f:
        f.write(t.encode("utf-8"))
    print("master BYTES", len(t.encode("utf-8")), "LF", t.count("\n"), "CRLF", t.count("\r\n"))

    with open(SRC, "rb") as f:
        s = f.read().decode("utf-8")
    subs = [
        ('MAPS = ["all15_highrise_r423h_c1", "all15_highrise_r423h_c2", "all15_highrise_r423h_c3"]',
         'MAPS = ["all15_highrise_r423h_c2"]'),
        ("stand_back = 420.0", "stand_back = 700.0"),
        ('return capture(f"r423_highrise_{map_tag}_corner{corner_idx}")',
         'return capture(f"r430_highrise_c2_corner{corner_idx}")'),
        ('"""R405：island 三关「街面机位」实拍，专门看路线转角的路面斜接效果。',
         '"""R430：highrise c2 corner1 机位补拍（stand_back 从 420u 提到 700u，避开建筑体）。\n\n派生自 r423_highrise_c1_shot.py，只改三处：单图 c2、站位 700u、输出前缀 r430。\n原文件说明：R405：island 三关「街面机位」实拍，专门看路线转角的路面斜接效果。'),
    ]
    for old, new in subs:
        n = s.count(old)
        assert n == 1, "替换片段命中 %d: %s" % (n, old[:40])
        s = s.replace(old, new)
    with open(DST, "wb") as f:
        f.write(s.encode("utf-8"))
    print("derived", DST, "BYTES", len(s.encode("utf-8")))
    print("CARD_OK")


if __name__ == "__main__":
    main()
