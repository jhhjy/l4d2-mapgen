# -*- coding: utf-8 -*-
"""R431：把 M3-01（maze 台面与梯段重设计）批次卡追加进 master。

只追加，不改旧内容；master 现为纯 LF，追加必须继续用 LF。
"""
from __future__ import annotations

from datetime import datetime
from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
MASTER = ROOT / "reports" / "r88_master_plan.md"

CARD = """
### 批次卡 M3-01：maze 台面与梯段重设计（R431 立卡，2026-12-06 01:30）

- **目标**：正面解决 `maze_alone` 主路中央大厅「128/96 高台 + 两端梯段」的 BOT 上台不稳定（历史基线 R281：3 次走图仅 2 次到台），不再做单参数微调。重设计方向：把「窄踏步梯段」换成**整宽缓坡 + 顶部平台过渡带**，并把台面由 2 格加宽到 3 格（768），让 nav 面宽度对 32u 玩家碰撞盒留出余量。
- **影响面**：仅 `tool\\make_maze_alone.py` 的垂直台地段（`_QUEST_VERT_*` 常量、台面/梯段 brush 生成、调试分件开关）；产物只重建 `maze_alone` 单图（VMF → BSP → NAV）。不动三关战役图、不动 `coord2map.mjs`、不动 addons。
- **验收口径**：① VMF 审计：台面宽度 ≥768、梯段坡面连续无「台阶唇口」、台面/梯段不越出中央大厅；② vbsp 日志 0 LEAK / 0 ERROR / 0 FATAL；③ NAV 审计：台面与坡脚之间存在连通 nav 面，台面 nav 面净宽 ≥96（32 碰撞盒留 3 倍余量）；④ BOT 走图 3 次 ≥3 次到台（基线 2/3）。
- **回滚点**：`D:\\L4D2_Work\\R431_backup\\make_maze_alone.py.pre` + `maps\\maze_alone.vmf/.bsp/.nav` 三件备份；回滚=复制回原位并重编译一次。
- **预计轮数**：2 轮（R431 样板：改生成器 + 重建 VMF/BSP/NAV + NAV 审计；R432：BOT 走图验收 + 三关评估）。
- **起止时间**：2026-12-06 01:30 起。
- **进度（R431）**：立卡完成，开始样板。
"""


def main() -> None:
    # Python 3.12 的 Path.read_text 不接受 newline，改用 open 显式控制换行
    with MASTER.open("r", encoding="utf-8", newline="") as fh:
        raw = fh.read()
    assert "\r\n" not in raw, "master 期望纯 LF，发现 CRLF，停止写入"
    before = len(raw.encode("utf-8"))
    text = raw.rstrip("\n") + "\n" + CARD
    with MASTER.open("w", encoding="utf-8", newline="") as fh:
        fh.write(text)
    after = len(MASTER.read_bytes())
    print(f"CARD_OK bytes {before} -> {after} (+{after - before})")
    print("CRLF=", MASTER.read_bytes().count(b"\r\n"))


if __name__ == "__main__":
    main()
