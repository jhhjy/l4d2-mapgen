# -*- coding: utf-8 -*-
"""R431：M3-01 样板补丁——maze 台面与梯段重设计。

改动两处（字节级替换，全部中文注释）：
1. 梯段常量：16 级 × 升 6 × 深 32（共 512 深）→ 8 级 × 升 12 × 深 28（共 224 深）。
   旧版两端各 512 深，而中央大厅只有 5 格（1280）；台面 3 格（768）后
   两端各伸出大厅一格（256），梯脚被走廊侧墙切掉——这是 BOT 只过 2/3 的物理解释。
   新版 224 深完全留在 5×5 大厅内，梯脚离大厅墙还有 32 的平地过渡带。
2. 台面宽度：2 格（512）→ 3 格（768），并把起点夹在大厅格子范围 [mid-2, mid] 内，
   不再贴着大厅边缘加宽到墙里。
"""
from __future__ import annotations

from pathlib import Path

ROOT = Path(r"C:\Users\<user>\Documents\agent-workspace\default-workspace")
SRC = ROOT / "tool" / "make_maze_alone.py"

OLD_CONST = '''_VDECK_Z = 96
_VSTEP_N = 16
_VSTEP_RISE = 6                    # 16 级共 96；NAV 合并后每段高差 12，给 BOT 留足余量
_VSTEP_DEPTH = 32
'''

NEW_CONST = '''_VDECK_Z = 96
# R431 重设计（M3-01）：8 级 × 升 12 × 深 28 = 224 深、96 高。
# 旧版 16 级 × 升 6 × 深 32 共 512 深，两端各有一格伸出中央大厅、埋进走廊侧墙，
# 台面只剩半个梯段可用，BOT 三次只有两次上台。新版整段梯段留在 5×5 大厅内，
# 梯脚离大厅墙还有 32 的平地过渡带；单级 12 仍低于玩家 18 的自动上台阶上限。
_VSTEP_N = 8
_VSTEP_RISE = 12
_VSTEP_DEPTH = 28
'''

OLD_Y = '''        _vi = _vr[0][0]
        # 宽度向大厅中心方向补一格，保证台地至少 512 宽。
        _vlo_i = _vi if _vi <= mid else _vi - 1
        _vhi_i = _vlo_i + 1
'''

NEW_Y = '''        _vi = _vr[0][0]
        # R431（M3-01）：台面加宽到 3 格（768），起点夹在大厅格子 [mid-2, mid] 内，
        # 既不越过大厅墙，也保证主路所在格始终落在台面上。
        _vlo_i = max(mid - 2, min(_vi - 1, mid))
        _vhi_i = _vlo_i + 2
'''

OLD_X = '''        _vj = _vr[0][1]
        _vlo_j = _vj if _vj <= mid else _vj - 1
        _vhi_j = _vlo_j + 1
'''

NEW_X = '''        _vj = _vr[0][1]
        # R431（M3-01）：横向同样 3 格并夹在大厅内，理由同 y 轴分支。
        _vlo_j = max(mid - 2, min(_vj - 1, mid))
        _vhi_j = _vlo_j + 2
'''

# 顺带把两处过期注释改准确（128 → 96、单级 16 深 32 → 单级 12 深 28）
OLD_C1 = '''# ---- 主路垂直台地：真正可以走上去的 128 高台 + 两端 8 级楼梯 ----
# 这一段只作用在主路穿过中央大厅的那几格；台地宽度 2 格（512），
# 楼梯与台地同宽，避免旧版窄走廊台阶把玩家夹在墙边的问题。'''
NEW_C1 = '''# ---- 主路垂直台地：真正可以走上去的 96 高台 + 两端 8 级整宽楼梯 ----
# 这一段只作用在主路穿过中央大厅的那几格；R431 起台地宽度 3 格（768），
# 楼梯与台地同宽，且整段梯段留在中央大厅内，避免梯脚插进走廊侧墙。'''

OLD_C2 = '''    # 台阶：每级都是整宽实体，单级高 16、深 32，低于玩家 18 的自动上台阶上限。'''
NEW_C2 = '''    # 台阶：每级都是整宽实体，单级高 12、深 28，低于玩家 18 的自动上台阶上限。'''


def main() -> None:
    with SRC.open("r", encoding="utf-8", newline="") as fh:
        text = fh.read()
    before = len(text.encode("utf-8"))
    crlf_before = text.count("\r\n")

    # 生成器本体是纯 CRLF（3,423 行）。本补丁的模板用 LF 写，
    # 写入前按目标文件的行尾统一放大，避免「命中 0 次」的假失败。
    is_crlf = "\r\n" in text

    def fit(s: str) -> str:
        return s.replace("\n", "\r\n") if is_crlf else s

    for old, new, tag in (
        (OLD_CONST, NEW_CONST, "const"),
        (OLD_Y, NEW_Y, "y-branch"),
        (OLD_X, NEW_X, "x-branch"),
        (OLD_C1, NEW_C1, "comment-1"),
        (OLD_C2, NEW_C2, "comment-2"),
    ):
        n = text.count(fit(old))
        assert n == 1, f"{tag} 期望命中 1 次，实际 {n}"
        text = text.replace(fit(old), fit(new))

    with SRC.open("w", encoding="utf-8", newline="") as fh:
        fh.write(text)
    after = SRC.stat().st_size
    print(f"PATCH_OK bytes {before} -> {after} (+{after - before}) crlf={crlf_before}")


if __name__ == "__main__":
    main()
